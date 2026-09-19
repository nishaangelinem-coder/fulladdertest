# Manuscript

`manuscript.tex` is the source of record. `make` builds `manuscript_plain.pdf`
(11 pages, IEEE Transactions format).

```
make          # expand, typeset three passes, report errors/overfull/undefined
make check    # verify every quoted number against ../results/*.json
make figures  # refresh figures from the modelling flow's output
```

## Why there are two .tex files

`manuscript.tex` uses `siunitx` markup, which is the right way to write units.
`desi.py` expands that markup into plain LaTeX (`manuscript_plain.tex`) before
typesetting, because `siunitx` emits one unbreakable box per quantity: in this
two-column measure a quantity abutting an em-dash leaves TeX's line breaker
with no feasible break and the run does not terminate. The expansion is
mechanical — every `\SI`, `\SIrange`, `\SIlist`, `\si`, `\num` and `\numrange`
becomes ordinary LaTeX wrapped in `\ensuremath`, so it is valid in text and in
math — and `desi.py` refuses to emit a file with any siunitx macro left in it.

Edit `manuscript.tex`, never `manuscript_plain.tex`.

## Number integrity

`check_manuscript.py` re-reads the JSON written by each experiment in
`../results/` and asserts that the value printed in `manuscript.tex` matches to
the precision at which it is printed — 94 checks covering calibration, device,
macro, system and validation results. It also warns if a checked value does not
appear verbatim in the source, which catches a check that has drifted away from
the text it is supposed to guard.

```
$ make check
...
94 checks, 0 failures
```

## Relationship to the uploaded paper

This manuscript reports the results of the flow in the parent directory. It is
not a transcription of the paper that prompted this work; the findings recorded
in `../REVIEW.md` are incorporated, which is why it differs from that paper on
several substantive points — the reported stochastic floor, the conditioning of
the kinetic fit, the two-knee reduction of Eq. (11), the sign of the trap
contribution to the memory window, the analytic MAC-error identity, the
direction of the velocity-saturation argument, and the converter-reference
recalibration.
