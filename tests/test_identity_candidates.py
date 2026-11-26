"""Synthetic query perturbations; supplied names are never typo knowledge."""

from copy import deepcopy
from itertools import permutations

import pytest

from search.identity_candidates import candidate_identities


@pytest.fixture
def identities():
    return [
        {"product_key": "group:121231", "name": "Astra Linux Special Edition"},
        {"product_key": "group:scad", "name": "SCAD"},
        {"product_key": "group:kristall", "name": "SCAD Кристалл"},
        {"product_key": "group:dekor", "name": "SCAD Декор"},
    ]


def test_qualified_brand_transposition_requires_supplied_full_name(identities):
    query = "нужна atsra linux special edition"
    result = candidate_identities(query, identities)
    assert len(result) == 1
    candidate = result[0]
    assert candidate["product_key"] == "group:121231"
    assert candidate["matched"] == query[candidate["start"]:candidate["end"]]
    assert candidate["matched"] == "atsra linux special edition"
    assert candidate["mechanism"] == "typo"
    assert candidate["evidence"]["correction"] == {
        "token_index": 0, "query_token": "atsra", "identity_token": "astra",
        "comparison_query": "atsra", "comparison_identity": "astra",
        "distance": 1, "metric": "damerau_levenshtein", "max_distance": 1,
        "transliteration_used": False,
    }
    assert candidate_identities(query, identities[1:]) == []
    assert candidate_identities(query, []) == []


@pytest.mark.parametrize("query,key", [
    ("scad kristall", "group:kristall"),
    ("SCAD dekor", "group:dekor"),
    ("скад кристалл", "group:kristall"),
])
def test_longer_transliterated_name_survives_exact_prefix(query, key, identities):
    if query.startswith("скад"):
        # Explicit caller-supplied alias assumption, not a phonetic c->k rule.
        identities = deepcopy(identities)
        identities[1]["aliases"] = ["скад"]
        identities[2]["aliases"] = ["скад кристалл"]
    result = candidate_identities(query, identities)
    assert [row["product_key"] for row in result] == [key, "group:scad"]
    assert result[0]["mechanism"] == ("exact" if query.startswith("скад") else "translit")
    assert not result[0]["evidence"]["correction"]
    assert result[0]["matched"] == query


def test_nonmechanical_spelling_requires_explicit_alias(identities):
    assert candidate_identities("скад кристалл", identities) == []


@pytest.mark.parametrize("query", [
    "Veeam Backup Enterprise", "veeam backup enterprise", "veeаm backup enterprise",
    "veaem backup enterprise", "veem backup enterprise", "veeamx backup enterprise",
])
def test_novel_named_family_uses_same_matching_rules(query):
    records = [{"product_key": "veeam", "name": "Veeam Backup Enterprise"}]
    result = candidate_identities(query, records)
    assert len(result) == 1
    assert result[0]["product_key"] == "veeam"
    assert result[0]["matched"] == query


def test_exact_full_name_outranks_corrected_and_duplicate_alias():
    records = [
        {"product_key": "corrected", "name": "Veeam Backup Enterprise"},
        {"product_key": "exact", "name": "Veaem Backup Enterprise",
         "aliases": ["Veaem Backup Enterprise", "veaem backup enterprise"]},
    ]
    result = candidate_identities("Veaem Backup Enterprise", records)
    assert [row["product_key"] for row in result] == ["exact", "corrected"]
    assert result[0]["source_kind"] == "name"
    assert result[0]["mechanism"] == "exact"
    assert result[1]["mechanism"] == "typo"


@pytest.mark.parametrize("query", [
    "atsra linux professional edition", "atsra linux special edtion",
    "atsra linux speical edition", "axxxra linux special edition",
    "atraa linux special edition", "atsra linux special editionplus",
    "atsra linuxspecial edition", "xatsrax linux special edition",
])
def test_unknown_qualifiers_and_excessive_edits_do_not_match(query, identities):
    assert candidate_identities(query, identities) == []


@pytest.mark.parametrize("query", [
    "Veaem Backup Ultimate", "Veaem Backup Enterprise 2099",
    "Veaem Backup Enterprise 2025", "Veaem Backup Enterprise 2024.1",
    "Veaem Backup Enterprise 20..24", "Veaem Backup Enterprise -2024",
])
def test_unknown_plan_year_and_malformed_numeric_text_are_not_rewritten(query):
    records = [{"product_key": "v2024", "name": "Veeam Backup Enterprise 2024"}]
    result = candidate_identities(query, records)
    # A sign is a separator in the existing normalizer; no new interpretation
    # of numeric validity is made by this mention-only helper.
    if query.endswith("-2024"):
        assert result[0]["matched"] == query
    else:
        assert result == []


@pytest.mark.parametrize("query", [
    "Orino Suite 5.1", "Orino Suite 5..0", "Orino Suite 5.0.1", "Orino Suite 50",
])
def test_version_tokens_never_receive_edits(query):
    assert candidate_identities(query, [{"product_key": "o", "name": "Orion Suite 5.0"}]) == []


def test_unmatched_suffix_is_retained_in_original_query_not_a_verdict(identities):
    query = "atsra linux special edition 2099 unknown plan"
    row = candidate_identities(query, identities)[0]
    assert row["matched"] == "atsra linux special edition"
    assert query[row["end"]:] == " 2099 unknown plan"
    assert not {"relevance", "constraint_status", "entitlement", "supported"} & row.keys()


@pytest.mark.parametrize("query,name,matched", [
    ("🙂 купить Ａｓｔｒａ—Linux Special Edition!", "Astra Linux Special Edition",
     "Ａｓｔｒａ—Linux Special Edition"),
    ("нет Cafe\u0301 Suite, нужен другой", "Café Suite", "Cafe\u0301 Suite"),
    ("до oﬃce Suite после", "office Suite", "oﬃce Suite"),
    ("до И\u0306ота Suite после", "Йота Suite", "И\u0306ота Suite"),
    ("до Suite все\u0308 после", "Suite всё", "Suite все\u0308"),
    ("до CSP5,0 после", "CSP 5.0", "CSP5,0"),
])
def test_original_unicode_offsets_and_normalization(query, name, matched):
    row = candidate_identities(query, [{"product_key": "unicode", "name": name}])[0]
    assert row["start"] == query.index(matched)
    assert row["end"] == query.index(matched) + len(matched)
    assert row["matched"] == query[row["start"]:row["end"]] == matched
    assert row["source_name"] == name
    assert row["mechanism"] == "normalization"


def test_explicit_alias_and_separate_mentions_preserve_source_and_polarity_spans():
    records = [{"product_key": "suite", "name": "Current Suite",
                "aliases": ["Исторический Комплект"]}]
    query = "не исторический комплект; нужен Исторический Комплект"
    result = candidate_identities(query, records)
    assert len(result) == 2
    assert result[0]["start"] == 3
    assert result[1]["start"] == query.index("Исторический")
    assert all(row["source_name"] == records[0]["aliases"][0] for row in result)
    assert all(row["source_kind"] == "alias" for row in result)
    assert all(row["name"] == "Current Suite" for row in result)
    assert candidate_identities(query, [{"product_key": "suite", "name": "Current Suite"}]) == []


def test_deterministic_order_and_deep_mutation_isolation(identities):
    records = identities[1:] + [
        {"product_key": "another", "name": "SCAD Кристалл",
         "aliases": ["SCAD Kristall", "scad kristall"], "metadata": {"source": ["kept"]}},
    ]
    before = deepcopy(records)
    expected = candidate_identities("scad kristall", records)
    for order in permutations(records):
        assert candidate_identities("scad kristall", iter(order)) == expected
    assert records == before
    expected[0]["evidence"]["correction"]["injected"] = True
    expected[0]["name"] = "mutated"
    assert records == before
    assert candidate_identities("scad kristall", records) != expected


@pytest.mark.parametrize("query,records,error", [
    (None, [], TypeError), ("x", [None], TypeError),
    ("x", [{"name": "x"}], TypeError),
    ("x", [{"product_key": "", "name": "x"}], ValueError),
    ("x", [{"product_key": "x", "name": "!!!"}], ValueError),
    ("x", [{"product_key": "x", "name": "x", "aliases": "x"}], TypeError),
    ("x", [{"product_key": "x", "name": "x", "aliases": [None]}], TypeError),
    ("x", [{"product_key": "x", "name": "x", "aliases": [""]}], ValueError),
])
def test_malformed_input_fails_explicitly(query, records, error):
    with pytest.raises(error):
        candidate_identities(query, records)


def test_no_fuzzy_single_token_names_or_arbitrary_substrings(identities):
    records = identities + [{"product_key": "brand", "name": "Veeam"}]
    for query in ("Veaem", "xSCADx", "astra", "", "!!!"):
        assert candidate_identities(query, records) == []
