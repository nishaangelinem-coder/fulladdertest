# Measurement environment for the mixed-precision GEMM manuscript

Verification and measurement of `ks_adder_prefix.sv` (manuscript Appendix A),
plus the reference models needed to test the claims of Sections 4.2, 6.3 and
6.4 that could be tested without Vivado or hardware.

## Deliverables

- `Mixed_Precision_GEMM_UltraScalePlus_FILLED.docx` — the manuscript with every
  measurable placeholder filled and every remaining one sharpened.
- `results/MEASUREMENT_REPORT.md` — the full measurement record.
- `results/DATA_CHECKLIST_STATUS.md` — per-tag status against the original checklist.
- `results/*.log` — raw tool output behind every figure.

## What is measured here, and what is not

Vivado, an Alveo card, Vitis/XRT and XPE are **not** available in this
environment. Nothing below is post-route and nothing is board-measured. The
results are functional (exhaustive simulation), structural (instance counting)
and cycle-accurate (scheduling).

## Reproduce

    ./scripts/run_all.sh

Requires `verilator`, `iverilog`, `yowasp-yosys` and `g++` with `libquadmath`.
Runtime is roughly 12 minutes, dominated by the width-12 exhaustive sweep.

## Layout

    rtl/ks_adder_prefix.sv         submitted source, unmodified
    rtl/ks_adder_prefix_fixed.sv   corrected source (see F1 in the report)
    rtl/ks_black_cell.sv           the LUT6_2-packed black cell
    rtl/fp_exp_add.sv              exponent unit, extracted verbatim
    rtl/unisim_lut6_2.sv           behavioural LUT6_2 (no Vivado UNISIM needed)
    rtl/behavioural_adders.sv      unpacked reference topologies
    rtl/systolic_mesh.sv           cycle-accurate mesh, for Eq. (16)
    rtl/fp32_mul.sv                FP32 multiply with selectable rounding defects
    tb/                            testbenches and C++ harnesses
    scripts/                       census, manuscript fill, run_all
    results/                       logs and reports

## The revised manuscript

`Mixed_Precision_GEMM_UltraScalePlus_REVISED.docx` is a full restructure, not a
patched draft. It is generated from `scripts/assemble.js` and the
`scripts/content_*.js` modules, so every figure traces to `results/`.

    node scripts/assemble.js

Changes against the earlier draft:

- IMRaD throughout; 8 sections, 19 tables, 19 numbered equations, three appendices.
- Section 5 separates the two evidence bases — the Vivado flow and the
  simulation/elaboration flow — and Section 5.4 registers every outstanding item
  in one place instead of scattering them.
- Section 6.1 is new: the exhaustive verification results.
- Section 4.2 is rewritten around the corrected cell-count formula and the
  widths the datapath actually instantiates.
- Section 6.5.1 and Section 6.6 replace the double-rounding diagnosis with the
  measurements that refute it.
- Section 7.4 (threats to validity) is new and bounds each claim.
- The placeholder reference and an unrelated CORDIC survey are removed; all 20
  remaining references are cited; the speedup ratios against the undefined
  in-house baseline are removed.
