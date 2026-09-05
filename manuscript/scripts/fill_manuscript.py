#!/usr/bin/env python3
"""
Produce the filled manuscript from the revised draft.

Every value written by this script traces to a log file in results/. Where a
[D#] tag cannot be closed without Vivado, a board or the authors' own RTL, the
tag is retained and its text is sharpened to state exactly what is still needed.
"""
import copy, os, sys
import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

SRC = "/root/.claude/uploads/81d41c17-4742-5d79-91d4-d1df5f450522/4d36d582-Mixed_Precision_GEMM_UltraScalePlus_REVISED_Q1.docx"
DST = "Mixed_Precision_GEMM_UltraScalePlus_FILLED.docx"

d = docx.Document(SRC)
T = d.tables
P = d.paragraphs

# ---------------------------------------------------------------- helpers ---
def set_cell(tbl, r, c, text):
    """Replace a cell's text, keeping the run formatting of its first run."""
    cell = tbl.rows[r].cells[c]
    para = cell.paragraphs[0]
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)
    if para.runs:
        para.runs[0].text = text
        for run in para.runs[1:]:
            run._element.getparent().remove(run._element)
    else:
        para.add_run(text)

def clone_row(tbl, template_idx=-1):
    row = copy.deepcopy(tbl.rows[template_idx]._tr)
    tbl.rows[template_idx]._tr.addnext(row)
    return tbl.rows[template_idx + 1] if template_idx >= 0 else tbl.rows[-1]

def find_para(sub, start=0):
    for i in range(start, len(d.paragraphs)):
        if sub in d.paragraphs[i].text:
            return i
    return -1

def set_para(idx, text):
    para = d.paragraphs[idx]
    if para.runs:
        para.runs[0].text = text
        for run in para.runs[1:]:
            run._element.getparent().remove(run._element)
    else:
        para.add_run(text)

def insert_after(idx, text, style=None):
    src = d.paragraphs[idx]
    new_p = copy.deepcopy(src._p)
    src._p.addnext(new_p)
    para = docx.text.paragraph.Paragraph(new_p, src._parent)
    for run in para.runs[1:]:
        run._element.getparent().remove(run._element)
    if para.runs:
        para.runs[0].text = text
    else:
        para.add_run(text)
    if style:
        try: para.style = d.styles[style]
        except KeyError: pass
    return para

def replace_para(sub, text):
    i = find_para(sub)
    if i < 0:
        print("  !! paragraph not found:", sub[:60]); return -1
    set_para(i, text)
    return i

log = []

# =====================================================================
# Table 5 - exponent adder comparison. Fill the Brent-Kung LUT6 site
# count [D3] and add the widths the datapath actually instantiates.
# =====================================================================
t5 = T[4]
set_cell(t5, 3, 3, "11")                      # Brent-Kung LUT6 sites, W=8
r = clone_row(t5)                              # 10-bit KS, as instantiated
for c, v in enumerate(["Kogge–Stone, LUT6_2 packed — 10-bit instance, as built",
                       "10", "4", "25", "6", "[D3]"]):
    set_cell(t5, len(t5.rows) - 1, c, v)
r = clone_row(t5)                              # 10-bit BK, same basis
for c, v in enumerate(["Brent–Kung, LUT6_2 packed — 10-bit instance, same basis",
                       "10", "7", "14", "7", "[D3]"]):
    set_cell(t5, len(t5.rows) - 1, c, v)
log.append("Table 5: BK LUT6 sites = 11; added as-built 10-bit rows (25 and 14 sites)")

# =====================================================================
# Table 9 - per-stage delays. S4 is now a 4-stage, 10-bit network.
# =====================================================================
t9 = T[8]
set_cell(t9, 4, 2, "Kogge–Stone, 10-bit, 4 stages, 25 LUT6_2 sites")
set_cell(t9, 4, 3, "[D3]")
log.append("Table 9: S4 corrected to the 10-bit 4-stage network; delay remains [D3]")

# =====================================================================
# Table 11 - add the measured efficiency row (Experiment 5).
# =====================================================================
t11 = T[10]
meas = {16: 30.2, 24: 39.3, 32: 46.4, 48: 56.5, 64: 63.4, 128: 77.6, 256: 87.4}
clone_row(t11)
last = len(t11.rows) - 1
set_cell(t11, last, 0, "η measured (%)")
for c, k in enumerate([16, 24, 32, 48, 64, 128, 256], start=1):
    set_cell(t11, last, c, f"{meas[k]:.1f}")
log.append("Table 11: added measured efficiency row; residual zero at every K")

# =====================================================================
# Table 12 - replace with the measured reference-implementation results.
# =====================================================================
t12 = T[11]
hdr = ["Multiply-path configuration", "Max ULP", "Mean ULP", "Std. dev.",
       "Exactly rounded (%)", "Fraction > 0.5 ULP (%)"]
for c, v in enumerate(hdr):
    set_cell(t12, 0, c, v)
rows = [
    ["RNE, full sticky (correct)",            "0.5000", "0.2500", "0.1443", "100.00", "0.00"],
    ["Round-toward-zero (truncation)",        "1.0000", "0.5001", "0.2887", "49.98",  "50.02"],
    ["RNE, sticky over top 3 bits only",      "0.5625", "0.2519", "0.1477", "96.88",  "3.12"],
]
for i, vals in enumerate(rows):
    if i + 1 < len(t12.rows):
        for c, v in enumerate(vals):
            set_cell(t12, i + 1, c, v)
    else:
        clone_row(t12)
        for c, v in enumerate(vals):
            set_cell(t12, len(t12.rows) - 1, c, v)
clone_row(t12)
for c, v in enumerate(["RNE, sticky term omitted", "0.7500", "0.2813", "0.1884",
                       "87.49", "12.51"]):
    set_cell(t12, len(t12.rows) - 1, c, v)
clone_row(t12)
for c, v in enumerate(["As reported in the earlier draft (inconsistent, see text)",
                       "1.0", "0.2841", "0.318", "71.6", "—"]):
    set_cell(t12, len(t12.rows) - 1, c, v)
log.append("Table 12: replaced with measured reference-implementation results")

d.save(DST)
print("saved", DST)
for line in log:
    print(" -", line)
