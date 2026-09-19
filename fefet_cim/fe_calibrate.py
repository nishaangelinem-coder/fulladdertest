#!/usr/bin/env python3
"""fe_calibrate.py  --  Section III: staged extraction from surrogate data.

Regenerates Table I and Fig. 3.

    stage 0  leakage de-embedding       J = g sinh(E/E_pf)
    stage 1  kinetics                   Ea0, sigma_Ea, tau0, alpha, beta
    stage 2  loop scale                 Psw, eps_FE
    stage 3  joint refine               all seven

The 3.0 V loop family is held out and never enters any objective.
An ablation re-runs the whole flow with de-embedding disabled, which is the
control for the claim that the leakage step is load-bearing.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from fefet.const import THETA_REF, LEAK_REF
from fefet import kmc, extract
from fefet.extract import PNAMES

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
NPTS = 601
FIT_AMPS = (3.5, 4.0)
HOLDOUT = (3.0,)


def run(seed=2024, ablate=True):
    t0 = time.time()
    print('[1/5] generating surrogate KMC dataset (4096 hysterons, bench artefacts)')
    PULSE_AMPS = (1.25, 1.45, 1.65, 1.85, 2.10, 2.40, 2.80)
    ds = kmc.make_dataset(THETA_REF, LEAK_REF, seed=seed,
                          pulse_amps=PULSE_AMPS, n_tp=15, npts=NPTS)
    t_fe = ds['t_fe']

    # Irreducible stochastic floor of the surrogate: a second, independent
    # realisation of the *same* reference model.  No identified model can score
    # below this, so the held-out NRMSE is only interpretable against it.
    ds2 = kmc.make_dataset(THETA_REF, LEAK_REF, seed=seed + 51197,
                           pulse_amps=PULSE_AMPS, n_tp=15, npts=NPTS)

    print('[2/5] stage 0: leakage fit')
    leak = extract.fit_leakage(*ds['leak'])
    print('       g   = %.4e S/m^2  (ref %.3e, %+.2f %%)'
          % (leak['g'], LEAK_REF['g'], 100 * (leak['g'] / LEAK_REF['g'] - 1)))
    print('       Epf = %.4e V/m    (ref %.3e, %+.2f %%)'
          % (leak['Epf'], LEAK_REF['Epf'], 100 * (leak['Epf'] / LEAK_REF['Epf'] - 1)))

    loops_raw = ds['loops']
    dee = lambda LL: {k: (V, extract.deembed(V, D, t_fe, k[1], leak['g'],
                                             leak['Epf'], NPTS))
                      for k, (V, D) in LL.items()}
    loops, loops2 = dee(loops_raw), dee(ds2['loops'])
    ho = {k: v for k, v in loops.items() if k[0] in HOLDOUT}
    ho2 = {k: v for k, v in loops2.items() if k[0] in HOLDOUT}
    floor = extract.noise_floor(None, ho, ho2, THETA_REF['Psw']) / np.sqrt(2.0)
    print('       irreducible surrogate floor (held-out) = %.4f %% of 2Psw'
          % (100 * floor))

    print('[3/5] stage 1: kinetics')
    kin, prmse = extract.fit_kinetics(ds['pulses'], t_fe)
    print('       switched-fraction RMSE = %.4f' % prmse)

    print('[4/5] stage 2 + 3: scale, then joint refine')
    sc = extract.fit_scale(loops, kin, t_fe, NPTS, FIT_AMPS)
    th0 = dict(kin, **sc)
    th = extract.joint_refine(loops, ds['pulses'], th0, t_fe, NPTS, FIT_AMPS)

    nrmse_ho = extract.loop_nrmse(th, loops, t_fe, NPTS, HOLDOUT)
    nrmse_fit = extract.loop_nrmse(th, loops, t_fe, NPTS, FIT_AMPS)
    prmse_f = float(np.sqrt(np.mean(extract._pulse_resid(th, ds['pulses'], t_fe) ** 2)))

    print('\n--- conditioning of the identified set ---')
    diag = extract.ridge_diagnostics(th, loops, ds['pulses'], t_fe, NPTS, FIT_AMPS)
    print('  cond(J^T J) = %.3e   effective rank = %d / %d'
          % (diag['cond'], diag['eff_rank'], len(diag['keys'])))
    print('  1-sigma on ln p: ' + '  '.join(
        '%s=%.3f' % (k, v) for k, v in zip(diag['keys'], diag['sigma_ln'])))
    Eg = np.linspace(1.2e8, 3.0e8, 60)
    dlt, _, _ = extract.tau_trajectory_error(th, THETA_REF, Eg)
    print('  |d ln tau(E)| over the fitted window 1.2--3.0 MV/cm: '
          'max %.3f  rms %.3f  (i.e. tau matched to %.1f %% rms)'
          % (dlt.max(), np.sqrt(np.mean(dlt ** 2)),
             100 * (np.exp(np.sqrt(np.mean(dlt ** 2))) - 1)))

    print('\n[5/5] ablation: no leakage de-embedding')
    nrmse_abl = float('nan')
    if ablate:
        sc_a = extract.fit_scale(loops_raw, kin, t_fe, NPTS, FIT_AMPS)
        th_a = extract.joint_refine(loops_raw, ds['pulses'], dict(kin, **sc_a),
                                    t_fe, NPTS, FIT_AMPS)
        nrmse_abl = extract.loop_nrmse(th_a, loops_raw, t_fe, NPTS, HOLDOUT)

    # ---------------- Table I -------------------------------------------
    ref = dict(THETA_REF)
    rows = []
    for k in PNAMES:
        e = 100.0 * abs(th[k] / ref[k] - 1.0)
        rows.append((k, th[k], ref[k], e))
    rows.append(('g', leak['g'], LEAK_REF['g'], 100 * abs(leak['g'] / LEAK_REF['g'] - 1)))
    rows.append(('Epf', leak['Epf'], LEAK_REF['Epf'],
                 100 * abs(leak['Epf'] / LEAK_REF['Epf'] - 1)))

    print('\nTABLE I  PARAMETER RECOVERY')
    print('  %-8s %14s %14s %9s' % ('param', 'extracted', 'reference', 'error'))
    for k, a, b, e in rows:
        print('  %-8s %14.4e %14.4e %8.2f %%' % (k, a, b, e))
    print('\n  held-out (3.0 V) loop NRMSE     = %.4f %% of 2Psw' % (100 * nrmse_ho))
    print('  in-fit  (3.5/4.0 V) loop NRMSE  = %.4f %%' % (100 * nrmse_fit))
    print('  switched-fraction RMSE          = %.4f' % prmse_f)
    print('  irreducible stochastic floor    = %.4f %%   (4096-hysteron KMC)'
          % (100 * floor))
    print('  excess over floor               = %.2fx' % (nrmse_ho / floor))
    if ablate:
        print('  held-out NRMSE, no de-embedding = %.4f %%   <-- ablation'
              % (100 * nrmse_abl))
    print('  wall time %.1f s' % (time.time() - t0))

    # ---------------- Fig. 3 --------------------------------------------
    fig, ax = plt.subplots(1, 3, figsize=(13.2, 3.9))
    for f, c in zip((1e3, 1e4, 1e5), ('C0', 'C1', 'C2')):
        V, D = loops[(4.0, f)]
        ax[0].plot(V[::9], D[::9] * 1e2, 'o', ms=3.2, mfc='none', color=c,
                   label='KMC %g kHz' % (f / 1e3))
        Vm, Dm = extract.nls_loop(th, 4.0, f, t_fe, npts=NPTS)
        ax[0].plot(Vm, Dm * 1e2, '-', lw=1.4, color=c)
    ax[0].set_xlabel('$V$ (V)'); ax[0].set_ylabel(r'$D$ ($\mu$C/cm$^2$)')
    ax[0].set_title('(a) de-embedded $D$\u2013$V$ loops, 4 V')
    ax[0].legend(fontsize=7)
    ax[0].grid(alpha=.3)

    from fefet.nls import NLSFilm
    film = NLSFilm(th, Nd=32)
    for i, (A, (tps, xs)) in enumerate(ds['pulses'].items()):
        c = 'C%d' % i
        ax[1].semilogx(tps, xs, 'o', ms=4, mfc='none', color=c, label='%.2f V' % A)
        tg = np.logspace(-9.4, -3.6, 160)
        ax[1].semilogx(tg, [film.switched_fraction(A / t_fe, t) for t in tg], '-',
                       lw=1.3, color=c)
    ax[1].set_xlabel('$t_p$ (s)'); ax[1].set_ylabel('switched fraction')
    ax[1].set_title('(b) pulse switching'); ax[1].legend(fontsize=7); ax[1].grid(alpha=.3)

    names = [r[0] for r in rows]
    errs = [r[3] for r in rows]
    ax[2].bar(range(len(names)), errs, color=['C3' if e > 5 else 'C0' for e in errs])
    ax[2].set_xticks(range(len(names)))
    ax[2].set_xticklabels([n.replace('_', r'\_') for n in names], rotation=45, fontsize=8)
    ax[2].set_ylabel('|error| (%)'); ax[2].set_title('(c) parameter recovery')
    ax[2].grid(alpha=.3, axis='y')
    fig.tight_layout()
    fig.savefig(os.path.join(R, 'figures', 'fig3_calibration.png'), dpi=170)

    out = dict(theta=th, leak=leak, theta_ref=ref, leak_ref=dict(LEAK_REF),
               nrmse_holdout=nrmse_ho, nrmse_fit=nrmse_fit,
               pulse_rmse=prmse_f, nrmse_holdout_no_deembed=nrmse_abl,
               nrmse_floor=floor, excess_over_floor=nrmse_ho / floor,
               cond=diag['cond'], eff_rank=diag['eff_rank'],
               sigma_ln=dict(zip(diag['keys'], diag['sigma_ln'])),
               corr=diag['corr'].tolist(),
               tau_traj_rms_pct=float(100 * (np.exp(np.sqrt(np.mean(dlt ** 2))) - 1)),
               table1=[dict(param=k, extracted=a, reference=b, err_pct=e)
                       for k, a, b, e in rows], seed=seed)
    with open(os.path.join(R, 'calibration.json'), 'w') as fh:
        json.dump(out, fh, indent=2)
    _write_table1(rows, nrmse_ho, prmse_f, nrmse_abl, floor)
    return out


def _write_table1(rows, nrmse_ho, prmse, nrmse_abl, floor):
    lines = ['# Table I -- parameter recovery (reproduction)', '',
             '| Parameter | Extracted | Reference | Error |',
             '|---|---|---|---|']
    fmt = {'Psw': '%.4f', 'sEa': '%.4f', 'alpha': '%.3f', 'beta': '%.3f',
           'eps_fe': '%.2f'}
    for k, a, b, e in rows:
        f = fmt.get(k, '%.4e')
        lines.append('| %s | %s | %s | %.2f %% |' % (k, f % a, f % b, e))
    lines += ['', '- Held-out (3.0 V) loop NRMSE: **%.3f %%** of 2Psw' % (100 * nrmse_ho),
              '- Switched-fraction RMSE: **%.4f**' % prmse,
              '- Held-out NRMSE without leakage de-embedding: **%.3f %%**' % (100 * nrmse_abl),
              '- Irreducible stochastic floor of the 4096-hysteron surrogate: '
              '**%.3f %%** (excess %.2fx)' % (100 * floor, nrmse_ho / floor)]
    with open(os.path.join(R, 'tables', 'table1_parameter_recovery.md'), 'w') as fh:
        fh.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    run()
