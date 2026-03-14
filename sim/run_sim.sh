#!/bin/bash
# ============================================================
# Cadence Xcelium - Shell run script
# ============================================================

echo "=== Running Full Adder Simulation with Cadence Xcelium ==="

xrun \
    -sv \
    ../rtl/full_adder.sv \
    ../tb/tb_full_adder.sv \
    -top tb_full_adder \
    -access +rwc \
    -timescale 1ns/1ps \
    -log xrun_fulladder.log \
    -clean

echo "=== Simulation Complete. Check xrun_fulladder.log ==="
