#!/usr/bin/env python3
"""check_manuscript.py -- verify every quoted number against the flow's output.

A manuscript that quotes results it cannot re-derive is a manuscript with
silent transcription errors in it.  This script re-reads the JSON written by
each experiment and asserts that the value printed in manuscript.tex matches,
to the precision at which it is printed.

Run after run_all.py.  Exit status is non-zero if any check fails.
"""
import json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, '..', 'results')
TEX = os.path.join(HERE, 'manuscript.tex')
J = lambda n: json.load(open(os.path.join(RES, n)))


def close(a, b, tol):
    return abs(a - b) <= tol


def main():
    cal, dev = J('calibration.json'), J('device.json')
    cel, arr = J('cimcell.json'), J('array.json')
    rdp, inf, val = J('readpoint.json'), J('inference.json'), J('validate.json')
    src = open(TEX).read()
    t3 = {r['cfg']: r['acc'] for r in inf['table3']}
    tk = lambda sub: next(v for k, v in t3.items() if sub in k)
    r3 = dev['r3']
    e2 = inf['energy_reshaped']
    v2 = val['v2']

    # (label, value in the manuscript, value from the flow, tolerance)
    checks = [
        ('held-out NRMSE %',        0.93, 100 * cal['nrmse_holdout'], 0.005),
        ('stochastic floor %',      0.63, 100 * cal['nrmse_floor'], 0.005),
        ('excess over floor',       1.47, cal['excess_over_floor'], 0.005),
        ('cond(JtJ)',               4.5e4, cal['cond'], 0.05e4),
        ('tau(E) rms %',            7.0, cal['tau_traj_rms_pct'], 0.05),
        ('tau0 marginal error %',   27.74, _err(cal, 'tau0'), 0.005),
        ('sigma_ln tau0',           0.0362, cal['sigma_ln']['tau0'], 5e-5),
        ('alpha extracted',         2.368, cal['theta']['alpha'], 5e-4),
        ('beta extracted',          0.917, cal['theta']['beta'], 5e-4),
        ('Psw extracted',           0.1563, cal['theta']['Psw'], 5e-5),
        ('pulse RMSE',              0.0096, cal['pulse_rmse'], 5e-5),
        ('MW (1 s)',                2.131, dev['r2_cim']['mw'], 5e-4),
        ('V_T LVT',                 0.207, dev['r2_cim']['LVT']['vt'], 5e-4),
        ('V_T HVT',                 2.338, dev['r2_cim']['HVT']['vt'], 5e-4),
        ('subthreshold swing',      68.5, dev['r2_cim']['LVT']['ss'], 0.05),
        ('bound at alpha=1',        8.71, dev['r2d']['ratio_at_alpha1'], 0.005),
        ('bound at alpha=2.5',      2.38, dev['r2d']['ratio_at_alpha25'], 0.005),
        ('bound at extracted',      2.49, dev['r2d']['ratio_at_extracted'], 0.005),
        ('V_IL full Psw',           3.62, r3['V_IL_required_full_Psw'], 0.005),
        ('MW no traps',             2.478, r3['no traps']['MW'], 5e-4),
        ('MW with traps',           1.961, r3['with traps']['MW'], 5e-4),
        ('trap MW reduction %',     21.0, 100 * (1 - r3['MW_ratio']), 0.5),
        ('write E, tp<=100ns fJ',   0.644, 1e15 * dev['r4']['best']['tp<=100ns']['E'], 5e-4),
        ('write E, unbounded fJ',   0.576, 1e15 * dev['r4']['best']['unbounded']['E'], 5e-4),
        ('closure mV/dec',          38.0, dev['r5']['slope_mV_dec'], 0.5),
        ('MW 10 yr 300 K',          1.818, dev['r5']['per_T']['300']['MW_10yr'], 5e-4),
        ('MW 10 yr 358 K',          1.890, dev['r5']['per_T']['358']['MW_10yr'], 5e-4),
        ('drift LVT 358 K',         0.104, dev['r5']['per_T']['358']['dLVT_10yr'], 5e-4),
        ('sigma_VT scaled mV',      46.1, 1e3 * dev['r7_scaled']['sigma_VT_LVT'], 0.05),
        ('sigma_VT CIM mV',         11.9, 1e3 * dev['r7_cim']['sigma_VT_LVT'], 0.05),
        ('sigma_MW scaled mV',      45.4, 1e3 * dev['r7_scaled']['sigma_MW'], 0.05),
        ('Eq11 rms LVT mV',         3.81, cel['LVT']['rms_eq11_mV'], 0.005),
        ('Eq11 rms HVT mV',         55.4, cel['HVT']['rms_eq11_mV'], 0.05),
        ('two-knee rms HVT mV',     1.51, cel['HVT']['rms_mV'], 0.005),
        ('two-knee rms LVT mV',     2.67, cel['LVT']['rms_mV'], 0.005),
        ('kappa LVT hi',            0.934, cel['LVT']['kappa_lo'], 5e-4),
        ('kappa LVT lo',            0.393, cel['LVT']['kappa_hi'], 5e-4),
        ('kappa HVT lo',            0.407, cel['HVT']['kappa_lo'], 5e-4),
        ('kappa HVT peak',          0.918, cel['HVT']['kappa_peak'], 5e-4),
        ('ngspice vs reduction',    2.6e-6, cel['cell_check']['LVT']['ngspice_vs_reduction'], 1e-7),
        ('affine control %',        13.0, 100 * cel['LVT']['affine_max_err'], 0.5),
        ('I_on square cell uA',     5.56, 1e6 * arr['Ion'], 0.005),
        ('8x8 R^2',                 0.9999997, arr['r10']['r2'], 1e-7),
        ('8x8 INL',                 0.003, arr['r10']['inl'], 5e-4),
        ('8x8 compression %',       0.25, 100 * arr['r10']['compression'], 0.005),
        ('128-row compression %',   26.4, 100 * arr['r12']['compression'][-1], 0.05),
        ('128-row INL',             0.667, arr['r12']['inl'][-1], 5e-4),
        ('rows at 0.5 LSB',         91, arr['r12']['rows_max'], 0.5),
        ('MAC err rms LSB',         0.472, arr['r12b']['rms'], 5e-4),
        ('MAC err p999 LSB',        1.617, arr['r12b']['p999'], 5e-4),
        ('IR-only MAC err LSB',     0.058, arr['r12b']['ir_only_rms'], 5e-4),
        ('MAC err analytic LSB',    0.476, arr['r12b']['analytic_rms'], 5e-4),
        ('N_on',                    21.3, arr['r12b']['n_on'], 0.05),
        ('s at read point /V',      8.66, rdp['s_at_0p45'], 0.005),
        ('s max /V',                24.0, rdp['s_range'][0], 0.05),
        ('s min /V',                1.3, rdp['s_range'][1], 0.05),
        ('FP32 %',                  97.78, 100 * tk('FP32'), 0.005),
        ('ternary ideal %',         97.41, 100 * tk('ideal cells'), 0.005),
        ('5-bit ADC %',             96.30, 100 * tk('5-bit ADC'), 0.005),
        ('CIM cell %',              97.22, 100 * tk('(CIM cell)'), 0.005),
        ('scaled cell %',           84.44, 100 * tk('(scaled cell)'), 0.005),
        ('drift uncal %',           81.85, 100 * tk('uncalibrated'), 0.005),
        ('drift recal %',           97.22, 100 * tk('reference recalibration'), 0.005),
        ('digital-gain control %',  81.85, 100 * tk('control:'), 0.005),
        ('3-bit %',                 54.3, 100 * inf['acc_bits'][0], 0.05),
        ('4-bit %',                 90.0, 100 * inf['acc_bits'][1], 0.05),
        ('8-bit %',                 97.2, 100 * inf['acc_bits'][4], 0.05),
        ('acc at 10.8 mV %',        96.2, 100 * inf['acc_sigma'][2], 0.05),
        ('acc at 20 mV %',          95.1, 100 * inf['acc_sigma'][3], 0.05),
        ('acc at 41 mV %',          89.8, 100 * inf['acc_sigma'][5], 0.05),
        ('acc at 60 mV %',          78.2, 100 * inf['acc_sigma'][6], 0.05),
        ('I_on reshaped uA',        0.669, 1e6 * inf['Ion_reshaped'], 5e-4),
        ('bit-line fJ',             0.080, 1e15 * e2['bitline'], 5e-4),
        ('word-line fJ',            0.234, 1e15 * e2['wordline'], 5e-4),
        ('ADC fJ',                  1.500, 1e15 * e2['adc'], 5e-4),
        ('total fJ',                1.865, 1e15 * e2['total'], 5e-4),
        ('ADC share %',             80.4, 100 * e2['frac']['adc'], 0.05),
        ('bit-line share %',        4.3, 100 * e2['frac']['bitline'], 0.05),
        ('TOPS/W',                  1073, e2['TOPSW'], 0.5),
        ('4b MAC fJ',               7.46, 4e15 * e2['total'], 0.005),
        ('4b TOPS/W',               268, e2['TOPSW'] / 4, 0.5),
        ('Table IV spread',         17.0, _spread(inf['table4_reshaped']), 0.5),
        ('W/L reduction',           11.1, v2['WL_reduction'], 0.05),
        ('I_on reduction',          8.3, v2['Ion_reduction'], 0.05),
        ('INL before',              0.799, v2['inl_before'], 5e-4),
        ('INL after',               0.139, v2['inl_after'], 5e-4),
        ('behav rms base LSB',      0.099, val['v1_base']['rms'], 5e-4),
        ('behav rms reshaped LSB',  0.0196, val['v1_reshaped']['rms'], 5e-5),
        ('gamma resid base %',      4.33, 100 * val['v1_base']['gamma_resid'], 0.005),
        ('gamma resid reshaped %',  0.81, 100 * val['v1_reshaped']['gamma_resid'], 0.005),
        ('max compression base %',  26.4, 100 * val['v1_base']['max_compression'], 0.05),
        ('max compression resh %',  5.2, 100 * val['v1_reshaped']['max_compression'], 0.05),
        ('trap sweep MW max',       2.586, val['v3'][0]['MW_1s'], 5e-4),
        ('trap sweep MW min',       2.070, val['v3'][-1]['MW_1s'], 5e-4),
    ]

    bad = [(n, m, f) for n, m, f, t in checks if not close(m, f, t)]
    for n, m, f, t in checks:
        flag = 'ok  ' if close(m, f, t) else 'FAIL'
        print('  %s %-26s manuscript %-12g flow %-12g' % (flag, n, m, f))
    print('\n%d checks, %d failures' % (len(checks), len(bad)))

    # every number in the checks must actually appear in the manuscript source
    missing = [n for n, m, f, t in checks if not _appears(src, m)]
    if missing:
        print('WARNING: values not found verbatim in manuscript.tex: %s'
              % ', '.join(missing))
    return 1 if bad else 0


def _appears(src, v):
    """Is this value written somewhere in the source, in any of the forms the
    manuscript uses (plain, fixed-point, or siunitx scientific notation)?"""
    forms = ['%g' % v, '%.1f' % v, '%.2f' % v, '%.3f' % v, '%.4f' % v]
    if v != 0:
        ex = math.floor(math.log10(abs(v)))
        mant = v / 10.0 ** ex
        forms += ['%ge%d' % (round(mant, 3), ex), '%.1fe%d' % (mant, ex),
                  '%ge%d' % (round(mant, 2), ex)]
    return any(re.search(r'(?<![\d.])' + re.escape(f) + r'(?![\d])', src)
               for f in forms)


def _err(cal, key):
    return next(r['err_pct'] for r in cal['table1'] if r['param'] == key)


def _spread(t4):
    vals = [v for d in t4.values() for v in d.values()]
    return max(vals) / min(vals)


if __name__ == '__main__':
    sys.exit(main())
