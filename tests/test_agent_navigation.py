"""Landing navigation; --browser runs a one-shot Chromium check via real TestClient."""

import sys
from urllib.parse import urlsplit

import pytest
from fastapi.testclient import TestClient
from lxml import html

from search.api import create_app


@pytest.fixture(scope="module")
def client():
    # Navigation needs no catalogue or ranking data.
    with TestClient(create_app(products=[])) as client:
        yield client


def test_root_exposes_named_native_agent_link_and_preserves_search(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    document = html.fromstring(response.text)
    link, = document.xpath('//nav[@aria-label="Навигация по демо"]/a[@href="/agent"]')
    assert link.text_content() == "Агентский подбор"
    assert link.get("tabindex", "0") == "0"
    assert link.get("aria-hidden") is None
    assert link.get("aria-label", link.text_content()) == "Агентский подбор"
    assert not link.xpath('ancestor-or-self::*[@hidden or @inert]')
    assert document.xpath('//form[@id="search-form"]//input[@id="query"]')
    assert document.xpath('//input[@id="query"]/@aria-controls') == ["suggestions"]
    assert document.xpath('//*[@id="suggestions"]/@role') == ["listbox"]
    assert set(document.xpath('//input[@name="mode"]/@value')) == {"smart", "site"}
    assert document.xpath('//header//a[@href="/"]')


def test_navigation_uses_existing_wrapping_layout(client):
    document = html.fromstring(client.get("/").text)
    nav, = document.xpath('//nav[a[@href="/agent"]]')
    assert nav.get("class") == "modes"
    # Keep navigation outside the fixed horizontal masthead and its mobile-hidden label.
    assert nav.getparent().tag == "main"
    assert not nav.xpath('ancestor::*[@class="prototype" or @class="masthead"]')
    assert document.xpath('//meta[@name="viewport"]/@content') == [
        "width=device-width, initial-scale=1"
    ]
    stylesheet = client.get("/style.css").text
    assert ".modes{display:flex;flex-wrap:wrap;" in stylesheet


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    with TestClient(create_app(products=[])) as client, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for width in (280, 320, 375, 1024):
                page = browser.new_page(viewport={"width": width, "height": 740})

                def serve(route):
                    path = urlsplit(route.request.url).path
                    response = client.get(path)
                    route.fulfill(status=response.status_code, body=response.content,
                                  headers={"content-type": response.headers["content-type"]})

                page.route("**/*", serve)
                page.goto("http://demo.test/")
                link = page.get_by_role("link", name="Агентский подбор", exact=True)
                expect(link).to_be_visible()
                page.keyboard.press("Tab")
                expect(page.get_by_role("link", name="Софтлайн")).to_be_focused()
                page.keyboard.press("Tab")
                expect(link).to_be_focused()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for locator in (link, page.locator(".brand")):
                    box = locator.bounding_box()
                    assert box and box["x"] >= 0 and box["x"] + box["width"] <= width
                page.keyboard.press("Tab")
                expect(page.locator("#query")).to_be_focused()
                page.keyboard.press("Shift+Tab")
                expect(link).to_be_focused()
                with page.expect_navigation() as navigation:
                    page.keyboard.press("Enter")
                assert page.url == "http://demo.test/agent"
                # The route belongs to T-1458; report its actual status without mocking it.
                print(f"width={width}: no overflow; Tab/Shift+Tab/Enter; "
                      f"GET /agent status={navigation.value.status}")
                page.close()
        finally:
            browser.close()


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
