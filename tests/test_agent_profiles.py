"""Synthetic buyer fixtures: not measured customers, registry or certification facts."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from search.agent.contracts import Constraints, TaskRecord
from search.agent.profiles import PROFILES, apply_profile, load_profiles, profile_bias
from search.feed import parse_feed
from search.rank import search


def test_gov_office_order_reasons_and_enterprise_stability():
    candidates = [
        {"product_key": "ms", "name": "Microsoft Office", "relevant": True},
        {"product_key": "my", "name": "МойОфис", "relevant": True},
        {"product_key": "r7", "name": "Р7-Офис", "relevant": True, "checks": {"os": "match"}},
    ]
    before = deepcopy(candidates)
    result = profile_bias(candidates, "gov")
    assert [c["product_key"] for c in result] == ["my", "r7", "ms"]
    assert all("Синтетическое" in c["profile_reason"] for c in result[:2])
    assert "profile_reason" not in result[-1]
    assert profile_bias(candidates, "enterprise") == candidates
    for candidate in result:
        original = next(c for c in candidates if c["product_key"] == candidate["product_key"])
        assert {k: v for k, v in candidate.items() if k != "profile_reason"} == original
    result[1]["checks"]["os"] = "conflict"
    assert candidates == before


def test_explicit_values_win_and_input_is_unchanged():
    record = TaskRecord(
        query="Office для Windows на 37 пользователей, продление",
        intent="product",
        family="Office",
        edition="Pro",
        version="2024",
        kind="software",
        category="office",
        vendors_include=["Microsoft"],
        vendors_exclude=["Other"],
        search_queries=["Office"],
        source="llm",
        confidence=0.9,
        constraints=Constraints(
            users=37,
            devices=40,
            os="Windows",
            duration_months=12,
            license_type="renewal",
            budget_rub=50000,
        ),
    )
    before = record.to_dict()
    for profile in PROFILES:
        result = apply_profile(record, profile)
        assert result.constraints.to_dict() == record.constraints.to_dict()
        assert result.constraints.os == "Windows"
        assert not any(path.startswith("constraints.") for path in result.profile_defaults)
        assert {k: v for k, v in result.to_dict().items() if k != "segment"} == {
            k: v for k, v in before.items() if k != "segment"
        }
        result.vendors_include.append("Mutation")
        result.constraints.os = "Mutation"
    assert record.to_dict() == before


@pytest.mark.parametrize("profile,users", [("smb", 10), ("enterprise", 250)])
def test_default_provenance_is_instance_local_and_schema_compatible(profile, users):
    record = TaskRecord(query="защитить офис", intent="task")
    result = apply_profile(record, profile)
    assert isinstance(result, TaskRecord)
    assert result.segment == profile
    assert result.constraints.users == users
    assert result.profile_defaults["constraints.users"] == {
        "value": users,
        "profile_id": profile,
        "synthetic": True,
        "assumption": PROFILES[profile]["defaults"]["users"]["assumption"],
    }
    assert result.profile_defaults["segment"]["synthetic"] is True
    assert TaskRecord.from_dict(result.to_dict()).to_dict() == result.to_dict()
    repeated = apply_profile(result, profile)
    assert repeated.profile_defaults == result.profile_defaults
    repeated.profile_defaults["constraints.users"]["value"] = 999
    assert result.profile_defaults["constraints.users"]["value"] == users
    assert apply_profile(record, profile).constraints.users == users
    assert record.segment is None and record.constraints.users is None


def test_explicit_segment_overrides_ui_profile():
    record = TaskRecord(query="офис", intent="category", segment="enterprise")
    result = apply_profile(record, "smb")
    assert result.segment == "enterprise"
    assert result.constraints.users == 250
    assert "segment" not in result.profile_defaults


@pytest.mark.parametrize("explicit_users", [None, 10, 37])
def test_switching_profile_replaces_only_attributed_defaults(explicit_users):
    record = TaskRecord("офис для Windows", "task", constraints=Constraints(
        users=explicit_users, os="Windows", duration_months=24,
    ))
    smb = apply_profile(record, "smb")
    smb_fields, smb_defaults = smb.to_dict(), deepcopy(smb.profile_defaults)
    enterprise = apply_profile(smb, "enterprise")
    users = 250 if explicit_users is None else explicit_users
    assert enterprise.segment == "enterprise"
    assert enterprise.constraints == Constraints(users=users, os="Windows", duration_months=24)
    assert set(enterprise.profile_defaults) == (
        {"segment", "constraints.users"} if explicit_users is None else {"segment"}
    )
    assert all(row["synthetic"] and row["profile_id"] == "enterprise"
               for row in enterprise.profile_defaults.values())

    wire = json.loads(json.dumps(enterprise.to_dict(), ensure_ascii=False, allow_nan=False))
    assert TaskRecord.from_dict(wire).to_dict() == wire
    repeated = apply_profile(enterprise, "enterprise")
    assert repeated.to_dict() == wire and repeated.profile_defaults == enterprise.profile_defaults
    repeated.profile_defaults["segment"]["value"] = "changed"
    repeated.constraints.os = "changed"
    assert enterprise.profile_defaults["segment"]["value"] == "enterprise"
    assert enterprise.constraints.os == "Windows"
    assert smb.to_dict() == smb_fields and smb.profile_defaults == smb_defaults
    assert record.segment is None and record.constraints.users == explicit_users


def test_switch_to_profile_without_defaults_preserves_a_user_override():
    smb = apply_profile(TaskRecord("офис", "task"), "smb")
    assert apply_profile(smb, "gov").constraints.users is None
    smb.constraints.users = 42
    result = apply_profile(smb, "enterprise")
    assert result.constraints.users == 42
    assert "constraints.users" not in result.profile_defaults


def test_profiles_are_synthetic_labelled_and_assumptions_are_disclosed(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    profiles = load_profiles()
    assert set(profiles) == {"gov", "smb", "enterprise"}
    for key, profile in profiles.items():
        assert profile["id"] == key
        assert profile["synthetic"] is True
        assert "синтетика" in profile["label"] and profile["description"]
        for preference in profile["preferences"]:
            assert preference.get("source") or preference.get("assumption")
            assert preference["reason"]
        for default in profile["defaults"].values():
            assert default["assumption"]
    profiles["smb"]["defaults"]["users"]["value"] = 888
    assert load_profiles()["smb"]["defaults"]["users"]["value"] == 10


def test_none_empty_and_invalid_profiles():
    record = TaskRecord(query="офис", intent="category")
    assert apply_profile(record, None).to_dict() == record.to_dict()
    assert profile_bias([{"name": "Office"}], None) == [{"name": "Office"}]
    for profile in PROFILES:
        assert profile_bias([], profile) == []
    with pytest.raises(ValueError, match="unknown synthetic profile"):
        apply_profile(record, "unknown")
    with pytest.raises(ValueError, match="unknown synthetic profile"):
        profile_bias([], "unknown")


def test_gov_uses_names_not_description_or_unsourced_flags():
    candidates = [
        {"name": "Microsoft Office", "description": "работает с Astra", "fstec_certified": True},
        {"name": "Tool", "russian_register": {"value": True}},
        {"name": "МойОфис"},
        {"name": "Tool2", "russian_register": {"value": True, "source": "synthetic fixture"}},
        {"name": "Tool3", "fstec_certified": {"value": True, "source": "synthetic fixture"}},
        {"name": "Astral"},
    ]
    result = profile_bias(candidates, "gov")
    assert [c["name"] for c in result] == [
        "МойОфис",
        "Tool2",
        "Tool3",
        "Microsoft Office",
        "Tool",
        "Astral",
    ]
    assert all("profile_reason" in c for c in result[:3])
    assert all("profile_reason" not in c for c in result[3:])


def test_smb_capacity_and_budget_preferences_are_stable():
    candidates = [
        {"name": "Unknown", "price": None},
        {"name": "Large", "users": 200, "price": 100},
        {"name": "Office A", "users": 10, "price": 1000},
        {"name": "Office B", "users": 10, "price": 500},
        {"name": "Office C", "users": 10, "price": 500},
        {"name": "Small Office", "price": None},
    ]
    result = profile_bias(candidates, "smb")
    assert [c["name"] for c in result] == [
        "Office B",
        "Office C",
        "Office A",
        "Small Office",
        "Large",
        "Unknown",
    ]
    assert all("profile_reason" in c for c in result[:-1])
    assert "profile_reason" not in result[-1]


def test_enterprise_prefers_servers_support_and_selected_capacity_only():
    candidates = [
        {
            "name": "Office",
            "variants": [
                {"sku": "small", "params": [{"name": "К-во пользователей до", "value": "10"}]},
                {"sku": "large", "params": [{"name": "К-во пользователей до", "value": "500"}]},
            ],
            "selected_sku": "small",
        },
        {"name": "Server Enterprise"},
        {"name": "Поддержка"},
        {
            "name": "Office Large",
            "variants": [
                {"sku": "large", "params": [{"name": "К-во пользователей до", "value": "500"}]},
            ],
            "selected_sku": "large",
        },
    ]
    result = profile_bias(candidates, "enterprise")
    assert [c["name"] for c in result] == [
        "Server Enterprise",
        "Поддержка",
        "Office Large",
        "Office",
    ]
    assert "profile_reason" not in result[-1]


@pytest.mark.parametrize("price", [None, 0, -1, True, "10", float("nan"), float("inf")])
def test_invalid_prices_are_never_treated_as_cheap(price):
    result = profile_bias(
        [{"name": "Unknown", "price": price}, {"name": "Known", "price": 200}], "smb"
    )
    assert [c["name"] for c in result] == ["Known", "Unknown"]
    assert result[0]["profile_reason"]


def test_bias_does_not_upgrade_explicit_windows_conflict():
    record = apply_profile(
        TaskRecord(
            query="офис для Windows", intent="category", constraints=Constraints(os="Windows")
        ),
        "gov",
    )
    candidates = [
        {"name": "Microsoft Office", "checks": {"os": "match"}, "role": "exact"},
        {"name": "МойОфис", "checks": {"os": "conflict"}, "relevant": False},
    ]
    result = profile_bias(candidates, "gov")
    assert record.constraints.os == "Windows"
    assert result[0]["checks"]["os"] == "match"
    assert result[0]["role"] == "exact"
    assert result[1]["checks"]["os"] == "conflict"
    assert result[1]["relevant"] is False
    assert "profile_reason" not in result[1]


@pytest.mark.parametrize("status_field", ["checks", "constraint_status"])
@pytest.mark.parametrize("profile", ["gov", "smb", "enterprise"])
def test_explicit_suitability_precedes_all_soft_preferences(status_field, profile):
    candidates = [
        {"name": "МойОфис Small Office Enterprise", "relevant": False, "price": 1},
        {"name": "МойОфис Small Office Enterprise", status_field: {"os": "conflict"}, "price": 1},
        {"name": "Explicit match", "relevant": True, status_field: {"os": "match"}, "price": 100},
    ]
    before = deepcopy(candidates)
    result = profile_bias(candidates, profile)
    assert result[0]["name"] == "Explicit match"
    assert len(result) == len(candidates)
    assert result[1:] == candidates[:2]
    assert candidates == before


@pytest.fixture(scope="module")
def catalogue():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


@pytest.mark.parametrize(
    "query,profile",
    [
        ("Kaspersky Endpoint Security для бизнеса Расширенный", "smb"),
        ("Kaspersky Small Office Security", "enterprise"),
    ],
)
def test_real_search_explicit_product_stays_before_irrelevant_cards(catalogue, query, profile):
    cards = search(query, catalogue)["results"]
    before = deepcopy(cards)
    assert cards[0]["relevant"] is True
    assert any(card["relevant"] is False for card in cards)
    biased = profile_bias(cards, profile)
    assert biased[0]["product_key"] == cards[0]["product_key"]
    verdicts = [card["relevant"] for card in biased]
    assert verdicts == sorted(verdicts, reverse=True)
    assert {c["product_key"] for c in biased} == {c["product_key"] for c in cards}
    for candidate in biased:
        original = next(c for c in cards if c["product_key"] == candidate["product_key"])
        assert {k: v for k, v in candidate.items() if k != "profile_reason"} == original
    assert cards == before


def test_real_selected_kaspersky_sku_exposes_catalogue_fstec_reason(catalogue):
    cards = search("Kaspersky Endpoint Security для бизнеса Стандартный", catalogue)["results"]
    selected = cards[0]
    assert selected["relevant"] is True
    sku = next(v for v in selected["variants"] if v["sku"] == selected["selected_sku"])
    assert any(
        p["name"] == "Сертификаты и стандарты" and "ФСТЭК" in p["value"] for p in sku["params"]
    )
    result = profile_bias(cards, "gov")
    card = next(c for c in result if c["product_key"] == selected["product_key"])
    assert "ФСТЭК" in card["profile_reason"]
    assert "SKU каталога" in card["profile_reason"]


def test_real_catalogue_register_number_boosts_only_its_selected_sku(catalogue):
    product, variant = next(
        (p, v)
        for p in catalogue
        for v in p.variants
        if any(
            param["name"] == "Номер записи в реестре отечественного ПО"
            and param["value"].strip().isdecimal()
            for param in v.params
        )
    )
    candidate = {**product.to_dict(), "selected_sku": variant.sku, "relevant": True}
    result = profile_bias([{"name": "Unspecified product", "relevant": True}, candidate], "gov")
    assert result[0]["product_key"] == product.product_key
    assert "предпочтение реестра" in result[0]["profile_reason"]
    assert "SKU каталога" in result[0]["profile_reason"]
    assert result[0]["selected_sku"] == variant.sku


@pytest.mark.parametrize("query", ["антивирус", "антивирус для бизнеса", "резервное копирование"])
def test_gov_vendor_preferences_work_for_security_and_backup_without_certification_claims(
    catalogue, query
):
    cards = search(query, catalogue)["results"]
    result = profile_bias(cards, "gov")
    preferred = [c for c in result if "vendor каталога" in c.get("profile_reason", "")]
    assert preferred
    uncertified = 0
    for card in preferred:
        assert card["relevant"] is True
        assert card["vendor"] in {"Лаборатория Касперского", "Доктор Веб", "Киберпротект"}
        assert "не подразумеваются" in card["profile_reason"]
        selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
        if any(
            p["name"] in {"Номер записи в реестре отечественного ПО", "Сертификаты и стандарты"}
            for p in selected["params"]
        ):
            # A business edition can carry its own certificate (KES для бизнеса, SKU 4844):
            # that claim must cite the selected SKU, never the vendor preference.
            assert "SKU каталога" in card["profile_reason"]
            continue
        uncertified += 1
        assert "SKU каталога" not in card["profile_reason"]
    assert uncertified


@pytest.mark.parametrize(
    "field,value",
    [
        ("Номер записи в реестре отечественного ПО", "12345"),
        ("Сертификаты и стандарты", "ФСТЭК"),
    ],
)
def test_gov_evidence_only_comes_from_selected_sku(field, value):
    candidate = {
        "name": "Synthetic tool",
        "selected_sku": "plain",
        "variants": [
            {"sku": "plain", "params": []},
            {"sku": "evidenced", "params": [{"name": field, "value": value}]},
        ],
    }
    plain = {"name": "Other synthetic tool"}
    assert profile_bias([plain, candidate], "gov") == [plain, candidate]
    candidate["selected_sku"] = "evidenced"
    result = profile_bias([plain, candidate], "gov")
    assert result[0]["name"] == candidate["name"]
    assert "SKU каталога" in result[0]["profile_reason"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("Номер записи в реестре отечественного ПО", "нет"),
        ("Номер записи в реестре отечественного ПО", ""),
        ("Сертификаты и стандарты", "неизвестно"),
        ("Сертификаты и стандарты", "безФСТЭК"),
    ],
)
def test_gov_does_not_invent_missing_catalogue_evidence(field, value):
    candidate = {
        "name": "Synthetic tool",
        "selected_sku": "plain",
        "variants": [
            {"sku": "plain", "params": [{"name": field, "value": value}]},
        ],
    }
    assert "profile_reason" not in profile_bias([candidate], "gov")[0]


@pytest.mark.parametrize("profile", ["gov", "smb", "enterprise"])
def test_nullable_catalogue_metadata_is_treated_as_unknown(profile):
    cards = [
        {"name": "Пакет A", "constraints": None, "variants": None},
        {"name": "Пакет B", "constraints": {"users": None}, "selected_sku": "plain",
         "variants": [{"sku": "plain", "params": None}]},
    ]
    assert profile_bias(cards, profile) == cards


def test_partial_variant_metadata_keeps_selected_sku_and_explicit_seat_count():
    cards = [
        {"name": "Unknown", "variants": None},
        {"name": "Team", "users": None, "constraints": {"users": 17}},
        {"name": "Suite", "selected_sku": "large", "variants": [
            None, {"sku": "other", "params": None}, {"sku": "large", "params": [
                None, {"name": "К-во пользователей до", "value": "310"},
            ]},
        ]},
    ]
    before = deepcopy(cards)
    assert profile_bias(cards, "enterprise")[0]["name"] == "Suite"
    assert profile_bias(cards, "smb")[0]["name"] == "Team"
    assert cards == before


@pytest.mark.parametrize("currency,months,seats", [("USD", 12, 10), ("RUR", 1, 10), ("RUR", 12, 1)])
def test_smb_does_not_claim_savings_for_incomparable_licenses(currency, months, seats):
    def card(name, price, currency, months, seats):
        variant = {"sku": name, "price": price, "currency": currency, "params": [
            {"name": "Срок действия", "value": f"{months} мес.", "unit": None},
            {"name": "К-во пользователей до", "value": str(seats), "unit": None},
        ]}
        return {"name": name, "price": price, "selected_sku": name, "variants": [variant]}

    cards = [
        card("Пакет A", 5000, "RUR", 12, 10),
        card("Small Office", 100, currency, months, seats),
    ]
    before = deepcopy(cards)
    result = profile_bias(cards, "smb")
    reason = next(c["profile_reason"] for c in result if c["name"] == "Small Office").casefold()
    price_preference = next(p for p in load_profiles()["smb"]["preferences"] if "price" in p)
    assert price_preference["reason"].casefold() in reason
    assert "синтетическ" in reason
    for claim in ("меньшая известная цена", "выгоднее", "гарантированная экономия"):
        assert claim not in reason
    assert cards == before
