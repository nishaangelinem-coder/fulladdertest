// ============================================================
// Testbench for Full Adder - SystemVerilog
// Verifies all 8 input combinations and checks functional
// correctness. Dumps VCD for waveform viewing.
// ============================================================

`timescale 1ns/1ps

module tb_full_adder;

    // ---- DUT ports ----
    logic a, b, cin;
    logic sum, cout;

    // ---- Instantiate DUT ----
    full_adder dut (
        .a    (a),
        .b    (b),
        .cin  (cin),
        .sum  (sum),
        .cout (cout)
    );

    // ---- Expected output task ----
    int pass_count = 0;
    int fail_count = 0;

    task automatic check(
        input logic ta, tb_i, tcin,
        input logic exp_sum, exp_cout
    );
        #5; // propagation delay wait
        if (sum === exp_sum && cout === exp_cout) begin
            $display("[PASS] a=%0b b=%0b cin=%0b | sum=%0b cout=%0b",
                     ta, tb_i, tcin, sum, cout);
            pass_count++;
        end else begin
            $display("[FAIL] a=%0b b=%0b cin=%0b | Expected sum=%0b cout=%0b | Got sum=%0b cout=%0b",
                     ta, tb_i, tcin, exp_sum, exp_cout, sum, cout);
            fail_count++;
        end
    endtask

    // ---- Stimulus ----
    initial begin
        // VCD dump for Cadence SimVision
        $dumpfile("dump.vcd");
        $dumpvars(0, tb_full_adder);

        $display("========================================");
        $display("  Full Adder Verification (All 8 cases)");
        $display("========================================");

        // {a, b, cin} -> {sum, cout}
        // 0+0+0 = 0, cout=0
        a=0; b=0; cin=0; check(0,0,0, 0, 0);

        // 0+0+1 = 1, cout=0
        a=0; b=0; cin=1; check(0,0,1, 1, 0);

        // 0+1+0 = 1, cout=0
        a=0; b=1; cin=0; check(0,1,0, 1, 0);

        // 0+1+1 = 0, cout=1
        a=0; b=1; cin=1; check(0,1,1, 0, 1);

        // 1+0+0 = 1, cout=0
        a=1; b=0; cin=0; check(1,0,0, 1, 0);

        // 1+0+1 = 0, cout=1
        a=1; b=0; cin=1; check(1,0,1, 0, 1);

        // 1+1+0 = 0, cout=1
        a=1; b=1; cin=0; check(1,1,0, 0, 1);

        // 1+1+1 = 1, cout=1
        a=1; b=1; cin=1; check(1,1,1, 1, 1);

        $display("========================================");
        $display("  Results: %0d PASSED, %0d FAILED", pass_count, fail_count);
        $display("========================================");

        if (fail_count == 0)
            $display("  *** ALL TESTS PASSED ***");
        else
            $display("  *** VERIFICATION FAILED ***");

        $finish;
    end

    // ---- Timeout watchdog ----
    initial begin
        #1000;
        $display("[ERROR] Simulation timeout!");
        $finish;
    end

endmodule
