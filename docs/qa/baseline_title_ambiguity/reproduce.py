"""Emit complete synthetic title audit evidence through the real public entry points."""

import json
import socket
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from search.api import create_app
from search.baseline import WebsiteBaseline

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from test_baseline_title_ambiguity import INPUTS, imported, products, snapshot  # noqa: E402


def forbidden(*args, **kwargs):
    raise AssertionError("Synthetic evidence reproduction attempted network transport")


def main():
    report = {
        "synthetic": True,
        "genuine_observations": 0,
        "head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "cases": {},
    }
    with patch.object(socket.socket, "connect", forbidden):
        with TemporaryDirectory(prefix="synthetic-1391-", dir=HERE) as temporary:
            for case, row_key in [("collision", "collision_rows"), ("ordered", "ordered_rows")]:
                folder = Path(temporary) / case
                folder.mkdir()
                catalog = products()
                import_catalog = catalog
                if case == "collision":
                    import_catalog = [p for p in catalog if p.product_key.endswith("duplicate-a")]
                root, _, record = imported(folder, INPUTS[row_key], import_catalog)
                before = snapshot(root)
                observed, evidence = WebsiteBaseline([root], catalog).observation(INPUTS["query"])
                # Temporary filesystem paths are incidental; preserve content hashes instead.
                evidence.pop("path")
                with TestClient(create_app(products=catalog, baseline_dir=root)) as client:
                    response = client.get(
                        "/search", params={"q": INPUTS["query"], "mode": "site"}
                    )
                report["cases"][case] = {
                    "expected_keys": [None] if case == "collision"
                    else INPUTS["expected_ordered_keys"],
                    "import_record": record,
                    "adapter_response": observed,
                    "adapter_evidence": evidence,
                    "http_status": response.status_code,
                    "http_response": response.json(),
                    "cache_bytes_unchanged": snapshot(root) == before,
                }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
