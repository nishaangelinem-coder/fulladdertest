// One Kogge-Stone black cell forced into a single LUT6_2 site.
//   G_out = G_i | (P_i & G_j)   -> O6 (function of I2, I1, I0)
//   P_out = P_i & P_j           -> O5 (function of I1, I3)
// Verbatim from the submitted ks_adder_prefix.sv / manuscript Appendix A.
`default_nettype none
(* keep_hierarchy = "yes" *)
module ks_black_cell (
    input  wire g_i, p_i,
    input  wire g_j, p_j,
    output wire g_o, p_o
);
    LUT6_2 #(.INIT(64'hF8F8_F8F8_CC00_CC00)) u_cell (
        .I0(g_j), .I1(p_i), .I2(g_i), .I3(p_j), .I4(1'b0), .I5(1'b1),
        .O6(g_o), .O5(p_o)
    );
endmodule
`default_nettype wire
