#!/usr/bin/env python3
"""exp4_validate.py  --  cross-layer consistency checks and sensitivities.

  V1  behavioural macro model vs. ngspice on identical instances
  V2  area / aspect-ratio decoupling (Sec. VI-A)
  V3  sensitivity to the trap-ensemble parameters, which the manuscript does
      not publish; the sign of the trap contribution to the memory window
      depends on them, so this is not an optional check
  V4  Verilog-A module structural check
"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

from fefet.const import THETA_REF
from fefet.device import MFISDevice
from fefet.mos import EKVChannel
from fefet.macro import MacroModel
from fefet import mor, spice

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
FIG = os.path.join(R, 'figures')
VREAD, VBLR, TINT = 0.45, 0.30, 0.4e-9


def theta():
    return json.load(open(os.path.join(R, 'calibration.json')))['theta']


# ------------------------------------------------------------------ V1 ---
def v1_behavioural(n_inst=24, rows=64, cols=4, shape=None, tag=''):
    c = json.load(open(os.path.join(R, 'cimcell.json')))
    a = json.load(open(os.path.join(R, 'array.json')))
    pl, ph = np.array(c['LVT']['params']), np.array(c['HVT']['params'])
    W, L = shape if shape else (c['W'], c['L'])
    ch = EKVChannel(W=W, L=L, n=c['n'], VT0=c['VT0'], lam=c['lam'],
                    theta_mob=c['theta_mob']); ch.Ut = c['Ut']
    Ion = a['Ion'] if shape is None else spice.single_cell_Ion(pl, ch, VREAD, VBLR)
    h = 1e-4
    s = float((np.log(ch.id(mor.vmos_model2(VREAD + h, pl), VBLR)) -
               np.log(ch.id(mor.vmos_model2(VREAD - h, pl), VBLR))) / (2 * h))
    # gamma is re-extracted for each cell shape from its own ngspice
    # compression-vs-rows data; it is a property of the wire and the current,
    # not a universal constant.
    Nr = np.array(a['r12']['heights'], float)
    if shape is None:
        cp = np.array(a['r12']['compression'])
    else:
        cp = np.array([_comp(pl, ph, ch, int(n), 4, Ion) for n in Nr])
    gam = float(np.sum((cp / (1 - cp)) * (Nr * Ion)) / np.sum((Nr * Ion) ** 2))
    gres = float(np.abs(1 - 1 / (1 + gam * Nr * Ion) - cp).max())
    M = MacroModel(Ion, s, gam, TINT, 5)

    d_sp, d_bh = [], []
    for q in range(n_inst):
        rg = np.random.default_rng(500 + q)
        W = rg.choice([-1, 0, 1], size=(rows, cols))
        pt = rg.integers(0, 2, size=(8, rows))
        dv = rg.normal(0.0, 10.8e-3, size=(rows, cols, 2))
        L = spice.build_macro(pl, ph, ch, rows, cols, VBLR=VBLR)[0]
        spice.place_cells(L, W, rows, cols, dv)
        m, _, _ = spice.run_patterns(L, rows, cols, pt, VREAD)
        d_sp.append((m / Ion).ravel())
        d_bh.append(np.array([M.mac_raw(x, W, dv[:, :, 0], dv[:, :, 1])
                              for x in pt]).ravel())
    d_sp, d_bh = np.concatenate(d_sp), np.concatenate(d_bh)
    err = d_bh - d_sp
    return dict(rms=float(np.sqrt(np.mean(err ** 2))), max=float(np.abs(err).max()),
                n=int(err.size), s=s, gamma=gam, Ion=Ion, tag=tag,
                gamma_resid=gres, max_compression=float(cp.max()),
                spice=d_sp.tolist()[:400], behav=d_bh.tolist()[:400])


def _comp(pl, ph, ch, rows, cols, Ion):
    W = np.ones((rows, cols), int)
    L = spice.build_macro(pl, ph, ch, rows, cols, VBLR=VBLR)[0]
    spice.place_cells(L, W, rows, cols)
    r, _, _ = spice.run_patterns(L, rows, cols, [np.ones(rows, int)], VREAD)
    return float(1.0 - r[0, 0] / (rows * Ion))


# ------------------------------------------------------------------ V2 ---
def v2_decoupling():
    """sigma_VT is set by W*L; the read current by W/L.  They are independent."""
    th = theta()
    c = json.load(open(os.path.join(R, 'cimcell.json')))
    pl, ph = np.array(c['LVT']['params']), np.array(c['HVT']['params'])
    shapes = [(200e-9, 200e-9), (140e-9, 286e-9), (100e-9, 400e-9),
              (80e-9, 500e-9), (60e-9, 667e-9)]
    rowsout = []
    for W, L in shapes:
        ch = EKVChannel(W=W, L=L, n=c['n'], VT0=c['VT0'], lam=c['lam'],
                        theta_mob=c['theta_mob']); ch.Ut = c['Ut']
        Ion = spice.single_cell_Ion(pl, ch, VREAD, VBLR)
        inl = _inl_at(pl, ph, ch, 128, 4, Ion)
        rowsout.append(dict(W_nm=W * 1e9, L_nm=L * 1e9, area_um2=W * L * 1e12,
                            WL_ratio=W / L, Ion_uA=1e6 * Ion,
                            E_bl_fJ=1e15 * VBLR * Ion * TINT, inl128=inl))
    b, e = rowsout[0], rowsout[-1]
    fig, ax = plt.subplots(1, 2, figsize=(9.6, 3.7))
    wl = [r['WL_ratio'] for r in rowsout]
    ax[0].loglog(wl, [r['Ion_uA'] for r in rowsout], 'o-')
    ax[0].set_xlabel('$W/L$'); ax[0].set_ylabel(r'$I_{on}$ ($\mu$A)')
    ax[0].set_title(r'(a) current at constant area 0.040 $\mu$m$^2$')
    ax[1].semilogx(wl, [r['inl128'] for r in rowsout], 's-')
    ax[1].axhline(0.5, color='k', ls=':')
    ax[1].set_xlabel('$W/L$'); ax[1].set_ylabel('INL at 128 rows (LSB)')
    ax[1].set_title('(b) IR-drop INL')
    for a_ in ax:
        a_.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig_decoupling.png'), dpi=170)
    return dict(rows=rowsout,
                WL_reduction=b['WL_ratio'] / e['WL_ratio'],
                Ion_reduction=b['Ion_uA'] / e['Ion_uA'],
                energy_reduction=b['E_bl_fJ'] / e['E_bl_fJ'],
                inl_before=b['inl128'], inl_after=e['inl128'])


def _inl_at(pl, ph, ch, rows, cols, Ion):
    rg = np.random.default_rng(4242)
    W = rg.choice([-1, 0, 1], size=(rows, cols))
    pt = rg.integers(0, 2, size=(16, rows))
    L = spice.build_macro(pl, ph, ch, rows, cols, VBLR=VBLR)[0]
    spice.place_cells(L, W, rows, cols)
    m, _, _ = spice.run_patterns(L, rows, cols, pt, VREAD)
    idl = (pt @ W).ravel(); ms = (m / Ion).ravel()
    A = np.vstack([idl, np.ones_like(idl, dtype=float)]).T
    cf, *_ = np.linalg.lstsq(A, ms, rcond=None)
    return float(np.abs(ms - A @ cf).max())


# ------------------------------------------------------------------ V3 ---
def v3_trap_sensitivity():
    """The manuscript gives Eqs. (6)-(9) but not s_max, E_ref, E_fill or
    tau_fill.  The memory window, the retention slope AND the sign of the trap
    contribution all depend on them, so the stated conclusions cannot be
    reproduced from the paper alone."""
    th = theta()
    geom = dict(W=200e-9, L=200e-9)
    rows = []
    for smax in (1e-12, 0.03, 0.06, 0.115, 0.20, 0.30):
        vts = []
        for sgn in (+1, -1):
            d = MFISDevice(th, **geom, trap_kw=dict(smax_total=smax))
            d.write(sgn * 4.5, 100e-9); d.relax(1.0)
            vts.append(d.vt())
        mw1 = vts[1] - vts[0]
        vts10 = []
        for sgn in (+1, -1):
            d = MFISDevice(th, T=358.0, **geom, trap_kw=dict(smax_total=smax))
            d.write(sgn * 4.5, 100e-9); d.relax(3.1536e8)
            vts10.append(d.vt())
        rows.append(dict(smax=smax, MW_1s=mw1, MW_10yr=vts10[1] - vts10[0],
                         closure_mV_dec=1e3 * (mw1 - (vts10[1] - vts10[0])) / 8.5))
    fig, ax = plt.subplots(figsize=(5.2, 3.7))
    sm = [r['smax'] for r in rows]
    ax.plot(sm, [r['MW_1s'] for r in rows], 'o-', label='MW (1 s)')
    ax.plot(sm, [r['MW_10yr'] for r in rows], 's--', label='MW (10 yr, 358 K)')
    ax.set_xlabel(r'trap capacity $s_{max}$ (C/m$^2$)  [not published]')
    ax.set_ylabel('MW (V)'); ax.legend(); ax.grid(alpha=.3)
    ax.set_title('Sensitivity to the unpublished trap parameters')
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig_trap_sensitivity.png'), dpi=170)
    return rows


# ------------------------------------------------------------------ V4 ---
def v4_verilog_a():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     'verilog_a', 'fefet_nls.va')
    src = open(p).read()
    checks = dict(
        module=bool(re.search(r'^\s*module\s+fefet_nls', src, re.M)),
        endmodule='endmodule' in src,
        disciplines="`include \"disciplines.vams\"" in src,
        analog_block=bool(re.search(r'analog\s+begin', src)),
        internal_node=bool(re.search(r'electrical\s+fi;', src)),
        contribs=len(re.findall(r'<\+', src)),
        params=len(re.findall(r'^\s*parameter\s+real', src, re.M)),
        balanced_begin_end=len(re.findall(r'\bbegin\b', src)) ==
                           len(re.findall(r'\bend\b(?!module)', src)),
        compiled=False,
    )
    return checks


def main():
    t0 = time.time(); out = {}
    print('== V1  behavioural macro model vs. ngspice ==================')
    for tag, shp in (('200x200 nm cell', None), ('60x667 nm reshaped cell',
                                                 (60e-9, 667e-9))):
        r = v1_behavioural(shape=shp, tag=tag)
        out['v1_' + ('base' if shp is None else 'reshaped')] = r
        print('   %-24s I_on=%6.3f uA  gamma=%7.1f /A  max compression %5.1f %%'
              % (tag, 1e6 * r['Ion'], r['gamma'], 100 * r['max_compression']))
        print('   %-24s compression-law residual %.2f %%  ->  behavioural vs '
              'ngspice: %.4f LSB rms, %.4f LSB max (%d MACs)'
              % ('', 100 * r['gamma_resid'], r['rms'], r['max'], r['n']))
    out['v1'] = out['v1_base']
    print('== V2  area / aspect-ratio decoupling =======================')
    out['v2'] = v2_decoupling()
    for r in out['v2']['rows']:
        print('   %3.0f x %3.0f nm  W/L=%6.4f  I_on=%7.3f uA  E_bl=%.4f fJ  INL@128=%.3f LSB'
              % (r['W_nm'], r['L_nm'], r['WL_ratio'], r['Ion_uA'],
                 r['E_bl_fJ'], r['inl128']))
    print('   W/L cut %.1fx -> I_on cut %.1fx, bit-line energy cut %.1fx, '
          'INL@128 %.2f -> %.2f LSB'
          % (out['v2']['WL_reduction'], out['v2']['Ion_reduction'],
             out['v2']['energy_reduction'], out['v2']['inl_before'],
             out['v2']['inl_after']))
    print('== V3  sensitivity to unpublished trap parameters ===========')
    out['v3'] = v3_trap_sensitivity()
    for r in out['v3']:
        print('   s_max=%.3f C/m^2 : MW(1s)=%.3f V  MW(10yr)=%.3f V  closure=%.0f mV/dec'
              % (r['smax'], r['MW_1s'], r['MW_10yr'], r['closure_mV_dec']))
    print('== V4  Verilog-A structural check ===========================')
    out['v4'] = v4_verilog_a()
    for k, v in out['v4'].items():
        print('   %-20s %s' % (k, v))
    print('   NOTE: no OpenVAF/OSDI compiler is available here, so the module')
    print('         is NOT compiled or co-simulated -- same limitation the')
    print('         manuscript declares in Sec. VII-C.')
    with open(os.path.join(R, 'validate.json'), 'w') as fh:
        json.dump(out, fh, indent=2)
    print('\nwall time %.1f s' % (time.time() - t0))
    return out


if __name__ == '__main__':
    main()
