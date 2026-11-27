"""Actual HTTP context integration; procurement scenarios/catalogues are synthetic."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
import yaml
from fastapi.testclient import TestClient

from search import api, project_path
from search.agent.profiles import load_profiles as agent_profiles
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search
from search.recommend import recommend

GOV, SMB, ENTERPRISE = "gov", "smb", "enterprise"
NOTICE = "Демонстрационный профиль, синтетические данные"
UNKNOWN = "Неизвестный демонстрационный профиль. Доступны: gov, smb, enterprise"


def param(name, value):
    return {"name": name, "value": value, "unit": None}


def scenario(profile_id, **defaults):
    """A synthetic registry entry in the shared agent_profiles.yaml shape."""
    return {
        "id": profile_id,
        "label": f"Тестовый сценарий {profile_id} (синтетика)",
        "description": "Синтетический тестовый сценарий.",
        "synthetic": True,
        "defaults": {
            name: {"value": value, "assumption": "Тестовое допущение."}
            for name, value in defaults.items()
        },
        "preferences": [],
    }


def write_registry(path, *scenarios):
    path.write_text(
        yaml.safe_dump(
            {entry["id"]: entry for entry in scenarios}, allow_unicode=True, sort_keys=False
        ),
        encoding="utf-8",
    )
    return path


@pytest.fixture
def products():
    result = []
    for key, system, users in (
        ("a", "Windows", "10"), ("b", "Linux", "250"), ("c", None, None),
        ("d", "Windows", "10"), ("e", "Linux", "250"),
    ):
        params = [param("Повторяемое поле", "первое"), param("Повторяемое поле", "второе")]
        if system:
            params += [param("Операционная система", system), param("К-во пользователей", users)]
        selected = Variant(
            f"synthetic-{key}", "Synthetic licence", f"https://example.test/{key}",
            price=12.34567, available=True, params=params,
        )
        sibling = Variant(
            f"synthetic-{key}-sibling", "Synthetic sibling licence",
            f"https://example.test/{key}/sibling", price=98765.4321,
            params=[param("К-во узлов", "50"), param("Операционная система", "Linux")],
        )
        result.append(Product(
            f"synthetic:{key}", f"Антивирус Synthetic {key}", category_path=["Антивирусы"],
            variants=[selected, sibling], available=True, min_price=selected.price,
        ))
    return result


@pytest.fixture
def client(products):
    with TestClient(api.create_app(products=products)) as current:
        yield current


@pytest.fixture
def scenario_client(products, tmp_path):
    """OS and device defaults, which the shipped registry does not use, through the same path."""
    path = write_registry(
        tmp_path / "agent_profiles.yaml",
        scenario("windows", os="Windows", users=10),
        scenario("linux", os="Linux", users=250),
        scenario("devices", devices=50),
    )
    with TestClient(api.create_app(products=products, context_profiles_path=path)) as current:
        yield current


def get(client, query="антивирус", profile=None):
    params = {"q": query}
    if profile is not None:
        params["context"] = profile
    response = client.get("/search", params=params)
    assert response.status_code == 200, response.text
    assert response.json()["query"] == query
    return response.json()


def keys(response, field="results"):
    return [card["product_key"] for card in response[field]]


def assert_preserved(original, contextual):
    assert {k: v for k, v in contextual.items() if k not in {
        "context", "results", "recommendations"
    }} == {k: v for k, v in original.items() if k not in {"results", "recommendations"}}
    for field in ("results", "recommendations"):
        originals = {card["product_key"]: card for card in original[field]}
        assert set(keys(contextual, field)) == set(originals)
        for card in contextual[field]:
            assert {k: v for k, v in card.items() if not k.startswith("context_")} == originals[
                card["product_key"]
            ]


def test_a1_same_query_shipped_profiles_and_default(client):
    default = get(client)
    smb, enterprise, gov = (get(client, profile=p) for p in (SMB, ENTERPRISE, GOV))
    assert len(set(keys(default))) == 5
    assert keys(smb)[:2] == ["synthetic:a", "synthetic:d"]
    assert keys(enterprise)[:2] == ["synthetic:b", "synthetic:e"]
    labels = {key: value["label"] for key, value in agent_profiles().items()}
    for result, profile, users in ((smb, SMB, 10), (enterprise, ENTERPRISE, 250)):
        assert result["context"]["profile_id"] == profile
        assert result["context"]["label"] == labels[profile]
        assert result["context"]["synthetic"] is True
        assert result["context"]["notice"] == NOTICE
        assert result["context"]["applied_preferences"] == {"users": users}
        assert result["results"][0]["context_status"] == {"users": "match"}
        assert result["results"][-1]["context_status"] == {"users": "conflict"}
        unknown = next(c for c in result["results"] if c["product_key"] == "synthetic:c")
        assert unknown["context_status"] == {"users": "unknown"}
        assert_preserved(default, result)
    # gov has no default dimensions: labelled, annotated and never reordered.
    assert gov["context"]["label"] == labels[GOV]
    assert gov["context"]["notice"] == NOTICE
    assert gov["context"]["applied_preferences"] == gov["context"]["ignored_preferences"] == {}
    assert keys(gov) == keys(default)
    assert all(card["context_status"] == {} for card in gov["results"])
    assert_preserved(default, gov)
    assert "context" not in default
    assert get(client) == default


@pytest.mark.parametrize("query,profile", [
    ("антивирус на 25 пользователей", SMB),
    ("антивирус на 25 пользователей", ENTERPRISE),
    ("антивирус на 10 пользователей", SMB),
])
def test_a2_explicit_query_wins_over_shipped_defaults(client, query, profile):
    default = get(client, query)
    result = get(client, query, profile)
    assert "users" in default["understanding"]["constraints"]
    assert result["context"]["ignored_preferences"] == {
        "users": {"value": agent_profiles()[profile]["defaults"]["users"]["value"],
                  "reason": "explicit_query"},
    }
    assert result["context"]["applied_preferences"] == {}
    assert keys(result) == keys(default)
    assert_preserved(default, result)
    assert all("Явные условия запроса" in c["context_explanation"] for c in result["results"])


@pytest.mark.parametrize("query,profile,expected", [
    ("антивирус на Linux на 25 пользователей", "windows", {"os", "users"}),
    ("антивирус на Windows на 13 устройств", "devices", {"devices"}),
])
def test_a2_explicit_query_wins_over_os_and_device_defaults(
    scenario_client, query, profile, expected
):
    default = get(scenario_client, query)
    result = get(scenario_client, query, profile)
    assert expected <= set(default["understanding"]["constraints"])
    assert set(result["context"]["ignored_preferences"]) == expected
    assert result["context"]["applied_preferences"] == {}
    assert all(v["reason"] == "explicit_query" for v in result["context"][
        "ignored_preferences"
    ].values())
    assert keys(result) == keys(default)
    assert_preserved(default, result)


def test_a1_os_defaults_map_to_context_os_preferences(scenario_client):
    default = get(scenario_client)
    windows, linux = get(scenario_client, profile="windows"), get(scenario_client, profile="linux")
    assert keys(windows)[0] == "synthetic:a"
    assert keys(linux)[0] == "synthetic:b"
    for result, system, users in ((windows, "Windows", 10), (linux, "Linux", 250)):
        assert result["context"]["applied_preferences"] == {"os": [system], "users": users}
        assert result["results"][0]["context_status"] == {"os": "match", "users": "match"}
        unknown = next(c for c in result["results"] if c["product_key"] == "synthetic:c")
        assert unknown["context_status"] == {"os": "unknown", "users": "unknown"}
        assert_preserved(default, result)


def test_a1_partial_override_and_selected_sibling_cannot_supply_evidence(scenario_client):
    result = get(scenario_client, "антивирус на Linux", "windows")
    assert result["context"]["applied_preferences"] == {"users": 10}
    assert result["context"]["ignored_preferences"] == {
        "os": {"value": ["Windows"], "reason": "explicit_query"}
    }
    devices = get(scenario_client, profile="devices")
    for card in devices["results"]:
        assert card["selected_sku"] == card["product_key"].replace(":", "-")
        assert card["context_status"] == {"devices": "unknown"}
        assert card["context_evidence"]["sku"] == card["selected_sku"]
        assert card["price"] == 12.34567
        assert "подтверждено данными выбранного SKU" not in card["context_explanation"]


@pytest.mark.parametrize("profile", [
    "missing", "", "../smb", "SMB", "Gov", " gov",
    "smallwindowsbusiness", "linuxprocurement", "manageddevices",
])
def test_a1_unknown_profile_is_explicit_404_listing_valid_ids(client, monkeypatch, profile):
    def forbidden(*args, **kwargs):
        pytest.fail("Invalid profile must fail before ranking")

    monkeypatch.setattr(client.app.state, "search", forbidden)
    response = client.get("/search", params={"q": "антивирус", "context": profile})
    assert response.status_code == 404
    assert response.json() == {"detail": UNKNOWN}


def test_a1_404_lists_the_pinned_registry_ids(scenario_client):
    response = scenario_client.get("/search", params={"q": "антивирус", "context": SMB})
    assert response.status_code == 404
    assert response.json() == {
        "detail": "Неизвестный демонстрационный профиль. Доступны: windows, linux, devices"
    }


@pytest.mark.parametrize("damage", [
    "missing", "yaml", "encoding", "list", "empty", "row", "id", "nonsynthetic",
    "label", "defaults", "default",
])
def test_a1_invalid_registry_fails_explicitly_without_changing_default(
    products, tmp_path, damage
):
    registry = agent_profiles()
    content = registry
    if damage == "list":
        content = list(registry.values())
    elif damage == "empty":
        content = {}
    elif damage == "row":
        content = {**registry, SMB: None}
    elif damage == "id":
        content[SMB]["id"] = ENTERPRISE
    elif damage == "nonsynthetic":
        content[SMB]["synthetic"] = "true"
    elif damage == "label":
        content[SMB]["label"] = " "
    elif damage == "defaults":
        del content[GOV]["defaults"]
    elif damage == "default":
        content[SMB]["defaults"]["users"] = 10
    path = tmp_path / "agent_profiles.yaml"
    if damage != "missing":
        path.write_bytes(b"\xff" if damage == "encoding" else (
            b"smb: [unclosed" if damage == "yaml"
            else yaml.safe_dump(content, allow_unicode=True).encode()
        ))
    with TestClient(api.create_app(products=products, context_profiles_path=path)) as current:
        default = get(current)
        response = current.get("/search", params={"q": "антивирус", "context": SMB})
        assert response.status_code == 503
        assert response.json()["detail"] == (
            "Демонстрационные профили недоступны: ошибка файла данных"
        )
        assert get(current) == default


@pytest.mark.parametrize("value", [True, 0, -1, 2.5, "10", None])
def test_a1_invalid_default_value_fails_only_that_profile(products, tmp_path, value):
    path = write_registry(
        tmp_path / "agent_profiles.yaml",
        scenario("broken", users=value),
        scenario("fine", users=10),
    )
    with TestClient(api.create_app(products=products, context_profiles_path=path)) as current:
        default = get(current)
        response = current.get("/search", params={"q": "антивирус", "context": "broken"})
        assert response.status_code == 503
        assert "некорректные синтетические данные" in response.json()["detail"]
        assert get(current, profile="fine")["context"]["applied_preferences"] == {"users": 10}
        assert get(current) == default


@pytest.mark.parametrize("defaults", [
    {"budget_rub": 100000}, {"duration_months": 12}, {"license_type": "new"},
    {"os": "Invented OS"},
])
def test_a1_default_without_context_semantics_is_rejected_not_dropped(
    products, tmp_path, defaults
):
    path = write_registry(tmp_path / "agent_profiles.yaml", scenario("unmapped", **defaults))
    with TestClient(api.create_app(products=products, context_profiles_path=path)) as current:
        response = current.get("/search", params={"q": "антивирус", "context": "unmapped"})
        assert response.status_code == 503
        assert "некорректные синтетические данные" in response.json()["detail"]


def test_a1_site_context_cannot_silently_modify_cached_observations(client):
    default = client.get("/search", params={"q": "антивирус", "mode": "site"}).json()
    response = client.get("/search", params={
        "q": "антивирус", "mode": "site", "context": SMB,
    })
    assert response.status_code == 400
    assert "только в умном поиске" in response.json()["detail"]
    assert client.get("/search", params={"q": "антивирус", "mode": "site"}).json() == default


def test_a2_rapid_concurrent_switches_keep_query_sku_and_evidence_isolated(client, products):
    snapshot = deepcopy(client.app.state.products)
    caller = deepcopy(products)
    cases = [
        ("антивирус", SMB), ("антивирус", ENTERPRISE), ("антивирус", None),
        ("антивирус на 25 пользователей", SMB),
        ("антивирус на Windows на 13 устройств", ENTERPRISE),
        ("qzxvnovel №1586", GOV), ("антивирус", GOV),
    ]
    expected = [get(client, *case) for case in cases]
    with ThreadPoolExecutor(max_workers=4) as pool:
        actual = list(pool.map(lambda case: get(client, *case), cases * 3))
    assert actual == expected * 3
    assert client.app.state.products == snapshot
    assert products == caller
    edited = actual[0]
    edited["results"][0]["context_evidence"]["params"][0]["value"] = "edited"
    edited["context"]["applied_preferences"]["users"] = 999
    assert get(client, *cases[0]) == expected[0]
    assert get(client) == expected[2]


def test_a2_registry_is_pinned_once_and_paths_are_cwd_independent(
    products, tmp_path, monkeypatch
):
    original = project_path("knowledge/agent_profiles.yaml").read_bytes()
    path = tmp_path / "agent_profiles.yaml"
    path.write_bytes(original)
    monkeypatch.chdir(tmp_path)
    with TestClient(api.create_app(products=products, context_profiles_path=path)) as current:
        first = get(current, profile=ENTERPRISE)
        path.write_text("{broken")
        assert get(current, profile=ENTERPRISE) == first
    with TestClient(api.create_app(products=products)) as current:
        assert get(current, profile=ENTERPRISE) == first


def test_a2_conflicting_selected_sku_and_variant_endpoint_never_inherit_profile(products):
    selected = products[0].variants[0]
    with TestClient(api.create_app(products=products)) as current:
        result = get(current, profile=ENTERPRISE)
        card = next(c for c in result["results"] if c["product_key"] == "synthetic:a")
        assert card["context_status"] == {"users": "conflict"}
        assert card["context_evidence"]["sku"] == selected.sku
        assert card["context_evidence"]["params"] == selected.params
        assert card["price"] == selected.price and card["url"] == selected.url
        assert "подтверждено данными выбранного SKU" not in card["context_explanation"]
        # Profile preferences must not enter the original-query constraint cache.
        params = {"product_key": "synthetic:a", "sku": selected.sku, "q": "антивирус"}
        evidence = current.get("/variant-badges", params=params)
        assert evidence.status_code == 200
        assert evidence.json()["constraint_status"] == {}
        explicit = "антивирус на Linux на 25 пользователей"
        get(current, explicit, SMB)
        evidence = current.get("/variant-badges", params={**params, "q": explicit})
        assert evidence.status_code == 200
        assert evidence.json()["constraint_status"] == {"os": "conflict", "users": "conflict"}
        assert "context" not in evidence.json()


def test_a2_real_assembly_calls_context_once_after_recommendations_and_badges(monkeypatch):
    wanted = {"group:121231", "group:344604", "group:222227", "group:173614", "group:360667"}
    products = [p for p in parse_feed(project_path("tests/fixtures/feed_sample.xml"))
                if p.product_key in wanted]
    assert {p.product_key for p in products} == wanted
    real_apply, real_recommend = api.apply_context, api.recommend
    calls, recommendation_calls = [], []

    def assembled(response, snapshot, profile):
        assert "catalog" in response
        assert len(response["recommendations"]) >= 3
        assert all("badges" in c for c in response["results"])
        calls.append(deepcopy(response))
        return real_apply(response, snapshot, profile)

    def counted_recommend(*args, **kwargs):
        recommendation_calls.append(1)
        return real_recommend(*args, **kwargs)

    monkeypatch.setattr(api, "apply_context", assembled)
    monkeypatch.setattr(api, "recommend", counted_recommend)
    with TestClient(api.create_app(products=products)) as current:
        default = get(current, "astra linux")
        assert calls == []
        contextual = get(current, "astra linux", SMB)
        assert len(calls) == 1
        assert len(recommendation_calls) == 2
        assert calls[0] == default
        assert_preserved(default, contextual)
        for card in contextual["recommendations"]:
            assert card["source"] and card["date"]
            assert "context_status" in card
            evidence = card["context_evidence"]
            assert evidence["sku"] == card["selected_sku"]


def test_a2_no_profile_payload_matches_original_engine_and_api_assembly(client):
    query = "антивирус"
    snapshot = client.app.state.products
    expected = search(query, snapshot)
    matched = [c["product_key"] for c in expected["results"] if c.get("relevant")]
    if not expected.get("recommendations"):
        expected["recommendations"] = recommend(query, snapshot, matched)
    for card in expected["results"]:
        product = client.app.state.by_key[card["product_key"]]
        selected = next(v for v in product.variants if v.sku == card["selected_sku"])
        if not card.get("badges"):
            card["badges"] = api.load_badges(product, selected)
    expected["catalog"] = client.app.state.catalog
    assert get(client, query) == expected
