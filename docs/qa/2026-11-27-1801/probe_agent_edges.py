"""Bounded HTTP probes against this audit's already-running full demo."""

import json
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
base = next(
    line.split()[-1]
    for line in (HERE / "full-agent-server.log").read_text().splitlines()
    if line.startswith("Демо:")
).rstrip("/")
rows = []
requests = [
    Request(
        base + "/agent/clarify",
        data=json.dumps({"q": "рецепт торта"}).encode(),
        headers={"Content-Type": "application/json"},
    ),
    Request(
        base + "/agent/clarify",
        data=json.dumps({"q": "рецепт торта", "answers": {}}).encode(),
        headers={"Content-Type": "application/json"},
    ),
    Request(base + "/agent/search?" + urlencode({"q": "электронная подпись для ИП"})),
]
for request in requests:
    started = time.monotonic()
    with urlopen(request, timeout=30) as response:
        data = json.load(response)
        rows.append(
            {
                "url": request.full_url,
                "status": response.status,
                "wall_seconds": time.monotonic() - started,
                "body": data,
            }
        )
    print(request.full_url, rows[-1]["wall_seconds"], flush=True)
(HERE / "agent-edge-probes.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
