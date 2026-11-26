"""Bounded synthetic composition-event observation through the actual demo."""

import json
import os
import signal
import socket
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    report = {"scope": "synthetic DOM composition events, not physical-keyboard evidence",
              "screenshots": [], "requests": [], "page_errors": []}
    with (HERE / "ime-server.log").open("w") as log:
        server = subprocess.Popen(["bash", "scripts/demo.sh", "--port", str(port)],
                                  cwd=ROOT, stdout=log, stderr=log, start_new_session=True)
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                try:
                    page = browser.new_page(viewport={"width": 1280, "height": 900})
                    page.route("**/*", lambda route: route.continue_()
                               if urlsplit(route.request.url).hostname == "127.0.0.1"
                               else route.abort())
                    page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
                    page.on("request", lambda request: report["requests"].append(request.url)
                            if urlsplit(request.url).path in ("/search", "/suggest") else None)
                    for _ in range(240):
                        if server.poll() is not None:
                            raise RuntimeError("Demo exited")
                        try:
                            if page.request.get(base + "/", timeout=1000).status == 200:
                                break
                        except Exception:
                            time.sleep(0.25)
                    else:
                        raise RuntimeError("Demo did not start")
                    page.goto(base)
                    page.locator("#query").evaluate("""el => {
                      el.focus(); el.dispatchEvent(new CompositionEvent('compositionstart'));
                      el.value='касп';
                      el.dispatchEvent(new InputEvent('input', {bubbles:true,isComposing:true}));
                    }""")
                    page.wait_for_timeout(800)
                    report["interim_requests"] = list(report["requests"])
                    for label, action in [("interim", None), ("committed", True)]:
                        if action:
                            page.locator("#query").evaluate("""el => {
                              el.dispatchEvent(new CompositionEvent('compositionend'));
                              el.dispatchEvent(new InputEvent('input', {bubbles:true}));
                            }""")
                            page.wait_for_timeout(800)
                        filename = f"ime-{label}.png"
                        page.screenshot(path=str(HERE / filename), full_page=True)
                        report["screenshots"].append({"file": filename,
                                                      "query": f"composition/{label}",
                                                      "mode": "smart"})
                finally:
                    browser.close()
        finally:
            if server.poll() is None:
                os.killpg(server.pid, signal.SIGTERM)
            report["server_exit"] = server.wait(timeout=15)
            report["server_reaped"] = server.poll() is not None
            with socket.socket() as connection:
                report["listener_connect_errno"] = connection.connect_ex(("127.0.0.1", port))
            (HERE / "ime-observations.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(report["interim_requests"])


if __name__ == "__main__":
    main()
