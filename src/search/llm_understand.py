"""Optional LLM query structuring with validated cache and rules fallback."""

from __future__ import annotations

import hashlib
import json
import math
import os
import queue
import re
import tempfile
import threading
import unicodedata
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx

from search import project_path

SCHEMA_VERSION = "1"
# Misbehaving providers cannot accumulate an unbounded number of background calls.
_PROVIDER_SLOTS = threading.BoundedSemaphore(4)
_TEXT = {"type": "string", "minLength": 1}
_COUNT = {"type": "integer", "minimum": 1}
QUERY_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "additionalProperties": False,
    "required": ["intent", "constraints", "source", "provider", "model"],
    "properties": {
        "intent": {"enum": [
            "product", "vendor", "hardware_category", "software_category", "task",
        ]},
        "category": _TEXT,
        "vendor": _TEXT,
        "product": _TEXT,
        "constraints": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "version": _TEXT,
                "year": _COUNT,
                "duration_months": _COUNT,
                "users": _COUNT,
                "devices": _COUNT,
                "os": {"type": "array", "items": _TEXT, "minItems": 1},
                "license_type": {"enum": ["new", "renewal"]},
            },
        },
        "source": {"const": "llm"},
        "provider": _TEXT,
        "model": _TEXT,
    },
}


class Provider(Protocol):
    """Providers return a structure or strict JSON without provenance fields."""

    name: str
    model: str

    def structure(self, query: str, *, timeout_s: float) -> dict | str: ...


def _valid(value: Any, schema: dict) -> bool:
    """Validate the exact JSON Schema vocabulary above, without type coercion."""
    if "const" in schema and value != schema["const"]:
        return False
    if "enum" in schema and value not in schema["enum"]:
        return False
    match schema.get("type"):
        case "object":
            if not isinstance(value, dict):
                return False
            properties = schema["properties"]
            return (
                set(schema.get("required", ())) <= value.keys()
                and value.keys() <= properties.keys()
                and all(_valid(v, properties[k]) for k, v in value.items())
            )
        case "string":
            return isinstance(value, str) and len(value.strip()) >= schema.get("minLength", 0)
        case "integer":
            return type(value) is int and value >= schema.get("minimum", 0)
        case "array":
            return (
                isinstance(value, list)
                and len(value) >= schema.get("minItems", 0)
                and all(_valid(v, schema["items"]) for v in value)
            )
    return True


def _reject_constant(value: str) -> None:
    raise ValueError("Non-JSON numeric constant")


def _load(text: str) -> Any:
    return json.loads(text, parse_constant=_reject_constant)


class _HTTPProvider:
    name = "openai-compatible"

    def __init__(self, url: str, model: str, key: str):
        self.url, self.model, self._key = url, model, key

    def structure(self, query: str, *, timeout_s: float) -> str:
        with httpx.Client(timeout=timeout_s, follow_redirects=False, trust_env=False) as client:
            response = client.post(
                self.url,
                headers={"Authorization": f"Bearer {self._key}"},
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": (
                            "Extract only explicitly stated requirements. Return JSON with intent, "
                            "constraints and optional category, vendor, product. Omit provenance "
                            "source/provider/model; the caller adds them. The final schema is: "
                            + json.dumps(QUERY_SCHEMA, ensure_ascii=False)
                        )},
                        {"role": "user", "content": query},
                    ],
                    "response_format": {"type": "json_object"},
                },
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]


def _environment_provider() -> Provider | None:
    name, url, model, key = (
        os.environ.get(f"SEARCH_LLM_{part}", "").strip()
        for part in ("PROVIDER", "URL", "MODEL", "API_KEY")
    )
    if name != "openai-compatible" or not all((url, model, key)):
        return None
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return None
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        return None
    return _HTTPProvider(url, model, key)


def _normalize(query: str) -> str:
    # Preserve punctuation: version 5.0 and 50 must not share a cache entry.
    text = unicodedata.normalize("NFKC", query).casefold().replace("ё", "е")
    return re.sub(r"\s+", " ", text).strip()


def _write_cache(path: Path, result: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False,
        ) as stream:
            temporary = Path(stream.name)
            json.dump(result, stream, ensure_ascii=False, allow_nan=False)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def structure_query(
    query: str, *, provider: Provider | None = None,
    cache_dir: str | Path | None = None, timeout_s: float = 3.0,
) -> dict | None:
    """Return validated requirements or None; never propagate provider/cache errors.

    A daemon bounds caller latency even for a misbehaving injected provider. Only
    the caller writes the cache, so a timed-out worker cannot publish late results.
    """
    try:
        if not isinstance(query, str) or not query.strip():
            return None
        if isinstance(timeout_s, bool) or not math.isfinite(timeout_s) or timeout_s <= 0:
            return None
        provider = provider if provider is not None else _environment_provider()
        if provider is None:
            return None
        metadata = {"source": "llm", "provider": provider.name, "model": provider.model}
        secret = os.environ.get("SEARCH_LLM_API_KEY", "").strip()

        def acceptable(result: Any) -> bool:
            return (
                _valid(result, QUERY_SCHEMA)
                and all(result[k] == v for k, v in metadata.items())
                and (not secret or secret not in json.dumps(result, ensure_ascii=False))
            )

        normalized = _normalize(query)
        cache_key = json.dumps([provider.name, provider.model, normalized, SCHEMA_VERSION])
        path = Path(cache_dir) if cache_dir is not None else project_path("data/cache/llm")
        path /= hashlib.sha256(cache_key.encode()).hexdigest() + ".json"
        try:
            cached = _load(path.read_text(encoding="utf-8"))
            if acceptable(cached):
                return cached
        except (OSError, ValueError, TypeError):
            pass

        slots = _PROVIDER_SLOTS
        if not slots.acquire(blocking=False):
            return None
        completed: queue.Queue = queue.Queue(maxsize=1)

        def invoke() -> None:
            try:
                raw = provider.structure(normalized, timeout_s=timeout_s)
                result = _load(raw) if isinstance(raw, str) else raw
                if not isinstance(result, dict) or result.keys() & metadata.keys():
                    completed.put(None)
                    return
                result = {**result, **metadata}
                completed.put(result if acceptable(result) else None)
            except Exception:
                completed.put(None)
            finally:
                slots.release()

        try:
            threading.Thread(target=invoke, daemon=True, name="llm-structure").start()
        except Exception:
            slots.release()
            return None
        try:
            result = completed.get(timeout=timeout_s)
        except queue.Empty:
            return None
        if result is not None:
            try:
                _write_cache(path, result)
            except OSError:
                pass
        return result
    except Exception:
        return None
