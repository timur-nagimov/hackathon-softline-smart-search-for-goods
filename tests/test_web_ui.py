"""Offline asset checks and an opt-in one-shot browser command using synthetic HTTP mocks.

Run this file with --browser under a Python containing Playwright and Chromium.
No fixture data is shipped in web/, no external HTTP calls and no server is started.
"""

import json
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def test_a1_landing_has_accessible_live_search_and_unbuilt_assets():
    document = Elements()
    document.feed((WEB / "index.html").read_text())
    attrs = {a["id"]: a for _, a in document.tags if "id" in a}
    assert attrs["query"]["role"] == "combobox"
    assert attrs["query"]["aria-controls"] == "suggestions"
    assert attrs["suggestions"]["role"] == "listbox"
    assert attrs["status"]["aria-live"] == "polite"
    assert not any(a.get("name") == "mode" for _, a in document.tags)
    assert not any(tag == "fieldset" for tag, _ in document.tags)
    for tag, attribute in (("script", "src"), ("link", "href")):
        references = [a[attribute] for t, a in document.tags if t == tag]
        assert references
        for reference in references:
            assert (WEB / reference.lstrip("/")).is_file()


def test_a2_assets_keep_fixture_data_out_and_use_safe_dom_and_race_guards():
    script = (WEB / "app.js").read_text()
    assert "fetch(`/search?" in script and "fetch(`/suggest?" in script
    assert "innerHTML" not in script and "insertAdjacentHTML" not in script
    assert "textContent" in script
    assert "serial !== searchSerial" in script
    assert "serial !== suggestSerial" in script
    assert "['https:', 'http:']" in script
    assert "AbortController" in script
    assert "synthetic-" not in script
    assert "grid-template-columns:1fr" in (WEB / "style.css").read_text()


def test_main_page_node_dom_always_submits_smart_search():
    from fastapi.testclient import TestClient
    from test_web_long_query import DOM_TEST, Elements

    from search.api import create_app

    # Reuse the existing Node DOM implementation, with a focused submit scenario.
    harness = DOM_TEST.split("(async () => {")[0]
    harness = harness.replace(
        "calls.push([parsed.pathname, q]);",
        "assert.equal(parsed.searchParams.get('mode'), 'smart'); "
        "calls.push([parsed.pathname, q]);",
    ).replace(
        "querySelector: () => ({value: 'smart'}), querySelectorAll: () => []",
        "querySelector: () => null, querySelectorAll: () => []",
    )
    harness += r"""
Element.prototype.prepend = function(...nodes) { this.children.unshift(...nodes); };
(async () => {
  for (const q of ['astra linux', 'сервер Ω']) {
    await edit(q); await submit();
    assert.deepEqual(calls.at(-1), ['/search', q]);
    assert.ok(nodes.results.querySelectorAll('.card').length >= 4, status.textContent);
    assert.equal(nodes.understanding.hidden, false);
    assert.ok(status.textContent.includes('продуктов'));
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    with TestClient(create_app()) as client:
        responses = {
            "/search:" + q: {"status": 200, "body": client.get("/search", params={"q": q}).json()}
            for q in ("astra linux", "сервер Ω")
        }
        html = client.get("/").text
    assert 'name="mode"' not in html
    assert "Режим поиска" not in html and "Как сейчас на сайте" not in html
    node = shutil.which("node")
    assert node, "Node.js is required for the main-page DOM test"
    result = subprocess.run(
        [node, "-e", harness],
        input=json.dumps({
            "elements": Elements(html).elements,
            "script": (WEB / "app.js").read_text(), "responses": responses,
        }), text=True, capture_output=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def synthetic_card(index=0):
    """Explicitly synthetic licence rows; never product runtime data."""
    variants = [
        {
            "sku": "synthetic-new",
            "name": "Synthetic 5.0 · 10 устройств",
            "price": None,
            "url": "https://example.invalid/new",
            "available": True,
            "params": [{"name": "Версия", "value": "5.0", "unit": None}],
        },
        {
            "sku": "synthetic-renew",
            "name": "Synthetic 4.0 · продление",
            "price": 1234,
            "url": "https://example.invalid/renew",
            "available": False,
            "params": [{"name": "Версия", "value": "4.0", "unit": None}],
        },
    ]
    return {
        "product_key": f"group:synthetic-{index}",
        "name": '<img src=x onerror="window.pwned=1">' if index == 0 else f"Synthetic {index}",
        "section": "Точное совпадение" if index == 0 else "Популярное в категории",
        "explanation": "Синтетическая причина: алиас",
        "score": 1,
        "score_components": {},
        "variants": variants,
        "selected_sku": "synthetic-new",
        "price": None,
        "url": variants[0]["url"],
        "picture": "javascript:window.pwned=1",
        "badges": [
            {
                "label": "Тестовый бейдж",
                "source": "https://example.invalid/evidence",
                "date": "2026-11-26",
                "conditions": "Только синтетическое доказательство",
            }
        ],
    }


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    calls = []

    def fixture_http(route):
        url = urlparse(route.request.url)
        params = parse_qs(url.query)
        q = params.get("q", [""])[0]
        if url.path in ("/", "/app.js", "/style.css"):
            path = WEB / ("index.html" if url.path == "/" else url.path[1:])
            content_type = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}[
                path.suffix
            ]
            route.fulfill(body=path.read_text(), content_type=content_type)
            return
        if url.path == "/suggest":
            data = {
                "queries": [{"query": "Synthetic запрос", "explanation": "алиас"}],
                "categories": [{"category_id": "synthetic-cat", "name": "Synthetic категория"}],
                "products": [
                    {
                        "product_key": "group:synthetic-0",
                        "name": "Synthetic продукт",
                        "price": None,
                        "url": "javascript:alert(1)",
                        "picture": None,
                        "explanation": "из каталога",
                    }
                ],
            }
        elif url.path == "/search":
            mode = params.get("mode", ["smart"])[0]
            calls.append((q, mode))
            if q == "error":
                route.fulfill(status=503, body="synthetic unavailable")
                return
            cards = [synthetic_card(i) for i in range(4)]
            recommendation = synthetic_card(4)
            recommendation.update(
                section="Совместимо / может понадобиться",
                relation="alternative",
                reason="Синтетическая альтернатива",
                caveats=["Проверьте функции"],
                source="https://example.invalid/matrix",
                date="2026-11-26",
            )
            data = {
                "query": q,
                "understanding": {
                    "normalized": q,
                    "intent": "product",
                    "constraints": {"version": "5.0"},
                    "mechanisms": ["alias"],
                    "sources": [],
                },
                "results": cards + [cards[0]],
                "recommendations": [recommendation, cards[0]],
            }
            if mode == "site":
                data.update(
                    results=[],
                    recommendations=[],
                    baseline={
                        "status": "unavailable_no_snapshot",
                        "reason": "robots: нет ручного снимка",
                        "date": "2026-11-26",
                        "source": "https://example.invalid/robots.txt",
                    },
                )
                if q in ("cached", "cached-empty"):
                    data["baseline"].update(status="available", original_status="ok")
                    if q == "cached":
                        data["results"] = [
                            {
                                "product_key": None,
                                "name": "Synthetic страница <script>window.pwned=1</script>",
                                "url": "https://example.invalid/original",
                            }
                        ]
        else:
            route.abort()
            return
        route.fulfill(json=data)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1100, "height": 900})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/*", fixture_http)
            # Ignore cancellation and delay resolved responses to prove the serial guard itself.
            page.add_init_script("""(() => {
              const original = window.fetch;
              window.fetch = async (url, options = {}) => {
                const response = await original(url, {...options, signal: undefined});
                const q = new URL(url, location.href).searchParams.get('q');
                if (q === 'slow') {
                  window.slowStarted = true;
                  await new Promise(resolve => setTimeout(resolve, 600));
                  window.slowFinished = true;
                }
                return response;
              };
            })();""")
            page.goto("http://ui.test/")
            query = page.locator("#query")
            query.fill("с")
            expect(page.locator('#suggestions [role="group"]')).to_have_count(3)
            expect(page.locator("#suggestions")).to_contain_text("Цена по запросу")
            query.press("ArrowDown")
            expect(query).to_have_attribute(
                "aria-activedescendant",
                page.locator('#suggestions [role="option"]').first.get_attribute("id"),
            )
            query.press("ArrowDown")
            query.press("ArrowUp")
            query.press("Enter")
            expect(query).to_have_value("Synthetic запрос")
            expect(page.locator("#results .card")).to_have_count(4)
            expect(page.locator("#recommendations .card")).to_have_count(1)
            first = page.locator("#results .card").first
            expect(first.locator("h3")).to_have_text('<img src=x onerror="window.pwned=1">')
            assert page.evaluate("window.pwned") is None
            assert page.locator('a[href^="javascript:"], img[src^="javascript:"]').count() == 0
            expect(first).to_contain_text("Нет фото")
            expect(first.locator(".price")).to_have_text("Цена по запросу")
            expect(first).to_contain_text("2026-11-26")
            expect(first).to_contain_text("Версия: 5.0")
            expect(first.locator(".badge")).to_be_visible()
            first.locator("select").select_option("1")
            expect(first.locator(".badge")).to_be_hidden()
            expect(first.locator(".price")).to_contain_text("1 234")
            expect(first.locator(".product-link a")).to_have_attribute(
                "href", "https://example.invalid/renew"
            )
            expect(first).to_contain_text("Версия: 4.0")
            expect(page.locator("#recommendations")).to_contain_text("Проверьте функции")
            expect(page.locator('input[name="mode"]')).to_have_count(0)
            assert calls and all(mode == "smart" for _, mode in calls)
            query.fill("astra linux")
            query.press("Enter")
            expect(page.locator("#results .card")).to_have_count(4)
            query.fill("escape")
            expect(page.locator("#suggestions")).to_be_visible()
            query.press("ArrowUp")
            expect(query).to_have_attribute(
                "aria-activedescendant",
                page.locator('#suggestions [role="option"]').last.get_attribute("id"),
            )
            query.press("Escape")
            expect(page.locator("#suggestions")).to_be_hidden()
            query.fill("slow")
            query.press("Enter")
            page.wait_for_function("window.slowStarted")
            query.fill("новый запрос Ω")
            query.press("Enter")
            expect(page.locator("#status")).to_contain_text("новый запрос Ω")
            page.wait_for_function("window.slowFinished")
            expect(page.locator("#status")).to_contain_text("новый запрос Ω")
            # A delayed suggestion must not reopen after Escape.
            query.fill("slow")
            page.wait_for_timeout(220)
            query.press("Escape")
            page.wait_for_timeout(700)
            expect(page.locator("#suggestions")).to_be_hidden()
            query.fill("error")
            query.press("Enter")
            expect(page.locator("#status")).to_contain_text("503")
            query.fill("")
            query.press("Enter")
            expect(page.locator("#status")).to_contain_text("Введите запрос")
            page.set_viewport_size({"width": 360, "height": 780})
            query.fill("мобильный")
            page.get_by_role("button", name="Найти").click()
            expect(page.locator("#results .card")).to_have_count(4)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert first.bounding_box()["width"] <= 324
            assert not errors, errors
            print(
                json.dumps(
                    {
                        "A1": "keyboard search, 4 safe distinct cards, variants and evidence",
                        "A2": "stale results/suggestions, smart-only UI, errors, 360px layout",
                        "requests": calls,
                    },
                    ensure_ascii=False,
                )
            )
        finally:
            browser.close()


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
