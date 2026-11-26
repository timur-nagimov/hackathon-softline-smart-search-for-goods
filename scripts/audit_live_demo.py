"""Bounded actual demo audit; run with uv --offline --no-sync --with playwright.

Only external requests are aborted; local API responses are never substituted.
"""

import argparse
import base64
import hashlib
import json
import os
import signal
import socket
import subprocess
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
QUERIES = [
    "astra linux",
    "Microsoft Office для дома и бизнеса",
    "kaspersky small office security",
    "крипто про csp 5.0",
    "anydesk",
    "кибер бэкап",
    "сканер-вс",
    "мтс",
    "max patrol",
    "365",
    "крипто про csp 4.0 на 2 года",
    "AnyDesk Solo на 3 пользователя",
    "антивирус на 17 устройств на 2 года",
    "офис на 13 человек на линуксе",
    "межгалактический чайник из мармелада",
]
EXPECTED = [
    "group:121231",
    "group:391338",
    "group:3761",
    "group:22268",
    "group:306539",
    None,
    "group:46421",
    None,
    "group:437421",
    "group:165034",
]
EXPECTED_HASHES = {
    "feed.xml": "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148",
    "products.json": "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab",
}


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def summarize(data):
    """Never inherit historical success from an empty or failed rerun."""
    flows = data.get("flows", [])
    complete = (
        {(f.get("layout"), f.get("query")) for f in flows}
        == {(layout, q) for layout in ("desktop", "mobile") for q in QUERIES}
        and len(flows) == 30
        and all(f.get("cards_ok") for f in flows)
        and all(
            len(data.get(k, [])) == 2
            for k in ("licence", "site", "escape", "latest_query", "suggestion_selection")
        )
        and not data.get("page_errors")
    )
    cleanup = all(
        data.get(k) is True for k in ("browser_closed", "server_closed", "port_refuses_connection")
    )
    return {
        "flow_count": len(flows),
        "cards_pass": sum(bool(f.get("cards_ok")) for f in flows),
        "complete": complete and cleanup and not data.get("error"),
    }


def observe_cards(page):
    return page.locator("#results .card").evaluate_all("""nodes => nodes.map(n => ({
        key:n.dataset.productKey, name:n.querySelector('h3').textContent,
        section:n.closest('section').querySelector('h2').textContent,
        reason:n.querySelector('.reason').textContent,
        price:n.querySelector('.price').textContent,
        link:n.querySelector('.product-link a')?.href,
        parameters:n.querySelector('.parameters').textContent,
        evidence:[...n.querySelectorAll('.evidence')].map(e=>e.textContent),
        badges:[...n.querySelectorAll('.badge')].map(b=>({text:b.textContent,hidden:b.hidden}))
    }))""")


def render_report(data):
    """Current observations only; editorial defect review lives in a dated separate note."""
    summary = summarize(data)
    lines = [
        "# Real demo browser observations",
        "",
        f"Run UTC: {data.get('date_utc', 'unavailable')}. "
        f"Code: `{data.get('head', 'unavailable')}`.",
        "",
        f"Completed flow/card checks: {summary['cards_pass']}/{summary['flow_count']}. "
        f"All required phases and cleanup complete: {summary['complete']}.",
        "",
        f"Error: {data.get('error', 'none recorded')}.",
        "",
        "These counts concern browser integration, "
        "not overall search relevance or SKU suitability.",
        "",
        "| View | Query | Cards | First product | Section | Constraints |",
        "|---|---|---:|---|---|---|",
    ]
    for flow in data.get("flows", []):
        cards = flow.get("cards", [])
        first = cards[0] if cards else {}
        constraints = (flow.get("understanding") or {}).get("constraints", {})
        cells = [
            flow.get("layout"),
            flow.get("query"),
            len(cards),
            first.get("key"),
            first.get("section"),
            json.dumps(constraints, ensure_ascii=False),
        ]
        lines.append(
            "| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ") for c in cells) + " |"
        )
    lines += [
        "",
        f"External requests aborted: {len(data.get('external_aborted', []))}. "
        "External images were not loaded; missing-image placeholders are expected.",
        "",
        f"JavaScript page errors: {len(data.get('page_errors', []))}.",
        "",
        "Raw DOM observations, response hashes, source hashes, catalogue hashes, licence "
        "transitions and cleanup observations: [evidence.json](evidence.json).",
        "",
    ]
    return "\n".join(lines)


def run(index, out):
    from playwright.sync_api import expect, sync_playwright

    expect.set_options(timeout=30000)

    out.mkdir(parents=True, exist_ok=True)
    data = {
        "date_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "flows": [],
        "external_aborted": [],
        "responses": [],
        "page_errors": [],
        "browser_closed": False,
        "server_closed": False,
        "index_mode": "full genuine JSON export; optional FTS absent",
        "mocked_api_responses": False,
        "network_images_loaded": False,
    }
    proc = None
    port = None
    try:
        data["head"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
        data["source_hashes"] = {
            str(p.relative_to(ROOT)): sha(p)
            for folder in (ROOT / "src/search", ROOT / "web", ROOT / "knowledge")
            for p in sorted(folder.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts
        }
        data["audit_sha256"] = sha(__file__)
        data["input_hashes"] = {name: sha(index.parent / name) for name in EXPECTED_HASHES}
        if data["input_hashes"] != EXPECTED_HASHES:
            raise ValueError("Full feed/products differ from independent lead handoff #1647")
        products = json.loads(index.read_text())
        data["population"] = {
            "products": len(products),
            "variants": sum(len(p["variants"]) for p in products),
        }
        del products
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        origin = f"http://127.0.0.1:{port}"
        data["origin"] = origin
        baseline = out / "empty-baseline"
        baseline.mkdir(exist_ok=True)
        if any(baseline.iterdir()):
            raise ValueError("Missing-site control directory must be empty")
        env = dict(
            os.environ,
            SEARCH_INDEX_DIR=str(index.resolve()),
            SEARCH_BASELINE_DIR=str(baseline.resolve()),
        )
        with (out / "server.log").open("w") as log:
            proc = subprocess.Popen(
                ["bash", "scripts/demo.sh", "--port", str(port)],
                cwd=ROOT,
                env=env,
                stdout=log,
                stderr=log,
                start_new_session=True,
            )
            deadline = time.monotonic() + 90
            while True:
                try:
                    with urlopen(origin, timeout=1) as response:
                        assert response.status == 200
                    break
                except OSError:
                    if proc.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError("Demo failed readiness; see server.log") from None
                    time.sleep(0.2)
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    headless=True,
                    timeout=20000,
                    executable_path=os.environ.get("AUDIT_CHROMIUM_EXECUTABLE"),
                )
                data["browser"] = {
                    "name": "Chromium",
                    "version": browser.version,
                    "headless": True,
                    "mobile": "390x844 viewport emulation",
                }
                try:
                    for layout, viewport in (
                        ("desktop", {"width": 1440, "height": 1000}),
                        ("mobile", {"width": 390, "height": 844}),
                    ):
                        context = browser.new_context(viewport=viewport)
                        page = context.new_page()
                        # Full genuine SKU arrays can exceed Chromium's default inspector
                        # response cache. Increase observation buffers; requests/UI stay intact.
                        inspector = context.new_cdp_session(page)
                        inspector.send(
                            "Network.enable",
                            {
                                "maxTotalBufferSize": 512_000_000,
                                "maxResourceBufferSize": 256_000_000,
                            },
                        )
                        request_ids = {}
                        inspector.on(
                            "Network.responseReceived",
                            lambda event, ids=request_ids: ids.update(
                                {event["response"]["url"]: event["requestId"]}
                            ),
                        )
                        page.set_default_timeout(20000)

                        def route_request(route):
                            if route.request.url.startswith(origin + "/"):
                                route.continue_()
                            else:
                                data["external_aborted"].append(
                                    {"url": route.request.url, "type": route.request.resource_type}
                                )
                                route.abort()

                        context.route("**/*", route_request)
                        page.on("pageerror", lambda error: data["page_errors"].append(str(error)))
                        payloads = {}

                        def response_seen(
                            response,
                            payloads=payloads,
                            layout=layout,
                            inspector=inspector,
                            request_ids=request_ids,
                        ):
                            parsed = urlparse(response.url)
                            if parsed.path not in ("/search", "/suggest"):
                                return
                            try:
                                capture = "original_browser_response"
                                try:
                                    body = response.body()
                                except Exception as cache_error:
                                    # Playwright's CDP session has its own smaller cache.
                                    # Read our separately configured observation session.
                                    try:
                                        record = inspector.send(
                                            "Network.getResponseBody",
                                            {"requestId": request_ids[response.url]},
                                        )
                                        body = (
                                            base64.b64decode(record["body"])
                                            if record.get("base64Encoded")
                                            else record["body"].encode()
                                        )
                                        capture = "original_browser_response_separate_cdp_session"
                                    except Exception:
                                        # Explicitly labelled extra real API observation. Never
                                        # substitute this into the page or call it original bytes.
                                        with urlopen(response.url, timeout=30) as replay:
                                            body = replay.read()
                                        capture = "supplementary_real_HTTP_replay"
                                    data.setdefault("observer_cache_limits", []).append(
                                        {
                                            "url": response.url,
                                            "error": str(cache_error),
                                            "capture": capture,
                                        }
                                    )
                                payload = json.loads(body)
                                q = parse_qs(parsed.query).get("q", [""])[0]
                                mode = parse_qs(parsed.query).get("mode", ["smart"])[0]
                                payloads[(parsed.path, q, mode)] = payload
                                data["responses"].append(
                                    {
                                        "layout": layout,
                                        "url": response.url,
                                        "status": response.status,
                                        "body_source": capture,
                                        "sha256": hashlib.sha256(body).hexdigest(),
                                    }
                                )
                            except Exception as error:
                                data["responses"].append(
                                    {"url": response.url, "aborted": str(error)}
                                )

                        page.on("response", response_seen)
                        page.goto(origin)
                        query = page.locator("#query")

                        def observed_payload(key, page=page, payloads=payloads):
                            deadline = time.monotonic() + 30
                            while key not in payloads:
                                if time.monotonic() > deadline:
                                    raise RuntimeError(f"Observer did not capture {key}")
                                page.wait_for_timeout(50)
                            return payloads[key]

                        def search(q, query=query, page=page, observed_payload=observed_payload):
                            query.fill(q)
                            started = time.monotonic()
                            query.press("Enter")
                            expect(page.locator("#status")).to_contain_text(f"«{q}» ·")
                            payload = observed_payload(("/search", q, "smart"))
                            return payload, time.monotonic() - started

                        query.fill("а")
                        expect(page.locator("#suggestions")).to_be_visible()
                        prefix = page.locator("#suggestions").inner_text()
                        query.press("ArrowDown")
                        selected = page.locator(
                            '[role="option"][aria-selected="true"]'
                        ).inner_text()
                        query.press("Enter")
                        expect(page.locator("#results .card").first).to_be_visible()
                        data.setdefault("suggestion_selection", []).append(
                            {
                                "layout": layout,
                                "prefix": "а",
                                "groups": prefix,
                                "selected": selected,
                                "query": query.input_value(),
                            }
                        )
                        query.fill("аст")
                        expect(page.locator("#suggestions")).to_be_visible()
                        page.screenshot(path=str(out / f"{layout}-suggestions.png"))
                        query.press("Escape")
                        page.wait_for_timeout(350)
                        expect(page.locator("#suggestions")).to_be_hidden()
                        data.setdefault("escape", []).append({"layout": layout, "closed": True})
                        for number, q in enumerate(QUERIES):
                            payload, elapsed = search(q)
                            cards = observe_cards(page)
                            assert {c["key"] for c in cards} == {
                                c["product_key"] for c in payload["results"]
                            }
                            flow = {
                                "layout": layout,
                                "query": q,
                                "elapsed_seconds": round(elapsed, 3),
                                "cards": cards,
                                "understanding": payload.get("understanding"),
                                "catalog": payload.get("catalog"),
                                "recommendations": [
                                    {
                                        k: r.get(k)
                                        for k in (
                                            "product_key",
                                            "name",
                                            "relation",
                                            "source",
                                            "date",
                                            "reason",
                                        )
                                    }
                                    for r in payload.get("recommendations", [])
                                ],
                                "recommendations_visible": page.locator(
                                    "#recommendations"
                                ).is_visible(),
                                "recommendations_dom": page.locator(
                                    "#recommendations"
                                ).inner_text(),
                                "understanding_visible": page.locator(
                                    "#understanding"
                                ).inner_text(),
                                "cards_ok": len(cards) >= 4
                                and len({c["key"] for c in cards}) == len(cards)
                                and all(c["reason"] and c["section"] for c in cards),
                            }
                            if number < 10:
                                target = EXPECTED[number]
                                flow["expected_first"] = target
                                flow["target_first"] = cards[0]["key"] == target if target else None
                            data["flows"].append(flow)
                            if number in (0, 3, 9, 14):
                                page.screenshot(
                                    path=str(out / f"{layout}-query-{number:02}.png"),
                                    full_page=True,
                                )
                            if number == 3:
                                product = payload["results"][0]
                                variants = product["variants"]
                                initial = next(
                                    v for v in variants if v["sku"] == product["selected_sku"]
                                )
                                other = next(
                                    (
                                        i
                                        for i, v in enumerate(variants)
                                        if v["url"] != initial["url"]
                                        and v["price"] != initial["price"]
                                    ),
                                    None,
                                )
                                assert other is not None, "No genuine differing price/link variant"
                                card = page.locator("#results .card").first
                                before = observe_cards(page)[0]
                                card.locator("select").select_option(str(other))
                                after = observe_cards(page)[0]
                                assert after["link"] == variants[other]["url"]
                                assert before["price"] != after["price"]
                                assert f"SKU: {variants[other]['sku']}" in after["parameters"]
                                data.setdefault("licence", []).append(
                                    {
                                        "layout": layout,
                                        "before": before,
                                        "after": after,
                                        "api_badges": product["badges"],
                                        "initial_variant": initial,
                                        "chosen_variant": variants[other],
                                    }
                                )
                                page.screenshot(path=str(out / f"{layout}-licence.png"))
                        query.fill("anydesk")
                        query.press("Enter")
                        query.fill("astra linux")
                        query.press("Enter")
                        expect(page.locator("#status")).to_contain_text("«astra linux» ·")
                        page.wait_for_timeout(700)
                        assert observe_cards(page)[0]["key"] == "group:121231"
                        data.setdefault("latest_query", []).append(
                            {
                                "layout": layout,
                                "status": page.locator("#status").inner_text(),
                                "first": observe_cards(page)[0]["key"],
                                "limit": "Natural request race only; no forced response ordering",
                            }
                        )
                        page.locator('input[value="site"]').check()
                        expect(page.locator("#status")).to_contain_text("Выдача сайта недоступна")
                        assert query.input_value() == "astra linux"
                        assert page.locator("#results .card").count() == 0
                        data.setdefault("site", []).append(
                            {
                                "layout": layout,
                                "query": query.input_value(),
                                "status": page.locator("#status").inner_text(),
                                "baseline": observed_payload(("/search", "astra linux", "site"))[
                                    "baseline"
                                ],
                            }
                        )
                        page.screenshot(path=str(out / f"{layout}-site-unavailable.png"))
                        page.locator('input[value="smart"]').check()
                        expect(page.locator("#results .card").first).to_be_visible()
                        context.close()
                finally:
                    browser.close()
                    data["browser_closed"] = True
    except Exception as error:
        data["error"] = f"{type(error).__name__}: {error}"
    finally:
        if proc:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait(timeout=5)
            data["server_closed"] = proc.poll() is not None
        if port:
            with socket.socket() as probe:
                data["port_refuses_connection"] = probe.connect_ex(("127.0.0.1", port)) != 0
        data["summary"] = summarize(data)
        (out / "evidence.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        (out / "report.md").write_text(render_report(data))
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, default=ROOT / "data/live-demo-full/products.json")
    parser.add_argument("--out", type=Path, default=ROOT / "docs/audits/live-demo-flows/real-run")
    parser.add_argument(
        "--render-evidence", type=Path, help="Render observations without rerunning the browser"
    )
    args = parser.parse_args()
    if args.render_evidence:
        data = json.loads(args.render_evidence.read_text())
        args.render_evidence.with_name("report.md").write_text(render_report(data))
    else:
        data = run(args.index, args.out)
    data["summary"] = summarize(data)
    print(json.dumps({"summary": data["summary"], "error": data.get("error")}))
    return 0 if data["summary"]["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
