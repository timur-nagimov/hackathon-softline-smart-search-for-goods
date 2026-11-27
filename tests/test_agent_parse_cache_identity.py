"""Explicit cache opt-outs survive per-request provider wrappers."""

import pytest
from test_agent_parse import ASTRA_QUERY, StubProvider, llm_record

from search import project_path
from search.agent import parse
from search.agent.llm import ReplayProvider
from search.agent.parse import parse_task, provider_identity
from search.feed import parse_feed


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


@pytest.fixture(autouse=True)
def responses(monkeypatch):
    cache = parse._ResponseCache()
    monkeypatch.setattr(parse, "_responses", cache)
    return cache


class DelegatingProvider:
    def __init__(self, inner):
        self.inner = inner
        self.name, self.model = inner.name, inner.model
        self.cache_identity = provider_identity(inner)
        self.calls = 0

    def complete_json(self, **kwargs):
        self.calls += 1
        return self.inner.complete_json(**kwargs)


@pytest.mark.parametrize("opt_out", [True, False])
def test_explicit_none_disables_cache_but_missing_attribute_uses_object_identity(
    products, responses, opt_out
):
    provider = StubProvider(llm_record())
    if opt_out:
        provider.cache_identity = None
    else:
        assert not hasattr(provider, "cache_identity")
    assert (provider_identity(provider) is None) is opt_out

    for cached in (False, not opt_out):
        record, meta = parse_task(ASTRA_QUERY, products, provider=provider)
        assert record.source == "llm"
        assert meta["error"] is None
        assert meta["llm"].cached is cached

    assert len(provider.calls) == (2 if opt_out else 1)
    assert len(responses) == (0 if opt_out else 1)


@pytest.mark.parametrize("fresh_wrapper", [False, True])
def test_recording_wrapper_preserves_opt_out_and_records_each_request_text(
    products, responses, tmp_path, fresh_wrapper
):
    inner = StubProvider(llm_record())
    recording = ReplayProvider(tmp_path, inner=inner, record=True)
    wrapper = DelegatingProvider(recording)
    wrappers = []
    # These texts share a parse-cache key but must produce distinct replay files.
    texts = [ASTRA_QUERY, ASTRA_QUERY.upper()]
    for query in texts * 2:
        if fresh_wrapper:
            wrapper = DelegatingProvider(recording)
        wrappers.append(wrapper)
        assert wrapper.cache_identity is None
        assert provider_identity(wrapper) is None
        record, meta = parse_task(query, products, provider=wrapper)
        assert record.source == "llm" and meta["error"] is None

    assert sum(w.calls for w in {id(w): w for w in wrappers}.values()) == 4
    assert len(inner.calls) == 2  # Later requests reach ReplayProvider's own file cache.
    assert len(responses) == 0
    assert len(list(tmp_path.glob("*.json"))) == 2
    for query in texts:
        record, meta = parse_task(query, products, provider=ReplayProvider(tmp_path))
        assert record.source == "llm" and meta["error"] is None


def test_fresh_wrappers_around_normal_stub_share_cached_answers(products, responses):
    inner = StubProvider(llm_record())
    wrappers = [DelegatingProvider(inner) for _ in range(3)]
    for wrapper, cached in zip(wrappers, (False, True, True), strict=True):
        assert provider_identity(wrapper) == provider_identity(inner)
        record, meta = parse_task(ASTRA_QUERY, products, provider=wrapper)
        assert record.source == "llm" and meta["error"] is None
        assert meta["llm"].cached is cached
    assert [wrapper.calls for wrapper in wrappers] == [1, 0, 0]
    assert len(inner.calls) == 1
    assert len(responses) == 1
