const K = require('./build_revised.js');
const { P, H1, H2, H3, EQ, CAP, NOTE, BUL, CODE, TBL } = K;

module.exports = [
  // ------------------------------------------------------- 3 architecture
  H1('3. Array architecture'),
  H2('3.1 IEEE-754 formats and multiplication'),
  P('IEEE-754-2019 defines binary interchange formats [4] by total width W, exponent '
  + 'width E and significand width M = W − E − 1. Table 1 lists the three formats '
  + 'supported.'),
  CAP('**Table 1.** IEEE-754 format parameters supported by the datapath.'),
  TBL([1500, 1100, 900, 1400, 1600, 1000, 1860], [
    ['Format','W (bit)','Sign','Exponent E','Significand M','Bias','Dynamic range'],
    ['FP16','16','1','5','10','15','± 6.55 × 10⁴'],
    ['BF16','16','1','8','7','127','± 3.39 × 10³⁸'],
    ['FP32','32','1','8','23','127','± 3.40 × 10³⁸'],
  ]),
  P('For operands A = (−1)^sᴬ 2^(eᴬ−bias) (1.mᴬ) and B = (−1)^sᴮ 2^(eᴮ−bias) (1.mᴮ), '
  + 'the product P = A × B is obtained as'),
  EQ('s_P = s_A ⊕ s_B', '1'),
  EQ('e_P = e_A + e_B − bias', '2'),
  EQ('m_P = (1.m_A)(1.m_B),  a 2(M+1)-bit product rounded to M+1 bits', '3'),
  P('Equation (2) requires attention to width, and the requirement is stronger than it '
  + 'first appears. For FP32 and BF16, normal operands satisfy e_A, e_B ∈ [1, 254], so '
  + 'e_A + e_B ∈ [2, 508] and e_P ∈ [−125, 381]. This range requires a signed 10-bit '
  + 'intermediate: nine bits cannot represent the underflow side. The datapath '
  + 'accordingly carries E + 2 bits through the exponent stage and classifies the signed '
  + 'result against the normal range before truncation to E bits. The consequence for '
  + 'the prefix network is developed in Section 4.2 and is easy to overlook: the network '
  + 'is instantiated at E + 2 bits, not at E bits, and its depth and cell count follow '
  + 'from that wider figure.'),
  P('Because both significands lie in [1.0, 2.0), the product lies in [1.0, 4.0) and '
  + 'requires at most a single-bit right shift for normalisation. This applies to the '
  + 'multiply path only. The accumulate path, discussed in Section 4.3, performs a '
  + 'genuine floating-point addition and requires full leading-zero detection and a '
  + 'barrel shifter to handle cancellation; the two normalisation structures are '
  + 'distinct and are reported separately throughout.'),
  P('Special values are detected combinationally per Table 2. Subnormal operands are '
  + 'flushed to zero by default. This choice is permitted for the interchange formats '
  + 'used in accelerator datapaths and is standard practice in deep-learning arithmetic. '
  + 'Its architectural benefit is confined to the input decode and underflow-response '
  + 'logic: it removes the input denormalisation shifter and the output '
  + 'renormalisation-on-underflow path. It does **not** remove leading-zero detection '
  + 'from the accumulate normaliser, and no such claim is made here. Full subnormal '
  + 'support is available as a synthesis-time parameter at the cost reported in '
  + 'Section 6.1.'),
  CAP('**Table 2.** Special-value handling.'),
  TBL([3400, 3560, 2400], [
    ['Operation','Result','IEEE-754 clause'],
    ['±∞ × finite ≠ 0','±∞','6.1'],
    ['0 × ∞','qNaN, invalid-operation flag','6.2'],
    ['NaN × anything','NaN, propagated','6.2'],
    ['±0 × finite','±0','6.3'],
    ['Subnormal, FTZ enabled','±0, underflow flag','implementation-defined'],
    ['Exponent overflow','±∞','7.4'],
    ['Exponent underflow','±0 (FTZ) or subnormal','7.5'],
  ], { center: false }),

  H2('3.2 Mesh topology and dataflow'),
  P('The accelerator is an N × N weight-stationary systolic array with N = 16. '
  + 'Matrix B is pre-loaded into per-processing-element weight registers and held; '
  + 'matrix A streams west to east; partial sums propagate north to south. Each '
  + 'processing element receives A[i][k] from its west neighbour, reads B[k][j] from its '
  + 'local register, computes P ← P + A × B, and forwards A[i][k] eastward through '
  + 'one register stage.'),
  P('The weight-stationary choice maximises reuse of B when B is large relative to A, '
  + 'which is the dominant case in transformer projection layers, and reduces '
  + 'operand-memory traffic by a factor of N against a naive row–column schedule. Its '
  + 'consequence for operational intensity is quantified in Section 6.5.'),
  P('Inter-element routing comprises N horizontal A-operand buses carrying 32 bits of '
  + 'operand, a 2-bit precision field and one valid bit (35 bits per hop), and N vertical '
  + 'partial-sum buses carrying 32 bits of accumulator and one valid bit. The mesh '
  + 'operates on a single global clock. The topology follows Kung and Leiserson\u2019s '
  + 'original formulation [9] and the weight-stationary variant popularised by the '
  + 'tensor processing unit [11]. There is exactly one register stage per hop in '
  + 'each direction. This detail is not incidental: Section 6.5 shows that it is what '
  + 'makes the skew and drain terms of the efficiency model equal to N − 1 each, and it '
  + 'fixes the meaning of the residual latency term L.'),

  H2('3.3 Processing element'),
  P('Each processing element comprises: the west-input register for A; the weight '
  + 'register B_reg loaded during pre-fill; the floating-point multiply unit (mantissa '
  + 'mapping and prefix exponent adder); the floating-point add/accumulate unit; the '
  + 'multiply normaliser and rounder; the accumulate normaliser and rounder; and output '
  + 'registers for the eastbound operand and southbound partial sum.'),
  P('A 2-bit PREC field travels with the operand and selects the format. It reconfigures '
  + 'the mantissa mapping (Section 4.1) and the exponent adder width. In mixed-precision '
  + 'modes the 16- or 22-bit significand product is zero-extended to the FP32 accumulator '
  + 'width, and the exponent is rebiased: 127 − 15 = 112 for FP16 to FP32, and zero for '
  + 'BF16 to FP32, since BF16 and FP32 share bias 127.'),
  P('**[D6] Issue rate in 16-bit modes.** Throughput in BF16 and FP16 modes depends on '
  + 'whether each processing element issues one or two multiply–accumulate operations '
  + 'per cycle. The architecture as described issues one; a two-lane SIMD variant, in '
  + 'which the freed DSP capacity is used to instantiate a second 16-bit multiplier '
  + 'sharing the exponent and normalisation logic, doubles peak throughput at the cost of '
  + 'doubled A-operand bandwidth. Table 12 and Section 6.5 report the single-issue case; '
  + 'the SIMD case halves the stated efficiencies and doubles the stated peak. The '
  + 'variant that was built must be confirmed and the other deleted.'),

  H2('3.4 Memory subsystem'),
  P('Operand and weight tiles are held in UltraRAM. A single URAM block is organised as '
  + '4096 words of 72 bits, that is 4096 × 72 = 294,912 bit = 36 KB. Table 3 gives the '
  + 'allocation.'),
  CAP('**Table 3.** On-chip memory allocation for the 16 × 16 mesh.'),
  TBL([2500, 1150, 1000, 1400, 1150, 2160], [
    ['Purpose','Type','Blocks','Depth (words)','Width (bit)','Capacity'],
    ['A-operand row buffers','URAM','4','4096','72','144 KB'],
    ['B-weight tile buffers','URAM','16','4096','72','576 KB'],
    ['Output accumulator','BRAM18','32','1024','36','144 KB'],
    ['Control and configuration','BRAM18','2','1024','36','9 KB'],
    ['Partial-sum pipeline registers','LUT/FF','—','—','32 × 16','—'],
    ['Total','—','54','—','—','≈ 873 KB'],
  ]),
  P('A 16-element FP32 row is 512 bits, fetched from a 72-bit URAM port over an '
  + 'eight-beat burst into a 512-bit aggregation register. The B tiles are '
  + 'double-buffered: one URAM page is processed while the next is prefetched from DDR4 '
  + 'over the AXI4 DMA path.'),
  P('The array is wrapped with an AXI4-Stream slave for operand input and an AXI4 master '
  + 'for DDR4 DMA, using scatter-gather descriptors held in block RAM so that '
  + 'non-contiguous tile fetches proceed without host intervention. The stream is 512 '
  + 'bits wide at 512 MHz, giving a peak operand bandwidth of'),
  EQ('B_stream = (512 bit/cycle × 512 × 10⁶ cycle/s) / 8 = 32.77 GB/s', '4'),
  P('This figure, not the aggregate memory bandwidth of the host card, is the roof that '
  + 'applies to the operand stream, and it is used as such in Section 6.5.'),
];
