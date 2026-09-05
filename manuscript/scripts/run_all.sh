#!/usr/bin/env bash
# Reproduce every measured figure in the filled manuscript.
# Requires: verilator, iverilog, yowasp-yosys, g++ with libquadmath.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p results sim
R=$PWD

echo "=== Experiment 1: exhaustive carry-propagate adder verification ==="
printf '%s\n' "# Experiment 1 - exhaustive carry-propagate adder verification" \
  "# simulator: Verilator; reference: integer a + b + cin" \
  "# width vectors err_KS err_KS_LUT6 err_BK err_RCA" > results/exp1_prefix_exhaustive.log
for W in 2 3 4 5 6 7 8 9 10 11 12; do
  verilator --cc --exe --build -Wno-UNOPTFLAT -Wno-DECLFILENAME -Wno-WIDTHEXPAND \
    -GW=$W --top-module adder_quad -Mdir "$R/sim/obj_q$W" \
    "$R/rtl/unisim_lut6_2.sv" "$R/rtl/ks_black_cell.sv" \
    "$R/rtl/ks_adder_prefix_fixed.sv" "$R/rtl/adder_quad.sv" \
    "$R/tb/tb_adder_quad.cpp" -o Vq >/dev/null 2>&1
  W=$W "./sim/obj_q$W/Vq" | tee -a results/exp1_prefix_exhaustive.log
done

echo "=== Experiment 2: LUT6_2 black-cell truth table and INIT ==="
verilator --cc --exe --build -Wno-UNOPTFLAT -Wno-DECLFILENAME -Wno-WIDTHEXPAND \
  --top-module ks_black_cell -Mdir "$R/sim/obj_bc" \
  "$R/rtl/unisim_lut6_2.sv" "$R/rtl/ks_black_cell.sv" "$R/tb/tb_black_cell.cpp" \
  -o Vbc >/dev/null 2>&1
./sim/obj_bc/Vbc

echo "=== Experiment 3: LUT-site census ==="
python3 scripts/exp3_census.py

echo "=== Experiment 4: exhaustive fp_exp_add ==="
for cfg in "8 127 254 obj_exp8 FP32_BF16" "5 15 30 obj_exp5 FP16"; do
  set -- $cfg
  verilator --cc --exe --build -Wno-UNOPTFLAT -Wno-DECLFILENAME -Wno-WIDTHEXPAND \
    -Wno-UNUSEDSIGNAL -GEW=$1 -GBIAS=$2 -GEMAX=$3 \
    --top-module fp_exp_add -Mdir "$R/sim/$4" \
    "$R/rtl/unisim_lut6_2.sv" "$R/rtl/ks_black_cell.sv" \
    "$R/rtl/ks_adder_prefix_fixed.sv" "$R/rtl/fp_exp_add.sv" \
    "$R/tb/tb_fp_exp_add.cpp" -o Vexp >/dev/null 2>&1
  EW=$1 BIAS=$2 EMAX=$3 TAG=$5 "./sim/$4/Vexp"
done

echo "=== Experiment 5: pipeline efficiency against Eq. (16) ==="
for L in 1 2 4 7 10; do
  verilator --cc --exe --build -Wno-DECLFILENAME -Wno-UNUSEDSIGNAL \
    -Wno-WIDTHEXPAND -Wno-UNOPTFLAT -GN=16 -GDW=16 -GAW=32 -GLMUL=$L \
    --top-module systolic_mesh -Mdir "$R/sim/obj_mesh_L$L" \
    "$R/rtl/systolic_mesh.sv" "$R/tb/tb_mesh_eta.cpp" -o Vmesh >/dev/null 2>&1
  echo "--- L = $L ---"
  N=16 LMUL=$L OUT="results/exp5_eta_L$L.log" "./sim/obj_mesh_L$L/Vmesh" | tail -2
done

echo "=== Experiment 6: multiply-path ULP characterisation ==="
run_mul () {
  verilator --cc --exe --build -Wno-DECLFILENAME -Wno-UNUSEDSIGNAL \
    -Wno-WIDTHEXPAND -Wno-WIDTHTRUNC -GROUND_MODE=$2 -GSTICKY_W=$3 \
    --top-module fp32_mul -Mdir "$R/sim/obj_mul_$1" \
    "$R/rtl/fp32_mul.sv" "$R/tb/tb_fp32_mul.cpp" -o Vmul >/dev/null 2>&1
  TAG=$1 DESC="$4" NV=10000000 "./sim/obj_mul_$1/Vmul"
}
run_mul rne_full  0 24 "round-to-nearest-even, full 23-bit sticky (correct)"
run_mul trunc     1 24 "round-toward-zero (truncation)"
run_mul ties_away 2 24 "round-to-nearest, ties away from zero"
run_mul sticky4   0 4  "RNE, sticky OR over top 3 bits only"
run_mul sticky1   0 1  "RNE, no sticky term at all"

echo "=== Experiment 7: double rounding ==="
g++ -O2 -o sim/exp7 tb/exp7_double_rounding.cpp -lquadmath
./sim/exp7 10000000

echo
echo "All experiments complete. Logs in results/."
