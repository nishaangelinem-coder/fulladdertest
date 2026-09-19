"""Self-consistent MFIS FeFET  --  Sec. II-B, Eqs. (4)-(5).

    eps0 eps_FE E_FE + P + sigma_it = Q_MOS(V_MOS)                       (4)
    V_G = E_FE t_FE + V_MOS                                              (5)

The residual of (4)-(5) is strictly monotone in E_FE:

    dR/dE_FE = eps0 eps_FE                (linear FE displacement, > 0)
             + dP/dE_FE                   (more field -> more up-poling, >= 0)
             + dsigma_it/dE_FE            (E_IL falls -> s_eq rises,   >= 0)
             + t_FE * (-dQ_MOS/dV_MOS)    (V_MOS falls with E_FE,      >= 0)

so the solve is unconditionally bracketed.  It is evaluated *implicitly*, with
the domain update (3) and the trap update (6) inside the residual, because an
explicit update is violently stiff: immediately after a write the polarization
bound charge is unscreened and tau(E_dep) is of order 1e-10 s while the step
being taken may be 1e7 s.

A fixed-iteration vectorised bisection is used rather than a scalar Brent
solve.  Bisection is immune to the near-discontinuous dP/dE_FE that appears
when a large fraction of the domain ensemble switches inside one step, and it
lets a 300-device Monte Carlo advance in a single call.
"""
from __future__ import annotations
import numpy as np
from .const import EPS0, NOMINAL
from .nls import NLSFilm
from .traps import TrapEnsemble
from .mos import MOSCharge, EKVChannel

# Trap-ensemble field scales.  NOTE: these are NOT published in the manuscript
# (see REVIEW.md, finding R-3).  They are set here so that the filling rate
# R(E_IL) of Eq. (8) is fast (>1e9 /s) at write-time IL fields and negligible
# (<1e-9 /s) at the residual depolarization field, which is the condition for
# the log(t) window closure of Eq. (6) to be emission-limited rather than
# refill-limited.
TRAP_DEFAULT = dict(n_groups=16, smax_total=0.115, Eref=2.0e8,
                    Efill=2.15e7, tau_fill=5.0e10, tau_lo=1e-4, tau_hi=1e11,
                    Ea_lo=0.55, Ea_hi=1.25)


class MFISDevice:
    """Charge-conserving MFIS FeFET with NLS polarization and interface traps."""

    def __init__(self, theta, W=200e-9, L=200e-9, t_fe=None, t_il=None,
                 Na=None, T=300.0, Nd=32, batch=0, trap_kw=None, chan_kw=None,
                 phi_ms=None, Qf=None):
        n = NOMINAL
        self.t_fe = float(n['t_fe'] if t_fe is None else t_fe)
        self.t_il = float(n['t_il'] if t_il is None else t_il)
        self.eps_fe = float(theta.get('eps_fe', n['eps_fe']))
        self.T = float(T)
        self.batch = int(batch)

        self.fe = NLSFilm(theta, Nd=Nd, T=T, batch=batch)
        tk = dict(TRAP_DEFAULT); tk.update(trap_kw or {})
        self.tr = TrapEnsemble(T=T, batch=batch, **tk)
        self.ms = MOSCharge(Na=n['Na'] if Na is None else Na, t_il=self.t_il,
                            eps_il=n['eps_il'], T=T,
                            phi_ms=n['phi_ms'] if phi_ms is None else phi_ms,
                            Qf=n['Qf'] if Qf is None else Qf)
        ck = dict(W=W, L=L, Cox=self.ms.C_il, T=T)
        ck.update(self._derive_channel())
        ck.update(chan_kw or {})
        self.ch = EKVChannel(**ck)
        self.C_fe = EPS0 * self.eps_fe / self.t_fe

    # -- channel threshold / slope factor derived from the MOS electrostatics
    def _derive_channel(self):
        m = self.ms
        psi_inv = 2.0 * m.phi_F
        Qdep = abs(m._Qs(np.array([psi_inv]))[0])
        VT0 = m.phi_ms + psi_inv + (Qdep - m.Qf) / m.C_il
        Wdep = np.sqrt(2 * 11.7 * EPS0 * psi_inv / (1.602176634e-19 * m.Na))
        Cdep = 11.7 * EPS0 / Wdep
        return dict(VT0=float(VT0), n=float(1.0 + Cdep / m.C_il))

    # -- residual ----------------------------------------------------------
    def _residual(self, E_fe, Vg, dt, m0, s0):
        Vmos = Vg - E_fe * self.t_fe
        Qm = self.ms.Qmos(Vmos)
        E_il = Qm / (EPS0 * self.ms.eps_il)
        self.fe.m, self.tr.s = m0, s0
        P = self.fe.P_of(self.fe.trial(E_fe, dt))
        sig = TrapEnsemble.sigma_of(self.tr.trial(E_il, dt))
        return EPS0 * self.eps_fe * E_fe + P + sig - Qm

    def solve(self, Vg, dt, iters=64, commit=True):
        """Advance the stack by dt at gate voltage Vg.  Returns a state dict."""
        Vg = np.asarray(Vg, dtype=float)
        m0, s0 = self.fe.m.copy(), self.tr.s.copy()
        span = (np.abs(Vg) + 8.0) / self.t_fe
        lo = np.broadcast_to(-span, np.shape(Vg) if np.ndim(Vg) else ()).astype(float).copy()
        hi = np.broadcast_to(+span, np.shape(Vg) if np.ndim(Vg) else ()).astype(float).copy()
        if self.batch and not np.ndim(Vg):
            lo = np.full(self.batch, lo); hi = np.full(self.batch, hi)
        flo = self._residual(lo, Vg, dt, m0, s0)
        for _ in range(iters):
            mid = 0.5 * (lo + hi)
            fm = self._residual(mid, Vg, dt, m0, s0)
            same = (np.sign(fm) == np.sign(flo))
            lo = np.where(same, mid, lo)
            flo = np.where(same, fm, flo)
            hi = np.where(same, hi, mid)
        E_fe = 0.5 * (lo + hi)
        Vmos = Vg - E_fe * self.t_fe
        Qm = self.ms.Qmos(Vmos)
        E_il = Qm / (EPS0 * self.ms.eps_il)
        self.fe.m, self.tr.s = m0, s0
        m_new = self.fe.trial(E_fe, dt)
        s_new = self.tr.trial(E_il, dt)
        if commit:
            self.fe.m, self.tr.s = m_new, s_new
        P = self.fe.P_of(m_new)
        return dict(E_fe=E_fe, Vmos=Vmos, Qmos=Qm, E_il=E_il, P=P,
                    sigma=TrapEnsemble.sigma_of(s_new), Vg=Vg, dt=dt)

    # -- convenience -------------------------------------------------------
    def write(self, Vg, tp, nsub=24):
        """Apply a write pulse of amplitude Vg and width tp (log-spaced substeps)."""
        edges = np.concatenate(([0.0], np.logspace(np.log10(tp) - 6, np.log10(tp), nsub)))
        st = None
        for a, b in zip(edges[:-1], edges[1:]):
            st = self.solve(Vg, b - a)
        return st

    def relax(self, t_end, t_start=1e-12, nsub=None, Vg=0.0, record=False):
        """Let the stack relax at Vg from t_start to t_end on a log grid."""
        nsub = nsub or int(12 * (np.log10(t_end) - np.log10(t_start)))
        grid = np.logspace(np.log10(t_start), np.log10(t_end), nsub)
        prev, out = 0.0, []
        for t in grid:
            st = self.solve(Vg, t - prev)
            prev = t
            if record:
                out.append((t, st))
        return out if record else st

    def vt(self, Vds=0.1, Icrit=None, Vg_lo=-3.0, Vg_hi=4.0, n=241):
        """Constant-current threshold voltage extracted on a frozen state.

        The polarization is frozen for the read (Sec. V-A), so this sweep does
        not disturb the state: it is evaluated on copies.
        """
        Icrit = Icrit if Icrit is not None else 1e-7 * self.ch.W / self.ch.L
        vg = np.linspace(Vg_lo, Vg_hi, n)
        vmos = self.vmos_curve(vg)
        i = self.ch.id(vmos, Vds)
        return _cc_threshold(vg, i, Icrit)

    def vmos_curve(self, vg, iters=64):
        """Frozen-polarization map V_MOS(V_G) -- the object reduced in Sec. V-A.

        With a device batch the return is (n_devices, n_vg): every device in a
        Monte Carlo ensemble gets its own transfer curve from one call.
        """
        m0, s0 = self.fe.m.copy(), self.tr.s.copy()
        P = np.asarray(self.fe.P_of(m0), dtype=float)
        sig = np.asarray(TrapEnsemble.sigma_of(s0), dtype=float)
        vg = np.atleast_1d(np.asarray(vg, dtype=float))
        if self.batch:
            vg, P, sig = vg[None, :], P[:, None], sig[:, None]
        shape = np.broadcast_shapes(vg.shape, P.shape)
        span = np.broadcast_to((np.abs(vg) + 8.0) / self.t_fe, shape)
        lo, hi = -span.copy(), span.copy()

        def res(E):
            return EPS0 * self.eps_fe * E + P + sig - self.ms.Qmos(vg - E * self.t_fe)

        flo = res(lo)
        for _ in range(iters):
            mid = 0.5 * (lo + hi)
            fm = res(mid)
            same = (np.sign(fm) == np.sign(flo))
            lo = np.where(same, mid, lo); flo = np.where(same, fm, flo)
            hi = np.where(same, hi, mid)
        self.fe.m, self.tr.s = m0, s0
        return vg - 0.5 * (lo + hi) * self.t_fe


def _cc_threshold(vg, i, Icrit):
    """Log-interpolated constant-current threshold."""
    li, lc = np.log(np.maximum(i, 1e-300)), np.log(Icrit)
    k = np.argmax(li >= lc)
    if k == 0:
        return float(vg[0]) if li[0] >= lc else float('nan')
    x0, x1, y0, y1 = vg[k - 1], vg[k], li[k - 1], li[k]
    return float(x0 + (lc - y0) * (x1 - x0) / (y1 - y0))
