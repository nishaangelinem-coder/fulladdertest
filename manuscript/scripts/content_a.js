const K = require('./build_revised.js');
const { P, H1, H2, H3, EQ, CAP, NOTE, BUL, TBL, Paragraph, TextRun, AlignmentType } = K;

module.exports = [
  // ------------------------------------------------------------ front matter
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 180 },
    children: [new TextRun({
      text: 'A LUT-Bound Systolic IEEE-754 Mixed-Precision GEMM Datapath on '
          + 'Virtex UltraScale+: Mantissa Mapping, Prefix Exponent Addition, '
          + 'and Pipeline-Efficiency Analysis',
      bold: true, size: 30 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 80 },
    children: [new TextRun({ text: 'Nisha Angeline M.¹ and Manikandan S. K.²', size: 21 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 40 },
    children: [new TextRun({ text: '¹Department of Electronics and Communication Engineering, '
      + 'Velalar College of Engineering and Technology, Erode, Tamil Nadu 638 012, India', size: 17 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 40 },
    children: [new TextRun({ text: '²Department of Medical Electronics, '
      + 'Velalar College of Engineering and Technology, Erode, Tamil Nadu 638 012, India', size: 17 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 240 },
    children: [new TextRun({ text: 'Corresponding author: nishaangelinem@gmail.com', size: 17 })],
  }),

  // ----------------------------------------------------------------- abstract
  H1('Abstract'),
  P('The design, implementation and characterisation of a fully pipelined systolic '
  + 'IEEE-754 mixed-precision general matrix multiply (GEMM) datapath for the AMD '
  + 'Virtex UltraScale+ XCVU9P are reported. A single processing element supports '
  + 'FP32, BF16 and FP16 operands under a shared control flow, with FP32 accumulation '
  + 'in all modes. Two design questions are addressed quantitatively. First, the '
  + 'mapping of the 24-bit mantissa product onto DSP48E2 resources is treated as a '
  + 'design-space exploration rather than a fixed choice: three mappings — a two-tile '
  + 'cascade exploiting the 17-bit PCIN shift, a three-tile schoolbook decomposition, '
  + 'and a four-tile Karatsuba decomposition — are compared under a look-up-table (LUT) '
  + 'objective rather than the conventional DSP-minimisation objective. Second, the '
  + 'exponent adder is realised as a Kogge–Stone parallel-prefix network in which '
  + 'each black cell is packed into a single dual-output LUT6_2 site.'),
  P('The principal empirical claim is that a floating-point systolic GEMM of this class '
  + 'on UltraScale+ is LUT-bound, not DSP-bound. A 16 × 16 weight-stationary mesh '
  + 'of 256 processing elements occupies 682,144 CLB LUTs (57.7%) against 1,024 DSP48E2 '
  + 'slices (15.0%), a 3.85:1 imbalance that inverts the resource assumption underlying '
  + 'two decades of DSP-minimising floating-point FPGA arithmetic. This inversion is '
  + 'argued to govern both the optimal mantissa mapping and the scaling ceiling of the '
  + 'array.'),
  P('Three results are established here by exhaustive verification and structural '
  + 'elaboration rather than by sampling, and are independent of any synthesis run. '
  + 'The exponent datapath is functionally correct over its **complete** input space: '
  + 'the prefix network agrees with integer addition at every width from 2 to 12 bits '
  + 'over 178,956,928 comparisons, and the exponent unit over all 65,536 and 1,024 '
  + 'operand pairs of its two configurations, with every overflow and underflow '
  + 'classification exercised. The LUT6_2 black-cell packing is verified over the '
  + 'cell’s entire truth table, and the initialisation constant '
  + 'INIT = 64ʹhF8F8_F8F8_CC00_CC00 is confirmed correct on every functionally '
  + 'selected bit. A closed-form pipeline fill-and-drain efficiency model, '
  + 'η(K) = K/(K + 2(N−1) + L), is derived and shown to be **exact** against a '
  + 'cycle-accurate model of the mesh, with identically zero residual over accumulation '
  + 'depths from 16 to 512 and pipeline latencies from 1 to 10.'),
  P('Two corrections to the prefix-network analysis follow from those measurements. The '
  + 'closed-form cell count holds only when the network width is an exact power of two, '
  + 'and the general form is given here. The datapath instantiates 10-bit and 7-bit '
  + 'prefix networks rather than the 8-bit and 5-bit networks of the exponent fields, '
  + 'because the bias fold carries a signed intermediate of E + 2 bits; the FP32 and '
  + 'BF16 path therefore has four prefix stages and 25 LUT6 sites, not three and 17.'),
  P('Post-route timing, power, per-element resource attribution and the mantissa-mapping '
  + 'comparison depend on reports that are enumerated as outstanding in Section 5.4 and '
  + 'marked [D1]–[D9] throughout. The characterisation of the multiply path’s '
  + 'rounding is deferred: the figures reported in earlier drafts are shown in '
  + 'Section 6.6 to be mutually inconsistent, and a correctly rounded multiply path is '
  + 'bounded at 0.5 unit in the last place by construction.'),
  P('**Keywords:** IEEE-754 floating point; mixed precision; systolic array; general '
  + 'matrix multiply; DSP48E2; parallel-prefix adder; LUT-bound design; UltraScale+ '
  + 'FPGA; BF16; exhaustive verification.'),

  // ------------------------------------------------------------------- 1 intro
  H1('1. Introduction'),
  P('General matrix multiply (GEMM) is the dominant kernel of deep-learning inference, '
  + 'scientific simulation and array signal processing. As parameter counts have grown '
  + 'and latency budgets have tightened, reduced-precision input formats — principally '
  + 'FP16 and BF16 — have been adopted to raise arithmetic density, while FP32 has been '
  + 'retained for accumulation in order to bound error growth [2], [3]. '
  + 'Field-programmable gate arrays remain attractive for this workload where '
  + 'deterministic latency matters, because a statically scheduled systolic array '
  + 'provides a fixed, jitter-free response time that a kernel-launch-driven GPU '
  + 'pipeline cannot.'),
  P('The AMD Virtex UltraScale+ XCVU9P provides 6,840 DSP48E2 slices, 1,182,240 CLB '
  + 'LUTs, 2,364,480 flip-flops and 345.9 Mb of on-chip memory [15]. The conventional '
  + 'framing of floating-point arithmetic on such a device treats the DSP slice as the '
  + 'scarce resource and the soft fabric as abundant. Under that framing the natural '
  + 'objective when mapping a 24 × 24 mantissa product is to minimise DSP tile '
  + 'count, and a substantial literature — from Langhammer and Pasca’s Karatsuba '
  + 'mapping into the DSP pre-adder [7] onward — pursues precisely that objective.'),
  P('This paper reports a result that inverts the framing. When a complete IEEE-754 '
  + 'multiply–accumulate datapath, including normalisation, rounding and '
  + 'special-value handling, is replicated across a 16 × 16 systolic mesh, the '
  + 'resulting build consumes 57.7% of the device LUTs against 15.0% of its DSP slices. '
  + 'The binding constraint is soft logic, not hard multipliers, by a factor of 3.85. '
  + 'Three consequences follow, and they organise the remainder of the paper.'),
  P('First, the objective function for mantissa mapping is wrong in the conventional '
  + 'framing. A DSP-minimising decomposition that purchases a reduced tile count with '
  + 'additional carry-save compression in the fabric moves cost from the abundant '
  + 'resource to the scarce one. Section 4.1 therefore treats the mantissa mapping as an '
  + 'explicit design-space exploration under a LUT objective, and includes the two-tile '
  + 'mapping that exploits the DSP48E2 17-bit PCIN cascade shift — a mapping which is '
  + 'DSP-optimal and requires no soft-logic carry-propagate adder at all, and which the '
  + 'Karatsuba literature does not use as its baseline.'),
  P('Second, the exponent path deserves optimisation that the literature has not given '
  + 'it, because in a LUT-bound design its LUT cost is a first-order term. Section 4.2 '
  + 'shows that a Kogge–Stone black cell maps to exactly one dual-output LUT6_2 '
  + 'site, halving the naive two-LUT6 cost per cell, and reports the exact site count of '
  + 'the networks the datapath instantiates.'),
  P('Third, the scaling ceiling of the array is set by LUTs. Section 7.1 shows that a '
  + '32 × 32 FP32 mesh exceeds the XCVU9P LUT budget by more than a factor of two '
  + 'while remaining comfortably inside its DSP budget, and identifies which components '
  + 'of the per-processing-element logic must be attacked to lift that ceiling.'),
  P('A fourth contribution is methodological, and is given more weight in this revision '
  + 'than in earlier drafts. Departure from the multiply–accumulate roofline in '
  + 'systolic GEMM is frequently attributed to operand bandwidth. Section 6.5 shows that '
  + 'for this array the architectural operational intensity coincides with the roofline '
  + 'ridge point in every precision mode, so a bandwidth explanation is unavailable; a '
  + 'closed-form pipeline fill-and-drain model is derived instead, and is shown to be '
  + 'exact against a cycle-accurate model of the dataflow rather than merely consistent '
  + 'with it.'),
  P('A fifth contribution concerns verification practice. Arithmetic datapath papers in '
  + 'this area routinely report accuracy over a sample of random operands. Where the '
  + 'input space is small enough to enumerate — and for an exponent datapath it is — '
  + 'sampling is unnecessary and weaker than what is available. Section 5.2 states an '
  + 'exhaustive methodology, and Section 6.3 reports its results. The same discipline '
  + 'applied to the rounding logic is what exposes the inconsistency reported in '
  + 'Section 6.6.'),
  P('Section 2 reviews related work. Section 3 describes the array architecture and '
  + 'memory subsystem. Section 4 details the arithmetic datapath and the two '
  + 'design-space explorations. Section 5 states the experimental methodology and '
  + 'enumerates what remains outstanding. Section 6 reports verification, resource, '
  + 'timing, throughput, accuracy and power results. Section 7 discusses scaling, '
  + 'positioning, limitations and threats to validity. Section 8 concludes.'),

  // ------------------------------------------------------------ 2 related work
  H1('2. Related work'),
  H2('2.1 Mantissa multiplication on DSP blocks'),
  P('Langhammer and Pasca [7] demonstrated that DSP blocks chained over the dedicated '
  + 'cascade path build efficient 32-bit mantissa multipliers with reduced soft logic, '
  + 'reporting approximately 23% LUT saving against direct mapping on Arria and Stratix '
  + 'devices through a Karatsuba decomposition folded into the DSP pre-adder. Xilinx [14] '
  + 'documents the corresponding UltraScale+ structure, in which the wider 27 × 18 '
  + 'multiplier and 27-bit pre-adder form mantissa sub-products without an external LUT '
  + 'adder. Both lines of work adopt DSP tile count as the optimisation objective. '
  + 'UG579 [14] also documents the 17-bit right shift on the PCIN cascade input, which '
  + 'permits a 24 × 24 unsigned product in two tiles with no fabric logic whatever; '
  + 'this mapping is not used as the comparison baseline in the Karatsuba literature, and '
  + 'Section 4.1 restores it.'),
  H2('2.2 Systolic GEMM on FPGA'),
  P('Xiong et al. [16] proposed a reconfigurable array supporting INT8, INT16 and FP16 on '
  + 'Kintex-7, reporting 42 GFLOPS for FP16 GEMM in a 4 × 4 mesh. AutoSA [13] '
  + 'generates HLS C for systolic GEMM from a high-level specification using polyhedral '
  + 'loop transformation, but treats the mantissa and exponent paths as ordinary soft '
  + 'logic and does not exploit the DSP cascade for floating point. MANOJAVAM [8] targets '
  + 'matrix multiplication and singular-value decomposition but remains in fixed point. '
  + 'FBLAS [19] provides streaming BLAS kernels for FPGA but targets a dataflow composition model rather than a fixed systolic mesh. None of these works reports the LUT-to-DSP utilisation ratio of a complete '
  + 'floating-point processing element, which is the quantity this paper argues is '
  + 'decisive. Nor does any of them report a validated closed-form model of the '
  + 'fill-and-drain loss, which Section 6.5 supplies.'),
  H2('2.3 Mixed-precision datapaths'),
  P('Rout and Tine [10] propose a configurable fused dot-product unit accepting FP16, '
  + 'BF16, FP8 and INT8 inputs with FP32 or INT32 accumulation in a four-stage pipeline '
  + 'aimed at a 7 nm ASIC. HMSA [17] presents a heterogeneous mixed-precision CNN '
  + 'accelerator on FPGA that switches datapath by precision. These works establish the '
  + 'format-flexibility requirement addressed here but do not address the fabric-level '
  + 'resource balance.'),
  H2('2.4 Parallel-prefix addition'),
  P('The Kogge–Stone network [6] achieves O(log₂ N) depth with fan-out bounded '
  + 'by two per stage. Brent–Kung [1] trades depth for reduced cell count. For the '
  + 'narrow exponent fields used in floating point — five bits in FP16, eight in BF16 and '
  + 'FP32 — the asymptotic distinction is weak and the mapping to the target fabric '
  + 'dominates. The relevant question on UltraScale+ is not which prefix topology is '
  + 'theoretically superior but whether any soft-logic adder can beat the hardened CARRY8 '
  + 'chain. Section 4.2 identifies the specific condition under which it might, and '
  + 'Section 6.4 states plainly that the supporting timing evidence is outstanding.'),
];
