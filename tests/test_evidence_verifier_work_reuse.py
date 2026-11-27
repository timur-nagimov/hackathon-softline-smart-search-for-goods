"""Count full-response work on small synthetic archives with the public verifier."""

import gzip
import hashlib
import io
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
    encodes = Counter()
    gzip_inputs = {}
    verify = portability.PACK["verify"]
    original_chunks, write = portability.PACK["canonical_chunks"], gzip.GzipFile.write

    def count_encoding(value):
        if not isinstance(value, list) or len(value) != 466:
            yield from original_chunks(value)
            return
        raw = bytearray()
        for chunk in original_chunks(value):
            raw.extend(chunk)
            yield chunk
        encodes[hashlib.sha256(raw).hexdigest()] += 1

    def count_compression(stream, data):
        # Keep one complete input per gzip writer, irrespective of chunk boundaries.
        gzip_inputs.setdefault(stream, bytearray()).extend(data)
        return write(stream, data)

    monkeypatch.setitem(verify.__globals__, "canonical_chunks", count_encoding)
    monkeypatch.setattr(gzip.GzipFile, "write", count_compression)
    assert verify(directory) == (before, after)
    assert encodes == expected
    compressions = Counter(hashlib.sha256(raw).hexdigest() for raw in gzip_inputs.values())
    assert compressions == expected


def test_response_hashes_stream_multiple_canonical_chunks_without_materializing(monkeypatch):
    responses = [{"query": "оптика🙂", "scores": [1, -0.0], "note": "ab🚀" * 2048}] * 144
    raw = reference_encoding(responses)
    archive = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=archive, compresslevel=9, mtime=0) as writer:
        writer.write(raw)
    expected = hashlib.sha256(raw).hexdigest(), hashlib.sha256(archive.getvalue()).hexdigest()

    def forbid_materializing(*args, **kwargs):
        pytest.fail("response_hashes called a materializing encode/compress helper")

    sizes = []
    write = gzip.GzipFile.write

    def observe_write(stream, data):
        sizes.append(len(data))
        return write(stream, data)

    calculate = portability.PACK["response_hashes"]
    monkeypatch.setitem(calculate.__globals__, "encode", forbid_materializing)
    monkeypatch.setitem(calculate.__globals__, "compress", forbid_materializing)
    monkeypatch.setattr(gzip.GzipFile, "write", observe_write)
    assert calculate(responses) == expected
    assert sum(sizes) == len(raw)
    assert 0 < max(sizes) < len(raw)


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


@pytest.mark.parametrize("chunk_size", [1, 2, 7, 64])
@pytest.mark.parametrize("encoding", [
    "utf-8", "utf-8-sig", "utf-16", "utf-16-be", "utf-32", "utf-32-be",
])
def test_read_responses_matches_json_across_chunk_and_member_boundaries(
    tmp_path, chunk_size, encoding,
):
    text = (
        " \n[12345678901234567890, -0.0, 0.125e+12, -4E-19, true, false, null, "
        + json.dumps('кириллица 🙂 ",] [} \\ \n\t', ensure_ascii=False)
        + ', {"repeated": 1, "repeated": 2, "nested": [{"key": []}, {}]}, '
        + '"\\u005d", NaN, Infinity, -Infinity]\r\n'
    )
    raw = text.encode(encoding)
    # Each gzip member has independent framing. Text tokens, UTF code units and
    # even a BOM can cross a member boundary in the decompressed byte stream.
    path = tmp_path / "members.gz"
    members = [gzip.compress(raw[:1])]
    members.extend(gzip.compress(raw[i:i + 11]) for i in range(1, len(raw), 11))
    path.write_bytes(b"".join(members))
    observed = portability.PACK["read_responses"](path, chunk_size=chunk_size)
    expected = json.loads(raw)
    assert type(observed) is list
    # Re-serialization preserves -0.0, int/float and NaN; simple list equality
    # alone cannot distinguish all of these values.
    assert json.dumps(observed, ensure_ascii=False) == json.dumps(expected, ensure_ascii=False)


def test_read_responses_accepts_empty_array_with_json_whitespace(tmp_path):
    path = tmp_path / "empty.gz"
    path.write_bytes(gzip.compress(b"\t\n[\r ]\n"))
    assert portability.PACK["read_responses"](path, chunk_size=1) == []


def test_equal_response_values_have_independent_containers_within_and_across_reads(tmp_path):
    types = ["цена🙂", "цена🙂", None, True, 1, 1.0, -0.0, "1"]
    offer = {"values": types, "доступность": []}
    row = {"offers": [offer, offer], "same": types}
    raw = reference_encoding([row, row, [types, types]])
    path = tmp_path / "duplicates.gz"
    path.write_bytes(gzip.compress(raw))
    read = portability.PACK["read_responses"]
    first = read(path, chunk_size=7)
    second = read(path, chunk_size=32)
    assert reference_encoding(first) == reference_encoding(second) == raw

    def container_ids(value):
        if isinstance(value, (dict, list)):
            yield id(value)
            for item in value.values() if isinstance(value, dict) else value:
                yield from container_ids(item)

    # Every container in a fresh JSON decode is individually mutable. Repeated
    # immutable strings are allowed to share identities.
    ids = list(container_ids(first)) + list(container_ids(second))
    assert len(ids) == len(set(ids))
    first[0]["offers"][0]["values"].append("new")
    first[0]["offers"][0]["доступность"].append(False)
    assert first[0]["offers"][1] == offer
    assert first[1] == row
    assert reference_encoding(second) == raw


@pytest.mark.parametrize("chunk_size", [-1, 0])
def test_read_responses_rejects_unbounded_or_zero_chunk_sizes(tmp_path, chunk_size):
    path = tmp_path / "invalid-size.gz"
    path.write_bytes(gzip.compress(b"[]"))
    with pytest.raises(ValueError):
        portability.PACK["read_responses"](path, chunk_size=chunk_size)


@pytest.mark.parametrize("document", [
    b"", b"123", b"null", b'{"key":1}', b'"string"',
    b"[] true", b"[] []", b"[true false]", b"[1,]", b"[,1]", b"[0,,1]",
    b"[01]", b"[1e+]", b'["unclosed]', b'[{"x":[1,2}]', b'["\\u123Z"]',
    "[1]\u00a0".encode(), b'["\xff"]',
])
def test_read_responses_rejects_incomplete_or_non_array_documents(tmp_path, document):
    path = tmp_path / "invalid.gz"
    path.write_bytes(gzip.compress(document))
    with pytest.raises(ValueError):
        portability.PACK["read_responses"](path, chunk_size=2)


@pytest.mark.parametrize("damage", ["truncated", "bad-crc"])
def test_read_responses_checks_final_gzip_member_after_json_ends(tmp_path, damage):
    # Even when the complete JSON array was in the first member, the second
    # must be consumed through its trailer to verify the stored original.
    trailing = bytearray(gzip.compress(b"\n"))
    if damage == "truncated":
        del trailing[-3:]
    else:
        trailing[-8] ^= 1
    path = tmp_path / "damaged.gz"
    path.write_bytes(gzip.compress(b'[{"query":"ok"}]') + trailing)
    with pytest.raises((gzip.BadGzipFile, EOFError)):
        portability.PACK["read_responses"](path, chunk_size=1)


def test_read_responses_uses_bounded_decompressed_reads(tmp_path, monkeypatch):
    value = [{"query": "x" * 4096}] * 32
    raw = reference_encoding(value)
    path = tmp_path / "bounded.gz"
    path.write_bytes(gzip.compress(raw))
    sizes = []

    def observe(original):
        def bounded_read(stream, size=-1):
            assert 0 <= size < len(raw), "read requested the entire decompressed document"
            sizes.append(size)
            return original(stream, size)
        return bounded_read

    for name in ("read", "read1"):
        monkeypatch.setattr(gzip.GzipFile, name, observe(getattr(gzip.GzipFile, name)))
    assert portability.PACK["read_responses"](path, chunk_size=1024) == value
    assert sizes


def test_verify_streams_the_retained_base_archive(synthetic_pair, monkeypatch):
    directory, before, after = pack_pair(synthetic_pair, changed=True)
    base = (directory / "before.responses.json.gz").read_bytes()
    original = gzip.decompress

    def refuse_whole_base(data):
        assert data != base, "verify materialized the complete source JSON byte string"
        return original(data)

    monkeypatch.setattr(gzip, "decompress", refuse_whole_base)
    assert portability.PACK["verify"](directory) == (before, after)
