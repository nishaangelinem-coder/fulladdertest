// Wrapper instantiating all four carry-propagate topologies at one width,
// for Experiment 1 (exhaustive equivalence against integer addition).
`default_nettype none
module adder_quad #(parameter int W = 8) (
    input  wire [W-1:0] a, b,
    input  wire         cin,
    output wire [W-1:0] s_ks, s_ksl, s_bk, s_rca,
    output wire         c_ks, c_ksl, c_bk, c_rca
);
    ks_prefix_adder      #(.W(W)) u_ks  (.a(a), .b(b), .cin(cin), .sum(s_ks),  .cout(c_ks));
    ks_prefix_adder_lut6 #(.W(W)) u_ksl (.a(a), .b(b), .cin(cin), .sum(s_ksl), .cout(c_ksl));
    bk_prefix_adder_lut6 #(.W(W)) u_bk  (.a(a), .b(b), .cin(cin), .sum(s_bk),  .cout(c_bk));
    rca_adder            #(.W(W)) u_rca (.a(a), .b(b), .cin(cin), .sum(s_rca), .cout(c_rca));
endmodule
`default_nettype wire
