const K = require('./build_revised.js');
const { P, H1, H2, H3, EQ, CAP, NOTE, BUL, CODE, TBL } = K;

module.exports = [
  H1('7. Discussion'),

  H2('7.1 Scaling is bounded by LUTs, and where they go determines the ceiling'),
  P('At approximately 2,665 CLB LUTs per FP32 processing element, per-element logic '
  + 'scales linearly with element count and the device ceiling is reached quickly. A '
  + '32 × 32 FP32 mesh comprises 1,024 elements and projects to roughly 2.31 times '
  + 'the 1,182,240 LUTs available on the XCVU9P, while its DSP demand of 4,096 tiles '
  + '(or 2,048 under mapping M1) remains inside the 6,840 available and far inside the '
  + '12,288 of an XCVU13P. The LUT wall binds first, and it does so in every precision '
  + 'mode: a 32 × 32 mesh of the leaner 16-bit elements, which omit the significand '
  + 'recombination logic entirely, still projects to approximately 148% of the XCVU9P '
  + 'LUT budget.'),
  P('Four routes reduce per-element LUT cost, ordered by the attribution that Table 9 '
  + 'will supply.'),
  BUL('**Eliminate soft recombination.** Under mapping M1 the carry-save tree and '
  + 'carry-propagate adder disappear entirely, removing the 312 LUTs of Table 4 and, '
  + 'more significantly, the pipeline stage they occupy. If Table 9 confirms this as a '
  + 'leading term, M1 is decisive rather than merely preferable.'),
  BUL('**Share the accumulate normaliser.** The leading-zero detector and barrel shifter '
  + 'of Section 4.3 are the structures that cannot be removed by any arithmetic '
  + 'reformulation. One physical normaliser and rounder time-multiplexed across a pair '
  + 'of elements at a doubled clock halves this cost, at the price of a second clock '
  + 'domain and its crossing logic.'),
  BUL('**Restructure the accumulation.** Removing FP32 multiplication from the inner '
  + 'element and accumulating through a shared FP32 reduction tree at the column output '
  + 'leaves only 16-bit multipliers in the mesh. This is the cheapest route to a '
  + '32 × 32 array and sacrifices native FP32 GEMM.'),
  BUL('**Change device class.** An XCVU13P raises the LUT ceiling directly; a Versal '
  + 'device with hardened AI Engine vector tiles absorbs the GEMM into dedicated silicon '
  + 'and removes the question.'),
  P('One quantity in this ordering is now known rather than conjectured. By Table 5 the '
  + 'exponent prefix network costs 25 LUT6 sites per element, which is 0.94% of the '
  + 'per-element budget. The exponent path is therefore not a route to the ceiling, and '
  + 'the LUT6_2 packing of Section 4.2, although it halves that path’s cost, cannot on '
  + 'its own move the scaling limit. This is worth stating plainly because the '
  + 'contribution is real but its leverage is small, and a reader who inferred otherwise '
  + 'from the emphasis given to it would be misled. The packing matters as a technique '
  + 'and as a correction to the literature’s cell-count arithmetic; it does not matter '
  + 'as a scaling remedy.'),
  P('The general point survives the specific arithmetic: on a modern UltraScale+ device, '
  + 'the cost of a floating-point processing element is dominated by the format '
  + 'machinery — alignment, normalisation, rounding, special-value handling — rather '
  + 'than by the multiplication it exists to perform. Optimisation effort directed at '
  + 'the multiplier is directed at 15% of the resource envelope.'),

  H2('7.2 Positioning against GPU and ASIC accelerators'),
  P('Direct comparison against data-centre accelerators is not informative and is not '
  + 'attempted. An NVIDIA A100 (SXM4) delivers 156 TFLOPS of dense FP16 Tensor Core '
  + 'throughput at a 400 W thermal design power, or approximately 390 GFLOPS/W on a '
  + '7 nm process. The frequently quoted 312 TFLOPS figure applies to structured '
  + 'sparsity and is not used here. This is a factor of roughly 29 in energy efficiency '
  + 'across a factor of 22 in power envelope and two process nodes; the comparison '
  + 'establishes only that the two devices occupy different classes.'),
  P('The defensible claim concerns latency determinism rather than efficiency, and (17) '
  + 'now makes it quantitative. The array is statically scheduled, so end-to-end latency '
  + 'for a given problem shape is a fixed cycle count with no variance: for an '
  + 'accumulation of depth K it is exactly K + 2(N − 1) + L cycles, a figure that '
  + 'Section 6.4 verifies rather than estimates. GPU kernel-launch overhead alone is '
  + 'typically of the order of 10 µs and is subject to scheduling jitter, which places a '
  + 'floor on batch-1 response time that is independent of arithmetic throughput. For '
  + 'applications in which a bounded worst-case response is a requirement rather than a '
  + 'preference — radar signal processing, closed-loop control, low-latency inference in '
  + 'instrumentation — a fully floating-point, IEEE-754-rounded datapath with '
  + 'deterministic latency addresses a requirement that a GPU does not. Efficiency '
  + 'comparison against edge-class parts is similarly constrained: the Google Edge TPU '
  + 'is INT8-only and admits no floating-point GFLOPS/W figure, and NVIDIA Jetson-class '
  + 'figures are reported through a software runtime that does not isolate the GEMM '
  + 'datapath.'),

  H2('7.3 Limitations'),
  P('Five limitations are stated explicitly.'),
  BUL('**Evidence base.** The utilisation, timing and power figures of Sections 6.2, '
  + '6.3 and 6.8 rest on reports enumerated in Section 5.4 and not yet in hand. The '
  + 'principal claim of the paper — the 3.85:1 resource inversion — is one of them, and '
  + 'until Table 9 is populated a reviewer cannot distinguish an architectural result '
  + 'from a synthesis defect. The results of Sections 4.2 and 6.1 and the model of '
  + 'Section 6.4 do not depend on any of this and stand independently.'),
  BUL('**Rounding.** The accuracy of the multiply path is not established. '
  + 'Section 6.5 shows that the figures reported in earlier drafts cannot all describe '
  + 'one experiment, and Section 6.6 withdraws the mechanism previously blamed for them. '
  + 'The measurement must be repeated against the reference configurations of Table 14 '
  + 'before the datapath is characterised as faithfully or correctly rounded, and the '
  + 'word “fused” must not be used until [D5] is answered.'),
  BUL('**Exponent-path characterisation.** The functional claims of Section 4.2 — the '
  + 'LUT6_2 packing, the corrected cell count and the bias fold — are verified at the '
  + 'widths the datapath instantiates. The delay comparison against CARRY8 is not: it '
  + 'was quoted for a three-stage 8-bit network rather than the four-stage 10-bit '
  + 'network that is built, and must be re-measured [D3].'),
  BUL('**Fixed tile geometry.** The 16 × 16 tile is fixed at synthesis. '
  + 'Equation (17) shows that efficiency depends strongly on accumulation depth, falling '
  + 'to 30.2% at K = 16; problems whose K dimension is short are served poorly, and '
  + 'adaptive tile geometry is required to address them.'),
  BUL('**Mantissa mapping.** The reported build uses the four-tile Karatsuba mapping '
  + 'M3. Section 4.1 argues, and Section 6.2 supports, that this mapping optimises the '
  + 'wrong objective for a LUT-bound design. The comparison against M1 [D2] is '
  + 'outstanding, and if it favours M1 the array should be rebuilt before publication.'),

  H2('7.4 Threats to validity'),
  P('Three threats deserve statement, because each bounds a result that is otherwise '
  + 'presented as firm.'),
  P('**The cycle-accurate model is not the implemented mesh.** Section 6.4 verifies (17) '
  + 'against a model built to the dataflow of Section 3.2, with integer arithmetic and '
  + 'no memory subsystem. It establishes that the schedule implied by that dataflow '
  + 'obeys (17) exactly, and it establishes the interpretation of L. It does not '
  + 'establish that the implemented mesh obeys (17), because the implemented mesh '
  + 'contains a DMA path, a weight-reload sequence and a double-buffered URAM subsystem '
  + 'that the model omits. Those are precisely the mechanisms [D4] is designed to '
  + 'expose. The correct reading is that (17) is a lower bound on cycle count that the '
  + 'dataflow attains exactly, and that any hardware shortfall against it is attributable '
  + 'to the omitted subsystems rather than to the model.'),
  P('**Exhaustive verification bounds function, not timing.** The results of Section 6.1 '
  + 'are as strong as functional evidence can be, since they enumerate rather than '
  + 'sample. They say nothing whatever about delay, power or placement, and no claim of '
  + 'that kind is drawn from them here.'),
  P('**The rounding reference implementation is not the authors’ datapath.** Table 14 '
  + 'characterises an implementation built to the description in Sections 3.1 and 4.3, '
  + 'not the RTL that produced the figures in earlier drafts. Its role is diagnostic: it '
  + 'establishes what each named defect looks like, and thereby what the reported '
  + 'figures cannot be. It does not establish what the authors’ datapath does, which '
  + 'only re-measurement will settle.'),
  P('Planned work comprises adaptive tile sizing driven by (17), integration with the '
  + 'Vitis AI runtime, and an FP8 (E4M3/E5M2) path for large-language-model inference '
  + 'under the IEEE 754-2019 extensions [4] and the OCP microscaling formats [20].'),

  // ------------------------------------------------------------- conclusion
  H1('8. Conclusion'),
  P('A systolic IEEE-754 mixed-precision GEMM datapath has been described and '
  + 'characterised for the Virtex UltraScale+ XCVU9P. The paper reports two classes of '
  + 'result and does not conflate them.'),
  P('The first class is established here without reliance on any synthesis run. The '
  + 'exponent datapath is functionally correct over its complete input space: '
  + '178,956,928 comparisons across four carry-propagate topologies at widths 2 through '
  + '12, the entire truth table of the LUT6_2 black cell, and every operand pair of both '
  + 'exponent-unit configurations, with no mismatch and with every overflow and '
  + 'underflow classification exercised. The LUT6_2 packing is confirmed and its '
  + 'initialisation constant verified. The prefix cell-count formula is corrected to '
  + 'C(W) = W⌈log₂W⌉ − (2^⌈log₂W⌉ − 1), the previous form being the '
  + 'power-of-two special case, and the widths the datapath actually instantiates are '
  + 'identified as 10 and 7 rather than 8 and 5 — giving four prefix stages and 25 LUT6 '
  + 'sites on the FP32 and BF16 path. The fill-and-drain model η(K) = K/(K + 2(N−1) + L) '
  + 'is shown to be exact, with identically zero residual over accumulation depths from '
  + '16 to 512 and pipeline latencies from 1 to 10, and L is identified as the '
  + 'per-element multiply pipeline depth alone. This converts (17) from an explanation '
  + 'into a design rule: the accumulation depth required for a target efficiency is '
  + 'K = η(2(N−1) + L)/(1 − η).'),
  P('The second class is the implementation result, and it is reported with its evidence '
  + 'status attached. A 16 × 16 weight-stationary mesh is reported to occupy 57.7% '
  + 'of device LUTs against 15.0% of DSP slices, a 3.85:1 imbalance that would invert '
  + 'the resource assumption underlying DSP-minimising floating-point arithmetic on '
  + 'FPGA, to close timing at 512 MHz, and to sustain 108.4, 216.8 and 243.1 GFLOPS in '
  + 'FP32, BF16 and FP16 modes at an estimated 18.3 W. The hierarchical utilisation '
  + 'report that would allow the first of these to be defended, the static-timing report '
  + 'that would allow the second to be checked, and the mapping comparison that would '
  + 'determine whether the array was built on the right decomposition, are enumerated in '
  + 'Section 5.4 and are outstanding. One quantity within that claim is now settled '
  + 'independently and works against the emphasis of earlier drafts: the exponent path '
  + 'accounts for 0.94% of the per-element LUT budget, so whatever consumes 2,665 LUTs '
  + 'per element, it is not the prefix adder.'),
  P('Two claims made in earlier drafts are withdrawn rather than revised. The multiply '
  + 'path is not characterised as faithfully rounded, because the reported statistics '
  + 'are mutually inconsistent and no dispersion of 0.318 is attainable under any '
  + 'one-unit mixture. Double rounding is not the mechanism, because it produces an '
  + 'unbounded error under cancellation — measured at 27,404 units in the last place — '
  + 'rather than the 1-unit bound it was invoked to explain. The remaining questions are '
  + 'stated precisely enough to be answered by measurement.'),

  // ----------------------------------------------------------- acknowledgements
  H1('Acknowledgements'),
  P('The authors thank the Department of Electronics and Communication Engineering for '
  + 'access to the Vivado Design Suite and the FPGA infrastructure used for synthesis '
  + 'and place-and-route.'),
];
