"""Capture the public CLI against committed synthetic inputs, without a server or network."""

import hashlib
import json
import platform
import socket
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def sha256(payload):
    return hashlib.sha256(payload).hexdigest()


def main():
    cases = json.loads((HERE / "cases.json").read_bytes())
    payload = (HERE / "products.json").read_bytes()
    rows = json.loads(payload)
    observations = []
    with tempfile.TemporaryDirectory(prefix="inspector-unicode-") as directory:
        source = Path(directory) / "products.json"
        output = Path(directory) / "previous-output"

        def capture(case_id, key, expected_row, format_, input_payload, duplicate=False):
            source.write_bytes(input_payload)
            output.write_bytes(b"SYNTHETIC previous output\x00\xff")
            sentinel = output.read_bytes()
            index = source if format_ == "json" else source.parent
            argv = [sys.executable, "-m", "search.inspect_product", "--index", str(index),
                    "--product-key", key, "--format", format_]
            if expected_row is None:
                argv.extend(["--output", str(output)])
            result = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True,
                                    encoding="utf-8", check=False, timeout=15)
            expected_error = (
                "Product inspection failed: Index contains empty or duplicate product keys\n"
                if duplicate else f"Product inspection failed: Unknown product key: {key}\n"
            )
            source_unchanged = source.read_bytes() == input_payload
            output_unchanged = output.read_bytes() == sentinel
            if expected_row is None:
                passed = (result.returncode == 1 and result.stdout == ""
                          and result.stderr == expected_error and output_unchanged)
            elif format_ == "json":
                report = json.loads(result.stdout) if result.returncode == 0 else {}
                passed = (result.returncode == 0 and result.stderr == ""
                          and report.get("product") == rows[expected_row]
                          and report["source"]["products_sha256"] == sha256(input_payload))
            else:
                from lxml import html

                page = html.fromstring(result.stdout) if result.returncode == 0 else None
                passed = (result.returncode == 0 and result.stderr == ""
                          and page.xpath("//h1/text()") == [rows[expected_row]["name"]]
                          and [json.loads(text) for text in
                               page.xpath("//article/details/pre/text()")]
                          == rows[expected_row]["variants"])
            observations.append({
                "id": case_id, "key": key, "key_codepoints": [f"U+{ord(c):04X}" for c in key],
                "format": format_, "argv": argv,
                "expected": {"exit": 0 if expected_row is not None else 1,
                             "source_row": expected_row,
                             "stderr": "" if expected_row is not None else expected_error},
                "actual": {"exit": result.returncode, "stdout": result.stdout,
                           "stderr": result.stderr},
                "source_sha256_before": sha256(input_payload),
                "source_sha256_after": sha256(source.read_bytes()),
                "source_unchanged": source_unchanged, "previous_output_unchanged": output_unchanged,
                "passed": passed and source_unchanged,
            })

        for case in cases["lookups"]:
            for format_ in ("json", "html"):
                capture(case["id"], case["key"], case["row"], format_, payload)
        for case in cases["missing"]:
            for format_ in ("json", "html"):
                capture(case["id"], case["key"], None, format_, payload)
        for row_index in (0, 1):
            duplicate = {**rows[row_index], "name": "SYNTHETIC ambiguous second record"}
            duplicate_payload = (json.dumps([*rows, duplicate], ensure_ascii=False)).encode("utf-8")
            for label, key in (("exact", rows[row_index]["product_key"]),
                               ("unrelated", rows[-1]["product_key"])):
                capture(f"duplicate-row-{row_index}-{label}", key, None, "json",
                        duplicate_payload, duplicate=True)

    evidence = {
        "synthetic": True, "captured_at": datetime.now(UTC).isoformat(),
        "hostname": socket.gethostname(), "python": platform.python_version(),
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                            text=True).strip(),
        "file_sha256": {str(path.relative_to(ROOT)): sha256(path.read_bytes()) for path in (
            HERE / "products.json", HERE / "cases.json", HERE / "capture.py",
            ROOT / "src/search/inspect_product.py", ROOT / "src/search/models.py",
            ROOT / "tests/test_inspector_unicode_identifiers.py",
        )},
        "observations": observations,
    }
    (HERE / "actual.json").write_text(json.dumps(evidence, ensure_ascii=True, indent=2) + "\n",
                                      encoding="utf-8")
    passed = sum(observation["passed"] for observation in observations)
    print(f"{passed}/{len(observations)} CLI observations passed; evidence: {HERE / 'actual.json'}")
    return int(passed != len(observations))


if __name__ == "__main__":
    raise SystemExit(main())
