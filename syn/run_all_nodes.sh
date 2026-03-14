#!/bin/bash
# ============================================================
# Run Cadence Genus synthesis for ALL 4 technology nodes
# Usage: chmod +x run_all_nodes.sh && ./run_all_nodes.sh
# ============================================================

NODES=("18nm" "45nm" "90nm" "180nm")

for NODE in "${NODES[@]}"; do
    echo "============================================"
    echo "  Synthesizing: $NODE"
    echo "============================================"

    # Patch the TECH_NODE variable and run Genus
    genus -batch \
          -execute "set TECH_NODE $NODE" \
          -f genus_syn.tcl \
          -log "../reports/${NODE}/genus_${NODE}.log"

    echo "  Done: $NODE -> reports/${NODE}/"
    echo ""
done

echo "============================================"
echo "  ALL NODES COMPLETE - Summary"
echo "============================================"
echo ""
echo "Collecting results..."
echo ""

for NODE in "${NODES[@]}"; do
    echo "--- $NODE ---"
    echo "  [TIMING]"
    grep -E "slack|critical|arrival" "../reports/${NODE}/timing_report.rpt" | head -5
    echo "  [POWER]"
    grep -E "Total|Dynamic|Leakage" "../reports/${NODE}/power_report.rpt" | head -5
    echo "  [AREA]"
    grep -E "Total|Combinational" "../reports/${NODE}/area_report.rpt" | head -5
    echo ""
done
