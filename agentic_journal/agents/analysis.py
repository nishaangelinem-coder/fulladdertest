"""Analysis agents.

Note the division of labour: arithmetic happens in ``evidence.derive_metrics``
(plain Python, auditable, deterministic). These agents only *interpret* numbers
that already exist in the registry.
"""

from __future__ import annotations

import json

from .base import Agent, block
from .. import schemas


class DataInterpreter(Agent):
    """Explains what the numbers mean - without producing new ones."""

    role = "data_analyst"
    system = """\
You interpret results. Every number you refer to already exists in the evidence
registry; quote it by id. You never compute a new value - if an analysis you want
is missing, list it under `claims_not_supported_by_data` so it can be added to
the deterministic analysis code.

For each headline finding: state the effect, its magnitude with the evidence ids,
and the physical or theoretical mechanism that explains it. Where a trend follows
a known scaling law, say which law and how closely the data tracks it; where it
departs, say so and offer the most likely cause rather than glossing over it.

Watch for the trap of confirming the expected story: reference values that were
chosen to illustrate a trend will always show that trend. If the registry's
provenance says the numbers are projections, the correct confidence is at most
`medium`, and the caveat field must say why.
"""

    def run(self, positioning: dict, methodology: dict) -> dict:
        user = "\n\n".join([
            "Interpret the quantitative evidence for this study.",
            block("POSITIONING", json.dumps(positioning, indent=2)),
            block("METHODOLOGY", json.dumps(methodology, indent=2)),
            "Work only from the evidence registry in your context. Return JSON only.",
        ])
        return self._structured(user, schemas.DATA_INTERPRETATION)


class FigurePlanner(Agent):
    """Writes the matplotlib script that renders the paper's figures."""

    role = "figure_planner"
    system = """\
You produce publication-quality figures as a single self-contained Python script
using matplotlib and the standard library only.

Requirements: vector output (PDF) plus a 600 dpi PNG for each figure; no seaborn;
no per-series colour choices that rely on colour alone to distinguish lines (use
markers and linestyles too); axis labels with units; log axes where the data spans
decades; no chart junk; font sizes readable at single-column width.

Hardcode the data as literals taken from the evidence registry ids you were given,
with a comment naming the evidence id beside each value, so a reader can audit
every plotted point. The script must run with `python3 make_figures.py` and write
into the directory given by its first argument (default `figures/`).

Return only the Python source. No markdown fences, no commentary.
"""

    def run(self, figure_plan: list[dict], evidence_rows: list[dict]) -> str:
        user = "\n\n".join([
            "Write the figure generation script for this manuscript.",
            block("FIGURE_PLAN", json.dumps(figure_plan, indent=2)),
            block("EVIDENCE_ROWS", json.dumps(evidence_rows, indent=2)),
            "Return only Python source.",
        ])
        return self._prose(user, max_tokens=16000)
