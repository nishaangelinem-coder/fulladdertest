const K = require('./build_revised.js');
const { P, H1, H2, H3, EQ, CAP, NOTE, BUL, CODE, TBL } = K;

module.exports = [
  H1('5. Experimental methodology'),
  P('Two distinct evidence bases are used in this paper and they are kept separate '
  + 'throughout. Implementation results — utilisation, timing, power — come from a '
  + 'Vivado flow and are reported in Section 5.1. Functional, structural and '
  + 'scheduling results come from simulation and elaboration and are reported in '
  + 'Section 5.2; these are independent of any synthesis run and of any tool licence. '
  + 'Section 5.4 states without qualification which figures in this paper rest on '
  + 'reports that are not yet in hand.'),

  H2('5.1 Synthesis and implementation'),
  P('All register-transfer-level description is synthesisable SystemVerilog-2012. '
  + 'Synthesis and implementation were performed in Vivado 2023.2 targeting '
  + 'xcvu9p-flga2104-2L-e at a 500 MHz constraint. Three Pblocks were used for '
  + 'placement: the significand DSP cluster, the prefix-adder cluster and the mesh '
  + 'interconnect. The 256 processing elements were compiled out-of-context to permit '
  + 'parallel synthesis. Clock uncertainty was set to [D3] ns. All resource and timing '
  + 'figures reported in Section 6 must derive from a single implementation run so that '
  + 'they reconcile; Section 6.3 identifies a point at which the figures carried over '
  + 'from earlier drafts do not.'),
  P('**[D9] Hardware platform.** The manuscript must state precisely where the design '
  + 'was validated. The XCVU9P-class Alveo card is the U200, which carries the XCU200; '
  + 'the U250 carries the XCU250, a four-SLR device that is not XCVU9P-equivalent. If '
  + 'validation was performed on hardware, the correct card must be named and the '
  + 'bitstream configuration reported; if the results are post-route only, the manuscript '
  + 'must say so and remove all board-validation language, including from the abstract.'),

  H2('5.2 Functional verification and cycle-accurate modelling'),
  P('**Exhaustive verification.** Where an input space is small enough to enumerate, it '
  + 'is enumerated. The carry-propagate network of the exponent path was compared '
  + 'against integer addition over its complete input space at every width from 2 to 12 '
  + 'bits, for the Kogge–Stone network in both its behavioural and its LUT6_2-packed '
  + 'forms, for the Brent–Kung network built from the same cell, and for a ripple-carry '
  + 'reference. The LUT6_2 black cell was checked over all sixteen combinations of its '
  + 'four inputs, and the initialisation constant was independently re-derived from (10) '
  + 'and compared against the published value on every functionally selected bit. The '
  + 'exponent unit was verified over its complete (e_A, e_B) space in both '
  + 'configurations. No sampling was used at any point in this group of experiments.'),
  P('**Structural census.** LUT6 site counts were obtained by elaborating the source of '
  + 'Appendix A, flattening the hierarchy and counting LUT6_2 instances, rather than by '
  + 'hand-counting from a formula. This is what permits the correction to (9) reported in '
  + 'Section 4.2.2 to be stated as a measurement rather than as an algebraic claim.'),
  P('**Cycle-accurate modelling.** Equation (17) was tested against a register-transfer '
  + 'model of the mesh of Section 3.2, built to the same dataflow: one register per hop '
  + 'eastbound, one register per hop southbound, a per-element multiply pipeline of depth '
  + 'L, and activations skewed one cycle per row. The arithmetic in that model is '
  + 'integer, deliberately, so that every element of the output matrix can be checked '
  + 'against a software GEMM; a cycle count is reported only for runs in which every '
  + 'output is correct. Accumulation depth K was swept from 16 to 512 and L from 1 to 10. '
  + 'This measures the schedule, which is what (17) predicts. It does not measure '
  + 'sustained throughput on hardware, which remains outstanding.'),
  P('**Tools.** Simulation used Verilator 5.020 and Icarus Verilog 12; elaboration and '
  + 'instance counting used Yosys 0.68. All three are open source, so the functional and '
  + 'structural results of Sections 6.1 and 4.2 carry no tool-licence dependency and are '
  + 'reproducible from the artifact of Appendix C by a reader without a Vivado seat.'),

  H2('5.3 Numerical accuracy'),
  P('The multiply path was characterised over 10⁷ pseudo-random operand pairs per '
  + 'configuration, drawn from a Mersenne Twister generator with exponents uniform over '
  + 'the normal range and significands uniform over their field, so that the whole binade '
  + 'structure is covered. Of these, 7,500,679 produced a finite non-zero result; the '
  + 'remainder exercised the flush-to-zero and overflow responses and are excluded from '
  + 'the error statistics because they are architectural responses rather than rounding '
  + 'outcomes. The error metric is'),
  EQ('ULP_error = |r_hw − r_ref| / ulp(r_ref),   ulp(x) = 2^(⌊log₂|x|⌋ − M)', '14'),
  P('For FP32 operands the reference r_ref requires no extended-precision library: the '
  + 'double-precision product of two FP32 values is **exact**, a 48-bit significand '
  + 'fitting the 53-bit format, so (14) can be evaluated directly and without rounding '
  + 'error in the reference itself. For the fused-versus-unfused comparison of '
  + 'Section 6.6 a 113-bit binary128 reference was used, since a + bc is not in general '
  + 'exact in double precision.'),
  P('A correctly rounded round-to-nearest-even result satisfies ULP_error ≤ 0.5; a '
  + 'faithfully rounded result satisfies ULP_error ≤ 1.0. The multiply and accumulate '
  + 'paths are characterised as separate experiments. Because they are separate, a bound '
  + 'observed on the multiply path alone cannot be attributed to an interaction between '
  + 'the two — the reasoning Section 6.6 applies to the double-rounding question.'),

  H2('5.4 Register of outstanding evidence'),
  P('The following figures in this paper rest on reports that are not in hand. They are '
  + 'marked at each point of use and are listed here so that no reader has to reconstruct '
  + 'the list. Nothing in Sections 6.1, 4.2.2 or 6.5 depends on any of them.'),
  BUL('**[D1]** Per-processing-element LUT and flip-flop attribution, from '
  + 'report_utilization -hierarchical. Table 9 cannot be completed without it, and the '
  + 'paper’s principal claim cannot be defended without Table 9.'),
  BUL('**[D2]** Out-of-context synthesis of mappings M1 and M2 under constraints '
  + 'identical to M3, with full DSP48E2 instantiations. Table 4 and Appendix B.'),
  BUL('**[D3]** Post-route per-stage delays, clock uncertainty and the named critical '
  + 'path. Tables 6, 10 and 11.'),
  BUL('**[D4]** Accumulation depth K at which each throughput figure was taken, and the '
  + 'measurement instrument. Table 12. The model of (17) is separately validated and '
  + 'does not depend on this.'),
  BUL('**[D5]** Whether the product is rounded to FP32 before entering the accumulator. '
  + 'Section 4.3 and Section 6.6.'),
  BUL('**[D6]** One multiply–accumulate per element per cycle in 16-bit modes, or two. '
  + 'Section 3.3 and Table 12.'),
  BUL('**[D7]** Junction temperature, ambient, airflow and process corner for the power '
  + 'estimate. Table 17.'),
  BUL('**[D8]** A vendor-supported baseline synthesised on the same device under the '
  + 'same constraints. Table 18.'),
  BUL('**[D9]** The board, if any. Section 5.1.'),
];
