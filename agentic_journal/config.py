"""Central configuration for the agentic journal writer."""

from __future__ import annotations

import os
from dataclasses import dataclass, field, asdict
from pathlib import Path

# Claude Opus 5 is the default for every agent. Cheaper models can be selected
# per-role through JOURNAL_AGENT_MODEL_<ROLE> environment variables, but the
# default is deliberately the most capable model: a Q1 manuscript is exactly the
# kind of long-horizon, correctness-sensitive task where model quality dominates
# total cost (a rejected paper costs far more than a few dollars of tokens).
DEFAULT_MODEL = "claude-opus-5"

# Effort levels per role. Analysis and review are the intelligence-sensitive
# stages; mechanical reformatting can run cheaper.
DEFAULT_EFFORT = {
    "idea_analyst": "high",
    "methodologist": "high",
    "literature_scout": "high",
    "data_analyst": "high",
    "outliner": "high",
    "section_writer": "high",
    "abstract_writer": "high",
    "citation_binder": "medium",
    "figure_planner": "medium",
    "reviewer": "xhigh",       # adversarial review is where rigour is won
    "integrity_auditor": "xhigh",
    "reviser": "high",
    "polisher": "medium",
    "cover_letter": "medium",
}


@dataclass
class Config:
    """Runtime configuration for a manuscript run."""

    repo_root: Path = field(default_factory=lambda: Path.cwd())
    runs_dir: Path = field(default_factory=lambda: Path.cwd() / "runs")

    model: str = DEFAULT_MODEL
    effort: dict = field(default_factory=lambda: dict(DEFAULT_EFFORT))

    # Generation limits
    max_tokens_prose: int = 32000
    max_tokens_json: int = 16000

    # Review loop
    max_revision_rounds: int = 3
    accept_score: float = 8.0          # mean reviewer score (out of 10) to stop
    block_on_major: bool = True        # never accept with unresolved major issues

    # Literature
    max_references: int = 45
    min_references: int = 25
    literature_per_query: int = 12

    # Behaviour
    offline: bool = False              # deterministic stubs, no API calls
    verbose: bool = True

    # Where the OpenAlex "mailto" politeness parameter comes from
    contact_email: str = ""

    # A curated reference pool to start from (JSON, as written to
    # artifacts/reference_pool.json). Used when OpenAlex is unreachable - a
    # blocked network must never become a reason to invent citations.
    seed_refs: Path | None = None

    @classmethod
    def from_env(cls, **overrides) -> "Config":
        cfg = cls(**overrides)
        if os.environ.get("JOURNAL_AGENT_OFFLINE") == "1":
            cfg.offline = True
        env_model = os.environ.get("JOURNAL_AGENT_MODEL")
        if env_model:
            cfg.model = env_model
        for role in list(cfg.effort):
            key = f"JOURNAL_AGENT_EFFORT_{role.upper()}"
            if os.environ.get(key):
                cfg.effort[role] = os.environ[key]
        if not cfg.contact_email:
            cfg.contact_email = os.environ.get("JOURNAL_AGENT_EMAIL", "")
        return cfg

    def effort_for(self, role: str) -> str:
        return self.effort.get(role, "high")

    def to_dict(self) -> dict:
        d = asdict(self)
        d["repo_root"] = str(self.repo_root)
        d["runs_dir"] = str(self.runs_dir)
        d["seed_refs"] = str(self.seed_refs) if self.seed_refs else None
        return d
