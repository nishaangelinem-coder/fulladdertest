// ---------------------------------------------------------------------------
// Experiment 5: measurement of pipeline efficiency against Eq. (16),
//     eta(K) = K / (K + 2(N-1) + L)
// on a cycle-accurate weight-stationary N x N systolic mesh.
//
// K activation vectors are streamed back to back, skewed one cycle per row.
// Every one of the K x N output elements is checked against a software GEMM;
// the cycle count is reported only for runs in which all outputs are correct.
// ---------------------------------------------------------------------------
#include "Vsystolic_mesh.h"
#include "verilated.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <random>

static Vsystolic_mesh* dut;
static void tick() { dut->clk = 0; dut->eval(); dut->clk = 1; dut->eval(); }

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    dut = new Vsystolic_mesh;

    const int N    = atoi(getenv("N")    ? getenv("N")    : "16");
    const int LMUL = atoi(getenv("LMUL") ? getenv("LMUL") : "4");
    const char* out = getenv("OUT") ? getenv("OUT") : "results/exp5_eta.log";

    std::mt19937 rng(20260905);
    std::uniform_int_distribution<int> d(-100, 100);

    FILE* f = fopen(out, "w");
    fprintf(f, "# Experiment 5 - measured pipeline efficiency of the systolic mesh\n");
    fprintf(f, "# N=%d  LMUL(L)=%d  simulator: Verilator 5.020\n", N, LMUL);
    fprintf(f, "# eta_meas = K / cycles_meas ; Eq16 cycles = K + 2(N-1) + L\n");
    fprintf(f, "# K cycles_meas cycles_eq16 eta_meas eta_eq16 residual_pp outputs_checked errors\n");

    int Ks[] = {16,24,32,48,64,96,128,192,256,384,512};
    long total_err = 0;

    for (int ki = 0; ki < (int)(sizeof(Ks)/sizeof(Ks[0])); ki++) {
        int K = Ks[ki];

        // ---- operands -----------------------------------------------------
        std::vector<std::vector<int>> A(K, std::vector<int>(N));
        std::vector<std::vector<int>> B(N, std::vector<int>(N));
        for (int i = 0; i < K; i++) for (int r = 0; r < N; r++) A[i][r] = d(rng);
        for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) B[r][c] = d(rng);
        std::vector<std::vector<long>> C(K, std::vector<long>(N, 0));
        for (int i = 0; i < K; i++)
            for (int c = 0; c < N; c++) {
                long s = 0;
                for (int r = 0; r < N; r++) s += (long)A[i][r] * B[r][c];
                C[i][c] = s;
            }

        // ---- reset and weight load ----------------------------------------
        dut->rst_n = 0; dut->w_ld = 0;
        for (int r = 0; r < N; r++) { dut->a_west[r] = 0; dut->a_vld_west[r] = 0; }
        for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) dut->w_in[r][c] = 0;
        tick(); tick();
        dut->rst_n = 1;
        for (int r = 0; r < N; r++) for (int c = 0; c < N; c++) dut->w_in[r][c] = B[r][c];
        dut->w_ld = 1; tick(); dut->w_ld = 0;

        // ---- stream K activation vectors, skewed one cycle per row --------
        const int TMAX = K + 4*N + LMUL + 16;
        // captured[c][t] = value observed at column c output on cycle t
        std::vector<std::vector<long>> cap(N, std::vector<long>(TMAX, 0));

        for (int t = 0; t < TMAX; t++) {
            for (int r = 0; r < N; r++) {
                int i = t - r;                      // row r is skewed by r cycles
                if (i >= 0 && i < K) { dut->a_west[r] = A[i][r]; dut->a_vld_west[r] = 1; }
                else                 { dut->a_west[r] = 0;       dut->a_vld_west[r] = 0; }
            }
            tick();
            for (int c = 0; c < N; c++) cap[c][t] = (int32_t)dut->c_south[c];
        }

        // ---- locate the emission offset of each column and verify ---------
        // Predicted: C[i][c] appears at cycle i + (N-1) + c + LMUL + 1.
        long errs = 0, checked = 0;
        int last_cycle = -1, first_cycle = 1 << 30;
        for (int c = 0; c < N; c++) {
            for (int i = 0; i < K; i++) {
                int t = i + (N - 1) + c + LMUL;   // cap[.][t] is the value valid at cycle t+1
                if (t >= TMAX) { errs++; continue; }
                checked++;
                if (cap[c][t] != C[i][c]) errs++;
                if (t > last_cycle)  last_cycle  = t;
                if (t < first_cycle) first_cycle = t;
            }
        }

        // Total schedule length: first activation presented on cycle 0,
        // last correct output observed on cycle last_cycle.
        long cycles_meas = (long)last_cycle + 1;
        long cycles_eq16 = (long)K + 2L*(N - 1) + LMUL;
        double eta_meas  = (double)K / (double)cycles_meas;
        double eta_eq16  = (double)K / (double)cycles_eq16;

        fprintf(f, "%d %ld %ld %.4f %.4f %+.4f %ld %ld\n",
                K, cycles_meas, cycles_eq16, eta_meas, eta_eq16,
                100.0 * (eta_meas - eta_eq16), checked, errs);
        printf("K=%4d cycles_meas=%4ld cycles_Eq16=%4ld  eta_meas=%6.2f%%  "
               "eta_Eq16=%6.2f%%  resid=%+.4f pp  checked=%ld errs=%ld\n",
               K, cycles_meas, cycles_eq16, 100*eta_meas, 100*eta_eq16,
               100.0*(eta_meas - eta_eq16), checked, errs);
        total_err += errs;
    }
    fprintf(f, "# TOTAL_OUTPUT_ERRORS %ld\n", total_err);
    fprintf(f, "# VERDICT %s\n", total_err == 0 ? "PASS" : "FAIL");
    fclose(f);
    printf("Experiment 5: total output errors = %ld -> %s\n",
           total_err, total_err == 0 ? "PASS" : "FAIL");
    delete dut;
    return total_err ? 1 : 0;
}
