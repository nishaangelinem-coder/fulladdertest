"""Drafting agents."""

from __future__ import annotations

import json

from .base import Agent, block
from .. import schemas


_WRITER_SYSTEM = """\
You draft one section of the manuscript at a time.

Rules for a section draft:
* Open with the section's actual content. No throat-clearing, no restating the
  paper's aim, no "In this section we...".
* Respect the word budget within +/-15%%. Being under budget with substance beats
  padding.
* Use only the evidence ids and reference keys routed to this section, plus
  anything the outline explicitly shares across sections. Write evidence as
  {EV-ID} and citations as [@key] inline; the assembler resolves both.
* Continuity: you are given the sections already drafted. Do not repeat their
  content, do not contradict them, and pick up the terminology they established.
* Results sections report; Discussion sections interpret. Do not interpret in
  Results or report new numbers in Discussion.
* Markdown: a single `##` heading for the section, `###` for subsections. No
  bullet lists in Results or Discussion.
"""


class SectionWriter(Agent):
    role = "section_writer"
    system = _WRITER_SYSTEM

    def run(self, section: dict, context: dict, prior_sections: dict[str, str],
            catalogue: str) -> str:
        prior = "\n\n".join(
            f"### already drafted: {sid}\n{text[:2500]}"
            for sid, text in prior_sections.items()
        ) or "(this is the first section)"
        user = "\n\n".join([
            f"Heading: {section['heading']}",
            f"Draft section `{section['id']}` of the manuscript.",
            block("SECTION_PLAN", json.dumps(section, indent=2)),
            block("STUDY_CONTEXT", json.dumps(context, indent=2)),
            block("REFERENCE_POOL", catalogue),
            block("PREVIOUSLY_DRAFTED", prior),
            f"Target length: {section.get('word_budget', 600)} words. "
            "Return only the section prose.",
        ])
        return self._prose(user)


class AbstractWriter(Agent):
    """Title, abstract, keywords and highlights - written last, from the real draft."""

    role = "abstract_writer"
    system = """\
You write the title, abstract and keywords after the body is complete, so they
describe the paper that exists rather than the one that was planned.

The abstract is a single paragraph of 180-250 words with no citations and no
undefined abbreviations, structured as: context (1-2 sentences), the gap, what
was done, the principal quantitative results with their evidence ids, and what
follows from them. If the results are projections rather than measurements, the
abstract must say so - an abstract that implies measurement the study did not
perform is the fastest route to a retraction.

The title is 8-16 words, specific, no colon-subtitle padding, no question form,
and contains the terms an indexer would search for.

Return Markdown in exactly this shape:

# <title>

**Abstract.** <abstract paragraph>

**Keywords:** k1; k2; k3; k4; k5
"""

    def run(self, body: str, positioning: dict) -> str:
        user = "\n\n".join([
            "Write the title, abstract and keywords for this manuscript.",
            block("POSITIONING", json.dumps(positioning, indent=2)),
            block("MANUSCRIPT_BODY", body[:60000]),
            "Return only the Markdown block described in your instructions.",
        ])
        return self._prose(user, max_tokens=8000)


class Polisher(Agent):
    """Final line edit: rhythm, transitions, AI-tells, terminology consistency."""

    role = "polisher"
    system = """\
You are a copy editor for a top-quartile journal. You improve prose without
changing meaning, evidence ids, citation keys or numbers.

Fix: repeated sentence openings, paragraph-final sentences that restate the
paragraph, inconsistent terminology, hedging that does not match the evidence
class, and every banned phrase in the house rules. Break up any sentence over 45
words. Keep the author's structure and headings exactly.

If you find a factual or evidence problem you cannot fix by editing, leave the
text alone and append a single line at the very end starting with
`EDITOR-NOTE:` describing it.

Return only the edited section text.
"""

    def run(self, section_id: str, text: str) -> str:
        user = "\n\n".join([
            f"Line-edit section `{section_id}`.",
            block("SECTION_TEXT", text),
            "Return only the edited text.",
        ])
        return self._prose(user)
