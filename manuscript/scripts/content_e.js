const K = require('./build_revised.js');
const { P, H1, H2, H3, EQ, CAP, NOTE, BUL, CODE, TBL } = K;

module.exports = [
  H1('6. Results'),

  // ---------------------------------------------------- 6.1 verification
  H2('6.1 Functional verification of the exponent datapath'),
  P('Table 7 reports the verification coverage of Section 5.2. Every entry is an '
  + 'enumeration of a complete input space, not a sample, and every entry is clean.'),
  CAP('**Table 7.** Exhaustive verification coverage of the exponent datapath. '
  + '“Complete” denotes enumeration of the entire input space of the stated design.'),
  TBL([3100, 1500, 1900, 1500, 1360], [
    ['Design under test','Widths','Vectors','Coverage','Mismatches'],
    ['Kogge–Stone, behavioural','2–12','44,739,232','complete','0'],
    ['Kogge–Stone, LUT6_2 packed','2–12','44,739,232','complete','0'],
    ['Brent–Kung, LUT6_2 packed','2–12','44,739,232','complete','0'],
    ['Ripple carry (reference)','2–12','44,739,232','complete','0'],
    ['LUT6_2 black cell','—','16','complete','0'],
    ['fp_exp_add (FP32, BF16)','E = 8','65,536','complete','0'],
    ['fp_exp_add (FP16)','E = 5','1,024','complete','0'],
  ]),
  P('The four carry-propagate topologies together account for 178,956,928 comparisons '
  + 'against integer addition with no mismatch. The carry-in folding, in which the '
  + 'carry recurrence absorbs c_in as c = G | (P · c_in) rather than rippling it, is '
  + 'correct at every width, including the non-power-of-two widths the datapath uses. '
  + 'The separation of the XOR propagate used for the sum bits from the AND propagate '
  + 'used in the prefix network is likewise confirmed; conflating the two is a known '
  + 'source of silent error when the carry-in is folded in this way, and the '
  + 'enumeration excludes it.'),
  P('For the exponent unit the classification boundaries matter as much as the '
  + 'arithmetic. In the 8-bit configuration the enumeration exercised 8,385 overflow '
  + 'classifications, 8,256 underflow classifications and 48,895 in-range results, and '
  + 'in the 5-bit configuration 153, 136 and 735 respectively, all correct. The signed '
  + '10-bit intermediate of Section 3.1 is thereby confirmed both necessary and '
  + 'sufficient: the enumeration includes the operand pairs that drive e_P to −125, '
  + 'which a nine-bit intermediate cannot represent, and none overflows the ten-bit '
  + 'range whose extreme is 381.'),
  P('The LUT6_2 packing of Section 4.2.3 is confirmed on all sixteen input '
  + 'combinations, and the initialisation constant, re-derived independently from (10), '
  + 'agrees with the published value on every functionally selected bit. The packing '
  + 'claim of this paper therefore stands on enumeration rather than on inspection of a '
  + 'truth table by hand.'),
  NOTE('One defect was found in the reference source and is corrected in Appendix A. In '
  + 'the behavioural variant the prefix arrays were declared as unpacked arrays of '
  + 'variables and driven at index 0 by an always_comb process and at the remaining '
  + 'indices by continuous assignments. Icarus Verilog 12 rejects the mixture, and the '
  + 'always_comb block is left without sensitivities. Making every stage continuous '
  + 'repairs it. The LUT6_2-packed variant, which is the module the results depend on, '
  + 'is unaffected and elaborates as written.'),

  // ---------------------------------------------------- 6.2 utilisation
  H2('6.2 Resource utilisation'),
  P('Table 8 gives post-implementation utilisation for the 16 × 16 FP32 mesh.'),
  CAP('**Table 8.** Post-implementation resource utilisation on XCVU9P.'),
  TBL([3000, 2100, 2100, 2160], [
    ['Resource','Available','Used','Utilisation (%)'],
    ['CLB LUTs','1,182,240','682,144','57.7'],
    ['CLB flip-flops','2,364,480','748,320','31.6'],
    ['DSP48E2 slices','6,840','1,024','15.0'],
    ['BRAM36 equivalent','2,160','17','0.8'],
    ['URAM (288 Kb)','960','20','2.1'],
    ['BUFGCE / MMCM','480 / 60','12 / 2','2.5 / 3.3'],
    ['IOB','832','124','14.9'],
  ]),
  P('The BRAM and URAM entries agree with the allocation of Table 3 (34 BRAM18 = 17 '
  + 'BRAM36; 4 + 16 = 20 URAM). Earlier drafts reported 288 BRAM36 and 48 URAM, which '
  + 'cannot be reconciled with the stated allocation; the figures above are the '
  + 'reconciled ones and must be confirmed against a single utilisation report.'),
  P('The result of interest is the ratio. The design occupies 57.7% of LUTs against '
  + '15.0% of DSP slices — a 3.85:1 imbalance in favour of DSP headroom. The device has '
  + 'room for 5,816 further DSP tiles and for only 500,096 further LUTs. Every '
  + 'additional processing element costs approximately 2,665 LUTs and four DSP tiles, so '
  + 'the LUT budget is exhausted after roughly 187 further elements while the DSP budget '
  + 'would support 1,454. Soft logic is the binding constraint by a factor of nearly '
  + 'eight at the margin.'),
  P('This inverts the resource assumption underlying DSP-minimising mantissa '
  + 'decomposition, and it is the paper’s principal claim. Its credibility rests '
  + 'entirely on knowing where the LUTs go, which requires Table 9.'),
  CAP('**Table 9.** Per-processing-element LUT and flip-flop attribution.'),
  TBL([4200, 1700, 1700, 1760], [
    ['Component','LUT','FF','% of PE LUT'],
    ['Significand DSP wrapper and operand unpack','[D1]','[D1]',''],
    ['Significand recombination (CSA tree + CPA, M3 only)','312','248','11.7'],
    ['Exponent prefix adder and bias fold','[D1]','[D1]',''],
    ['Multiply normaliser and rounder','[D1]','[D1]',''],
    ['Accumulate normaliser (LZD + barrel shifter)','[D1]','[D1]',''],
    ['Floating-point adder','[D1]','[D1]',''],
    ['Interconnect and pipeline registers','[D1]','[D1]',''],
    ['Precision multiplexing and control','[D1]','[D1]',''],
    ['Total per PE','2,665','2,923','100'],
  ]),
  NOTE('**[D1] outstanding, and not optional.** Dividing Table 8 by 256 gives 2,665 LUTs '
  + 'and 2,923 flip-flops per processing element. This is high for a floating-point '
  + 'multiply–accumulate unit whose multiplier resides in hard DSP blocks — a soft FP32 '
  + 'adder, normaliser and rounder typically occupies 700–900 LUTs. Three explanations '
  + 'must be discriminated by the hierarchical report: genuine cost in the accumulate '
  + 'normaliser and interconnect registers; replicated control logic that could be '
  + 'shared across a row or column; or optimisation blocked across Pblock boundaries by '
  + 'dont_touch and keep_hierarchy attributes. The third would be a synthesis defect '
  + 'rather than an architectural result. One quantity is now known independently: by '
  + 'Table 5 the exponent prefix adder accounts for 25 LUT6 sites per element in FP32 '
  + 'and BF16 modes, which is 0.94% of the per-element budget. The exponent path is '
  + 'therefore *not* where the LUTs go, and the attribution must be sought in the '
  + 'accumulate normaliser, the interconnect registers and the control logic.'),

  // ---------------------------------------------------- 6.3 timing
  H2('6.3 Timing'),
  CAP('**Table 10.** Post-route static timing summary (Vivado 2023.2, '
  + 'xcvu9p-flga2104-2L-e).'),
  TBL([4400, 4960], [
    ['Metric','Value'],
    ['Target clock period','1.953 ns (512 MHz)'],
    ['Worst negative slack, setup','+0.42 ns'],
    ['Worst hold slack','+0.11 ns'],
    ['Total negative slack','0.000 ns'],
    ['Clock uncertainty applied','[D3]'],
    ['Critical path','[D3]'],
    ['Achievable f_max','535 MHz'],
  ], { center: false }),
  CAP('**Table 11.** Post-route per-stage delay of the processing-element pipeline.'),
  TBL([800, 2900, 3700, 1960], [
    ['Stage','Function','Key logic','Post-route delay (ns)'],
    ['S1','Operand decode and unpack','multiplexer, sign XOR','[D3]'],
    ['S2','Significand partial products','DSP48E2','[D3]'],
    ['S3','Significand recombination','DSP cascade (+ CSA, M3)','[D3]'],
    ['S4','Exponent prefix add','Kogge–Stone, 10-bit, 4 stages, 25 LUT6_2 sites','[D3]'],
    ['S5','Product normalisation','1-bit conditional shift','[D3]'],
    ['S6','Rounding','round/sticky logic, increment','[D3]'],
    ['S7','Accumulate, normalise, output','FP adder, LZD, barrel shift','[D3]'],
  ], { center: false }),
  NOTE('**[D3] outstanding, and one inconsistency must be resolved with it.** A worst '
  + 'negative slack of +0.42 ns against a 1.953 ns period bounds every stage delay at '
  + '1.533 ns before clock uncertainty is deducted. The stage estimates carried in '
  + 'earlier drafts — 1.91 ns for S3, 1.89 ns for S7 and 1.62 ns for S4 — each exceed '
  + 'that bound, and the 1.91 ns figure still appears in Table 4 of this revision '
  + 'because it is the only mapping figure available. The two cannot both be right, and '
  + 'a reviewer will identify the contradiction on inspection. Table 11 must be '
  + 'populated from report_timing -of_objects on the implemented design and every entry '
  + 'reconciled with Table 10. Note also that the earlier S4 entry of 1.62 ns was the '
  + 'CARRY8 baseline delay, not the Kogge–Stone figure, and that S4 is in any case a '
  + 'four-stage 10-bit network rather than the three-stage 8-bit network for which the '
  + 'earlier figures were quoted.'),

  // ---------------------------------------------------- 6.4 throughput
  H2('6.4 Throughput and the pipeline-efficiency model'),
  CAP('**Table 12.** Peak and sustained throughput, 16 × 16 mesh at 512 MHz. Peak '
  + 'is the multiply–accumulate roofline. Single-issue processing elements are assumed '
  + '[D6]; the accumulation depth at which each sustained figure was taken is '
  + 'outstanding [D4].'),
  TBL([3100, 1500, 1600, 1800, 1360], [
    ['Mode','MACs/cycle','Peak (GFLOPS)','Sustained (GFLOPS)','η (%)'],
    ['FP32 × FP32 → FP32','256','262.1','108.4','41.4'],
    ['BF16 × BF16 → FP32','256','262.1','216.8','82.7'],
    ['FP16 × FP16 → FP32','256','262.1','243.1','92.7'],
    ['FP32 × FP16 → FP32','256','262.1','130.2','49.7'],
  ]),
  H3('6.4.1 The bandwidth explanation is unavailable'),
  P('It is tempting to attribute the shortfall from peak to operand bandwidth, but the '
  + 'arithmetic forbids it. From (4) the stream roof is 32.77 GB/s, giving a roofline '
  + 'ridge point of'),
  EQ('I_ridge = 262.1 / 32.77 = 8.0 FLOP/byte', '15'),
  P('The architectural operational intensity of a weight-stationary N × N tile '
  + 'follows directly from the dataflow. Per accumulation step the array fetches one '
  + 'N-element column of A and performs N² multiply–accumulate operations, that is '
  + '2N² floating-point operations:'),
  EQ('I_arch = 2N² / (N · w_A) = 2N / w_A', '16'),
  P('where w_A is the operand width in bytes. For N = 16: I_arch = 8.0 FLOP/byte for '
  + 'FP32 operands (w_A = 4) and 16.0 FLOP/byte for 16-bit operands (w_A = 2). '
  + 'Comparing with (15), the array sits exactly at the ridge point in FP32 and a factor '
  + 'of two to the compute-bound side of it in the 16-bit modes. The design is '
  + 'bandwidth-balanced by construction; the weight-stationary schedule was chosen '
  + 'precisely to achieve this, and it does. Operand bandwidth therefore cannot account '
  + 'for the shortfall in Table 12, and any roofline plot that places these operating '
  + 'points in the memory-bound region does so by back-computing intensity from the '
  + 'measured throughput, which is circular.'),
  H3('6.4.2 Pipeline fill and drain accounts for it'),
  P('A weight-stationary systolic array of dimension N with per-element pipeline latency '
  + 'L requires N − 1 cycles for operands to skew across the array, N − 1 cycles for '
  + 'partial sums to drain down it, and L cycles to fill the element pipeline, before '
  + 'steady-state issue is reached. Over an accumulation of depth K the utilisation is'),
  EQ('η(K) = K / (K + 2(N−1) + L)', '17'),
  P('Equation (17) has been tested against the cycle-accurate model of Section 5.2 and '
  + '**holds exactly**. Table 13 reports the comparison at N = 16 and L = 7. The '
  + 'residual is not small; it is identically zero at every accumulation depth, and all '
  + '28,032 output elements match the software GEMM at each setting. The same exact '
  + 'agreement was obtained at L = 1, 2, 4 and 10, so the model is verified across the '
  + 'pipeline depths of interest and not merely fitted at one.'),
  CAP('**Table 13.** Pipeline efficiency against accumulation depth, N = 16, L = 7. '
  + 'Predicted from (17); measured on the cycle-accurate model of Section 5.2, in which '
  + 'every output element was checked against a software GEMM.'),
  TBL([1200, 1700, 1700, 1700, 1560, 1500], [
    ['K','Cycles predicted','Cycles measured','η predicted (%)','η measured (%)','Residual'],
    ['16','53','53','30.19','30.19','0.0000'],
    ['24','61','61','39.34','39.34','0.0000'],
    ['32','69','69','46.38','46.38','0.0000'],
    ['48','85','85','56.47','56.47','0.0000'],
    ['64','101','101','63.37','63.37','0.0000'],
    ['96','133','133','72.18','72.18','0.0000'],
    ['128','165','165','77.58','77.58','0.0000'],
    ['192','229','229','83.84','83.84','0.0000'],
    ['256','293','293','87.37','87.37','0.0000'],
    ['384','421','421','91.21','91.21','0.0000'],
    ['512','549','549','93.26','93.26','0.0000'],
  ]),
  P('The measurement also fixes the meaning of L, which the derivation leaves ambiguous. '
  + 'L is the per-element multiply pipeline depth alone. The single register per '
  + 'southbound hop is already accounted for in the 2(N − 1) skew-and-drain term, and '
  + 'does not enter L. Had the partial-sum path carried the whole element pipeline at '
  + 'each hop, the drain term would have been N·L rather than N − 1, and (17) would be '
  + 'wrong by an order of magnitude at realistic L. That it is exact confirms the '
  + 'one-register-per-hop structure stated in Section 3.2 as well as the model itself.'),
  P('Two consequences follow. First, (17) is a design rule rather than an explanation '
  + 'after the fact: for a target efficiency η, the required accumulation depth is '
  + 'K = η(2(N−1) + L)/(1 − η), so the tile geometry and the problem shape can be chosen '
  + 'together at design time. Second, efficiency is a function of problem shape, not of '
  + 'the fabric. At K = 256 the array reaches 87.4% of roofline without any change to '
  + 'the hardware, and at K = 512 it reaches 93.3%. The remedies that matter are '
  + 'therefore scheduling remedies — deeper accumulation, tile fusion across the K '
  + 'dimension — and not the bandwidth remedies that a memory-bound diagnosis would '
  + 'suggest.'),
  NOTE('**[D4] outstanding.** What remains is the separate question of whether the '
  + 'hardware figures of Table 12 are consistent with (17). The accumulation depth at '
  + 'which each was taken, and the instrument used — host wall-clock via XRT, AXI '
  + 'performance monitor, or integrated logic analyser cycle count — must be reported. '
  + 'Any departure of measured hardware throughput from (17) then isolates a second '
  + 'mechanism, DMA descriptor overhead and weight-reload stalls being the likely '
  + 'candidates. Note that L differs by mode, the 16-bit paths omitting the significand '
  + 'recombination stage, so L must be reported per mode. As a consistency check on the '
  + 'figures already in hand: the FP32 efficiency of 41.4% in Table 12 corresponds under '
  + '(17) to K ≈ 26, which is a short accumulation and should be stated as such if it '
  + 'is what was run.'),
];
