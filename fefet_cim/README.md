# FeFET compute-in-memory: reproduction flow

A complete, runnable reimplementation of the modelling chain described in
*"From Polarization Kinetics to TOPS/W: A Physics-Calibrated, Device-to-Algorithm
Co-Design Study of FeFET Compute-in-Memory"*, built to check whether the
manuscript's results follow from the model it specifies.

`REVIEW.md` holds the editorial assessment and the point-by-point findings.
`results/REPRODUCTION.md` holds the number-by-number comparison.

## Layout

```
fefet/          model layers
  const.py      physical constants, nominal 28 nm stack, reference theta
  nls.py        multi-domain NLS ferroelectric, Eqs. (1)-(3)
  traps.py      FE/IL interface-trap ensemble, Eqs. (6)-(9)
  mos.py        1-D Poisson MOS branch + EKV channel
  device.py     self-consistent MFIS solve, Eqs. (4)-(5)
  kmc.py        stochastic KMC hysteron surrogate + Sawyer-Tower bench
  extract.py    staged parameter extraction + conditioning diagnostics
  mor.py        frozen-polarization reduction, Eq. (11) and its extension
  spice.py      ngspice netlist generation for the differential macro
  macro.py      behavioural macro model
  nn.py         ternary MLP (STE) + hardware-aware inference
  energy.py     energy breakdown and TOPS/W
verilog_a/
  fefet_nls.va  Verilog-AMS module (structurally checked, NOT compiled)
```

## Running

```
pip install numpy scipy scikit-learn matplotlib     # ngspice-42 also required
python3 run_all.py
```

Every figure and table is written to `results/`. Total runtime is about six
minutes on four cores. The scripts are ordered; each consumes the JSON written
by the previous one.

| Script | Section | Produces |
|---|---|---|
| `fe_calibrate.py` | III | Table I, Fig. 3, conditioning diagnostics |
| `exp1_device.py` | IV | Figs. 4-8, Table II, Eq. (10) bound |
| `exp1b_cimcell.py` | V-A | Fig. 9, reduction accuracy |
| `exp2b_readpoint.py` | V-C | Fig. 11, read-point Pareto front |
| `exp2_array.py` | V-B/D | Fig. 12, ngspice macro, INL, MAC error |
| `exp3_inference.py` | VI | Table III, Table IV, Fig. 14 |
| `exp4_validate.py` | — | behavioural/ngspice agreement, sensitivities |

## What is real and what is not

* The SPICE layer is a genuine **ngspice-42** run on a generated netlist with
  distributed BL/SL ladders, not a behavioural stand-in.
* The Verilog-A module is syntactically standard Verilog-AMS but has **not**
  been compiled: no OpenVAF/OSDI compiler is available here. This is the same
  limitation the manuscript declares.
* No silicon. The calibration is a cross-model identification test against a
  surrogate dataset, exactly as in the manuscript.
* Several model parameters the manuscript does not publish had to be chosen
  here (trap field scales and capacity, interconnect resistance, gate work
  function, pulse-switching amplitudes). They are flagged in the source and in
  `REVIEW.md`; `exp4_validate.py` measures how much the conclusions move with
  them.
