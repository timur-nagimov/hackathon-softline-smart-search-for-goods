"""Cached-input accounting at the evaluator's provider observation boundary."""

import pytest

from search.agent.contracts import LLMResult
from search.agent.evaluate import ObservedProvider, _operations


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
