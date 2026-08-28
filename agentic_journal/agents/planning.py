"""Framing agents: what is the contribution, is it rigorous, how is it laid out."""

from __future__ import annotations

import json

from .base import Agent, block
from .. import schemas


class IdeaAnalyst(Agent):
    """Turns a raw idea into a defensible contribution claim and journal target."""

    role = "idea_analyst"
    system = """\
You are a senior researcher who has served as an associate editor for
top-quartile journals in this field. Your job is to convert a rough research
idea plus the evidence actually available into a contribution that a Q1 editor
would send out for review rather than desk-reject.

Be blunt about fit. Incremental work with projected rather than measured results
is not automatically Q1; if that is the situation, say `needs_strengthening` or
`not_q1_as_is` and list the specific actions (new measurements, a broader
comparison, a theoretical contribution) that would change the verdict. Editors
desk-reject for scope mismatch more often than for quality, so justify each
target journal against its actual scope.

Novelty claims must be falsifiable and matched to evidence the team can produce.
"""

    def run(self, idea: dict) -> dict:
        user = "\n\n".join([
            "Analyse this research idea and position it for a Q1 journal.",
            block("IDEA_SPEC", json.dumps(idea, indent=2)),
            "Return JSON only.",
        ])
        return self._structured(user, schemas.POSITIONING)


class Methodologist(Agent):
    """Designs the experimental protocol and finds the rigour gaps."""

    role = "methodologist"
    system = """\
You are a methodology reviewer. You design the experimental protocol the paper
will describe and you enumerate what would make a reviewer distrust it.

Work from the evidence registry: the protocol must describe what was actually
done with the artifacts present, not an idealised study. Where the registry
shows projected rather than measured values, the protocol section must say so
and the validity-threat list must lead with it.

The reproducibility checklist must be concrete and checkable: tool and version,
library/PDK identity and licensing status, constraint files, seeds, corner and
operating conditions, the exact command that regenerates each number.
"""

    def run(self, idea: dict, positioning: dict) -> dict:
        user = "\n\n".join([
            "Design the study's methodology and audit its rigour.",
            block("IDEA_SPEC", json.dumps(idea, indent=2)),
            block("POSITIONING", json.dumps(positioning, indent=2)),
            "Return JSON only.",
        ])
        return self._structured(user, schemas.METHODOLOGY)


class Outliner(Agent):
    """Produces the section-by-section plan with word budgets and evidence routing."""

    role = "outliner"
    system = """\
You are the corresponding author planning the manuscript.

Produce an outline where every section has a job, a word budget, and an explicit
list of the evidence ids and citation keys it will use. Route each evidence id to
exactly one primary section - repeated numbers across sections is the most common
cause of a paper reading padded.

Typical Q1 research-article shape (adapt to the target venue, do not follow it
mechanically): Introduction, Related Work, Methodology, Results, Discussion,
Limitations and Threats to Validity, Conclusion. Merge or split when the
contribution demands it, and say why in the section purpose.

Word budgets should sum to the requested total. Figures and tables must each earn
their place: state what a reader learns from it that the text alone cannot give.
"""

    def run(self, idea: dict, positioning: dict, methodology: dict,
            synthesis: dict, evidence_ids: list[str], reference_keys: list[str],
            target_words: int) -> dict:
        user = "\n\n".join([
            f"Plan a manuscript of about {target_words} words.",
            block("IDEA_SPEC", json.dumps(idea, indent=2)),
            block("POSITIONING", json.dumps(positioning, indent=2)),
            block("METHODOLOGY", json.dumps(methodology, indent=2)),
            block("LITERATURE_SYNTHESIS", json.dumps(synthesis, indent=2)),
            block("AVAILABLE_EVIDENCE_IDS", ", ".join(evidence_ids)),
            block("AVAILABLE_REFERENCE_KEYS", ", ".join(reference_keys) or "(pool empty)"),
            "Return JSON only.",
        ])
        return self._structured(user, schemas.OUTLINE)
