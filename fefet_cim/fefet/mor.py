"""Frozen-polarization model-order reduction  --  Sec. V-A, Eq. (11).

During a read the polarization does not move: the read pulse is 0.4 ns at
V_READ = 0.45 V, for which tau(E_FE) exceeds the age of the universe.  The
ferroelectric is therefore *exactly* a linear capacitor carrying a fixed sheet
charge, and the entire device non-linearity collapses into the scalar map
V_MOS(V_G), which is smooth, monotone and concave:

    V_MOS = v0 + kappa_hi V_G - dkappa * w * ln[1 + exp((V_G - V_k)/w)]     (11)

with dV_MOS/dV_G = kappa_hi - dkappa * sigmoid((V_G - V_k)/w), i.e. a gate
coupling that falls smoothly from kappa_hi in depletion to kappa_hi - dkappa in
strong inversion.  Only these five parameters are fitted; the channel model is
carried over unchanged, so the SPICE cell is exact rather than fitted.

A conventional constant-n reduction cannot work here: kappa swings by >2x
across the read window, and no single effective slope factor can absorb it.
"""
from __future__ import annotations
import numpy as np
from scipy.optimize import least_squares


def softplus(x):
    x = np.asarray(x, dtype=float)
    return np.where(x > 30.0, x, np.log1p(np.exp(np.minimum(x, 30.0))))


def vmos_model(vg, p):
    v0, k_hi, dk, vk, w = p
    return v0 + k_hi * vg - dk * w * softplus((vg - vk) / w)


def kappa_model(vg, p):
    v0, k_hi, dk, vk, w = p
    z = np.clip((np.asarray(vg, dtype=float) - vk) / w, -60.0, 60.0)
    return k_hi - dk / (1.0 + np.exp(-z))


def fit(vg, vmos):
    """Fit Eq. (11); returns (params, rms_error_in_volts)."""
    vg = np.asarray(vg, dtype=float); vmos = np.asarray(vmos, dtype=float)
    k = np.gradient(vmos, vg)
    p0 = [vmos[0] - k[0] * vg[0], float(k[:5].mean()),
          float(max(k[:5].mean() - k[-5:].mean(), 1e-3)),
          float(vg[np.argmin(np.abs(k - 0.5 * (k[0] + k[-1])))]), 0.4]
    s = least_squares(lambda p: vmos_model(vg, p) - vmos, p0, method='trf',
                      x_scale='jac', max_nfev=8000, ftol=1e-15, xtol=1e-15)
    return s.x, float(np.sqrt(np.mean(s.fun ** 2)))


def fit_global_ekv(vg, vmos):
    """Control: a single constant-n (affine) reduction, as used by compact
    FeFET models that lump the divider into a fixed threshold offset.
    Returns the maximum relative error of the resulting V_MOS swing."""
    A = np.vstack([vg, np.ones_like(vg)]).T
    c, *_ = np.linalg.lstsq(A, vmos, rcond=None)
    err = np.abs(A @ c - vmos)
    return float(err.max() / (vmos.max() - vmos.min()))


# ---------------------------------------------------------------------------
# Eq. (11) is structurally monotone.
#
# dV_MOS/dV_G = kappa_hi - dkappa * sigmoid((V_G - V_k)/w) is monotonically
# DECREASING in V_G, i.e. Eq. (11) can only describe a gate coupling that
# falls.  That is correct for a cell already in depletion at V_G = 0 -- the LVT
# state -- but the HVT state passes through accumulation first, where the MOS
# capacitance is large and kappa is therefore LOW, rises through depletion, and
# only then falls again as the channel inverts.  kappa(V_G) is non-monotone and
# no single-softplus form can represent it; fitting one leaves tens of mV of
# residual outside the read window.
#
# The two-knee extension adds one accumulation-side softplus:
#
#   V_MOS = v0 + k_lo V_G + dk_a w_a ln(1+e^{(V_G-V_a)/w_a})
#                         - dk_i w_i ln(1+e^{(V_G-V_i)/w_i})
#
#   kappa = k_lo + dk_a sigma((V_G-V_a)/w_a) - dk_i sigma((V_G-V_i)/w_i)
#
# which rises then falls, has the same closed form and derivative structure,
# and costs three extra parameters.
# ---------------------------------------------------------------------------
def vmos_model2(vg, p):
    v0, k_lo, dk_a, va, wa, dk_i, vi, wi = p
    vg = np.asarray(vg, dtype=float)
    return (v0 + k_lo * vg + dk_a * wa * softplus((vg - va) / wa)
            - dk_i * wi * softplus((vg - vi) / wi))


def kappa_model2(vg, p):
    v0, k_lo, dk_a, va, wa, dk_i, vi, wi = p
    vg = np.asarray(vg, dtype=float)
    sa = 1.0 / (1.0 + np.exp(-np.clip((vg - va) / wa, -60, 60)))
    si = 1.0 / (1.0 + np.exp(-np.clip((vg - vi) / wi, -60, 60)))
    return k_lo + dk_a * sa - dk_i * si


def fit2(vg, vmos):
    """Fit the two-knee reduction; returns (params, rms_error_in_volts)."""
    vg = np.asarray(vg, float); vmos = np.asarray(vmos, float)
    k = np.gradient(vmos, vg)
    kpk = float(k.max()); imax = int(np.argmax(k))
    p0 = [vmos[0] - k[0] * vg[0], float(k[0]),
          max(kpk - k[0], 1e-3), float(vg[max(imax // 2, 1)]), 0.3,
          max(kpk - k[-1], 1e-3), float(vg[min(imax + len(vg) // 6, len(vg) - 1)]), 0.3]
    lo = [-10, 0.0, 0.0, vg[0] - 2, 0.02, 0.0, vg[0] - 2, 0.02]
    hi = [10, 1.5, 1.5, vg[-1] + 2, 3.0, 1.5, vg[-1] + 2, 3.0]
    s = least_squares(lambda p: vmos_model2(vg, p) - vmos, p0, bounds=(lo, hi),
                      method='trf', x_scale='jac', max_nfev=20000,
                      ftol=1e-15, xtol=1e-15)
    return s.x, float(np.sqrt(np.mean(s.fun ** 2)))
