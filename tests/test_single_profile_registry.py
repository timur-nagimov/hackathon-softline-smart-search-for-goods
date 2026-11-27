"""One synthetic profile registry: /search?context= and the agent share ids, labels, defaults."""

import subprocess

import httpx
import pytest
from fastapi.testclient import TestClient

from search import api, project_path
from search.agent import parse
from search.agent.contracts import TaskRecord
from search.agent.profiles import apply_profile
from search.agent.profiles import load_profiles as agent_profiles
from search.context import load_profiles
from search.feed import parse_feed

SHIPPED = ["gov", "smb", "enterprise"]
OLD_IDS = ["smallwindowsbusiness", "linuxprocurement", "manageddevices"]
NOTICE = "Демонстрационный профиль, синтетические данные"
# Joined at runtime so that grepping the tree for the retired name finds no live reference.
RETIRED = "demo_context_" + "profiles.json"
# Frozen evidence: tree-hash manifests of past revisions (their own SHA-256 is verified
# elsewhere) and dated QA archives. They record history, they do not read the file.
FROZEN_EVIDENCE = [
    "docs/alternative-purchase-terms/review-fix/before.manifest.json",
    "docs/alternative-purchase-terms/review-fix/after.manifest.json",
    "docs/negation-punctuation-evidence/comparison.json",
    "docs/negation-punctuation-transfer/payload/comparison.json.blob",
    "docs/qa/",
]
QUERIES = ["антивирус", "офис", "astra linux", "фыекф дштгч", "антивирус на 25 пользователей"]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("SEARCH_LLM_PROVIDER", "none")
    monkeypatch.delenv("SEARCH_LLM_API_KEY", raising=False)
    monkeypatch.delenv("SEARCH_BUSINESS_EVENTS", raising=False)
    parse.clear_response_cache()

    def forbidden(*args, **kwargs):
        pytest.fail("Profile checks must not call the external network")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", forbidden)


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


@pytest.fixture
def client(products):
    with TestClient(api.create_app(products=products)) as current:
        yield current


def search(client, query, profile=None):
    params = {"q": query} if profile is None else {"q": query, "context": profile}
    response = client.get("/search", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def agent(client, query, profile=None):
    params = {"q": query} if profile is None else {"q": query, "profile": profile}
    response = client.get("/agent/search", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def as_context(defaults):
    """Agent constraint defaults in apply_context's applied_preferences shape."""
    return {name: [value] if name == "os" else value for name, value in defaults.items()}


def test_a1_context_reads_the_agent_registry():
    registry = agent_profiles()
    profiles = load_profiles()
    assert list(profiles) == list(registry) == SHIPPED
    for profile_id, profile in profiles.items():
        source = registry[profile_id]
        assert profile["id"] == source["id"] == profile_id
        assert profile["label"] == source["label"]
        assert profile["synthetic"] is source["synthetic"] is True
        defaults = {name: default["value"] for name, default in source["defaults"].items()}
        mapped = {"preferred_os" if name == "os" else name: value
                  for name, value in as_context(defaults).items()}
        assert {k: v for k, v in profile.items() if k not in {
            "schema_version", "id", "label", "synthetic"
        }} == mapped
    # The agent's own profile application fills exactly the defaults /search applies.
    for profile_id in SHIPPED:
        record = apply_profile(TaskRecord(query="антивирус", intent="category"), profile_id)
        filled = {
            path.removeprefix("constraints."): note["value"]
            for path, note in record.profile_defaults.items()
            if path.startswith("constraints.")
        }
        expected = {k: v for k, v in profiles[profile_id].items() if k in {"users", "devices"}}
        assert filled == expected


@pytest.mark.parametrize("profile", SHIPPED)
def test_a1_search_and_agent_endpoints_apply_same_defaults_and_labels(client, profile):
    registry = agent_profiles()
    listed = client.get("/agent/profiles").json()
    context = search(client, "антивирус", profile)["context"]
    result = agent(client, "антивирус", profile)
    plain = agent(client, "антивирус")["trace"]["understood"]["constraints"]
    understood = result["trace"]["understood"]
    # Constraints the profile filled in, beyond what the query itself states.
    filled = {
        name: value for name, value in understood["constraints"].items()
        if value is not None and plain[name] is None
    }
    defaults = {name: default["value"] for name, default in registry[profile]["defaults"].items()}
    assert filled == defaults
    assert context["applied_preferences"] == as_context(defaults)
    assert context["ignored_preferences"] == {}
    for name, value in defaults.items():
        note = f"Синтетическое допущение профиля {profile}: constraints.{name} = {value}."
        assert any(line.startswith(note) for line in result["trace"]["notes"])
    assert context["profile_id"] == result["profile"] == understood["segment"] == profile
    assert context["label"] == listed[profile]["label"] == registry[profile]["label"]
    assert context["synthetic"] is listed[profile]["synthetic"] is True


def test_a1_profiles_change_search_annotations_like_the_agent_defaults(client):
    """smb and enterprise disagree on users exactly where the agent's defaults disagree."""
    smb, enterprise = (search(client, "антивирус", p) for p in ("smb", "enterprise"))
    assert smb["context"]["applied_preferences"] == {"users": 10}
    assert enterprise["context"]["applied_preferences"] == {"users": 250}
    assert agent(client, "антивирус", "smb")["trace"]["understood"]["constraints"]["users"] == 10
    assert (
        agent(client, "антивирус", "enterprise")["trace"]["understood"]["constraints"]["users"]
        == 250
    )
    for card in smb["results"] + enterprise["results"]:
        assert set(card["context_status"]) == {"users"}


@pytest.mark.parametrize("old", OLD_IDS)
def test_a1_old_ids_are_404_with_the_valid_ids_listed(client, old):
    response = client.get("/search", params={"q": "антивирус", "context": old})
    assert response.status_code == 404
    detail = response.json()["detail"]
    assert detail == "Неизвестный демонстрационный профиль. Доступны: gov, smb, enterprise"
    assert all(profile_id in detail for profile_id in client.get("/agent/profiles").json())
    # The agent rejects the retired ids too: neither side knows a second registry.
    assert client.get("/agent/search", params={"q": "антивирус", "profile": old}).status_code == 422


def test_a1_retired_file_is_removed_and_unreferenced():
    assert not project_path("data/" + RETIRED).exists()
    excluded = [f":(exclude){path}" for path in FROZEN_EVIDENCE]
    found = subprocess.run(
        ["git", "grep", "-l", "-I", "-F", RETIRED, "--", ".", *excluded],
        cwd=project_path("."), capture_output=True, text=True, check=False,
    )
    assert found.returncode == 1, found.stdout + found.stderr
    assert found.stdout == ""
    for path in FROZEN_EVIDENCE:
        assert project_path(path).exists(), path


@pytest.mark.parametrize("query", QUERIES)
def test_a2_no_profile_search_is_unchanged_and_ignores_the_registry(
    products, client, tmp_path, monkeypatch, query
):
    def forbidden(*args, **kwargs):
        pytest.fail("A search without a profile must not reach the context engine")

    monkeypatch.setattr(api, "apply_context", forbidden)
    default = client.get("/search", params={"q": query})
    assert default.status_code == 200
    body = default.json()
    assert "context" not in body
    assert not any(
        key.startswith("context_")
        for card in body["results"] + body["recommendations"]
        for key in card
    )
    missing = tmp_path / "absent.yaml"
    with TestClient(api.create_app(products=products, context_profiles_path=missing)) as broken:
        assert broken.get("/search", params={"q": query}).content == default.content
        assert broken.get("/search", params={"q": query, "context": "smb"}).status_code == 503


@pytest.mark.parametrize("profile", ["smb", "enterprise"])
@pytest.mark.parametrize("query,users", [
    ("антивирус на 25 пользователей", 25),
    ("антивирус на 10 пользователей", 10),
])
def test_a2_explicit_query_terms_override_defaults_in_both_places(client, profile, query, users):
    default = search(client, query)
    contextual = search(client, query, profile)
    value = agent_profiles()[profile]["defaults"]["users"]["value"]
    assert contextual["context"]["applied_preferences"] == {}
    assert contextual["context"]["ignored_preferences"] == {
        "users": {"value": value, "reason": "explicit_query"}
    }
    assert [c["product_key"] for c in contextual["results"]] == [
        c["product_key"] for c in default["results"]
    ]
    result = agent(client, query, profile)
    assert result["trace"]["understood"]["constraints"]["users"] == users
    assert not any("constraints.users" in note for note in result["trace"]["notes"])


@pytest.mark.parametrize("profile", SHIPPED)
def test_a2_synthetic_label_is_shown_in_both_places(client, profile):
    label = client.get("/agent/profiles").json()[profile]["label"]
    assert label.endswith("(синтетика)")
    body = search(client, "антивирус", profile)
    assert body["context"]["label"] == label
    assert body["context"]["notice"] == NOTICE
    for card in body["results"] + body["recommendations"]:
        assert card["context_explanation"].startswith(f"Синтетический контекст «{label}».")
    notes = agent(client, "антивирус", profile)["trace"]["notes"]
    assert any(f"синтетический профиль {profile}" in note for note in notes)
    # The agent page's switcher renders each option from this label.
    script = project_path("web/agent/agent.js").read_text(encoding="utf-8")
    assert 'json("/agent/profiles")' in script and 'node("option", profile.label)' in script
