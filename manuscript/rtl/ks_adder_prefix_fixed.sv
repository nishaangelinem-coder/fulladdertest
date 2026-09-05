// ---------------------------------------------------------------------------
// ks_adder_prefix_fixed.sv
//
// Corrected form of the submitted ks_adder_prefix.sv. Two defects are repaired
// and one general-case formula error is exposed (see COUNT NOTE below).
//
// DEFECT 1 (elaboration failure). In ks_prefix_adder the prefix arrays were
//   declared  logic [W-1:0] g [0:STAGES];
//   driven at index 0 by an always_comb process and at indices 1..STAGES by
//   continuous assignments. Mixing a procedural and a continuous driver across
//   elements of the same unpacked array of variables is rejected by Icarus
//   Verilog 12 ("Unable to assign words of unresolved wire array") and is not
//   guaranteed by IEEE 1800-2017 6.5. All stages are now continuous.
//
// DEFECT 2 (empty sensitivity). The always_comb block read only constants
//   after elaboration, producing "always_comb process has no sensitivities".
//   Removed with defect 1.
//
// COUNT NOTE. The realised black-cell count of this network is
//   C(W) = W*S - (2^S - 1),   S = ceil(log2 W)
// because stage s instantiates cells only at bit indices i >= 2^(s-1), i.e.
// W - 2^(s-1) cells. This equals the manuscript's Eq. (9),
//   C(N) = N*ceil(log2 N) - (N-1),
// only when W is an exact power of two. For W = 10 (the width the exponent
// datapath actually instantiates) Eq. (9) gives 31 where the network has 25.
// ---------------------------------------------------------------------------

`default_nettype none

/* verilator lint_off UNOPTFLAT */
// UNOPTFLAT is a false positive here: Verilator treats an unpacked array as a
// single scheduling node, so the strictly feed-forward dependence
// stage s -> stage s+1 is reported as a cycle. Exhaustive simulation in
// Section "Experiment 1" confirms convergence and functional equivalence.

// ===========================================================================
// Portable Kogge-Stone carry-propagate adder (behavioural reference).
// ===========================================================================
module ks_prefix_adder #(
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
                    assign g[s][i] = g[s-1][i] | (p[s-1][i] & g[s-1][i-SPAN]);
                    assign p[s][i] = p[s-1][i] & p[s-1][i-SPAN];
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
// Kogge-Stone adder built from explicitly packed LUT6_2 black cells.
// Structurally identical to ks_prefix_adder; one LUT6_2 site per black cell.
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
                        .g_i (g[s-1][i]),      .p_i (p[s-1][i]),
                        .g_j (g[s-1][i-SPAN]), .p_j (p[s-1][i-SPAN]),
                        .g_o (g[s][i]),        .p_o (p[s][i])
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
// Brent-Kung prefix adder, recounted on the same one-cell-per-LUT6_2 basis
// required by [D3]. Forward tree of ceil(log2 W) levels followed by an
// inverse tree of ceil(log2 W) - 1 levels; depth 2*ceil(log2 W) - 1.
// ===========================================================================
module bk_prefix_adder_lut6 #(
    parameter int W = 8
) (
    input  wire [W-1:0] a,
    input  wire [W-1:0] b,
    input  wire         cin,
    output wire [W-1:0] sum,
    output wire         cout
);
    localparam int S = (W <= 1) ? 1 : $clog2(W);

    wire [W-1:0] p_xor = a ^ b;

    // Working prefix state, updated level by level.
    wire [W-1:0] gw [0:2*S];
    wire [W-1:0] pw [0:2*S];

    assign gw[0] = a & b;
    assign pw[0] = p_xor;

    genvar s, i;
    generate
        // ---- forward (reduction) tree: levels 1..S -------------------------
        for (s = 1; s <= S; s++) begin : gen_fwd
            localparam int STEP = 1 << s;          // cell every STEP bits
            localparam int SPAN = 1 << (s-1);
            for (i = 0; i < W; i++) begin : gen_bit
                if (((i + 1) % STEP == 0) && (i >= SPAN)) begin : gen_cell
                    ks_black_cell u_bc (
                        .g_i (gw[s-1][i]),      .p_i (pw[s-1][i]),
                        .g_j (gw[s-1][i-SPAN]), .p_j (pw[s-1][i-SPAN]),
                        .g_o (gw[s][i]),        .p_o (pw[s][i])
                    );
                end else begin : gen_pass
                    assign gw[s][i] = gw[s-1][i];
                    assign pw[s][i] = pw[s-1][i];
                end
            end
        end
        // ---- inverse (distribution) tree: levels S+1..2S-1 ------------------
        for (s = S+1; s <= 2*S-1; s++) begin : gen_inv
            localparam int L    = 2*S - s;         // S-1 down to 1
            localparam int STEP = 1 << L;
            localparam int SPAN = 1 << (L-1);
            for (i = 0; i < W; i++) begin : gen_bit
                if ((i >= SPAN + STEP - 1) && (((i + 1 - SPAN) % STEP) == 0)) begin : gen_cell
                    ks_black_cell u_bc (
                        .g_i (gw[s-1][i]),      .p_i (pw[s-1][i]),
                        .g_j (gw[s-1][i-SPAN]), .p_j (pw[s-1][i-SPAN]),
                        .g_o (gw[s][i]),        .p_o (pw[s][i])
                    );
                end else begin : gen_pass
                    assign gw[s][i] = gw[s-1][i];
                    assign pw[s][i] = pw[s-1][i];
                end
            end
        end
    endgenerate

    wire [W-1:0] c = gw[2*S-1] | (pw[2*S-1] & {W{cin}});

    assign sum  = p_xor ^ {c[W-2:0], cin};
    assign cout = c[W-1];
endmodule


// ===========================================================================
// Ripple-carry reference, one LUT6 site per bit (Table 5 baseline row).
// ===========================================================================
module rca_adder #(parameter int W = 8) (
    input  wire [W-1:0] a, b, input wire cin,
    output wire [W-1:0] sum, output wire cout
);
    wire [W:0] c;
    assign c[0] = cin;
    genvar i;
    generate
        for (i = 0; i < W; i++) begin : gen_bit
            assign sum[i] = a[i] ^ b[i] ^ c[i];
            assign c[i+1] = (a[i] & b[i]) | (c[i] & (a[i] ^ b[i]));
        end
    endgenerate
    assign cout = c[W];
endmodule
/* verilator lint_on UNOPTFLAT */

`default_nettype wire
