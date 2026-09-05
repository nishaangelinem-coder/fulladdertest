// Experiment 1: exhaustive equivalence of the Kogge-Stone (behavioural),
// Kogge-Stone (LUT6_2-packed), Brent-Kung (LUT6_2-packed) and ripple-carry
// adders against integer a + b + cin over the complete input space.
#include "Vadder_quad.h"
#include "verilated.h"
#include <cstdio>
#include <cstdlib>

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    Vadder_quad* dut = new Vadder_quad;

    const int  W    = atoi(getenv("W") ? getenv("W") : "8");
    const long N    = 1L << W;
    const long mask = N - 1;
    long errs[4] = {0,0,0,0}, n = 0;

    for (long a = 0; a < N; a++)
        for (long b = 0; b < N; b++)
            for (int ci = 0; ci < 2; ci++) {
                dut->a = a; dut->b = b; dut->cin = ci;
                dut->eval();
                long ref     = a + b + ci;
                long got_ks  = ((long)dut->c_ks  << W) | ((long)dut->s_ks  & mask);
                long got_ksl = ((long)dut->c_ksl << W) | ((long)dut->s_ksl & mask);
                long got_bk  = ((long)dut->c_bk  << W) | ((long)dut->s_bk  & mask);
                long got_rca = ((long)dut->c_rca << W) | ((long)dut->s_rca & mask);
                if (got_ks  != ref) errs[0]++;
                if (got_ksl != ref) errs[1]++;
                if (got_bk  != ref) errs[2]++;
                if (got_rca != ref) errs[3]++;
                n++;
            }
    printf("%d %ld %ld %ld %ld %ld\n", W, n, errs[0], errs[1], errs[2], errs[3]);
    delete dut;
    return (errs[0]|errs[1]|errs[2]|errs[3]) ? 1 : 0;
}
