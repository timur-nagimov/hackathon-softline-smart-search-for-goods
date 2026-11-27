"""Profile the all-corpus ranking property loop."""

import cProfile
import csv
import pstats
import sys
import time
from pathlib import Path

from search.feed import parse_feed
from search.rank import search

ROOT = Path(sys.argv[1])
catalog = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
queries = [row["query"] for row in csv.DictReader(open(ROOT / "data/eval/queries.csv"))]
print(len(queries), "queries", len(catalog), "products")
start = time.perf_counter()
for query in queries[:20]:
    search(query, catalog, limit=1)
print(f"warm 20: {time.perf_counter() - start:.2f}s")
profile = cProfile.Profile()
profile.enable()
start = time.perf_counter()
for query in queries[20:120]:
    search(query, catalog, limit=1)
elapsed = time.perf_counter() - start
profile.disable()
print(f"100 queries: {elapsed:.2f}s")
pstats.Stats(profile).sort_stats("cumulative").print_stats(35)
