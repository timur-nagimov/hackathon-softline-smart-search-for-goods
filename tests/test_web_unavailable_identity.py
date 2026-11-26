"""Real search API responses rendered by checkout assets in one-shot Chromium.

Run --browser using an existing Playwright Python. API exports use project uv;
the temporary HTTP harness serves those responses unchanged. No live acquisition.
"""

import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from test_web_overflow import synthetic_http

ROOT = Path(__file__).resolve().parents[1]
QUERIES = [
    "Microsoft 365 Business Premium",
    "astra linux common edtion version 2.3 new license for 13 users for 9 devices on 3 years",
    "крипто про csp 5.0 новая лицензия на 7 пользователей на 3 устройства на 2 года для Windows",
    "Microsoft Office 2024 для дома и бизнеса",
    "astra linux special edtion renewal for 11 users for 4 devices on 2 years",
]
LABELS = {
    "edition": "Редакция", "os_edition": "Редакция ОС",
    "version": "Версия", "year": "Год", "duration_months": "Срок, мес.",
    "users": "Пользователи", "devices": "Устройства", "os": "ОС",
    "license_type": "Тип лицензии",
}


def api_responses():
    from fastapi.testclient import TestClient

    from search.api import create_app
    from search.feed import parse_feed

    products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    with TestClient(create_app(products=products)) as client:
        responses = []
        for query in QUERIES:
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            responses.append(response.json())
        return responses


@pytest.fixture(scope="module")
def responses():
    return api_responses()


@pytest.mark.parametrize("index", [0, 1])
def test_a1_absent_identity_stays_in_api_with_honest_fallback(responses, index):
    data = responses[index]
    assert data["understanding"]["constraints"]["unavailable_identity"]
    assert len({row["product_key"] for row in data["results"]}) >= 4
    for row in data["results"]:
        assert row["section"] == "Популярное в категории"
        assert not row["relevant"]
        assert "в каталоге не найден" in row["explanation"]
        assert "unavailable_identity" not in row["constraint_status"]


def test_a2_corrected_and_valid_constrained_api_controls(responses):
    corrected = responses[1]["understanding"]
    assert "typo" in corrected["mechanisms"]
    assert corrected["constraints"] == {
        "edition": "common edition", "version": "2.3", "duration_months": 36,
        "users": 13, "devices": 9, "os": ["Astra Linux"], "license_type": "new",
        "unavailable_identity": "astra linux common edition 2.3",
    }
    valid = responses[2]
    assert valid["results"][0]["product_key"] == "group:22268"
    assert valid["results"][0]["relevant"]
    assert valid["understanding"]["constraints"] == {
        "version": "5.0", "duration_months": 24, "users": 7, "devices": 3,
        "os": ["Windows"], "license_type": "new",
    }
    assert valid["understanding"]["sources"]
    assert responses[3]["understanding"]["constraints"]["year"] == 2024
    assert responses[4]["understanding"]["constraints"]["license_type"] == "renewal"
    assert "typo" in responses[4]["understanding"]["mechanisms"]
    for data in responses[2:]:
        assert "unavailable_identity" not in data["understanding"]["constraints"]


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    exported = subprocess.run(
        ["uv", "run", "--offline", "--no-sync", "python", str(Path(__file__)), "--export"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    responses = json.loads(exported.stdout)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for width in (1280, 360):
                for index, data in enumerate(responses):
                    with patch("test_web_overflow.synthetic_response", return_value=data):
                        with synthetic_http() as origin:
                            page = browser.new_page(viewport={"width": width, "height": 800})
                            errors = []
                            page.on("pageerror", lambda error, rows=errors: rows.append(str(error)))
                            page.route("**/*", lambda route: route.continue_()
                                       if route.request.url.startswith(origin + "/")
                                       else route.abort())
                            try:
                                page.goto(origin)
                                page.locator("#query").fill(data["query"])
                                with page.expect_response("**/search?*") as received:
                                    page.locator("#query").press("Enter")
                                assert received.value.json() == data
                                cards = page.locator("#results .card")
                                expect(cards).to_have_count(len(data["results"]))
                                box = page.locator("#understanding")
                                expect(box).to_be_visible()
                                body = page.locator("body").inner_text()
                                assert "unavailable_identity" not in body
                                constraints = data["understanding"]["constraints"]
                                lines = box.locator("p").all_text_contents()
                                summary = [line for line in lines
                                           if line.startswith("Ограничения:")]
                                expected = []
                                for key, value in constraints.items():
                                    if key == "unavailable_identity":
                                        continue
                                    readable = (", ".join(value) if isinstance(value, list)
                                                else {"new": "новая", "renewal": "продление"}
                                                .get(str(value), str(value)))
                                    expected.append(f"{LABELS[key]}: {readable}")
                                assert summary == (["Ограничения: " + "; ".join(expected)]
                                                   if expected else [])
                                for source in data["understanding"]["sources"]:
                                    expect(box).to_contain_text(source["source"])
                                    expect(box).to_contain_text(source["date"])
                                for row, card in zip(data["results"], cards.all(), strict=True):
                                    expect(card.locator(".reason").first).to_have_text(
                                        row["explanation"])
                                if "unavailable_identity" in constraints:
                                    expect(page.locator("#results h2")).to_have_text(
                                        "Популярное в категории")
                                    assert "Точное совпадение" not in page.locator(
                                        "#results").inner_text()
                                assert not errors, errors
                                print(f"A1/A2 case {index} viewport {width}: PASS")
                            finally:
                                page.close()
        finally:
            browser.close()
            assert not browser.is_connected()
    print("Real API responses verified; browser and temporary HTTP servers closed.")


if __name__ == "__main__":
    if "--export" in sys.argv:
        print(json.dumps(api_responses()))
    elif "--browser" in sys.argv:
        browser_check()
