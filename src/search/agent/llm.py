"""Opt-in JSON LLM providers and portable, credential-free record/replay files."""

import asyncio
import hashlib
import json
import math
import os
import tempfile
import time
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import httpx

from search import project_path
from search.agent.contracts import (
    TASK_RECORD_JSON_SCHEMA,
    LLMError,
    LLMResult,
    Provider,
    _schema_errors,
    validate_llm_record,
)


def _canonical(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def _validate(data: Any, schema: dict) -> None:
    # Use the same schema vocabulary and semantic checks as the shared agent contracts.
    errors = _schema_errors(data, schema, "")
    if schema == TASK_RECORD_JSON_SCHEMA:
        errors += validate_llm_record(data)
    if not isinstance(data, dict) or errors:
        raise LLMError("LLM output does not match the requested schema")
    _canonical(data)


def _positive(value: float, label: str, *, zero: bool = False) -> float:
    try:
        number = float(value)
    except (ValueError, TypeError):
        raise LLMError(f"Invalid {label}") from None
    if not math.isfinite(number) or number < 0 or (number == 0 and not zero):
        raise LLMError(f"Invalid {label}")
    return number


def cost_rub(result: LLMResult, price_in: float, price_out: float) -> float:
    """Incremental API spend; replay hits retain usage but incur no new charge."""
    price_in = _positive(price_in, "input price", zero=True)
    price_out = _positive(price_out, "output price", zero=True)
    if result.cached:
        return 0.0
    return (result.prompt_tokens * price_in + result.completion_tokens * price_out) / 1000


class OpenAICompatibleProvider:
    name = "openai"

    def __init__(
        self,
        url: str,
        model: str,
        api_key: str,
        price_in_rub_per_1k: float = 0.0,
        price_out_rub_per_1k: float = 0.0,
        *,
        timeout_s: float = 3.0,
    ):
        self.url = url.rstrip("/") + "/chat/completions"
        self.model = model
        self._api_key = api_key
        self.timeout_s = _positive(timeout_s, "timeout")
        self.price_in_rub_per_1k = _positive(price_in_rub_per_1k, "input price", zero=True)
        self.price_out_rub_per_1k = _positive(price_out_rub_per_1k, "output price", zero=True)

    async def _complete(self, system: str, user: str, schema: dict, timeout_s: float) -> LLMResult:
        started = time.monotonic()
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": system + "\nReturn only a JSON object matching "
                    "this JSON schema:\n" + _canonical(schema),
                },
                {"role": "user", "content": user},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "agent_response",
                    "strict": True,
                    "schema": schema,
                },
            },
        }
        try:
            # One wall-clock deadline covers connection, body reads and format negotiation.
            async with asyncio.timeout(timeout_s):
                async with httpx.AsyncClient(timeout=timeout_s, trust_env=False) as client:
                    for attempt in range(2):
                        response = await client.post(
                            self.url,
                            json=payload,
                            headers={"Authorization": "Bearer " + self._api_key},
                        )
                        if attempt == 0 and response.status_code in (400, 422):
                            detail = response.text.lower()
                            if "json_schema" in detail or "response_format" in detail:
                                payload["response_format"] = {"type": "json_object"}
                                continue
                        response.raise_for_status()
                        body = response.json()
                        choice = body["choices"][0]
                        if choice.get("finish_reason") not in (None, "stop"):
                            raise LLMError("LLM output is incomplete or refused")
                        data = json.loads(choice["message"]["content"])
                        _validate(data, schema)
                        usage = body.get("usage", {})
                        counts = [usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)]
                        if any(type(n) is not int or n < 0 for n in counts):
                            raise LLMError("Invalid LLM token usage")
                        result = LLMResult(
                            data, self.model, *counts, (time.monotonic() - started) * 1000, False
                        )
                        # A gateway must never smuggle our credential into a replay file.
                        if self._api_key and self._api_key in _canonical(asdict(result)):
                            raise LLMError("LLM output contains a credential")
                        return result
        except (TimeoutError, httpx.TimeoutException):
            raise LLMError("LLM request timed out") from None
        except (
            httpx.HTTPError,
            httpx.InvalidURL,
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            AttributeError,
        ):
            raise LLMError("LLM request failed or returned invalid JSON") from None
        raise LLMError("LLM request failed")

    def complete_json(
        self, *, system: str, user: str, schema: dict, timeout_s: float | None = None
    ) -> LLMResult:
        timeout = min(
            self.timeout_s, _positive(self.timeout_s if timeout_s is None else timeout_s, "timeout")
        )

        def run():
            return asyncio.run(self._complete(system, user, schema, timeout))

        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return run()
        # The protocol is synchronous, including when called from an async application.
        with ThreadPoolExecutor(max_workers=1) as executor:
            return executor.submit(run).result()


class ReplayProvider:
    name = "replay"

    def __init__(self, replay_dir: str | Path, inner: Provider | None = None, record: bool = False):
        self.replay_dir = project_path(replay_dir)
        self.inner = inner
        self.record = record
        self.model = inner.model if inner else "replay"

    def complete_json(
        self, *, system: str, user: str, schema: dict, timeout_s: float = 3.0
    ) -> LLMResult:
        request = {"system": system, "user": user, "schema": schema}
        try:
            key = hashlib.sha256(_canonical(request).encode("utf-8")).hexdigest()
            path = self.replay_dir / (key + ".json")
            if path.exists():
                stored = json.loads(path.read_text(encoding="utf-8"))
                if stored["request"] != request:
                    raise LLMError("Replay request does not match its key")
                result = LLMResult(**stored["response"])
                _validate(result.data, schema)
                if (
                    not isinstance(result.model, str)
                    or not result.model
                    or type(result.latency_ms) not in (int, float)
                    or not math.isfinite(result.latency_ms)
                    or result.latency_ms < 0
                    or type(result.cached) is not bool
                ):
                    raise LLMError("Invalid replay metadata")
                if any(
                    type(n) is not int or n < 0
                    for n in (result.prompt_tokens, result.completion_tokens)
                ):
                    raise LLMError("Invalid replay token usage")
                return replace(result, cached=True)
            if self.inner is None:
                raise LLMError("No recorded LLM response for this request")
            result = self.inner.complete_json(
                system=system, user=user, schema=schema, timeout_s=timeout_s
            )
            _validate(result.data, schema)
            if self.record:
                content = (
                    json.dumps(
                        {"request": request, "response": asdict(result)},
                        ensure_ascii=False,
                        indent=2,
                        allow_nan=False,
                    )
                    + "\n"
                )
                secret = getattr(self.inner, "_api_key", "")
                if secret and secret in content:
                    raise LLMError("Replay request or response contains a credential")
                self.replay_dir.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(
                    mode="w", encoding="utf-8", dir=self.replay_dir, delete=False
                ) as output:
                    temporary = Path(output.name)
                    try:
                        output.write(content)
                        output.flush()
                        temporary.replace(path)
                    finally:
                        temporary.unlink(missing_ok=True)
            return result
        except (OSError, ValueError, TypeError, KeyError):
            raise LLMError("Cannot read or write LLM replay") from None


class FakeProvider:
    """Map exact user strings to objects, or call responses(system=, user=, schema=)."""

    name = "fake"
    model = "fake"

    def __init__(self, responses: dict[str, dict] | Callable):
        self.responses = responses

    def complete_json(
        self, *, system: str, user: str, schema: dict, timeout_s: float = 3.0
    ) -> LLMResult:
        try:
            data = (
                self.responses(system=system, user=user, schema=schema)
                if callable(self.responses)
                else self.responses[user]
            )
            data = json.loads(_canonical(data))
            _validate(data, schema)
            return LLMResult(data, self.model, 0, 0, 0.0, False)
        except (KeyError, TypeError, ValueError):
            raise LLMError("No valid fake response for this request") from None


def get_provider(env: Mapping[str, str] = os.environ) -> Provider | None:
    kind = env.get("SEARCH_LLM_PROVIDER", "none").lower()
    if kind == "none":
        return None
    replay_dir = env.get("SEARCH_LLM_REPLAY_DIR", "knowledge/agent_replay")
    if kind == "replay":
        return ReplayProvider(replay_dir)
    if kind != "openai":
        raise LLMError("Unknown SEARCH_LLM_PROVIDER")
    if not all(
        env.get(key) for key in ("SEARCH_LLM_URL", "SEARCH_LLM_MODEL", "SEARCH_LLM_API_KEY")
    ):
        raise LLMError("OpenAI-compatible provider requires URL, model and API key")
    provider = OpenAICompatibleProvider(
        env["SEARCH_LLM_URL"],
        env["SEARCH_LLM_MODEL"],
        env["SEARCH_LLM_API_KEY"],
        _positive(env.get("SEARCH_LLM_PRICE_IN_RUB_PER_1K", "0"), "input price", zero=True),
        _positive(env.get("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", "0"), "output price", zero=True),
        timeout_s=_positive(env.get("SEARCH_LLM_TIMEOUT_S", "3"), "timeout"),
    )
    record = env.get("SEARCH_LLM_RECORD") == "1"
    if record or "SEARCH_LLM_REPLAY_DIR" in env:
        return ReplayProvider(replay_dir, provider, record)
    return provider
