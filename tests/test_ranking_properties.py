"""Four-card property covers the frozen corpus without reading relevance labels."""

import csv
import json
import random
import string
from pathlib import Path

import pytest

from search.feed import parse_feed
from search.models import Product
from search.rank import search


def test_all_corpus_and_seeded_random_queries_have_four_honest_cards():
    catalog = parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")
    queries = [row["query"] for row in csv.DictReader(open("data/eval/queries.csv"))]
    rng = random.Random(1009)
    queries.extend(
        "".join(rng.choices(string.ascii_letters + "абвгд!? 012", k=rng.randint(1, 35)))
        for _ in range(35)
    )
    for query in queries:
        response = search(query, catalog, limit=1)
        cards = response["results"]
        assert len({c["product_key"] for c in cards}) >= 4, query
        for card in cards:
            assert card["section"] and card["explanation"] and card["score_components"], query
            assert card["selected_sku"] in {v["sku"] for v in card["variants"]}, query
            assert card["score"] == sum(card["score_components"].values())
        json.dumps(response, allow_nan=False)


@pytest.mark.parametrize("query", ["zzqvkkxx", "рецепт торта", "☃🦄", "' OR 1=1 --"])
def test_nonsense_has_no_exact_claims(query):
    catalog = [Product(f"synthetic:{n}", f"Package {n}") for n in range(5)]
    response = search(query, catalog, limit=0)
    assert len(response["results"]) == 4
    assert response["relevant_count"] == 0
    assert all(c["section"].startswith("Популярное") for c in response["results"])
    assert all(not c["relevant"] for c in response["results"])


def test_small_empty_and_duplicate_catalogues_never_invent_products():
    assert search("query", [])["results"] == []
    product = Product("synthetic:one", "One")
    assert len(search("query", [product, product])["results"]) == 1
    assert search("", [product], limit=0)["results"] == []


def test_whitespace_nonempty_input_and_real_catalogue_nonsense():
    catalog = parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")
    for query in (" ", "zzqvkkxx", "рецепт торта", "☃🦄"):
        response = search(query, catalog, limit=1)
        assert len(response["results"]) == 4
        assert response["relevant_count"] == 0
        assert all(c["section"].startswith("Популярное") for c in response["results"])
