"""MOS branch of the MFIS stack and the EKV channel  --  Sec. II-B, II-E.

Two distinct objects live here and must not be confused:

1. ``MOSCharge`` -- the *electrostatic* branch.  Given the internal node voltage
   V_MOS it returns Q_MOS, the areal charge that the ferroelectric must supply,
   obtained from the exact 1-D Poisson solution of the p-Si surface in series
   with the interfacial layer.  This is the Q_MOS(V_MOS) of Eq. (4).

2. ``EKVChannel`` -- the *transport* branch.  The drain current is a function of
   the internal node voltage V_MOS, never of V_G.  This is the whole reason the
   frozen-polarization reduction of Sec. V-A is exact rather than fitted.

Sign convention (p-type substrate, n-channel):
    Q_s   < 0 in depletion/inversion (charge in the semiconductor)
    Q_top = -(Q_s + Qf)  is the charge on the FE/IL interface, = Q_MOS
    V_MOS = phi_ms + psi_s + Q_top / C_IL
"""
from __future__ import annotations
import numpy as np
from .const import Q, KB_J, EPS0, EPS_SI, NI_300, ut


class MOSCharge:
    """1-D Poisson MOS branch, tabulated and inverted once at construction.

    The relation V_MOS(psi_s) is strictly monotone, so a single monotone table
    plus linear interpolation inverts it to machine-useful accuracy without a
    per-call root find.  This matters: the MFIS residual of Eq. (4) is evaluated
    O(10^5) times per retention sweep.
    """

    def __init__(self, Na=5e23, t_il=0.8e-9, eps_il=3.9, T=300.0,
                 phi_ms=-0.35, Qf=1.0e-4, n_grid=40001, psi_lo=-1.2, psi_hi=1.6):
        self.Na, self.T = float(Na), float(T)
        self.C_il = EPS0 * eps_il / t_il                     # F/m^2
        self.eps_il = eps_il
        self.phi_ms, self.Qf = float(phi_ms), float(Qf)
        self.Ut = ut(T)
        ni = NI_300 * (T / 300.0) ** 1.5 * np.exp(-0.5 * 1.12 / (8.617333262e-5) *
                                                  (1.0 / T - 1.0 / 300.0))
        self.ni = ni
        self.p0 = Na
        self.n0 = ni ** 2 / Na
        self.LD = np.sqrt(EPS_SI * KB_J * T / (Q ** 2 * self.p0))
        self.phi_F = self.Ut * np.log(Na / ni)

        psi = np.linspace(psi_lo, psi_hi, n_grid)
        self.psi_tab = psi
        self.Qs_tab = self._Qs(psi)
        self.Qtop_tab = -(self.Qs_tab + self.Qf)
        self.Vmos_tab = self.phi_ms + psi + self.Qtop_tab / self.C_il
        if np.any(np.diff(self.Vmos_tab) <= 0):
            raise RuntimeError("V_MOS(psi_s) table is not monotone -- widen grid")

    # -- exact surface charge ---------------------------------------------
    def _Qs(self, psi):
        u = psi / self.Ut
        uc = np.clip(u, -700.0, 700.0)
        # F^2 = (e^-u + u - 1) + (n0/p0)(e^u - u - 1)
        f2 = (np.expm1(-uc) + uc) + (self.n0 / self.p0) * (np.expm1(uc) - uc)
        f2 = np.maximum(f2, 0.0)
        F = np.sqrt(f2)
        pref = np.sqrt(2.0) * EPS_SI * self.Ut / self.LD
        return -np.sign(psi) * pref * F

    # -- public API --------------------------------------------------------
    def Qmos(self, Vmos):
        """Areal charge Q_MOS the ferroelectric must supply, Eq. (4) RHS."""
        return np.interp(Vmos, self.Vmos_tab, self.Qtop_tab)

    def psi_s(self, Vmos):
        return np.interp(Vmos, self.Vmos_tab, self.psi_tab)

    def E_il(self, Qtop):
        """Field in the interfacial layer, drives the trap ensemble Eq. (6)-(8)."""
        return Qtop / (EPS0 * self.eps_il)

    def Vmos_of_Qtop(self, Qtop):
        return np.interp(Qtop, self.Qtop_tab, self.Vmos_tab)


class EKVChannel:
    """Continuous EKV-style drain current in the internal node voltage V_MOS.

    Valid in weak, moderate and strong inversion with a single expression
    (Enz-Krummenacher-Vittoz, ref. [22]), extended with a first-order
    velocity-saturation denominator and channel-length modulation.

        V_P  = (V_MOS - V_T0) / n
        i_f  = ln^2[1 + exp((V_P - V_S)/(2 U_T))]
        i_r  = ln^2[1 + exp((V_P - V_D)/(2 U_T))]
        I_D  = I_spec (i_f - i_r) * (1 + lambda V_DS) / (1 + V_DS/(E_c L))
        I_spec = 2 n mu C_ox U_T^2 (W/L)

    C_ox is the *interfacial layer* capacitance, because V_MOS already sits on
    the channel side of the ferroelectric divider.
    """

    def __init__(self, W=200e-9, L=200e-9, Cox=None, mu0=0.030, n=1.35,
                 VT0=0.35, vsat=8.0e4, lam=0.08, T=300.0, theta_mob=0.35):
        self.W, self.L = float(W), float(L)
        self.Cox = EPS0 * 3.9 / 0.8e-9 if Cox is None else float(Cox)
        self.mu0, self.n, self.VT0 = float(mu0), float(n), float(VT0)
        self.vsat, self.lam, self.theta_mob = float(vsat), float(lam), float(theta_mob)
        self.Ut = ut(T)

    @property
    def Ispec(self):
        return 2.0 * self.n * self.mu0 * self.Cox * self.Ut ** 2 * (self.W / self.L)

    @property
    def Ec(self):
        return self.vsat / self.mu0

    def id(self, Vmos, Vds, Vs=0.0):
        """Drain current [A].  Vectorised over both arguments."""
        Vmos = np.asarray(Vmos, dtype=float)
        Vds = np.asarray(Vds, dtype=float)
        Vp = (Vmos - self.VT0) / self.n
        a = np.clip((Vp - Vs) / (2.0 * self.Ut), -700.0, 700.0)
        b = np.clip((Vp - Vs - Vds) / (2.0 * self.Ut), -700.0, 700.0)
        i_f = np.log1p(np.exp(np.minimum(a, 40.0))) if np.ndim(a) == 0 else None
        i_f = _sp(a) ** 2
        i_r = _sp(b) ** 2
        # mobility degradation by the vertical field (first order in V_P)
        mu_deg = 1.0 / (1.0 + self.theta_mob * np.maximum(Vp, 0.0))
        vsat_den = 1.0 + np.abs(Vds) / (self.Ec * self.L)
        clm = 1.0 + self.lam * np.abs(Vds)
        return self.Ispec * (i_f - i_r) * mu_deg * clm / vsat_den

    def dlnI_dVmos(self, Vmos, Vds, h=1e-4):
        i1 = self.id(Vmos + h, Vds)
        i0 = self.id(Vmos - h, Vds)
        return (np.log(i1) - np.log(i0)) / (2.0 * h)


def _sp(x):
    """Numerically safe softplus ln(1+e^x)."""
    x = np.asarray(x, dtype=float)
    return np.where(x > 30.0, x, np.log1p(np.exp(np.minimum(x, 30.0))))
