"""Bounded browser inspection of the real generated standalone analyst report."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    report = {"screenshots": [], "page_errors": []}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
            for label, path in [("published", ROOT / "reports/analytics.html"),
                                ("current", HERE / "full-analytics.html"),
                                ("fixture", HERE / "fixture-analytics.html")]:
                page.goto(path.as_uri(), wait_until="load")
                sections = page.locator("main > section")
                assert sections.count() == 5
                for section in sections.all():
                    section_id = section.get_attribute("id")
                    page.locator(f"nav a[href='#{section_id}']").click()
                    filename = f"analytics-{label}-{section_id}.png"
                    section.screenshot(path=str(HERE / filename))
                    report["screenshots"].append({
                        "file": filename, "query": f"analytics/{label}/{section_id}",
                        "mode": "standalone report", "text": section.inner_text(),
                        "horizontal_overflow": page.evaluate(
                            "document.documentElement.scrollWidth > window.innerWidth"
                        ),
                    })
                first = page.locator("#catalog details").first
                first.locator("summary").click()
                first.screenshot(path=str(HERE / f"analytics-{label}-detail.png"))
                report["screenshots"].append({
                    "file": f"analytics-{label}-detail.png",
                    "query": f"analytics/{label}/expanded-source-detail", "mode": "report",
                })
                page.set_viewport_size({"width": 390, "height": 844})
                page.goto(path.as_uri(), wait_until="load")
                page.screenshot(path=str(HERE / f"analytics-{label}-mobile.png"))
                report["screenshots"].append({
                    "file": f"analytics-{label}-mobile.png", "query": f"analytics/{label}/mobile",
                    "mode": "report", "horizontal_overflow": page.evaluate(
                        "document.documentElement.scrollWidth > window.innerWidth"
                    ),
                })
                page.set_viewport_size({"width": 1280, "height": 900})
            for label in ("product-evidence", "knowledge", "session"):
                page.goto((HERE / f"{label}.html").as_uri(), wait_until="load")
                page.screenshot(path=str(HERE / f"{label}-desktop.png"), full_page=True)
                report["screenshots"].append({
                    "file": f"{label}-desktop.png", "query": label,
                    "mode": "standalone evidence", "title": page.title(),
                    "horizontal_overflow": page.evaluate(
                        "document.documentElement.scrollWidth > window.innerWidth"
                    ),
                })
                page.set_viewport_size({"width": 390, "height": 844})
                page.screenshot(path=str(HERE / f"{label}-mobile.png"), full_page=True)
                report["screenshots"].append({
                    "file": f"{label}-mobile.png", "query": label,
                    "mode": "standalone evidence",
                    "horizontal_overflow": page.evaluate(
                        "document.documentElement.scrollWidth > window.innerWidth"
                    ),
                })
                page.set_viewport_size({"width": 1280, "height": 900})
        finally:
            browser.close()
    (HERE / "report-observations.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    print(f"Captured {len(report['screenshots'])} report screens")


if __name__ == "__main__":
    main()
