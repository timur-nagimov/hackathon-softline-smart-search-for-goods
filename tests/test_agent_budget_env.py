import pytest

from search.agent import budget, verify

VARS = {
    "SEARCH_AGENT_WALL_BUDGET_S": (budget.wall_budget_s, 4.0),
    "SEARCH_AGENT_PARSE_TIMEOUT_S": (budget.parse_timeout_s, 3.0),
    "SEARCH_AGENT_JUDGE_TIMEOUT_S": (budget.judge_timeout_s, 3.0),
}


@pytest.mark.parametrize("name", VARS)
def test_defaults_unchanged_and_env_read_at_call_time(monkeypatch, name):
    func, default = VARS[name]
    monkeypatch.delenv(name, raising=False)
    assert func() == default
    monkeypatch.setenv(name, "10")
    assert func() == 10.0
    monkeypatch.setenv(name, "")
    assert func() == default


@pytest.mark.parametrize("name", VARS)
@pytest.mark.parametrize("bad", ["abc", "0", "-1", "inf", "nan"])
def test_invalid_value_names_variable(monkeypatch, name, bad):
    monkeypatch.setenv(name, bad)
    with pytest.raises(ValueError, match=name):
        VARS[name][0]()


class _Record:
    def to_dict(self):
        return {}


class _Provider:
    def __init__(self):
        self.timeouts = []

    def complete_json(self, *, system, user, schema, timeout_s):
        self.timeouts.append(timeout_s)
        raise RuntimeError("stop")


ITEMS = [{"product_key": "group:1", "title": "t"}]


def test_judge_uses_default_and_env_timeout(monkeypatch):
    provider = _Provider()
    monkeypatch.delenv("SEARCH_AGENT_JUDGE_TIMEOUT_S", raising=False)
    verify._judge(_Record(), ITEMS, provider)
    monkeypatch.setenv("SEARCH_AGENT_JUDGE_TIMEOUT_S", "5")
    verify._judge(_Record(), ITEMS, provider)
    assert provider.timeouts == [3.0, 5.0]


@pytest.mark.parametrize("bad", ["abc", "0", "-1"])
def test_judge_invalid_env_fails(monkeypatch, bad):
    monkeypatch.setenv("SEARCH_AGENT_JUDGE_TIMEOUT_S", bad)
    with pytest.raises(ValueError, match="SEARCH_AGENT_JUDGE_TIMEOUT_S"):
        verify._judge(_Record(), ITEMS, _Provider())
