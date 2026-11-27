"""The final judge's vetoes remove products from the ready kit as well as from the cards."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from test_agent_loop import ASTRA_QUERY, ASTRA_RECORD, ROOT, StubProvider  # noqa: E402

from search.agent import loop  # noqa: E402
from search.agent.loop import agent_search  # noqa: E402
from search.agent.parse import clear_response_cache  # noqa: E402
from search.feed import parse_feed  # noqa: E402

OS_KEY, CRYPTO_KEY, REMOTE_KEY = "group:121231", "group:22268", "group:360667"


@pytest.fixture(scope="module")
def products():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


@pytest.fixture(autouse=True)
def roomy(monkeypatch):
    clear_response_cache()
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 60.0)
    yield
    clear_response_cache()


def keys(result):
    return [card["product_key"] for card in result.bundle]


def test_vetoed_product_leaves_the_kit_but_other_components_stay(products):
    provider = StubProvider(ASTRA_RECORD, reject={OS_KEY})
    result = agent_search(ASTRA_QUERY, products, provider=provider)
    assert OS_KEY not in keys(result)
    assert {CRYPTO_KEY, REMOTE_KEY} <= set(keys(result))
    assert OS_KEY not in {card.product_key for card in result.cards}
    assert any(r.product_key == OS_KEY for r in result.trace.rejected)
    assert [kind for kind, _ in provider.calls] == ["parse", "judge"]
    assert result.trace.llm_calls <= 2
    # The emptied role is named in the trace and in the remaining components.
    assert any("«основа»" in note and "не закрыта" in note for note in result.trace.notes)
    assert all("«основа»" in card["caveat"] for card in result.bundle)


def test_non_vetoing_judges_leave_the_kit_unchanged(products):
    baseline = agent_search(ASTRA_QUERY, products)
    for provider in (None, StubProvider(ASTRA_RECORD), StubProvider(ASTRA_RECORD, reject={"x"})):
        clear_response_cache()
        result = agent_search(ASTRA_QUERY, products, provider=provider)
        assert result.bundle == baseline.bundle


def test_veto_of_a_product_outside_the_kit_keeps_the_kit(products):
    baseline = agent_search(ASTRA_QUERY, products, provider=StubProvider(ASTRA_RECORD))
    clear_response_cache()
    other = next(c.product_key for c in baseline.cards if c.product_key not in keys(baseline))
    provider = StubProvider(ASTRA_RECORD, reject={other})
    result = agent_search(ASTRA_QUERY, products, provider=provider)
    assert result.bundle == baseline.bundle
