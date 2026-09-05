# Data checklist — placeholders in the revised manuscript

Every `[D#]` token in the manuscript maps to one row below. Nothing else is missing.
Delete each token as it is filled. The manuscript is submission-ready once all nine are closed.

| Tag | Where | What is needed | Why it blocks submission |
|---|---|---|---|
| **[D1]** | Table 7, §6.1, §7.1 | `report_utilization -hierarchical` down to one processing element. Attribute all 2,665 LUT and 2,923 FF. | The LUT-bound claim is the paper's thesis. Without knowing where the LUTs go, a reviewer cannot distinguish an architectural result from a synthesis defect (blocked optimisation across your Pblock boundaries). 2,665 LUTs for an FMA whose multiplier is in DSP blocks is 3× the expected figure and *will* be challenged. |
| **[D2]** | Table 4, §4.1, Appendix B, §7.3 | Out-of-context synthesis of mapping **M1** (two-tile PCIN shift cascade) and **M2** (three-tile schoolbook) under constraints identical to M3. LUT, FF, DSP, stage delay for each. Full DSP48E2 instantiations with all attributes. | Highest-value experiment outstanding. If M1 wins — which §6.1's resource balance predicts — the array should be rebuilt on M1 before submission and all downstream results regenerated. Publishing M3 without this comparison invites the reviewer to make the argument for you, in the rejection. |
| **[D3]** | Tables 5, 8, 9; §5 | `report_timing -of_objects` per-stage post-route delays, clock uncertainty, named critical path. `report_utilization` LUT6 site count for the Kogge–Stone and Brent–Kung networks. | WNS +0.42 ns bounds every stage at 1.533 ns. The old Table 3 estimates (1.91, 1.89, 1.62 ns) violate this. The contradiction is visible on inspection. |
| **[D4]** | §5, §6.3, Table 11 | Accumulation depth *K* for each throughput measurement; measurement method (XRT wall-clock / AXI perf monitor / ILA cycle count); a sweep of *K* from 16 to 512. | Equation (16) is the paper's predictive contribution. It is falsifiable and must be tested against measurement, not just asserted. A fitted curve with residual turns §6.3 from an explanation into a design rule. |
| **[D5]** | §4.3, §6.4 | Whether the product is rounded to FP32 *before* entering the accumulator. | Determines whether the unit is genuinely fused, and is the most likely cause of the 1-ULP worst case. If it is rounded, the word "fused" must go. Two remedies are laid out in §6.4 — pick one. |
| **[D6]** | §3.3, Table 10 | One MAC per PE per cycle in 16-bit modes, or two (SIMD)? | Determines peak throughput, all efficiency figures, and all GFLOPS/W. The manuscript currently assumes single-issue; if SIMD, §3.3 must describe the packed datapath and Table 10 doubles peak / halves η. |
| **[D7]** | Table 14, §5 | Junction temperature, ambient, airflow, process corner (typical vs maximum). If board-measured: instrument and method. | 2.8 W static for a VU9P is optimistic; XPE typically gives 4–6 W at 85 °C max corner. The abstract must not state 18.3 W as measured if it is estimated. |
| **[D8]** | Table 15, §5 | Vitis BLAS `gemm` or a Vivado Floating-Point Operator (PG060) PE synthesised on the same device under the same constraints. | The old 2.7×/1.9×/1.6× speedups were against an undefined in-house baseline using 3.5× the DSPs for 37% of the throughput. That reads as a strawman and discredits the surrounding results. The comparison stands without the speedups. |
| **[D9]** | §5 | The actual board. The XCVU9P-class Alveo card is the **U200** (XCU200); the U250 carries the XCU250, a four-SLR device. If post-route only, say so and delete all board-validation language. | The abstract's hardware-validation claim is the strongest empirical statement in the paper. It must be exactly right. |

---

## What changed from v3

**Structure.** Fourteen sections compressed to eight, IMRaD-aligned. A **Methodology** section (§5) has been added — it was absent entirely, which is a standing objection at every target venue. RTL moved to appendices.

**Framing.** Contributions reorganised around the LUT-bound finding rather than around the Karatsuba/Kogge–Stone combination. Combination novelty over three components dated 1962, 1973 and 2015 does not carry a Q1 paper; the 3.85:1 resource inversion does, because it changes what the field should optimise.

**Corrected without new data:**

- Stream bandwidth 256 GB/s → **32.77 GB/s** (Eq. 4). 512 bit × 512 MHz ÷ 8.
- Circular roofline argument replaced by the operational-intensity derivation (Eq. 15) and the fill/drain model (Eq. 16). The array is shown to sit *at* the ridge, which excludes the bandwidth explanation and is a better result than the one it replaces.
- Memory table: URAM is 36 KB/block, so 2.25 MB → 144 KB, 9.0 MB → 576 KB, total 12.4 MB → ≈873 KB. Bit/byte confusion, 8–16×.
- Table 6 BRAM/URAM counts reconciled with the allocation in Table 3 (were 288/48, now 17/20).
- Exponent intermediate width 9 bit → **10 bit signed**; nine bits cannot represent the underflow side of $e_A+e_B-127 \in [-125, 381]$.
- Kogge–Stone cell count via Eq. (9): 24 → **17** for the 8-bit instance.
- LUT6 packing claim corrected: **one** black cell per LUT6_2 (four inputs, two outputs), not two per LUT6. `INIT = 64'hF8F8F8F8CC00CC00` given in Appendix A.
- Karatsuba reframed as one of three mappings in a design-space exploration, with the two-tile PCIN-shift cascade restored as the correct baseline. This converts the paper's most exposed flaw into a result.
- FTZ justification corrected — it does not remove leading-zero detection. Multiply and accumulate normalisers separated throughout; the accumulate path's LZD and barrel shifter are now stated as irreducible and identified as a leading LUT consumer.
- "1.0 ULP consistent with correct rounding" → **faithfully rounded**, with the double-rounding mechanism named and two remedies given.
- A100: 312 TFLOPS (sparse) → **156 TFLOPS dense, 390 GFLOPS/W**.
- §11.2 and §13.2 rewritten from scratch — both contained unparseable sentences and §13.2 had a verbatim duplicated sentence.
- Dataflow direction made consistent (west→east).
- Rounding-mode table no longer lists two defaults.
- Acknowledgements pluralised.

**References.** 19 → 22, with the fatal `arXiv:2501.XXXXX` placeholder flagged for removal, the two suspect arXiv identifiers flagged for verification, and the blog post and vendor whitepaper replaced with Micikevicius *et al.* and Kalamkar *et al.* Kung & Leiserson, Jouppi *et al.*, de Dinechin & Pasca, FBLAS, PG060 and OCP MX added. **Still 13–33 short of venue norms** — the under-cited areas are listed at the end of the reference section.

**Figures.** Not carried over. The old draft's 22 figures are excessive; target ~10. Figures 2 (taxonomy), 16 (roofline), 19 (efficiency) and 22 (latency vs batch) should be dropped or rebuilt — Figure 16 in particular cannot be reproduced honestly, since its intensity values were back-computed from the throughput it purported to explain. Replace it with a plot of measured η against Eq. (16).

**Venue.** The v3 template was *Sādhanā*, which is not Q1. Target IEEE TVLSI, IEEE TCAS-I or ACM TRETS; TRETS is the most receptive to the LUT-bound framing and to the design-space-exploration structure, and effectively expects an artifact release, which would help.
