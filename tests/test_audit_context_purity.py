"""Independent T-1306 audit: genuine rows, explicitly synthetic preferences.

Run this file as a one-shot command to print the report's complete relevant output.
No private validator is used as an oracle; expectations follow the source rows.
"""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

import pytest

from search.context import apply_context
from search.feed import parse_feed
from search.rank import search

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"
OFFICE = "group:391338"
MAIL = "group:4115"
SECURITY = "group:124091"
ANNOTATIONS = {"context_status", "context_evidence", "context_explanation"}


def scenario(**preferences):
    return {
        "schema_version": 1,
        "id": "synthetic-purity-audit",
        "label": "Синтетический аудит независимости запросов",
        "synthetic": True,
        **preferences,
    }


# Expected verdicts are stated independently from the shared rank validator.
# Windows-only Office has one PC and no user count. Mail has Windows/Linux and
# 17 users/PCs. Security's Windows platform supplies neither capacity dimension.
CASES = (
    ("metadata-only", OFFICE, "Microsoft Office 2024 для дома и бизнеса", {}, {}, {}),
    (
        "all-platforms-required", OFFICE, "Microsoft Office 2024 для дома и бизнеса",
        {"preferred_os": ["Windows", "Linux"], "devices": 2, "users": 17},
        {"os": "conflict", "devices": "conflict", "users": "unknown"}, {},
    ),
    (
        "genuine-multiplatform", MAIL, "Dr.Web Mail Security Suite",
        {"preferred_os": ["Windows", "Linux"], "users": 17, "devices": 17},
        {"os": "match", "users": "match", "devices": "match"}, {},
    ),
    (
        "partial-explicit-override", OFFICE,
        "Microsoft Office 2024 для дома и бизнеса на Windows на 1 устройство",
        {"preferred_os": ["macOS"], "devices": 99, "users": 17},
        {"users": "unknown"}, {"os": ["macOS"], "devices": 99},
    ),
    (
        "users-do-not-override-devices", MAIL, "Dr.Web Mail Security Suite на 17 пользователей",
        {"preferred_os": ["Linux"], "users": 99, "devices": 17},
        {"os": "match", "devices": "match"}, {"users": 99},
    ),
    (
        "platform-is-not-capacity", SECURITY, "Kaspersky Security для Microsoft Office 365",
        {"preferred_os": ["Windows"], "users": 17, "devices": 17},
        {"os": "match", "users": "unknown", "devices": "unknown"}, {},
    ),
    (
        "agreeing-explicit-still-wins", OFFICE,
        "Microsoft Office 2024 для дома и бизнеса на Windows на 1 устройство",
        {"preferred_os": ["Windows"], "devices": 1}, {},
        {"os": ["Windows"], "devices": 1},
    ),
)


@pytest.fixture(scope="module")
def catalogue():
    return parse_feed(FIXTURE)


def one_product(catalogue, key):
    # Select an intact existing family; do not alter its variants or feed fields.
    return [next(product for product in catalogue if product.product_key == key)]


def assert_preserved(original, contextual):
    assert {
        k: v for k, v in contextual.items() if k not in {"context", "results", "recommendations"}
    } == {k: v for k, v in original.items() if k not in {"results", "recommendations"}}
    for field in ("results", "recommendations"):
        assert [card["product_key"] for card in contextual[field]] == [
            card["product_key"] for card in original[field]
        ]
        for before, after in zip(original[field], contextual[field], strict=True):
            assert {k: v for k, v in after.items() if k not in ANNOTATIONS} == before


def observe(catalogue, case):
    name, key, query, preferences, expected_status, ignored = case
    products = one_product(catalogue, key)
    response = search(query, products)
    profile = scenario(**preferences)
    before = deepcopy((response, products, profile))
    output = apply_context(response, products, profile)
    assert (response, products, profile) == before
    assert_preserved(response, output)
    context = output["context"]
    assert context["synthetic"] is True
    assert context["ignored_preferences"] == {
        key: {"value": value, "reason": "explicit_query"} for key, value in ignored.items()
    }
    assert context["applied_preferences"] == {
        ("os" if key == "preferred_os" else key): value
        for key, value in preferences.items()
        if ("os" if key == "preferred_os" else key) not in ignored
    }
    assert len(output["results"]) == 1
    card = output["results"][0]
    assert card["context_status"] == expected_status
    assert "Синтетический" in card["context_explanation"]
    selected = products[0].variants[0]
    assert card["selected_sku"] == selected.sku
    assert card["url"] == selected.url
    assert card["price"] == selected.price
    assert card["context_evidence"] == (
        {
            "source": "каталог", "product_key": key, "sku": selected.sku,
            "name": selected.name, "description": selected.description, "params": selected.params,
        }
        if expected_status else {}
    )
    return {
        "case": name, "query": query, "profile": profile,
        "expected_status": expected_status, "context": context,
        "understanding": output["understanding"],
        "card": {key: card[key] for key in (
            "product_key", "selected_sku", "url", "price", "context_status",
            "context_evidence", "context_explanation",
        )},
        "full_original_payload_preserved": True,
        "response_sha256": hashlib.sha256(
            json.dumps(output, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
        ).hexdigest(),
    }


@pytest.mark.parametrize("case", CASES, ids=[case[0] for case in CASES])
def test_genuine_context_boundary(catalogue, case):
    observe(catalogue, case)


@pytest.mark.parametrize("invalid", [
    {}, [], "synthetic-purity-audit", False,
    scenario(id=" \t"), scenario(label="\n"), scenario(schema_version=1.0),
    scenario(synthetic=1), scenario(preferred_os=("Windows",)),
    scenario(preferred_os=["Windows", None]), scenario(segment="business"),
    scenario(devices="17"), scenario(users=None),
])
def test_rejection_is_atomic_and_same_dictionary_can_be_repaired(catalogue, invalid):
    products = one_product(catalogue, OFFICE)
    response = search("Microsoft Office 2024 для дома и бизнеса", products)
    before = deepcopy((response, products, invalid))
    with pytest.raises(ValueError):
        apply_context(response, products, invalid)
    assert (response, products, invalid) == before
    if isinstance(invalid, dict):
        repaired = deepcopy(invalid)
        repaired.clear()
        repaired.update(scenario(preferred_os=["Windows"]))
        output = apply_context(response, products, repaired)
        assert output["results"][0]["context_status"] == {"os": "match"}
    assert apply_context(response, products, None) == before[0]


def test_absent_profile_and_nonempty_metadata_only_profile_have_distinct_semantics(catalogue):
    products = one_product(catalogue, MAIL)
    response = search("Dr.Web Mail Security Suite на 17 пользователей", products)
    before = deepcopy((response, products))
    snapshot = apply_context(response, products)
    assert snapshot == response
    assert "context" not in snapshot
    snapshot["understanding"]["constraints"]["users"] = 999
    snapshot["results"][0]["variants"][0]["params"].clear()
    snapshot["recommendations"].append({"synthetic": "mutation control"})
    assert (response, products) == before
    annotated = apply_context(response, products, scenario())
    assert annotated["context"]["applied_preferences"] == {}
    assert annotated["results"][0]["context_status"] == {}
    assert annotated["results"][0]["context_evidence"] == {}
    assert_preserved(response, annotated)


def test_same_id_profile_mutation_and_interleaved_query_aba_are_independent(catalogue):
    office = one_product(catalogue, OFFICE)
    mail = one_product(catalogue, MAIL)
    a = search("Microsoft Office 2024 для дома и бизнеса на Windows", office)
    b = search("Dr.Web Mail Security Suite", mail)
    shared = scenario(preferred_os=["Linux"], users=17)
    original_inputs = deepcopy((a, b, office, mail))
    first = apply_context(a, office, shared)
    expected_first = deepcopy(first)
    shared["preferred_os"][:] = ["Windows", "Linux"]
    shared["users"] = 99
    second = apply_context(b, mail, shared)
    assert first == expected_first  # Includes nested ignored preference lists.
    assert first["context"]["ignored_preferences"]["os"]["value"] == ["Linux"]
    assert second["results"][0]["context_status"] == {"os": "match", "users": "conflict"}
    shared["preferred_os"][:] = ["Linux"]
    shared["users"] = 17
    with ThreadPoolExecutor(max_workers=3) as executor:
        jobs = [
            executor.submit(apply_context, response, products, shared)
            for response, products in ((a, office), (b, mail), (a, office))
        ]
        out_a, out_b, repeated_a = [job.result(timeout=10) for job in jobs]
    assert out_a == repeated_a == first
    assert out_b["results"][0]["context_status"] == {"os": "match", "users": "match"}
    out_a["context"]["ignored_preferences"]["os"]["value"].append("Android")
    out_b["results"][0]["context_evidence"]["params"][0]["value"] = "synthetic edit"
    assert repeated_a == expected_first
    assert shared == scenario(preferred_os=["Linux"], users=17)
    assert (a, b, office, mail) == original_inputs
    assert apply_context(a, office, shared) == first


@pytest.mark.parametrize("changed_field", ["currency", "description", "available"])
def test_stale_serialized_variant_cannot_certify_genuine_selected_sku(catalogue, changed_field):
    products = one_product(catalogue, OFFICE)
    response = search("Microsoft Office 2024 для дома и бизнеса", products)
    valid = apply_context(response, products, scenario(preferred_os=["Windows"], devices=1))
    assert valid["results"][0]["context_status"] == {"os": "match", "devices": "match"}
    # Explicitly synthetic tampering of a response copy; genuine rows stay intact.
    altered = deepcopy(response)
    variant = altered["results"][0]["variants"][0]
    variant[changed_field] = (
        not variant[changed_field] if changed_field == "available" else "synthetic stale value"
    )
    before = deepcopy((altered, products))
    output = apply_context(altered, products, scenario(preferred_os=["Windows"], devices=1))
    card = output["results"][0]
    assert card["context_status"] == {"os": "unknown", "devices": "unknown"}
    assert card["context_evidence"] == {}
    assert "подтверждено данными выбранного SKU" not in card["context_explanation"]
    assert (altered, products) == before
    assert_preserved(altered, output)


if __name__ == "__main__":
    print(json.dumps([observe(parse_feed(FIXTURE), case) for case in CASES],
                     ensure_ascii=False, indent=2, allow_nan=False))
