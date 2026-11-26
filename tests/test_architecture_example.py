"""Execute the published example against original feed bytes from an unrelated cwd."""

import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

from search import project_path


def test_documented_fixture_example(tmp_path):
    document = project_path("docs/architecture.md").read_text(encoding="utf-8")
    code = re.search(
        r"<!-- architecture-example -->\s*\x60\x60\x60python\n(.*?)\x60\x60\x60", document, re.S
    ).group(1)
    # TestClient uses ASGI in-process. Deny external connections and server binds.
    guard = (
        "import socket\n"
        "def forbidden(*args, **kwargs):\n"
        "    raise AssertionError('Example attempted network or server access')\n"
        "socket.create_connection = forbidden\n"
        "socket.socket.connect = forbidden\n"
        "socket.socket.connect_ex = forbidden\n"
        "socket.socket.bind = forbidden\n"
    )
    script = tmp_path / "architecture-example.py"
    script.write_text(guard + code, encoding="utf-8")
    env = {**os.environ, "SEARCH_PROJECT_ROOT": str(project_path("."))}
    completed = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
        check=True,
    )
    observed = json.loads(completed.stdout)
    # Independent XML oracle prevents parser/card agreement from masking rebinding.
    offers = {
        offer.attrib["id"]: offer
        for offer in ET.parse(project_path("tests/fixtures/feed_sample.xml")).iter("offer")
    }
    cards = observed["results"]
    assert len({card["product_key"] for card in cards}) == len(cards) >= 4
    for card in cards:
        offer = offers[card["selected_sku"]]
        expected_key = (
            "group:" + offer.attrib["group_id"]
            if offer.attrib.get("group_id")
            else "url:" + offer.findtext("url")
        )
        assert card["product_key"] == expected_key
        assert card["url"] == offer.findtext("url")
        raw_price = float(offer.findtext("price") or 0)
        assert card["price"] == (raw_price or None)
    assert observed["selection"]["sku"] == cards[0]["selected_sku"]
    assert observed["selection"]["query"] == "крипто про csp 5.0"
    groups = observed["suggestions"]
    assert set(groups) == {"queries", "categories", "products"}
    assert all(groups.values())
    for item in groups["products"]:
        matching = [o for o in offers.values() if o.findtext("url") == item["url"]]
        assert matching
        assert any(item["price"] == (float(o.findtext("price") or 0) or None) for o in matching)
