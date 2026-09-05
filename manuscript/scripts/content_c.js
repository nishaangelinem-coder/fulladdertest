const K = require('./build_revised.js');
const { P, H1, H2, H3, EQ, CAP, NOTE, BUL, CODE, TBL } = K;

module.exports = [
  H1('4. Arithmetic datapath'),

  // ------------------------------------------------------ 4.1 mantissa mapping
  H2('4.1 Mantissa mapping: a design-space exploration under a LUT objective'),
  P('The DSP48E2 slice contains a 27-bit pre-adder, a 27 × 18 two’s-complement '
  + 'multiplier, a 48-bit post-adder/accumulator, a 96-bit-wide XOR, and dedicated '
  + 'ACOUT/BCOUT/PCOUT cascade ports [14]. Critically, the PCIN cascade input supports a '
  + 'fixed 17-bit right shift, provided expressly for the construction of wide products '
  + 'from 17-bit unsigned chunks.'),
  P('Three mappings of the FP32 24 × 24 unsigned significand product are considered.'),
  P('**M1 — two-tile shift cascade.** Partition the multiplier operand alone:'),
  EQ('A_m B_m = A_m B_L + (A_m B_H) 2¹⁷,   B_L = B_m[16:0],  B_H = B_m[23:17]', '5'),
  P('A_m is 24 bits and fits the 27-bit port unsigned; B_L is 17 bits and fits the 18-bit '
  + 'port unsigned; B_H is 7 bits. The two products are combined by the second tile’s '
  + 'post-adder using the hardened 17-bit PCIN shift. This mapping requires two DSP48E2 '
  + 'tiles and no soft logic whatsoever — no carry-save tree and no carry-propagate '
  + 'adder.'),
  P('**M2 — three-tile schoolbook.** Split both operands into 12-bit halves and compute '
  + 'A_H B_H, A_H B_L + A_L B_H (packed into one tile using the pre-adder) and A_L B_L, '
  + 'recombining in the DSP post-adder chain.'),
  P('**M3 — four-tile Karatsuba.** With A_m = A_H 2¹² + A_L and B_m = B_H 2¹² + B_L,'),
  EQ('A_m B_m = A_H B_H 2²⁴ + [(A_H+A_L)(B_H+B_L) − A_H B_H − A_L B_L] 2¹² + A_L B_L', '6'),
  P('Three 13 × 13 sub-products replace four 12 × 12 products, with the pre-adder '
  + 'forming the 13-bit sums. Recombination consumes a fourth tile together with a '
  + 'three-level 3:2 carry-save tree in the manner of Wallace [12] and a '
  + 'carry-propagate adder in fabric.'),
  P('The conventional DSP-minimising objective selects M1 or M3 indifferently, since both '
  + 'occupy four tiles once M3’s recombination tile is counted — the Karatsuba identity '
  + 'saves one multiplier, not one tile. Under a LUT objective the ranking is '
  + 'unambiguous in principle, because M3 alone incurs soft-logic recombination cost. '
  + 'Table 4 states the comparison that must settle it.'),
  CAP('**Table 4.** FP32 significand mapping comparison, per processing element, '
  + 'post-route on XCVU9P. The reported build uses M3.'),
  TBL([3200, 1300, 1300, 1150, 1150, 1260], [
    ['Mapping','DSP48E2','CSA levels','LUT','FF','Stage delay (ns)'],
    ['M1: two-tile PCIN shift cascade','2','0','[D2]','[D2]','[D2]'],
    ['M2: three-tile schoolbook','3','1','[D2]','[D2]','[D2]'],
    ['M3: four-tile Karatsuba','4','3','312','248','1.91'],
  ]),
  NOTE('**[D2] outstanding.** M1 and M2 must be synthesised out-of-context under '
  + 'constraints identical to M3 and their post-route figures inserted. If M1 proves '
  + 'superior under the LUT objective, as the resource balance of Section 6.1 predicts, '
  + 'the array must be rebuilt on M1 and all downstream results regenerated. This is the '
  + 'single highest-value experiment remaining, and the argument of Section 7.1 is '
  + 'incomplete without it. Note also that the M3 stage delay of 1.91 ns in this table '
  + 'is inconsistent with the slack reported in Table 10; see Section 6.4.'),
  P('For FP16 and BF16 the question does not arise. FP16 carries an 11-bit significand '
  + '(10 explicit plus hidden) and BF16 an 8-bit significand (7 plus hidden); both '
  + 'operands fit a single DSP48E2 port directly, so one tile suffices with no '
  + 'decomposition and the pre-adder remains free for fused-accumulate chaining. A '
  + 'precision multiplexer driven by PREC[1:0] selects the wide or narrow path.'),

  // ------------------------------------------------------------- 4.2 prefix
  H2('4.2 Kogge–Stone exponent adder with LUT6_2 black-cell packing'),
  P('The exponent add of (2) is narrow, but it lies on the critical path because the '
  + 'shared normaliser consumes the exponent and the significand product in the same '
  + 'stage. A ripple-carry adder is O(W); the Kogge–Stone network is O(log₂ W) '
  + 'with fan-out bounded by two, which suits a soft-logic mapping that bypasses the '
  + 'hardened carry chain.'),
  P('The prefix recurrence over generate G and propagate P signals is'),
  EQ('G[i:j] = G[i:k] + P[i:k] · G[k−1:j]', '7'),
  EQ('P[i:j] = P[i:k] · P[k−1:j]', '8'),
  H3('4.2.1 Network width'),
  P('The width at which the network is instantiated is **not** the exponent field width. '
  + 'By the argument of Section 3.1 the bias fold carries a signed intermediate of '
  + 'W = E + 2 bits, and it is that intermediate the prefix network sums. The FP32 and '
  + 'BF16 path therefore instantiates a **10-bit** network of ⌈log₂ 10⌉ = **4** '
  + 'prefix stages, and the FP16 path a **7-bit** network of 3 stages. Earlier drafts '
  + 'described 8-bit and 5-bit networks of three stages each. That is one stage fewer '
  + 'than the FP32 and BF16 path contains, and the distinction is material because prefix '
  + 'depth is the term on which any delay claim rests.'),
  H3('4.2.2 Cell count'),
  P('Stage s instantiates a cell at every bit index i ≥ 2^(s−1), that is W − 2^(s−1) '
  + 'cells. Summing over the S = ⌈log₂ W⌉ stages gives the black- and grey-cell '
  + 'count'),
  EQ('C(W) = W ⌈log₂ W⌉ − (2^⌈log₂ W⌉ − 1)', '9'),
  P('The form C(W) = W⌈log₂ W⌉ − (W − 1) used in earlier drafts is the special '
  + 'case W = 2^⌈log₂ W⌉ and overstates the count at every other width. At W = 10 it '
  + 'gives 31 where the network has 25. Since the widths the datapath instantiates are 10 '
  + 'and 7, neither of which is a power of two, the general form is the one that applies. '
  + 'Table 5 gives the counts obtained by structural elaboration of the source of '
  + 'Appendix A, together with the Brent–Kung network built from the same cell, counted '
  + 'on the same basis as required for a fair comparison.'),
  CAP('**Table 5.** Prefix-network cell counts and LUT6 site counts, obtained by '
  + 'structural elaboration and instance counting. One black cell occupies one LUT6_2 '
  + 'site, so the cell count and the site count coincide. Rows in bold are the widths the '
  + 'datapath instantiates.'),
  TBL([1150, 1150, 1750, 1750, 1800, 1760], [
    ['Width W','Stages S','Earlier formula','Eq. (9) / measured','Kogge–Stone sites','Brent–Kung sites'],
    ['5','3','11','8','8','5'],
    ['7 (FP16, as built)','3','15','14','14','8'],
    ['8','3','17','17','17','11'],
    ['10 (FP32/BF16, as built)','4','31','25','25','14'],
  ]),
  NOTE('The predicted and measured columns agree at every width, and the earlier formula '
  + 'agrees only at W = 8. The FP32 and BF16 exponent path therefore costs 25 LUT6 '
  + 'sites, not the 17 quoted previously.'),
  H3('4.2.3 Fabric mapping'),
  P('Each black cell presents four inputs (G_i, P_i, G_j, P_j) and produces two outputs. '
  + 'A LUT6 provides six inputs but a single output, so a naive mapping costs two LUT6 '
  + 'sites per cell. The UltraScale+ LUT6_2 primitive provides two outputs — O6 over six '
  + 'inputs and O5 over the lower five — and therefore accommodates one complete black '
  + 'cell in a single LUT site, provided the pin assignment shares inputs correctly. With '
  + 'I0 = G_j, I1 = P_i, I2 = G_i, I3 = P_j, I4 = 0, I5 = 1:'),
  EQ('O6 = I2 + (I1 · I0) = G_out,   O5 = I1 · I3 = P_out', '10'),
  P('which is realised by INIT = 64ʹhF8F8_F8F8_CC00_CC00. With I4 tied low and I5 tied '
  + 'high, only INIT[47:32] (selecting O6) and INIT[15:0] (selecting O5) are reachable; '
  + 'the remaining 32 bits are don’t-cares. Both reachable fields have been verified '
  + 'against (10) over the cell’s complete truth table, and the constant is confirmed '
  + 'correct — see Section 6.3. This halves the prefix-network LUT cost relative to the '
  + 'naive mapping and is the packing claimed here. It is emphasised that two black cells '
  + 'cannot share one LUT site: two cells present eight inputs and four outputs, '
  + 'exceeding the primitive in both dimensions.'),
  H3('4.2.4 Against CARRY8'),
  P('For a stand-alone addition of this width the hardened CARRY8 chain is fast and free '
  + 'of LUT cost, and no soft-logic adder should be expected to beat it. The relevant '
  + 'comparison is not stand-alone. In the multiply datapath the exponent sum must be '
  + 'available to the shared normaliser in the same stage as the significand product, and '
  + 'the CARRY8 output must leave the carry-chain column and route into the normaliser’s '
  + 'LUT cluster. It is that egress route, not the carry propagation itself, that is '
  + 'argued to dominate. Table 6 states the comparison that must settle it.'),
  CAP('**Table 6.** Exponent adder comparison, measured in the multiply datapath '
  + 'context. LUT6 site counts are exact structural counts from Table 5. Post-route '
  + 'delays are outstanding.'),
  TBL([3100, 1000, 1400, 1300, 900, 1660], [
    ['Adder','Width','Prefix depth','LUT6 sites','FF','Post-route delay (ns)'],
    ['Ripple carry','10','10','10','0','[D3]'],
    ['CARRY8 (hardened)','10','2','0','0','[D3]'],
    ['Brent–Kung, LUT6_2 packed','10','7','14','7','[D3]'],
    ['Kogge–Stone, LUT6_2 packed (proposed)','10','4','25','6','[D3]'],
  ]),
  NOTE('**[D3] outstanding.** The delay column must be populated from report_timing '
  + '-of_objects on the implemented design. Until it is, the claim that the proposed '
  + 'network beats CARRY8 in this context is **unsupported**. The 1.27 ns figure and the '
  + '0.35 ns margin quoted in earlier drafts were in any case obtained for an 8-bit '
  + 'three-stage network, not the 10-bit four-stage network the datapath instantiates, '
  + 'and cannot be carried over. The structural half of the comparison — the site counts '
  + '— is settled and is reported above.'),
  H3('4.2.5 Bias folding'),
  P('The subtraction of the format bias is absorbed without an additional prefix stage. '
  + 'The three operands e_A, e_B and −bias are compressed to two by a 3:2 carry-save '
  + 'adder, which the prefix network then sums:'),
  EQ('s = e_A ⊕ e_B ⊕ (−bias),   c = [(e_A · e_B) + (e_B · (−bias)) + ((−bias) · e_A)] ≪ 1', '11'),
  P('The carry-save stage costs one LUT level and no register stage. The compression is '
  + 'exact modulo 2^W, and the discarded carry-out of the shifted term is immaterial '
  + 'because the true result e_A + e_B − bias ∈ [−125, 381] lies within the signed range '
  + 'of the 10-bit intermediate. This has been confirmed over the complete input space; '
  + 'see Section 6.3.'),

  // -------------------------------------------------- 4.3 normalise and round
  H2('4.3 Normalisation and rounding'),
  P('**Multiply path.** By the argument of Section 3.1 the significand product lies in '
  + '[1.0, 4.0), so normalisation reduces to a conditional single-bit right shift '
  + 'selected by bit 47 of the 48-bit product, with a matching exponent increment. No '
  + 'leading-zero detector and no barrel shifter are required on this path.'),
  P('**Accumulate path.** Floating-point addition of the product to the running '
  + 'accumulator requires alignment of the smaller operand by the exponent difference, '
  + 'and, on subtraction of nearly equal operands, renormalisation by an arbitrary shift '
  + 'amount. This path therefore carries a full 24-bit leading-zero detector and a '
  + 'five-stage logarithmic barrel shifter. This structure cannot be removed and is not '
  + 'affected by the flush-to-zero decision of Section 3.1. It is a principal consumer of '
  + 'the per-element LUT budget reported in Table 9.'),
  P('**Rounding.** Round-to-nearest-even is applied using the round bit R and the sticky '
  + 'bit S, where S is the OR reduction of all bits below R over a balanced tree, and L '
  + 'is the least significant retained bit:'),
  EQ('roundup = R · (S + L)', '12'),
  EQ('m_rounded = m_truncated + roundup', '13'),
  P('A round-up may carry out of the significand, from 0xFFFFFF to 0x1000000, forcing a '
  + 'second normalisation: increment the exponent and shift right by one. '
  + 'Round-toward-zero, round-up and round-down are available under mode control; '
  + 'round-to-nearest-even is the reset default. The structure follows standard practice for generated floating-point operators [5].'),
  P('The width of the sticky reduction is a correctness requirement, not an optimisation '
  + 'parameter. Section 6.6 reports the measured consequence of narrowing it: a sticky '
  + 'tree built over the top three bits below the round position raises the worst-case '
  + 'error from 0.5 to 0.5625 unit in the last place, and omitting the sticky term '
  + 'entirely raises it to 0.75. Neither defect produces the 1.0 bound reported in '
  + 'earlier drafts, and neither can be diagnosed from a mean error alone.'),
  P('**Fusion.** Whether the product is rounded to FP32 before entering the accumulator '
  + 'determines whether the unit is fused, and the term must not be used if it is not. '
  + 'Section 6.7 reports a direct measurement of both structures. That measurement '
  + 'withdraws the diagnosis offered in earlier drafts: double rounding does not produce '
  + 'a 1-unit bound, so it cannot explain a 1-unit worst case. The structure that was '
  + 'built must still be stated [D5], but the question is now one of nomenclature and '
  + 'of accumulate-path error, not of the multiply-path figure it was invoked to '
  + 'explain.'),
];
