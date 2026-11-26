"""Independent order audit: synthetic controls and unchanged genuine fixture rows."""

import random
from itertools import permutations
from pathlib import Path

import pytest

from search.feed import parse_feed
from search.models import Product, Variant
from search.normalize import correct_layout
from search.rank import search
from search.suggest import suggest
from search.understand import understand


def orders(products):
    """Endpoints plus seeded shuffles; exhaust all orders for minimal witnesses."""
    indices = list(range(len(products)))
    candidates = [tuple(indices), tuple(reversed(indices))]
    if len(products) <= 3:
        candidates.extend(permutations(indices))
    else:
        for seed in (17, 83, 211, 997):
            shuffled = indices.copy()
            random.Random(seed).shuffle(shuffled)
            candidates.append(tuple(shuffled))
    for order in dict.fromkeys(candidates):
        yield [products[i] for i in order]


def synthetic(key, name, *, hardware=False, vendor="Audit Lab"):
    return Product(
        f"synthetic:{key}", name, vendor,
        product_type="электроника" if hardware else "софт",
        category_ids=["synthetic:hardware" if hardware else "synthetic:software"],
        category_path=["Серверы" if hardware else "Программное обеспечение"],
        variants=[Variant(key, name, f"https://example.invalid/{key}", price=71, available=True)],
        available=True,
    )


def keys(understanding):
    return {e["product_key"] for e in understanding.entities if "product_key" in e}


NAMES = [
    "Velora Ledger", "Neroli Archive", "Caldera Telemetry", "Saffron Gateway",
    "Lunaris Studio", "Juniper Signal", "Marigold Console", "Quartz Relay",
]
CONSTRAINTS = {"version": "7.3", "year": 2027, "users": 9, "duration_months": 24}
QUALIFIERS = " версии 7.3 2027 для 9 пользователей на 2 года"


@pytest.mark.parametrize("name", NAMES)
def test_a1_novel_exact_identity_and_purchase_constraints(tmp_path, name):
    target = synthetic("target", name)
    # A shorter name, vendor collision, incidental platform mention, and hardware
    # are deliberately independent competitors, not equally named identities.
    products = [
        target, synthetic("short", name.split()[0]),
        synthetic("vendor", "Unrelated Workflow", vendor=name),
        synthetic("incidental", f"Connector for {name}"),
        synthetic("hardware", "Rack Server QX", hardware=True),
    ]
    for ordered in orders(products):
        witness = [p.product_key for p in ordered]
        understood = understand(name + QUALIFIERS, ordered, knowledge_dir=tmp_path)
        assert keys(understood) == {target.product_key}, witness
        assert understood.constraints == CONSTRAINTS, witness
        result = search(name + QUALIFIERS, ordered, knowledge_dir=tmp_path)
        assert result["results"][0]["product_key"] == target.product_key, witness
        assert result["understanding"]["constraints"] == CONSTRAINTS, witness
        # Suggestion is tested with the full identity: purchase-clause parsing and
        # arbitrary short-prefix target presence are outside its public contract.
        cards = suggest(name, ordered, knowledge_dir=tmp_path)["products"]
        assert cards[0]["product_key"] == target.product_key, witness


@pytest.fixture(scope="module")
def genuine():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


@pytest.mark.parametrize(
    "query,key",
    [("анидеск", "group:306539"), ("сканер-вс", "group:46421"),
     ("Программа КриптоПро CSP 5.0", "group:22268"),
     ("MDaemon Messaging Server", "group:16940")],
)
def test_a1_genuine_names_and_sourced_one_target_aliases(genuine, query, key):
    by_key = {p.product_key: p for p in genuine}
    products = [by_key[k] for k in (key, *[k for k in (
        "group:121231", "group:3761", "group:64086", "group:279605"
    ) if k != key])]
    for ordered in orders(products):
        witness = [p.product_key for p in ordered]
        understood = understand(query, ordered)
        assert keys(understood) == {key}, witness
        assert search(query, ordered)["results"][0]["product_key"] == key, witness
        assert suggest(query, ordered)["products"][0]["product_key"] == key, witness
        if query in {"анидеск", "сканер-вс"}:
            assert understood.sources and understood.sources[0]["source"], witness


@pytest.mark.parametrize(
    "correction,edition",
    [("literal", "Common"), ("layout", "Common"),
     ("literal", "Education"), ("layout", "Education"),
     ("translit", "Common"), ("typo", "Common")],
)
def test_a2_missing_explicit_edition_is_not_a_strict_identity(tmp_path, correction, edition):
    base = "Velora Archive"
    query = {
        "literal": f"{base} {edition} Edition",
        "layout": correct_layout(f"{base} {edition} Edition", "en_to_ru"),
        "translit": "велора архив Common Edition",
        "typo": "Velora Arhcive Common Edition",
    }[correction]
    products = [synthetic("special", f"{base} Special Edition"), synthetic("short", base)]
    for ordered in orders(products):
        witness = (query, [p.product_key for p in ordered])
        understood = understand(query + QUALIFIERS, ordered, knowledge_dir=tmp_path)
        assert keys(understood) == set(), witness
        expected = {**CONSTRAINTS, "edition": f"{edition.lower()} edition"}
        assert understood.constraints == expected, witness
        result = search(query + QUALIFIERS, ordered, knowledge_dir=tmp_path)
        assert result["understanding"]["constraints"] == understood.constraints, witness
        assert not any(c["section"] == "Точное совпадение" for c in result["results"]), witness
        assert suggest(query, ordered, knowledge_dir=tmp_path)["products"] == [], witness
    if correction in {"literal", "layout"}:
        # Availability counterfactual proves these four controls exercise actual
        # exact/layout recognition, rather than merely unrecognised nonsense.
        available = synthetic("requested", f"{base} {edition} Edition")
        for ordered in orders([*products, available]):
            understood = understand(query + QUALIFIERS, ordered, knowledge_dir=tmp_path)
            assert keys(understood) == {available.product_key}
            assert understood.constraints == expected
            assert search(query + QUALIFIERS, ordered, knowledge_dir=tmp_path)["results"][0][
                "product_key"
            ] == available.product_key
            assert suggest(query, ordered, knowledge_dir=tmp_path)["products"][0][
                "product_key"
            ] == available.product_key


def test_permutation_generator_reproducible_and_nonempty():
    products = [synthetic(str(i), f"Neutral {i}") for i in range(5)]
    first = [[p.product_key for p in order] for order in orders(products)]
    assert first == [[p.product_key for p in order] for order in orders(products)]
    assert len(first) == 6
    assert all(set(order) == {p.product_key for p in products} for order in first)


def test_genuine_csp_short_form_observation(genuine):
    """Known recall gap is recorded separately, never counted as a passing identity case."""
    target = next(p for p in genuine if p.product_key == "group:22268")
    query = "КриптоПро CSP 5.0"
    assert keys(understand(query, [target])) == {target.product_key}
    assert search(query, [target])["results"][0]["product_key"] == target.product_key
    # T-1149 owns recall: allow its future correction without encoding this
    # historical empty response as a requirement. Contradictory keys still fail.
    suggested = suggest(query, [target])["products"]
    assert {c["product_key"] for c in suggested} <= {target.product_key}


@pytest.mark.parametrize("layout", [False, True])
def test_a2_genuine_unavailable_edition_subset(genuine, layout):
    by_key = {p.product_key: p for p in genuine}
    products = [by_key[k] for k in ("group:121231", "group:306539", "group:279605")]
    query = "Astra Linux Common Edition"
    if layout:
        query = correct_layout(query, "en_to_ru")
    for ordered in orders(products):
        expected = {
            "edition": "common edition", "os": ["Astra Linux"], **CONSTRAINTS,
            "unavailable_identity": "astra linux common edition 7.3 2027",
        }
        understood = understand(query + QUALIFIERS, ordered)
        assert keys(understood) == set()
        assert understood.constraints == expected
        result = search(query + QUALIFIERS, ordered)
        assert result["understanding"]["constraints"] == expected
        assert not any(c["section"] == "Точное совпадение" for c in result["results"])
        assert suggest(query, ordered)["products"] == []
