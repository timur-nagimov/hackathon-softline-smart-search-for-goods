"""Cached-input accounting at the evaluator's provider observation boundary."""

import json
from dataclasses import replace

import pytest

from search.agent import evaluate as ev
from search.agent.contracts import LLMError, LLMResult
from search.agent.evaluate import ObservedProvider, _operations
from search.build import build_index, load_products


@pytest.mark.parametrize("cached_price, expected", [("0.05", 0.11), (None, 0.23), ("0", 0.07)])
@pytest.mark.parametrize("replayed", [False, True])
def test_observed_cached_usage(monkeypatch, cached_price, expected, replayed):
    monkeypatch.setenv("SEARCH_LLM_PRICE_IN_RUB_PER_1K", "0.2")
    monkeypatch.setenv("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", "0.3")
    monkeypatch.delenv("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K", raising=False)
    if cached_price is not None:
        monkeypatch.setenv("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K", cached_price)

    class Synthetic:
        name = model = "synthetic"

        def complete_json(self, **kwargs):
            return LLMResult({}, self.model, 1000, 100, 2, replayed, cached_tokens=800)

    provider = ObservedProvider(Synthetic())
    provider.complete_json()
    assert provider.results[0]["cached_tokens"] == 800
    trace = {"fast_path": False, "latency_ms": 2, "provider_results": provider.results,
             "cost_rub": 0 if replayed else expected}
    operations = _operations([trace])
    assert operations["recorded_usage_cost_rub"] == pytest.approx(expected)
    assert operations["cost_rub"] == pytest.approx(0 if replayed else expected)


def test_old_usage_without_cached_tokens(monkeypatch):
    monkeypatch.setenv("SEARCH_LLM_PRICE_IN_RUB_PER_1K", "0.2")
    monkeypatch.setenv("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", "0.3")
    monkeypatch.setenv("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K", "0.05")
    trace = {"fast_path": False, "latency_ms": 1, "provider_results": [
        {"latency_ms": 1, "prompt_tokens": 1000, "completion_tokens": 100, "cached": True}
    ]}
    assert _operations([trace])["recorded_usage_cost_rub"] == pytest.approx(0.23)


@pytest.mark.parametrize("cached_price", ["0.05", None])
def test_cli_provenance_reproduces_cached_usage(tmp_path, monkeypatch, cached_price):
    from test_agent_evaluate import StubProvider, synthetic_set

    index = tmp_path / "index"
    build_index("tests/fixtures/feed_sample.xml", index)
    b2b = synthetic_set(tmp_path, load_products(index))

    class Synthetic(StubProvider):
        def complete_json(self, **kwargs):
            return replace(super().complete_json(**kwargs), prompt_tokens=1000,
                           completion_tokens=100, cached_tokens=800)

    monkeypatch.setattr(ev, "get_provider", lambda: Synthetic())
    monkeypatch.setenv("SEARCH_LLM_PRICE_IN_RUB_PER_1K", "0.2")
    monkeypatch.setenv("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", "0.3")
    monkeypatch.delenv("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K", raising=False)
    if cached_price is not None:
        monkeypatch.setenv("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K", cached_price)
    out = tmp_path / "metrics"
    assert ev.main(["--index", str(index), "--out", str(out), "--datasets", "b2b",
                    "--b2b", str(b2b)]) == 0
    report = json.loads(out.with_suffix(".json").read_text())
    prices = report["provider"]["prices_rub_per_1k"]
    assert prices == {"IN": "0.2", "OUT": "0.3", "CACHED": cached_price or "0.2"}
    operations = report["datasets"]["b2b"]["splits"]["dev"]["systems"]["agent"]["operations"]
    per_call = 0.11 if cached_price else 0.23
    assert operations["successful_provider_responses"] > 0
    assert operations["recorded_usage_cost_rub"] == pytest.approx(
        operations["successful_provider_responses"] * per_call
    )
    assert operations["cost_rub"] == 0


@pytest.mark.parametrize("mode", ["fake", "replay"])
@pytest.mark.parametrize("bad", ["", "wrong", "-0.1", "nan", "inf"])
def test_cli_rejects_invalid_cached_price_before_measuring(monkeypatch, mode, bad):
    monkeypatch.setenv("SEARCH_LLM_PROVIDER", mode)
    monkeypatch.setenv("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K", bad)

    def refuse(*args, **kwargs):
        pytest.fail("invalid tariff must fail before loading or measuring the split")

    monkeypatch.setattr(ev, "load_products", refuse)
    monkeypatch.setattr(ev, "get_provider", refuse)
    with pytest.raises(LLMError, match="Invalid cached input price"):
        ev.main(["--index", "missing"])
