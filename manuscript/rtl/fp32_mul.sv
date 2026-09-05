// ---------------------------------------------------------------------------
// fp32_mul.sv
//
// FP32 x FP32 -> FP32 multiply datapath built to Sections 3.1 and 4.3:
// sign XOR, exponent add with bias fold, 24 x 24 significand product,
// single-bit conditional normalisation (the product lies in [1,4)), and
// round-to-nearest-even over guard/round/sticky. Subnormal operands are
// flushed to zero (FTZ); underflow flushes the result to zero.
//
// Two parameters expose the rounding defects that Section 6.4 and [D5] must
// discriminate between:
//
//   ROUND_MODE  0 = round-to-nearest-even (correct)
//               1 = round-toward-zero (truncation)
//               2 = round-to-nearest, ties-away (no even tie-break)
//
//   STICKY_W    number of low-order product bits included in the sticky OR.
//               24 (default) is the full width and is correct. A smaller
//               value models the common shortcut of building the sticky tree
//               over only the top few bits below the round position.
// ---------------------------------------------------------------------------
`default_nettype none
module fp32_mul #(
    parameter int ROUND_MODE = 0,
    parameter int STICKY_W   = 24
) (
    input  wire [31:0] a,
    input  wire [31:0] b,
    output wire [31:0] y
);
    // ---- unpack -----------------------------------------------------------
    wire        sa = a[31],       sb = b[31];
    wire [7:0]  ea = a[30:23],    eb = b[30:23];
    wire [22:0] ma = a[22:0],     mb = b[22:0];

    wire a_is_zero = (ea == 8'd0);                      // FTZ: subnormal -> 0
    wire b_is_zero = (eb == 8'd0);
    wire a_is_inf  = (ea == 8'hFF) && (ma == 23'd0);
    wire b_is_inf  = (eb == 8'hFF) && (mb == 23'd0);
    wire a_is_nan  = (ea == 8'hFF) && (ma != 23'd0);
    wire b_is_nan  = (eb == 8'hFF) && (mb != 23'd0);

    wire sy = sa ^ sb;

    // ---- significand product ---------------------------------------------
    wire [23:0] siga = {1'b1, ma};
    wire [23:0] sigb = {1'b1, mb};
    wire [47:0] prod = siga * sigb;                     // in [2^46, 2^48)

    // ---- exponent: e_a + e_b - 127, signed, 10-bit intermediate ----------
    wire signed [9:0] e_sum = $signed({2'b00, ea}) + $signed({2'b00, eb}) - 10'sd127;

    // ---- normalisation: single conditional right shift --------------------
    wire        shift    = prod[47];
    wire signed [9:0] e_norm = e_sum + (shift ? 10'sd1 : 10'sd0);
    // 24-bit significand and the 24 (or 23) bits below it
    wire [23:0] sig_n = shift ? prod[47:24] : prod[46:23];
    wire [23:0] rem_n = shift ? {prod[23:0]}          // 24 bits below
                              : {prod[22:0], 1'b0};   // 23 bits, left-aligned

    // ---- guard / round / sticky ------------------------------------------
    wire        R = rem_n[23];
    wire [22:0] low = rem_n[22:0];
    // sticky over the STICKY_W-1 bits immediately below R (full width = 23)
    localparam int SW = (STICKY_W - 1 > 23) ? 23 : (STICKY_W - 1);
    wire        S = |(low[22 -: (SW < 1 ? 1 : SW)]);
    wire        L = sig_n[0];

    wire roundup = (ROUND_MODE == 0) ? (R & (S | L))     // nearest, ties to even
                 : (ROUND_MODE == 1) ? 1'b0              // toward zero
                 :                     R;                // nearest, ties away

    wire [24:0] sig_r = {1'b0, sig_n} + {24'd0, roundup};
    wire        carry = sig_r[24];
    wire [23:0] sig_f = carry ? sig_r[24:1] : sig_r[23:0];
    wire signed [9:0] e_f = e_norm + (carry ? 10'sd1 : 10'sd0);

    // ---- range classification and packing --------------------------------
    wire zero_in  = a_is_zero | b_is_zero;
    wire nan_out  = a_is_nan | b_is_nan | (a_is_inf & b_is_zero) | (b_is_inf & a_is_zero);
    wire inf_out  = (a_is_inf | b_is_inf) & ~nan_out;
    wire ovf      = (e_f >= 10'sd255);
    wire unf      = (e_f <= 10'sd0);

    assign y = nan_out            ? 32'h7FC00000
             : inf_out            ? {sy, 8'hFF, 23'd0}
             : zero_in            ? {sy, 31'd0}
             : ovf                ? {sy, 8'hFF, 23'd0}
             : unf                ? {sy, 31'd0}          // FTZ
             :                      {sy, e_f[7:0], sig_f[22:0]};
endmodule
`default_nettype wire
