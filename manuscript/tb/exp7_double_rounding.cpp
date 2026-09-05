// ---------------------------------------------------------------------------
// Experiment 7: quantification of the double-rounding mechanism named in [D5].
//
// Two multiply-accumulate structures are compared against the exact value of
// a*b + c:
//   FUSED   - the unrounded product enters the accumulator; one rounding.
//   UNFUSED - the product is rounded to FP32 before the accumulator; two.
//
// The reference is computed with __float128, which represents a*b + c exactly
// for FP32 inputs whenever the exponent spread is within its 113-bit
// significand; cases outside that are excluded and counted.
// ---------------------------------------------------------------------------
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <cstdint>
#include <random>
#include <quadmath.h>

static inline float b2f(uint32_t u) { float f; memcpy(&f, &u, 4); return f; }
static inline uint32_t f2b(float f) { uint32_t u; memcpy(&u, &f, 4); return u; }

struct Stat {
    double maxu = 0, sum = 0, sum2 = 0; long n = 0, exact = 0, gt_half = 0;
    void add(double e, bool is_exact) {
        if (e > maxu) maxu = e;
        sum += e; sum2 += e * e; n++;
        if (is_exact) exact++;
        if (e > 0.5 + 1e-12) gt_half++;
    }
    void print(FILE* f, const char* tag) {
        double m = sum / n, sd = std::sqrt(sum2 / n - m * m);
        fprintf(f, "%-8s max_ulp=%.6f mean_ulp=%.6f stddev=%.6f "
                   "exactly_rounded=%.4f%% frac_gt_0.5ulp=%.4f%% n=%ld\n",
                tag, maxu, m, sd, 100.0 * exact / n, 100.0 * gt_half / n, n);
        printf("%-8s max=%.4f mean=%.4f sd=%.4f exact=%.2f%% >0.5ulp=%.2f%% n=%ld\n",
               tag, maxu, m, sd, 100.0 * exact / n, 100.0 * gt_half / n, n);
    }
};

int main(int argc, char** argv) {
    const long NV = (argc > 1) ? atol(argv[1]) : 10000000L;
    std::mt19937 rng(20260905u);
    std::uniform_int_distribution<int>      de(100, 154);   // keep a*b+c in range
    std::uniform_int_distribution<uint32_t> dm(0, (1u << 23) - 1);
    std::uniform_int_distribution<int>      ds(0, 1);

    Stat fused, unfused;
    long skipped = 0;

    for (long i = 0; i < NV; i++) {
        uint32_t ua = ((uint32_t)ds(rng) << 31) | ((uint32_t)de(rng) << 23) | dm(rng);
        uint32_t ub = ((uint32_t)ds(rng) << 31) | ((uint32_t)de(rng) << 23) | dm(rng);
        uint32_t uc = ((uint32_t)ds(rng) << 31) | ((uint32_t)de(rng) << 23) | dm(rng);
        float a = b2f(ua), b = b2f(ub), c = b2f(uc);

        __float128 ex = (__float128)a * (__float128)b + (__float128)c;
        if (ex == 0 || !finiteq(ex)) { skipped++; continue; }

        int e; frexpq(ex, &e);
        __float128 ulp = ldexpq(1.0Q, e - 1 - 23);

        float y_f = fmaf(a, b, c);                 // one rounding
        float p   = a * b;                          // rounded product
        float y_u = p + c;                          // second rounding
        if (!std::isfinite(y_f) || !std::isfinite(y_u)) { skipped++; continue; }

        float ref = (float)ex;                      // correctly rounded a*b+c

        double ef = (double)fabsq(((__float128)y_f - ex) / ulp);
        double eu = (double)fabsq(((__float128)y_u - ex) / ulp);
        fused.add(ef, f2b(y_f) == f2b(ref));
        unfused.add(eu, f2b(y_u) == f2b(ref));
    }

    FILE* f = fopen("results/exp7_double_rounding.log", "w");
    fprintf(f, "# Experiment 7 - double rounding across the multiply and accumulate normalisers\n");
    fprintf(f, "# vectors drawn = %ld ; skipped (out of range) = %ld\n", NV, skipped);
    fprintf(f, "# reference: exact a*b + c in __float128, rounded once to FP32\n");
    fused.print(f, "FUSED");
    unfused.print(f, "UNFUSED");
    fclose(f);
    return 0;
}
