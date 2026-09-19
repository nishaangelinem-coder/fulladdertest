"""Stochastic KMC hysteron reference and synthetic bench  --  Sec. III-A.

The "measured" data used for calibration is produced by a model that is
*structurally different* from the one being identified:

    reference : 4096 binary hysterons, each switching as an independent
                Poisson process of intensity 1/tau_i(E), discrete and stochastic
    identified: deterministic mean-field continuum with a KAI/Avrami exponent

The reference therefore has no Avrami exponent at all.  Its exact mean-field
limit is p(t) = 1 - exp(-t/tau), i.e. beta = 1, so recovering beta ~ 1 from the
extraction is a theoretical consistency check and not a fit to a known value
(Table I, footnote a).

Bench artefacts applied on top (Sec. III-A):
    * electrode series resistance Rs = 120 Ohm, applied self-consistently so
      the film responds to the distorted field, not to the programmed one
    * Poole-Frenkel-like leakage J = g sinh(E/E_pf) flowing in parallel
    * additive noise at 0.9 % of Psw
    * 12-bit charge-amplifier quantisation
"""
from __future__ import annotations
import numpy as np
from .const import EPS0, THETA_REF, LEAK_REF, Ea_TH, KB_EV

_CAP = 700.0


def leak_J(E, g=LEAK_REF['g'], Epf=LEAK_REF['Epf']):
    """Poole-Frenkel-like conduction current density, J = g sinh(E/E_pf)."""
    return g * np.sinh(np.clip(E / Epf, -40.0, 40.0))


class KMCHysterons:
    """Ensemble of independent binary Poisson switchers."""

    def __init__(self, theta=THETA_REF, N=4096, T=300.0, seed=12345):
        rng = np.random.default_rng(seed)
        self.N = int(N)
        self.Psw = float(theta['Psw'])
        self.alpha = float(theta['alpha'])
        self.tau0 = float(theta['tau0'])
        self.eps = float(theta['eps_fe'])
        self.T = float(T)
        self.Ea = float(theta['Ea0']) * np.exp(rng.normal(0.0, float(theta['sEa']), self.N))
        self.m = -np.ones(self.N)
        self.rng = rng

    def reset(self, pol=-1.0):
        self.m = np.full(self.N, float(pol))
        return self

    def tau(self, E):
        with np.errstate(over='ignore', divide='ignore'):
            arg = np.minimum((self.Ea / max(abs(E), 1e-30)) ** self.alpha, _CAP)
            th = (Ea_TH / KB_EV) * (1.0 / self.T - 1.0 / 300.0)
        return self.tau0 * np.exp(np.clip(th, -_CAP, _CAP)) * np.exp(arg)

    def step(self, E, dt):
        """Advance dt at constant field E.  Exact per-hysteron Poisson update."""
        s = 1.0 if E >= 0 else -1.0
        opp = (self.m * s) < 0.0
        if np.any(opp):
            p = -np.expm1(-dt / self.tau(E))
            flip = opp & (self.rng.random(self.N) < p)
            self.m[flip] = s
        return self.P

    @property
    def P(self):
        return self.Psw * self.m.mean()


class Bench:
    """Sawyer-Tower / PUND bench with the artefacts of Sec. III-A."""

    def __init__(self, theta=THETA_REF, leak=LEAK_REF, N=4096, t_fe=10e-9,
                 area=1e-8, Rs=120.0, noise_frac=0.009, adc_bits=12, seed=2024):
        self.k = KMCHysterons(theta, N=N, seed=seed)
        self.leak = dict(leak)
        self.t_fe, self.area, self.Rs = float(t_fe), float(area), float(Rs)
        self.noise_frac, self.adc_bits = float(noise_frac), int(adc_bits)
        self.rng = np.random.default_rng(seed + 7)

    # -- Sawyer-Tower D-V loop --------------------------------------------
    def loop(self, Vamp, freq, npts=801, ncycle=2):
        """Return (V_applied, D_measured) for a triangular drive.

        The series resistance is solved self-consistently at every step: the
        film sees V_film = V_src - Rs*I, and I itself depends on the film
        response, so a fixed-point iteration is run to convergence.
        """
        k = self.k
        Tper = 1.0 / freq
        t = np.linspace(0.0, ncycle * Tper, npts * ncycle)
        dt = t[1] - t[0]
        # triangular sweep, starting negative so the first half-cycle poles down
        ph = (t / Tper) % 1.0
        Vsrc = Vamp * (4.0 * np.abs(ph - 0.5) - 1.0) * -1.0
        k.reset(-1.0)
        D = np.zeros_like(t)
        Dprev = EPS0 * k.eps * (Vsrc[0] / self.t_fe) + k.P
        Dmeas = np.zeros_like(t)
        Qint = 0.0
        for i, (v, _) in enumerate(zip(Vsrc, t)):
            Vf = v
            for _ in range(12):                       # Rs fixed point
                E = Vf / self.t_fe
                Pt = k.P
                Dt = EPS0 * k.eps * E + Pt
                Jl = leak_J(E, **self.leak)
                I = self.area * ((Dt - Dprev) / dt + Jl)
                Vf_new = v - self.Rs * I
                if abs(Vf_new - Vf) < 1e-9:
                    Vf = Vf_new
                    break
                Vf = 0.5 * (Vf + Vf_new)
            E = Vf / self.t_fe
            k.step(E, dt)
            Dt = EPS0 * k.eps * E + k.P
            Jl = leak_J(E, **self.leak)
            # the charge amplifier integrates displacement AND leakage current
            Qint += (Dt - Dprev) + Jl * dt
            Dprev = Dt
            D[i] = Dt
            Dmeas[i] = Qint
        Dmeas -= Dmeas[npts:].mean() if ncycle > 1 else Dmeas.mean()
        sl = slice(npts * (ncycle - 1), None)         # discard the first cycle
        Vout, Dout = Vsrc[sl], Dmeas[sl]
        return self._corrupt(Vout, Dout)

    # -- pulse-switching (PUND) -------------------------------------------
    def switched_fraction(self, Vamp, tp, nsub=40):
        """Fraction switched by a single tp pulse from the down-poled state."""
        k = self.k
        k.reset(-1.0)
        E = Vamp / self.t_fe
        edges = np.concatenate(([0.0], np.logspace(np.log10(tp) - 7, np.log10(tp), nsub)))
        for a, b in zip(edges[:-1], edges[1:]):
            k.step(E, b - a)
        x = 0.5 * (k.m.mean() + 1.0)
        x += self.rng.normal(0.0, self.noise_frac)
        return float(np.clip(x, 0.0, 1.0))

    # -- artefacts ---------------------------------------------------------
    def _corrupt(self, V, D):
        D = D + self.rng.normal(0.0, self.noise_frac * self.k.Psw, D.shape)
        fs = 2.2 * self.k.Psw
        lsb = 2 * fs / (2 ** self.adc_bits)
        D = np.round(D / lsb) * lsb
        return V, D


def make_dataset(theta=THETA_REF, leak=LEAK_REF, seed=2024,
                 loop_freqs=(1e3, 1e4, 1e5), loop_amps=(3.0, 3.5, 4.0),
                 pulse_amps=(2.2, 2.6, 3.0, 3.4, 3.8), n_tp=13,
                 t_fe=10e-9, npts=601):
    """Generate the full surrogate dataset of Sec. III-A."""
    b = Bench(theta, leak, t_fe=t_fe, seed=seed)
    loops = {}
    for A in loop_amps:
        for f in loop_freqs:
            loops[(A, f)] = b.loop(A, f, npts=npts)
    tps = np.logspace(-9, -4, n_tp)
    pulses = {}
    for A in pulse_amps:
        pulses[A] = (tps, np.array([b.switched_fraction(A, tp) for tp in tps]))
    # Separately measured leakage characteristic (quasi-static I-V).  A real
    # log-sweep I-V bench has an approximately constant *relative* error over
    # its decades plus an absolute noise floor set by the electrometer, so the
    # surrogate is corrupted the same way -- an additive error scaled to the
    # maximum would make every sub-decade point pure noise and is not what a
    # leakage bench produces.
    rngl = np.random.default_rng(seed + 99)
    Eg = np.linspace(-3.5e8, 3.5e8, 141)
    J0 = leak_J(Eg, **leak)
    J_FLOOR = 1e-3                                   # electrometer floor [A/m^2]
    Jg = J0 * (1.0 + 0.02 * rngl.normal(size=J0.shape)) \
        + J_FLOOR * rngl.normal(size=J0.shape)
    return dict(loops=loops, pulses=pulses, leak=(Eg, Jg), t_fe=t_fe)
