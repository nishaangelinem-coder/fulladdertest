# Build the manuscript.
#
# manuscript.tex is the source of record and uses siunitx markup.  desi.py
# expands that markup into plain LaTeX before typesetting: siunitx emits one
# unbreakable box per quantity, and in this two-column measure a quantity
# abutting an em-dash leaves TeX's line breaker with no feasible break, so the
# run does not terminate.  The expansion is mechanical and every resulting
# number is re-checked against the modelling flow by check_manuscript.py.

TEX   := manuscript.tex
PLAIN := manuscript_plain.tex
PDF   := manuscript_plain.pdf
FIGS  := $(wildcard *.png)

.PHONY: all check clean figures

all: $(PDF)

$(PLAIN): $(TEX) desi.py
	python3 desi.py $(TEX) $(PLAIN)

$(PDF): $(PLAIN) $(FIGS)
	pdflatex -interaction=nonstopmode $(PLAIN) >/dev/null
	pdflatex -interaction=nonstopmode $(PLAIN) >/dev/null
	pdflatex -interaction=nonstopmode $(PLAIN) >/dev/null
	@echo "errors:    $$(grep -acE '^!' manuscript_plain.log)"
	@echo "overfull:  $$(grep -ac Overfull manuscript_plain.log)"
	@echo "undefined: $$(grep -ac undefined manuscript_plain.log)"

# Refresh the figures from the modelling flow's output.
figures:
	cp ../results/figures/fig3_calibration.png .
	cp ../results/figures/fig4_transfer_cim.png .
	cp ../results/figures/fig5_write_scaled.png .
	cp ../results/figures/fig6_retention_cim.png .
	cp ../results/figures/fig8_variability_scaled.png .
	cp ../results/figures/fig9_cimcell.png .
	cp ../results/figures/fig11_readpoint.png .
	cp ../results/figures/fig12_macro.png .
	cp ../results/figures/fig14_inference.png .
	cp ../results/figures/fig_trap_sensitivity.png .

# Verify every quoted number against the flow's JSON output.
check:
	python3 check_manuscript.py

clean:
	rm -f $(PLAIN) *.aux *.log *.out *.toc pg-*.png p7-*.png
