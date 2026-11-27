"""Portable compression and lossless reconstruction controls for retained evidence."""

import copy
import gzip
import json
import runpy
from pathlib import Path

import pytest

DIRECTORY = Path(__file__).resolve().parents[1] / "docs/alternative-purchase-terms/review-fix"
PACK = runpy.run_path(str(DIRECTORY / "pack.py"))


@pytest.fixture
def tiny_pair(tmp_path):
    """Tiny synthetic bodies retain the verifier's complete 466-response contract."""
    source, destination = tmp_path / "source", tmp_path / "packed"
    source.mkdir()
    destination.mkdir()
    capture = b"# synthetic capture witness\n"
    (destination / "capture.py").write_bytes(capture)
    before = [{"query": f"synthetic-{i}", "recommendations": [], "note": "исходный"}
              for i in range(466)]
    after = copy.deepcopy(before)
    after[17]["note"] = "изменённый ответ"
    after[465]["extra"] = [True, None, {"unicode": "я"}]
    for label, bodies in (("before", before), ("after", after)):
        raw = PACK["encode"](bodies)
        compressed = PACK["compress"](raw)
        (source / f"{label}.responses.json.gz").write_bytes(compressed)
        manifest = {
            "tree": {"src/search/recommend.py": label, "unchanged": "same"},
            "fixed_tree": True, "responses": 466, "hash_seed": "0",
            "recommendation_clock": "2026-11-26", "revision": label,
            "capture_script_sha256": PACK["sha"](capture),
            "uncompressed_sha256": PACK["sha"](raw),
            "artifacts": {f"{label}.responses.json.gz": PACK["sha"](compressed)},
        }
        (source / f"{label}.manifest.json").write_text(json.dumps(manifest))
        metrics = {"quality": {"datasets": {"synthetic": {"splits": {"dev": {
            "systems": {"engine": {"aggregate": {"queries": 466}, "per_query": []}}
        }}}}}}
        (source / f"{label}.metrics.json").write_text(json.dumps(metrics))
        (source / f"{label}.md").write_text("Synthetic control, no measured quality claim.\n")
    return source, destination, before, after


def test_pins_compression_settings_and_header(monkeypatch):
    original = gzip.GzipFile
    calls = []

    def changed_defaults(*args, compresslevel=1, mtime=12345, **kwargs):
        calls.append((compresslevel, mtime, kwargs.get("filename")))
        return original(*args, compresslevel=compresslevel, mtime=mtime, **kwargs)

    monkeypatch.setattr(gzip, "GzipFile", changed_defaults)
    raw = PACK["encode"]({"новый": list(range(1000)), "repeat": "abc" * 10000})
    compressed = PACK["compress"](raw)
    assert calls == [(9, 0, "")]
    assert compressed[:10] == bytes.fromhex("1f8b08000000000002ff")
    assert gzip.decompress(compressed) == raw
    # Normalize only the independent reference's OS byte: Python 3.12's
    # gzip.compress mtime=0 fast path may use zlib's platform-specific byte.
    reference = gzip.compress(raw, compresslevel=9, mtime=0)
    assert compressed == reference[:9] + b"\xff" + reference[10:]
    assert compressed[10:] != gzip.compress(raw, compresslevel=1, mtime=0)[10:]


def test_pack_and_reconstruct_ignore_compress_defaults(tiny_pair, monkeypatch):
    source, destination, before, after = tiny_pair
    original = gzip.compress
    calls = []

    def changed_defaults(data, compresslevel=1, *, mtime=12345):
        calls.append((compresslevel, mtime))
        return original(data, compresslevel=compresslevel, mtime=mtime)

    monkeypatch.setattr(gzip, "compress", changed_defaults)
    PACK["pack"](source, destination)
    assert PACK["verify"](destination) == (before, after)
    assert calls == []  # GzipFile also preserves the header on Python 3.12.
    delta = json.loads(gzip.decompress((destination / "changed-responses.json.gz").read_bytes()))
    assert delta == {"17": after[17], "465": after[465]}


@pytest.mark.parametrize("name", ["before.responses.json.gz", "changed-responses.json.gz"])
def test_corrupt_retained_bytes_fail(tiny_pair, name):
    source, destination, _, _ = tiny_pair
    PACK["pack"](source, destination)
    path = destination / name
    path.write_bytes(path.read_bytes() + b"corrupt")
    with pytest.raises(AssertionError, match=name):
        PACK["verify"](destination)


@pytest.mark.parametrize("mutation", ["base", "changed", "missing", "redundant", "out-of-range"])
def test_rehashed_payloads_require_integrity_and_complete_delta(tiny_pair, mutation):
    source, destination, before, after = tiny_pair
    PACK["pack"](source, destination)
    name = "before.responses.json.gz" if mutation == "base" else "changed-responses.json.gz"
    path = destination / name
    body = json.loads(gzip.decompress(path.read_bytes()))
    if mutation == "base":
        body[0]["note"] = "tampered"
    elif mutation == "changed":
        body["17"]["note"] = "tampered"
    elif mutation == "missing":
        del body["465"]
    elif mutation == "redundant":
        body["0"] = before[0]
    else:
        body["466"] = after[465]
    path.write_bytes(PACK["compress"](PACK["encode"](body)))
    summary_path = destination / "comparison.json"
    summary = json.loads(summary_path.read_text())
    summary["retained_artifacts"][name] = PACK["sha"](path.read_bytes())
    summary_path.write_text(json.dumps(summary))
    with pytest.raises(AssertionError):
        PACK["verify"](destination)


def test_streaming_digests_equal_materialized_encoding_and_archive():
    # Several 64 KiB chunks, string tokens longer than one chunk, Unicode and
    # nesting: streamed digests must equal hashes of encode() and compress().
    long_text = "длинный ответ " * 6000
    body = [
        {"query": f"запрос-{i}", "note": long_text if i % 31 == 0 else "короткий",
         "nested": [{"value": i, "flag": i % 2 == 0, "missing": None}] * 3}
        for i in range(466)
    ]
    raw = PACK["encode"](body)
    assert len(raw) > 20 * 64 * 1024
    assert PACK["response_hashes"](body) == (PACK["sha"](raw), PACK["sha"](PACK["compress"](raw)))
    changed = copy.deepcopy(body)
    changed[465]["note"] = "изменённый"
    assert PACK["response_hashes"](changed)[0] != PACK["sha"](raw)


def test_original_complete_pair_retains_exact_historical_hashes(verified_review_pair):
    before, after = verified_review_pair()
    assert len(before) == len(after) == 466
    # Stream each complete body's canonical bytes into both digests instead of
    # materializing and recompressing 1.3 GB. Encoding is a pure function of the
    # objects, so a body whose members are the very same objects is digested once.
    digests = {}
    for body in (before, after):
        members = tuple(map(id, body))
        if members not in digests:
            digests[members] = PACK["response_hashes"](body)
        raw_hash, archive_hash = digests[members]
        assert raw_hash == (
            "d15303486c7c0363a7b37e5958988c57f816ab9a937854b14b45a3cc93c70f54"
        )
        assert archive_hash == (
            "c004c14ecbf3a7c6641f0323ff09998e80c9d8c7f7af7efa8386cc153d3ab6b1"
        )


@pytest.mark.parametrize("padding", [0, 1024 * 1024 + 17])
def test_exact_byte_cache_reuses_only_equal_complete_bytes(exact_byte_compressor, padding):
    calls = []

    def compress(raw):
        calls.append(raw)
        return PACK["compress"](raw)

    cached = exact_byte_compressor(compress)
    original = PACK["encode"]([{"aaa_padding": "x" * padding, "nested": {"value": "original"}}])
    equal = bytes(bytearray(original))
    assert equal is not original
    compressed = cached(original)
    assert cached(equal) == compressed
    assert calls == [original]
    # Same-length changed bytes must miss, irrespective of manifest/hash claims.
    corrupt = original.replace(b"original", b"tampered")
    assert len(corrupt) == len(original)
    changed = cached(corrupt)
    assert gzip.decompress(changed) == corrupt
    assert changed != compressed
    assert cached(original) == compressed
    assert calls == [original, corrupt, original]
    shorter = original[:-1]
    assert gzip.decompress(cached(shorter)) == shorter
    assert calls == [original, corrupt, original, shorter]


def test_snapshot_consumer_mutation_cannot_poison_original_hash(response_snapshot):
    before = [{"query": str(i), "nested": [{"note": "исходный"}]} for i in range(466)]
    after = copy.deepcopy(before)
    after[465]["nested"][0]["note"] = "изменённый"
    expected = [PACK["sha"](PACK["encode"](body)) for body in (before, after)]
    read = response_snapshot(before, after)
    # Mutate both the producer and every level of a consumer's reconstructed pair.
    before[0]["nested"][0]["note"] = "producer mutation"
    left, right = read()
    left[0]["nested"][0]["note"] = "consumer mutation"
    right[465]["nested"].append({"extra": True})
    left.pop()
    right.clear()
    fresh = read()
    assert len(fresh[0]) == len(fresh[1]) == 466
    assert [PACK["sha"](PACK["encode"](body)) for body in fresh] == expected
    assert fresh[0][0]["nested"][0]["note"] == "исходный"
    assert fresh[1][465]["nested"] == [{"note": "изменённый"}]
