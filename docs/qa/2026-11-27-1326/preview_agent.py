"""Preview of the merged but unmounted /agent page (T-1458) on the full index.

scripts/demo.sh does not mount the agent router yet (T-1638 owns that one wiring line), so
this QA-only server mounts it the same way tests/test_agent_routes.py does:
create_app() + include_router(build_agent_router()). No key, no network: the agent runs on
its rules fallback. This is a preview of an unserved page, not the product's entry point.

Run from the checkout root:
    uv run --offline --no-sync --with playwright==1.65.2 python
        docs/qa/2026-11-27-1326/preview_agent.py
"""

import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SHELL = (
    ROOT
    / "data/browser/chromium_headless_shell-1255"
    / "chrome-headless-shell-mac-arm64/chrome-headless-shell"
)
SEARCHES = [
    "антивирус кроме Kaspersky",
    "сервер",
    "офис для коммерческой организации на 7 пользователей",
    "qwertyzxcv",
    "astra linux и мойофис",
    "x" * 1000,
]
PROFILE_QUERY = "антивирус"
TASKS = ["Нужна защита для офиса", "офис на 10 человек на линуксе"]


def serve(port):
    import uvicorn

    from search.agent.routes import build_agent_router
    from search.api import create_app

    app = create_app()
    app.include_router(build_agent_router())
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


def main():
    from playwright.sync_api import sync_playwright

    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    env = {k: v for k, v in os.environ.items() if not k.startswith("SEARCH_LLM_")}
    env.pop("SEARCH_BUSINESS_EVENTS", None)
    command = [sys.executable, __file__, "serve", str(port)]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    report = {"checked_head": head, "mounted_like": "tests/test_agent_routes.py",
              "llm": "none (SEARCH_LLM_* unset)", "screenshots": [], "runs": [],
              "page_errors": []}
    log = (HERE / "preview-agent-server.log").open("w")
    server = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=log,
                              start_new_session=True)
    try:
        for _ in range(960):
            if server.poll() is not None:
                raise RuntimeError("Preview server exited before becoming ready")
            try:
                with urlopen(base + "/agent", timeout=2) as ready:
                    if ready.status == 200:
                        break
            except OSError:
                time.sleep(0.25)
        else:
            raise RuntimeError("Preview server did not become ready")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=True, executable_path=str(SHELL),
                args=["--no-sandbox", "--single-process", "--no-zygote"],
            )
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.set_default_timeout(180000)
            page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
            page.route("**/*", lambda route: (
                route.continue_() if urlsplit(route.request.url).hostname == "127.0.0.1"
                else route.abort()
            ))

            def capture(label, **extra):
                filename = f"preview-agent-{len(report['screenshots']) + 1:02d}-{label}.jpg"
                page.screenshot(path=str(HERE / filename), full_page=True, type="jpeg",
                                quality=55)
                report["screenshots"].append({
                    "file": filename, "url": page.url.replace(base, ""),
                    "horizontal_overflow": page.evaluate(
                        "document.documentElement.scrollWidth > window.innerWidth"),
                    "sha256": hashlib.sha256((HERE / filename).read_bytes()).hexdigest(),
                } | extra)

            def state():
                return {
                    "status": page.locator("#status").inner_text(),
                    "cards": [
                        {"role": c.locator(".role").inner_text(),
                         "title": c.locator("h3").inner_text(),
                         "checks": c.locator(".checks li").all_inner_texts()}
                        for c in page.locator("#cards .card").all()
                    ],
                    "bundle": page.locator("#bundle .card h3").all_inner_texts(),
                    "questions": page.locator("#questions label").all_inner_texts(),
                    "trace": page.locator("#trace-metrics").inner_text().replace("\n", " "),
                    "rejected": page.locator("#rejections li").count(),
                }

            def submit(path):
                with page.expect_response(
                    lambda response: urlsplit(response.url).path == path
                ) as pending:
                    page.locator("#submit").click()
                page.wait_for_function(
                    "!document.querySelector('#status').textContent.startsWith('Подбираем')")
                return pending.value.status

            def slug(text):
                kept = "".join(c if c.isalnum() else "-" for c in text.lower())[:24]
                return "-".join(part for part in kept.split("-") if part) or "symbols"

            page.goto(base + "/agent", wait_until="networkidle")
            capture("landing", profiles=page.locator("#profile option").all_inner_texts())
            page.locator("#submit").click()
            capture("empty-submit", status=page.locator("#status").inner_text())
            for query in SEARCHES:
                page.locator("#query").fill(query)
                status = submit("/agent/search")
                run = {"mode": "search", "query": query[:60], "http_status": status} | state()
                report["runs"].append(run)
                capture(f"search-{slug(query)}", query=query[:60])
            page.locator("#trace summary").click()
            capture("trace-open", understood=page.locator("#understood").inner_text()[:400])
            values = page.locator("#profile option").evaluate_all(
                "options => options.map(option => option.value)")
            for value in values:
                page.locator("#profile").select_option(value)
                page.locator("#query").fill(PROFILE_QUERY)
                status = submit("/agent/search")
                run = {"mode": "search", "query": PROFILE_QUERY, "profile": value,
                       "http_status": status,
                       "profile_note": page.locator("#profile-note").inner_text()} | state()
                report["runs"].append(run)
                capture(f"profile-{value or 'none'}", profile=value)
            page.locator("#profile").select_option("")
            page.locator('input[name="mode"][value="task"]').check()
            for number, task in enumerate(TASKS, 1):
                page.locator("#task").fill(task)
                status = submit("/agent/clarify")
                run = {"mode": "task", "query": task, "http_status": status} | state()
                report["runs"].append(run)
                capture(f"task-{number}-questions", query=task)
                if number == 1 and page.locator("#questions-panel").is_visible():
                    for group in page.locator("#questions .question").all():
                        group.locator(".options button").first.click()
                    with page.expect_response(
                        lambda response: urlsplit(response.url).path == "/agent/clarify"
                    ):
                        page.locator('#answers-form button[type="submit"]').click()
                    page.wait_for_function(
                        "!document.querySelector('#status').textContent"
                        ".startsWith('Подбираем')")
                    report["runs"].append({"mode": "task-answered", "query": task} | state())
                    capture(f"task-{number}-answered", query=task)
                elif page.locator("#questions-panel").is_visible():
                    with page.expect_response(
                        lambda response: urlsplit(response.url).path == "/agent/clarify"
                    ):
                        page.locator("#skip").click()
                    page.wait_for_function(
                        "!document.querySelector('#status').textContent"
                        ".startsWith('Подбираем')")
                    report["runs"].append({"mode": "task-skipped", "query": task} | state())
                    capture(f"task-{number}-skipped", query=task)
            page.set_viewport_size({"width": 390, "height": 844})
            capture("mobile-after-task")
            page.set_viewport_size({"width": 1280, "height": 900})
            with page.expect_navigation() as navigation:
                page.get_by_role("link", name="Агенты для бизнеса").click()
            capture("business-link", status=navigation.value.status,
                    body=page.locator("body").inner_text()[:300])
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=30)
        log.close()
        report["server_reaped"] = server.poll() is not None
        with socket.socket() as probe:
            report["listener_connect_errno"] = probe.connect_ex(("127.0.0.1", port))
        (HERE / "preview-agent-observations.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({k: report[k] for k in ("checked_head", "server_reaped",
                                              "listener_connect_errno", "page_errors")}
                     | {"screens": len(report["screenshots"]), "runs": len(report["runs"]),
                        "overflow": [s["file"] for s in report["screenshots"]
                                     if s["horizontal_overflow"]]}, ensure_ascii=False))


if __name__ == "__main__":
    if sys.argv[1:2] == ["serve"]:
        serve(int(sys.argv[2]))
    else:
        main()
