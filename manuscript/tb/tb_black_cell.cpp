// Experiment 2: exhaustive verification of the LUT6_2 black-cell packing,
// plus an independent derivation of the INIT constant from the truth table.
#include "Vks_black_cell.h"
#include "verilated.h"
#include <cstdio>
#include <cstdint>

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    Vks_black_cell* dut = new Vks_black_cell;

    int errs = 0, n = 0;
    FILE* f = fopen("results/exp2_black_cell.log", "w");
    fprintf(f, "# Experiment 2 - LUT6_2 black-cell exhaustive truth table\n");
    fprintf(f, "# g_i p_i g_j p_j | g_o exp_g | p_o exp_p\n");

    for (int v = 0; v < 16; v++) {
        int g_i = (v >> 3) & 1, p_i = (v >> 2) & 1;
        int g_j = (v >> 1) & 1, p_j = (v >> 0) & 1;
        dut->g_i = g_i; dut->p_i = p_i; dut->g_j = g_j; dut->p_j = p_j;
        dut->eval();
        int exp_g = g_i | (p_i & g_j);
        int exp_p = p_i & p_j;
        int got_g = dut->g_o, got_p = dut->p_o;
        if (got_g != exp_g || got_p != exp_p) errs++;
        n++;
        fprintf(f, "  %d   %d   %d   %d  |  %d    %d   |  %d    %d  %s\n",
                g_i, p_i, g_j, p_j, got_g, exp_g, got_p, exp_p,
                (got_g == exp_g && got_p == exp_p) ? "ok" : "MISMATCH");
    }

    // Independent derivation of INIT from the required functions, using the
    // pin assignment I0=g_j, I1=p_i, I2=g_i, I3=p_j, I4=0, I5=1.
    //   O6 = INIT[{I5,I4,I3,I2,I1,I0}]   -> needs g_i | (p_i & g_j)
    //   O5 = INIT[{0, I4,I3,I2,I1,I0}]   -> needs p_i & p_j
    uint64_t init = 0;
    for (int idx = 0; idx < 64; idx++) {
        int I0 = (idx >> 0) & 1, I1 = (idx >> 1) & 1, I2 = (idx >> 2) & 1;
        int I3 = (idx >> 3) & 1, I4 = (idx >> 4) & 1, I5 = (idx >> 5) & 1;
        int bit;
        if (I5 == 1)      bit = I2 | (I1 & I0);   // upper half serves O6
        else if (I4 == 0) bit = I1 & I3;          // lower half serves O5
        else              bit = I2 | (I1 & I0);   // don't-care; keep O6 pattern
        (void)I4;
        init |= ((uint64_t)bit) << idx;
    }
    const uint64_t claimed = 0xF8F8F8F8CC00CC00ULL;
    // Compare only the bits that are actually selected: I5=1 (bits 32..63 with
    // I4=0 -> 32..47) for O6, and I5=0,I4=0 (bits 0..15) for O5.
    uint64_t mask = 0x0000FFFF0000FFFFULL;
    bool init_ok = ((init & mask) == (claimed & mask));

    fprintf(f, "\n# Independently derived INIT      = 0x%016llX\n",
            (unsigned long long)init);
    fprintf(f, "# INIT claimed in manuscript      = 0x%016llX\n",
            (unsigned long long)claimed);
    fprintf(f, "# Selected-bit mask (I5=1,I4=0 | I5=0,I4=0) = 0x%016llX\n",
            (unsigned long long)mask);
    fprintf(f, "# Functionally selected bits agree: %s\n", init_ok ? "YES" : "NO");
    fprintf(f, "# vectors=%d mismatches=%d\n", n, errs);
    fprintf(f, "# VERDICT %s\n", (errs == 0 && init_ok) ? "PASS" : "FAIL");
    fclose(f);

    printf("Experiment 2: vectors=%d mismatches=%d  INIT_selected_bits_agree=%s -> %s\n",
           n, errs, init_ok ? "YES" : "NO",
           (errs == 0 && init_ok) ? "PASS" : "FAIL");
    printf("  derived INIT = 0x%016llX ; claimed = 0x%016llX\n",
           (unsigned long long)init, (unsigned long long)claimed);
    delete dut;
    return (errs == 0 && init_ok) ? 0 : 1;
}
