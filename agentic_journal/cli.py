"""Command line interface.

    python -m agentic_journal evidence
    python -m agentic_journal run --idea agentic_journal/ideas/full_adder_multinode.yaml
    python -m agentic_journal run --idea ... --offline      # no API calls
    python -m agentic_journal status --idea-id full_adder_multinode
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import Config
from .evidence import harvest
from .llm import credentials_available
from .orchestrator import Pipeline
from .state import RunState

IDEA_TEMPLATE = {
    "id": "my_study",
    "title_hint": "Working title of the study",
    "field": "e.g. VLSI design and CAD",
    "idea": "Two or three sentences describing the research idea and why it matters.",
    "contribution_claims": ["What this work claims to contribute."],
    "target_venue_types": ["IEEE Transactions on ...", "Elsevier Microelectronics Journal"],
    "audience": "Who reads this and what they should do differently afterwards.",
    "known_related_work": ["Author, year, one-line note (optional seeds for the search)"],
    "constraints": ["Anything the paper must or must not claim."],
    "target_words": 6500,
    "latex_class": "IEEEtran",
    "latex_options": "journal",
}


def load_idea(path: Path) -> dict:
    text = Path(path).read_text()
    if path.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml
        except ImportError:
            raise SystemExit(
                "Reading a YAML idea spec needs PyYAML (`pip install pyyaml`), "
                "or convert the spec to JSON.")
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise SystemExit(f"{path}: idea spec must be a mapping at the top level.")
    data.setdefault("id", Path(path).stem)
    return data


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="agentic_journal",
        description="Multi-agent pipeline that drafts a Q1-journal manuscript from a "
                    "research idea plus the evidence in a repository.")
    sub = p.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="run the full pipeline")
    run.add_argument("--idea", required=True, type=Path, help="idea spec (.yaml or .json)")
    run.add_argument("--repo", type=Path, default=Path.cwd(), help="repository to harvest")
    run.add_argument("--out", type=Path, default=None, help="runs directory (default ./runs)")
    run.add_argument("--offline", action="store_true", help="deterministic stubs, no API calls")
    run.add_argument("--model", default=None, help="override the model id")
    run.add_argument("--rounds", type=int, default=None, help="max revision rounds")
    run.add_argument("--words", type=int, default=None, help="target manuscript length")
    run.add_argument("--accept-score", type=float, default=None,
                     help="mean reviewer score required to stop revising (default 8.0)")
    run.add_argument("--refs", type=Path, default=None,
                     help="curated reference pool JSON to start from "
                          "(same shape as artifacts/reference_pool.json)")
    run.add_argument("--email", default=None, help="contact email for the OpenAlex politeness pool")
    run.add_argument("--fresh", action="store_true", help="ignore cached stage artifacts")
    run.add_argument("--quiet", action="store_true")

    ev = sub.add_parser("evidence", help="print the evidence registry for a repository")
    ev.add_argument("--repo", type=Path, default=Path.cwd())
    ev.add_argument("--json", action="store_true")

    st = sub.add_parser("status", help="show the state of a previous run")
    st.add_argument("--idea-id", required=True)
    st.add_argument("--out", type=Path, default=None)

    new = sub.add_parser("new-idea", help="write a starter idea spec")
    new.add_argument("path", type=Path)

    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.command == "new-idea":
        path = Path(args.path)
        if path.exists():
            print(f"refusing to overwrite {path}", file=sys.stderr)
            return 1
        if path.suffix.lower() in {".yaml", ".yml"}:
            try:
                import yaml
                path.write_text(yaml.safe_dump(IDEA_TEMPLATE, sort_keys=False))
            except ImportError:
                path = path.with_suffix(".json")
                path.write_text(json.dumps(IDEA_TEMPLATE, indent=2))
        else:
            path.write_text(json.dumps(IDEA_TEMPLATE, indent=2))
        print(f"wrote {path}")
        return 0

    if args.command == "evidence":
        registry = harvest(Path(args.repo))
        print(json.dumps(registry.to_dict(), indent=2) if args.json else registry.dossier())
        return 0

    if args.command == "status":
        runs_dir = Path(args.out) if args.out else Path.cwd() / "runs"
        state = RunState(runs_dir / args.idea_id, args.idea_id)
        if not state.state_path.exists():
            print(f"no run found at {state.run_dir}", file=sys.stderr)
            return 1
        for name, info in sorted(state.stages().items()):
            print(f"{info.get('status', '?'):<8} {name:<22} {info.get('summary', info.get('error', ''))}")
        print("\nusage:", json.dumps(state.usage(), indent=2))
        return 0

    # ---- run ------------------------------------------------------------
    idea = load_idea(args.idea)
    cfg = Config.from_env(repo_root=Path(args.repo).resolve())
    if args.out:
        cfg.runs_dir = Path(args.out).resolve()
    if args.offline:
        cfg.offline = True
    if args.model:
        cfg.model = args.model
    if args.rounds is not None:
        cfg.max_revision_rounds = args.rounds
    if args.accept_score is not None:
        cfg.accept_score = args.accept_score
    if args.refs:
        cfg.seed_refs = Path(args.refs).resolve()
    if args.email:
        cfg.contact_email = args.email
    if args.words:
        idea["target_words"] = args.words
    cfg.verbose = not args.quiet

    if not cfg.offline and not credentials_available():
        print("No Anthropic credentials found (ANTHROPIC_API_KEY / ANTHROPIC_AUTH_TOKEN /\n"
              "`ant auth login` profile). Run with --offline to exercise the pipeline\n"
              "without calling the API.", file=sys.stderr)
        return 2

    pipeline = Pipeline(cfg, idea)
    if args.fresh:
        import shutil
        if pipeline.state.run_dir.exists():
            shutil.rmtree(pipeline.state.run_dir)
        pipeline = Pipeline(cfg, idea)

    summary = pipeline.run()
    print("\n" + "=" * 72)
    print(f"  {summary['title']}")
    print("=" * 72)
    print(f"  words              {summary['word_count']}")
    print(f"  sections           {summary['sections']}")
    print(f"  references         {summary['references']}")
    print(f"  evidence items     {summary['evidence_items']} "
          f"(measured metrics: {summary['measured_metrics']})")
    print(f"  review rounds      {summary['review_rounds']} "
          f"(mean {summary['final_mean_score']}, accepted={summary['review_accepted']})")
    print(f"  integrity verdict  {summary['integrity_verdict']}")
    print(f"  blocking issues    {summary['blocking_issues']}")
    print(f"  estimated cost     ${summary['usage']['estimated_cost_usd']} "
          f"over {summary['usage']['calls']} calls")
    print(f"  output             {summary['output_dir']}")
    if summary["outstanding"]:
        print("\n  OUTSTANDING BEFORE SUBMISSION:")
        for item in summary["outstanding"]:
            print(f"    - {item}")
    print()
    return 0
