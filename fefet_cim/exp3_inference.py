#!/usr/bin/env python3
"""exp3_inference.py  --  Section VI: system-level results.

Regenerates Table III, Table IV and Fig. 14, and the area/aspect-ratio
decoupling of Sec. VI-A.

Workload: UCI Optical Recognition of Handwritten Digits (1797 samples, 8x8
pixels, as distributed with scikit-learn), bias-free 64-32-10 MLP, ternary
weights trained with a straight-through estimator, 4-bit activations applied
bit-serially.  Layer 1 occupies one 64x32 differential tile and layer 2 one
32x10 tile, both inside the INL-validated array size.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

from fefet.mos import EKVChannel
from fefet.macro import MacroModel
from fefet import mor, spice, energy, nn

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
FIG = os.path.join(R, 'figures'); TAB = os.path.join(R, 'tables')
VREAD, VBLR, TINT, ROWS, COLS = 0.45, 0.30, 0.4e-9, 64, 32


def load_macro():
    """Calibrate the behavioural macro model against the ngspice macro."""
    c = json.load(open(os.path.join(R, 'cimcell.json')))
    arr = json.load(open(os.path.join(R, 'array.json')))
    pl = np.array(c['LVT']['params'])
    ch = EKVChannel(W=c['W'], L=c['L'], n=c['n'], VT0=c['VT0'], lam=c['lam'],
                    theta_mob=c['theta_mob']); ch.Ut = c['Ut']
    Ion = arr['Ion']
    h = 1e-4
    s = float((np.log(ch.id(mor.vmos_model2(VREAD + h, pl), VBLR)) -
               np.log(ch.id(mor.vmos_model2(VREAD - h, pl), VBLR))) / (2 * h))
    # gamma from the ngspice compression-vs-rows scaling: 1 - 1/(1+gamma N Ion)
    Nr = np.array(arr['r12']['heights'], dtype=float)
    cp = np.array(arr['r12']['compression'], dtype=float)
    gam = float(np.sum((cp / (1 - cp)) * (Nr * Ion)) / np.sum((Nr * Ion) ** 2))
    resid = np.abs(1 - 1 / (1 + gam * Nr * Ion) - cp).max()
    return pl, ch, Ion, s, gam, float(resid), c


def main():
    t0 = time.time()
    pl, ch, Ion, s, gam, gres, cfg = load_macro()
    print('== behavioural macro calibration ============================')
    print('   I_on = %.4f uA   s = |dlnI/dVT| = %.2f /V   gamma = %.1f /A'
          % (1e6 * Ion, s, gam))
    print('   max residual of the compression law vs ngspice = %.2f %%' % (100 * gres))

    X, y = load_digits(return_X_y=True)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=0,
                                          stratify=y)
    # The digits pixels are already non-negative integers on [0, 16].  They are
    # scaled, not standardised: a bias-free positively-homogeneous network
    # cannot absorb a mean shift, and clipping the negative part of a
    # standardised feature would discard half of each pixel's dynamic range.
    Xtr_s = Xtr / 16.0
    Xte_s = Xte / 16.0

    print('== training =================================================')
    fp = _fp32_baseline(Xtr_s, ytr, Xte_s, yte)
    print('   FP32 baseline                              %.2f %%' % (100 * fp))
    model = nn.TernaryMLP(seed=3, abits=4).fit(Xtr_s, ytr, epochs=300, lr=3e-3,
                                               seed=3, verbose=True)
    acc_tern = model.score(Xte_s, yte)
    model.calibrate_activations(Xtr_s)
    print('   ternary weights, float activations         %.2f %%' % (100 * acc_tern))

    rows = []
    rows.append(('FP32 baseline', fp))

    M = lambda b: MacroModel(Ion, s, gam, TINT, b)
    ideal = nn.hw_score(model, Xte_s, yte, M(5), quantise=False)
    rows.append(('Ternary weights, 4-bit activations, ideal cells', ideal))
    a5 = nn.hw_score(model, Xte_s, yte, M(5))
    rows.append(('+ 5-bit ADC', a5))

    dvj = json.load(open(os.path.join(R, 'device.json')))
    sVT_cim = dvj['r7_cim']['sigma_VT_LVT']
    sVT_scl = dvj['r7_scaled']['sigma_VT_LVT']
    a_cim = nn.hw_score(model, Xte_s, yte, M(5), sigma_vt=sVT_cim, seed=11)
    rows.append(('+ sigma_VT = %.1f mV (CIM cell)' % (1e3 * sVT_cim), a_cim))
    a_scl = nn.hw_score(model, Xte_s, yte, M(5), sigma_vt=sVT_scl, seed=11)
    rows.append(('with sigma_VT = %.1f mV (scaled cell)' % (1e3 * sVT_scl), a_scl))

    drift = dvj['r5']['per_T']['358']['dLVT_10yr']
    a_dr = nn.hw_score(model, Xte_s, yte, M(5), sigma_vt=sVT_cim,
                       drift_lvt=drift, seed=11)
    rows.append(('10 yr drift (+%.0f mV), uncalibrated' % (1e3 * drift), a_dr))
    trim = [float(np.exp(-s * drift))] * 2      # one global ADC reference trim
    a_tr = nn.hw_score(model, Xte_s, yte, M(5), sigma_vt=sVT_cim,
                       drift_lvt=drift, ref_trim=trim, seed=11)
    rows.append(('10 yr drift, single global ADC reference recalibration', a_tr))
    a_dg = nn.hw_score(model, Xte_s, yte, M(5), sigma_vt=sVT_cim,
                       drift_lvt=drift, seed=11)
    rows.append(('   (control: post-ADC digital gain only, no reference trim)',
                 a_dg))

    print('== TABLE III  inference accuracy ============================')
    for k, v in rows:
        print('   %-52s %6.2f %%' % (k, 100 * v))

    print('== ADC resolution and sigma_VT sweeps =======================')
    bits = [3, 4, 5, 6, 8]
    SEEDS = (11, 23, 37, 51, 67)
    mean_acc = lambda **kw: float(np.mean([nn.hw_score(model, Xte_s, yte,
                                                       seed=sd, **kw)
                                           for sd in SEEDS]))
    acc_b = [nn.hw_score(model, Xte_s, yte, M(b)) for b in bits]
    acc_bv = [mean_acc(macro=M(b), sigma_vt=sVT_cim) for b in bits]
    for b, a, av in zip(bits, acc_b, acc_bv):
        print('   %d-bit ADC : ideal cells %.2f %%   with sigma_VT %.2f %%'
              % (b, 100 * a, 100 * av))
    svs = [0.0, 5e-3, 10.8e-3, 20e-3, 30e-3, 41e-3, 60e-3]
    # averaged over independent frozen draws: a single draw is not an estimate
    acc_s = [mean_acc(macro=M(5), sigma_vt=(v or None)) for v in svs]
    for v, a in zip(svs, acc_s):
        print('   sigma_VT = %5.1f mV : %.2f %%' % (1e3 * v, 100 * a))

    print('== energy and TOPS/W ========================================')
    area = ch.W * ch.L
    C_wl = energy.wordline_cap(cfg.get('C_fe', 2.656e-2), 4.316e-2, area, COLS)
    e = energy.breakdown(Ion, VBLR, TINT, C_wl, VREAD, COLS, ROWS, 5)
    for k in ('bitline', 'wordline', 'adc', 'digital'):
        print('   %-9s %8.4f fJ  (%5.1f %%)' % (k, 1e15 * e[k], 100 * e['frac'][k]))
    print('   %-9s %8.4f fJ  -> %.0f TOPS/W (1b x 1b)'
          % ('total', 1e15 * e['total'], e['TOPSW']))
    print('   4-bit-activation / ternary-weight MAC: %.2f fJ, %.0f TOPS/W'
          % (1e15 * e['total'] * 4, e['TOPSW'] / 4))
    tab4 = energy.tops_sensitivity(Ion, VBLR, TINT, C_wl, VREAD, COLS, 5)
    print('   TABLE IV  TOPS/W vs ADC FoM and rows per ADC')
    print('     rows |   1 fJ     3 fJ    10 fJ')
    for r, d in tab4.items():
        print('     %4d | %7.0f  %7.0f  %7.0f' % (r, d[1.0], d[3.0], d[10.0]))
    print('   spread across the table: %.1fx' %
          (max(max(d.values()) for d in tab4.values()) /
           min(min(d.values()) for d in tab4.values())))

    # The headline efficiency belongs to the RESHAPED cell of Sec. VI-A, which
    # holds W*L (and therefore sigma_VT, MAC error and memory window) fixed
    # while cutting W/L.  Reported separately so the two are not conflated.
    ch2 = EKVChannel(W=60e-9, L=667e-9, n=ch.n, VT0=ch.VT0, lam=ch.lam,
                     theta_mob=ch.theta_mob); ch2.Ut = ch.Ut
    Ion2 = spice.single_cell_Ion(pl, ch2, VREAD, VBLR)
    e2 = energy.breakdown(Ion2, VBLR, TINT, C_wl, VREAD, COLS, ROWS, 5)
    print('== reshaped cell (60 nm x 667 nm, same 0.040 um^2 area) ======')
    print('   I_on = %.4f uA (%.1fx lower)' % (1e6 * Ion2, Ion / Ion2))
    for k in ('bitline', 'wordline', 'adc', 'digital'):
        print('   %-9s %8.4f fJ  (%5.1f %%)' % (k, 1e15 * e2[k], 100 * e2['frac'][k]))
    print('   %-9s %8.4f fJ  -> %.0f TOPS/W (1b x 1b)'
          % ('total', 1e15 * e2['total'], e2['TOPSW']))
    out_extra = dict(Ion_reshaped=Ion2, energy_reshaped=e2,
                     table4_reshaped=energy.tops_sensitivity(
                         Ion2, VBLR, TINT, C_wl, VREAD, COLS, 5))

    out = dict(table3=[dict(cfg=k, acc=v) for k, v in rows],
               bits=bits, acc_bits=acc_b, acc_bits_var=acc_bv,
               sigma_sweep=svs, acc_sigma=acc_s, energy=e, table4=tab4,
               Ion=Ion, s=s, gamma=gam, gamma_resid=gres, drift=drift,
               sigma_VT_cim=sVT_cim, sigma_VT_scaled=sVT_scl, C_wl=C_wl,
               **out_extra)
    _figs(out); _tables(out)
    with open(os.path.join(R, 'inference.json'), 'w') as fh:
        json.dump(out, fh, indent=2)
    print('\nwall time %.1f s' % (time.time() - t0))
    return out


def _fp32_baseline(Xtr, ytr, Xte, yte):
    from sklearn.neural_network import MLPClassifier
    m = MLPClassifier((32,), max_iter=3000, random_state=0, alpha=1e-3)
    m.fit(Xtr, ytr)
    return float(m.score(Xte, yte))


def _figs(o):
    fig, ax = plt.subplots(1, 3, figsize=(13.2, 3.8))
    ax[0].plot(o['bits'], 100 * np.array(o['acc_bits']), 'o-', label='ideal cells')
    ax[0].plot(o['bits'], 100 * np.array(o['acc_bits_var']), 's--',
               label=r'with $\sigma_{VT}$')
    ax[0].set_xlabel('ADC resolution (bits)'); ax[0].set_ylabel('accuracy (%)')
    ax[0].set_title('(a) ADC resolution'); ax[0].legend()
    ax[1].plot(1e3 * np.array(o['sigma_sweep']), 100 * np.array(o['acc_sigma']), 'o-')
    ax[1].axvline(1e3 * o['sigma_VT_cim'], color='k', ls=':',
                  label=r'0.040 $\mu$m$^2$ cell')
    ax[1].axvline(1e3 * o['sigma_VT_scaled'], color='C3', ls=':',
                  label='scaled cell')
    ax[1].set_xlabel(r'$\sigma_{VT}$ (mV)'); ax[1].set_ylabel('accuracy (%)')
    ax[1].set_title(r'(b) threshold scatter'); ax[1].legend(fontsize=7)
    e = o['energy']
    ks = ['bitline', 'wordline', 'adc', 'digital']
    ax[2].bar(ks, [1e15 * e[k] for k in ks], color=['C0', 'C1', 'C3', 'C2'])
    for i, k in enumerate(ks):
        ax[2].text(i, 1e15 * e[k], ' %.0f%%' % (100 * e['frac'][k]), ha='center',
                   va='bottom', fontsize=8)
    ax[2].set_ylabel('fJ per 1b MAC'); ax[2].set_title('(c) energy breakdown')
    for a in ax:
        a.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig14_inference.png'), dpi=170)


def _tables(o):
    with open(os.path.join(TAB, 'table3_inference.md'), 'w') as fh:
        fh.write('# Table III -- inference accuracy (reproduction)\n\n'
                 '| Configuration | Accuracy |\n|---|---|\n')
        for r in o['table3']:
            fh.write('| %s | %.2f %% |\n' % (r['cfg'], 100 * r['acc']))
    with open(os.path.join(TAB, 'table4_topsw.md'), 'w') as fh:
        fh.write('# Table IV -- TOPS/W (1b x 1b) sensitivity (reproduction)\n\n'
                 '| Rows per ADC | 1 fJ/conv-step | 3 fJ | 10 fJ |\n|---|---|---|---|\n')
        for r, d in o['table4'].items():
            fh.write('| %d | %.0f | %.0f | %.0f |\n' % (r, d[1.0], d[3.0], d[10.0]))


if __name__ == '__main__':
    main()
