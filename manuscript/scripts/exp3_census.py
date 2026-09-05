#!/usr/bin/env python3
"""
Experiment 3 - LUT-site census of the exponent-path adders.

Flow A (explicit packing): elaborate the RTL that instantiates ks_black_cell,
  keep LUT6_2 as a blackbox, flatten, and count LUT6_2 instances. One instance
  is one LUT6 site, which is the basis the manuscript's Table 5 requires.

Flow B (naive mapping): synthesise the *behavioural* description of the same
  network with Yosys synth_xilinx -family xcup and count the LUTs the tool
  produces without the explicit LUT6_2 packing. The ratio of B to A is the
  quantity claimed, but never measured, in Section 4.2.
"""
import re, subprocess, sys, json, os

YS = "yowasp-yosys"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

def run_yosys(script):
    p = subprocess.run([YS, "-p", script], capture_output=True, text=True)
    return p.stdout + p.stderr

def parse_stat(out, top):
    """Return {cell_type: count} for the '=== <top> ===' block of `stat`."""
    cells, in_block = {}, False
    skip = {"wires", "wire", "bits", "public", "ports", "port", "cells",
            "submodules", "processes", "memories"}
    for line in out.splitlines():
        m = re.match(r"===\s+(\S+)\s+===", line.strip())
        if m:
            in_block = (m.group(1).lstrip("\\") == top)
            continue
        if not in_block:
            continue
        if line.startswith("End of script") or line.startswith("   Estimated"):
            in_block = False
            continue
        m = re.match(r"\s+(\d+)\s+(\S+)\s*$", line)
        if m:
            name, cnt = m.group(2), int(m.group(1))
            low = name.lower()
            if low in skip or " " in name:
                continue
            if name.startswith("$scopeinfo"):
                continue
            cells[name.lstrip("\\")] = cnt
    return cells

def flow_a(top, w):
    s = (f"read_verilog -sv rtl/lut6_2_blackbox.sv; "
         f"read_verilog -sv rtl/ks_black_cell.sv; "
         f"read_verilog -sv rtl/ks_adder_prefix_fixed.sv; "
         f"hierarchy -top {top} -chparam W {w}; "
         f"proc; setattr -mod -unset keep_hierarchy; flatten; opt_clean; stat")
    return parse_stat(run_yosys(s), top)

def flow_b(top, w, extra=""):
    s = (f"read_verilog -sv rtl/behavioural_adders.sv; "
         f"hierarchy -top {top} -chparam W {w}; "
         f"proc; synth_xilinx -family xcup -flatten -noclkbuf -noiopad {extra}; "
         f"stat")
    return parse_stat(run_yosys(s), top)

def lut_sites(cells):
    """Count LUT sites. A LUT6_2 occupies one site; LUT1..LUT6 one site each."""
    n = 0
    for k, v in cells.items():
        if re.fullmatch(r"LUT[1-6]", k) or k == "LUT6_2":
            n += v
    return n

def carry_cells(cells):
    return sum(v for k, v in cells.items() if k.startswith("CARRY"))

WIDTHS = [5, 7, 8, 10]
rows = []

for w in WIDTHS:
    stages = max(1, (w - 1).bit_length())
    # theoretical realised count for Kogge-Stone as generated
    ks_realised = w * stages - ((1 << stages) - 1)
    ks_eq9      = w * stages - (w - 1)          # manuscript Eq. (9)

    a_ks = flow_a("ks_prefix_adder_lut6", w)
    a_bk = flow_a("bk_prefix_adder_lut6", w)
    b_ks = flow_b("ks_prefix_adder", w)
    b_bk = flow_b("bk_prefix_adder", w)
    b_rc = flow_b("rca_adder", w)

    rows.append(dict(
        W=w, stages=stages,
        ks_eq9=ks_eq9, ks_realised_formula=ks_realised,
        ks_lut6_2_instances=a_ks.get("LUT6_2", 0),
        bk_lut6_2_instances=a_bk.get("LUT6_2", 0),
        ks_naive_lut_sites=lut_sites(b_ks),
        bk_naive_lut_sites=lut_sites(b_bk),
        rca_naive_lut_sites=lut_sites(b_rc),
        rca_carry_cells=carry_cells(b_rc),
        ks_naive_breakdown={k: v for k, v in b_ks.items() if k.startswith("LUT")},
    ))

os.makedirs("results", exist_ok=True)
with open("results/exp3_cell_census.json", "w") as f:
    json.dump(rows, f, indent=2)

hdr = ("W  S  Eq9  realised  KS_LUT6_2  BK_LUT6_2  KS_naive  BK_naive  RCA_naive  RCA_carry")
print(hdr)
lines = [ "# Experiment 3 - LUT-site census",
          "# Flow A: explicit ks_black_cell -> LUT6_2 instances (one LUT6 site each)",
          "# Flow B: behavioural RTL -> Yosys 0.68 synth_xilinx -family xcup",
          hdr ]
for r in rows:
    line = (f"{r['W']:<2} {r['stages']:<2} {r['ks_eq9']:<4} {r['ks_realised_formula']:<8} "
            f"{r['ks_lut6_2_instances']:<10} {r['bk_lut6_2_instances']:<10} "
            f"{r['ks_naive_lut_sites']:<9} {r['bk_naive_lut_sites']:<9} "
            f"{r['rca_naive_lut_sites']:<10} {r['rca_carry_cells']}")
    print(line); lines.append(line)
with open("results/exp3_cell_census.log","w") as f:
    f.write("\n".join(lines) + "\n")
