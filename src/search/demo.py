"""Run the offline FastAPI demo or exercise it once without a socket."""

import argparse
import json

import uvicorn
from fastapi.testclient import TestClient

from search.api import create_app

SCENARIO = (
    "Сценарий: 0–1 мин — сервер, сравнение с сайтом; "
    "1–2 мин — винда, антивирь, фыекф дштгч; "
    "2–3 мин — astra linux и связанные решения; "
    "3–4 мин — крипто про csp 5.0, варианты лицензии; "
    "4–5 мин — 365, max patrol, подсказки и объяснения."
)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Softline smart search demonstration")
    parser.add_argument("--smoke", action="store_true", help="exercise page and API then exit")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--event-log", nargs="?", const="data/demo-events.jsonl",
        help="opt into local search events; optionally supply a JSONL path",
    )
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    address_host = f"[{args.host}]" if ":" in args.host else args.host
    print(f"Демо: http://{address_host}:{args.port}/", flush=True)
    print(SCENARIO, flush=True)
    app = create_app(event_log=args.event_log)
    if args.smoke:
        with TestClient(app) as client:
            root = client.get("/")
            root.raise_for_status()
            print(f"HTTP/1.1 {root.status_code} OK")
            print(root.text)
            for path, query in (("/search", "сервер"), ("/suggest", "аст")):
                response = client.get(path, params={"q": query})
                response.raise_for_status()
                data = response.json()
                if path == "/search":
                    assert len({c["product_key"] for c in data["results"]}) >= 4
                    assert all(c["explanation"] for c in data["results"])
                else:
                    assert data["products"], "No real suggestions returned"
                print(f"GET {path}?q={query}: {response.status_code}")
                print(json.dumps(data, ensure_ascii=False))
        return
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
