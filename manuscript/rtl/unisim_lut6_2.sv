// ---------------------------------------------------------------------------
// unisim_lut6_2.sv
// Behavioural model of the AMD UltraScale+ LUT6_2 primitive, sufficient for
// functional simulation without the Vivado UNISIM library.
//
// UG574 semantics:
//   O6 = INIT[{I5,I4,I3,I2,I1,I0}]     (full 6-input function)
//   O5 = INIT[{1'b0,I4,I3,I2,I1,I0}]   (5-input function, lower half)
// ---------------------------------------------------------------------------
`default_nettype none
module LUT6_2 #(
    parameter [63:0] INIT = 64'h0000_0000_0000_0000
) (
    input  wire I0, I1, I2, I3, I4, I5,
    output wire O5,
    output wire O6
);
    wire [5:0] a6 = {I5, I4, I3, I2, I1, I0};
    wire [5:0] a5 = {1'b0, I4, I3, I2, I1, I0};
    assign O6 = INIT[a6];
    assign O5 = INIT[a5];
endmodule
`default_nettype wire
