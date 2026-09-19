"""Ternary-weight MLP with hardware-aware inference  --  Sec. VI-C.

Network: bias-free 64-32-10 MLP, ternary weights [24] trained with a
straight-through estimator, ReLU, 4-bit activations applied bit-serially.

Why bias-free matters.  Both layers are then positively homogeneous:
f(c x) = c f(x) for c > 0.  The per-layer scale that the macro applies (one
LSB = I_on T_int) is therefore an exact conjugate of the training-time scale,
and the integer activation domain the hardware works in is *equivalent* to the
training domain rather than an approximation of it.  There is no train/deploy
mismatch to calibrate away, which is what makes the retention result of
Sec. VI-C interpretable: any accuracy loss under drift is a property of the
macro, not of the mapping.

Trained with Adam in NumPy; no autodiff framework is required for a network
this size and it keeps the flow dependency-free.
"""
from __future__ import annotations
import numpy as np


# ----------------------------------------------------------- ternarisation
def ternarise(w, thresh=0.7):
    """Ternary weight network quantiser of Li, Zhang & Liu [24].

    Delta = thresh * mean|w| ; w_t = sign(w) 1[|w| > Delta] ; the scale alpha
    is the mean magnitude of the surviving weights, which is the closed-form
    minimiser of ||w - alpha w_t||^2 for that support.
    """
    d = thresh * np.mean(np.abs(w))
    m = np.abs(w) > d
    wt = np.sign(w) * m
    a = np.mean(np.abs(w[m])) if m.any() else 1.0
    return wt, float(a)


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


class TernaryMLP:
    """64-32-10, bias-free, ReLU, ternary weights, B-bit activations."""

    def __init__(self, sizes=(64, 32, 10), seed=0, abits=4):
        rng = np.random.default_rng(seed)
        self.sizes = sizes
        self.abits = int(abits)
        self.W = [rng.normal(0, np.sqrt(2.0 / sizes[i]), (sizes[i], sizes[i + 1]))
                  for i in range(len(sizes) - 1)]
        self.a_scale = [1.0] * (len(sizes) - 1)

    # ------------------------------------------------------------ training
    def _forward_ste(self, X):
        h, cache = X, []
        for li, w in enumerate(self.W):
            wt, a = ternarise(w)
            z = (h @ wt) * a
            cache.append((h, wt, a, z))
            h = np.maximum(z, 0.0) if li < len(self.W) - 1 else z
        return h, cache

    def fit(self, X, y, epochs=260, lr=3e-3, bs=64, seed=0, verbose=False):
        rng = np.random.default_rng(seed)
        n, C = X.shape[0], self.sizes[-1]
        Y = np.eye(C)[y]
        m = [np.zeros_like(w) for w in self.W]
        v = [np.zeros_like(w) for w in self.W]
        b1, b2, eps, t = 0.9, 0.999, 1e-8, 0
        for ep in range(epochs):
            idx = rng.permutation(n)
            for k in range(0, n, bs):
                b = idx[k:k + bs]
                xb, yb = X[b], Y[b]
                out, cache = self._forward_ste(xb)
                g = (softmax(out) - yb) / len(b)
                for li in range(len(self.W) - 1, -1, -1):
                    h, wt, a, z = cache[li]
                    if li < len(self.W) - 1:
                        g = g * (z > 0)
                    # straight-through: gradient flows to the latent weight as
                    # though the ternarisation were the identity, scaled by a
                    gw = a * (h.T @ g)
                    g = a * (g @ wt.T)
                    t += 1
                    m[li] = b1 * m[li] + (1 - b1) * gw
                    v[li] = b2 * v[li] + (1 - b2) * gw ** 2
                    mh = m[li] / (1 - b1 ** t); vh = v[li] / (1 - b2 ** t)
                    self.W[li] -= lr * mh / (np.sqrt(vh) + eps)
                    np.clip(self.W[li], -1.5, 1.5, out=self.W[li])
            if verbose and ep % 40 == 0:
                print('    epoch %3d  train acc %.4f' % (ep, self.score(X, y)))
        return self

    # -------------------------------------------------------- float deploy
    def ternary_weights(self):
        return [ternarise(w) for w in self.W]

    def forward(self, X):
        h = X
        for li, w in enumerate(self.W):
            wt, a = ternarise(w)
            z = (h @ wt) * a
            h = np.maximum(z, 0.0) if li < len(self.W) - 1 else z
        return h

    def score(self, X, y):
        return float((self.forward(X).argmax(1) == y).mean())

    # --------------------------------------------- activation quantisation
    def calibrate_activations(self, X, pct=99.5):
        """Per-layer activation scale, set from a percentile of the training
        activations so that clipping is rare and the full B-bit range is used."""
        h, sc = X, []
        lv = 2 ** self.abits - 1
        for li, w in enumerate(self.W):
            s = np.percentile(h, pct) if li == 0 else np.percentile(h[h > 0], pct)
            s = max(float(s), 1e-9)
            sc.append(s / lv)
            wt, a = ternarise(w)
            hq = np.clip(np.round(h / sc[-1]), 0, lv) * sc[-1]
            z = (hq @ wt) * a
            h = np.maximum(z, 0.0)
        self.a_scale = sc
        return sc


def hw_forward(model, X, macro, sigma_vt=None, drift_lvt=0.0, ref_trim=None,
               quantise=True, seed=0):
    """Inference through the calibrated macro model.

    sigma_vt   : per-cell threshold scatter [V]; one frozen draw per tile, as
                 in silicon -- resampling per input would average the error
                 away and is the commonest way to report an optimistic number.
    drift_lvt  : common-mode LVT threshold rise after retention [V]
    ref_trim   : per-layer scalar multiplying the ADC *full-scale reference*.
                 Retention drift is a common-mode gain error: every on-cell
                 current falls by exp(-s dVT) together.  Trimming the converter
                 reference restores both the numeric scale and the effective
                 resolution.  A digital gain applied after the converter
                 restores the scale only -- the quantisation lost ahead of it
                 is not recoverable -- so the distinction is not cosmetic.
    """
    rng = np.random.default_rng(seed)
    lv = 2 ** model.abits - 1
    h = X
    tiles = model.ternary_weights()
    for li, (wt, a) in enumerate(tiles):
        s = model.a_scale[li]
        hq = np.clip(np.round(h / s), 0, lv).astype(int)
        dvp = np.zeros_like(wt, dtype=float)
        dvn = np.zeros_like(wt, dtype=float)
        if sigma_vt:
            dvp = rng.normal(0.0, sigma_vt, wt.shape)
            dvn = rng.normal(0.0, sigma_vt, wt.shape)
        dvp = dvp + drift_lvt
        dvn = dvn + drift_lvt
        fs_scale = 1.0 if ref_trim is None else float(ref_trim[li])
        acc = macro.bitserial(hq, wt, model.abits, dvp, dvn, quantise,
                              fs_scale=fs_scale)
        z = acc * a * s / fs_scale
        h = np.maximum(z, 0.0) if li < len(tiles) - 1 else z
    return h


def hw_score(model, X, y, macro, **kw):
    return float((hw_forward(model, X, macro, **kw).argmax(1) == y).mean())
