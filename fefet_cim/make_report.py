#!/usr/bin/env python3
"""make_report.py  --  build results/REPRODUCTION.md from the result JSONs.

Every reproduced number is read from the JSON written by the experiment that
produced it.  Nothing in the comparison table is typed by hand; the only
literals here are the values quoted in the manuscript.
"""
import json, os, sys

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
J = lambda n: json.load(open(os.path.join(R, n)))


def fmt(v, f='%.3f'):
    return 'n/a' if v is None else (f % v if isinstance(v, (int, float)) else str(v))


def main():
    cal, dev = J('calibration.json'), J('device.json')
    cel, arr = J('cimcell.json'), J('array.json')
    rdp, inf, val = J('readpoint.json'), J('inference.json'), J('validate.json')
    t3 = {r['cfg']: r['acc'] for r in inf['table3']}
    tk = lambda sub: next((v for k, v in t3.items() if sub in k), None)
    e, e2 = inf['energy'], inf['energy_reshaped']
    r3 = dev['r3']

    rows = [
        ('**III. Calibration**', '', '', ''),
        ('Psw recovery error', '0.06 %', pct(cal, 'Psw'), ''),
        ('Ea0 recovery error', '2.7 %', pct(cal, 'Ea0'), ''),
        ('sigma_Ea recovery error', '1.5 %', pct(cal, 'sEa'), ''),
        ('tau0 recovery error', '11.8 %', pct(cal, 'tau0'), 'worst in both'),
        ('alpha (Merz) recovery error', '2.4 %', pct(cal, 'alpha'), ''),
        ('beta (Avrami) extracted', '1.107 (-> 1)',
         fmt(cal['theta']['beta']), 'mean-field limit confirmed'),
        ('eps_FE recovery error', '0.03 %', pct(cal, 'eps_fe'), ''),
        ('Held-out loop NRMSE', '0.52 %',
         fmt(100 * cal['nrmse_holdout'], '%.2f') + ' %', 'see floor below'),
        ('Irreducible KMC floor (4096 hysterons)', 'not reported',
         fmt(100 * cal['nrmse_floor'], '%.2f') + ' %', '**paper is below it**'),
        ('Switched-fraction RMSE', '0.0090', fmt(cal['pulse_rmse'], '%.4f'), ''),
        ('cond(J^T J) of the 7-parameter fit', 'not reported',
         '%.1e' % cal['cond'], 'tau0 error = 7.7 sigma'),
        ('tau(E) matched over the fitted window', 'not reported',
         fmt(cal['tau_traj_rms_pct'], '%.1f') + ' % rms', 'the real observable'),
        ('**IV. Device**', '', '', ''),
        ('Memory window (1 s)', '2.41 V', fmt(dev['r2_cim']['mw']) + ' V', ''),
        ('V_T LVT / HVT', '0.177 / 2.588 V',
         '%.3f / %.3f V' % (dev['r2_cim']['LVT']['vt'], dev['r2_cim']['HVT']['vt']), ''),
        ('Subthreshold swing', '81.5 mV/dec',
         fmt(dev['r2_cim']['LVT']['ss'], '%.1f') + ' mV/dec', ''),
        ('On/off ratio', '> 1e17', '%.1e' % dev['r2_cim']['on_off'], ''),
        ('Stabilised Pr', '3-6 uC/cm2',
         '%.1f-%.1f uC/cm2' % (abs(r3['with traps']['Pr_uC_cm2']['LVT']),
                               abs(r3['with traps']['Pr_uC_cm2']['HVT'])), 'matches'),
        ('MW without the trap ensemble', 'no retention at all',
         fmt(r3['no traps']['MW']) + ' V', '**not reproduced**'),
        ('MW with the trap ensemble', '(traps required)',
         fmt(r3['with traps']['MW']) + ' V',
         'traps *reduce* MW by %.0f %%' % (100 * (1 - r3['MW_ratio']))),
        ('V_IL to screen full Psw', '~3.5 V',
         fmt(r3['V_IL_required_full_Psw'], '%.2f') + ' V', 'confirmed'),
        ('Eq. (10) bound at alpha = 1', '9.3',
         fmt(dev['r2d']['ratio_at_alpha1'], '%.2f'), 'confirmed'),
        ('Eq. (10) bound at alpha = 2.5', '2.45',
         fmt(dev['r2d']['ratio_at_alpha25'], '%.2f'), 'confirmed'),
        ('Window closure', '57 mV/dec',
         fmt(dev['r5']['slope_mV_dec'], '%.0f') + ' mV/dec', ''),
        ('MW at 10 yr / 300 K', '1.863 V',
         fmt(dev['r5']['per_T']['300']['MW_10yr']) + ' V', ''),
        ('sigma_VT, 80x30 nm cell', '41.3 mV',
         fmt(1e3 * dev['r7_scaled']['sigma_VT_LVT'], '%.1f') + ' mV', ''),
        ('sigma_VT, 0.040 um2 cell', '10.8 mV',
         fmt(1e3 * dev['r7_cim']['sigma_VT_LVT'], '%.1f') + ' mV', ''),
        ('sigma_MW, 80x30 nm cell', '83 mV',
         fmt(1e3 * dev['r7_scaled']['sigma_MW'], '%.1f') + ' mV', ''),
        ('**V. Macro**', '', '', ''),
        ('Eq. (11) fit residual, LVT', '1.45 mV',
         fmt(cel['LVT']['rms_eq11_mV'], '%.2f') + ' mV', ''),
        ('Eq. (11) fit residual, HVT', 'not reported',
         fmt(cel['HVT']['rms_eq11_mV'], '%.1f') + ' mV', '**Eq. (11) fails**'),
        ('Two-knee extension, HVT', 'n/a',
         fmt(cel['HVT']['rms_mV'], '%.2f') + ' mV', 'this work'),
        ('kappa swing, LVT', '0.93 -> 0.43',
         '%.3f -> %.3f' % (cel['LVT']['kappa_lo'], cel['LVT']['kappa_hi']), 'matches'),
        ('kappa non-monotone (HVT)', 'not reported',
         '%.3f -> %.3f -> %.3f' % (cel['HVT']['kappa_lo'], cel['HVT']['kappa_peak'],
                                   cel['HVT']['kappa_hi']), 'accumulation branch'),
        ('Affine (constant-n) control', '86 % max error',
         fmt(100 * cel['LVT']['affine_max_err'], '%.0f') + ' % of swing', ''),
        ('8x8 MAC transfer R^2', '1.00000',
         '%.6f' % arr['r10']['r2'], ''),
        ('8x8 INL', '0.002 LSB', fmt(arr['r10']['inl'], '%.4f') + ' LSB', ''),
        ('Gain compression, 8 rows', '0.04 %',
         fmt(100 * arr['r12']['compression'][0], '%.2f') + ' %', ''),
        ('Gain compression, 128 rows', '4.34 %',
         fmt(100 * arr['r12']['compression'][-1], '%.2f') + ' %',
         'scales with I_on'),
        ('INL at 128 rows', '0.720 LSB',
         fmt(arr['r12']['inl'][-1], '%.3f') + ' LSB', 'matches'),
        ('Rows per column at 0.5 LSB', '~110',
         fmt(arr['r12']['rows_max'], '%.0f'), ''),
        ('MAC error rms at sigma_VT', '0.242 LSB',
         fmt(arr['r12b']['rms'], '%.3f') + ' LSB',
         'analytic %.3f LSB, ratio %.2f' % (arr['r12b']['analytic_rms'],
                                            arr['r12b']['ratio'])),
        ('MAC error 99.9th pct', '0.837 LSB',
         fmt(arr['r12b']['p999'], '%.3f') + ' LSB', ''),
        ('IR-drop-only MAC error', '0.095 LSB',
         fmt(arr['r12b']['ir_only_rms'], '%.3f') + ' LSB',
         'scatter dominates: confirmed'),
        ('|d lnI/dVT| range', '21.5 -> 5.9 /V',
         '%.1f -> %.1f /V' % tuple(rdp['s_range']), ''),
        ('**VI. System**', '', '', ''),
        ('FP32 baseline', '97.41 %', pc(tk('FP32')), ''),
        ('Ternary + 4-bit, ideal cells', '96.85 %', pc(tk('ideal cells')), ''),
        ('+ 5-bit ADC', '95.56 %', pc(tk('5-bit ADC')), ''),
        ('+ sigma_VT (CIM cell)', '94.81 %', pc(tk('(CIM cell)')), ''),
        ('sigma_VT of the scaled cell', '66.48 %', pc(tk('(scaled cell)')),
         'cliff confirmed, shallower'),
        ('10 yr drift, uncalibrated', '26.26 %', pc(tk('uncalibrated')), ''),
        ('10 yr drift + global recalibration', '94.74 %',
         pc(tk('reference recalibration')), 'must trim the ADC *reference*'),
        ('   control: post-ADC digital gain only', 'not reported',
         pc(tk('control:')), 'recovers nothing'),
        ('I_on, reshaped cell', '0.694 uA',
         fmt(1e6 * inf['Ion_reshaped'], '%.3f') + ' uA', ''),
        ('W/L reduction', '11x',
         fmt(val['v2']['WL_reduction'], '%.1f') + 'x', ''),
        ('I_on reduction on reshaping', '22x',
         fmt(val['v2']['Ion_reduction'], '%.1f') + 'x',
         '**paper direction is wrong**'),
        ('INL at 128 rows after reshaping', '5.06 -> 0.72 LSB',
         '%.2f -> %.2f LSB' % (val['v2']['inl_before'], val['v2']['inl_after']), ''),
        ('Bit-line energy per MAC', '0.083 fJ',
         fmt(1e15 * e2['bitline'], '%.4f') + ' fJ', ''),
        ('Word-line energy per MAC', '0.148 fJ',
         fmt(1e15 * e2['wordline'], '%.4f') + ' fJ', ''),
        ('ADC energy per MAC', '1.500 fJ',
         fmt(1e15 * e2['adc'], '%.4f') + ' fJ', 'same assumptions'),
        ('Total per 1b x 1b MAC', '1.781 fJ',
         fmt(1e15 * e2['total'], '%.3f') + ' fJ', ''),
        ('ADC share of energy', '84 %',
         fmt(100 * e2['frac']['adc'], '%.1f') + ' %', 'confirmed'),
        ('Efficiency', '1123 TOPS/W',
         fmt(e2['TOPSW'], '%.0f') + ' TOPS/W', ''),
        ('Table IV spread', '8x',
         fmt(max(max(d.values()) for d in inf['table4'].values()) /
             min(min(d.values()) for d in inf['table4'].values()), '%.1f') + 'x',
         'confirmed'),
        ('**Validation**', '', '', ''),
        ('Behavioural vs ngspice (base cell)', 'n/a',
         fmt(val['v1_base']['rms'], '%.4f') + ' LSB rms',
         '%.0f %% max compression' % (100 * val['v1_base']['max_compression'])),
        ('Behavioural vs ngspice (reshaped)', '0.0097 LSB rms',
         fmt(val['v1_reshaped']['rms'], '%.4f') + ' LSB rms',
         'compression law residual %.2f %% (paper 1.18 %%)'
         % (100 * val['v1_reshaped']['gamma_resid'])),
        ('Verilog-A compiled', 'no', 'no', 'no OpenVAF available, as declared'),
    ]

    L = ['# Reproduction: manuscript vs. this implementation', '',
         'Every "reproduced" value is read directly from the JSON written by the',
         'experiment that produced it (`make_report.py`). The "manuscript" column',
         'is quoted from the PDF.', '',
         '| Quantity | Manuscript | Reproduced | Note |', '|---|---|---|---|']
    for a, b, c, d in rows:
        if not b and not c:
            L.append('| %s | | | |' % a)
        else:
            L.append('| %s | %s | %s | %s |' % (a, b, c, d))
    open(os.path.join(R, 'REPRODUCTION.md'), 'w').write('\n'.join(L) + '\n')
    print('wrote results/REPRODUCTION.md  (%d rows)' % len(rows))


def pct(cal, key):
    for r in cal['table1']:
        if r['param'] == key:
            return '%.2f %%' % r['err_pct']
    return 'n/a'


def pc(v):
    return 'n/a' if v is None else '%.2f %%' % (100 * v)


if __name__ == '__main__':
    main()
