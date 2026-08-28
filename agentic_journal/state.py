"""Resumable run state.

A manuscript run is long (tens of model calls). Every stage writes its output to
disk and records completion in ``state.json`` so an interrupted run resumes
where it stopped instead of re-paying for finished work.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Iterable


class RunState:
    def __init__(self, run_dir: Path, idea_id: str):
        self.run_dir = Path(run_dir)
        self.idea_id = idea_id
        self.artifacts_dir = self.run_dir / "artifacts"
        self.state_path = self.run_dir / "state.json"
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, Any] = {
            "idea_id": idea_id,
            "created_at": time.time(),
            "stages": {},
            "meta": {},
            "usage": {"calls": 0, "input_tokens": 0, "output_tokens": 0,
                      "cache_read_tokens": 0, "cache_write_tokens": 0,
                      "estimated_cost_usd": 0.0},
        }
        if self.state_path.exists():
            try:
                self._data.update(json.loads(self.state_path.read_text()))
            except json.JSONDecodeError:
                pass

    # ---------------------------------------------------------------- stages
    def is_done(self, stage: str) -> bool:
        return self._data["stages"].get(stage, {}).get("status") == "done"

    def mark_done(self, stage: str, summary: str = "") -> None:
        self._data["stages"][stage] = {
            "status": "done",
            "summary": summary,
            "finished_at": time.time(),
        }
        self.flush()

    def mark_failed(self, stage: str, error: str) -> None:
        self._data["stages"][stage] = {
            "status": "failed",
            "error": error,
            "finished_at": time.time(),
        }
        self.flush()

    def stages(self) -> dict:
        return dict(self._data["stages"])

    # ------------------------------------------------------------- artifacts
    def artifact_path(self, name: str) -> Path:
        return self.artifacts_dir / name

    def write_json(self, name: str, obj: Any) -> Path:
        path = self.artifact_path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True))
        return path

    def read_json(self, name: str, default: Any = None) -> Any:
        path = self.artifact_path(name)
        if not path.exists():
            return default
        return json.loads(path.read_text())

    def write_text(self, name: str, text: str) -> Path:
        path = self.artifact_path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def read_text(self, name: str, default: str = "") -> str:
        path = self.artifact_path(name)
        return path.read_text() if path.exists() else default

    def list_artifacts(self) -> Iterable[Path]:
        return sorted(p for p in self.artifacts_dir.rglob("*") if p.is_file())

    # ------------------------------------------------------------------ meta
    def set_meta(self, key: str, value: Any) -> None:
        self._data["meta"][key] = value
        self.flush()

    def get_meta(self, key: str, default: Any = None) -> Any:
        return self._data["meta"].get(key, default)

    # ----------------------------------------------------------------- usage
    def add_usage(self, usage: dict) -> None:
        acc = self._data["usage"]
        acc["calls"] += 1
        for k_src, k_dst in (
            ("input_tokens", "input_tokens"),
            ("output_tokens", "output_tokens"),
            ("cache_read_input_tokens", "cache_read_tokens"),
            ("cache_creation_input_tokens", "cache_write_tokens"),
        ):
            acc[k_dst] += int(usage.get(k_src, 0) or 0)
        acc["estimated_cost_usd"] = round(self._estimate_cost(acc), 4)
        self.flush()

    @staticmethod
    def _estimate_cost(acc: dict) -> float:
        """Rough USD estimate at Claude Opus 5 list prices ($5/$25 per MTok).

        Cache reads bill at ~0.1x input, cache writes at ~1.25x input.
        """
        inp = acc["input_tokens"] / 1e6 * 5.0
        out = acc["output_tokens"] / 1e6 * 25.0
        cread = acc["cache_read_tokens"] / 1e6 * 0.5
        cwrite = acc["cache_write_tokens"] / 1e6 * 6.25
        return inp + out + cread + cwrite

    def usage(self) -> dict:
        return dict(self._data["usage"])

    # ------------------------------------------------------------------ disk
    def flush(self) -> None:
        self.state_path.write_text(json.dumps(self._data, indent=2, sort_keys=True))
