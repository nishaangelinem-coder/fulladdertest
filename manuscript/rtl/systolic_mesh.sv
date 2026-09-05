// ---------------------------------------------------------------------------
// systolic_mesh.sv
//
// Cycle-accurate weight-stationary N x N systolic mesh, built to the dataflow
// stated in Section 3.2 of the manuscript: matrix B held in per-element weight
// registers, matrix A streaming west to east through one register per hop,
// partial sums propagating north to south through one register per hop, and a
// per-element multiply pipeline of depth LMUL.
//
// The arithmetic is integer. This is deliberate: Eq. (16) is a claim about the
// SCHEDULE, not about the arithmetic, and integer MACs let the mesh output be
// checked exactly against a software GEMM. A correct output matrix is what
// makes the measured cycle count meaningful.
//
// PE(r,c) holds B[r][c]. Activation a_r enters row r from the west, skewed by
// r cycles. Partial sums accumulate down column c. Output C[i][c] leaves the
// bottom of column c.
// ---------------------------------------------------------------------------
`default_nettype none

module pe_mac #(
    parameter int DW   = 16,   // operand width
    parameter int AW   = 32,   // accumulator width
    parameter int LMUL = 4     // multiply pipeline depth (>= 1)
) (
    input  wire                   clk,
    input  wire                   rst_n,
    input  wire signed [DW-1:0]   a_in,
    input  wire                   a_vld_in,
    input  wire signed [DW-1:0]   w_in,      // stationary weight, loaded on w_ld
    input  wire                   w_ld,
    input  wire signed [AW-1:0]   p_in,
    input  wire                   p_vld_in,
    output logic signed [DW-1:0]  a_out,
    output logic                  a_vld_out,
    output logic signed [AW-1:0]  p_out,
    output logic                  p_vld_out
);
    logic signed [DW-1:0] w_reg;
    always_ff @(posedge clk or negedge rst_n)
        if (!rst_n)     w_reg <= '0;
        else if (w_ld)  w_reg <= w_in;

    // Eastbound operand: exactly one register stage per hop (Section 3.2).
    always_ff @(posedge clk or negedge rst_n)
        if (!rst_n) begin a_out <= '0; a_vld_out <= 1'b0; end
        else        begin a_out <= a_in; a_vld_out <= a_vld_in; end

    // Multiply pipeline of depth LMUL.
    logic signed [AW-1:0] mpipe [0:LMUL-1];
    logic                 mvld  [0:LMUL-1];
    integer k;
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            for (k = 0; k < LMUL; k++) begin mpipe[k] <= '0; mvld[k] <= 1'b0; end
        end else begin
            mpipe[0] <= AW'(a_in) * AW'(w_reg);
            mvld [0] <= a_vld_in;
            for (k = 1; k < LMUL; k++) begin
                mpipe[k] <= mpipe[k-1];
                mvld [k] <= mvld [k-1];
            end
        end
    end

    // Southbound accumulate: one register stage per hop.
    always_ff @(posedge clk or negedge rst_n)
        if (!rst_n) begin p_out <= '0; p_vld_out <= 1'b0; end
        else begin
            p_out     <= p_in + mpipe[LMUL-1];
            p_vld_out <= p_vld_in;
        end
endmodule


module systolic_mesh #(
    parameter int N    = 16,
    parameter int DW   = 16,
    parameter int AW   = 32,
    parameter int LMUL = 4
) (
    input  wire                 clk,
    input  wire                 rst_n,
    input  wire  signed [DW-1:0] a_west [0:N-1],   // one activation per row
    input  wire                  a_vld_west [0:N-1],
    input  wire  signed [DW-1:0] w_in  [0:N-1][0:N-1],
    input  wire                  w_ld,
    output logic signed [AW-1:0] c_south [0:N-1],  // one result per column
    output logic                 c_vld_south [0:N-1]
);
    logic signed [DW-1:0] a_h [0:N-1][0:N];
    logic                 v_h [0:N-1][0:N];
    logic signed [AW-1:0] p_v [0:N][0:N-1];
    logic                 v_v [0:N][0:N-1];

    genvar r, c;
    generate
        for (r = 0; r < N; r++) begin : gen_west
            assign a_h[r][0] = a_west[r];
            assign v_h[r][0] = a_vld_west[r];
        end
        for (c = 0; c < N; c++) begin : gen_north
            assign p_v[0][c] = '0;
            assign v_v[0][c] = 1'b1;
        end
        for (r = 0; r < N; r++) begin : gen_row
            for (c = 0; c < N; c++) begin : gen_col
                pe_mac #(.DW(DW), .AW(AW), .LMUL(LMUL)) u_pe (
                    .clk(clk), .rst_n(rst_n),
                    .a_in(a_h[r][c]),   .a_vld_in(v_h[r][c]),
                    .w_in(w_in[r][c]),  .w_ld(w_ld),
                    .p_in(p_v[r][c]),   .p_vld_in(v_v[r][c]),
                    .a_out(a_h[r][c+1]),.a_vld_out(v_h[r][c+1]),
                    .p_out(p_v[r+1][c]),.p_vld_out(v_v[r+1][c])
                );
            end
        end
        for (c = 0; c < N; c++) begin : gen_south
            assign c_south[c]     = p_v[N][c];
            assign c_vld_south[c] = v_v[N][c];
        end
    endgenerate
endmodule
`default_nettype wire
