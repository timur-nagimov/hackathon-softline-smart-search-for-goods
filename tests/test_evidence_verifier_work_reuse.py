"""Count full-response work on small synthetic archives with the public verifier."""

import gzip
import hashlib
import json
import shutil
import subprocess
import sys
from collections import Counter
from textwrap import dedent

import pytest
import test_evidence_gzip_portability as portability

# Reuse the portable synthetic 466-query fixture, including its distinct after records.
synthetic_pair = portability.tiny_pair


def reference_encoding(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


def pack_pair(pair, *, changed):
    source, directory, before, after = pair
    if not changed:
        shutil.copyfile(source / "before.responses.json.gz", source / "after.responses.json.gz")
        manifest_path = source / "after.manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        left = json.loads((source / "before.manifest.json").read_bytes())
        manifest["uncompressed_sha256"] = left["uncompressed_sha256"]
        manifest["artifacts"]["after.responses.json.gz"] = left["artifacts"][
            "before.responses.json.gz"
        ]
        manifest_path.write_text(json.dumps(manifest))
        after = before
    portability.PACK["pack"](source, directory)
    return directory, before, after


@pytest.mark.parametrize("changed", [False, True], ids=["empty-delta", "changed-response"])
def test_complete_arm_encoding_and_compression_are_paid_once_per_distinct_arm(
    synthetic_pair, changed, monkeypatch,
):
    directory, before, after = pack_pair(synthetic_pair, changed=changed)
    raw_arms = {reference_encoding(arm) for arm in (before, after)}
    assert len(raw_arms) == (2 if changed else 1)
    expected = Counter({hashlib.sha256(raw).hexdigest(): 1 for raw in raw_arms})
    encodes, compressions = Counter(), Counter()
    verify = portability.PACK["verify"]
    original_encode, write = portability.PACK["encode"], gzip.GzipFile.write

    def count_encoding(value):
        result = original_encode(value)
        if isinstance(value, list) and len(value) == 466:
            encodes[hashlib.sha256(result).hexdigest()] += 1
        return result

    def count_compression(stream, data):
        if bytes(data) in raw_arms:
            compressions[hashlib.sha256(data).hexdigest()] += 1
        return write(stream, data)

    monkeypatch.setitem(verify.__globals__, "encode", count_encoding)
    monkeypatch.setattr(gzip.GzipFile, "write", count_compression)
    assert verify(directory) == (before, after)
    assert encodes == expected
    assert compressions == expected


def rewrite_retained(directory, name, data):
    (directory / name).write_bytes(data)
    summary_file = directory / "comparison.json"
    summary = json.loads(summary_file.read_bytes())
    summary["retained_artifacts"][name] = hashlib.sha256(data).hexdigest()
    summary_file.write_text(json.dumps(summary))


@pytest.mark.parametrize("arm", ["before", "after"])
@pytest.mark.parametrize("digest", ["uncompressed", "compressed"])
def test_every_manifest_digest_is_checked_again_on_empty_delta(synthetic_pair, arm, digest):
    directory, before, after = pack_pair(synthetic_pair, changed=False)
    verify = portability.PACK["verify"]
    assert verify(directory) == (before, after)
    name = f"{arm}.manifest.json"
    manifest = json.loads((directory / name).read_bytes())
    if digest == "uncompressed":
        manifest["uncompressed_sha256"] = "0" * 64
    else:
        manifest["artifacts"][f"{arm}.responses.json.gz"] = "0" * 64
    rewrite_retained(directory, name, json.dumps(manifest).encode())
    # The updated inventory accepts the manifest bytes. Its wrong historical arm SHA
    # must still fail, including immediately after a successful run in this process.
    with pytest.raises(AssertionError):
        verify(directory)


@pytest.mark.parametrize("value", [
    None, True, "", [], {}, (),
    [-0.0, 1e-250, 1.7976931348623157e308, 2**100],
    {"я": "🙂", "a": ["e\u0301", "中", "\x00\n\t\"\\", {"z": 2, "a": None}]},
    {101: ("a", False), -3: []},
    [None, {"query": "λ" * 8192 + "🚀"}] * 6,
])
def test_encode_matches_historical_json_bytes(value):
    observed = portability.PACK["encode"](value)
    assert type(observed) is bytes
    assert observed == reference_encoding(value)


@pytest.mark.parametrize("value", [
    float("nan"), [float("inf")], {"x": -float("inf")},
    {3: "int", "4": "str"}, {(1, 2): None}, [b"x"], {"x": object()}, ["\ud800"],
])
def test_encode_preserves_json_errors(value):
    with pytest.raises((ValueError, TypeError, UnicodeError)) as expected:
        reference_encoding(value)
    with pytest.raises(type(expected.value)):
        portability.PACK["encode"](value)


def test_encode_rejects_circular_references():
    value = []
    value.append(value)
    with pytest.raises(ValueError, match="Circular reference"):
        portability.PACK["encode"](value)


def test_encode_avoids_whole_array_wide_unicode_allocation():
    # Isolate allocator tracing from pytest plugins and the rest of the suite.
    # A single non-BMP character forces a whole intermediate Unicode string to
    # store four bytes per character in CPython; the returned UTF-8 is mostly ASCII.
    probe = dedent("""
        import hashlib, json, runpy, sys, tracemalloc
        candidate = runpy.run_path(sys.argv[1])["encode"]
        records = [{"s": "🙂"}] + [{"s": "a" * 8192}] * 512
        def measure(encoder):
            tracemalloc.start()
            raw = encoder(records)
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            return len(raw), hashlib.sha256(raw).hexdigest(), peak
        def original(value):
            return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
        print(json.dumps([measure(original), measure(candidate)]))
    """)
    result = subprocess.check_output(
        [sys.executable, "-I", "-S", "-c", probe, str(portability.DIRECTORY / "pack.py")],
        text=True,
    )
    original, candidate = json.loads(result)
    assert candidate[:2] == original[:2]
    # The reference's full Unicode string alone exceeds this bound. Leave room
    # below it for output growth, the current batch and interpreter overhead.
    assert candidate[2] < 4 * candidate[0] < original[2]


def test_new_ignored_delta_index_cannot_reuse_previously_valid_work(synthetic_pair):
    directory, before, after = pack_pair(synthetic_pair, changed=False)
    verify = portability.PACK["verify"]
    assert verify(directory) == (before, after)
    # The response list would reconstruct unchanged, yet this delta is not empty or valid.
    delta = {"466": {"query": "unobserved", "recommendations": []}}
    packed = gzip.compress(json.dumps(delta).encode())
    rewrite_retained(directory, "changed-responses.json.gz", packed)
    with pytest.raises(AssertionError):
        verify(directory)
