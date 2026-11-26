"""Bounded T-1373 public transport audit; CLI emits ASCII-safe JSON to stdout only.

Catalogue rows are unchanged genuine fixture families. Only requests are synthetic.
No listener, full index, output path or external acquisition is used.
"""

import argparse
import hashlib
import json
import subprocess
import sys
from contextlib import ExitStack
from copy import deepcopy
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed

KEY = "group:391338"
SKU = "473582"
QUERY = "Microsoft Office 2024 для дома и бизнеса"
NONBMP = QUERY + " 🧪𝄞"
KEYS = {KEY, "group:165034", "group:344604", "group:414853"}
FEED = project_path("tests/fixtures/feed_sample.xml")
SELECTION = urlencode({"product_key": KEY, "sku": SKU})


class ScopeWitness:
    """Observe actual ASGI entry without changing decoding, routing or handlers."""

    def __init__(self, app):
        self.app = app
        self.requests = []

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            self.requests.append({
                "method": scope["method"], "path": scope["path"],
                "query_string_hex": scope["query_string"].hex(),
            })
        await self.app(scope, receive, send)


def _hashes():
    paths = [FEED, *project_path("knowledge").rglob("*"),
             *project_path("data/eval").rglob("*")]
    return {str(p.relative_to(project_path("."))): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths) if p.is_file()}


def _rows(products):
    return [p.to_dict() for p in products]


def _assert_identity(response):
    assert response.status_code == 200, response.text
    data = response.json()
    card = data["results"][0]
    assert card["relevant"]
    assert (card["product_key"], card["selected_sku"], card["price"], card["url"]) == (
        KEY, SKU, 36584.0, "https://store.softline.ru/microsoft/ep2-06605-473582/",
    )
    assert card["constraint_status"]["year"] == "match"
    return data


def _safe_response(response, products):
    assert "Traceback" not in response.text
    assert "UnicodeEncodeError" not in response.text
    assert str(project_path(".")) not in response.text
    assert response.status_code < 500, response.text
    if response.status_code == 200:
        data = response.json()
        for card in data.get("results", []):
            assert card["product_key"] in KEYS
            source = next(p for p in products if p.product_key == card["product_key"])
            variant = next(v for v in source.variants if v.sku == card["selected_sku"])
            assert (card["price"], card["url"]) == (variant.price, variant.url)
            assert card["selected_sku"] in {v["sku"] for v in card["variants"]}
        if "sku" in data:
            assert (data["product_key"], data["sku"]) == (KEY, SKU)


def cases():
    """Novel encodings, plus opaque SKU and repeated malformed-value boundaries."""
    probes = []
    for label, wire, decoded in [
        ("overlong-slash", "%C0%AF", "\ufffd\ufffd"),
        ("above-unicode-max", "%F4%90%80%80", "\ufffd\ufffd\ufffd\ufffd"),
        ("encoded-high-surrogate", "%ED%A0%80", "\ufffd\ufffd\ufffd"),
    ]:
        for path in ("/search", "/suggest", "/variant-badges"):
            prefix = SELECTION + "&" if path == "/variant-badges" else ""
            probes.append((label + path, path + "?" + prefix + "q=" + wire,
                           {}, 200, decoded))
    for path in ("/search", "/suggest", "/variant-badges"):
        prefix = SELECTION + "&" if path == "/variant-badges" else ""
        probes.append(("embedded-nul" + path, path + "?" + prefix + "q=x%00y",
                       {}, 422, None))
        probes.append(("client-lone-surrogate" + path, path,
                       {"params": {"q": "\ud800", **(
                           {"product_key": KEY, "sku": SKU} if prefix else {})}},
                       None, None))
    probes.extend([
        ("nul-discarded-first", "/search?q=%00&q=" + urlencode({"q": QUERY})[2:],
         {}, 200, QUERY),
        ("nul-final-value", "/suggest?q=Microsoft&q=%00", {}, 422, None),
        ("invalid-utf8-sku", "/variant-badges?product_key=" + KEY + "&sku=" + SKU
         + "%ED%B0%80", {}, 404, None),
        ("nul-sku-cannot-truncate", "/variant-badges?" + SELECTION + "%00",
         {}, 422, None),
        ("duplicate-sku-last-is-foreign", "/variant-badges?" + SELECTION + "&sku=195981",
         {}, 404, None),
        ("json-surrogate-get-body-ignored", "/search?" + urlencode({"q": QUERY}),
         {"content": b'{"q":"\\ud800"}',
          "headers": {"content-type": "application/json"}}, 200, QUERY),
        ("json-surrogate-post-unsupported", "/suggest",
         {"method": "POST", "content": b'{"q":"\\udfff"}',
          "headers": {"content-type": "application/json"}}, 405, None),
        ("client-json-surrogate", "/search",
         {"method": "POST", "json": {"q": "\ud800"}}, None, None),
        ("hostile-url-is-opaque-sku", "/variant-badges?" + SELECTION + "&sku="
         + urlencode({"sku": "javascript:alert(1)🧪"})[4:], {}, 404, None),
        ("hostile-text-is-json", "/search?" + urlencode({"q": "<script>🧪</script>"}),
         {}, 200, "<script>🧪</script>"),
        ("nonbmp-exact-query", "/search?" + urlencode({"q": NONBMP}), {}, 200, NONBMP),
        ("nonbmp-selection", "/variant-badges?" + SELECTION + "&"
         + urlencode({"q": NONBMP}), {}, 200, NONBMP),
    ])
    return probes


def run_audit(root):
    """Run once; every attempted probe, including client rejection, gets recovery."""
    source_hashes = _hashes()
    products = [p for p in parse_feed(FEED) if p.product_key in KEYS]
    peer_products = [p for p in parse_feed(FEED) if p.product_key == "group:306539"]
    assert {p.product_key for p in products} == KEYS
    original, peer_original = deepcopy(_rows(products)), deepcopy(_rows(peer_products))
    # Independent literal source witness, without using ranking as its own oracle.
    offer = ElementTree.parse(FEED).find(f".//offer[@id='{SKU}']")
    assert offer is not None and offer.get("group_id") == "391338"
    assert offer.findtext("url") == "https://store.softline.ru/microsoft/ep2-06605-473582/"
    assert float(offer.findtext("price")) == 36584.0
    observations = []
    app = create_app(products=products, baseline_dir=root / "baseline")
    witness = ScopeWitness(app)
    peer_app = create_app(products=peer_products, baseline_dir=root / "peer-baseline")
    with ExitStack() as stack:
        client = stack.enter_context(TestClient(witness, raise_server_exceptions=False))
        peer = stack.enter_context(TestClient(peer_app, raise_server_exceptions=False))
        snapshot, peer_snapshot = deepcopy(_rows(app.state.products)), deepcopy(
            _rows(peer_app.state.products))
        healthy_search = _assert_identity(client.get("/search", params={"q": QUERY}))
        healthy_suggest = client.get("/suggest", params={"q": "Microsoft Office"})
        assert healthy_suggest.status_code == 200
        assert KEY in {p["product_key"] for p in healthy_suggest.json()["products"]}
        peer_healthy = peer.get("/search", params={"q": "AnyDesk на 12 месяцев"})
        assert peer_healthy.status_code == 200
        assert peer_healthy.json()["results"][0]["selected_sku"] == "402265"
        for label, url, kwargs, status, decoded in cases():
            count = len(witness.requests)
            request_options = dict(kwargs)
            method = request_options.pop("method", "GET")
            observation = {"case": label, "method": method, "url": url,
                           "request_options": {k: (v.decode("ascii") if isinstance(v, bytes)
                                                   else v) for k, v in request_options.items()}}
            try:
                try:
                    response = client.request(method, url, **request_options)
                except UnicodeEncodeError as error:
                    assert status is None and len(witness.requests) == count
                    observation.update(boundary="client-before-ASGI", status=None,
                                       response=None, exception_type=type(error).__name__)
                else:
                    observation.update(
                        boundary="API-validation" if response.status_code == 422 else "API",
                        status=response.status_code, response_headers=dict(response.headers),
                        response_body=response.text, asgi=witness.requests[count:],
                    )
                    assert len(witness.requests) == count + 1
                    assert response.status_code == status, observation
                    _safe_response(response, products)
                    if decoded is not None and not url.startswith("/suggest"):
                        assert response.json()["query"] == decoded
                    if label == "nonbmp-exact-query":
                        _assert_identity(response)
                    if label == "nonbmp-selection":
                        assert response.json()["constraint_status"] == {"year": "match"}
            finally:
                # These execute even when a probe finds a defect. Do not let bad
                # transport silently poison interpretation caches or another app.
                recovered = client.get("/search", params={"q": QUERY})
                assert _assert_identity(recovered) == healthy_search
                suggestion = client.get("/suggest", params={"q": "Microsoft Office"})
                assert suggestion.status_code == 200
                assert suggestion.json() == healthy_suggest.json()
                isolated = peer.get("/search", params={"q": "AnyDesk на 12 месяцев"})
                assert isolated.status_code == 200 and isolated.json() == peer_healthy.json()
                assert _rows(app.state.products) == snapshot
                assert _rows(peer_app.state.products) == peer_snapshot
                assert _rows(products) == original and _rows(peer_products) == peer_original
                assert _hashes() == source_hashes
                observation["recovery"] = {
                    "search": 200, "suggest": 200, "peer": 200,
                    "selected_sku": SKU, "source_hashes_unchanged": True,
                    "catalogues_unchanged": True,
                }
            observations.append(observation)
    return {
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "python": sys.version,
        "packages": {name: version(name) for name in ("fastapi", "starlette", "httpx")},
        "source_hashes": source_hashes,
        "catalogue_keys": sorted(KEYS), "synthetic_requests_only": True,
        "source_witness": next(
            row for row in original if row["product_key"] == KEY),
        "observations": observations,
    }


@pytest.fixture(scope="module")
def audit(tmp_path_factory):
    return run_audit(tmp_path_factory.mktemp("invalid-unicode"))


def test_a1_complete_transport_observations_and_source_control(audit):
    observations = audit["observations"]
    assert len(observations) == len(cases()) >= 4
    assert sum(o["boundary"] == "client-before-ASGI" for o in observations) == 4
    assert all(o["response_body"] for o in observations if o["status"] is not None)
    assert audit["revision"] and audit["source_witness"]["product_key"] == KEY


def test_a2_every_probe_has_healthy_isolated_recovery(audit):
    for observation in audit["observations"]:
        assert observation["recovery"] == {
            "search": 200, "suggest": 200, "peer": 200, "selected_sku": SKU,
            "source_hashes_unchanged": True, "catalogues_unchanged": True,
        }


def test_cli_real_report():
    result = subprocess.run([sys.executable, __file__, "--report"], capture_output=True,
                            text=True, timeout=60, check=True)
    report = json.loads(result.stdout)
    assert len(report["observations"]) == len(cases())
    assert next(o for o in report["observations"] if o["case"] == "nonbmp-selection")[
        "response_body"] == json.dumps({
            "product_key": KEY, "sku": SKU, "badges": [], "query": NONBMP,
            "constraint_status": {"year": "match"},
        }, ensure_ascii=False, separators=(",", ":"))


@pytest.mark.parametrize("alias", ["source", "symlink", "hardlink"])
def test_cli_has_no_output_path_that_can_overwrite_source(tmp_path, alias):
    source = tmp_path / "source.json"
    source.write_text('{"preserve":"🧪"}', encoding="utf-8")
    target = source
    if alias != "source":
        target = tmp_path / alias
        if alias == "symlink":
            target.symlink_to(source)
        else:
            target.hardlink_to(source)
    before = source.read_bytes()
    result = subprocess.run([sys.executable, __file__, "--report", "--output", str(target)],
                            capture_output=True, text=True, timeout=20)
    assert result.returncode == 2 and "unrecognized arguments" in result.stderr
    assert source.read_bytes() == before and target.read_bytes() == before
    assert not result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true", required=True,
                        help="run bounded public-entry-point probes and emit JSON to stdout")
    parser.parse_args()
    with TemporaryDirectory(prefix="invalid-unicode-") as root:
        report = run_audit(Path(root))
    print(json.dumps(report, ensure_ascii=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
