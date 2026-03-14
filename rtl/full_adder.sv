// ============================================================
// Full Adder - SystemVerilog RTL
// Description : 1-bit Full Adder with Sum and Carry-out
// Inputs      : a, b  - 1-bit addends
//               cin   - carry-in
// Outputs     : sum   - 1-bit sum
//               cout  - carry-out
// ============================================================

module full_adder (
    input  logic a,
    input  logic b,
    input  logic cin,
    output logic sum,
    output logic cout
);

    // Sum:  XOR of all three inputs
    assign sum  = a ^ b ^ cin;

    // Carry: majority function
    assign cout = (a & b) | (b & cin) | (a & cin);

endmodule
