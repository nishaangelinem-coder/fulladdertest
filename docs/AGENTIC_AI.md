# Agentic AI for Q1 journal manuscripts

A multi-agent pipeline that turns a research *idea* plus the evidence sitting in
a repository into a manuscript package targeted at a top-quartile journal:
manuscript (Markdown + LaTeX), bibliography, figure script, cover letter,
evidence traceability table and a list of everything still outstanding.

It is built for the idea this repository already contains — the multi-node full
adder PPA study — but the idea is data, not code: point it at a different spec
and a different repository and the same pipeline runs.

```
python3 -m agentic_journal run --idea agentic_journal/ideas/full_adder_multinode.yaml
```

---

## Why this is not "ask a chatbot for a paper"

Three properties separate this from prompting a model to write a paper, and all
three are enforced mechanically rather than by asking the model nicely.

**1. Numbers come from the repository, not the model.**
`agentic_journal/evidence.py` walks the repo before any model call and builds an
*evidence registry*: every quantity it can find, each with a stable id, a source
file and a **provenance class**.

| provenance | meaning | what the prose is allowed to say |
|---|---|---|
| `measured` | parsed from a tool report committed to the repo | "we measured" |
| `modeled_reference` | a literature-typical or expected value | "projected", "reference" — never "measured" |
| `derived` | computed in Python from other registry entries | "derived from" |
| `artifact` | a source file, script or figure that exists | "available in the repository" |
| `repo_metadata` | commit, remote | data-availability statement |

Agents may only write a number by quoting its id inline as `{EV-...}`. Figures
of merit (PDP, EDP, ADP, node-normalised ratios, least-squares scaling
exponents) are computed in plain Python — no model ever does arithmetic.

**2. Citations come from OpenAlex, not the model.**
The literature scout writes *queries*; `literature.py` executes them against the
OpenAlex API and builds a reference pool with real DOIs. Agents may cite only
keys in that pool. When retrieval fails, the pool stays empty and the agents are
told to write `[CITATION NEEDED: ...]` — the one thing they may never do is fill
the gap with a plausible-looking fabrication.

**3. Nothing is "final" until it survives an adversarial gate.**
A three-reviewer panel with conflicting incentives scores the draft; a reviser
addresses the comments; the loop repeats until the mean score clears the bar
with no unresolved major comments. Then a research-integrity auditor and a
deterministic validator both have to pass. Failures are reported, never hidden.

---

## Pipeline

```
 idea spec (yaml)          repository
      │                        │
      │                        ▼
      │              ┌───────────────────┐
      │              │ evidence harvest  │  no model: parse tables, reports,
      │              │  + derived metrics│  RTL, scripts, git metadata
      │              └─────────┬─────────┘
      ▼                        ▼
 ┌─────────────┐        evidence registry ──────────┐  (cached system block,
 │ IdeaAnalyst │◄────────────────────────────────── │   shared by every agent)
 └──────┬──────┘                                    │
        │ positioning, novelty, journal fit         │
        ▼                                           │
 ┌──────────────────┐   queries   ┌──────────────┐  │
 │ LiteratureScout  ├────────────►│  OpenAlex    │  │
 │                  │◄────────────┤  (real DOIs) │  │
 └──────┬───────────┘   pool      └──────────────┘  │
        │ themes, gap statement                     │
        ▼                                           │
 ┌───────────────┐   ┌────────────────┐             │
 │ Methodologist │──►│ DataInterpreter│             │
 └───────┬───────┘   └───────┬────────┘             │
         └──────────┬────────┘                      │
                    ▼                               │
             ┌────────────┐                         │
             │  Outliner  │  word budgets, evidence routing
             └─────┬──────┘                         │
                   ▼                                │
           ┌────────────────┐                       │
           │ SectionWriter  │ (one call per section,│
           └───────┬────────┘  sees prior sections) │
                   ▼                                │
           ┌────────────────┐                       │
           │ CitationBinder │                       │
           └───────┬────────┘                       │
                   ▼                                │
      ╔════════════════════════════╗                │
      ║  REVIEW LOOP (≤ N rounds)  ║                │
      ║  ReviewerPanel ×3 personas ║                │
      ║      ↓ score + comments    ║                │
      ║  gate: mean ≥ 8.0 and no   ║                │
      ║        major comments      ║                │
      ║      ↓ else                ║                │
      ║  Reviser (per section)     ║                │
      ╚════════════┬═══════════════╝                │
                   ▼                                │
        ┌──────────────────┐                        │
        │ AbstractWriter   │  title/abstract last   │
        └────────┬─────────┘                        │
                 ▼                                  │
           ┌───────────┐                            │
           │ Polisher  │                            │
           └─────┬─────┘                            │
                 ▼                                  │
   ┌───────────────────────────┐                    │
   │ IntegrityAuditor (model)  │◄───────────────────┘
   │ + validate() (code)       │
   └────────────┬──────────────┘
                ▼
   manuscript.md · manuscript.tex · references.bib
   traceability.md · make_figures.py · cover_letter.md
   validation_report.txt · run_summary.json
```

## The agent roster

| Agent | Role | Output |
|---|---|---|
| `IdeaAnalyst` | Editor's-eye framing: contribution, falsifiable novelty claims, Q1 fit verdict, target journals | `positioning.json` |
| `LiteratureScout` | Designs 8–14 OpenAlex queries, then synthesises the retrieved pool into themes and a gap statement | `search_plan.json`, `lit_synthesis.json` |
| `Methodologist` | Experimental protocol, variables, validity threats, reproducibility checklist | `methodology.json` |
| `DataInterpreter` | Interprets the registry — mechanisms, scaling laws, anomalies. Never computes | `analysis.json` |
| `Outliner` | Sections with word budgets and per-section evidence/citation routing | `outline.json` |
| `SectionWriter` | Drafts one section per call, with the previously drafted sections in context | `sections.json` |
| `CitationBinder` | Binds claims to references; reports unsupported claims and uncited works | `citation_binding.json` |
| `ReviewerPanel` | Three reviewers — domain expert, methods hardliner, handling editor | `review_log.json` |
| `Reviser` | Addresses comments section by section, plus a response-to-reviewers record | `review_log.json` |
| `AbstractWriter` | Title, abstract, keywords — written from the finished body | `front_matter.md` |
| `Polisher` | Line edit: AI-tells, rhythm, terminology consistency | `sections_polished.json` |
| `IntegrityAuditor` | Provenance grammar, unsupported numbers, citation problems, overclaiming | `integrity_audit.json` |
| `FigurePlanner` | A runnable matplotlib script with every plotted point annotated by evidence id | `make_figures.py` |
| `SubmissionPackager` | Cover letter, highlights, author checklist | `submission_package.json` |

## The house rules

Every agent inherits `agents/base.py::HOUSE_RULES` — evidence discipline,
citation discipline, the scholarly writing standard (including a banned-phrase
list for the usual AI tells), and claim calibration. It is byte-identical on
every call, sits first in the system prompt and carries a 1-hour cache
breakpoint, so it is written once per run and read back cheaply thereafter. The
evidence dossier carries the second breakpoint. Only the user turn varies.

## Usage

```bash
# What the system thinks your repository proves, before any model call:
python3 -m agentic_journal evidence

# Exercise the whole pipeline with no API key and no tokens spent:
python3 -m agentic_journal run --idea agentic_journal/ideas/full_adder_multinode.yaml --offline

# A real run (needs ANTHROPIC_API_KEY, or `ant auth login`):
python3 -m agentic_journal run \
    --idea agentic_journal/ideas/full_adder_multinode.yaml \
    --email you@example.org        # OpenAlex politeness pool

# Start from a curated reference pool when OpenAlex is unreachable
# (same JSON shape as artifacts/reference_pool.json):
python3 -m agentic_journal run --idea ... --refs my_refs.json

# Resume an interrupted run (default) or start over:
python3 -m agentic_journal run --idea ... --fresh
python3 -m agentic_journal status --idea-id full_adder_multinode

# Start a spec for a different study:
python3 -m agentic_journal new-idea ideas/my_study.yaml
```

Useful flags: `--rounds` (revision budget), `--accept-score`, `--words`,
`--model`, `--out`, `--repo`, `--refs`. An idea spec can also name its own pool
with a `seed_references:` key.

## Cost and runtime

A full run is roughly 25–40 model calls: one per planning stage, one per
section, three per review round, one per section revised, one per section
polished. With Claude Opus 5 at high/xhigh effort that is typically a few
dollars and 15–30 minutes; the exact figure for your run is printed at the end
and stored in `run_summary.json` under `usage`. Every stage caches, so a resumed
run pays only for what it has not already done.

To spend less: lower `--rounds`, set `JOURNAL_AGENT_EFFORT_SECTION_WRITER=medium`,
or shorten `--words`. Do not lower the reviewer effort — the review loop is where
manuscript quality is actually made.

## What it will not do

* It will not claim measurements that the repository cannot support. With no
  tool reports committed, every PPA number is written as a projection and the
  limitation is stated in the paper. That is by design, and it is why the
  current run reports `measured_metrics: false` and lists running the real flow
  as the top outstanding item.
* It will not invent references. An unreachable OpenAlex leaves the pool empty
  and the draft carries `[CITATION NEEDED]` markers; supply `--refs` to start
  from a curated pool instead.
* It will not tell you the paper is ready. `run_summary.json` carries the
  reviewer scores, the integrity verdict, the deterministic validation report
  and the outstanding list — including "the peer-review simulation did not reach
  the acceptance bar" when that is what happened.

A simulated reviewer panel is a drafting aid, not peer review, and an author
remains accountable for every claim in a paper that carries their name. Check
the traceability table and verify every reference against the publisher of
record before submitting anything.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

32 tests, all offline: evidence provenance and derived arithmetic, the
deterministic validator (including the provenance-violation detector), LaTeX
rendering, OpenAlex response parsing against a recorded payload
(`tests/fixtures/openalex_works.json`), bibliography key handling, the review
gate, and three end-to-end runs covering output completeness, the seed-reference
path and resumability. The same suite runs in CI
(`.github/workflows/agentic-journal-tests.yml`).
