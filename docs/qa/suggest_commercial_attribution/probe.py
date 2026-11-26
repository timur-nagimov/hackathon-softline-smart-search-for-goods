"""Record tiny synthetic public-entry evidence without a feed or listening server.

Run: uv run --offline --no-sync python docs/qa/suggest_commercial_attribution/probe.py
"""

import hashlib
import json
import platform
import runpy
import subprocess
import sys
from copy import deepcopy
from datetime import UTC, datetime
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from search.api import create_app
from search.suggest import clear_cache, suggest

ROOT = Path(__file__).resolve().parents[3]
TEST = ROOT / "tests/test_suggest_commercial_attribution.py"
helpers = runpy.run_path(str(TEST))
synthetic_product = helpers["synthetic_product"]
assert_offer = helpers["assert_offer"]
QUERY = helpers["QUERY"]


def record(directory):
    observations = []

    def observe(case, product, sku, label, *, http=False):
        clear_cache()
        products = [product]
        if http:
            with TestClient(create_app(products=products, knowledge_dir=directory)) as client:
                response = client.get("/suggest", params={"q": QUERY})
                assert response.status_code == 200
                actual = response.json()
        else:
            actual = suggest(QUERY, products, directory)
        offer = next(v for v in product.variants if v.sku == sku)
        assert_offer(actual, product, sku, label)
        observations.append({
            "case": case,
            "entry": "GET /suggest (TestClient; no listening socket)" if http else "suggest",
            "query": QUERY,
            "input": product.to_dict(),
            "expected": {
                "sku": sku, "price": offer.price, "url": offer.url,
                "price_label": label,
                "available_if_emitted": offer.available,
                "currency_if_emitted": offer.currency,
            },
            "actual": actual,
            "verdict": "pass",
        })

    for http in (False, True):
        observe("mixed-fields", synthetic_product(), "synthetic:selected", "25 USD", http=http)
    product = synthetic_product()
    product.variants[0].url = product.variants[1].url
    observe("shared-url", product, "synthetic:selected", "25 USD")
    product = synthetic_product()
    for offer in product.variants:
        offer.available = False
    product.available = False
    observe("all-unavailable", product, "synthetic:unavailable", "1 EUR")
    product = synthetic_product()
    for offer in product.variants:
        offer.available = offer.sku == "synthetic:unknown"
    observe("only-available-price-unknown", product, "synthetic:unknown", "Цена по запросу")
    product = synthetic_product()
    for index, order in enumerate(permutations(product.variants)):
        reordered = deepcopy(product)
        reordered.variants = deepcopy(list(order))
        observe(f"source-order-{index:02}", reordered, "synthetic:selected", "25 USD")
    return observations


if __name__ == "__main__":
    with TemporaryDirectory() as temporary:
        observations = record(Path(temporary))
    evidence = {
        "task": "T-1393",
        "scope": "Entirely synthetic; no feed, market, frontend or latency certification",
        "recorded_at": datetime.now(UTC).isoformat(),
        "hostname": platform.node(),
        "python": sys.version,
        "revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
        ).strip(),
        "sha256": {
            str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in [TEST, Path(__file__), ROOT / "src/search/suggest.py",
                         ROOT / "src/search/api.py", ROOT / "src/search/models.py"]
        },
        "observations": observations,
    }
    output = Path(__file__).with_name("observations.json")
    output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(observations)} public-entry observations passed; wrote {output}")
