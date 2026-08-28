"""Literature agents: query design, synthesis, and claim-to-citation binding."""

from __future__ import annotations

import json

from .base import Agent, block
from .. import schemas


class LiteratureScout(Agent):
    """Designs the search and then synthesises whatever the search returned."""

    role = "literature_scout"
    system = """\
You run the literature review. You do not have a search tool: you write the
queries, the system executes them against OpenAlex, and you then work only with
what came back.

Query design: 8-14 queries covering foundational work, current state of the art,
methodology precedents, competing approaches, and benchmark/comparison sources.
Use the terminology the field actually indexes under, vary phrasing so the
queries do not all return the same cluster, and keep each query under 12 words.

Synthesis: group the pool into themes, name the gap this work fills in one
sentence a reviewer could quote, and be honest when the pool does not support a
claimed gap. Every theme must list the reference keys it draws on.
"""

    def plan(self, idea: dict, positioning: dict) -> dict:
        user = "\n\n".join([
            "Design the literature search for this study.",
            block("IDEA_SPEC", json.dumps(idea, indent=2)),
            block("POSITIONING", json.dumps(positioning, indent=2)),
            "Return JSON only.",
        ])
        return self._structured(user, schemas.SEARCH_PLAN)

    def synthesise(self, positioning: dict, catalogue: str, warnings: list[str]) -> dict:
        user = "\n\n".join([
            "Synthesise the retrieved literature into themes and a gap statement.",
            block("POSITIONING", json.dumps(positioning, indent=2)),
            block("RETRIEVAL_WARNINGS", "\n".join(warnings) or "none"),
            block("REFERENCE_POOL", catalogue),
            "Use only keys present in the pool. Return JSON only.",
        ])
        return self._structured(user, schemas.LIT_SYNTHESIS)


class CitationBinder(Agent):
    """Checks that every claim needing support has it, and that support is real."""

    role = "citation_binder"
    system = """\
You bind claims to citations. For each drafted section you identify statements
that require external support (prior results, standard methods, physical laws as
applied in this field, competing approaches) and attach the reference keys that
actually support them.

Reject weak bindings. A reference whose title and abstract do not plausibly
cover the claim is not support; list the claim under `claims_without_support`
instead. Also report pool entries that ended up unused so the bibliography can be
trimmed - a bibliography padded with uncited work is a reviewer red flag.
"""

    def run(self, sections: dict[str, str], catalogue: str) -> dict:
        joined = "\n\n".join(f"### section_id={sid}\n{text}" for sid, text in sections.items())
        user = "\n\n".join([
            "Bind the claims in this draft to the reference pool.",
            block("REFERENCE_POOL", catalogue),
            block("DRAFT", joined),
            "Return JSON only.",
        ])
        return self._structured(user, schemas.CITATION_BINDING)
