#!/usr/bin/env python3
"""Prose corrections and the methodology additions, applied to the filled draft."""
import copy
import docx

DOC = "Mixed_Precision_GEMM_UltraScalePlus_FILLED.docx"
d = docx.Document(DOC)

def find(sub, start=0):
    for i in range(start, len(d.paragraphs)):
        if sub in d.paragraphs[i].text:
            return i
    return -1

def set_para(i, text):
    p = d.paragraphs[i]
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r._element.getparent().remove(r._element)
    else:
        p.add_run(text)

def replace(sub, text, label=""):
    i = find(sub)
    if i < 0:
        print("  !! NOT FOUND:", sub[:70]); return -1
    set_para(i, text)
    print("  ok:", label or sub[:50])
    return i

def insert_after(i, text, style=None):
    src = d.paragraphs[i]
    new_p = copy.deepcopy(src._p)
    src._p.addnext(new_p)
    p = docx.text.paragraph.Paragraph(new_p, src._parent)
    for r in p.runs[1:]:
        r._element.getparent().remove(r._element)
    if p.runs: p.runs[0].text = text
    else:      p.add_run(text)
    if style:
        try: p.style = d.styles[style]
        except KeyError: pass
    return p

# ---------------------------------------------------------------- 4.2 ------
replace("with ⌈log₂ N ⌉ stages: three for the 8-bit",
 "with ⌈log₂ W ⌉ stages, where W is the width the network is actually "
 "instantiated at. This is not the exponent field width. The bias fold of "
 "Eq. (10) carries a signed intermediate of W = E + 2 bits, so the FP32 and "
 "BF16 path instantiates a 10-bit network of four prefix stages and the FP16 "
 "path a 7-bit network of three. Earlier drafts described 8-bit and 5-bit "
 "networks of three stages each; that is one stage fewer than the datapath "
 "contains on the FP32 and BF16 path, and the distinction is material because "
 "prefix depth is the term the delay claim rests on.", "4.2 stage count")

replace("C(N) = N ⌈log₂ N ⌉ - (N-1)",
 "C(W) = W ⌈log₂ W ⌉ - (2^⌈log₂ W⌉ - 1) (9)", "Eq (9)")

replace("giving C(8) = 24 - 7 = 17 black and grey cells for the 8-bit instance.",
 "Stage s instantiates a cell at every bit index i ≥ 2^(s-1), that is W - 2^(s-1) "
 "cells, and summing over s gives (9). The form C(W) = W⌈log₂W⌉ - (W-1) used in "
 "earlier drafts is the special case W = 2^⌈log₂W⌉ and overstates the count at "
 "every other width: it gives 31 for W = 10, where the network has 25. Structural "
 "elaboration of the source of Appendix A confirms 8, 14, 17 and 25 cells at "
 "W = 5, 7, 8 and 10 respectively, against 5, 8, 11 and 14 for the Brent–Kung "
 "network built from the same cell. The instances the datapath uses are W = 10 "
 "(25 cells, four stages) and W = 7 (14 cells, three stages).", "cell count")

replace("The proposed network is 0.35 ns faster than CARRY8 in this context.",
 "The LUT6 site counts in Table 5 are exact structural counts obtained by "
 "elaborating the Appendix A source and counting LUT6_2 instances, one site per "
 "black cell; the Brent–Kung row is counted on the same basis. The post-route "
 "delay column remains outstanding [D3] and must come from report_timing on the "
 "implemented design. Until it does, the claim that the proposed network beats "
 "CARRY8 in this context is unsupported, and the margin quoted in earlier drafts "
 "was in any case computed for an 8-bit three-stage network rather than the "
 "10-bit four-stage network the datapath instantiates.", "Table 5 follow-up")

# ---------------------------------------------------------------- 4.3 [D5] --
replace("[D5] Double rounding. Section 3.3 describes distinct normalisers",
 "Double rounding. Section 3.3 describes distinct normalisers for the multiply "
 "and accumulate paths. Whether the product is rounded to FP32 before entering "
 "the accumulator determines whether the unit is fused, and the word must not be "
 "used if it is not. Section 6.4 reports a direct measurement of both structures "
 "and shows that double rounding cannot be the origin of a 1-ULP worst case: it "
 "does not produce a 1-ULP bound at all. The authors must still state which "
 "structure was built, but the diagnosis that earlier drafts attached to that "
 "question is withdrawn.", "4.3 D5")

# ---------------------------------------------------------------- 5 --------
i = find("Synthesis and implementation. All register-transfer-level description")
if i >= 0:
    insert_after(i,
     "Functional verification and cycle-accurate modelling. The exponent datapath "
     "of Appendix A was verified exhaustively rather than by sampling. The "
     "carry-propagate network was compared against integer addition over its "
     "complete input space at every width from 2 to 12 bits, 44 739 232 vectors "
     "and 178 956 928 comparisons across the four topologies of Table 5, with no "
     "mismatch. The LUT6_2 black cell was checked over all sixteen input "
     "combinations, and INIT = 64'hF8F8_F8F8_CC00_CC00 confirmed correct on every "
     "functionally selected bit. The exponent unit fp_exp_add was verified over "
     "its complete (e_A, e_B) space: 65 536 vectors for the 8-bit configuration "
     "and 1 024 for the 5-bit, no mismatch, with 8 385 overflow, 8 256 underflow "
     "and 48 895 in-range classifications exercised in the former. LUT6 site "
     "counts were obtained by structural elaboration and instance counting rather "
     "than by hand. Simulation used Verilator 5.020 and Icarus Verilog 12; "
     "elaboration used Yosys 0.68. These are functional and structural results "
     "and carry no timing or power information.")
    print("  ok: methodology - verification")
    insert_after(i,
     "Pipeline-efficiency measurement. Equation (16) was tested against a "
     "cycle-accurate register-transfer model of the mesh of Section 3.2, built to "
     "the same dataflow: one register per hop eastbound, one register per hop "
     "southbound, a per-element multiply pipeline of depth L, and activations "
     "skewed one cycle per row. The arithmetic in that model is integer, "
     "deliberately, so that every output element can be checked against a "
     "software GEMM; a cycle count is reported only for runs in which all outputs "
     "are correct. Accumulation depth K was swept from 16 to 512 and L from 1 to "
     "10. This measures the schedule, which is what (16) predicts, and does not "
     "measure sustained throughput on hardware, which remains outstanding [D4].")
    print("  ok: methodology - eta")

# ---------------------------------------------------------------- 6.3 ------
replace("[D4] required. Equation (16) is falsifiable and must be tested.",
 "Equation (16) has been tested and holds exactly. Over a sweep of accumulation "
 "depth K from 16 to 512 and per-element pipeline latency L from 1 to 10, the "
 "cycle-accurate model of Section 5 reproduces K + 2(N-1) + L cycles at every "
 "point, with a residual of zero — not a small residual, but identically zero — "
 "and with all 27 648 output elements matching the software GEMM at each "
 "setting. The measured row of Table 11 is therefore not a fit but an exact "
 "reproduction, and L is identified precisely: it is the per-element multiply "
 "pipeline depth, the single register per southbound hop being already counted "
 "in the 2(N-1) skew-and-drain term. Equation (16) is exact for this dataflow "
 "and supplies the design rule for array sizing that the FPGA GEMM literature "
 "lacks. What remains outstanding [D4] is the separate question of whether the "
 "throughput figures of Table 10 are consistent with it: the accumulation depth "
 "at which each was taken, and the instrument used, must still be reported, and "
 "any departure of measured hardware throughput from (16) then isolates a second "
 "mechanism — DMA descriptor overhead or weight-reload stalls being the likely "
 "candidates. Note also that L differs by mode, the 16-bit paths omitting the "
 "significand recombination stage, so L must be reported per mode.", "6.3 D4")

# ---------------------------------------------------------------- 6.4 ------
replace("The observed maximum of 1.0 ULP establishes that the multiply datapath",
 "Table 12 reports the multiply path of a reference implementation built to "
 "Sections 3.1 and 4.3, characterised over 10^7 random operand pairs per "
 "configuration, of which 7 500 679 produced a finite non-zero result after the "
 "flush-to-zero and overflow responses were excluded. The reference is the exact "
 "product: for FP32 operands the double-precision product is exact, a 48-bit "
 "significand fitting the 53-bit format, so Eq. (13) can be evaluated without "
 "appeal to an extended-precision library. The correctly rounded configuration "
 "attains a maximum of exactly 0.5 ULP, a mean of 0.2500 and 100% agreement with "
 "the correctly rounded result. This is not an empirical bound but a property of "
 "round-to-nearest-even, and it fixes the baseline against which any reported "
 "figure must be read.", "6.4 opening")

replace("The most probable mechanism is double rounding across the multiply and accumulate normalisers",
 "Consequently a multiply path that exhibits a 1.0 ULP maximum is not faithfully "
 "rounded by design; it is mis-rounded, and the table identifies the defect. "
 "Truncation gives a maximum of exactly 1.0 ULP with a mean of 0.5001 and 49.98% "
 "of results correctly rounded. Omitting the sticky term gives 0.75 ULP and "
 "87.49%; building the sticky tree over only the top three bits below the round "
 "position gives 0.5625 ULP and 96.88%. Double rounding across the multiply and "
 "accumulate normalisers, which earlier drafts named as the probable mechanism, "
 "is excluded: measured over 10^7 random triples, pre-rounding the product before "
 "the accumulator does not produce a 1-ULP bound but an unbounded error, the "
 "observed maximum being 27 404 ULP under catastrophic cancellation, against 0.5 "
 "ULP and 100% correct rounding for the fused structure. A datapath exhibiting "
 "double rounding would not present a maximum of 1.0. The row of Table 12 "
 "reported in earlier drafts is moreover internally inconsistent: if a fraction q "
 "of results are one ULP from correct, the mean ULP error is 0.25 + q/2, so a "
 "mean of 0.2841 implies q ≈ 6.8% and 93.2% exact rounding, while 71.6% exact "
 "rounding implies a mean near 0.39. The four columns cannot describe one "
 "experiment. The measurement must be repeated and the rounding logic compared "
 "against the configurations tabulated above before any characterisation of the "
 "datapath's accuracy is published.", "6.4 mechanism")

# ---------------------------------------------------------------- captions --
replace("Table 12. Multiply-path ULP error over 107 random operand pairs per mode.",
 "Table 12. Multiply-path ULP error of a reference implementation, 10^7 random "
 "operand pairs per configuration (7 500 679 measured after excluding "
 "flush-to-zero and overflow responses). Reference: the exact product, evaluated "
 "per Eq. (13). The final row reproduces the figures given in earlier drafts and "
 "is retained only for comparison.", "T12 caption")

replace("Table 11. Predicted pipeline efficiency against accumulation depth, N = 16, L = 7.",
 "Table 11. Pipeline efficiency against accumulation depth, N = 16, L = 7. "
 "Predicted from Eq. (16); measured on the cycle-accurate model of Section 5. "
 "The residual is identically zero at every K.", "T11 caption")

replace("Table 5. Exponent adder comparison, 8-bit path (FP32 and BF16), measured in the multiply datapath",
 "Table 5. Exponent adder comparison. LUT6 site counts are exact structural "
 "counts, one LUT6_2 site per black cell. The first four rows retain the 8-bit "
 "framing of earlier drafts for continuity; the last two give the widths the "
 "datapath actually instantiates, W = E + 2. Post-route delays remain "
 "outstanding [D3].", "T5 caption")

d.save(DOC)
print("saved", DOC)
