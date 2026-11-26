"""Summarize only recorded current observations; empty/damaged controls cannot pass."""
import copy
import hashlib
import json
import struct
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def summarize(data, expected_flows=None, expected_screens=None):
    flows = data.get("flows", [])
    screens = data.get("screenshots", [])
    counts = [len({c.get("product_key") for c in f.get("results", f.get("cards", []))
                   if c.get("product_key")}) for f in flows]
    valid = sum(n >= 4 for n in counts)
    return {"flows": len(flows), "screens": len(screens), "four_cards": valid,
            "shape_complete": bool(flows and screens) and valid == len(flows)
            and (expected_flows is None or len(flows) == expected_flows)
            and (expected_screens is None or len(screens) == expected_screens)
            and data.get("server_reaped") is True and not data.get("page_errors"),
            "page_errors": data.get("page_errors", []),
            "listener_connect_errno": data.get("listener_connect_errno")}


def main():
    results = {}
    rows = []
    for relative in ["clean/live-observations.json", "live-observations.json",
                     "version-refresh.json"]:
        path = HERE / relative
        data = json.loads(path.read_text())
        expected = (20, 20) if relative == "version-refresh.json" else (60, 81)
        observed = summarize(data, *expected)
        damaged = copy.deepcopy(data)
        for flow in damaged.get("flows", []):
            flow["results"] = []
            flow["cards"] = []
        truncated = copy.deepcopy(data)
        truncated["flows"] = truncated["flows"][:1]
        truncated["screenshots"] = truncated["screenshots"][:1]
        controls = {"empty": summarize({}, *expected),
                    "emptied_cards": summarize(damaged, *expected),
                    "truncated": summarize(truncated, *expected)}
        assert not any(c["shape_complete"] for c in controls.values())
        results[relative] = {"observed": observed, "controls": controls}
        assert observed["shape_complete"], relative
        assert observed["listener_connect_errno"] != 0
        for screen in data["screenshots"]:
            file = path.parent / screen["file"]
            content = file.read_bytes()
            assert content.startswith(b"\x89PNG\r\n\x1a\n")
            width, height = struct.unpack(">II", content[16:24])
            rows.append({"file": str(file.relative_to(HERE)), "query": screen["query"],
                         "mode": screen.get("mode", "smart"), "width": width,
                         "height": height, "sha256": hashlib.sha256(content).hexdigest()})
    report_data = json.loads((HERE / "report-observations.json").read_text())
    assert not report_data["page_errors"]
    assert len(report_data["screenshots"]) == 14
    for screen in report_data["screenshots"]:
        file = HERE / screen["file"]
        content = file.read_bytes()
        assert content.startswith(b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", content[16:24])
        rows.append({"file": screen["file"], "query": screen["query"],
                     "mode": screen["mode"], "width": width, "height": height,
                     "sha256": hashlib.sha256(content).hexdigest()})
    results["reports"] = {"screens": len(report_data["screenshots"]),
                           "page_errors": report_data["page_errors"],
                           "overflow": [s["file"] for s in report_data["screenshots"]
                                        if s.get("horizontal_overflow")]}
    ime = json.loads((HERE / "ime-observations.json").read_text())
    assert ime["server_reaped"] and ime["listener_connect_errno"] != 0
    assert not ime["page_errors"] and len(ime["screenshots"]) == 2
    results["ime"] = {"screens": 2, "interim_requests": ime["interim_requests"],
                       "scope": ime["scope"], "server_reaped": ime["server_reaped"]}
    for screen in ime["screenshots"]:
        content = (HERE / screen["file"]).read_bytes()
        assert content.startswith(b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", content[16:24])
        rows.append({"file": screen["file"], "query": screen["query"],
                     "mode": screen["mode"], "width": width, "height": height,
                     "sha256": hashlib.sha256(content).hexdigest()})
    results["screens"] = rows
    preliminary_rows = []
    results["preliminary"] = {}
    for folder in sorted(HERE.glob("preliminary-full-*")):
        data = json.loads((folder / "live-observations.json").read_text())
        status = summarize(data, 60, 81)
        assert not status["shape_complete"] and data["server_reaped"]
        assert data["listener_connect_errno"] != 0
        results["preliminary"][folder.name] = status
        for screen in data["screenshots"]:
            file = folder / screen["file"]
            content = file.read_bytes()
            assert content.startswith(b"\x89PNG\r\n\x1a\n")
            preliminary_rows.append({"file": str(file.relative_to(HERE)),
                                     "query": screen["query"],
                                     "sha256": hashlib.sha256(content).hexdigest()})
    results["preliminary_screens"] = preliminary_rows
    preliminary_table = "| Screen | Query | SHA256 |\n| --- | --- | --- |\n"
    for row in preliminary_rows:
        query = row["query"].replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")
        preliminary_table += (f"| [{row['file']}]({row['file']}) | {query or '(empty)'} | "
                              f"{row['sha256']} |\n")
    (HERE / "preliminary-screens.md").write_text(
        "# Incomplete inspector-eviction attempts, not acceptance evidence\n\n"
        + preliminary_table)
    historical_rows = []
    archive = HERE / "before-ime-merge"
    for name in ("live-observations.json", "ime-observations.json"):
        data = json.loads((archive / name).read_text())
        assert data["server_reaped"] and data["listener_connect_errno"] != 0
        for screen in data["screenshots"]:
            file = archive / screen["file"]
            content = file.read_bytes()
            assert content.startswith(b"\x89PNG\r\n\x1a\n")
            historical_rows.append({"file": str(file.relative_to(HERE)),
                                    "query": screen["query"],
                                    "sha256": hashlib.sha256(content).hexdigest()})
    assert len(historical_rows) == 83
    results["historical_screens"] = historical_rows
    historical_table = "| Screen | Query | SHA256 |\n| --- | --- | --- |\n"
    for row in historical_rows:
        query = row["query"].replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")
        historical_table += (f"| [{row['file']}]({row['file']}) | {query or '(empty)'} | "
                             f"{row['sha256']} |\n")
    (HERE / "historical-screens.md").write_text(
        "# Completed observations before main36a2919 IME fix, explicitly historical\n\n"
        + historical_table)
    results["checked_head"] = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    results["source_hash_scope"] = (
        "Summarizer head; capture-time heads are separately recorded in each browser JSON."
    )
    results["source_hashes"] = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for pattern in ["src/search/*.py", "web/*", "knowledge/*.yaml", "knowledge/*.json"]
        for p in ROOT.glob(pattern) if p.is_file()
    }
    results["unchanged_data"] = {}
    for name, entry in json.loads((HERE / "data-verification.json").read_text())["files"].items():
        with (ROOT / "data" / name).open("rb") as stream:
            observed = hashlib.file_digest(stream, "sha256").hexdigest()
        assert observed == entry["expected"], name
        results["unchanged_data"][name] = observed
    (HERE / "observation-summary.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    table = "| Screen | Query | Mode | Pixels |\n| --- | --- | --- | --- |\n"
    for row in rows:
        query = row["query"].replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")
        table += (f"| [{row['file']}]({row['file']}) | {query or '(empty)'} | "
                  f"{row['mode']} | {row['width']}×{row['height']} |\n")
    (HERE / "screens.md").write_text("# Current screen manifest\n\n" + table)
    print(json.dumps({k: v for k, v in results.items() if k.endswith(".json")}, indent=2))
    print(f"Verified {len(rows)} PNG screens and all four unchanged data hashes")


if __name__ == "__main__":
    main()
