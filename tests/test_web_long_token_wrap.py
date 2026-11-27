"""Query echoes through real app.js; --browser checks layout with synthetic HTTP data."""

import json
import re
import subprocess
import sys
from unittest.mock import patch

import pytest
from test_web_long_query import DOM_TEST, Elements
from test_web_overflow import WEB, synthetic_http, synthetic_response

TOKENS = ("x" * 256, "ЖΩ" * 128, "https://example.invalid/" + "segment" * 100)


def response(query, empty=False):
    data = synthetic_response()
    data.update(query=query, understanding={"normalized": query, "intent": "unknown",
                                          "constraints": {"version": query}})
    data["results"] = [] if empty else data["results"][:1]
    for card in data["results"]:
        card["section"] = "SYNTHETIC results"
    data["recommendations"] = []
    return data


def test_a1_query_echoes_inherit_wrapping_without_clipping():
    css = (WEB / "style.css").read_text()
    rules = re.findall(r"(?:^|})\s*main\s*\{([^}]+)\}", css)
    assert any("overflow-wrap:anywhere" in rule.replace(" ", "") for rule in rules)
    assert all("hidden" not in rule and "clip" not in rule for rule in rules)


@pytest.mark.parametrize("query", TOKENS)
@pytest.mark.parametrize("empty", (False, True))
def test_a1_submitted_token_is_preserved_in_query_echoes(query, empty):
    harness = DOM_TEST.split("let timer = null;")[0] + r"""
global.fetch = async () => ({ok: true, json: async () => data.response});
vm.runInThisContext(data.script);
(async () => {
  input.value = data.query;
  await nodes['search-form'].fire('submit');
  assert.equal(input.value, data.query);
  if (!data.empty) assert.ok(status.textContent.includes(data.query));
  assert.ok(nodes.understanding.children[0].textContent.includes(data.query));
  assert.ok(nodes.understanding.children[1].textContent.includes(data.query));
})().catch(error => {console.error(error); process.exitCode = 1;});
"""
    result = subprocess.run(
        ["node", "-e", harness], input=json.dumps({
            "elements": Elements((WEB / "index.html").read_text()).elements,
            "script": (WEB / "app.js").read_text(), "query": query, "empty": empty,
            "response": response(query, empty),
        }), text=True, capture_output=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def browser_check(before_fix=False):
    from playwright.sync_api import expect, sync_playwright

    measurements = []
    with synthetic_http() as origin, sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in (390, 1280):
                for query in TOKENS:
                    for empty in (False, True):
                        with patch("test_web_overflow.synthetic_response",
                                   lambda query=query, empty=empty: response(query, empty)):
                            page = browser.new_page(viewport={"width": width, "height": 900})
                            try:
                                page.route("**/*", lambda route: route.continue_()
                                           if route.request.url.startswith(origin + "/")
                                           else route.abort())
                                page.goto(origin)
                                if before_fix:
                                    page.add_style_tag(content="main {overflow-wrap:normal}")
                                page.locator("#query").fill(query)
                                page.locator("#query").press("Enter")
                                expect(page.locator("#understanding")).to_be_visible()
                                summary = page.locator("#understanding p").first
                                expect(summary).to_contain_text(query)
                                if not empty:
                                    expect(page.locator("#status")).to_contain_text(query)
                                else:
                                    expect(page.locator("#status")).to_contain_text(
                                        "Продукты не найдены")
                                sizes = page.evaluate("""() => ({viewport: innerWidth,
                                  document: document.documentElement.scrollWidth,
                                  echoes: [...document.querySelectorAll(
                                    '#status, #understanding p')].map(el => ({
                                      width: el.clientWidth, scroll: el.scrollWidth,
                                      wrap: getComputedStyle(el).overflowWrap
                                    }))})""")
                                measurements.append({"empty": empty, "length": len(query), **sizes})
                                if before_fix:
                                    assert sizes["document"] > width, sizes
                                else:
                                    assert sizes["document"] <= width, sizes
                                    assert all(e["scroll"] <= e["width"]
                                               and e["wrap"] == "anywhere"
                                               for e in sizes["echoes"]), sizes
                            finally:
                                page.close()
        finally:
            browser.close()
    print(json.dumps({"synthetic_layout_only": True, "before_fix": before_fix,
                      "measurements": measurements}))


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check(before_fix="--before-fix" in sys.argv)
