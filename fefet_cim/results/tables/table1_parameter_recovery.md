# Table I -- parameter recovery (reproduction)

| Parameter | Extracted | Reference | Error |
|---|---|---|---|
| Psw | 0.1563 | 0.1550 | 0.86 % |
| Ea0 | 3.6394e+08 | 3.4000e+08 | 7.04 % |
| sEa | 0.1966 | 0.2000 | 1.68 % |
| tau0 | 7.2263e-11 | 1.0000e-10 | 27.74 % |
| alpha | 2.368 | 2.500 | 5.29 % |
| beta | 0.917 | 1.000 | 8.30 % |
| eps_fe | 29.26 | 30.00 | 2.45 % |
| g | 2.0642e-03 | 2.0000e-03 | 3.21 % |
| Epf | 3.0109e+07 | 3.0000e+07 | 0.36 % |

- Held-out (3.0 V) loop NRMSE: **0.926 %** of 2Psw
- Switched-fraction RMSE: **0.0096**
- Held-out NRMSE without leakage de-embedding: **1.062 %**
- Irreducible stochastic floor of the 4096-hysteron surrogate: **0.631 %** (excess 1.47x)
