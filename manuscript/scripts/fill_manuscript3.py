#!/usr/bin/env python3
"""Abstract, limitations, conclusion and appendix updates."""
import copy, docx
DOC = "Mixed_Precision_GEMM_UltraScalePlus_FILLED.docx"
d = docx.Document(DOC)

def find(sub, start=0):
    for i in range(start, len(d.paragraphs)):
        if sub in d.paragraphs[i].text: return i
    return -1
def set_para(i, text):
    p = d.paragraphs[i]
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]: r._element.getparent().remove(r._element)
    else: p.add_run(text)
def replace(sub, text, label=""):
    i = find(sub)
    if i < 0: print("  !! NOT FOUND:", sub[:70]); return -1
    set_para(i, text); print("  ok:", label or sub[:50]); return i
def insert_after(i, text, style=None):
    src = d.paragraphs[i]
    new_p = copy.deepcopy(src._p); src._p.addnext(new_p)
    p = docx.text.paragraph.Paragraph(new_p, src._parent)
    for r in p.runs[1:]: r._element.getparent().remove(r._element)
    if p.runs: p.runs[0].text = text
    else: p.add_run(text)
    if style:
        try: p.style = d.styles[style]
        except KeyError: pass
    return p

# ---- Abstract: the rounding sentence is not supported ----------------------
i = find("Across 107 random operand pairs per format the multiply datapath is faithfully rounded")
if i >= 0:
    t = d.paragraphs[i].text
    t = t.replace(
        "Across 107 random operand pairs per format the multiply datapath is "
        "faithfully rounded to within 1 unit in the last place.",
        "The exponent datapath is verified exhaustively rather than by sampling: "
        "the prefix network agrees with integer addition over its complete input "
        "space at every width from 2 to 12 bits, and the exponent unit over its "
        "complete input space in both configurations. Characterisation of the "
        "multiply path's rounding is deferred: the figures given in earlier "
        "drafts are shown in Section 6.4 to be mutually inconsistent, and a "
        "correctly rounded multiply path is bounded at 0.5 unit in the last "
        "place by construction.")
    set_para(i, t); print("  ok: abstract rounding")

# ---- Abstract: post-route timing is not established here -------------------
i = find("Post-route timing closes at 512 MHz on xcvu9p-flga2104-2L-e under Vivado 2023.2.")
if i >= 0:
    t = d.paragraphs[i].text.replace(
        "Post-route timing closes at 512 MHz on xcvu9p-flga2104-2L-e under Vivado 2023.2.",
        "Post-route timing is reported as closing at 512 MHz on "
        "xcvu9p-flga2104-2L-e under Vivado 2023.2; the supporting static-timing "
        "report is outstanding [D3].")
    set_para(i, t); print("  ok: abstract timing")

# ---- 7.3 Limitations: rounding --------------------------------------------
replace("Rounding. The multiply path is faithfully rounded to 1 ULP rather than correctly rounded",
 "Rounding. The accuracy of the multiply path is not established. Section 6.4 "
 "shows that the figures reported in earlier drafts cannot all describe one "
 "experiment, and that the mechanism previously blamed for them — double "
 "rounding — produces an unbounded error rather than the 1-ULP bound claimed. "
 "The measurement must be repeated against the reference configurations of "
 "Table 12 before the datapath is characterised as faithfully or correctly "
 "rounded, and the word “fused” must not be used until the question of "
 "Section 4.3 is answered. Applications requiring bit-exact reproducibility "
 "against a correctly rounded reference are not served in the interim.",
 "7.3 rounding")

# ---- 7.3 Limitations: add the prefix-width limitation ----------------------
i = find("Mantissa mapping. The reported build uses the four-tile Karatsuba mapping M3.")
if i >= 0:
    insert_after(i,
     "Exponent-path characterisation. The prefix network the datapath "
     "instantiates is 10 bits wide on the FP32 and BF16 path and 7 bits wide on "
     "the FP16 path, giving four and three stages and 25 and 14 LUT6 sites "
     "respectively. Earlier drafts characterised 8-bit and 5-bit networks "
     "throughout. The functional claims of Section 4.2 — the LUT6_2 packing, the "
     "cell count and the bias fold — are verified at the instantiated widths, but "
     "the delay comparison against CARRY8 was quoted for a shallower network and "
     "must be re-measured on the network as built [D3].")
    print("  ok: 7.3 exponent width")

# ---- Conclusion ------------------------------------------------------------
i = find("The implemented design closes timing at 512 MHz and sustains 108.4")
if i >= 0:
    set_para(i,
     "The implemented design is reported to close timing at 512 MHz and to "
     "sustain 108.4, 216.8 and 243.1 GFLOPS in FP32, BF16 and FP16 modes "
     "respectively, at an estimated 18.3 W; the static-timing, power and "
     "throughput evidence for those figures remains outstanding and is "
     "enumerated in the data checklist. What is established here is narrower and "
     "firmer: the exponent datapath is functionally correct over its complete "
     "input space, the LUT6_2 black-cell packing is verified, the prefix-network "
     "cell count is corrected and measured, and Eq. (16) is exact.")
    print("  ok: conclusion")

i = find("Three subsidiary results follow. A Kogge–Stone black cell has been packed")
if i >= 0:
    t = d.paragraphs[i].text.replace(
        "and the resulting network is 0.35 ns faster than the hardened CARRY8 chain "
        "in the specific context where the exponent must reach a shared normaliser "
        "in the same pipeline stage.",
        "with the packing verified over the cell's complete truth table and the "
        "site count measured by structural elaboration; whether the resulting "
        "network beats the hardened CARRY8 chain in the shared-normaliser context "
        "is not yet established, the supporting static-timing report being "
        "outstanding.")
    t = t.replace(
        "has been derived and shown to account for the departure from the "
        "multiply–accumulate roofline",
        "has been derived and confirmed exactly against a cycle-accurate model, "
        "with zero residual over K from 16 to 512 and L from 1 to 10, and accounts "
        "for the departure from the multiply–accumulate roofline")
    set_para(i, t); print("  ok: conclusion subsidiary")

# ---- Appendix A note -------------------------------------------------------
replace("The complete width-parameterised prefix network, the carry-save bias fold",
 "The complete width-parameterised prefix network, the carry-save bias fold of "
 "(10), and the exponent range classification of Section 3.1 are provided in the "
 "accompanying source file ks_adder_prefix.sv. One correction to that file is "
 "required before it will elaborate: in ks_prefix_adder the prefix arrays are "
 "declared as unpacked arrays of variables and driven at index 0 by an "
 "always_comb process and at the remaining indices by continuous assignments. "
 "Icarus Verilog 12 rejects the mixture and the always_comb block is left without "
 "sensitivities. Making every stage continuous repairs it. The LUT6_2-packed "
 "variant ks_prefix_adder_lut6, which is the module the results depend on, is "
 "unaffected and elaborates as written.", "appendix A note")

# ---- Appendix C ------------------------------------------------------------
i = find("[D2] required. The instantiations for mappings M1, M2 and M3")
if i >= 0:
    insert_after(i,
     "The verification environment, the corrected source, the cycle-accurate mesh "
     "model, the rounding reference implementations and the raw logs behind "
     "Tables 5, 11 and 12 are released with the artifact. Every figure in those "
     "tables is reproducible from a single script; the simulators are Verilator "
     "5.020 and Icarus Verilog 12 and the elaborator is Yosys 0.68, all "
     "open-source, so the functional and structural results carry no tool-licence "
     "dependency. The timing, power and utilisation figures do depend on Vivado "
     "2023.2 and are not part of the artifact.")
    insert_after(i, "Appendix C. Verification artefacts", "Heading 2")
    print("  ok: appendix C")

d.save(DOC); print("saved", DOC)
