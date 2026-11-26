# Durable raw data handoff

Complete this handoff **before the producing worker submits or its workspace is cleaned up**.
The consumer owns the resulting copy for the whole measurement/review period. Ask an active
owner or lead for an available source; a historic workspace path is not permanent storage.
Acquisition and final full-catalog measurements remain their feature owners' responsibility.

## Agree on a snapshot

The producer pins a completed, immutable generation: resolve `data/index/.current` once,
rather than resolving each public file across a concurrent rebuild. Keep that generation
and the feed available until the consumer acknowledges successful verification. Exchange:

- Feed source URL, acquisition date, catalog date, producer identity and build revision;
  also the knowledge/alias revision used to build the index.
- The absolute feed path and pinned generation path, plus expected SHA-256 values for
  `feed.xml`, `index/products.json`, `index/search.sqlite3`, `index/metadata.json`.
- The expected hashes in a JSON object keyed by those four relative paths. Send/record
  this manifest separately in the task handoff before copying. The consumer must not
  generate its expected values from the just-copied files or trust metadata alone.

For the original 2026-11-25 full feed, independently recorded SHA-256 is
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`
([full-feed audit](qa/2026-11-26-1225/full-build-observations.json)). Check that value
as well for this snapshot. A different snapshot requires its own provenance and expected hash.

## Copy and verify in the consumer checkout

Run the Python block below with `uv run --offline --no-sync python` after setting
`HANDOFF_FEED`, `HANDOFF_GENERATION`, `HANDOFF_EXPECTED` (the separately received JSON
manifest), and `HANDOFF_DEST` (a fresh directory such as `data/full-handoff-20261126`).
All four paths may contain spaces. Run from the checkout root. Keep the received manifest
and source/date/build notes beside the local copy; record their hashes in measurement reports.

The callable is included so the exact procedure can also be regression tested below.
It copies ordinary files with symlinks dereferenced, streaming hashes to limit memory.
Alternatively copy the **entire pinned generation** with dereferencing and verify the same
canonical files. Never use symlink-only `cp -R`/`rsync -a` on `data/index`: its `.current`
points to a sibling directory that may disappear. Do not use hard links to mutable sources.

```python
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3

from search.build import load_products

NAMES = ("feed.xml", "index/products.json", "index/search.sqlite3", "index/metadata.json")


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def copy_verified(feed, generation, destination, expected):
    if set(expected) != set(NAMES):
        raise ValueError("Expected hashes must cover all four canonical files")
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    (destination / "index").mkdir()
    sources = [Path(feed)] + [Path(generation) / Path(name).name for name in NAMES[1:]]
    for name, source in zip(NAMES, sources):
        target = destination / name
        shutil.copyfile(source, target, follow_symlinks=True)
        if target.is_symlink() or sha256(target) != expected[name]:
            raise ValueError(f"SHA-256 mismatch: {name}")
    metadata = json.loads((destination / "index/metadata.json").read_text())
    if metadata["source_sha256"] != expected["feed.xml"]:
        raise ValueError("Index was built from a different feed")
    products = load_products(destination / "index")
    with sqlite3.connect(f"{(destination / 'index/search.sqlite3').as_uri()}?mode=ro", uri=True) as db:
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert db.execute("SELECT count(*) FROM products_fts").fetchone()[0] == len(products)
    print(f"Verified {len(products)} products at {destination}")


if __name__ == "__main__":
    copy_verified(
        Path(os.environ["HANDOFF_FEED"]).resolve(strict=True),
        Path(os.environ["HANDOFF_GENERATION"]).resolve(strict=True),
        Path(os.environ["HANDOFF_DEST"]).absolute(),
        json.loads(Path(os.environ["HANDOFF_EXPECTED"]).read_text()),
    )
```

On any failure, do not measure or acknowledge the copy. Retain it as failed evidence and
retry into a fresh directory after resolving the source/hash mismatch. After success use
explicit local paths, e.g. `load_products("data/full-handoff-20261126/index")`; the old
`metadata.json` source path is provenance, not a runtime dependency. A copied flat index is
for consumption; use a new output directory for `python -m search.build` rebuilds.

Verify `git check-ignore data/full-handoff-20261126/feed.xml` and the three index paths.
Feed, index, website snapshots and generated caches stay ignored under `data/`; never force
add them. `data/eval/` and its frozen queries/splits/labels remain versioned and unchanged.
Versioned reports/provenance should identify source/date, expected and observed hashes,
code/knowledge revisions and the exact measurement command, within assigned owned paths.
Do not tune against frozen test data or turn missing baseline evidence into a zero score.
Existing Python/uv commands, check-before-submit and shared-file ownership rules still apply.

## Regression checks for the procedure

These documentation-contained pytest tests use the real builder/loader and a **synthetic
handoff scenario using the committed fixture**, never full-feed measurement evidence.
Run both Python blocks together as a temporary pytest module (with `__name__` set by pytest).
They cover owner cleanup, incomplete expected hashes, corrupted transfer, and retained rules.
From the checkout root:

```bash
mkdir -p data/handoff-validation
uv run --offline --no-sync python -c 'from pathlib import Path; doc = Path("docs/data-handoff.md").read_text(); Path("data/handoff-validation/test_documented_handoff.py").write_text("\n".join(part.split("```", 1)[0] for part in doc.split("```python\n")[1:]))'
uv run --offline --no-sync pytest -q data/handoff-validation/test_documented_handoff.py
```

```python
import pytest

from search.build import build_index


def test_a1_durable_copy_and_hash_rejection(tmp_path):
    owner = tmp_path / "owner with spaces"
    owner.mkdir()
    feed = owner / "feed.xml"
    shutil.copyfile("tests/fixtures/feed_sample.xml", feed)
    build_index(feed, owner / "index")
    generation = (owner / "index/.current").resolve(strict=True)
    # Producer records expectations before the consumer copies anything.
    expected = {"feed.xml": sha256(feed)}
    expected.update({name: sha256(generation / Path(name).name) for name in NAMES[1:]})
    # A later publication must not change the pinned handoff generation.
    build_index(feed, owner / "index")
    assert generation != (owner / "index/.current").resolve(strict=True)
    local = tmp_path / "consumer with spaces"
    copy_verified(feed, generation, local, expected)
    with pytest.raises(ValueError, match="all four"):
        copy_verified(feed, generation, tmp_path / "incomplete", {})
    bad = dict(expected, **{"index/search.sqlite3": "0" * 64})
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        copy_verified(feed, generation, tmp_path / "corrupt", bad)
    shutil.rmtree(owner)
    assert load_products(local / "index")
    assert all(not (local / name).is_symlink() for name in NAMES)
    assert all(sha256(local / name) == expected[name] for name in NAMES)
    with sqlite3.connect(local / "index/search.sqlite3") as db:
        assert db.execute("SELECT count(*) FROM products_fts").fetchone()[0] > 0


def test_a2_conventions_preserved():
    import subprocess

    agents = Path("AGENTS.md").read_text()
    for text in ("Python 3", "uv", "pytest", "ruff", "bash scripts/install.sh",
                 "bash scripts/check.sh", "bash scripts/demo.sh", "ownedPaths",
                 "lead must assign ownership", "check.sh` passes", "frozen"):
        assert text in agents
    ignored = ["data/handoff-check/" + name for name in NAMES]
    result = subprocess.run(["git", "check-ignore", *ignored], capture_output=True, text=True)
    assert result.returncode == 0 and result.stdout.splitlines() == ignored
    result = subprocess.run(["git", "check-ignore", "data/eval/queries.csv"], capture_output=True)
    assert result.returncode == 1
```
