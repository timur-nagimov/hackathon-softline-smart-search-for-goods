"""T-1689 demo check: walk every SPEC user flow through the real scripts/demo.sh.

Run from the checkout root, as one command line (PREFIX names the catalogue in use):
    uv run --offline --no-sync --with playwright python
        docs/qa/2026-11-27-1801/capture_walk.py PREFIX
The demo serves whatever data/index holds (README's documented path). External images are
blocked to keep the run offline; the loopback demo and its API are real. Screens are JPEG
full-page captures to keep the archive small.
"""

import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SHELL = (
    ROOT
    / "data/browser/chromium_headless_shell-1255"
    / "chrome-headless-shell-mac-arm64/chrome-headless-shell"
)

ORGANISER = [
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
]
INTENT = [
    "сервер",
    "серверы",
    "купить сервер",
    "ПО для сервера",
    "windows server",
    "серверная лицензия",
    "альт сервер",
    "ноутбук",
    "коммутатор",
    "схд",
]
PHENOMENA = [
    "антивирь",
    "винда",
    "офис",
    "мдаемон",
    "астра линукс",
    "фыекф дштгч",
    "каспер",
    "крипто про",
    "макс патрол",
    "кибербэкап",
    "анидеск",
    "офис 365",
    "р7 офис",
    "мой офис",
]
CONSTRAINTS = [
    "kaspersky small office security 10 пк на 2 года",
    "крипто про csp 4.0",
    "dr.web на 1 год 5 устройств",
    "продление kaspersky endpoint security",
    "windows 11 pro",
]
AC18 = [
    "satra linux special edition",
    "макс патрол epp",
    "антивирус кроме Kaspersky",
    "AnyDesk",
    "Microsoft Office 2019",
    "сервер",
]
TASKS = [
    "офис на 10 человек на линуксе",
    "нужен антивирус для 10 компьютеров на Astra",
    "защитить 10 ПК на Astra",
    "МойОфис или Р7-Офис",
    "антивирус, не касперский",
    "офис не microsoft",
    "удалённый доступ вместо teamviewer",
    "abbyy finereader",
    "teamviewer",
]
OWN = [
    "межсетевой экран для филиала",
    "vpn на 20 сотрудников",
    "офис для НКО на 5 пользователей",
    "запасной аккумулятор для ноутбука",
    "почта для 25 сотрудников",
    "резервное копирование без облака",
    "защита рабочих мест кроме Dr.Web на Linux",
    "офис для небольшой компании на 7 пользователей",
    "сервер с двумя процессорами",
    "windows 10 enterprise на 12 месяцев",
    "резервное копирование для linux",
    "электронная подпись для ИП",
    "сервер до 300000 рублей",
    "ноутбук lenovo",
    "коммутатор 24 порта",
    "windows 10 pro",
    "Р7 офис для 30 пользователей на год",
    "КриптоПро CSP 5.0 для macOS",
    "антивирус без продления",
    "RuDesktop",
    "office 2024 на Mac",
    "МТС Линк Вебинары",
    "qqzz nonproduct 987",
    "рецепт торта",
    "qwertyzxcv",
    "12345",
    "!!!",
    "' OR 1=1 --",
    "<script>alert(1)</script>",
    "🙂 антивирус",
    "kasperski",
    "laptop",
    "Astra Linux",
    "  касперский  ",
    "а",
    "x" * 1001,
]
PREFIXES = ["аст", "фыек", "каспер", "криптоп", "мдае", "серв", "а", "zzzzqq", "Ф", "1", "ms"]


def context_projection(body):
    result = {
        key: body[key] for key in ("query", "understanding", "context", "detail") if key in body
    }
    if "results" in body:
        result["results"] = [
            {
                key: card[key]
                for key in (
                    "product_key",
                    "name",
                    "selected_sku",
                    "section",
                    "relevant",
                    "constraint_status",
                    "context_status",
                    "context_explanation",
                    "context_evidence",
                )
                if key in card
            }
            for card in body["results"]
        ]
    result["projection"] = "Profile evidence retained; sibling variants and pictures omitted."
    return result


def main():
    prefix = sys.argv[1]
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    command = ["bash", "scripts/demo.sh", "--host", "127.0.0.1", "--port", str(port)]
    report = {
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "started_at": datetime.now(UTC).isoformat(),
        "catalogue": prefix,
        "command": command,
        "browser": f"{SHELL.name} 1255, --no-sandbox --single-process --no-zygote",
        "screenshots": [],
        "flows": [],
        "suggestions": [],
        "http_edges": [],
        "page_errors": [],
        "console_errors": [],
    }
    log = (HERE / f"{prefix}-server.log").open("w")
    server = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=log, start_new_session=True)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=True,
                executable_path=str(SHELL),
                args=["--no-sandbox", "--single-process", "--no-zygote"],
            )
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.set_default_timeout(120000)
            page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
            page.on(
                "console",
                lambda message: (
                    report["console_errors"].append(message.text)
                    if message.type == "error"
                    and "ERR_FAILED" not in message.text
                    and "net::" not in message.text
                    else None
                ),
            )
            page.route(
                "**/*",
                lambda route: (
                    route.continue_()
                    if urlsplit(route.request.url).hostname == "127.0.0.1"
                    else route.abort()
                ),
            )
            for _ in range(480):
                if server.poll() is not None:
                    raise RuntimeError("Demo exited before becoming ready")
                try:
                    with urlopen(base + "/", timeout=2) as ready:
                        if ready.status == 200:
                            break
                except Exception:  # noqa: BLE001 - server still starting
                    time.sleep(0.25)
            else:
                raise RuntimeError("Actual demo did not become ready")
            report["ready_at"] = datetime.now(UTC).isoformat()

            def capture(label, **extra):
                filename = f"{prefix}-{len(report['screenshots']) + 1:03d}-{label}.jpg"
                page.screenshot(path=str(HERE / filename), full_page=True, type="jpeg", quality=55)
                report["screenshots"].append(
                    {
                        "file": filename,
                        "url": page.url,
                        "viewport": page.viewport_size,
                        "horizontal_overflow": page.evaluate(
                            "document.documentElement.scrollWidth > window.innerWidth"
                        ),
                        "sha256": hashlib.sha256((HERE / filename).read_bytes()).hexdigest(),
                    }
                    | extra
                )

            def slug(text):
                kept = "".join(c if c.isalnum() else "-" for c in text.lower())[:28]
                return "-".join(part for part in kept.split("-") if part) or "symbols"

            def wait_settled():
                page.wait_for_function(
                    "!document.querySelector('#status').textContent.startsWith('Ищем')"
                )

            def search(query, label, mode="smart", submit="button", transport=True):
                radio = page.locator(f'input[name="mode"][value="{mode}"]')
                if not radio.is_checked():
                    radio.check()
                    wait_settled()
                page.locator("#query").fill(query)
                page.keyboard.press("Escape")
                data, status = None, None
                if not transport:
                    page.locator("#search-form button").click()
                    page.wait_for_selector("#status.error")
                elif query.strip():
                    with page.expect_response(
                        lambda response: urlsplit(response.url).path == "/search"
                    ) as pending:
                        if submit == "enter":
                            page.locator("#query").press("Enter")
                        else:
                            page.locator("#search-form button").click()
                    response = pending.value
                    status = response.status
                    try:
                        data = response.json()
                    except Exception:  # noqa: BLE001 - recorded as non-JSON
                        data = None
                    wait_settled()
                else:
                    page.locator("#search-form button").click()
                body = data if isinstance(data, dict) else {}
                understanding = body.get("understanding") or {}
                results = body.get("results") or []
                flow = {
                    "label": label,
                    "query": query if len(query) < 200 else f"{query[:20]}…({len(query)} chars)",
                    "mode": mode,
                    "http_status": status,
                    "status_text": page.locator("#status").inner_text(),
                    "understood": page.locator("#understanding").inner_text()
                    if page.locator("#understanding").is_visible()
                    else None,
                    "intent": understanding.get("intent"),
                    "constraints": understanding.get("constraints"),
                    "excluded": understanding.get("excluded_entities"),
                    "baseline": body.get("baseline"),
                    "top4": [
                        {
                            key: card.get(key)
                            for key in (
                                "product_key",
                                "name",
                                "vendor",
                                "selected_sku",
                                "section",
                                "relevant",
                                "explanation",
                            )
                        }
                        for card in results[:4]
                    ],
                    "result_count": len(results),
                    "distinct_keys": len({c.get("product_key") for c in results}),
                    "relevant_count": sum(1 for c in results if c.get("relevant")),
                    "sections": sorted({c.get("section") for c in results if c.get("section")}),
                    "recommendations": [
                        {key: card.get(key) for key in ("product_key", "name", "section", "reason")}
                        for card in (body.get("recommendations") or [])[:8]
                    ],
                    "visible_cards": page.locator("#results .card:visible").count(),
                    "visible_recommendations": page.locator(
                        "#recommendations .card:visible"
                    ).count(),
                    "badges": sorted(
                        {badge.get("label") for c in results for badge in c.get("badges") or []}
                    ),
                }
                report["flows"].append(flow)
                capture(label, query=flow["query"], mode=mode)
                return flow

            # Landing, responsive layout, keyboard focus and the agent link target.
            print("browser and demo ready", flush=True)
            page.goto(base, wait_until="networkidle")
            link = page.get_by_role("link", name="Агентский подбор")
            capture(
                "landing-desktop",
                agent_links=link.count(),
                catalogue_note=page.locator(".catalog-note").inner_text(),
            )
            page.set_viewport_size({"width": 390, "height": 844})
            capture("landing-mobile")
            page.set_viewport_size({"width": 1280, "height": 900})
            page.locator("body").focus()
            for _ in range(3):
                page.keyboard.press("Tab")
            capture(
                "keyboard-focus",
                focused=page.evaluate("document.activeElement.outerHTML.slice(0, 120)"),
            )
            page.evaluate("document.activeElement.blur()")
            with page.expect_navigation() as navigation:
                link.click()
            capture(
                "agent-link-target",
                status=navigation.value.status,
                body=page.locator("body").inner_text()[:200],
            )
            page.goto(base, wait_until="networkidle")

            # Empty and whitespace-only submissions stay client-side.
            search("", "empty-submit")
            search("   ", "whitespace-submit")

            for group, queries in (
                ("organiser", ORGANISER),
                ("intent", INTENT),
                ("phenomenon", PHENOMENA),
                ("constraint", CONSTRAINTS),
                ("ac18", AC18),
                ("task", TASKS),
                ("own", OWN),
            ):
                for number, query in enumerate(queries, 1):
                    search(query, f"{group}-{number:02d}-{slug(query)}")
            search("astra linux", "enter-key-submit", submit="enter")

            # Licence selection refreshes the selected SKU, price and constraint claims.
            search("kaspersky small office security 10 пк на 2 года", "licence-before")
            select = page.locator("#results .card select").first
            options = select.locator("option")
            before = select.input_value()
            target = next(str(i) for i in range(options.count()) if str(i) != before)
            with page.expect_response(
                lambda response: urlsplit(response.url).path == "/variant-badges", timeout=15000
            ):
                select.select_option(target)
            page.wait_for_timeout(300)
            capture(
                "licence-after",
                selected_before=before,
                selected_after=target,
                option=options.nth(int(target)).inner_text(),
                claims=page.locator("#results .card")
                .first.locator(".sku-constraint")
                .all_inner_texts(),
            )

            # Same query on the cached site, then back to our search.
            search("сервер", "site-mode-server", mode="site")
            search("астра линукс", "site-mode-astra", mode="site")
            page.locator('input[name="mode"][value="smart"]').check()
            wait_settled()
            capture("smart-restored-same-query", status_text=page.locator("#status").inner_text())

            # Live suggestions for SPEC prefixes and own inputs, then keyboard choice.
            for number, query in enumerate(PREFIXES, 1):
                page.locator("#query").fill("")
                page.locator("#query").press("Escape")
                with page.expect_response(
                    lambda response: urlsplit(response.url).path == "/suggest"
                ) as pending:
                    page.locator("#query").type(query, delay=20)
                body = pending.value.json()
                page.wait_for_timeout(450)
                visible = page.locator("#suggestions").is_visible()
                report["suggestions"].append(
                    {
                        "prefix": query,
                        "http_status": pending.value.status,
                        "visible": visible,
                        "queries": [row.get("query") for row in body.get("queries") or []][:5],
                        "categories": [row.get("name") for row in body.get("categories") or []][:5],
                        "products": [
                            [row.get("name"), row.get("price_label")]
                            for row in body.get("products") or []
                        ][:6],
                        "options": page.locator("#suggestions [role=option]").count(),
                    }
                )
                capture(f"suggest-{number:02d}-{slug(query)}", prefix=query)
            page.locator("#query").fill("")
            page.locator("#query").type("каспер", delay=20)
            page.wait_for_selector("#suggestions [role=option]")
            page.keyboard.press("ArrowDown")
            page.keyboard.press("ArrowDown")
            capture(
                "keyboard-active-suggestion",
                active=page.locator("#suggestions [aria-selected=true]").inner_text(),
            )
            with page.expect_response(lambda response: urlsplit(response.url).path == "/search"):
                page.keyboard.press("Enter")
            wait_settled()
            capture(
                "keyboard-selected-result",
                query=page.locator("#query").input_value(),
                status_text=page.locator("#status").inner_text(),
            )
            page.locator("#query").fill("")
            page.locator("#query").type("астр", delay=20)
            page.wait_for_selector("#suggestions [role=option]")
            page.keyboard.press("Escape")
            capture(
                "suggestions-escaped", suggestions_visible=page.locator("#suggestions").is_visible()
            )

            # New category completion must preserve the selected category scope.
            page.locator("#query").fill("анти")
            page.wait_for_selector("#suggestions [role=option]")
            capture("category-home-antivirus-suggestion")
            home = (
                page.locator("#suggestions [role=option]")
                .filter(has_text="Антивирусы для дома")
                .first
            )
            with page.expect_response(
                lambda response: urlsplit(response.url).path == "/search"
            ) as pending:
                home.click()
            wait_settled()
            report["category_selection"] = {
                "query": page.locator("#query").input_value(),
                "request": pending.value.url,
                "response": pending.value.json(),
            }
            capture("category-home-antivirus-result")

            search("x" * 256, "long-token-desktop")
            # Mobile results and suggestions.
            page.set_viewport_size({"width": 390, "height": 844})
            search("x" * 256, "long-token-mobile")
            search("astra linux", "mobile-results")
            page.locator("#query").fill("")
            page.locator("#query").type("крипт", delay=20)
            page.wait_for_selector("#suggestions [role=option]")
            capture("mobile-suggestions")
            page.locator("#query").press("Escape")
            page.set_viewport_size({"width": 1280, "height": 900})

            # Deliberate transport failure and recovery; suggestions failure.
            page.route("**/search?*", lambda route: route.abort())
            search("сервер", "deliberate-search-transport-error", transport=False)
            page.unroute("**/search?*")
            page.route("**/suggest?*", lambda route: route.abort())
            page.locator("#query").fill("")
            page.locator("#query").type("каспе", delay=20)
            page.wait_for_timeout(800)
            capture(
                "deliberate-suggest-transport-error",
                status_text=page.locator("#status").inner_text(),
            )
            page.unroute("**/suggest?*")
            search("сервер", "recovered-after-error")

            # Newly merged API profiles: same query, explicit override, invalid input.
            report["context_api"] = []
            for query, context in (
                ("антивирус", None),
                ("антивирус", "smallwindowsbusiness"),
                ("антивирус", "linuxprocurement"),
                ("антивирус", "manageddevices"),
                ("антивирус на Linux на 25 пользователей", "smallwindowsbusiness"),
                ("антивирус", ""),
                ("антивирус", "unknown-profile"),
            ):
                params = {"q": query}
                if context is not None:
                    params["context"] = context
                response = page.request.get(base + "/search", params=params)
                report["context_api"].append(
                    {
                        "params": params,
                        "status": response.status,
                        "body": context_projection(response.json()),
                    }
                )
            capture("context-api-scope", note="Profiles are API-only; no selector is served.")

            if prefix in ("retry", "final"):
                # Exercise the merged edit-in-place paste handler through its DOM entry point.
                page.goto(base, wait_until="networkidle")
                page.locator("#query").fill("HEADtail")
                paste = page.evaluate("""() => {
                    const input = document.querySelector('#query');
                    input.focus(); input.setSelectionRange(4, 4);
                    const data = new DataTransfer();
                    data.setData('text/plain', 'p'.repeat(1005));
                    input.dispatchEvent(new ClipboardEvent('paste', {
                        clipboardData: data, bubbles: true, cancelable: true
                    }));
                    return {value: input.value, notice:
                        document.querySelector('#query-notice').textContent};
                }""")
                capture("paste-preserves-surrounding-text", **paste)
                report["paste_edit"] = paste

            edges = [
                "/search",
                "/search?q=",
                "/search?q=%20",
                "/search?q=a&mode=bogus",
                "/search?q=" + quote("x" * 1001),
                "/search?q=%01",
                "/suggest",
                "/suggest?q=",
                "/suggest?q=" + quote("я" * 1001),
                "/variant-badges",
                "/variant-badges?product_key=nope&sku=nope",
                "/agent",
                "/agent?q=" + quote("сервер"),
                "/analytics",
                "/agent/business",
                "/agent/business/report",
                "/business",
                "/docs",
                "/openapi.json",
                "/app.js",
                "/style.css",
                "/index.html",
                "/..%2fpyproject.toml",
                "/nonexistent",
            ]
            for path in edges:
                response = page.request.get(base + path)
                text = response.text()
                report["http_edges"].append(
                    {"path": path[:80], "status": response.status, "body": text[:160]}
                )
            for path in ("/agent", "/agent/business", "/search?q=a&mode=bogus"):
                page.goto(base + path, wait_until="networkidle")
                capture(f"http-{slug(path)}", path=path)
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=30)
        log.close()
        report["server_exit"] = server.returncode
        report["finished_at"] = datetime.now(UTC).isoformat()
        report["server_reaped"] = server.poll() is not None
        with socket.socket() as probe:
            report["listener_connect_errno"] = probe.connect_ex(("127.0.0.1", port))
        (HERE / f"{prefix}-observations.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        )
    print(
        json.dumps(
            {
                key: report[key]
                for key in (
                    "checked_head",
                    "server_reaped",
                    "listener_connect_errno",
                    "page_errors",
                    "console_errors",
                )
            }
            | {
                "screens": len(report["screenshots"]),
                "overflow": [s["file"] for s in report["screenshots"] if s["horizontal_overflow"]],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
