// ---------------------------------------------------------------------------
// ks_adder_prefix.sv
//
// Replacement for Listing 12.1 of the manuscript. The published listing is not
// synthesisable: prefix stages 2 and 3 are never assigned, bit 0 of stage 1 is
// undriven, and the final sum expression mis-indexes the carry vector.
//
// This file provides:
//   ks_prefix_adder  - width-parameterised Kogge-Stone CPA, behavioural,
//                      lets the tool choose the mapping (portable reference).
//   ks_black_cell    - one Kogge-Stone black cell forced into a single LUT6_2
//                      site, which is the packing the paper should claim.
//   ks_prefix_adder_lut6 - same adder built from ks_black_cell.
//   fp_exp_add       - the FP exponent datapath: e_A + e_B - bias in one
//                      prefix level via a 3:2 CSA, with overflow/underflow.
//
// Target: AMD Virtex UltraScale+ (XCVU9P), Vivado 2023.2+.
// ---------------------------------------------------------------------------

`default_nettype none

// ===========================================================================
// Portable Kogge-Stone carry-propagate adder.
//   Depth  = ceil(log2(W))  prefix stages
//   Cells  = W*ceil(log2(W)) - (W-1)   black/grey cells
// Carry-in is folded into the carry recurrence rather than rippled, so it
// costs one AND-OR per bit and adds no prefix stage.
// ===========================================================================
module ks_prefix_adder #(
    parameter int W = 8
) (
    input  wire  [W-1:0] a,
    input  wire  [W-1:0] b,
    input  wire          cin,
    output wire  [W-1:0] sum,
    output wire          cout
);
    localparam int STAGES = (W <= 1) ? 1 : $clog2(W);

    // Stage 0: bit-level generate / propagate.
    // p_xor is kept separate from p_and: the sum bits need XOR propagate,
    // the prefix network needs AND propagate. Using XOR for both is a common
    // source of silent error when cin is folded this way.
    wire [W-1:0] g0    = a & b;
    wire [W-1:0] p_xor = a ^ b;

    // Prefix network.
    logic [W-1:0] g [0:STAGES];
    logic [W-1:0] p [0:STAGES];

    always_comb begin
        g[0] = g0;
        p[0] = p_xor;                 // AND-propagate == XOR-propagate here,
    end                               // since a&b is handled by g0.

    genvar s, i;
    generate
        for (s = 1; s <= STAGES; s++) begin : gen_stage
            localparam int SPAN = 1 << (s-1);
            for (i = 0; i < W; i++) begin : gen_bit
                if (i >= SPAN) begin : gen_cell
                    // Black cell.
                    assign g[s][i] = g[s-1][i] | (p[s-1][i] & g[s-1][i-SPAN]);
                    assign p[s][i] = p[s-1][i] & p[s-1][i-SPAN];
                end else begin : gen_pass
                    assign g[s][i] = g[s-1][i];
                    assign p[s][i] = p[s-1][i];
                end
            end
        end
    endgenerate

    // Carry vector. c[i] is the carry OUT of bit i.
    wire [W-1:0] c;
    assign c = g[STAGES] | (p[STAGES] & {W{cin}});

    assign sum  = p_xor ^ {c[W-2:0], cin};
    assign cout = c[W-1];
endmodule


// ===========================================================================
// One Kogge-Stone black cell in exactly one LUT6_2 site.
//
//   G_out = G_i | (P_i & G_j)      -> O6, function of I2, I1, I0
//   P_out = P_i & P_j              -> O5, function of I1, I3
//
// LUT6_2 semantics: O6 = INIT[{I5,I4,I3,I2,I1,I0}]
//                   O5 = INIT[{1'b0,I4,I3,I2,I1,I0}]
// With I5 tied high, O6 selects INIT[63:32] and O5 selects INIT[31:0].
//
// Pin assignment: I0=G_j, I1=P_i, I2=G_i, I3=P_j, I4=0, I5=1
//   INIT[31:0]  = 32'hCC00CC00   (I1 & I3)
//   INIT[63:32] = 32'hF8F8F8F8   (I2 | (I1 & I0))
//
// This is the correct form of the packing claim in Section 6.2. Two black
// cells CANNOT share one LUT6: two cells present eight inputs and four
// outputs, while a LUT6_2 offers five shared inputs and two outputs. One
// cell per LUT6_2 is the achievable density, and it is still a real result
// because the naive mapping costs two LUT6 sites per cell.
// ===========================================================================
(* keep_hierarchy = "yes" *)
module ks_black_cell (
    input  wire g_i,        // generate,  high span
    input  wire p_i,        // propagate, high span
    input  wire g_j,        // generate,  low span
    input  wire p_j,        // propagate, low span
    output wire g_o,
    output wire p_o
);
    LUT6_2 #(
        .INIT (64'hF8F8_F8F8_CC00_CC00)
    ) u_cell (
        .I0 (g_j),
        .I1 (p_i),
        .I2 (g_i),
        .I3 (p_j),
        .I4 (1'b0),
        .I5 (1'b1),
        .O6 (g_o),          // G_out
        .O5 (p_o)           // P_out
    );
endmodule


// ===========================================================================
// Kogge-Stone adder built from explicitly packed LUT6_2 black cells.
// Use this variant to substantiate the LUT-count claim; report
// report_utilization -hierarchical and cite the LUT site count directly.
// ===========================================================================
module ks_prefix_adder_lut6 #(
    parameter int W = 8
) (
    input  wire [W-1:0] a,
    input  wire [W-1:0] b,
    input  wire         cin,
    output wire [W-1:0] sum,
    output wire         cout
);
    localparam int STAGES = (W <= 1) ? 1 : $clog2(W);

    wire [W-1:0] g0    = a & b;
    wire [W-1:0] p_xor = a ^ b;

    wire [W-1:0] g [0:STAGES];
    wire [W-1:0] p [0:STAGES];

    assign g[0] = g0;
    assign p[0] = p_xor;

    genvar s, i;
    generate
        for (s = 1; s <= STAGES; s++) begin : gen_stage
            localparam int SPAN = 1 << (s-1);
            for (i = 0; i < W; i++) begin : gen_bit
                if (i >= SPAN) begin : gen_cell
                    ks_black_cell u_bc (
                        .g_i (g[s-1][i]),
                        .p_i (p[s-1][i]),
                        .g_j (g[s-1][i-SPAN]),
                        .p_j (p[s-1][i-SPAN]),
                        .g_o (g[s][i]),
                        .p_o (p[s][i])
                    );
                end else begin : gen_pass
                    assign g[s][i] = g[s-1][i];
                    assign p[s][i] = p[s-1][i];
                end
            end
        end
    endgenerate

    wire [W-1:0] c = g[STAGES] | (p[STAGES] & {W{cin}});

    assign sum  = p_xor ^ {c[W-2:0], cin};
    assign cout = c[W-1];
endmodule


// ===========================================================================
// Floating-point exponent datapath:  e_P = e_A + e_B - bias
//
// Three operands are compressed to two by a 3:2 CSA and then summed by a
// single prefix adder, so the bias subtraction costs no extra prefix stage.
// This is what Section 6.3 describes; the manuscript omits the listing.
//
// WIDTH NOTE (correct this in the paper). For FP32/BF16, e_A,e_B in [1,254]
// for normals, so e_A+e_B in [2,508] and e_P = e_A+e_B-127 in [-125,381].
// That range needs a SIGNED 10-bit result, not the 9 bits stated in
// Sections 6.1 and 7.3. Nine bits cannot represent the underflow side.
// ===========================================================================
module fp_exp_add #(
    parameter int EW   = 8,          // exponent field width (8: FP32/BF16, 5: FP16)
    parameter int BIAS = 127,        // 127 for FP32/BF16, 15 for FP16
    parameter int EMAX = 254         // largest normal biased exponent
) (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         ce,
    input  wire [EW-1:0] e_a,
    input  wire [EW-1:0] e_b,
    output logic [EW-1:0] e_p,       // clamped biased exponent
    output logic          overflow,  // -> +/-Inf
    output logic          underflow  // -> +/-0 under FTZ
);
    localparam int IW = EW + 2;                      // signed intermediate width
    localparam logic signed [IW-1:0] NEG_BIAS = -IW'(BIAS);

    // ---- 3:2 carry-save compression of {e_a, e_b, -bias} -------------------
    wire [IW-1:0] x = {{2{1'b0}}, e_a};
    wire [IW-1:0] y = {{2{1'b0}}, e_b};
    wire [IW-1:0] z = NEG_BIAS;

    wire [IW-1:0] csa_s =  x ^ y ^ z;
    wire [IW-1:0] csa_c = ((x & y) | (y & z) | (z & x)) << 1;

    // ---- single Kogge-Stone level -----------------------------------------
    wire [IW-1:0] e_raw;
    wire          ks_cout;

    ks_prefix_adder_lut6 #(.W(IW)) u_ks (
        .a    (csa_s),
        .b    (csa_c),
        .cin  (1'b0),
        .sum  (e_raw),
        .cout (ks_cout)
    );

    // ---- range classification ---------------------------------------------
    // e_raw is two's complement. Underflow when negative or zero (subnormal
    // region, flushed under FTZ); overflow when above EMAX.
    wire signed [IW-1:0] e_signed = e_raw;
    wire ovf = (e_signed >  $signed(IW'(EMAX)));
    wire unf = (e_signed <= $signed(IW'(0)));

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            e_p       <= '0;
            overflow  <= 1'b0;
            underflow <= 1'b0;
        end else if (ce) begin
            overflow  <= ovf;
            underflow <= unf;
            e_p       <= ovf ? EW'(EMAX + 1)     // all-ones -> Inf
                       : unf ? '0                // FTZ -> +/-0
                       :       e_raw[EW-1:0];
        end
    end
endmodule

`default_nettype wire
