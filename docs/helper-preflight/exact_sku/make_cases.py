"""Build complete synthetic review inputs without consulting helper output."""

import json
from copy import deepcopy
from pathlib import Path

from search.models import Product, Variant

ROOT = Path(__file__).resolve().parent


def product(key, sku, raw=None):
    return Product(
        product_key=key,
        name="Synthetic review family",
        variants=[Variant(
            sku=sku,
            name="Synthetic review offer",
            url="https://example.test/offer/" + key,
            price=137.0,
            available=True,
            raw_fields=raw or {},
        )],
    ).to_dict()


def resolution(key, sku, explicit=False, ambiguous=False):
    return dict(product_key=key, sku=sku, explicit=explicit, ambiguous=ambiguous)


def build_cases():
    cases = []

    def add(cid, reason, query, products, result):
        cases.append(dict(
            id=cid,
            rationale=reason,
            input=dict(query=query, products=deepcopy(products)),
            expected=result,
        ))

    nfc = "Caf\u00e9-842Q"
    nfd = "Cafe\u0301-842Q"
    pair = [product("group:nfc", nfc), product("group:nfd", nfd)]
    add("nfc-distinct", "Canonical equivalence is not literal source identity.",
        nfc, pair, resolution("group:nfc", nfc))
    add("nfd-distinct", "Decomposed source spelling remains a distinct exact identifier.",
        "sKu " + nfd, pair, resolution("group:nfd", nfd, True))
    add("canonical-equivalent-absent", "Normalization cannot manufacture an absent identifier.",
        nfc, [pair[1]], None)
    add("case-sensitive-sharp-s", "Casefold-equivalent source identifiers must not collapse.",
        "SkU Stra\u00dfe-842Q", [product("group:sharp", "Stra\u00dfe-842Q"),
                                product("group:ss", "STRASSE-842Q")],
        resolution("group:sharp", "Stra\u00dfe-842Q", True))
    add("nested-marker-literal", "A source identifier beginning SKU- is literal after one marker.",
        "sKU SKU-842Q", [product("group:marker", "SKU-842Q")],
        resolution("group:marker", "SKU-842Q", True))
    products = [product("group:clause", "BOUND-842Q")]
    for cid, query, reason in [
        ("marker-no-boundary", "SKUBOUND-842Q", "A marker needs whitespace before the identifier."),
        ("marker-colon", "SKU: BOUND-842Q", "Colon grammar is outside the promised marker form."),
        ("positive-plus-negative-clause", "SKU BOUND-842Q новая лицензия, не продление",
         "Remaining purchase clauses must reach the constraint interpreter."),
        ("disjunctive-clause", "SKU BOUND-842Q или SKU OTHER-843Q",
         "A disjunction cannot choose one exact offer."),
        ("negative-first-clause", "не продление, SKU BOUND-842Q",
         "A reordered exclusion cannot become a whole identifier."),
    ]:
        add(cid, reason, query, products, None)
    source = product("group:provenance", "META-842Q", {
        "observation": {"date": "2026-11-24", "source": "feed:A"},
        "sales_notes": "minimum 3",
    })
    second = deepcopy(source["variants"][0])
    second["raw_fields"]["observation"]["date"] = "2026-11-25"
    source["variants"].append(second)
    add("nested-source-date-conflict",
        "Equal commercial values do not erase contradictory nested source observation dates.",
        "SKU META-842Q", [source], resolution(None, "META-842Q", True, True))
    source["variants"].reverse()
    add("nested-source-date-reversed", "Reversing contradictory rows cannot select the first row.",
        "SKU META-842Q", [source], resolution(None, "META-842Q", True, True))
    year = [product("group:year", "2038")]
    add("bare-future-year", "An existing 20xx identifier can denote a release year.",
        "2038", year, resolution(None, "2038", False, True))
    add("explicit-future-year", "An explicit marker disambiguates the unique catalogue key.",
        "sKu 2038", year, resolution("group:year", "2038", True))
    add("absent-future-year", "An absent year cannot invent even an ambiguous source offer.",
        "2037", year, None)
    add("literal-outer-whitespace", "Only surrounding query whitespace is trimmed.",
        "\t\nSKU " + nfd + "\u00a0", pair, resolution("group:nfd", nfd, True))
    return cases


if __name__ == "__main__":
    cases = build_cases()
    (ROOT / "cases.json").write_text(
        json.dumps(cases, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {len(cases)} independent expected-output cases; no helper execution")
