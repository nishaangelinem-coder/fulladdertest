#!/usr/bin/env python3
"""exp2_array.py  --  Section V-B/V-D: ngspice differential macro.

Regenerates Fig. 12 and the R10-R12 results.

  R10  8x8 MAC transfer over random signed patterns: R^2, INL, compression
  R11  settling to 0.5 LSB
  R12  array-size limit: gain compression and INL vs. rows, against a
       0.5 LSB budget
  R12b Monte Carlo MAC error at the CIM cell's sigma_VT

All of this is a real ngspice-42 run on the generated netlist, not a
behavioural surrogate.  The point of the exercise is that the shared source
line makes compression *superlinear* in Hamming weight, which is only visible
with distributed parasitics.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

from fefet.mos import EKVChannel
from fefet import spice

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
FIG = os.path.join(R, 'figures')
VREAD, VBLR, TINT = 0.45, 0.30, 0.4e-9


def load():
    c = json.load(open(os.path.join(R, 'cimcell.json')))
    ch = EKVChannel(W=c['W'], L=c['L'], Cox=None, mu0=0.030, n=c['n'],
                    VT0=c['VT0'], lam=c['lam'], theta_mob=c['theta_mob'])
    ch.Ut = c['Ut']
    return np.array(c['LVT']['params']), np.array(c['HVT']['params']), ch, c


def macro(pl, ph, ch, rows, cols, W, dvt=None):
    L, _ = spice.build_macro(pl, ph, ch, rows, cols, VBLR=VBLR)
    spice.place_cells(L, W, rows, cols, dvt)
    return L


def main():
    t0 = time.time(); pl, ph, ch, cfg = load(); out = {}
    Ion = spice.single_cell_Ion(pl, ch, VREAD, VBLR)
    print('== read point: VREAD=%.2f V, VBLR=%.2f V, Tint=%.1f ns ========'
          % (VREAD, VBLR, TINT * 1e9))
    print('   I_on (single cell, no parasitics) = %.4f uA' % (1e6 * Ion))
    out['Ion'] = Ion

    # ---------------- R10: 8x8 transfer ---------------------------------
    print('== R10  8x8 MAC transfer, 24 random signed patterns =========')
    rng = np.random.default_rng(7)
    rows = cols = 8
    Wm = rng.choice([-1, 0, 1], size=(rows, cols))
    pats = rng.integers(0, 2, size=(24, rows))
    L = macro(pl, ph, ch, rows, cols, Wm)
    res, _, txt = spice.run_patterns(L, rows, cols, pats, VREAD)
    open(os.path.join(R, 'spice', 'macro_8x8.cir'), 'w').write(txt)
    ideal = pats @ Wm
    meas = res / Ion
    A = np.vstack([ideal.ravel(), np.ones(ideal.size)]).T
    coef, *_ = np.linalg.lstsq(A, meas.ravel(), rcond=None)
    fit = A @ coef
    ss_res = np.sum((meas.ravel() - fit) ** 2)
    ss_tot = np.sum((meas.ravel() - meas.mean()) ** 2)
    r2 = 1 - ss_res / ss_tot
    inl = np.abs(meas.ravel() - fit).max()
    comp8 = _compression(pl, ph, ch, rows, cols, Ion)
    print('   R^2 = %.8f   INL = %.4f LSB   gain compression = %.3f %%'
          % (r2, inl, 100 * comp8))
    out['r10'] = dict(r2=float(r2), inl=float(inl), gain=float(coef[0]),
                      offset=float(coef[1]), compression=float(comp8),
                      ideal=ideal.tolist(), meas=meas.tolist())

    # ---------------- R11: settling -------------------------------------
    print('== R11  settling ============================================')
    TR = 50e-12                       # word-line ramp
    t, I = spice.run_tran(L, rows, cols, np.ones(rows, int), VREAD,
                          tstop=1.5e-9, tr=TR)
    ts = float('nan')
    if t.size:
        col = I[:, 0]; fin = col[-1]
        band = 0.5 * Ion                              # 0.5 LSB on the column
        out_of_band = np.abs(col - fin) > band
        k = int(np.max(np.nonzero(out_of_band)[0])) + 1 if out_of_band.any() else 0
        # settling is measured from the end of the word-line ramp
        ts = float(max(t[min(k, t.size - 1)] - TR, 0.0))
        print('   settle to 0.5 LSB after the WL ramp: %.1f ps '
              '(Tint = %.0f ps -> %.0fx margin)'
              % (ts * 1e12, TINT * 1e12, TINT / max(ts, 1e-13)))
    out['r11'] = dict(t_settle=ts, Tint=TINT)

    # ---------------- R12: array-size limit -----------------------------
    print('== R12  array-size limit ====================================')
    heights = [8, 16, 32, 64, 96, 128]
    comp, inls = [], []
    for nr in heights:
        c = _compression(pl, ph, ch, nr, 4, Ion)
        Wm2 = rng.choice([-1, 0, 1], size=(nr, 4))
        pt = rng.integers(0, 2, size=(20, nr))
        L2 = macro(pl, ph, ch, nr, 4, Wm2)
        r2m, _, _ = spice.run_patterns(L2, nr, 4, pt, VREAD)
        idl = pt @ Wm2; ms = r2m / Ion
        A2 = np.vstack([idl.ravel(), np.ones(idl.size)]).T
        cf, *_ = np.linalg.lstsq(A2, ms.ravel(), rcond=None)
        il = float(np.abs(ms.ravel() - A2 @ cf).max())
        comp.append(c); inls.append(il)
        print('   rows=%3d  compression=%.3f %%   INL=%.4f LSB' % (nr, 100 * c, il))
    k = np.searchsorted(inls, 0.5)
    rmax = (np.interp(0.5, inls, heights) if inls[-1] > 0.5 else float(heights[-1]))
    print('   -> 0.5 LSB INL budget supports approximately %.0f rows per column'
          % rmax)
    out['r12'] = dict(heights=heights, compression=comp, inl=inls, rows_max=float(rmax))

    # ---------------- R12b: Monte Carlo MAC error -----------------------
    print('== R12b Monte Carlo MAC error ===============================')
    dv = json.load(open(os.path.join(R, 'device.json')))
    sVT = dv['r7_cim']['sigma_VT_LVT']
    nr, nc, ninst = 64, 4, 24
    errs = []
    for q in range(ninst):
        rg = np.random.default_rng(1000 + q)
        Wm3 = rg.choice([-1, 0, 1], size=(nr, nc))
        pt = rg.integers(0, 2, size=(8, nr))
        d = rg.normal(0.0, sVT, size=(nr, nc, 2))
        L3 = macro(pl, ph, ch, nr, nc, Wm3, dvt=d)
        m, _, _ = spice.run_patterns(L3, nr, nc, pt, VREAD)
        L4 = macro(pl, ph, ch, nr, nc, Wm3)
        m0, _, _ = spice.run_patterns(L4, nr, nc, pt, VREAD)
        errs.append(((m - m0) / Ion).ravel())
    errs = np.concatenate(errs)
    print('   sigma_VT = %.1f mV -> MAC error %.3f LSB rms, %.3f LSB @99.9%%'
          % (1e3 * sVT, errs.std(), np.percentile(np.abs(errs), 99.9)))
    ir = _ir_only_error(pl, ph, ch, nr, nc, Ion)
    print('   IR-drop-only MAC error (no threshold scatter) = %.3f LSB rms' % ir)

    # Analytic cross-check.  Each active non-zero weight contributes one on-cell
    # whose current is scaled by exp(-s dVT); to first order the per-cell
    # relative dispersion is s*sigma_VT and the errors are independent, so
    #      MAC error [LSB] = sqrt(N_on) * s * sigma_VT ,
    #      N_on = rows * P(activation) * P(weight != 0) = rows * 0.5 * 2/3 .
    # Any reported MAC error must sit on this line; if it does not, either the
    # quoted sigma_VT, the quoted log-slope, or the activation density is not
    # the one that produced it.
    rp = json.load(open(os.path.join(R, 'readpoint.json')))
    s_slope = rp['s_at_0p45']
    n_on = nr * 0.5 * (2.0 / 3.0)
    pred = np.sqrt(n_on) * s_slope * sVT
    print('   analytic check: sqrt(N_on=%.1f) x s(%.2f /V) x sigma_VT(%.1f mV)'
          ' = %.3f LSB  (measured %.3f LSB, ratio %.2f)'
          % (n_on, s_slope, 1e3 * sVT, pred, errs.std(), errs.std() / pred))
    out['r12b'] = dict(sigma_VT=float(sVT), rms=float(errs.std()),
                       p999=float(np.percentile(np.abs(errs), 99.9)),
                       ir_only_rms=float(ir), rows=nr, s_slope=float(s_slope),
                       n_on=float(n_on), analytic_rms=float(pred),
                       ratio=float(errs.std() / pred))

    _fig12(out, Ion)
    with open(os.path.join(R, 'array.json'), 'w') as fh:
        json.dump(out, fh, indent=2)
    print('\nwall time %.1f s' % (time.time() - t0))
    return out


def _compression(pl, ph, ch, rows, cols, Ion):
    """1 - I(all rows on)/(N I_on) with every weight = +1."""
    W = np.ones((rows, cols), int)
    L = macro(pl, ph, ch, rows, cols, W)
    res, _, _ = spice.run_patterns(L, rows, cols, [np.ones(rows, int)], VREAD)
    return float(1.0 - res[0, 0] / (rows * Ion))


def _ir_only_error(pl, ph, ch, rows, cols, Ion):
    """Deviation from the ideal linear MAC with no threshold scatter at all."""
    rg = np.random.default_rng(99)
    W = rg.choice([-1, 0, 1], size=(rows, cols))
    pt = rg.integers(0, 2, size=(16, rows))
    L = macro(pl, ph, ch, rows, cols, W)
    m, _, _ = spice.run_patterns(L, rows, cols, pt, VREAD)
    idl = pt @ W
    A = np.vstack([idl.ravel(), np.ones(idl.size)]).T
    cf, *_ = np.linalg.lstsq(A, (m / Ion).ravel(), rcond=None)
    return float(np.std((m / Ion).ravel() - A @ cf))


def _fig12(out, Ion):
    fig, ax = plt.subplots(1, 3, figsize=(13.2, 3.8))
    idl = np.array(out['r10']['ideal']).ravel()
    ms = np.array(out['r10']['meas']).ravel()
    ax[0].plot(idl, ms, 'o', ms=4, mfc='none')
    xx = np.array([idl.min(), idl.max()])
    ax[0].plot(xx, out['r10']['gain'] * xx + out['r10']['offset'], 'k-', lw=.9)
    ax[0].set_xlabel('ideal MAC'); ax[0].set_ylabel('ngspice MAC (LSB)')
    ax[0].set_title('(a) 8x8 transfer, $R^2$ = %.6f' % out['r10']['r2'])
    ax[1].plot(out['r12']['heights'], 100 * np.array(out['r12']['compression']), 'o-')
    ax[1].set_xlabel('active rows'); ax[1].set_ylabel('gain compression (%)')
    ax[1].set_title('(b) shared-SL compression')
    ax[2].plot(out['r12']['heights'], out['r12']['inl'], 's-')
    ax[2].axhline(0.5, color='k', ls=':', label='0.5 LSB budget')
    ax[2].set_xlabel('array height (rows)'); ax[2].set_ylabel('INL (LSB)')
    ax[2].set_title('(c) INL vs. array height'); ax[2].legend()
    for a in ax:
        a.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig12_macro.png'), dpi=170)


if __name__ == '__main__':
    main()
