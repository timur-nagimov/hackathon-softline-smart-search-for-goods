"""Copy dereferenced full files and verify independently supplied lead hashes."""
import hashlib
import json
import shutil
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT.parent / "lead-e2-a1008/.review/full-data"
EXPECTED = {
    "feed.xml": "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148",
    "index/products.json": "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab",
    "index/search.sqlite3": "7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74",
    "index/metadata.json": "b40d49c937f07c22336ff9ad55ba286a04481d3dcbf35cbc61c8c75668c6b62a",
}


def main():
    report = {"authority": "lead2085 independently supplied manifest; producer confirmation1862",
              "source": str(SOURCE), "files": {}}
    for name, expected in EXPECTED.items():
        target = ROOT / "data" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SOURCE / Path(name).name, target, follow_symlinks=True)
        with target.open("rb") as stream:
            observed = hashlib.file_digest(stream, "sha256").hexdigest()
        assert observed == expected and not target.is_symlink(), name
        report["files"][name] = {"expected": expected, "observed": observed,
                                  "bytes": target.stat().st_size, "ordinary": True}
    with sqlite3.connect(ROOT / "data/index/search.sqlite3") as db:
        report["integrity"] = db.execute("PRAGMA integrity_check").fetchone()[0]
        report["fts_rows"] = db.execute("SELECT count(*) FROM products_fts").fetchone()[0]
    metadata = json.loads((ROOT / "data/index/metadata.json").read_text())
    assert metadata["source_sha256"] == EXPECTED["feed.xml"]
    report["metadata"] = metadata
    Path(__file__).with_name("data-verification.json").write_text(json.dumps(report, indent=2))
    print(report["integrity"], report["fts_rows"])


if __name__ == "__main__":
    main()
