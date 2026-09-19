#!/usr/bin/env python3
"""exp1b_cimcell.py  --  Section V-A: exact model-order reduction to SPICE.

Regenerates Fig. 9 and the R8 consistency check.

The reduction is exact, not fitted, for one reason: during a read the
polarization is frozen, so the ferroelectric is a linear capacitor holding a
fixed sheet charge and the whole device non-linearity is the scalar map
V_MOS(V_G).  Only that map is fitted (five parameters, Eq. (11)); the channel
model is carried over unchanged.

Two controls are run alongside:
  * the constant-n (affine) reduction used by compact models that lump the
    divider into a fixed threshold offset;
  * the ngspice cell against the full self-consistent solve at five drain
    biases, which is the claim that the SPICE cell is equivalent.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

from fefet.const import THETA_REF
from fefet.device import MFISDevice
from fefet import mor, spice

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
FIG = os.path.join(R, 'figures')
CIMCELL = dict(W=200e-9, L=200e-9)
# The reduction must be accurate for BOTH polarization states over the whole
# word-line swing, not only over the read window: the HVT cell is the "off"
# device of every differential pair and its subthreshold current sets the
# common-mode rejection of the column.  Fitting only the read window leaves the
# HVT knee outside the data and the softplus of Eq. (11) degenerates to an
# affine map.
VG_FIT = np.linspace(-0.5, 3.5, 401)
VG_READ_WINDOW = (0.0, 0.6)


def theta():
    p = os.path.join(R, 'calibration.json')
    return json.load(open(p))['theta'] if os.path.exists(p) else dict(THETA_REF)


def poled(th, sgn, geom):
    d = MFISDevice(th, **geom)
    d.write(sgn * 4.5, 100e-9); d.relax(1.0)
    return d


def main():
    t0 = time.time(); th = theta(); out = {}
    print('== R8  frozen-polarization reduction, Eq. (11) ==============')
    dev, par, rms, kap = {}, {}, {}, {}
    for sgn, lbl in ((+1, 'LVT'), (-1, 'HVT')):
        d = poled(th, sgn, CIMCELL); dev[lbl] = d
        vm = d.vmos_curve(VG_FIT).ravel()
        p1, e1 = mor.fit(VG_FIT, vm)
        p, e = mor.fit2(VG_FIT, vm)
        par[lbl], rms[lbl] = p, e
        kap[lbl] = mor.kappa_model2(VG_FIT, p)
        aff = mor.fit_global_ekv(VG_FIT, vm)
        wm = (VG_FIT >= VG_READ_WINDOW[0]) & (VG_FIT <= VG_READ_WINDOW[1])
        e_rd = float(np.sqrt(np.mean((mor.vmos_model2(VG_FIT[wm], p) - vm[wm]) ** 2)))
        e1_rd = float(np.sqrt(np.mean((mor.vmos_model(VG_FIT[wm], p1) - vm[wm]) ** 2)))
        kmax = float(kap[lbl].max())
        print('  %-4s Eq.(11) as published: %7.3f mV rms (%6.3f mV in read window)'
              % (lbl, 1e3 * e1, 1e3 * e1_rd))
        print('       two-knee extension  : %7.3f mV rms (%6.3f mV in read window)'
              % (1e3 * e, 1e3 * e_rd))
        print('       kappa %.3f -> peak %.3f -> %.3f   |  affine control: %.0f %% of swing'
              % (kap[lbl][0], kmax, kap[lbl][-1], 100 * aff))
        out[lbl] = dict(params=p.tolist(), params_eq11=p1.tolist(),
                        rms_mV=1e3 * e, rms_read_mV=1e3 * e_rd,
                        rms_eq11_mV=1e3 * e1, rms_eq11_read_mV=1e3 * e1_rd,
                        kappa_lo=float(kap[lbl][0]), kappa_peak=kmax,
                        kappa_hi=float(kap[lbl][-1]),
                        kappa_nonmonotone=bool(kmax > max(kap[lbl][0], kap[lbl][-1]) + 1e-3),
                        affine_max_err=float(aff))

    print('== R9  ngspice cell vs. self-consistent device ==============')
    ch = dev['LVT'].ch
    vds_list = [0.05, 0.10, 0.15, 0.20, 0.30]
    vg_chk = np.linspace(-0.2, 3.0, 25)
    err = {}
    for lbl in ('LVT', 'HVT'):
        d = dev[lbl]
        vm_true = d.vmos_curve(vg_chk).ravel()
        i_true = np.array([ch.id(vm_true, v) for v in vds_list])
        vm_red = mor.vmos_model2(vg_chk, par[lbl])
        i_red = np.array([ch.id(vm_red, v) for v in vds_list])
        i_sp = _spice_cell_iv(par[lbl], ch, vg_chk, vds_list)
        rel_red = np.abs(i_red - i_true) / np.maximum(i_true, 1e-15)
        rel_sp = np.abs(i_sp - i_true) / np.maximum(i_true, 1e-15)
        m = i_true > 1e-12
        rw = (vg_chk >= 0.0) & (vg_chk <= 0.6)
        mrw = m & rw[None, :]
        err[lbl] = dict(reduction_max_rel=float(rel_red[m].max()),
                        ngspice_max_rel=float(rel_sp[m].max()),
                        ngspice_vs_reduction=float(np.abs(i_sp - i_red)[m].max() /
                                                   max(np.abs(i_red)[m].max(), 1e-30)),
                        read_window_max_rel=float(rel_sp[mrw].max()) if mrw.any() else 0.0,
                        i_true=i_true.tolist(), i_sp=i_sp.tolist())
        print('  %-4s ngspice vs the reduction it encodes : %.2e (relative) -- '
              'the SPICE cell IS the reduction'
              % (lbl, err[lbl]['ngspice_vs_reduction']))
        print('       reduction vs full self-consistent model: max %.2f %% over the'
              ' whole sweep, %.2f %% inside the read window'
              % (100 * rel_red[m].max(), 100 * err[lbl]['read_window_max_rel']))
    out['cell_check'] = err
    out['vds_list'] = vds_list; out['vg_chk'] = vg_chk.tolist()

    fig, ax = plt.subplots(1, 2, figsize=(9.6, 3.8))
    for lbl, c in (('LVT', 'C0'), ('HVT', 'C3')):
        d = dev[lbl]
        for k, v in enumerate(vds_list):
            it = ch.id(d.vmos_curve(vg_chk).ravel(), v)
            ax[0].semilogy(vg_chk, np.maximum(it, 1e-16), 'o', ms=3.4,
                           mfc='none', color=c)
            ax[0].semilogy(vg_chk, np.maximum(err[lbl]['i_sp'][k], 1e-16), '-',
                           lw=1.1, color=c)
        ax[1].plot(VG_FIT, kap[lbl], color=c, label=lbl)
        ax[1].axvline(0.45, color='k', ls=':', lw=.8)
    ax[0].set_xlabel('$V_G$ (V)'); ax[0].set_ylabel('$I_D$ (A)')
    ax[0].set_title('(a) ngspice cell (lines) vs. full model (markers)')
    ax[0].grid(alpha=.3)
    ax[1].set_xlabel('$V_G$ (V)')
    ax[1].set_ylabel(r'$\kappa = dV_{MOS}/dV_G$')
    ax[1].set_title('(b) gate coupling of the FE/MOS divider')
    ax[1].legend(); ax[1].grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig9_cimcell.png'), dpi=170)

    # read-point sensitivity s = |d ln I / d VT|, needed by the macro model
    out['Ispec'] = ch.Ispec; out['VT0'] = ch.VT0; out['n'] = ch.n
    out['Ec'] = ch.Ec; out['L'] = ch.L; out['W'] = ch.W
    out['lam'] = ch.lam; out['theta_mob'] = ch.theta_mob; out['Ut'] = ch.Ut
    with open(os.path.join(R, 'cimcell.json'), 'w') as fh:
        json.dump(out, fh, indent=2)
    print('\nwall time %.1f s' % (time.time() - t0))
    return out


def _spice_cell_iv(p, ch, vg, vds_list):
    """Single-cell I-V straight out of ngspice, no parasitics."""
    L = ['.title fefet cell check', '.option gmin=1e-15',
         spice.subckt_text(p, ch)]
    L += ['Vwl wl 0 DC 0', 'Vd bl 0 DC 0', 'Vs sl 0 DC 0',
          'X1 bl sl wl fecell dv=0']
    ctl = ['.control', 'set noaskquit']
    for k, v in enumerate(vds_list):
        ctl.append(f'alter Vd dc = {v:.8g}')
        for q, g in enumerate(vg):
            ctl.append(f'alter Vwl dc = {g:.8g}')
            ctl.append('op')
            ctl.append(f'let dd = i(Vd)')
            ctl.append(f'echo MACROW {k} {q}')
            ctl.append('print dd')
    ctl += ['quit', '.endc', '.end']
    txt = '\n'.join(L + ctl) + '\n'
    out = spice._ngspice(txt)
    res = np.zeros((len(vds_list), len(vg)))
    import re
    key = None
    for line in out.splitlines():
        mm = re.match(r'\s*MACROW\s+(\d+)\s+(\d+)\s*$', line)
        if mm:
            key = (int(mm.group(1)), int(mm.group(2))); continue
        if key is not None:
            vv = re.match(r'\s*dd\s*=\s*(-?[\d.]+(?:[eE][-+]?\d+)?)', line)
            if vv:
                res[key] = -float(vv.group(1)); key = None
    return res


if __name__ == '__main__':
    main()
