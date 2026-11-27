"""Screens of the reports regenerated on the final merged main by final_reports.sh.

Run from the checkout root:
    uv run --offline --no-sync --with playwright==1.65.2 python
        docs/qa/2026-11-27-1326/capture_final_reports.py
"""

import capture_reports as reports

HERE = reports.HERE
reports.PAGES = [
    (
        "analytics-full",
        HERE / "final-analytics-full.html",
        ["catalog", "queries", "failures", "recommendations", "financial", "business-agents"],
    ),
    (
        "analytics-events",
        HERE / "final-analytics-full-events.html",
        [
            "business-agents",
            "business-analyst",
            "business-content_manager",
            "business-product_manager",
            "business-ecom",
        ],
    ),
    ("analytics-missing-events", HERE / "final-analytics-missing-events.html",
     ["business-agents"]),
    ("business-standalone", HERE / "final-business/business_agents.html", []),
    ("analytics-published", reports.ROOT / "reports/analytics.html", ["business-agents"]),
]
reports.SCREEN_PREFIX = "final-report"
reports.OUTPUT = "final-report-observations.json"
reports.main()
