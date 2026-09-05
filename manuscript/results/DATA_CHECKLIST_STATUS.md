# Data checklist — status after the measurement run of 2026-09-05

Three of the nine tags are closed. Six remain, and every one of them needs
Vivado, an Alveo card, or the authors' own RTL — none is closable by simulation.

| Tag | Status | What was done, or what is still needed |
|---|---|---|
| **[D1]** per-PE LUT/FF attribution | **OPEN** | Needs `report_utilization -hierarchical` on the implemented mesh. That RTL was not supplied; only the exponent datapath was. |
| **[D2]** M1/M2/M3 comparison | **OPEN** | Needs OOC synthesis of the three DSP48E2 mappings in Vivado. Still the highest-value outstanding experiment. |
| **[D3]** LUT6 site counts | **CLOSED** | Exact structural counts. Kogge–Stone: 8/14/17/25 sites at W = 5/7/8/10. Brent–Kung on the same basis: 5/8/11/14. Table 5 filled. |
| **[D3]** post-route timing | **OPEN** | Needs `report_timing -of_objects`, clock uncertainty and the named critical path from Vivado. Tables 8 and 9 still carry the tag. |
| **[D4]** validation of Eq. (16) | **CLOSED** | Exact. Zero residual over K = 16…512 and L = 1…10 on a cycle-accurate model whose every output was checked against a software GEMM. |
| **[D4]** hardware throughput | **OPEN** | The accumulation depth *K* per row of Table 10 and the instrument (XRT / AXI perf monitor / ILA) must still be stated. |
| **[D5]** double rounding | **CLOSED** | The hypothesis is **refuted**. Double rounding gives an unbounded error (measured max 27 404 ULP), not a 1-ULP bound. A 1-ULP multiply-path maximum is the signature of truncation. The authors must still state which structure was built, but the diagnosis has changed. |
| **[D6]** single-issue vs SIMD | **OPEN** | A question of fact about the authors' build. |
| **[D7]** power | **OPEN** | Needs XPE with junction temperature, ambient, airflow and corner stated. |
| **[D8]** vendor baseline | **OPEN** | Needs Vitis BLAS `gemm` or a PG060 PE synthesised on the same device. |
| **[D9]** board identity | **OPEN** | Nothing in this run touched hardware. If the authors did not run on a board, all board-validation language must be deleted. |

## New defects found, not previously on the checklist

**F1.** `ks_prefix_adder` in the submitted `ks_adder_prefix.sv` does not
elaborate: the prefix arrays mix an `always_comb` driver at index 0 with
continuous assignments at the rest. Icarus Verilog 12 rejects it. The
LUT6_2-packed variant the results depend on is unaffected. Corrected source in
`rtl/ks_adder_prefix_fixed.sv`.

**F2.** Eq. (9) is wrong except when W is an exact power of two. The correct
form is `C(W) = W⌈log₂W⌉ − (2^⌈log₂W⌉ − 1)`. At W = 10 the published formula
gives 31 against a realised 25.

**F3.** Table 5 and §4.2 characterise 8-bit and 5-bit prefix networks. The
datapath instantiates 10-bit and 7-bit ones, because `fp_exp_add` sets
`IW = EW + 2`. The FP32/BF16 path therefore has **four** prefix stages, not
three, and 25 LUT6 sites, not 17. The 1.27 ns delay and the 0.35 ns margin over
CARRY8 were quoted for a network one stage shallower than the one built.

**F4.** The Table 12 row reported in earlier drafts is internally inconsistent.
If a fraction *q* of results are one ULP from correct, the mean ULP error is
0.25 + *q*/2. A mean of 0.2841 implies 93.2% exact rounding; the 71.6% reported
implies a mean near 0.39. The four columns cannot describe one experiment.

## What is now positively established

- The prefix network agrees with integer addition over its **complete** input
  space at every width from 2 to 12 bits: 178 956 928 comparisons, zero
  mismatches.
- `INIT = 64'hF8F8_F8F8_CC00_CC00` is correct on every functionally selected
  bit; the packing claim of §4.2 stands as published.
- `fp_exp_add` is correct over its **complete** input space in both
  configurations, including every overflow and underflow classification. The
  signed 10-bit intermediate is confirmed necessary and sufficient.
- Eq. (16) is exact for this dataflow, with *L* identified as the per-element
  multiply pipeline depth.
