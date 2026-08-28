"""Deterministic offline responder.

Offline mode exists so the orchestration itself can be developed, tested and
demonstrated without spending tokens: every agent gets a schema-valid stub back
instead of a model response. The text is obviously synthetic - it is scaffolding
for the pipeline, never something to submit anywhere.
"""

from __future__ import annotations

import hashlib
from typing import Any

from .llm import Reply

_BANNER = "[OFFLINE STUB - no model was called]"


class OfflineResponder:
    def __init__(self) -> None:
        self.calls = 0

    def respond(self, *, role: str, user: str, schema: dict | None) -> Reply:
        self.calls += 1
        seed = hashlib.sha256(f"{role}:{len(user)}:{self.calls}".encode()).hexdigest()[:8]
        if schema is not None:
            payload = _synth(schema, role=role, seed=seed)
            import json
            text = json.dumps(payload, indent=2)
        else:
            text = _prose(role, user, seed)
        return Reply(
            text=text,
            usage={"input_tokens": 0, "output_tokens": 0,
                   "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
                   "offline": True},
        )


def _prose(role: str, user: str, seed: str) -> str:
    heading = "Section"
    for line in user.splitlines():
        if line.lower().startswith("heading:"):
            heading = line.split(":", 1)[1].strip()
            break
    return (
        f"## {heading}\n\n"
        f"{_BANNER} role={role} seed={seed}\n\n"
        "This paragraph is placeholder prose produced by the offline responder so that "
        "assembly, review routing, citation binding and LaTeX rendering can be exercised "
        "end to end. Run the pipeline without `--offline` to generate real content.\n"
    )


_ROLE_HINT = {
    "idea_analyst": "positioning",
    "methodologist": "methodology",
    "reviewer": "review",
    "integrity_auditor": "integrity",
}


def _synth(schema: dict, *, role: str, seed: str, path: str = "root") -> Any:
    t = schema.get("type")
    if "enum" in schema:
        # Prefer a benign value so the offline pipeline reaches the end.
        preferred = ("pass", "accept", "satisfied", "ready", "high", "revised_text")
        for value in schema["enum"]:
            if value in preferred:
                return value
        return schema["enum"][0]
    if t == "object":
        return {
            key: _synth(sub, role=role, seed=seed, path=f"{path}.{key}")
            for key, sub in schema.get("properties", {}).items()
        }
    if t == "array":
        item = schema.get("items", {"type": "string"})
        return [
            _synth(item, role=role, seed=seed, path=f"{path}[{i}]")
            for i in range(2)
        ]
    if t == "integer":
        return 8
    if t == "number":
        return 8.0
    if t == "boolean":
        return True
    return f"{_BANNER} {_ROLE_HINT.get(role, role)} :: {path} ({seed})"
