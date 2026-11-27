"""Run the offline FastAPI demo or exercise it once without a socket."""

import argparse
import json
import re

import uvicorn
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app


def scenario_guide() -> str:
    """Read the presenter scenario from the project's single maintained guide."""
    pitch = project_path("docs/pitch.md")
    if not pitch.is_file():
        return f"Сценарий: см. docs/pitch.md (файл отсутствует: {pitch})."
    lines = pitch.read_text(encoding="utf-8-sig").splitlines()
    heading = "## Сценарий на пять минут"
    heading_index = next(
        (
            i for i, line in enumerate(lines)
            if re.fullmatch(
                r"##\s+Сценарий на (?:пять|5) минут", line.strip().lstrip("\ufeff").strip()
            )
        ),
        None,
    )
    if heading_index is None:
        return (
            f"Сценарий: см. docs/pitch.md ({pitch}): "
            f"ожидался заголовок «{heading}» (или «## Сценарий на 5 минут»)."
        )
    start = heading_index + 1
    end = next(
        (i for i in range(start, len(lines)) if lines[i].strip().startswith("## ")),
        len(lines),
    )
    scenario = lines[start:end]
    timings = [
        match[1].strip()
        for line in scenario
        if (match := re.match(r"\s*\|\s*(\d+:\d+\s*–\s*\d+:\d+)\s*\|", line))
    ]
    title = f"Сценарий: {timings[0]} → {timings[-1]}" if timings else "Сценарий:"
    return title + "\n" + "\n".join(scenario).strip()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Softline smart search demonstration")
    parser.add_argument("--smoke", action="store_true", help="exercise page and API then exit")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    address_host = f"[{args.host}]" if ":" in args.host else args.host
    print(f"Демо: http://{address_host}:{args.port}/", flush=True)
    print(scenario_guide(), flush=True)
    app = create_app()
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
