"""Multi-domain nucleation-limited-switching (NLS) ferroelectric  -- Sec. II-A.

Implements Eqs. (1)-(3):

    P(t)      = Psw * sum_j w_j m_j(t),          sum_j w_j = 1          (1)
    tau_j(E,T)= tau0 exp[(Ea_th/kB)(1/T - 1/300)] exp[(Ea_j/|E|)^alpha] (2)
    dx/dt     = (beta/tau) (1-x) [-ln(1-x)]^(1-1/beta)                  (3)

with ln Ea_j ~ N(ln Ea0, sigma_Ea^2).

Eq. (3) is never integrated with a stepping rule.  The KAI law is inverted for
an effective elapsed time and advanced in closed form,

    t_eff = tau [-ln(1-x)]^(1/beta)
    x^+   = 1 - exp{ -[(t_eff + dt)/tau]^beta }

which is exact for piecewise-constant E, unconditionally stable, and therefore
valid across the tau in [1e-10, 1e12] s span needed to treat a 10 ns write and
a 10 yr retention extrapolation inside one framework.

The domain population is represented by Gauss-Hermite quadrature over ln Ea
rather than by random sampling, so the model is a *deterministic* mean-field
continuum -- structurally different from the stochastic KMC reference it is
identified against (Sec. III-A).
"""
from __future__ import annotations
import numpy as np
from .const import Ea_TH, KB_EV

_EXP_CAP = 700.0        # exp() overflow guard for float64
_X_HI    = 1.0 - 1e-15  # keeps -ln(1-x) finite
_X_LO    = 1e-300


def quadrature(sEa: float, Nd: int = 32):
    """Gauss-Hermite nodes/weights for the ln-normal activation-field population.

    Returns (z, w) with ln Ea_j = ln Ea0 + z_j and sum w_j = 1.
    """
    if sEa <= 0.0:
        return np.zeros(1), np.ones(1)
    x, w = np.polynomial.hermite.hermgauss(Nd)
    return np.sqrt(2.0) * sEa * x, w / np.sqrt(np.pi)


def tau_of_E(absE, Ea, tau0, alpha, T=300.0):
    """Merz activation law with Arrhenius thermal term, Eq. (2).

    Returns +inf where the field is too small to switch within any finite time,
    which is the physically correct limit and keeps the caller branch-free.
    """
    absE = np.asarray(absE, dtype=float)
    with np.errstate(divide='ignore', over='ignore', invalid='ignore'):
        arg = np.where(absE > 0.0, (Ea / np.maximum(absE, 1e-30)) ** alpha, np.inf)
        arg = np.minimum(arg, _EXP_CAP)
        th  = (Ea_TH / KB_EV) * (1.0 / T - 1.0 / 300.0)
        tau = tau0 * np.exp(np.clip(th, -_EXP_CAP, _EXP_CAP)) * np.exp(arg)
    tau = np.where(np.isfinite(tau) & (arg < _EXP_CAP), tau, np.inf)
    return tau


def kai_advance(x, tau, dt, beta):
    """Exact effective-time advance of the KAI law over a step of width dt.

    x    : aligned fraction at the start of the step, in [0, 1]
    tau  : characteristic switching time for the field held over the step
    beta : Avrami exponent
    """
    x   = np.clip(x, 0.0, _X_HI)
    fin = np.isfinite(tau) & (tau > 0.0) & (dt > 0.0)
    if not np.any(fin):
        return x

    # t_eff = tau [-ln(1-x)]^(1/beta), evaluated in logs to survive x -> 1.
    with np.errstate(divide='ignore', invalid='ignore', over='ignore'):
        nl     = -np.log1p(-x)                       # -ln(1-x) >= 0
        t_eff  = np.where(nl > 0.0,
                          tau * np.exp(np.log(np.maximum(nl, _X_LO)) / beta),
                          0.0)
        u      = (t_eff + dt) / tau                  # normalised elapsed time
        ub     = np.exp(np.clip(beta * np.log(np.maximum(u, _X_LO)), -_EXP_CAP, _EXP_CAP))
        x_new  = -np.expm1(-ub)                      # 1 - exp(-u^beta)
    return np.where(fin, np.clip(x_new, 0.0, _X_HI), x)


class NLSFilm:
    """Deterministic mean-field NLS ferroelectric film.

    State is the per-domain order parameter m_j in [-1, +1].  ``m`` may carry a
    leading batch axis so that Monte Carlo device ensembles advance in one call.
    """

    def __init__(self, theta: dict, Nd: int = 32, T: float = 300.0, batch: int = 0):
        self.Psw   = float(theta['Psw'])
        self.Ea0   = float(theta['Ea0'])
        self.sEa   = float(theta['sEa'])
        self.tau0  = float(theta['tau0'])
        self.alpha = float(theta['alpha'])
        self.beta  = float(theta['beta'])
        self.eps   = float(theta.get('eps_fe', 30.0))
        self.T     = float(T)
        self.Nd    = int(Nd)

        z, w = quadrature(self.sEa, Nd)
        self.Ea = self.Ea0 * np.exp(z)          # (Nd,)
        self.w  = w
        shape   = (batch, self.Ea.size) if batch else (self.Ea.size,)
        self.m  = -np.ones(shape)               # start fully down-poled

    # -- state -------------------------------------------------------------
    def reset(self, pol: float = -1.0):
        self.m = np.full_like(self.m, float(pol))
        return self

    def spread(self, ea_scale=None, psw_scale=None):
        """Apply device-to-device multiplicative spreads (Sec. IV-E)."""
        if ea_scale is not None:
            self.Ea = self.Ea0 * np.exp(quadrature(self.sEa, self.Nd)[0])
            self.Ea = self.Ea[None, :] * np.asarray(ea_scale)[:, None]
        if psw_scale is not None:
            self.Psw_v = self.Psw * np.asarray(psw_scale)
        return self

    @property
    def P(self):
        """Polarization, Eq. (1)."""
        psw = getattr(self, 'Psw_v', self.Psw)
        if np.ndim(psw):
            return psw * (self.m @ self.w)
        return psw * (self.m @ self.w)

    def P_of(self, m):
        psw = getattr(self, 'Psw_v', self.Psw)
        return psw * (m @ self.w)

    # -- kinetics ----------------------------------------------------------
    def _advance(self, m, E, dt):
        """Return the domain state after dt at constant field E."""
        E   = np.asarray(E, dtype=float)
        s   = np.sign(E)
        s   = np.where(s == 0.0, 1.0, s)
        sE  = s[..., None] if np.ndim(E) else s
        Ea  = self.Ea if self.Ea.ndim == 1 else self.Ea
        tau = tau_of_E(np.abs(E)[..., None] if np.ndim(E) else np.abs(E),
                       Ea, self.tau0, self.alpha, self.T)
        # x = fraction of the domain already aligned with the instantaneous field
        x   = 0.5 * (1.0 + m * sE)
        x   = kai_advance(x, tau, dt, self.beta)
        return np.clip(sE * (2.0 * x - 1.0), -1.0, 1.0)

    def step(self, E, dt):
        """Advance the film by dt at constant field E; returns P after the step."""
        self.m = self._advance(self.m, E, dt)
        return self.P

    def trial(self, E, dt):
        """Non-mutating advance -- used inside the implicit MFIS residual."""
        return self._advance(self.m, E, dt)

    def switched_fraction(self, E, tp, from_state=-1.0):
        """Closed-form PUND switched fraction after a single tp pulse at field E.

        Used by the Stage-1 kinetics fit; no time stepping is required because
        the field is constant over the pulse.
        """
        tau = tau_of_E(np.abs(E), self.Ea, self.tau0, self.alpha, self.T)
        x0  = 0.5 * (1.0 + from_state * np.sign(E))
        x   = kai_advance(np.full_like(tau, x0), tau, tp, self.beta)
        return float(x @ self.w) if x.ndim == 1 else x @ self.w
