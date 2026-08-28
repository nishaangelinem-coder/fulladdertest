"""Assembly, deterministic validation and rendering of the manuscript.

Two representations are produced:

``manuscript.md``   the working copy, evidence markers ``{EV-ID}`` intact, for
                    the humans who have to check the paper;
``manuscript.tex``  the submission copy, markers stripped, ``[@key]`` turned
                    into ``\\cite{key}``, accompanied by ``references.bib``.

The validation here is deliberately dumb and deterministic - it is the check that
does not depend on a model behaving well.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .evidence import EvidenceRegistry, MODELED
from .literature import ReferencePool

EV_RE = re.compile(r"\{(EV-[A-Z0-9\-\*\.]+)\}")
CITE_RE = re.compile(r"\[@([A-Za-z0-9_\-]+)\]")
NEEDS_RE = re.compile(r"\[(CITATION NEEDED|DATA NEEDED)[^\]]*\]")

# A number immediately followed by a unit is a measurement claim.
UNITS = r"(?:ps|ns|fs|nm|um|µm|μm|um2|µm²|μm²|nW|uW|µW|μW|mW|W|aJ|fJ|pJ|GHz|MHz|V|%|x|×)"
MEASUREMENT_RE = re.compile(rf"\b\d+(?:\.\d+)?\s*{UNITS}\b")

MEASUREMENT_VERBS = re.compile(
    r"\b(we measured|we obtained|measurements? (?:show|showed|indicate)|"
    r"our synthesis (?:produced|yielded|reported)|silicon results?|"
    r"as measured|the measured)\b", re.I)


@dataclass
class Issue:
    severity: str      # blocking | warning
    kind: str
    section_id: str
    detail: str

    def line(self) -> str:
        return f"[{self.severity:<8}] {self.kind:<22} {self.section_id:<18} {self.detail}"


# ---------------------------------------------------------------- assembling
def assemble(front_matter: str, sections: dict[str, str], outline: dict) -> str:
    order = [s["id"] for s in outline.get("sections", []) if s["id"] in sections]
    order += [sid for sid in sections if sid not in order]
    parts = [front_matter.strip(), ""]
    for sid in order:
        parts.append(sections[sid].strip())
        parts.append("")
    return "\n".join(parts).strip() + "\n"


# ---------------------------------------------------------------- validating
def validate(sections: dict[str, str], registry: EvidenceRegistry,
             pool: ReferencePool) -> list[Issue]:
    issues: list[Issue] = []
    known_ev = set(registry.ids())
    known_keys = set(pool.keys())
    modeled = {e.id for e in registry.items if e.provenance == MODELED}

    for sid, text in sections.items():
        for ev_id in set(EV_RE.findall(text)):
            if ev_id not in known_ev:
                issues.append(Issue("blocking", "unknown-evidence-id", sid,
                                    f"{ev_id} is not in the registry"))
        for key in set(CITE_RE.findall(text)):
            if key not in known_keys:
                issues.append(Issue("blocking", "unknown-citation-key", sid,
                                    f"[@{key}] is not in the reference pool"))
        for marker in set(NEEDS_RE.findall(text)):
            issues.append(Issue("warning", "unresolved-placeholder", sid,
                                f"{marker} placeholder left in the draft"))

        # Measurement grammar applied to projected values.
        for sentence in _sentences(text):
            cited = EV_RE.findall(sentence)
            if MEASUREMENT_VERBS.search(sentence) and any(e in modeled for e in cited):
                issues.append(Issue(
                    "blocking", "provenance-violation", sid,
                    f"measurement language over projected evidence: {_clip(sentence)}"))
            if MEASUREMENT_RE.search(sentence) and not cited:
                issues.append(Issue(
                    "warning", "uncited-quantity", sid,
                    f"quantity with no evidence id: {_clip(sentence)}"))

    used_keys = {k for text in sections.values() for k in CITE_RE.findall(text)}
    for key in sorted(known_keys - used_keys):
        issues.append(Issue("warning", "uncited-reference", "-",
                            f"{key} is in the bibliography but never cited"))
    if pool and len(used_keys) < 10:
        issues.append(Issue("warning", "thin-bibliography", "-",
                            f"only {len(used_keys)} distinct works cited"))
    return issues


def _sentences(text: str) -> list[str]:
    body = "\n".join(line for line in text.splitlines() if not line.startswith("#"))
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if s.strip()]


def _clip(text: str, width: int = 110) -> str:
    text = " ".join(text.split())
    return text if len(text) <= width else text[:width - 1] + "…"


def traceability(sections: dict[str, str], registry: EvidenceRegistry) -> str:
    lines = ["# Evidence traceability", "",
             "Which evidence id supports which section, and where the value came from.",
             "", "| evidence id | provenance | value | unit | sections | source |",
             "|---|---|---|---|---|---|"]
    used: dict[str, set[str]] = {}
    for sid, text in sections.items():
        for ev_id in EV_RE.findall(text):
            used.setdefault(ev_id, set()).add(sid)
    for ev_id in sorted(used):
        ev = registry.by_id(ev_id)
        if ev is None:
            lines.append(f"| `{ev_id}` | **UNKNOWN** | - | - | {', '.join(sorted(used[ev_id]))} | - |")
            continue
        lines.append(f"| `{ev.id}` | {ev.provenance} | {ev.value} | {ev.unit} | "
                     f"{', '.join(sorted(used[ev_id]))} | `{ev.source}` |")
    unused = sorted(set(registry.ids()) - set(used))
    lines += ["", f"**Unused evidence ids ({len(unused)}):** " +
              (", ".join(f"`{u}`" for u in unused) if unused else "none")]
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------- rendering
_LATEX_ESCAPES = {"&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
                  "_": r"\_", "{": r"\{", "}": r"\}"}


def _escape_latex(text: str) -> str:
    out = []
    for ch in text:
        out.append(_LATEX_ESCAPES.get(ch, ch))
    return "".join(out)


def to_latex(markdown: str, *, title: str, documentclass: str = "IEEEtran",
             options: str = "journal") -> str:
    """Minimal, dependency-free Markdown -> LaTeX for the sections this
    pipeline produces. Anything exotic is left for the human to fix."""
    body_lines: list[str] = []
    for raw in markdown.splitlines():
        line = raw.rstrip()
        if line.startswith("# "):
            continue  # the title is set in the preamble
        if line.startswith("### "):
            body_lines.append(r"\subsection{" + _escape_latex(line[4:].strip()) + "}")
            continue
        if line.startswith("## "):
            body_lines.append(r"\section{" + _escape_latex(line[3:].strip()) + "}")
            continue
        if line.strip().startswith("**Abstract.**"):
            text = line.split("**Abstract.**", 1)[1].strip()
            body_lines.append(r"\begin{abstract}" + "\n" + _inline(text) + "\n" + r"\end{abstract}")
            continue
        if line.strip().startswith("**Keywords:**"):
            kws = line.split("**Keywords:**", 1)[1].strip().rstrip(".")
            body_lines.append(r"\begin{IEEEkeywords}" + "\n" + _inline(kws) + "\n"
                              + r"\end{IEEEkeywords}")
            continue
        body_lines.append(_inline(line))

    preamble = "\n".join([
        f"\\documentclass[{options}]{{{documentclass}}}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage{graphicx}",
        r"\usepackage{amsmath}",
        r"\usepackage{booktabs}",
        r"\usepackage{url}",
        "",
        r"\begin{document}",
        r"\title{" + _escape_latex(title) + "}",
        r"\author{\IEEEauthorblockN{Author One}\IEEEauthorblockA{Affiliation\\email@example.org}}",
        r"\maketitle",
        "",
    ])
    tail = "\n".join(["", r"\bibliographystyle{IEEEtran}",
                      r"\bibliography{references}", r"\end{document}", ""])
    return preamble + "\n".join(body_lines) + tail


def _inline(text: str) -> str:
    """Convert inline Markdown, citations and evidence markers."""
    text = EV_RE.sub("", text)                      # markers do not ship
    text = CITE_RE.sub(lambda m: r"\cite{" + m.group(1) + "}", text)
    # Protect already-converted \cite{...} while escaping the rest.
    chunks = re.split(r"(\\cite\{[^}]*\})", text)
    rebuilt = []
    for chunk in chunks:
        if chunk.startswith(r"\cite{"):
            rebuilt.append(chunk)
            continue
        chunk = _escape_latex(chunk)
        chunk = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", chunk)
        chunk = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"\\emph{\1}", chunk)
        rebuilt.append(chunk)
    out = "".join(rebuilt)
    return re.sub(r"\s{2,}", " ", out).strip()
