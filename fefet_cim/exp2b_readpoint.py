#!/usr/bin/env python3
"""exp2b_readpoint.py  --  Section V-C: read-point design space (Fig. 11).

The cell current dispersion is CV = |d ln I / d V_T| sigma_VT, and the
log-slope falls monotonically as the device moves from moderate into strong
inversion, so accuracy improves monotonically with V_READ while energy grows
roughly in proportion to I_on.  There is no knee.  The consequence is a design
rule, not a design point: the operating point cannot be read off a curve and
must be selected against an explicit MAC error budget.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

from fefet.mos import EKVChannel
from fefet import mor

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
FIG = os.path.join(R, 'figures')
VBLR, TINT, ROWS = 0.30, 0.4e-9, 64


def main():
    c = json.load(open(os.path.join(R, 'cimcell.json')))
    dv = json.load(open(os.path.join(R, 'device.json')))
    sVT = dv['r7_cim']['sigma_VT_LVT']
    p = np.array(c['LVT']['params'])
    ch = EKVChannel(W=c['W'], L=c['L'], n=c['n'], VT0=c['VT0'], lam=c['lam'],
                    theta_mob=c['theta_mob'])
    ch.Ut = c['Ut']

    vr = np.linspace(0.25, 1.20, 96)
    h = 1e-4
    lo = ch.id(mor.vmos_model2(vr - h, p), VBLR)
    hi = ch.id(mor.vmos_model2(vr + h, p), VBLR)
    s = (np.log(hi) - np.log(lo)) / (2 * h)          # |d ln I / d V_T|
    Ion = ch.id(mor.vmos_model2(vr, p), VBLR)
    cv = s * sVT
    # MAC error of a full column: sqrt(N) independent cell errors, in LSB
    mac_err = cv * np.sqrt(ROWS / 2.0)
    e_bl = VBLR * Ion * TINT

    ok = mac_err <= 0.5
    vsel = float(vr[ok][0]) if ok.any() else float('nan')
    out = dict(vread=vr.tolist(), dlnI_dVT=s.tolist(), Ion=Ion.tolist(),
               cv=cv.tolist(), mac_err=mac_err.tolist(),
               e_bitline=e_bl.tolist(), sigma_VT=sVT,
               vread_min_for_half_lsb=vsel,
               s_at_0p45=float(np.interp(0.45, vr, s)),
               Ion_at_0p45=float(np.interp(0.45, vr, Ion)),
               s_range=[float(s.max()), float(s.min())])

    print('== R13  read-point design space =============================')
    print('   |d lnI/dVT| falls %.1f /V -> %.1f /V over VREAD = %.2f..%.2f V'
          % (s.max(), s.min(), vr[0], vr[-1]))
    print('   at VREAD = 0.45 V: s = %.2f /V, I_on = %.3f uA, CV = %.2f %%'
          % (out['s_at_0p45'], 1e6 * out['Ion_at_0p45'],
             100 * np.interp(0.45, vr, cv)))
    print('   MAC error (64 rows) at 0.45 V = %.3f LSB' % np.interp(0.45, vr, mac_err))
    print('   lowest VREAD meeting a 0.5 LSB budget = %.3f V' % vsel)

    fig, ax = plt.subplots(1, 2, figsize=(9.8, 3.8))
    ax[0].plot(vr, 100 * cv, 'C0'); ax[0].set_ylabel('cell current CV (%)', color='C0')
    ax[0].set_xlabel('$V_{READ}$ (V)')
    a2 = ax[0].twinx(); a2.semilogy(vr, Ion * 1e6, 'C3')
    a2.set_ylabel(r'$I_{on}$ ($\mu$A)', color='C3')
    ax[0].set_title('(a) dispersion and on-current'); ax[0].grid(alpha=.3)
    sc = ax[1].scatter(e_bl * 1e15, mac_err, c=vr, cmap='viridis', s=14)
    ax[1].axhline(0.5, color='k', ls=':')
    ax[1].set_xscale('log'); ax[1].set_yscale('log')
    ax[1].set_xlabel('bit-line energy per MAC (fJ)')
    ax[1].set_ylabel('MAC error (LSB)')
    ax[1].set_title('(b) MAC-error / energy Pareto front')
    plt.colorbar(sc, ax=ax[1], label='$V_{READ}$ (V)'); ax[1].grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig11_readpoint.png'), dpi=170)
    with open(os.path.join(R, 'readpoint.json'), 'w') as fh:
        json.dump(out, fh, indent=2)
    return out


if __name__ == '__main__':
    main()
