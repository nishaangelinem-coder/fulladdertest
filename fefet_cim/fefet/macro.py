"""Behavioural macro model  --  Sec. VI-B.

Network-level evaluation needs millions of MACs, which no SPICE run can
supply.  The behavioural model therefore has to reproduce the ngspice macro,
not merely resemble it.  Three effects are carried:

  per-cell multiplier    exp(-s dVT)          s = |d ln I / d V_T| at the read
                                              point, extracted from the device
  IR compression         I -> I / (1 + gamma I_tot)
  ADC                    B bits on the differential charge, full scale set by
                         the column weight-magnitude sum

The compression is driven by the *total* column current, not by each branch
separately.  This is not a detail: both FeFETs of a differential pair return
through the same source line, so the IR drop they cause is common, and it is
that sharing which makes gain compression superlinear in Hamming weight
(Fig. 12(b)).  A per-branch compression law is linear in Hamming weight and
cannot reproduce the ngspice macro at all.
"""
from __future__ import annotations
import numpy as np


class MacroModel:
    """Calibrated behavioural model of one R x C differential tile."""

    def __init__(self, Ion, s, gamma, Tint=0.4e-9, adc_bits=5):
        self.Ion, self.s, self.gamma = float(Ion), float(s), float(gamma)
        self.Tint, self.adc_bits = float(Tint), int(adc_bits)

    # ---------------------------------------------------------------- core
    def currents(self, x, Wt, dvt_p=None, dvt_n=None):
        """Branch currents for one binary activation vector.

        x  : (R,) or (N, R) binary activations -- a whole batch advances in
             one call, which matters because the sweeps below evaluate the test
             set tens of times
        Wt : (R, C) ternary weights
        """
        x = np.asarray(x, dtype=float)
        gp = (Wt == +1).astype(float)          # LVT on the + bit line
        gn = (Wt == -1).astype(float)          # LVT on the - bit line
        if dvt_p is not None:
            gp = gp * np.exp(-self.s * dvt_p)
        if dvt_n is not None:
            gn = gn * np.exp(-self.s * dvt_n)
        Ip = self.Ion * (x @ gp)
        In = self.Ion * (x @ gn)
        return Ip, In

    def compress(self, Ip, In):
        g = 1.0 / (1.0 + self.gamma * (Ip + In))
        return Ip * g, In * g

    def mac_raw(self, x, Wt, dvt_p=None, dvt_n=None):
        """Differential current in units of I_on (i.e. in MAC LSB)."""
        Ip, In = self.compress(*self.currents(x, Wt, dvt_p, dvt_n))
        return (Ip - In) / self.Ion

    # ----------------------------------------------------------------- ADC
    def adc(self, mac, fullscale):
        """Symmetric mid-tread ADC on the differential charge.

        The full scale is the column weight-magnitude sum, because one
        bit-serial cycle can at most turn on every non-zero weight in the
        column; the binary weights 2^b are applied later in the digital
        shift-add, so the converter never has to span the accumulated word.
        """
        fs = np.maximum(np.asarray(fullscale, dtype=float), 1e-12)
        lev = 2 ** (self.adc_bits - 1)
        q = np.clip(np.round(mac / fs * lev), -lev, lev - 1)
        return q * fs / lev

    def mac(self, x, Wt, dvt_p=None, dvt_n=None, fullscale=None, quantise=True):
        m = self.mac_raw(x, Wt, dvt_p, dvt_n)
        if not quantise:
            return m
        fs = np.abs(Wt).sum(axis=0) if fullscale is None else fullscale
        return self.adc(m, fs)

    # ------------------------------------------------------- bit-serial op
    def bitserial(self, xq, Wt, nbits, dvt_p=None, dvt_n=None, quantise=True,
                  fs_scale=1.0):
        """Evaluate a multi-bit activation as nbits binary word-line cycles.

        Each cycle is integrated for T_int and digitised separately; the binary
        weights are applied in the digital shift-add, which is why the ADC
        range is the column weight-magnitude sum and not the full word.
        """
        xq = np.asarray(xq)
        fs = np.abs(Wt).sum(axis=0) * float(fs_scale)
        acc = None
        for b in range(nbits):
            xb = ((xq.astype(int) >> b) & 1).astype(float)
            term = (2.0 ** b) * self.mac(xb, Wt, dvt_p, dvt_n, fs, quantise)
            acc = term if acc is None else acc + term
        return acc


def calibrate_gamma(rows, macs_spice, Ion, model_wo_gamma):
    """Least-squares gamma from the ngspice gain-compression scaling data."""
    from scipy.optimize import least_squares

    def r(p):
        g = np.exp(p[0])
        return np.array([m.mac_raw_with_gamma(g) for m in model_wo_gamma]) - macs_spice

    s = least_squares(r, [np.log(100.0)], method='trf', max_nfev=500)
    return float(np.exp(s.x[0]))
