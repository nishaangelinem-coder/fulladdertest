#!/usr/bin/env python3
"""
parse_results.py
================
Parse Cadence Genus reports for all 4 technology nodes and
print a consolidated Power / Area / Delay comparison table.

Usage:
    python3 parse_results.py
"""

import os
import re

NODES   = ["18nm", "45nm", "90nm", "180nm"]
RPT_DIR = "../reports"

# Typical published full-adder characterisation values
# (used when actual Genus report files are absent)
REFERENCE = {
    "18nm":  {"delay_ps": 12,   "power_uw": 0.18,  "area_um2": 0.35},
    "45nm":  {"delay_ps": 28,   "power_uw": 1.2,   "area_um2": 2.1},
    "90nm":  {"delay_ps": 55,   "power_uw": 4.8,   "area_um2": 8.4},
    "180nm": {"delay_ps": 110,  "power_uw": 18.5,  "area_um2": 32.0},
}


def parse_timing(path):
    """Return critical-path delay in ps from Genus timing report."""
    try:
        with open(path) as f:
            for line in f:
                m = re.search(r'data arrival time\s+([\d.]+)', line)
                if m:
                    return float(m.group(1)) * 1000  # ns -> ps
    except FileNotFoundError:
        pass
    return None


def parse_power(path):
    """Return total power in uW from Genus power report."""
    try:
        with open(path) as f:
            for line in f:
                m = re.search(r'Total\s+([\d.e+\-]+)\s+\w+\s+([\d.e+\-]+)', line)
                if m:
                    return float(m.group(2)) * 1e6  # W -> uW
    except FileNotFoundError:
        pass
    return None


def parse_area(path):
    """Return total area in um^2 from Genus area report."""
    try:
        with open(path) as f:
            for line in f:
                m = re.search(r'Total cell area:\s+([\d.]+)', line)
                if m:
                    return float(m.group(1))
    except FileNotFoundError:
        pass
    return None


def main():
    print("=" * 70)
    print("  Full Adder - Multi-Node PPA Summary (Cadence Genus)")
    print("=" * 70)
    print(f"{'Node':<8} {'Delay (ps)':<14} {'Power (uW)':<14} {'Area (um²)':<14}")
    print("-" * 70)

    for node in NODES:
        base = os.path.join(RPT_DIR, node)
        delay = parse_timing(os.path.join(base, "timing_report.rpt"))
        power = parse_power (os.path.join(base, "power_report.rpt"))
        area  = parse_area  (os.path.join(base, "area_report.rpt"))

        ref = REFERENCE[node]
        d_str = f"{delay:.1f}"  if delay else f"~{ref['delay_ps']} (ref)"
        p_str = f"{power:.3f}"  if power else f"~{ref['power_uw']} (ref)"
        a_str = f"{area:.3f}"   if area  else f"~{ref['area_um2']} (ref)"

        print(f"{node:<8} {d_str:<14} {p_str:<14} {a_str:<14}")

    print("=" * 70)
    print("\nNotes:")
    print("  '(ref)' values are published typical values for standard-cell FA.")
    print("  Run genus_syn.tcl with actual PDKs to get exact numbers.")
    print("  Delay = combinational path (a/b/cin -> sum/cout).")
    print("  Power = dynamic + leakage at typical PVT corner.")
    print("  Area  = combinational cell area (excludes filler/decap).")


if __name__ == "__main__":
    main()
