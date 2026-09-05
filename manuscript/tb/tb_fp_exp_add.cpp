// Experiment 4: exhaustive verification of fp_exp_add over the complete
// (e_a, e_b) input space, for the FP32/BF16 (EW=8) and FP16 (EW=5) instances.
#include "Vfp_exp_add.h"
#include "verilated.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>

static Vfp_exp_add* dut;

static void tick() {
    dut->clk = 0; dut->eval();
    dut->clk = 1; dut->eval();
}

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    dut = new Vfp_exp_add;

    const int EW   = atoi(getenv("EW")   ? getenv("EW")   : "8");
    const int BIAS = atoi(getenv("BIAS") ? getenv("BIAS") : "127");
    const int EMAX = atoi(getenv("EMAX") ? getenv("EMAX") : "254");
    const char* tag = getenv("TAG") ? getenv("TAG") : "EW8";
    const int NE = 1 << EW;

    char path[256];
    snprintf(path, sizeof path, "results/exp4_fp_exp_add_%s.log", tag);
    FILE* f = fopen(path, "w");
    fprintf(f, "# Experiment 4 - exhaustive fp_exp_add verification\n");
    fprintf(f, "# EW=%d BIAS=%d EMAX=%d  (prefix adder width IW = EW+2 = %d)\n",
            EW, BIAS, EMAX, EW + 2);
    fprintf(f, "# reference: e_raw = e_a + e_b - BIAS (exact integer)\n");
    fprintf(f, "#            overflow  <=> e_raw >  EMAX\n");
    fprintf(f, "#            underflow <=> e_raw <= 0\n");
    fprintf(f, "#            e_p = ovf ? EMAX+1 : unf ? 0 : e_raw\n");

    // reset
    dut->rst_n = 0; dut->ce = 0; dut->e_a = 0; dut->e_b = 0;
    tick(); tick();
    dut->rst_n = 1; dut->ce = 1;

    long n = 0, errs = 0, n_ovf = 0, n_unf = 0, n_norm = 0;
    int first_bad_a = -1, first_bad_b = -1;

    for (int ea = 0; ea < NE; ea++) {
        for (int eb = 0; eb < NE; eb++) {
            dut->e_a = ea; dut->e_b = eb;
            tick();                       // launch
            tick();                       // capture registered output

            int e_raw = ea + eb - BIAS;
            int exp_ovf = (e_raw > EMAX) ? 1 : 0;
            int exp_unf = (e_raw <= 0)   ? 1 : 0;
            int exp_ep  = exp_ovf ? (EMAX + 1) & ((1 << EW) - 1)
                        : exp_unf ? 0
                                  : (e_raw & ((1 << EW) - 1));

            int got_ep = dut->e_p, got_ovf = dut->overflow, got_unf = dut->underflow;
            bool bad = (got_ep != exp_ep) || (got_ovf != exp_ovf) || (got_unf != exp_unf);
            if (bad) {
                errs++;
                if (first_bad_a < 0) { first_bad_a = ea; first_bad_b = eb; }
                if (errs <= 20)
                    fprintf(f, "MISMATCH e_a=%3d e_b=%3d raw=%4d | got ep=%3d o=%d u=%d"
                               " | exp ep=%3d o=%d u=%d\n",
                            ea, eb, e_raw, got_ep, got_ovf, got_unf,
                            exp_ep, exp_ovf, exp_unf);
            }
            if (exp_ovf) n_ovf++; else if (exp_unf) n_unf++; else n_norm++;
            n++;
        }
    }

    fprintf(f, "# vectors=%ld mismatches=%ld\n", n, errs);
    fprintf(f, "# class coverage: overflow=%ld underflow=%ld in-range=%ld\n",
            n_ovf, n_unf, n_norm);
    fprintf(f, "# VERDICT %s\n", errs == 0 ? "PASS" : "FAIL");
    fclose(f);

    printf("Experiment 4 [%s]: vectors=%ld mismatches=%ld "
           "(ovf=%ld unf=%ld inrange=%ld) -> %s\n",
           tag, n, errs, n_ovf, n_unf, n_norm, errs == 0 ? "PASS" : "FAIL");
    if (errs) printf("  first mismatch at e_a=%d e_b=%d\n", first_bad_a, first_bad_b);
    delete dut;
    return errs ? 1 : 0;
}
