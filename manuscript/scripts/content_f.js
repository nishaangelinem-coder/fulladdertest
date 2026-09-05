const K = require('./build_revised.js');
const { P, H1, H2, H3, EQ, CAP, NOTE, BUL, CODE, TBL } = K;

module.exports = [
  // ---------------------------------------------------- 6.5 multiply rounding
  H2('6.5 Multiply-path rounding'),
  P('Table 14 characterises the multiply path of a reference implementation built to '
  + 'Sections 3.1 and 4.3, over 10⁷ operand pairs per configuration under the '
  + 'methodology of Section 5.3. The purpose of the table is diagnostic. Each row is a '
  + 'named rounding defect, and the columns are the fingerprint that defect leaves. '
  + 'Read together they permit a measured accuracy figure to be traced to a cause '
  + 'rather than merely reported.'),
  CAP('**Table 14.** Multiply-path ULP characterisation, 10⁷ random operand pairs per '
  + 'configuration (7,500,679 measured after excluding flush-to-zero and overflow '
  + 'responses). Reference: the exact product, evaluated per (14).'),
  TBL([3200, 1200, 1250, 1250, 1400, 1060], [
    ['Configuration','Max ULP','Mean ULP','Std. dev.','Exactly rounded (%)','> 0.5 ULP (%)'],
    ['Round-to-nearest-even, full sticky','0.5000','0.2500','0.1443','100.00','0.00'],
    ['Round-to-nearest, ties away from zero','0.5000','0.2500','0.1443','100.00','0.00'],
    ['RNE, sticky over top 3 bits only','0.5625','0.2519','0.1477','96.88','3.12'],
    ['RNE, sticky term omitted','0.7500','0.2813','0.1884','87.49','12.51'],
    ['Round-toward-zero (truncation)','1.0000','0.5001','0.2887','49.98','50.02'],
    ['As reported in earlier drafts','1.0','0.2841','0.318','71.6','—'],
  ]),
  P('The correctly rounded configuration attains a maximum of exactly 0.5 ULP, a mean of '
  + '0.2500, a standard deviation of 0.1443 and 100% agreement with the correctly '
  + 'rounded result. This is not an empirical bound but a property of '
  + 'round-to-nearest-even, and it fixes the baseline against which any reported figure '
  + 'must be read. The ties-away variant is indistinguishable from it at this sample '
  + 'size, ties being of measure zero under a random operand distribution; a rounding '
  + 'defect confined to the tie-break rule is therefore not detectable by this '
  + 'experiment and must be sought by directed vectors.'),
  P('The remaining rows show that the defects are separable by their signatures. '
  + 'Narrowing the sticky reduction degrades the maximum but barely moves the mean, '
  + 'because the affected cases are rare; truncation moves both, and halves the '
  + 'exactly-rounded fraction. The two statistics are therefore not interchangeable, and '
  + 'a paper that reports only a mean cannot distinguish a sound datapath from one whose '
  + 'sticky tree is three bits wide.'),
  H3('6.5.1 The figures reported in earlier drafts are internally inconsistent'),
  P('The final row of Table 14 reproduces the figures given in earlier drafts. They '
  + 'cannot all describe one experiment. If a fraction q of results are one unit in the '
  + 'last place away from correct, and the remainder are correctly rounded with error '
  + 'uniform on [0, 0.5], then the mean error is'),
  EQ('E[ULP] = 0.25(1 − q) + 0.75q = 0.25 + q/2', '18'),
  P('A mean of 0.2841 therefore implies q ≈ 6.8%, that is 93.2% of results correctly '
  + 'rounded. The 71.6% reported implies q = 28.4% and a mean near 0.39. The two figures '
  + 'differ by a factor of four in the implied defect rate. The reported standard '
  + 'deviation of 0.318 is consistent with neither, and in fact with no value of q at '
  + 'all: the mixture gives σ = 0.192 at q = 6.8% and σ = 0.268 at q = 28.4%, and its '
  + 'maximum over the whole range is 0.2887, attained at q = 0.5. A dispersion of 0.318 '
  + 'is unattainable under any one-unit mixture. The most likely reconstruction is '
  + 'that the mean was computed over a different population from the other three '
  + 'columns — for instance, including the flush-to-zero cases that Section 5.3 '
  + 'excludes, which contribute zero error and depress the mean.'),
  P('No claim about the accuracy of the multiply path is made in this paper until the '
  + 'measurement is repeated against the configurations of Table 14. What can be said '
  + 'without further experiment is that a maximum of 1.0 ULP is not a design '
  + 'characteristic to be reported neutrally as “faithfully rounded”: by Table 14 it is '
  + 'the signature of truncation, and it is reachable by no other single-rounding defect '
  + 'measured here.'),

  // ---------------------------------------------------- 6.6 double rounding
  H2('6.6 Fusion and double rounding'),
  P('Earlier drafts named double rounding across the multiply and accumulate normalisers '
  + 'as the probable origin of the 1-ULP worst case. Table 15 tests that hypothesis '
  + 'directly, over 10⁷ random triples, against a binary128 reference.'),
  CAP('**Table 15.** Multiply–accumulate structures compared against the exact value of '
  + 'a·b + c, 10⁷ random triples.'),
  TBL([3400, 1600, 1400, 1400, 1560], [
    ['Structure','Max ULP','Mean ULP','Std. dev.','Exactly rounded (%)'],
    ['Fused: unrounded product enters the accumulator','0.5000','0.2097','0.1595','100.00'],
    ['Unfused: product rounded to FP32 first','27,404.16','0.2876','11.6282','90.23'],
  ]),
  P('The hypothesis is **not supported**, and the reason is structural rather than '
  + 'statistical. Double rounding does not produce a 1-ULP bound. Pre-rounding the '
  + 'product before an accumulate admits catastrophic cancellation, in which the '
  + 'information discarded by the first rounding is precisely the information the '
  + 'subtraction needs; the measured maximum is 27,404 ULP, four orders of magnitude '
  + 'beyond the figure it was invoked to explain. A datapath exhibiting double rounding '
  + 'would not present a maximum of 1.0 over 10⁷ vectors that include near-cancelling '
  + 'triples. Conversely, a 1.0 maximum measured on the multiply path *alone*, as '
  + 'Table 14 is, cannot arise from an interaction with the accumulate path at all, '
  + 'since that path is not in the measurement.'),
  P('The diagnosis offered in earlier drafts is therefore withdrawn. Two questions '
  + 'survive it and are distinct. Whether the unit may be called fused is settled by '
  + '[D5] and by nothing else. Whether the accumulate path is accurate is settled by '
  + 'Table 15, which shows that the unfused structure is not merely faithfully rounded '
  + 'but unbounded, and that the remedy — carrying the unrounded 48-bit product into the '
  + 'accumulator alignment stage and rounding once — restores both the 0.5 ULP bound and '
  + 'the entitlement to the word. The cost is alignment-shifter width, and on the '
  + 'evidence of Table 15 it is not optional for any application in which cancellation '
  + 'occurs.'),

  // ---------------------------------------------------- 6.7 accumulate
  H2('6.7 Accumulate-path accuracy'),
  CAP('**Table 16.** Accumulate-path relative error against a quad-precision reference, '
  + '1024 × 1024 GEMM.'),
  TBL([2400, 2100, 2400, 2460], [
    ['Input format','Accumulator','Mean relative error','Bound'],
    ['FP32','FP32','3.2 × 10⁻⁷','see below'],
    ['BF16','FP32','6.1 × 10⁻⁴','< 10⁻³ (training tolerance)'],
  ]),
  P('The FP32 figure requires derivation rather than assertion. For K sequential '
  + 'round-to-nearest-even multiply–accumulate operations with unit roundoff u = 2⁻²⁴, a '
  + 'random-walk model gives an expected relative error of order √K·u/√3 ≈ 32 × 3.4 × '
  + '10⁻⁸ ≈ 1.1 × 10⁻⁶ for K = 1024. The measured 3.2 × 10⁻⁷ is a factor of 3.4 better '
  + 'than this estimate, which is favourable but unexplained. The paper must either '
  + 'supply the explanation — most plausibly error cancellation arising from the operand '
  + 'distribution used, which a directed experiment with a heavy-tailed distribution '
  + 'would test — or report the measurement without the claim that it is in line with '
  + 'the accumulation model. Note that Table 15 bears on this figure: if the unit is '
  + 'unfused, a mean relative error is not a sufficient characterisation of the '
  + 'accumulate path, because the error distribution has the heavy tail measured there.'),

  // ---------------------------------------------------- 6.8 power
  H2('6.8 Power and energy efficiency'),
  CAP('**Table 17.** Power estimate (Vivado XPE, 512 MHz, SAIF-annotated switching '
  + 'activity, 0.85 V).'),
  TBL([2800, 1700, 1600, 1600, 1660], [
    ['Component','Dynamic (W)','Static (W)','Total (W)','Share (%)'],
    ['DSP48E2 slices','7.2','0.8','8.0','43.7'],
    ['CLB LUTs and flip-flops','4.8','1.2','6.0','32.8'],
    ['BRAM and URAM','1.9','0.5','2.4','13.1'],
    ['Clock network','1.0','0.2','1.2','6.6'],
    ['I/O (AXI)','0.5','0.1','0.6','3.3'],
    ['Miscellaneous','0.1','0.0','0.1','0.5'],
    ['Total','15.5','2.8','18.3','100'],
  ]),
  NOTE('**[D7] outstanding.** The static component of 2.8 W is optimistic for an XCVU9P; '
  + 'XPE typically reports 4–6 W at T_j = 85 °C on the maximum process corner. The '
  + 'junction temperature, ambient, airflow and process corner assumed must be stated, '
  + 'and the table regenerated on the maximum corner if the design is intended for '
  + 'deployment rather than characterisation. This figure is an estimate and the '
  + 'abstract must not describe it as measured. Note also that Table 17 attributes 43.7% '
  + 'of total power to 1,024 DSP tiles at 15% device utilisation; if mapping M1 of '
  + 'Section 4.1 halves the tile count, this term falls proportionally and the '
  + 'energy-efficiency figures below improve accordingly.'),
  P('Energy efficiency at 18.3 W follows directly, and inherits the same status as the '
  + 'power figure it divides by:'),
  EQ('FP32: 108.4 / 18.3 = 5.92 GFLOPS/W,   BF16: 11.85,   FP16: 13.28', '19'),

  // ---------------------------------------------------- 6.9 comparison
  H2('6.9 Comparison with prior work'),
  CAP('**Table 18.** Comparison with reported FPGA floating-point GEMM accelerators. '
  + 'Prior-work figures are as reported by their authors and are not normalised for '
  + 'device process or problem shape.'),
  TBL([1900, 1500, 1500, 900, 1400, 900, 1260], [
    ['Work','Device','Precision','f_max','GFLOPS','DSP','GFLOPS/W'],
    ['This work','XCVU9P (16 nm)','FP32/BF16/FP16','512','108/217/243','1,024','5.9/11.9/13.3'],
    ['Xiong et al. [16]','Kintex-7 (28 nm)','FP16','240','42','1,680','—'],
    ['AutoSA [13]','VCU118 (16 nm)','FP32','350','63','3,200','—'],
    ['Langhammer & Pasca [7]','Arria 10 (20 nm)','FP32','450','89','3,700','≈ 4.7'],
    ['HMSA [17]','Kintex US+ (16 nm)','FP16/INT8','400','156','2,800','—'],
    ['Vitis BLAS / PG060 reference','XCVU9P (16 nm)','FP32','[D8]','[D8]','[D8]','[D8]'],
  ]),
  NOTE('**[D8] outstanding.** The comparison is incomplete without a vendor-supported '
  + 'reference synthesised on the same device under the same constraints, either Vitis BLAS gemm or a Floating-Point Operator core [18]. The '
  + 'unqualified speedup ratios asserted in earlier drafts — 2.7×, 1.9×, 1.6× — were '
  + 'computed against an undefined in-house baseline consuming 3.5× the DSP slices for '
  + '37% of the throughput; such a baseline reads as a strawman and would discredit the '
  + 'surrounding results. They have been removed from this revision and must not be '
  + 'reinstated. The comparison stands on its own without them: 1,024 DSP tiles against '
  + '2,800–3,700 for comparable or lower throughput is a defensible result, and it is '
  + 'stated as a resource comparison rather than as a speedup.'),
];
