// ---------------------------------------------------------------------------
// Experiment 6: ULP characterisation of the FP32 multiply datapath.
//
// Reference: for FP32 operands the double-precision product (double)a*(double)b
// is EXACT (a 48-bit significand fits the 53-bit double format), so it serves
// as the infinitely precise reference r_ref of Eq. (13) without recourse to
// MPFR. ULP error is |r_hw - r_ref| / ulp(r_ref).
// ---------------------------------------------------------------------------
#include "Vfp32_mul.h"
#include "verilated.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <cstdint>
#include <random>

static inline uint32_t f2b(float f) { uint32_t u; memcpy(&u, &f, 4); return u; }
static inline float    b2f(uint32_t u) { float f; memcpy(&f, &u, 4); return f; }

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    Vfp32_mul* dut = new Vfp32_mul;

    const long   NV  = atol(getenv("NV")  ? getenv("NV")  : "10000000");
    const char*  TAG = getenv("TAG") ? getenv("TAG") : "rne_full";
    const char*  DESC= getenv("DESC")? getenv("DESC"): "";
    const unsigned SEED = 20260905u;

    std::mt19937 rng(SEED);
    // Draw exponents uniformly over the normal range and mantissas uniformly,
    // so the whole normal binade structure is covered (Section 5).
    std::uniform_int_distribution<int>      de(1, 254);
    std::uniform_int_distribution<uint32_t> dm(0, (1u << 23) - 1);
    std::uniform_int_distribution<int>      ds(0, 1);

    long  n_meas = 0, n_exact = 0, n_skip = 0;
    double sum_ulp = 0.0, sum_ulp2 = 0.0, max_ulp = 0.0;
    long  n_gt_half = 0;
    uint32_t worst_a = 0, worst_b = 0;

    for (long i = 0; i < NV; i++) {
        uint32_t ua = ((uint32_t)ds(rng) << 31) | ((uint32_t)de(rng) << 23) | dm(rng);
        uint32_t ub = ((uint32_t)ds(rng) << 31) | ((uint32_t)de(rng) << 23) | dm(rng);
        dut->a = ua; dut->b = ub;
        dut->eval();
        uint32_t uy = dut->y;

        double exact = (double)b2f(ua) * (double)b2f(ub);   // exact
        float  hw    = b2f(uy);

        // Skip results that leave the normal range: FTZ and overflow are
        // architectural responses, not rounding errors.
        if (!std::isfinite(hw) || hw == 0.0f) { n_skip++; continue; }
        int e; std::frexp(exact, &e);
        double ulp = std::ldexp(1.0, e - 1 - 23);
        if (ulp == 0.0) { n_skip++; continue; }

        double err = std::fabs((double)hw - exact) / ulp;
        float  ref = (float)exact;                          // correctly rounded

        if (uy == f2b(ref)) n_exact++;
        if (err > 0.5 + 1e-12) n_gt_half++;
        if (err > max_ulp) { max_ulp = err; worst_a = ua; worst_b = ub; }
        sum_ulp  += err;
        sum_ulp2 += err * err;
        n_meas++;
    }

    double mean = sum_ulp / n_meas;
    double var  = sum_ulp2 / n_meas - mean * mean;
    double sd   = var > 0 ? std::sqrt(var) : 0.0;

    char path[256];
    snprintf(path, sizeof path, "results/exp6_ulp_%s.log", TAG);
    FILE* f = fopen(path, "w");
    fprintf(f, "# Experiment 6 - FP32 multiply-path ULP characterisation\n");
    fprintf(f, "# configuration: %s  %s\n", TAG, DESC);
    fprintf(f, "# vectors drawn = %ld (Mersenne Twister, seed %u)\n", NV, SEED);
    fprintf(f, "# measured (finite, non-zero result) = %ld ; skipped (FTZ/overflow) = %ld\n",
            n_meas, n_skip);
    fprintf(f, "max_ulp            %.6f\n", max_ulp);
    fprintf(f, "mean_ulp           %.6f\n", mean);
    fprintf(f, "stddev_ulp         %.6f\n", sd);
    fprintf(f, "exactly_rounded_%% %.4f\n", 100.0 * n_exact / n_meas);
    fprintf(f, "fraction_gt_0.5ulp_%% %.4f\n", 100.0 * n_gt_half / n_meas);
    fprintf(f, "worst_case_operands a=0x%08X b=0x%08X\n", worst_a, worst_b);
    fclose(f);

    printf("%-14s max=%.4f mean=%.4f sd=%.4f exact=%.2f%% >0.5ulp=%.2f%% "
           "(n=%ld skip=%ld)\n",
           TAG, max_ulp, mean, sd, 100.0*n_exact/n_meas, 100.0*n_gt_half/n_meas,
           n_meas, n_skip);
    delete dut;
    return 0;
}
