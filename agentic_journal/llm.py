"""Thin, opinionated wrapper around the Anthropic Messages API.

Responsibilities
----------------
* one place that knows the model id, thinking mode and effort per role;
* prompt-cache-friendly request shaping (stable blocks first, volatile last);
* structured JSON output via ``output_config.format``;
* streaming for long prose so large ``max_tokens`` values never hit HTTP
  timeouts;
* a usage ledger so a run can report what it cost;
* an offline mode that returns deterministic stubs, letting the whole pipeline
  be exercised (and tested in CI) without an API key.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Callable

from .config import Config

# Enabling the server-side refusal fallback is cheap insurance for long
# unattended runs: a single classifier refusal mid-pipeline would otherwise
# abort a manuscript that is dozens of calls deep.
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class LLMError(RuntimeError):
    pass


@dataclass
class Reply:
    text: str
    usage: dict
    stop_reason: str = "end_turn"
    request_id: str | None = None

    def json(self) -> Any:
        """Parse the reply as JSON, tolerating a stray code fence."""
        text = self.text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text
            text = text.rsplit("```", 1)[0]
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:  # pragma: no cover - defensive
            start, end = text.find("{"), text.rfind("}")
            if start != -1 and end > start:
                return json.loads(text[start:end + 1])
            raise LLMError(f"agent did not return valid JSON: {exc}") from exc


class LLM:
    """Model access for every agent in the pipeline."""

    def __init__(self, cfg: Config, on_usage: Callable[[dict], None] | None = None):
        self.cfg = cfg
        self.on_usage = on_usage
        self._client = None
        self._warned_no_fallback = False
        self._offline_responder = None
        if cfg.offline:
            from .offline import OfflineResponder
            self._offline_responder = OfflineResponder()

    # ------------------------------------------------------------------ init
    @property
    def client(self):
        if self._client is None:
            try:
                import anthropic
            except ImportError as exc:  # pragma: no cover
                raise LLMError(
                    "The 'anthropic' package is required for live runs.\n"
                    "  pip install anthropic\n"
                    "Or run the pipeline offline:  --offline"
                ) from exc
            # The SDK resolves ANTHROPIC_API_KEY, ANTHROPIC_AUTH_TOKEN or an
            # `ant auth login` profile on its own - never hardcode a key here.
            self._client = anthropic.Anthropic(max_retries=4, timeout=900.0)
        return self._client

    # ------------------------------------------------------------- interface
    def prose(
        self,
        *,
        role: str,
        stable_system: str,
        role_system: str,
        dossier: str = "",
        user: str,
        max_tokens: int | None = None,
    ) -> Reply:
        """Long-form generation. Streams, so big max_tokens is safe."""
        return self._call(
            role=role,
            stable_system=stable_system,
            role_system=role_system,
            dossier=dossier,
            user=user,
            max_tokens=max_tokens or self.cfg.max_tokens_prose,
            schema=None,
            stream=True,
        )

    def structured(
        self,
        *,
        role: str,
        stable_system: str,
        role_system: str,
        schema: dict,
        dossier: str = "",
        user: str,
        max_tokens: int | None = None,
    ) -> Any:
        """Schema-constrained generation; returns parsed JSON."""
        reply = self._call(
            role=role,
            stable_system=stable_system,
            role_system=role_system,
            dossier=dossier,
            user=user,
            max_tokens=max_tokens or self.cfg.max_tokens_json,
            schema=schema,
            stream=False,
        )
        return reply.json()

    # -------------------------------------------------------------- internals
    def _system_blocks(self, stable_system: str, role_system: str, dossier: str) -> list[dict]:
        """Order matters: caching is a prefix match, so the byte-identical
        house rules come first and carry the cache breakpoint, the evidence
        dossier (stable within a run) carries the second, and only the user
        turn varies between calls."""
        blocks: list[dict] = [{
            "type": "text",
            "text": stable_system,
            "cache_control": {"type": "ephemeral", "ttl": "1h"},
        }]
        if dossier:
            blocks.append({
                "type": "text",
                "text": dossier,
                "cache_control": {"type": "ephemeral", "ttl": "1h"},
            })
        blocks.append({"type": "text", "text": role_system})
        return blocks

    def _call(
        self,
        *,
        role: str,
        stable_system: str,
        role_system: str,
        dossier: str,
        user: str,
        max_tokens: int,
        schema: dict | None,
        stream: bool,
    ) -> Reply:
        if self._offline_responder is not None:
            reply = self._offline_responder.respond(role=role, user=user, schema=schema)
            self._record(reply.usage)
            return reply

        kwargs: dict[str, Any] = {
            "model": self.cfg.model,
            "max_tokens": max_tokens,
            "system": self._system_blocks(stable_system, role_system, dossier),
            "messages": [{"role": "user", "content": user}],
            "thinking": {"type": "adaptive"},
            "output_config": {"effort": self.cfg.effort_for(role)},
            "betas": [FALLBACK_BETA],
            "fallbacks": "default",
        }
        if schema is not None:
            kwargs["output_config"]["format"] = {"type": "json_schema", "schema": schema}

        started = time.time()
        message = self._send(kwargs, stream=stream)

        if message.stop_reason == "refusal":  # pragma: no cover - rare
            detail = getattr(message, "stop_details", None)
            raise LLMError(
                f"[{role}] request was declined by safety classifiers "
                f"({getattr(detail, 'category', 'unknown')}). Rephrase the idea spec."
            )
        if message.stop_reason == "max_tokens":
            raise LLMError(
                f"[{role}] output hit max_tokens ({max_tokens}); "
                "split the section or raise max_tokens_prose."
            )

        text = "".join(b.text for b in message.content if b.type == "text")
        usage = message.usage.to_dict() if hasattr(message.usage, "to_dict") else dict(message.usage)
        usage["elapsed_s"] = round(time.time() - started, 2)
        self._record(usage)
        return Reply(
            text=text,
            usage=usage,
            stop_reason=message.stop_reason or "end_turn",
            request_id=getattr(message, "_request_id", None),
        )

    def _send(self, kwargs: dict, *, stream: bool):
        """Issue the request, degrading gracefully on an SDK that predates the
        server-side refusal fallback rather than failing the whole run."""
        try:
            if stream:
                with self.client.beta.messages.stream(**kwargs) as s:
                    return s.get_final_message()
            return self.client.beta.messages.create(**kwargs)
        except TypeError as exc:
            if "fallbacks" not in kwargs:
                raise
            kwargs = {k: v for k, v in kwargs.items() if k not in ("fallbacks", "betas")}
            if not self._warned_no_fallback:
                self._warned_no_fallback = True
                print(f"    ! installed anthropic SDK rejected the refusal-fallback "
                      f"parameters ({exc}); continuing without them.")
            if stream:
                with self.client.beta.messages.stream(**kwargs) as s:
                    return s.get_final_message()
            return self.client.beta.messages.create(**kwargs)

    def _record(self, usage: dict) -> None:
        if self.on_usage:
            self.on_usage(usage)


def credentials_available() -> bool:
    """True when a live run has some chance of authenticating."""
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return True
    cfg_dir = os.path.expanduser("~/.config/anthropic")
    return os.path.isdir(cfg_dir) and bool(os.listdir(cfg_dir))
