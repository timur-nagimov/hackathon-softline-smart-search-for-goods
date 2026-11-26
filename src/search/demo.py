"""Small runnable landing page; the API task will integrate the search interface."""

import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit

LANDING_HTML = """<!doctype html>
<html lang="ru">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Умный поиск Softline</title>
<style>
body {font: 18px/1.6 system-ui,sans-serif; max-width: 780px; margin: 8vh auto; padding: 24px;
      color: #162b48; background: #f5f8fc}
main {background: white; padding: 32px; border-radius: 18px}
h1 {line-height: 1.2} code {background: #edf2f8; padding: 3px 6px}
</style>
<main>
<h1>Умный поиск товаров Softline</h1>
<p>Прототип объяснимого поиска по каталогу программ и оборудования.</p>
<p>Сейчас доступна стартовая страница проекта. Поиск и каталог подключаются следующим этапом.</p>
<h2>Сценарий демонстрации</h2>
<ol>
<li>«сервер» — серверное оборудование.</li>
<li>«винда», «антивирь», «фыекф дштгч» — понимание запроса и объяснение исправлений.</li>
<li>«astra linux» — продукт, варианты лицензии и подтверждённые связи.</li>
</ol>
<p>Проверка проекта: <code>bash scripts/check.sh</code></p>
</main>
</html>
"""


def landing_response() -> tuple[int, dict[str, str], bytes]:
    """The same complete response is used by HTTP and the one-shot smoke command."""
    body = LANDING_HTML.encode("utf-8")
    return (
        HTTPStatus.OK,
        {
            "Content-Type": "text/html; charset=utf-8",
            "Content-Length": str(len(body)),
        },
        body,
    )


class LandingHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if urlsplit(self.path).path != "/":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        status, headers, body = landing_response()
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Softline smart search demonstration")
    parser.add_argument("--smoke", action="store_true", help="print landing response and exit")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    print("Сценарий: сервер → винда → фыекф дштгч → astra linux", flush=True)
    if args.smoke:
        status, headers, body = landing_response()
        print(f"HTTP/1.0 {status} {HTTPStatus(status).phrase}")
        for name, value in headers.items():
            print(f"{name}: {value}")
        print()
        print(body.decode("utf-8"))
        return
    with HTTPServer((args.host, args.port), LandingHandler) as server:
        print(f"Демо: http://{args.host}:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
