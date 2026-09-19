"""FE/IL interface-trap ensemble  --  Sec. II-C, Eqs. (6)-(9).

    ds_k/dt = [s_eq_k(E_IL) - s_k] R(E_IL) - s_k / tau_k(T)              (6)
    s_eq_k  = -s_max,k tanh(E_IL / E_ref)                                (7)
    R(E_IL) = tau_fill^-1 sinh(|E_IL| / E_fill)                          (8)
    tau_k(T)= tau_k(300) exp[(Ea_k/kB)(1/T - 1/300)]                     (9)

with ln tau_k(300) uniform on [ln 1e-4 s, ln 1e11 s] and Ea_k spanning
0.55 eV to 1.25 eV.

This ensemble is load-bearing, not cosmetic.  Sec. II-B shows that screening
Pr ~ 15 uC/cm^2 from the semiconductor alone would demand V_IL = Pr/C_IL ~ 3.5 V
across a 0.8 nm IL at V_G = 0, which is unavailable; without the trapped sheet
charge the stack develops E_dep > 3 MV/cm and back-switches in nanoseconds
regardless of ferroelectric quality.

Eq. (6) is linear in s_k at constant E_IL, so each step is integrated exactly:
    ds/dt = A - B s,  A = s_eq R,  B = R + 1/tau_k
    s^+   = A/B + (s - A/B) exp(-B dt)
"""
from __future__ import annotations
import numpy as np
from .const import KB_EV

_CAP = 700.0


class TrapEnsemble:
    """Log-uniform emission-time ensemble of FE/IL interface traps."""

    def __init__(self, n_groups=16, smax_total=0.130, Eref=1.5e8, Efill=1.2e8,
                 tau_fill=2.0e-10, tau_lo=1e-4, tau_hi=1e11,
                 Ea_lo=0.55, Ea_hi=1.25, T=300.0, batch=0):
        self.K = int(n_groups)
        self.smax = np.full(self.K, float(smax_total) / self.K)   # C/m^2 per group
        self.Eref, self.Efill, self.tau_fill = float(Eref), float(Efill), float(tau_fill)
        self.tau300 = np.exp(np.linspace(np.log(tau_lo), np.log(tau_hi), self.K))
        self.Ea = np.linspace(Ea_lo, Ea_hi, self.K)
        self.T = float(T)
        shape = (batch, self.K) if batch else (self.K,)
        self.s = np.zeros(shape)

    # ---------------------------------------------------------------------
    def set_T(self, T):
        self.T = float(T)
        return self

    def scale_capacity(self, factor):
        """Device-to-device spread of the trap capacity (Sec. IV-E)."""
        f = np.asarray(factor, dtype=float)
        self.smax = self.smax[None, :] * f[:, None] if f.ndim else self.smax * float(f)
        return self

    @property
    def tau(self):
        """Emission time at the current temperature, Eq. (9)."""
        arg = np.clip((self.Ea / KB_EV) * (1.0 / self.T - 1.0 / 300.0), -_CAP, _CAP)
        return self.tau300 * np.exp(arg)

    def _rates(self, E_il):
        E_il = np.asarray(E_il, dtype=float)
        arg = np.clip(np.abs(E_il) / self.Efill, -_CAP, 40.0)
        R = np.sinh(arg) / self.tau_fill                      # Eq. (8)
        s_eq = -self.smax * np.tanh(np.clip(E_il / self.Eref, -_CAP, _CAP))[..., None] \
            if np.ndim(E_il) else -self.smax * np.tanh(E_il / self.Eref)
        return (R[..., None] if np.ndim(E_il) else R), s_eq

    def trial(self, E_il, dt):
        """Non-mutating exact advance -- used inside the implicit MFIS residual."""
        R, s_eq = self._rates(E_il)
        B = R + 1.0 / self.tau
        A = s_eq * R
        with np.errstate(over='ignore', under='ignore', invalid='ignore'):
            inf = A / B
            decay = np.exp(-np.clip(B * dt, 0.0, _CAP))
            s_new = inf + (self.s - inf) * decay
        return np.where(np.isfinite(s_new), s_new, inf)

    def step(self, E_il, dt):
        self.s = self.trial(E_il, dt)
        return self.sigma

    @property
    def sigma(self):
        """Total trapped sheet charge sigma_it, Eq. (4)."""
        return self.s.sum(axis=-1)

    @staticmethod
    def sigma_of(s):
        return np.asarray(s).sum(axis=-1)
