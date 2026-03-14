# ============================================================
# Cadence Xcelium Simulation Script (TCL)
# Tool : Cadence Xcelium (xrun / xmsim)
# Usage: xrun -input run_sim.tcl
# ============================================================

# Compile RTL and Testbench
xrun \
    -sv \
    ../rtl/full_adder.sv \
    ../tb/tb_full_adder.sv \
    -top tb_full_adder \
    -access +rwc \
    -define CADENCE \
    -timescale 1ns/1ps \
    -log xrun.log \
    -clean

# Optional: open SimVision for waveforms
# simvision -input waves.sv &amp;
