# Table III -- inference accuracy (reproduction)

| Configuration | Accuracy |
|---|---|
| FP32 baseline | 97.78 % |
| Ternary weights, 4-bit activations, ideal cells | 97.41 % |
| + 5-bit ADC | 96.30 % |
| + sigma_VT = 11.9 mV (CIM cell) | 97.22 % |
| with sigma_VT = 46.1 mV (scaled cell) | 84.44 % |
| 10 yr drift (+104 mV), uncalibrated | 81.85 % |
| 10 yr drift, single global ADC reference recalibration | 97.22 % |
|    (control: post-ADC digital gain only, no reference trim) | 81.85 % |
