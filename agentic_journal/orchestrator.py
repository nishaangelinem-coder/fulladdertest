"""The pipeline.

Stages run in order, each one writes its artifact and marks itself done, so a
re-run resumes instead of repeating. The interesting control flow is the review
loop: an adversarial panel scores the draft, a reviser addresses the comments,
and the loop repeats until the panel's mean score clears the acceptance bar with
no unresolved major issues (or the round budget runs out, which is reported
honestly rather than hidden).
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Callable

from . import agents as A
from .config import Config
from .evidence import EvidenceRegistry, harvest
from .literature import ReferencePool, build_pool
from .llm import LLM
from .manuscript import assemble, to_latex, traceability, validate
from .state import RunState

SCORE_KEYS = ("novelty", "technical_rigor", "experimental_validation",
              "reproducibility", "clarity_and_structure",
              "literature_positioning", "significance")


class Pipeline:
    def __init__(self, cfg: Config, idea: dict, log: Callable[[str], None] = print):
        self.cfg = cfg
        self.idea = idea
        self.log = log if cfg.verbose else (lambda *_: None)
        self.idea_id = idea.get("id") or "manuscript"
        self.state = RunState(cfg.runs_dir / self.idea_id, self.idea_id)
        self.llm = LLM(cfg, on_usage=self.state.add_usage)
        self.registry: EvidenceRegistry = EvidenceRegistry()
        self.pool: ReferencePool = ReferencePool()
        self.warnings: list[str] = []

    # ------------------------------------------------------------------ util
    def _stage(self, name: str, fn: Callable[[], Any], artifact: str | None = None) -> Any:
        if self.state.is_done(name) and artifact:
            cached = (self.state.read_json(artifact) if artifact.endswith(".json")
                      else self.state.read_text(artifact))
            if cached:
                self.log(f"  ✓ {name} (cached)")
                return cached
        started = time.time()
        self.log(f"  ▸ {name} …")
        try:
            result = fn()
        except Exception as exc:
            self.state.mark_failed(name, f"{type(exc).__name__}: {exc}")
            raise
        if artifact:
            if artifact.endswith(".json"):
                self.state.write_json(artifact, result)
            else:
                self.state.write_text(artifact, result)
        self.state.mark_done(name, f"{time.time() - started:.1f}s")
        self.log(f"  ✓ {name} ({time.time() - started:.1f}s)")
        return result

    def _dossier(self) -> str:
        return self.registry.dossier()

    def _agent(self, cls):
        return cls(self.llm, dossier=self._dossier())

    # ------------------------------------------------------------------ main
    def run(self) -> dict:
        self.log(f"\nRun directory: {self.state.run_dir}")

        # 1. Evidence -------------------------------------------------------
        self.registry = harvest(self.cfg.repo_root, self.idea)
        self.state.write_json("evidence.json", self.registry.to_dict())
        self.state.write_text("evidence_dossier.md", self.registry.dossier())
        self.log(f"  ✓ evidence: {len(self.registry.items)} items "
                 f"({len(self.registry.metrics())} metrics, "
                 f"measured={self.registry.has_measured_metrics()})")
        if not self.registry.has_measured_metrics():
            self.warnings.append(
                "No measured metrics found in the repository: the manuscript is "
                "constrained to describe PPA numbers as projections.")

        # 2. Positioning ----------------------------------------------------
        positioning = self._stage(
            "positioning",
            lambda: self._agent(A.IdeaAnalyst).run(self.idea),
            "positioning.json")

        # 3. Literature -----------------------------------------------------
        scout = self._agent(A.LiteratureScout)
        search_plan = self._stage(
            "search_plan", lambda: scout.plan(self.idea, positioning), "search_plan.json")
        self._retrieve(search_plan)
        synthesis = self._stage(
            "lit_synthesis",
            lambda: scout.synthesise(positioning, self.pool.catalogue(), self.warnings),
            "lit_synthesis.json")

        # 4. Methodology and analysis ---------------------------------------
        methodology = self._stage(
            "methodology",
            lambda: self._agent(A.Methodologist).run(self.idea, positioning),
            "methodology.json")
        analysis = self._stage(
            "analysis",
            lambda: self._agent(A.DataInterpreter).run(positioning, methodology),
            "analysis.json")

        # 5. Outline --------------------------------------------------------
        target_words = int(self.idea.get("target_words", 6500))
        outline = self._stage(
            "outline",
            lambda: self._agent(A.Outliner).run(
                self.idea, positioning, methodology, synthesis,
                self.registry.ids(), self.pool.keys(), target_words),
            "outline.json")
        _normalise_outline(outline)

        context = {
            "positioning": positioning,
            "methodology": methodology,
            "analysis": analysis,
            "literature_synthesis": synthesis,
            "idea": self.idea,
        }

        # 6. Draft ----------------------------------------------------------
        sections = self._draft(outline, context)

        # 7. Citation binding ----------------------------------------------
        bindings = self._stage(
            "citation_binding",
            lambda: self._agent(A.CitationBinder).run(sections, self.pool.catalogue()),
            "citation_binding.json")

        # 8. Review loop ----------------------------------------------------
        sections, review_log = self._review_loop(sections, positioning, outline, context)

        # 9. Front matter ---------------------------------------------------
        body = assemble("", sections, outline)
        front = self._stage(
            "front_matter",
            lambda: self._agent(A.AbstractWriter).run(body, positioning),
            "front_matter.md")

        # 10. Polish --------------------------------------------------------
        sections = self._polish(sections)

        # 11. Integrity gate ------------------------------------------------
        manuscript_md = assemble(front, sections, outline)
        audit = self._stage(
            "integrity_audit",
            lambda: self._agent(A.IntegrityAuditor).run(manuscript_md, self.pool.catalogue()),
            "integrity_audit.json")
        issues = validate(sections, self.registry, self.pool)
        self.state.write_text(
            "validation_report.txt",
            "\n".join(i.line() for i in issues) or "no deterministic issues found\n")

        # 12. Figures and submission package --------------------------------
        figure_script = self._stage(
            "figure_script",
            lambda: self._agent(A.FigurePlanner).run(
                outline.get("figure_plan", []),
                [e.to_dict() for e in self.registry.metrics()]),
            "make_figures.py")

        outstanding = self._outstanding(issues, audit, review_log)
        package = self._stage(
            "submission_package",
            lambda: self._agent(A.SubmissionPackager).run(
                positioning, front,
                (positioning.get("target_journals") or [{}])[0].get("name", "target journal"),
                outstanding),
            "submission_package.json")

        # 13. Render --------------------------------------------------------
        return self._render(manuscript_md, sections, outline, issues, audit,
                            review_log, package, figure_script, outstanding)

    # ------------------------------------------------------------- retrieval
    def _retrieve(self, search_plan: dict) -> None:
        cached = self.state.read_json("reference_pool.json")
        if cached:
            self.pool = ReferencePool.from_dict(cached)
            self.log(f"  ✓ literature (cached): {len(self.pool)} references")
            return
        queries = [q["query"] for q in search_plan.get("queries", []) if q.get("query")]
        self.pool = self._seed_pool()
        if self.cfg.offline:
            self.warnings.append("Offline mode: literature retrieval skipped.")
        else:
            self.log(f"  ▸ literature: running {len(queries)} OpenAlex queries")
            retrieved, warnings = build_pool(
                queries,
                per_query=self.cfg.literature_per_query,
                mailto=self.cfg.contact_email,
                cache_path=self.state.artifact_path("openalex_cache.json"),
                log=self.log,
            )
            self.warnings.extend(warnings)
            for ref in retrieved.refs:
                self.pool.add(ref)
            self.pool.trim(self.cfg.max_references)
        if len(self.pool) < self.cfg.min_references:
            self.warnings.append(
                f"Reference pool has {len(self.pool)} works, below the {self.cfg.min_references} "
                "a Q1 submission normally needs. Citations must not be invented to fill it.")
        self.state.write_json("reference_pool.json", self.pool.to_dict())
        self.state.write_text("references.bib", self.pool.bibtex())
        self.state.mark_done("literature", f"{len(self.pool)} references")
        self.log(f"  ✓ literature: {len(self.pool)} references")

    def _seed_pool(self) -> ReferencePool:
        """Load a curated pool if one was supplied, so a blocked or rate-limited
        OpenAlex degrades to fewer references rather than to none."""
        path = self.cfg.seed_refs or self.idea.get("seed_references")
        if not path:
            return ReferencePool()
        path = Path(path)
        if not path.is_absolute():
            path = self.cfg.repo_root / path
        if not path.exists():
            self.warnings.append(f"Seed reference pool not found: {path}")
            return ReferencePool()
        pool = ReferencePool.from_dict(json.loads(path.read_text()))
        self.log(f"  ✓ seed references: {len(pool)} from {path}")
        return pool

    # --------------------------------------------------------------- writing
    def _draft(self, outline: dict, context: dict) -> dict[str, str]:
        sections: dict[str, str] = self.state.read_json("sections.json", {}) or {}
        writer = self._agent(A.SectionWriter)
        for section in outline.get("sections", []):
            sid = section["id"]
            if sid in sections:
                self.log(f"  ✓ draft:{sid} (cached)")
                continue
            self.log(f"  ▸ draft:{sid} ({section.get('word_budget', '?')} words) …")
            sections[sid] = writer.run(section, context, dict(sections), self.pool.catalogue())
            self.state.write_json("sections.json", sections)
        self.state.mark_done("draft", f"{len(sections)} sections")
        return sections

    def _polish(self, sections: dict[str, str]) -> dict[str, str]:
        cached = self.state.read_json("sections_polished.json")
        if cached:
            self.log("  ✓ polish (cached)")
            return cached
        polisher = self._agent(A.Polisher)
        out = {}
        for sid, text in sections.items():
            self.log(f"  ▸ polish:{sid} …")
            out[sid] = polisher.run(sid, text)
        self.state.write_json("sections_polished.json", out)
        self.state.mark_done("polish", f"{len(out)} sections")
        return out

    # ---------------------------------------------------------- review loop
    def _review_loop(self, sections: dict[str, str], positioning: dict,
                     outline: dict, context: dict) -> tuple[dict[str, str], list[dict]]:
        review_log: list[dict] = self.state.read_json("review_log.json", []) or []
        panel = self._agent(A.ReviewerPanel)
        reviser = self._agent(A.Reviser)

        for round_no in range(len(review_log) + 1, self.cfg.max_revision_rounds + 1):
            manuscript = assemble("", sections, outline)
            self.log(f"  ▸ review round {round_no} (3 reviewers) …")
            reviews = panel.run(manuscript, positioning)
            mean, majors = score(reviews)
            self.log(f"    mean score {mean:.2f}/10, {len(majors)} major comment(s)")
            entry = {
                "round": round_no,
                "mean_score": round(mean, 2),
                "major_count": len(majors),
                "reviews": reviews,
            }
            accepted = mean >= self.cfg.accept_score and not (self.cfg.block_on_major and majors)
            entry["accepted"] = accepted
            if accepted:
                review_log.append(entry)
                self.state.write_json("review_log.json", review_log)
                self.log(f"  ✓ review passed in round {round_no}")
                break

            comments = [c for review in reviews for c in review.get("comments", [])]
            by_section: dict[str, list[dict]] = {}
            for comment in comments:
                sid = comment.get("section_id", "")
                target = sid if sid in sections else _closest_section(sid, sections)
                if target:
                    by_section.setdefault(target, []).append(comment)
            for sid, sid_comments in by_section.items():
                self.log(f"    ▸ revise:{sid} ({len(sid_comments)} comment(s)) …")
                sections[sid] = reviser.revise_section(
                    sid, sections[sid], sid_comments, context, self.pool.catalogue())
            entry["revision_report"] = reviser.report(comments, by_section)
            entry["unrouted_comments"] = [
                c.get("id") for c in comments
                if c.get("section_id") not in sections
                and not _closest_section(c.get("section_id", ""), sections)]
            review_log.append(entry)
            self.state.write_json("review_log.json", review_log)
            self.state.write_json("sections.json", sections)
        else:
            if review_log:
                self.warnings.append(
                    f"Review loop exhausted {self.cfg.max_revision_rounds} rounds without "
                    f"clearing the acceptance bar (last mean "
                    f"{review_log[-1]['mean_score']}/10, "
                    f"{review_log[-1]['major_count']} major comments). The draft needs "
                    "human attention before submission.")
        self.state.mark_done("review_loop", f"{len(review_log)} round(s)")
        return sections, review_log

    # --------------------------------------------------------------- output
    def _outstanding(self, issues, audit: dict, review_log: list[dict]) -> list[str]:
        items = list(self.warnings)
        items += [i.line() for i in issues if i.severity == "blocking"]
        for key in ("unsupported_numeric_claims", "provenance_violations", "citation_problems"):
            for entry in audit.get(key, []) or []:
                items.append(f"{key}: {entry.get('problem', '')} -> {entry.get('fix', '')}")
        if review_log and not review_log[-1].get("accepted"):
            items.append("Peer-review simulation did not reach the acceptance bar.")
        if not (self.cfg.repo_root / "figures").exists():
            items.append("Figures have not been rendered: run make_figures.py.")
        return items

    def _render(self, manuscript_md: str, sections: dict[str, str], outline: dict,
                issues, audit: dict, review_log: list[dict], package: dict,
                figure_script: str, outstanding: list[str]) -> dict:
        out_dir = self.state.run_dir / "output"
        out_dir.mkdir(parents=True, exist_ok=True)

        title = _title_of(manuscript_md) or outline.get("title", "Untitled manuscript")
        (out_dir / "manuscript.md").write_text(manuscript_md)
        (out_dir / "manuscript.tex").write_text(
            to_latex(manuscript_md, title=title,
                     documentclass=self.idea.get("latex_class", "IEEEtran"),
                     options=self.idea.get("latex_options", "journal")))
        (out_dir / "references.bib").write_text(self.pool.bibtex())
        (out_dir / "traceability.md").write_text(traceability(sections, self.registry))
        (out_dir / "make_figures.py").write_text(figure_script)
        (out_dir / "cover_letter.md").write_text(
            (package.get("cover_letter", "") or "") + "\n\n## Highlights\n\n"
            + "\n".join(f"- {h}" for h in package.get("highlights", [])) + "\n")
        (out_dir / "validation_report.txt").write_text(
            "\n".join(i.line() for i in issues) or "no deterministic issues found\n")

        summary = {
            "title": title,
            "run_dir": str(self.state.run_dir),
            "output_dir": str(out_dir),
            "word_count": len(re.findall(r"\b\w+\b", manuscript_md)),
            "sections": len(sections),
            "references": len(self.pool),
            "evidence_items": len(self.registry.items),
            "measured_metrics": self.registry.has_measured_metrics(),
            "review_rounds": len(review_log),
            "final_mean_score": review_log[-1]["mean_score"] if review_log else None,
            "review_accepted": bool(review_log and review_log[-1].get("accepted")),
            "integrity_verdict": audit.get("verdict"),
            "blocking_issues": sum(1 for i in issues if i.severity == "blocking"),
            "warnings": self.warnings,
            "outstanding": outstanding,
            "usage": self.state.usage(),
        }
        (out_dir / "run_summary.json").write_text(json.dumps(summary, indent=2))
        self.state.set_meta("summary", summary)
        return summary


# ------------------------------------------------------------------ helpers
def score(reviews: list[dict]) -> tuple[float, list[dict]]:
    values: list[float] = []
    majors: list[dict] = []
    for review in reviews:
        scores = review.get("scores", {}) or {}
        values += [float(scores[k]) for k in SCORE_KEYS if isinstance(scores.get(k), (int, float))]
        majors += [c for c in review.get("comments", []) if c.get("severity") == "major"]
    return (sum(values) / len(values) if values else 0.0), majors


def _normalise_outline(outline: dict) -> None:
    """Section ids become dict keys and are quoted back by reviewers, so make
    them short, stable and slug-shaped regardless of what the model returned."""
    seen: set[str] = set()
    for section in outline.get("sections", []):
        raw = section.get("id") or section.get("heading") or "section"
        slug = re.sub(r"[^a-z0-9]+", "-", str(raw).lower()).strip("-")[:40] or "section"
        candidate, n = slug, 2
        while candidate in seen:
            candidate, n = f"{slug}-{n}", n + 1
        seen.add(candidate)
        section["id"] = candidate


def _closest_section(section_id: str, sections: dict[str, str]) -> str | None:
    """Reviewers name sections loosely ('results', 'Section 4'); route anyway."""
    if not section_id:
        return None
    needle = re.sub(r"[^a-z0-9]", "", section_id.lower())
    if not needle:
        return None
    for sid in sections:
        haystack = re.sub(r"[^a-z0-9]", "", sid.lower())
        if needle in haystack or haystack in needle:
            return sid
    return None


def _title_of(markdown: str) -> str:
    for line in markdown.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def run_pipeline(cfg: Config, idea: dict, log=print) -> dict:
    return Pipeline(cfg, idea, log=log).run()
