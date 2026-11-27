"""Synthetic buyer fixtures: not measured customers, registry or certification facts."""

from copy import deepcopy

import pytest

from search.agent.contracts import Constraints, TaskRecord
from search.agent.profiles import PROFILES, apply_profile, load_profiles, profile_bias


def test_gov_office_order_reasons_and_enterprise_stability():
    candidates = [
        {"product_key": "ms", "name": "Microsoft Office", "relevant": True},
        {"product_key": "my", "name": "МойОфис", "relevant": False},
        {"product_key": "r7", "name": "Р7-Офис", "checks": {"os": "conflict"}},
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
    result[1]["checks"]["os"] = "match"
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
    assert result[0]["checks"]["os"] == "conflict"
    assert result[0]["relevant"] is False
    assert result[1]["role"] == "exact"
