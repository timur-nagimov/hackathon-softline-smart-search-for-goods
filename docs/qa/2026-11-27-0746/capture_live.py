"""One-shot real integrated demo walkthrough; no synthetic search/site responses.

Requires the host Playwright installation, not a new project dependency.
External images are blocked to exercise offline fallback; loopback API is real.
"""

# Host Playwright runs Python3.9.
# ruff: noqa: UP017
import json
import os
import signal
import socket
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from capture_cases import INTENTS, NOVEL, OFFICIAL, PHENOMENA, PREFIXES
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    global HERE
    if os.environ.get("QA_FULL") == "1":
        HERE = HERE / "full"
        HERE.mkdir(exist_ok=True)
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    report = {
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "started_at": datetime.now(timezone.utc).isoformat(),
        "population": ("own full index built from independently hash-verified feed"
                       if os.environ.get("QA_FULL") else "committed genuine fixture"),
        "command": ["bash", "scripts/demo.sh", "--host", "127.0.0.1", "--port", str(port)],
        "external_images": "blocked by QA browser to verify offline placeholder behavior",
        "screenshots": [], "flows": [], "http_edges": [], "page_errors": [],
    }
    log = (HERE / "live-server.log").open("w")
    server = subprocess.Popen(report["command"], cwd=ROOT, stdout=log, stderr=log,
                              start_new_session=True)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            # Observe the actual JSON parsed by the UI; Chromium evicts large bodies from
            # its inspector cache. Return the original object unchanged to the product.
            page.add_init_script("""(() => {
              const original = Response.prototype.json;
              Response.prototype.json = async function(...args) {
                const data = await original.apply(this, args);
                if (new URL(this.url, location.href).pathname === '/search') {
                  const slim = c => ({...c, variant_count: (c.variants || []).length,
                    variants: (c.variants || []).filter(v => v.sku === c.selected_sku)});
                  window.__qaSearch = {...data, results: (data.results || []).map(slim),
                    recommendations: (data.recommendations || []).map(slim)};
                }
                return data;
              };
            })();""")
            page.set_default_timeout(60000)
            page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
            page.route("**/*", lambda route: route.continue_()
                       if urlsplit(route.request.url).hostname == "127.0.0.1" else route.abort())
            ready = False
            for _ in range(240):
                if server.poll() is not None:
                    raise RuntimeError("Demo exited before becoming ready; see live-server.log")
                try:
                    if page.request.get(base + "/", timeout=1000).status == 200:
                        ready = True
                        break
                except Exception:
                    time.sleep(0.25)
            if not ready:
                raise RuntimeError("Actual demo did not become ready")
            page.goto(base, wait_until="networkidle")

            def capture(label):
                filename = f"live-{len(report['screenshots']) + 1:02d}-{label}.png"
                page.screenshot(path=str(HERE / filename), full_page=True)
                report["screenshots"].append({
                    "file": filename, "query": page.locator("#query").input_value(),
                    "mode": page.locator('input[name="mode"]:checked').input_value(),
                    "status": page.locator("#status").inner_text(),
                    "cards": page.locator("#results .card:visible").count(),
                    "recommendations": page.locator("#recommendations .card:visible").count(),
                    "suggestions": page.locator("#suggestions [role=option]:visible").count(),
                    "badges": page.locator(".badge:visible").all_text_contents(),
                    "headings": page.locator(".result-section h2:visible").all_text_contents(),
                    "viewport": page.viewport_size,
                    "horizontal_overflow": page.evaluate(
                        "document.documentElement.scrollWidth > window.innerWidth"
                    ),
                })

            def search(query, label):
                page.locator("#query").fill(query)
                if query.strip():
                    page.evaluate("window.__qaSearch = null")
                    with page.expect_response(
                        lambda response: urlsplit(response.url).path == "/search"
                    ) as pending:
                        page.locator('#search-form button').click()
                    response = pending.value
                    page.wait_for_function("window.__qaSearch !== null")
                    data = page.evaluate("window.__qaSearch")
                    page.wait_for_function(
                        "!document.querySelector('#status').textContent.startsWith('Ищем')"
                    )
                    assert response.status == 200
                    assert len({c['product_key'] for c in data['results']}) >= 4
                    assert all(c.get('section') and c.get('explanation') for c in data['results'])
                    assert page.locator('#results .card:visible').count() >= 4
                    report["flows"].append({
                        "query": query, "http_status": response.status,
                        "understanding": data.get("understanding"),
                        "baseline": data.get("baseline"), "catalog": data.get("catalog"),
                        "results": [{key: card.get(key) for key in (
                            "product_key", "name", "selected_sku", "price", "url", "section",
                            "explanation", "constraint_status", "relevant", "badges",
                        )} | {"selected_variant": next(
                            v for v in card["variants"] if v["sku"] == card["selected_sku"]
                        )} for card in data.get("results", [])],
                        "recommendations": [{key: card.get(key) for key in (
                            "product_key", "name", "section", "explanation", "source", "date",
                        )} for card in data.get("recommendations", [])],
                    })
                else:
                    page.locator('#search-form button').click()
                    assert page.locator('#results .card:visible').count() == 0
                capture(label)
                print(label, repr(query), flush=True)

            capture("landing-desktop")
            for i, query in enumerate(OFFICIAL):
                search(query, f"official-{i + 1:02d}")
            for i, query in enumerate(PHENOMENA):
                search(query, f"phenomenon-{i + 1:02d}")
            for i, query in enumerate(INTENTS):
                search(query, f"intent-{i + 1:02d}")
            for i, query in enumerate(NOVEL):
                search(query, f"novel-{i + 1:02d}")

            search("astra linux", "licence-before")
            selector = page.locator("#results .card select").first
            before = page.locator("#results .card").first.inner_text()
            new_index = 1 if selector.input_value() != '1' else 0
            selector.select_option(index=new_index)
            assert page.locator('#results .card').first.inner_text() != before
            latest = report['flows'][-1]
            assert latest['query'] == 'astra linux'
            report["licence_change"] = {
                "before": before, "after": page.locator("#results .card").first.inner_text(),
                "selected_option": selector.input_value(),
                "link": page.locator("#results .card .product-link a").first.get_attribute("href"),
            }
            assert report['licence_change']['link'] != ''
            assert 'SKU:' in report['licence_change']['after']
            capture("licence-after")
            with page.expect_response(lambda response: urlsplit(response.url).path == "/search"):
                page.locator('input[name="mode"][value="site"]').check()
            page.wait_for_function("document.querySelector('#status').textContent.includes('недоступна')")
            capture("site-unavailable-same-query")
            with page.expect_response(lambda response: urlsplit(response.url).path == "/search"):
                page.locator('input[name="mode"][value="smart"]').check()
            page.wait_for_selector("#results .card")
            capture("smart-restored-same-query")

            for i, prefix in enumerate(PREFIXES):
                page.locator("#query").fill(prefix)
                if prefix.strip():
                    with page.expect_response(
                        lambda response: urlsplit(response.url).path == "/suggest"
                    ):
                        page.locator("#query").press("End")
                    page.wait_for_timeout(250)
                capture(f"prefix-{i + 1:02d}")
            page.locator("#query").fill("аст")
            page.wait_for_selector("#suggestions:not([hidden]) [role=option]")
            page.locator("#query").press("ArrowDown")
            capture("keyboard-active-suggestion")
            with page.expect_response(lambda response: urlsplit(response.url).path == "/search"):
                page.locator("#query").press("Enter")
            page.wait_for_selector("#results .card")
            capture("keyboard-selected-result")
            page.set_viewport_size({"width": 390, "height": 844})
            capture("mobile-results")
            page.locator("#query").fill("серв")
            page.wait_for_selector("#suggestions:not([hidden]) [role=option]")
            capture("mobile-suggestions")
            page.locator("#query").press("Escape")
            capture("mobile-suggestions-dismissed")
            page.set_viewport_size({"width": 1280, "height": 900})

            # A deliberately aborted transport request exercises the actual error UI.
            page.route("**/search?*", lambda route: route.abort())
            page.locator("#query").fill("сервер")
            page.locator('#search-form button').click()
            page.wait_for_selector("#status.error")
            capture("deliberate-transport-error")
            page.unroute("**/search?*")
            search("сервер", "recovered-after-error")
            for path in [
                "/search", "/suggest", "/search?q=", "/suggest?q=",
                "/search?q=astra&q=linux", "/search?q=%FF", "/search?mode=wrong&q=365",
                "/search?q=%00", "/suggest?q=%00", "/search?q=" + "a" * 1001,
                "/not-a-real-route", "/reports/analytics.html",
            ]:
                response = page.request.get(base + path)
                data = response.json() if "json" in response.headers.get("content-type", "") else {}
                report["http_edges"].append({
                    "path": path, "status": response.status,
                    "result_count": len(data.get("results", [])),
                    "detail": data.get("detail"), "baseline": data.get("baseline"),
                })
            browser.close()
    finally:
        if server.poll() is None:
            os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=15)
        log.close()
        report["server_exit"] = server.returncode
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        report["server_reaped"] = server.poll() is not None
        with socket.socket() as connection:
            report['listener_connect_errno'] = connection.connect_ex(('127.0.0.1', port))
        report["base"] = base
        (HERE / "live-observations.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        )
    print(json.dumps({"screenshots": len(report["screenshots"]), "flows": len(report["flows"]),
                      "server_reaped": report["server_reaped"]}))


if __name__ == "__main__":
    main()
