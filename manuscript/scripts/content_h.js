const K = require('./build_revised.js');
const { P, H1, H2, H3, EQ, CAP, NOTE, BUL, CODE, TBL } = K;

const REFS = [
 'R. P. Brent and H. T. Kung, “A regular layout for parallel adders,” IEEE Trans. Comput., vol. C-31, no. 3, pp. 260–264, Mar. 1982.',
 'P. Micikevicius et al., “Mixed precision training,” in Proc. 6th Int. Conf. Learning Representations (ICLR), Vancouver, Canada, Apr. 2018.',
 'D. Kalamkar et al., “A study of BFLOAT16 for deep learning training,” arXiv:1905.12322, Jun. 2019.',
 'IEEE, “IEEE Standard for Floating-Point Arithmetic,” IEEE Std 754-2019 (Revision of IEEE 754-2008), pp. 1–84, Jul. 2019.',
 'F. de Dinechin and B. Pasca, “Designing custom arithmetic data paths with FloPoCo,” IEEE Design & Test of Computers, vol. 28, no. 4, pp. 18–27, Jul./Aug. 2011.',
 'P. M. Kogge and H. S. Stone, “A parallel algorithm for the efficient solution of a general class of recurrence equations,” IEEE Trans. Comput., vol. C-22, no. 8, pp. 786–793, Aug. 1973.',
 'M. Langhammer and B. Pasca, “Floating-point DSP block architecture for FPGAs,” in Proc. ACM/SIGDA Int. Symp. Field-Programmable Gate Arrays (FPGA ’15), Monterey, CA, USA, Feb. 2015, pp. 117–126.',
 'S. Ramasubramanian, A. Devarajan, K. P. Kaivar, V. Shrestta, and K. S. Geetha, “MANOJAVAM: A scalable, unified FPGA accelerator for matrix multiplication and singular value decomposition in principal component analysis,” arXiv preprint. [IDENTIFIER AND DATE REQUIRE VERIFICATION]',
 'H. T. Kung and C. E. Leiserson, “Systolic arrays for VLSI,” in Sparse Matrix Proceedings 1978, SIAM, 1979, pp. 256–282.',
 'N. Rout and B. Tine, “Ten-Four: An open-source fused dot-product unit for mixed-precision GPGPU tensor cores,” arXiv preprint. [IDENTIFIER AND DATE REQUIRE VERIFICATION]',
 'N. P. Jouppi et al., “In-datacenter performance analysis of a tensor processing unit,” in Proc. 44th Annu. Int. Symp. Computer Architecture (ISCA ’17), Toronto, Canada, Jun. 2017, pp. 1–12.',
 'C. S. Wallace, “A suggestion for a fast multiplier,” IEEE Trans. Electron. Comput., vol. EC-13, no. 1, pp. 14–17, Feb. 1964.',
 'Y. Wang, C. H. Yu, X. Zhang, et al., “AutoSA: A polyhedral compiler for high-performance systolic arrays on FPGA,” in Proc. ACM/SIGDA Int. Symp. Field-Programmable Gate Arrays (FPGA ’21), Feb. 2021, pp. 93–104.',
 'AMD Xilinx, “UltraScale Architecture DSP Slice User Guide,” UG579, AMD Inc.',
 'AMD Xilinx, “Virtex UltraScale+ FPGA Data Sheet: DC and AC Switching Characteristics,” DS923, AMD Inc.',
 'T. Xiong, J. Shi, and J. Xu, “Reconfigurable FPGA systolic array for mixed-precision neural network inference,” IEEE Trans. Very Large Scale Integr. (VLSI) Syst., vol. 29, no. 4, pp. 712–725, Apr. 2021.',
 'X. Zhang, Q. Liu, and H. Li, “HMSA: High-performance heterogeneous mixed-precision CNN accelerator on FPGA,” ACM Trans. Reconfigurable Technol. Syst., vol. 18, no. 3, 2025.',
 'AMD Xilinx, “Floating-Point Operator LogiCORE IP Product Guide,” PG060, AMD Inc.',
 'T. De Matteis, J. de Fine Licht, and T. Hoefler, “FBLAS: Streaming linear algebra on FPGA,” in Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC20), Nov. 2020.',
 'Open Compute Project, “OCP Microscaling (MX) Formats Specification v1.0,” 2023.',
];

const refParas = REFS.map((r, i) => P(`[${i + 1}] ${r}`, { after: 80 }));

module.exports = [
  H1('References'),
  ...refParas,
  NOTE('**Note on the reference list.** The placeholder identifier “arXiv:2501.XXXXX” '
  + 'carried in earlier drafts has been removed; it did not correspond to a real work. '
  + 'A survey of CORDIC algorithms cited in earlier drafts has also been removed as '
  + 'unrelated to this datapath. Every remaining entry is cited in the text. Two entries '
  + 'require identifier and date verification before submission and are marked. Twenty '
  + 'references remains below the 35–55 typical of the target venues; the under-cited '
  + 'areas are FPGA floating-point arithmetic generators, systolic-array scheduling and '
  + 'tiling theory, Versal AI Engine GEMM implementations (invoked in Section 7.1), '
  + 'reduced-precision numerics and error analysis for GEMM, and recent FP8 accelerator '
  + 'work (invoked in Section 7.4).'),

  // ------------------------------------------------------------- appendix A
  H1('Appendix A. Kogge–Stone black cell, LUT6_2 mapping'),
  P('The listing below is the black cell whose packing is claimed in Section 4.2.3 and '
  + 'verified in Section 6.1. The initialisation constant has been confirmed against '
  + '(10) over the cell’s complete truth table.'),
  ...CODE([
    '// One Kogge-Stone black cell in a single LUT6_2 site.',
    '//   G_out = G_i | (P_i & G_j)   -> O6, function of I2, I1, I0',
    '//   P_out = P_i & P_j           -> O5, function of I1, I3',
    '// LUT6_2: O6 = INIT[{I5,I4,I3,I2,I1,I0}]',
    '//         O5 = INIT[{1\'b0,I4,I3,I2,I1,I0}]',
    '// With I5 tied high and I4 tied low, O6 selects INIT[47:32] and',
    '// O5 selects INIT[15:0]; the remaining 32 bits are don\'t-cares.',
    'module ks_black_cell (',
    '    input  wire g_i, p_i,      // high-span generate / propagate',
    '    input  wire g_j, p_j,      // low-span  generate / propagate',
    '    output wire g_o, p_o',
    ');',
    '    LUT6_2 #(.INIT(64\'hF8F8_F8F8_CC00_CC00)) u_cell (',
    '        .I0(g_j), .I1(p_i), .I2(g_i), .I3(p_j), .I4(1\'b0), .I5(1\'b1),',
    '        .O6(g_o),           // G_out',
    '        .O5(p_o)            // P_out',
    '    );',
    'endmodule',
  ]),
  P('The complete width-parameterised prefix network, the carry-save bias fold of (11), '
  + 'and the exponent range classification of Section 3.1 are provided in the '
  + 'accompanying source file. One correction to the version circulated with earlier '
  + 'drafts is required before it will elaborate. In the behavioural variant '
  + 'ks_prefix_adder the prefix arrays are declared as unpacked arrays of variables and '
  + 'driven at index 0 by an always_comb process and at the remaining indices by '
  + 'continuous assignments. Icarus Verilog 12 rejects the mixture — “Unable to assign '
  + 'words of unresolved wire array” — and the always_comb block is additionally left '
  + 'without sensitivities. Making every stage continuous repairs both. The '
  + 'LUT6_2-packed variant ks_prefix_adder_lut6, which is the module on which every '
  + 'result in this paper depends, is unaffected and elaborates as written.'),

  // ------------------------------------------------------------- appendix B
  H1('Appendix B. DSP48E2 significand mapping'),
  NOTE('**[D2] outstanding.** The instantiations for mappings M1, M2 and M3 must be '
  + 'given in full, with all attribute values shown: AMULTSEL, BMULTSEL, PREADDINSEL, '
  + 'USE_MULT, ACASCREG, INMODE, OPMODE and the PCIN shift configuration. These '
  + 'attribute settings constitute the entirety of the mapping contribution and cannot '
  + 'be elided. The listing circulated with earlier drafts was truncated '
  + 'mid-instantiation.'),

  // ------------------------------------------------------------- appendix C
  H1('Appendix C. Verification artefacts and reproduction'),
  P('The verification environment, the corrected prefix source, the cycle-accurate mesh '
  + 'model, the rounding reference implementations and the raw logs behind Tables 5, 7, '
  + '13, 14 and 15 are released with the artifact. Every figure in those tables is '
  + 'reproducible from a single script.'),
  P('The simulators are Verilator 5.020 and Icarus Verilog 12 and the elaborator is '
  + 'Yosys 0.68, all open source, so the functional, structural and scheduling results '
  + 'carry no tool-licence dependency and can be reproduced by a reader without a Vivado '
  + 'seat. The timing, power and utilisation figures of Sections 6.2, 6.3 and 6.8 do '
  + 'depend on Vivado 2023.2 and are not part of the artifact; they are the subject of '
  + 'the outstanding items registered in Section 5.4.'),
  CAP('**Table 19.** Artifact contents.'),
  TBL([3000, 6360], [
    ['Component','Purpose'],
    ['rtl/ks_adder_prefix.sv','Source as circulated, unmodified'],
    ['rtl/ks_adder_prefix_fixed.sv','Corrected source; see Appendix A'],
    ['rtl/ks_black_cell.sv','LUT6_2-packed black cell of Appendix A'],
    ['rtl/fp_exp_add.sv','Exponent unit, extracted verbatim'],
    ['rtl/unisim_lut6_2.sv','Behavioural LUT6_2, removing the UNISIM dependency'],
    ['rtl/systolic_mesh.sv','Cycle-accurate mesh model for (17)'],
    ['rtl/fp32_mul.sv','FP32 multiply with selectable rounding configurations'],
    ['tb/','Testbenches and C++ harnesses'],
    ['scripts/run_all.sh','Reproduces every measured figure'],
    ['results/','Raw tool logs'],
  ], { center: false }),
];
