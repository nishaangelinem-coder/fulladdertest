"""JSON schemas for structured agent outputs.

These are passed to the Messages API as ``output_config.format`` so the model is
constrained to emit valid JSON. Plain dicts are used instead of Pydantic models
to keep the package importable with no third-party dependencies (the offline
pipeline must run in a bare interpreter).

Every schema sets ``additionalProperties: false`` and lists every property in
``required`` - that is what the strict JSON-schema mode expects.
"""

from __future__ import annotations

from typing import Any


def _obj(properties: dict[str, Any], required: list[str] | None = None) -> dict:
    return {
        "type": "object",
        "properties": properties,
        "required": required if required is not None else list(properties),
        "additionalProperties": False,
    }


def _arr(items: dict, **kw) -> dict:
    return {"type": "array", "items": items, **kw}


STR = {"type": "string"}
NUM = {"type": "number"}
INT = {"type": "integer"}
BOOL = {"type": "boolean"}
STRS = _arr(STR)


# --------------------------------------------------------------------- idea
POSITIONING = _obj({
    "working_title": STR,
    "one_sentence_contribution": STR,
    "research_questions": STRS,
    "claimed_novelty": _arr(_obj({
        "claim": STR,
        "why_novel": STR,
        "evidence_needed": STR,
        "risk_if_unsupported": STR,
    })),
    "q1_fit_assessment": _obj({
        "verdict": {"type": "string", "enum": ["ready", "needs_strengthening", "not_q1_as_is"]},
        "reasoning": STR,
        "strengthening_actions": STRS,
    }),
    "scope_boundaries": _obj({"in_scope": STRS, "out_of_scope": STRS}),
    "target_journals": _arr(_obj({
        "name": STR,
        "publisher": STR,
        "why_fit": STR,
        "typical_scope_note": STR,
    })),
    "keywords": STRS,
})

# -------------------------------------------------------------- methodology
METHODOLOGY = _obj({
    "study_design": STR,
    "experimental_protocol": _arr(_obj({
        "step": STR,
        "tooling": STR,
        "parameters": STR,
        "output_artifact": STR,
    })),
    "variables": _obj({
        "independent": STRS,
        "dependent": STRS,
        "controlled": STRS,
    }),
    "validity_threats": _arr(_obj({
        "threat": STR,
        "type": {"type": "string", "enum": ["internal", "external", "construct", "conclusion"]},
        "mitigation": STR,
        "residual_risk": STR,
    })),
    "reproducibility_checklist": _arr(_obj({
        "item": STR,
        "status": {"type": "string", "enum": ["satisfied", "partial", "missing"]},
        "action": STR,
    })),
    "statistical_treatment": STR,
    "rigor_gaps_blocking_q1": STRS,
})

# --------------------------------------------------------------- literature
SEARCH_PLAN = _obj({
    "queries": _arr(_obj({
        "query": STR,
        "purpose": STR,
        "facet": {"type": "string", "enum": [
            "foundational", "state_of_the_art", "methodology", "competing_approach",
            "application", "benchmark_or_dataset",
        ]},
    })),
    "inclusion_criteria": STRS,
    "exclusion_criteria": STRS,
})

LIT_SYNTHESIS = _obj({
    "themes": _arr(_obj({
        "theme": STR,
        "summary": STR,
        "reference_keys": STRS,
        "what_remains_open": STR,
    })),
    "research_gap_statement": STR,
    "how_this_work_addresses_gap": STR,
    "must_cite_keys": STRS,
    "comparison_table_rows": _arr(_obj({
        "reference_key": STR,
        "approach": STR,
        "technology_or_setting": STR,
        "reported_result": STR,
        "limitation": STR,
    })),
})

# ------------------------------------------------------------------ outline
OUTLINE = _obj({
    "title": STR,
    "sections": _arr(_obj({
        "id": STR,
        "heading": STR,
        "purpose": STR,
        "word_budget": INT,
        "must_cover": STRS,
        "evidence_ids": STRS,
        "reference_keys": STRS,
        "figures": STRS,
        "tables": STRS,
    })),
    "figure_plan": _arr(_obj({
        "id": STR,
        "caption": STR,
        "what_it_shows": STR,
        "data_source": STR,
        "chart_type": STR,
    })),
    "table_plan": _arr(_obj({
        "id": STR,
        "caption": STR,
        "columns": STRS,
        "data_source": STR,
    })),
    "total_word_target": INT,
})

# ----------------------------------------------------------------- analysis
DATA_INTERPRETATION = _obj({
    "headline_findings": _arr(_obj({
        "finding": STR,
        "supporting_evidence_ids": STRS,
        "magnitude": STR,
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
        "caveat": STR,
    })),
    "trend_explanations": _arr(_obj({
        "observation": STR,
        "physical_or_theoretical_explanation": STR,
        "consistency_with_literature": STR,
    })),
    "anomalies_or_tensions": STRS,
    "claims_not_supported_by_data": STRS,
})

# ------------------------------------------------------------------- review
REVIEW = _obj({
    "reviewer_role": STR,
    "recommendation": {"type": "string", "enum": [
        "accept", "minor_revision", "major_revision", "reject",
    ]},
    "scores": _obj({
        "novelty": INT,
        "technical_rigor": INT,
        "experimental_validation": INT,
        "reproducibility": INT,
        "clarity_and_structure": INT,
        "literature_positioning": INT,
        "significance": INT,
    }),
    "summary": STR,
    "comments": _arr(_obj({
        "id": STR,
        "severity": {"type": "string", "enum": ["major", "minor", "editorial"]},
        "section_id": STR,
        "problem": STR,
        "why_it_matters": STR,
        "required_action": STR,
    })),
    "questions_for_authors": STRS,
})

REVISION_REPORT = _obj({
    "responses": _arr(_obj({
        "comment_id": STR,
        "action_taken": {"type": "string", "enum": [
            "revised_text", "added_evidence", "scoped_down_claim",
            "rebutted", "deferred_to_limitations",
        ]},
        "what_changed": STR,
        "sections_touched": STRS,
    })),
    "unaddressed": _arr(_obj({"comment_id": STR, "reason": STR})),
})

# ---------------------------------------------------------------- integrity
INTEGRITY_AUDIT = _obj({
    "verdict": {"type": "string", "enum": ["pass", "pass_with_fixes", "block"]},
    "unsupported_numeric_claims": _arr(_obj({
        "quoted_text": STR,
        "section_id": STR,
        "problem": STR,
        "fix": STR,
    })),
    "provenance_violations": _arr(_obj({
        "quoted_text": STR,
        "section_id": STR,
        "evidence_id": STR,
        "problem": STR,
        "fix": STR,
    })),
    "citation_problems": _arr(_obj({
        "reference_key": STR,
        "problem": STR,
        "fix": STR,
    })),
    "overclaiming": _arr(_obj({
        "quoted_text": STR,
        "section_id": STR,
        "suggested_rewrite": STR,
    })),
    "formulaic_writing": _arr(_obj({
        "quoted_text": STR,
        "pattern": STR,
        "suggested_rewrite": STR,
    })),
    "ethics_and_disclosure_notes": STRS,
})

# ---------------------------------------------------------------- citations
CITATION_BINDING = _obj({
    "bindings": _arr(_obj({
        "section_id": STR,
        "claim": STR,
        "reference_keys": STRS,
        "rationale": STR,
    })),
    "claims_without_support": STRS,
    "unused_references": STRS,
})

SUBMISSION_PACKAGE = _obj({
    "cover_letter": STR,
    "highlights": STRS,
    "graphical_abstract_description": STR,
    "suggested_reviewers": _arr(_obj({
        "expertise": STR,
        "why_appropriate": STR,
    })),
    "author_checklist": _arr(_obj({"item": STR, "status": STR})),
})
