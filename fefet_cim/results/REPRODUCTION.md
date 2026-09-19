# Reproduction: manuscript vs. this implementation

Every "reproduced" value is read directly from the JSON written by the
experiment that produced it (`make_report.py`). The "manuscript" column
is quoted from the PDF.

| Quantity | Manuscript | Reproduced | Note |
|---|---|---|---|
| **III. Calibration** | | | |
| Psw recovery error | 0.06 % | 0.86 % |  |
| Ea0 recovery error | 2.7 % | 7.04 % |  |
| sigma_Ea recovery error | 1.5 % | 1.68 % |  |
| tau0 recovery error | 11.8 % | 27.74 % | worst in both |
| alpha (Merz) recovery error | 2.4 % | 5.29 % |  |
| beta (Avrami) extracted | 1.107 (-> 1) | 0.917 | mean-field limit confirmed |
| eps_FE recovery error | 0.03 % | 2.45 % |  |
| Held-out loop NRMSE | 0.52 % | 0.93 % | see floor below |
| Irreducible KMC floor (4096 hysterons) | not reported | 0.63 % | **paper is below it** |
| Switched-fraction RMSE | 0.0090 | 0.0096 |  |
| cond(J^T J) of the 7-parameter fit | not reported | 4.5e+04 | tau0 error = 7.7 sigma |
| tau(E) matched over the fitted window | not reported | 7.0 % rms | the real observable |
| **IV. Device** | | | |
| Memory window (1 s) | 2.41 V | 2.131 V |  |
| V_T LVT / HVT | 0.177 / 2.588 V | 0.207 / 2.338 V |  |
| Subthreshold swing | 81.5 mV/dec | 68.5 mV/dec |  |
| On/off ratio | > 1e17 | 1.2e+18 |  |
| Stabilised Pr | 3-6 uC/cm2 | 3.4-9.9 uC/cm2 | matches |
| MW without the trap ensemble | no retention at all | 2.478 V | **not reproduced** |
| MW with the trap ensemble | (traps required) | 1.961 V | traps *reduce* MW by 21 % |
| V_IL to screen full Psw | ~3.5 V | 3.62 V | confirmed |
| Eq. (10) bound at alpha = 1 | 9.3 | 8.71 | confirmed |
| Eq. (10) bound at alpha = 2.5 | 2.45 | 2.38 | confirmed |
| Window closure | 57 mV/dec | 38 mV/dec |  |
| MW at 10 yr / 300 K | 1.863 V | 1.818 V |  |
| sigma_VT, 80x30 nm cell | 41.3 mV | 46.1 mV |  |
| sigma_VT, 0.040 um2 cell | 10.8 mV | 11.9 mV |  |
| sigma_MW, 80x30 nm cell | 83 mV | 45.4 mV |  |
| **V. Macro** | | | |
| Eq. (11) fit residual, LVT | 1.45 mV | 3.81 mV |  |
| Eq. (11) fit residual, HVT | not reported | 55.4 mV | **Eq. (11) fails** |
| Two-knee extension, HVT | n/a | 1.51 mV | this work |
| kappa swing, LVT | 0.93 -> 0.43 | 0.934 -> 0.393 | matches |
| kappa non-monotone (HVT) | not reported | 0.407 -> 0.918 -> 0.422 | accumulation branch |
| Affine (constant-n) control | 86 % max error | 13 % of swing |  |
| 8x8 MAC transfer R^2 | 1.00000 | 1.000000 |  |
| 8x8 INL | 0.002 LSB | 0.0028 LSB |  |
| Gain compression, 8 rows | 0.04 % | 0.25 % |  |
| Gain compression, 128 rows | 4.34 % | 26.38 % | scales with I_on |
| INL at 128 rows | 0.720 LSB | 0.667 LSB | matches |
| Rows per column at 0.5 LSB | ~110 | 91 |  |
| MAC error rms at sigma_VT | 0.242 LSB | 0.472 LSB | analytic 0.476 LSB, ratio 0.99 |
| MAC error 99.9th pct | 0.837 LSB | 1.617 LSB |  |
| IR-drop-only MAC error | 0.095 LSB | 0.058 LSB | scatter dominates: confirmed |
| |d lnI/dVT| range | 21.5 -> 5.9 /V | 24.0 -> 1.3 /V |  |
| **VI. System** | | | |
| FP32 baseline | 97.41 % | 97.78 % |  |
| Ternary + 4-bit, ideal cells | 96.85 % | 97.41 % |  |
| + 5-bit ADC | 95.56 % | 96.30 % |  |
| + sigma_VT (CIM cell) | 94.81 % | 97.22 % |  |
| sigma_VT of the scaled cell | 66.48 % | 84.44 % | cliff confirmed, shallower |
| 10 yr drift, uncalibrated | 26.26 % | 81.85 % |  |
| 10 yr drift + global recalibration | 94.74 % | 97.22 % | must trim the ADC *reference* |
|    control: post-ADC digital gain only | not reported | 81.85 % | recovers nothing |
| I_on, reshaped cell | 0.694 uA | 0.669 uA |  |
| W/L reduction | 11x | 11.1x |  |
| I_on reduction on reshaping | 22x | 8.3x | **paper direction is wrong** |
| INL at 128 rows after reshaping | 5.06 -> 0.72 LSB | 0.80 -> 0.14 LSB |  |
| Bit-line energy per MAC | 0.083 fJ | 0.0802 fJ |  |
| Word-line energy per MAC | 0.148 fJ | 0.2344 fJ |  |
| ADC energy per MAC | 1.500 fJ | 1.5000 fJ | same assumptions |
| Total per 1b x 1b MAC | 1.781 fJ | 1.865 fJ |  |
| ADC share of energy | 84 % | 80.4 % | confirmed |
| Efficiency | 1123 TOPS/W | 1073 TOPS/W |  |
| Table IV spread | 8x | 9.1x | confirmed |
| **Validation** | | | |
| Behavioural vs ngspice (base cell) | n/a | 0.0989 LSB rms | 26 % max compression |
| Behavioural vs ngspice (reshaped) | 0.0097 LSB rms | 0.0196 LSB rms | compression law residual 0.81 % (paper 1.18 %) |
| Verilog-A compiled | no | no | no OpenVAF available, as declared |
