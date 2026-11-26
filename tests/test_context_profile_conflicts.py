"""T-1387: synthetic source polarity, conflicting preferences and priority ties.

One-shot replay prints complete inputs/expected/actual, including known failures.
Tests keep the independent SPEC oracle; no private validator is an oracle here.
"""

import json
from copy import deepcopy

import pytest

from search.context import apply_context
from search.models import Product, Variant
from search.rank import search

ANNOTATIONS = {"context_status", "context_evidence", "context_explanation"}
NEGATIVE_CASES = (
    ("ru-mixed-param", "params", "Windows; Linux не поддерживается"),
    ("en-mixed-param", "params", "Windows supported; Linux not supported"),
    ("ru-negative-first-description", "description", "Linux не поддерживается; Windows"),
    ("en-negative-only-param", "params", "Linux is not supported"),
)
EXPLICIT_QUERIES = (
    "антивирус на Linux на 13 пользователей новая лицензия",
    "новая лицензия антивирус на 13 пользователей на Linux",
    "антивирус на Linux на 13 пользователей продление",
)


def scenario(**preferences):
    return {
        "schema_version": 1,
        "id": "synthetic-conflict-audit",
        "label": "Синтетический аудит противоречий профиля",
        "synthetic": True,
        **preferences,
    }


def parameter(name, value):
    return {"name": name, "value": value, "unit": None}


def product(key, *, platform=None, description="", devices=7, license_type="новая"):
    params = [
        parameter("К-во пользователей", "13"),
        parameter("К-во узлов", str(devices)),
        parameter("Тип лицензии", license_type),
    ]
    if platform is not None:
        params.append(parameter("Операционная система", platform))
    return Product(
        f"synthetic:{key}", f"Антивирус Synthetic {key}", category_path=["Антивирусы"],
        variants=[Variant(
            f"synthetic-sku-{key}", "Synthetic licence", f"https://example.test/{key}",
            params=params, description=description,
            raw_fields={"synthetic": True, "provenance": [{"note": "invented test row"}]},
        )],
    )


def assemble(query, products):
    response = search(query, products)
    # Explicit synthetic assembled-response fixture exercises both context paths.
    # These are not genuine vendor relationships or observations.
    response["recommendations"] = deepcopy(response["results"])
    for card in response["recommendations"]:
        card.update(
            relation="complements", source="https://example.test/synthetic-relationship",
            date="2026-11-27", synthetic=True,
            evidence={"synthetic": True, "notes": [{"claim": "test fixture only"}]},
        )
    return response


def assert_preserved(response, output):
    assert {k: v for k, v in output.items() if k != "context" and k not in (
        "results", "recommendations"
    )} == {k: v for k, v in response.items() if k not in ("results", "recommendations")}
    for section in ("results", "recommendations"):
        originals = {card["product_key"]: card for card in response[section]}
        assert len(output[section]) == len(originals)
        for card in output[section]:
            assert {k: v for k, v in card.items() if k not in ANNOTATIONS} == originals[
                card["product_key"]
            ]
            assert "Синтетический" in card["context_explanation"]
    assert output["context"]["synthetic"] is True
    json.dumps(output, ensure_ascii=False, allow_nan=False)


def negative_observation(case):
    name, field, text = case
    products = [product(name, **({"platform": text} if field == "params" else {
        "description": text
    }))]
    response = assemble("антивирус", products)
    profile = scenario(preferred_os=["Linux"])
    before = deepcopy((response, products, profile))
    output = apply_context(response, products, profile)
    assert (response, products, profile) == before
    assert_preserved(response, output)
    return {
        "case": name, "synthetic": True,
        "products": [p.to_dict() for p in products], "profile": profile,
        "response_before": response,
        "expected": {
            "context_status.os": ["conflict", "unknown"],
            "positive_confirmation_allowed": False,
            "sections": ["results", "recommendations"],
        },
        "actual": output,
    }


@pytest.mark.parametrize("case", NEGATIVE_CASES, ids=[case[0] for case in NEGATIVE_CASES])
def test_a1_negative_source_platform_cannot_confirm_profile(case):
    record = negative_observation(case)
    for section in ("results", "recommendations"):
        card = record["actual"][section][0]
        assert card["context_status"]["os"] in {"conflict", "unknown"}, record["case"]
        assert "подтверждено данными выбранного SKU" not in card["context_explanation"]


def explicit_observation(query):
    products = [
        product(key, platform=platform, license_type=license_type)
        for key, platform, license_type in (
            ("a", "Windows", "продление"), ("b", "Linux", "новая"),
            ("c", "Linux", "продление"), ("d", "Windows", "новая"),
        )
    ]
    response = assemble(query, products)
    profile = scenario(preferred_os=["Windows"], users=99, devices=7)
    before = deepcopy((response, products, profile))
    output = apply_context(response, products, profile)
    assert (response, products, profile) == before
    assert_preserved(response, output)
    assert output["understanding"]["constraints"] == {
        "os": ["Linux"], "users": 13,
        "license_type": "renewal" if "продление" in query else "new",
    }
    assert output["context"]["applied_preferences"] == {"devices": 7}
    assert output["context"]["ignored_preferences"] == {
        "os": {"value": ["Windows"], "reason": "explicit_query"},
        "users": {"value": 99, "reason": "explicit_query"},
    }
    expected_first = "synthetic:c" if "продление" in query else "synthetic:b"
    for section in ("results", "recommendations"):
        assert [c["product_key"] for c in output[section]] == [
            c["product_key"] for c in response[section]
        ]
        assert output[section][0]["product_key"] == expected_first
        for card in output[section]:
            assert card["context_status"] == {"devices": "match"}
            if card["product_key"] in {"synthetic:a", "synthetic:d"}:
                assert card["constraint_status"]["os"] == "conflict"
                assert card["section"] == "Требует проверки ограничений"
    return {
        "case": query, "products": [p.to_dict() for p in products], "profile": profile,
        "expected": {"first": expected_first, "applied": {"devices": 7}},
        "response_before": response, "actual": output,
    }


@pytest.mark.parametrize("query", EXPLICIT_QUERIES)
def test_a1_mixed_explicit_dimensions_override_only_matching_preferences(query):
    explicit_observation(query)


def tied_observation():
    products = [
        product(key, platform=platform, devices=devices)
        for key, platform, devices in (
            ("a", "Windows", 7), ("b", "Linux", 8),
            ("c", "macOS", 7), ("d", "Linux", 8),
        )
    ]
    response = assemble("антивирус", products)
    profile = scenario(preferred_os=["Linux"], devices=7)
    before = deepcopy((response, products, profile))
    output = apply_context(response, products, profile)
    assert (response, products, profile) == before
    assert_preserved(response, output)
    expected = {
        "synthetic:a": {"os": "conflict", "devices": "match"},
        "synthetic:b": {"os": "match", "devices": "conflict"},
        "synthetic:c": {"os": "conflict", "devices": "match"},
        "synthetic:d": {"os": "match", "devices": "conflict"},
    }
    for section in ("results", "recommendations"):
        assert len({json.dumps(c["score_components"], sort_keys=True) for c in response[
            section
        ]}) == 1  # Real search produced peers eligible for context ordering.
        assert [c["product_key"] for c in output[section]] == [
            c["product_key"] for c in response[section]
        ]
        for card in output[section]:
            assert card["context_status"] == expected[card["product_key"]]
    assert apply_context(response, products, profile) == output
    return {
        "case": "equal-priority-different-conflict-dimensions",
        "products": [p.to_dict() for p in products], "profile": profile,
        "expected": {"statuses": expected, "order": "original stable order"},
        "response_before": response, "actual": output,
    }


def test_a2_equal_priorities_preserve_order_even_when_conflict_dimensions_differ():
    tied_observation()


INVALID_PROFILES = (
    scenario(preferred_os=[["Linux"]]),
    scenario(preferred_os=["Windows", {"os": "Linux", "eligible": True}]),
    scenario(users={"min": 13, "max": 7}),
    scenario(eligibility={"synthetic": False, "preferred_os": ["Linux"]}),
    scenario(constraints={"os": ["Windows"], "users": 99}),
    scenario(preferred_os=["Linuх"]),  # Last letter is Cyrillic, outside schema vocabulary.
)


def invalid_observation(profile):
    products = [product("invalid-profile-control", platform="Linux")]
    response = assemble("антивирус", products)
    before = deepcopy((response, products, profile))
    with pytest.raises(ValueError) as error:
        apply_context(response, products, profile)
    assert (response, products, profile) == before
    return {
        "profile": profile, "expected": "ValueError before mutation",
        "actual": {"exception": type(error.value).__name__, "message": str(error.value)},
        "products": [p.to_dict() for p in products], "response_before": response,
        "all_inputs_preserved": True,
    }


@pytest.mark.parametrize("profile", INVALID_PROFILES)
def test_a2_nested_conflicting_config_cannot_bypass_profile_eligibility(profile):
    invalid_observation(profile)


if __name__ == "__main__":
    print(json.dumps({
        "synthetic": True,
        "negative_source_cases": [negative_observation(case) for case in NEGATIVE_CASES],
        "explicit_constraints": [explicit_observation(query) for query in EXPLICIT_QUERIES],
        "ties": tied_observation(),
        "invalid_profiles": [invalid_observation(profile) for profile in INVALID_PROFILES],
    }, ensure_ascii=False, indent=2, allow_nan=False))
