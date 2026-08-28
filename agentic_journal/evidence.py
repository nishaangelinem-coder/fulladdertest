"""Repository evidence harvester.

The single most common failure mode of an LLM writing a paper is inventing
numbers. This module removes the opportunity: it walks the repository, extracts
every quantitative fact it can find, tags each one with a **provenance class**,
and hands the agents a registry of stable ids. The house rules then forbid any
numeric statement in the manuscript that does not cite one of these ids.

Provenance classes
------------------
``measured``           parsed out of an actual tool report committed to the repo
``modeled_reference``  a reference/expected value (literature-typical), NOT a
                       measurement - the manuscript must describe it as such
``derived``            computed here in Python from other evidence items
``artifact``           a source file, script or figure that exists in the repo
``repo_metadata``      commit, remote, tool versions

Nothing in this module calls a model.
"""

from __future__ import annotations

import ast
import math
import re
import subprocess
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterable

MEASURED = "measured"
MODELED = "modeled_reference"
DERIVED = "derived"
ARTIFACT = "artifact"
REPO_META = "repo_metadata"

_PROVENANCE_LANGUAGE = {
    MEASURED: "may be reported as a measured/synthesised result",
    MODELED: "MUST be described as a projected, reference or literature-typical "
             "value - never as a measurement produced by this study",
    DERIVED: "may be reported as a value derived from the stated inputs",
    ARTIFACT: "may be referenced as an available research artifact",
    REPO_META: "may be used in the data-availability statement",
}


@dataclass
class Evidence:
    id: str
    kind: str                 # metric | artifact | metadata
    label: str
    provenance: str
    source: str
    value: Any = None
    unit: str = ""
    group: str = ""           # e.g. the technology node
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class EvidenceRegistry:
    def __init__(self, items: Iterable[Evidence] | None = None):
        self.items: list[Evidence] = list(items or [])

    def add(self, ev: Evidence) -> Evidence:
        self.items.append(ev)
        return ev

    def by_id(self, ev_id: str) -> Evidence | None:
        return next((e for e in self.items if e.id == ev_id), None)

    def ids(self) -> list[str]:
        return [e.id for e in self.items]

    def metrics(self) -> list[Evidence]:
        return [e for e in self.items if e.kind == "metric"]

    def has_measured_metrics(self) -> bool:
        return any(e.provenance == MEASURED for e in self.metrics())

    def to_dict(self) -> dict:
        return {"items": [e.to_dict() for e in self.items]}

    # ------------------------------------------------------------------ view
    def dossier(self) -> str:
        """Markdown rendering injected into every agent's system prompt."""
        lines = ["# EVIDENCE REGISTRY (authoritative)", ""]
        lines.append(
            "Every quantitative statement in the manuscript must reference one of "
            "these evidence ids. Values not listed here do not exist for the "
            "purposes of this paper."
        )
        lines.append("")
        by_prov: dict[str, list[Evidence]] = {}
        for ev in self.items:
            by_prov.setdefault(ev.provenance, []).append(ev)
        for prov in (MEASURED, DERIVED, MODELED, ARTIFACT, REPO_META):
            group = by_prov.get(prov)
            if not group:
                continue
            lines.append(f"## provenance = {prov}")
            lines.append(f"_Usage rule: this class {_PROVENANCE_LANGUAGE[prov]}._")
            lines.append("")
            lines.append("| id | label | value | unit | group | source |")
            lines.append("|---|---|---|---|---|---|")
            for ev in group:
                value = "" if ev.value is None else ev.value
                lines.append(
                    f"| `{ev.id}` | {ev.label} | {value} | {ev.unit} | {ev.group} | `{ev.source}` |"
                )
            lines.append("")
        if not self.has_measured_metrics():
            lines.append(
                "> **CRITICAL**: this registry contains no `measured` metrics. The "
                "manuscript must not claim that PPA numbers were obtained from an "
                "executed synthesis run. Frame them as projections/reference values "
                "and state the limitation explicitly."
            )
            lines.append("")
        return "\n".join(lines)


# ---------------------------------------------------------------- harvesting
_NODE_RE = re.compile(r"^\s*\|\s*\*?\*?(\d+\s*nm)\*?\*?\s*\|")
_NUM_RE = re.compile(r"(\d+(?:\.\d+)?)")


def _mid(text: str) -> float | None:
    """Turn '10-15' / '10–15' / '12' into a representative float."""
    nums = [float(n) for n in _NUM_RE.findall(text.replace("–", "-"))]
    if not nums:
        return None
    return round(sum(nums) / len(nums), 4)


def _slug(text: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "-", text.upper()).strip("-")


def harvest(repo_root: Path, idea: dict | None = None) -> EvidenceRegistry:
    repo_root = Path(repo_root)
    reg = EvidenceRegistry()
    _harvest_tool_reports(repo_root, reg)
    _harvest_reference_tables(repo_root, reg)
    _harvest_reference_dicts(repo_root, reg)
    _harvest_artifacts(repo_root, reg, idea or {})
    _harvest_repo_metadata(repo_root, reg)
    derive_metrics(reg)
    return reg


def _harvest_tool_reports(repo_root: Path, reg: EvidenceRegistry) -> None:
    """Parse real Cadence Genus reports when they exist (they are gitignored by
    default, so a fresh clone legitimately has none)."""
    patterns = ("reports/*timing*.rpt", "reports/*power*.rpt", "reports/*area*.rpt",
                "syn/reports/*.rpt")
    for pattern in patterns:
        for path in sorted(repo_root.glob(pattern)):
            rel = str(path.relative_to(repo_root))
            node = next((n for n in re.findall(r"(\d+nm)", path.name)), "unknown")
            text = path.read_text(errors="ignore")
            m = re.search(r"data arrival time\s+([\d.]+)", text)
            if m:
                reg.add(Evidence(
                    id=f"EV-{_slug(node)}-DELAY-MEAS", kind="metric",
                    label="Critical-path delay (Genus timing report)",
                    provenance=MEASURED, source=rel,
                    value=round(float(m.group(1)) * 1000, 3), unit="ps", group=node))
            m = re.search(r"Total Power\s*[:=]?\s*([\d.eE+-]+)", text)
            if m:
                reg.add(Evidence(
                    id=f"EV-{_slug(node)}-POWER-MEAS", kind="metric",
                    label="Total power (Genus power report)",
                    provenance=MEASURED, source=rel,
                    value=float(m.group(1)), unit="W", group=node))
            m = re.search(r"Total area\s*[:=]?\s*([\d.]+)", text)
            if m:
                reg.add(Evidence(
                    id=f"EV-{_slug(node)}-AREA-MEAS", kind="metric",
                    label="Total cell area (Genus area report)",
                    provenance=MEASURED, source=rel,
                    value=float(m.group(1)), unit="um2", group=node))


_COLUMN_UNITS = [
    (re.compile(r"delay.*\(ps\)", re.I), "delay", "ps"),
    (re.compile(r"dynamic power.*\(.?W\)", re.I), "dynamic_power", "uW"),
    (re.compile(r"leakage power.*\(nW\)", re.I), "leakage_power", "nW"),
    (re.compile(r"(cell )?area.*\(.?m2?\)|area.*\(µm²\)", re.I), "area", "um2"),
]


def _harvest_reference_tables(repo_root: Path, reg: EvidenceRegistry) -> None:
    """Extract per-node rows from the markdown summary tables in reports/."""
    for md in sorted(repo_root.glob("reports/*.md")):
        rel = str(md.relative_to(repo_root))
        header: list[str] = []
        for line in md.read_text(errors="ignore").splitlines():
            if line.strip().startswith("|") and "---" not in line and not _NODE_RE.match(line):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if any(re.search(r"technolog|node", c, re.I) for c in cells):
                    header = cells
                continue
            m = _NODE_RE.match(line)
            if not m or not header:
                continue
            node = m.group(1).replace(" ", "")
            cells = [c.strip().strip("*") for c in line.strip().strip("|").split("|")]
            for idx, cell in enumerate(cells):
                if idx >= len(header) or idx == 0:
                    continue
                for pattern, metric, unit in _COLUMN_UNITS:
                    if not pattern.search(header[idx]):
                        continue
                    value = _mid(cell)
                    if value is None:
                        continue
                    ev_id = f"EV-{_slug(node)}-{_slug(metric)}-REF"
                    if reg.by_id(ev_id):
                        continue
                    reg.add(Evidence(
                        id=ev_id, kind="metric",
                        label=f"{metric.replace('_', ' ').title()} (reference range midpoint)",
                        provenance=MODELED, source=rel, value=value, unit=unit,
                        group=node, notes=f"table cell text: '{cell}'"))


def _harvest_reference_dicts(repo_root: Path, reg: EvidenceRegistry) -> None:
    """Pull the REFERENCE dict out of syn/parse_results.py without importing it."""
    path = repo_root / "syn" / "parse_results.py"
    if not path.exists():
        return
    rel = str(path.relative_to(repo_root))
    try:
        tree = ast.parse(path.read_text(errors="ignore"))
    except SyntaxError:
        return
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name) or target.id != "REFERENCE":
            continue
        try:
            table = ast.literal_eval(node.value)
        except ValueError:
            return
        units = {"delay_ps": "ps", "power_uw": "uW", "area_um2": "um2"}
        for tech, row in table.items():
            for key, value in row.items():
                metric = key.rsplit("_", 1)[0]
                ev_id = f"EV-{_slug(tech)}-{_slug(metric)}-REFPT"
                reg.add(Evidence(
                    id=ev_id, kind="metric",
                    label=f"{metric.replace('_', ' ').title()} (single reference point)",
                    provenance=MODELED, source=rel, value=value,
                    unit=units.get(key, ""), group=tech,
                    notes="hardcoded reference value used when tool reports are absent"))
        return


def _harvest_artifacts(repo_root: Path, reg: EvidenceRegistry, idea: dict) -> None:
    globs = idea.get("artifact_globs") or [
        "rtl/*.sv", "rtl/*.v", "tb/*.sv", "sim/*.sh", "sim/*.tcl",
        "syn/*.tcl", "syn/*.sdc", "syn/*.sh", "syn/*.py", "reports/*.png",
        "reports/*.pdf", "*.md",
    ]
    for pattern in globs:
        for path in sorted(repo_root.glob(pattern)):
            if not path.is_file():
                continue
            rel = str(path.relative_to(repo_root))
            reg.add(Evidence(
                id=f"EV-ART-{_slug(rel)}", kind="artifact",
                label=path.name, provenance=ARTIFACT, source=rel,
                value=f"{path.stat().st_size} bytes",
                notes=_artifact_note(path)))


def _artifact_note(path: Path) -> str:
    if path.suffix in {".sv", ".v"}:
        text = path.read_text(errors="ignore")
        mods = re.findall(r"^\s*module\s+(\w+)", text, re.M)
        assigns = len(re.findall(r"^\s*assign\s", text, re.M))
        return f"modules={','.join(mods) or 'none'}; continuous assignments={assigns}"
    if path.suffix == ".py":
        return "analysis/plotting script"
    if path.suffix in {".png", ".pdf"}:
        return "figure asset"
    return ""


def _harvest_repo_metadata(repo_root: Path, reg: EvidenceRegistry) -> None:
    def git(*args: str) -> str:
        try:
            return subprocess.run(["git", "-C", str(repo_root), *args],
                                  capture_output=True, text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""
    commit = git("rev-parse", "HEAD")
    remote = git("config", "--get", "remote.origin.url")
    if commit:
        reg.add(Evidence(id="EV-META-COMMIT", kind="metadata", label="Git commit",
                         provenance=REPO_META, source=".git", value=commit))
    if remote:
        reg.add(Evidence(id="EV-META-REMOTE", kind="metadata", label="Repository URL",
                         provenance=REPO_META, source=".git", value=remote))


# ------------------------------------------------------------------ analysis
def _node_nm(group: str) -> float | None:
    m = re.match(r"(\d+(?:\.\d+)?)\s*nm", group or "")
    return float(m.group(1)) if m else None


def _pick(reg: EvidenceRegistry, node: str, metric: str) -> Evidence | None:
    """Prefer a measured value, fall back to the reference value."""
    order = (MEASURED, DERIVED, MODELED)
    candidates = [e for e in reg.metrics()
                  if e.group == node and metric in e.id.lower().replace("_", "")]
    candidates.sort(key=lambda e: order.index(e.provenance) if e.provenance in order else 9)
    return candidates[0] if candidates else None


def derive_metrics(reg: EvidenceRegistry) -> None:
    """Compute figures of merit in Python so no model ever has to do arithmetic."""
    nodes = sorted({e.group for e in reg.metrics() if _node_nm(e.group)},
                   key=lambda g: _node_nm(g) or 0.0)
    series: dict[str, dict[str, float]] = {"delay": {}, "power": {}, "area": {}}
    for node in nodes:
        delay = _pick(reg, node, "delay")
        power = _pick(reg, node, "dynamicpower") or _pick(reg, node, "power")
        area = _pick(reg, node, "area")
        if delay and isinstance(delay.value, (int, float)):
            series["delay"][node] = float(delay.value)
        if power and isinstance(power.value, (int, float)) and power.unit == "uW":
            series["power"][node] = float(power.value)
        if area and isinstance(area.value, (int, float)):
            series["area"][node] = float(area.value)

        if node in series["delay"] and node in series["power"]:
            d, p = series["delay"][node], series["power"][node]
            reg.add(Evidence(
                id=f"EV-{_slug(node)}-PDP", kind="metric",
                label="Power-delay product (switching energy proxy)",
                provenance=DERIVED, source="agentic_journal.evidence.derive_metrics",
                value=round(p * d, 4), unit="aJ", group=node,
                notes=f"PDP = P[uW] x t[ps] = {p} x {d}"))
            reg.add(Evidence(
                id=f"EV-{_slug(node)}-EDP", kind="metric",
                label="Energy-delay product",
                provenance=DERIVED, source="agentic_journal.evidence.derive_metrics",
                value=round(p * d * d, 4), unit="aJ*ps", group=node,
                notes=f"EDP = P[uW] x t[ps]^2 = {p} x {d}^2"))
        if node in series["area"] and node in series["delay"]:
            a, d = series["area"][node], series["delay"][node]
            reg.add(Evidence(
                id=f"EV-{_slug(node)}-ADP", kind="metric",
                label="Area-delay product",
                provenance=DERIVED, source="agentic_journal.evidence.derive_metrics",
                value=round(a * d, 4), unit="um2*ps", group=node,
                notes=f"ADP = A[um2] x t[ps] = {a} x {d}"))

    # Normalisation against the largest node and a log-log scaling exponent.
    for metric, values in series.items():
        if len(values) < 2:
            continue
        baseline_node = max(values, key=lambda g: _node_nm(g) or 0.0)
        baseline = values[baseline_node]
        for node, value in values.items():
            if value <= 0 or baseline <= 0:
                continue
            reg.add(Evidence(
                id=f"EV-{_slug(node)}-{_slug(metric)}-NORM", kind="metric",
                label=f"{metric.title()} normalised to {baseline_node}",
                provenance=DERIVED, source="agentic_journal.evidence.derive_metrics",
                value=round(value / baseline, 4), unit="x", group=node,
                notes=f"{value} / {baseline} ({baseline_node} = 1.0)"))
        alpha, r2 = _loglog_fit(
            [(_node_nm(n) or 0.0, v) for n, v in values.items() if _node_nm(n)])
        if alpha is not None:
            reg.add(Evidence(
                id=f"EV-SCALING-{_slug(metric)}-EXPONENT", kind="metric",
                label=f"Least-squares scaling exponent for {metric} vs drawn node length",
                provenance=DERIVED, source="agentic_journal.evidence.derive_metrics",
                value=round(alpha, 3), unit="dimensionless", group="all-nodes",
                notes=(f"log10({metric}) = {alpha:.3f}*log10(L_nm) + c, "
                       f"R^2={r2:.4f}, n={len(values)} nodes")))


def _loglog_fit(points: list[tuple[float, float]]) -> tuple[float | None, float]:
    pts = [(math.log10(x), math.log10(y)) for x, y in points if x > 0 and y > 0]
    n = len(pts)
    if n < 2:
        return None, 0.0
    sx = sum(p[0] for p in pts)
    sy = sum(p[1] for p in pts)
    sxx = sum(p[0] * p[0] for p in pts)
    sxy = sum(p[0] * p[1] for p in pts)
    denom = n * sxx - sx * sx
    if abs(denom) < 1e-12:
        return None, 0.0
    slope = (n * sxy - sx * sy) / denom
    intercept = (sy - slope * sx) / n
    mean_y = sy / n
    ss_tot = sum((p[1] - mean_y) ** 2 for p in pts)
    ss_res = sum((p[1] - (slope * p[0] + intercept)) ** 2 for p in pts)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 1e-15 else 1.0
    return slope, r2
