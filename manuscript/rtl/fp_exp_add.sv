// fp_exp_add extracted verbatim from the submitted ks_adder_prefix.sv.
// Instantiates ks_prefix_adder_lut6 with W = EW+2 (10 for FP32/BF16, 7 for FP16).
`default_nettype none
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
