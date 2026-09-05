# Measurement report — `ks_adder_prefix.sv` and the derived reference models

**Date:** 2026-09-05
**Design under test:** `ks_adder_prefix.sv` as submitted (Appendix A of the manuscript)
**Simulators:** Verilator 5.020, Icarus Verilog 12
**Structural census:** Yosys 0.68 (`synth_xilinx -family xcup`)
**Not available in this environment:** Vivado, an Alveo card, Vitis/XRT, XPE.
Every figure below is from simulation or from structural elaboration. **No figure
below is post-route, and none is board-measured.**

---

## 1. Scope: which checklist items these measurements can and cannot close

| Tag | Status | Basis |
|---|---|---|
| **[D1]** per-PE LUT/FF attribution | **Open** | Needs `report_utilization -hierarchical` on the authors' implemented mesh. That RTL was not supplied. |
| **[D2]** M1/M2/M3 mapping comparison | **Open** | Needs OOC synthesis of DSP48E2 instantiations in Vivado. |
| **[D3]** LUT6 site counts | **Closed** | Exact structural counts, Experiment 3. |
| **[D3]** post-route delays, clock uncertainty, critical path | **Open** | Needs Vivado static timing. |
| **[D4]** validation of Eq. (16) | **Closed** | Cycle-accurate RTL, Experiment 5. Zero residual. |
| **[D4]** throughput measurement method and *K* on hardware | **Open** | Needs a board. |
| **[D5]** double-rounding question | **Closed** | Experiments 6 and 7. The hypothesis in the checklist is **not supported**; see §6. |
| **[D6]** single-issue vs SIMD | **Open** | A question about the authors' build. |
| **[D7]** power | **Open** | Needs XPE with a stated corner. |
| **[D8]** vendor baseline | **Open** | Needs Vivado. |
| **[D9]** board identity | **Open** | A question of fact for the authors. Nothing here was run on hardware. |

Four new defects were found in the submitted RTL and in the manuscript's own
arithmetic. They are listed in §7 and are, in the author's judgement, more
consequential than several of the open tags.

---

## 2. Experiment 1 — exhaustive verification of the carry-propagate adders

All four topologies were driven over their complete input space, widths 2 to 12,
and compared against integer `a + b + cin`.

| Width | Vectors | KS (behavioural) | KS (LUT6_2-packed) | Brent–Kung | Ripple carry |
|---|---|---|---|---|---|
| 2 | 32 | 0 | 0 | 0 | 0 |
| 3 | 128 | 0 | 0 | 0 | 0 |
| 4 | 512 | 0 | 0 | 0 | 0 |
| 5 | 2 048 | 0 | 0 | 0 | 0 |
| 6 | 8 192 | 0 | 0 | 0 | 0 |
| 7 | 32 768 | 0 | 0 | 0 | 0 |
| 8 | 131 072 | 0 | 0 | 0 | 0 |
| 9 | 524 288 | 0 | 0 | 0 | 0 |
| 10 | 2 097 152 | 0 | 0 | 0 | 0 |
| 11 | 8 388 608 | 0 | 0 | 0 | 0 |
| 12 | 33 554 432 | 0 | 0 | 0 | 0 |

**Total 44 739 232 vectors, 178 956 928 comparisons, zero mismatches.**

The carry-in folding of line 75 (`c = g[S] | (p[S] & {W{cin}})`) and the sum
expression of line 77 (`sum = p_xor ^ {c[W-2:0], cin}`) are both correct,
including for non-power-of-two widths. The comment at line 53 claiming that
AND-propagate equals XOR-propagate "since `a&b` is handled by `g0`" is
justified by this result.

## 3. Experiment 2 — the LUT6_2 black-cell packing

All 16 input combinations of (G_i, P_i, G_j, P_j), zero mismatches against
`G_out = G_i | (P_i · G_j)` and `P_out = P_i · P_j`.

`INIT = 64'hF8F8_F8F8_CC00_CC00` is **verified correct**. With I4 tied low and
I5 tied high, only INIT[47:32] (selecting O6) and INIT[15:0] (selecting O5) are
reachable; both carry the required patterns, and the remaining 32 bits are
don't-cares. The manuscript's Appendix A listing and its pin assignment are
sound as published.

## 4. Experiment 3 — LUT-site census

Structural instance count after `flatten`; one `ks_black_cell` is one `LUT6_2`
is one LUT6 site.

| Width | Stages ⌈log₂W⌉ | Manuscript Eq. (9) | **Realised (measured)** | Brent–Kung (measured) |
|---|---|---|---|---|
| 5 | 3 | 11 | **8** | 5 |
| 7 | 3 | 15 | **14** | 8 |
| **8** | 3 | 17 | **17** | **11** |
| **10** | 4 | 31 | **25** | **14** |

**Eq. (9) is correct only when W is an exact power of two.** The network
instantiates `W − 2^(s−1)` cells at stage *s*, so

    C(W) = W·S − (2^S − 1),   S = ⌈log₂ W⌉

which reduces to `W·S − (W−1)` only for W = 2^S.

## 5. Experiment 4 — exhaustive verification of `fp_exp_add`

| Configuration | Prefix width IW = EW+2 | Vectors | Mismatches | overflow / underflow / in-range |
|---|---|---|---|---|
| EW=8, BIAS=127, EMAX=254 (FP32, BF16) | 10 | 65 536 (complete) | **0** | 8 385 / 8 256 / 48 895 |
| EW=5, BIAS=15, EMAX=30 (FP16) | 7 | 1 024 (complete) | **0** | 153 / 136 / 735 |

The 3:2 carry-save bias fold of Eq. (10) is exact modulo 2^IW, and the signed
10-bit intermediate is sufficient: `e_A + e_B − 127 ∈ [−125, 381] ⊂ [−512, 511]`.
The manuscript's correction from 9 bits to a signed 10-bit intermediate is
confirmed, and the overflow/underflow classification is correct on every input.

## 6. Experiments 6 and 7 — rounding

### 6.1 Multiply path, 10⁷ random operand pairs per configuration
7 500 679 measured after excluding FTZ and overflow responses.

| Configuration | Max ULP | Mean ULP | Std. dev. | Exactly rounded | > 0.5 ULP |
|---|---|---|---|---|---|
| **RNE, full sticky (correct)** | **0.5000** | **0.2500** | **0.1443** | **100.00 %** | 0.00 % |
| Round-toward-zero (truncation) | 1.0000 | 0.5001 | 0.2887 | 49.98 % | 50.02 % |
| RNE, ties away from zero | 0.5000 | 0.2500 | 0.1443 | 100.00 % | 0.00 % |
| RNE, sticky over top 3 bits only | 0.5625 | 0.2519 | 0.1477 | 96.88 % | 3.12 % |
| RNE, sticky term omitted | 0.7500 | 0.2813 | 0.1884 | 87.49 % | 12.51 % |

### 6.2 Double rounding, 10⁷ random (a, b, c) triples

| Structure | Max ULP | Mean ULP | Std. dev. | Exactly rounded |
|---|---|---|---|---|
| Fused (one rounding) | 0.5000 | 0.2097 | 0.1595 | 100.00 % |
| **Unfused (product rounded first)** | **27 404.16** | 0.2876 | 11.6282 | 90.23 % |

### 6.3 What this settles about [D5]

The checklist proposes double rounding as "the most likely origin of the 1-ULP
worst case" in Table 12. **The measurements do not support that.**

1. A *multiply path alone* that implements RNE correctly has a hard maximum of
   0.5 ULP. This is not an empirical observation but a property of the
   operation, and 7.5 × 10⁶ vectors confirm it exactly.
2. Double rounding does **not** produce a 1-ULP bound. Pre-rounding the product
   before an accumulate admits catastrophic cancellation, and the measured
   maximum is 27 404 ULP — four orders of magnitude beyond the reported figure.
   A datapath exhibiting double rounding would not show a maximum of 1.0.
3. A maximum of exactly 1.0 ULP with roughly half the results mis-rounded is the
   signature of **truncation**, measured above at max 1.0000 / mean 0.5001 /
   49.98 % exactly rounded.

The reported Table 12 row (max 1.0, mean 0.2841, σ 0.318, 71.6 % exactly
rounded) matches none of these. It is also **internally inconsistent**: if a
fraction *q* of results are one ULP away from correct, the mean ULP error is
0.25 + 0.5*q*. A mean of 0.2841 implies *q* ≈ 6.8 %, that is 93.2 % exactly
rounded, not 71.6 %; and 71.6 % exactly rounded implies a mean of about 0.39,
not 0.2841. The four columns of that row cannot all describe the same
experiment.

## 7. Defects found

**F1 — `ks_prefix_adder` does not elaborate.** In the submitted file the prefix
arrays are declared `logic [W-1:0] g [0:STAGES]` and driven at index 0 by an
`always_comb` process and at indices 1..STAGES by continuous assignments.
Icarus Verilog 12 rejects this ("Unable to assign words of unresolved wire
array") and also warns that the `always_comb` has no sensitivities. The
LUT6_2-packed variant, which is the one the manuscript depends on, is
unaffected. Corrected in `rtl/ks_adder_prefix_fixed.sv` by making all stages
continuous.

**F2 — Eq. (9) does not hold in general.** See §4.

**F3 — Table 5 characterises a network the datapath does not contain.**
`fp_exp_add` sets `IW = EW + 2` and instantiates `ks_prefix_adder_lut6 #(.W(IW))`.
For FP32 and BF16 that is a **10-bit** network of **4** prefix stages and **25**
LUT6 sites, not the 8-bit, 3-stage, 17-site network of Table 5 and §4.2. For
FP16 it is a 7-bit, 3-stage, 14-site network, not a 5-bit one. Section 4.2's
"three [stages] for the 8-bit FP32/BF16 exponent and three for the 5-bit FP16
exponent" is therefore wrong for the design as written: the FP32/BF16 path has
four stages. The 1.27 ns delay and the 0.35 ns margin over CARRY8 are quoted
for a network one stage shallower and 8 sites smaller than the one built.

**F4 — Table 12 is internally inconsistent.** See §6.3.

## 8. Reproduction

    cd manuscript && ./scripts/run_all.sh

Requires `verilator`, `iverilog`, `yowasp-yosys`, `g++` with `libquadmath`.
Runtime is approximately 12 minutes, dominated by the width-12 exhaustive sweep.
