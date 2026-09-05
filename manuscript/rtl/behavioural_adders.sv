// ---------------------------------------------------------------------------
// Behavioural (unpacked) descriptions of the three exponent-path adders,
// used for Flow B of Experiment 3: what the synthesiser produces when the
// LUT6_2 packing is NOT applied by hand. Logically identical to the
// structural versions in ks_adder_prefix_fixed.sv.
// ---------------------------------------------------------------------------
`default_nettype none
/* verilator lint_off UNOPTFLAT */

module ks_prefix_adder #(parameter int W = 8) (
    input  wire [W-1:0] a, b, input wire cin,
    output wire [W-1:0] sum, output wire cout
);
    localparam int S = (W <= 1) ? 1 : $clog2(W);
    wire [W-1:0] p_xor = a ^ b;
    wire [W-1:0] g [0:S];
    wire [W-1:0] p [0:S];
    assign g[0] = a & b;
    assign p[0] = p_xor;
    genvar s, i;
    generate
        for (s = 1; s <= S; s++) begin : gen_stage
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
    wire [W-1:0] c = g[S] | (p[S] & {W{cin}});
    assign sum  = p_xor ^ {c[W-2:0], cin};
    assign cout = c[W-1];
endmodule

module bk_prefix_adder #(parameter int W = 8) (
    input  wire [W-1:0] a, b, input wire cin,
    output wire [W-1:0] sum, output wire cout
);
    localparam int S = (W <= 1) ? 1 : $clog2(W);
    wire [W-1:0] p_xor = a ^ b;
    wire [W-1:0] gw [0:2*S];
    wire [W-1:0] pw [0:2*S];
    assign gw[0] = a & b;
    assign pw[0] = p_xor;
    genvar s, i;
    generate
        for (s = 1; s <= S; s++) begin : gen_fwd
            localparam int STEP = 1 << s;
            localparam int SPAN = 1 << (s-1);
            for (i = 0; i < W; i++) begin : gen_bit
                if (((i + 1) % STEP == 0) && (i >= SPAN)) begin : gen_cell
                    assign gw[s][i] = gw[s-1][i] | (pw[s-1][i] & gw[s-1][i-SPAN]);
                    assign pw[s][i] = pw[s-1][i] & pw[s-1][i-SPAN];
                end else begin : gen_pass
                    assign gw[s][i] = gw[s-1][i];
                    assign pw[s][i] = pw[s-1][i];
                end
            end
        end
        for (s = S+1; s <= 2*S-1; s++) begin : gen_inv
            localparam int L    = 2*S - s;
            localparam int STEP = 1 << L;
            localparam int SPAN = 1 << (L-1);
            for (i = 0; i < W; i++) begin : gen_bit
                if ((i >= SPAN + STEP - 1) && (((i + 1 - SPAN) % STEP) == 0)) begin : gen_cell
                    assign gw[s][i] = gw[s-1][i] | (pw[s-1][i] & gw[s-1][i-SPAN]);
                    assign pw[s][i] = pw[s-1][i] & pw[s-1][i-SPAN];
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
