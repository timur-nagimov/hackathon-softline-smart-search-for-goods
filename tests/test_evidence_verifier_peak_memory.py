"""Bounded key layouts preserve complete archive validation and normal dict semantics."""

import gzip
import json
import sys
import weakref

import pytest
import test_evidence_gzip_portability as portability
from test_evidence_verifier_work_reuse import pack_pair, rewrite_retained

synthetic_pair = portability.tiny_pair
PACK = portability.PACK


def reference(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


def test_cross_row_containers_and_cross_call_state_remain_independent(tmp_path):
    note = "новая строка 🧬 e\u0301 \u2028 \x00" * 9
    value = [{"note": note, "nested": [[note], {"key": note}]} for _ in range(8)]
    path = tmp_path / "rows.gz"
    path.write_bytes(gzip.compress(reference(value)))
    first = PACK["read_responses"](path, chunk_size=13)
    second = PACK["read_responses"](path, chunk_size=71)
    assert reference(first) == reference(second) == reference(value)
    assert first[0]["note"] is not second[0]["note"]

    def ids(item):
        if isinstance(item, (dict, list)):
            assert type(item) in (dict, list)
            yield id(item)
            for child in item.values() if isinstance(item, dict) else item:
                yield from ids(child)

    containers = list(ids(first)) + list(ids(second))
    assert len(set(containers)) == len(containers)
    first[0]["nested"][0].append("mutation")
    first[1]["nested"][1]["key"] = "replacement"
    assert first[2:] == value[2:]
    assert second == value


def test_unique_schemas_bound_pool_and_preserve_per_row_reuse(tmp_path, monkeypatch):
    pool_type = PACK["_ShapePool"]
    pools = []

    def limited_pool():
        pool = pool_type(max_bytes=8192, max_schemas=2)
        pools.append(pool)
        return pool

    read = PACK["read_responses"]
    monkeypatch.setitem(read.__globals__, "_ShapePool", limited_pool)
    values = [f"unique-{i}-🪷" * 10 for i in range(300)]
    value = [{"values": [s, s], f"schema-{i}": s} for i, s in enumerate(values)]
    path = tmp_path / "unique.gz"
    path.write_bytes(gzip.compress(reference(value)))
    rows = read(path)
    assert reference(rows) == reference(value)
    assert all(row["values"][0] is row["values"][1] for row in rows)
    assert len(pools) == 1
    assert 0 < len(pools[0].shapes) <= 2
    assert pools[0].bytes <= 8192
    huge = {"Ω" * 4096: []}
    assert pool_type(max_bytes=2048).compact(huge) is huge
    wide = {str(i): i for i in range(25)}
    assert pool_type().compact(wide) is wide


@pytest.mark.parametrize("damage", ["after-raw", "after-gzip", "body", "delta", "paths"])
def test_changed_arm_tampering_between_successive_calls_fails(synthetic_pair, damage):
    directory, before, after = pack_pair(synthetic_pair, changed=True)
    assert PACK["verify"](directory) == (before, after)
    if damage.startswith("after-"):
        name = "after.manifest.json"
        body = json.loads((directory / name).read_bytes())
        if damage == "after-raw":
            body["uncompressed_sha256"] = "0" * 64
        else:
            body["artifacts"]["after.responses.json.gz"] = "0" * 64
        rewrite_retained(directory, name, reference(body))
    elif damage in ("body", "delta"):
        name = "changed-responses.json.gz"
        body = json.loads(gzip.decompress((directory / name).read_bytes()))
        if damage == "body":
            body["17"]["note"] = "tampered novel 🦦"
        else:
            body["466"] = before[0]
        rewrite_retained(directory, name, PACK["compress"](reference(body)))
    else:
        path = directory / "comparison.json"
        body = json.loads(path.read_bytes())
        body["changed_queries"][0]["paths"] = ["/invented"]
        path.write_bytes(reference(body))
    with pytest.raises(AssertionError):
        PACK["verify"](directory)


def test_repeated_schemas_reduce_dict_storage_against_independent_decodes(tmp_path):
    # Independent stdlib decode; measure retained dictionaries, not timing/RSS.
    rows = [{f"field-{j}": f"unique-{i}-{j}-🧭" for j in range(16)} for i in range(300)]
    raw = reference(rows)
    path = tmp_path / "retained.gz"
    path.write_bytes(gzip.compress(raw))
    observed = PACK["read_responses"](path)
    independent = [json.loads(reference(row)) for row in rows]
    assert PACK["encode"](observed) == reference(independent) == raw
    assert all(type(row) is dict for row in observed)
    assert sum(sys.getsizeof(row) for row in observed) < sum(
        sys.getsizeof(row) for row in independent
    )


def test_all_dict_mutations_preserve_siblings_and_later_calls(tmp_path):
    record = {"__class__": [], "__dict__": {}, "\x00🦦": [-0.0], "я": {"k": [True]}}
    rows = [record] * 12
    path = tmp_path / "mutations.gz"
    path.write_bytes(gzip.compress(reference(rows)))
    first = PACK["read_responses"](path)
    first[0]["new"] = 17
    del first[1]["__class__"]
    first[2].update({"я": ["changed"], "added": {}})
    first[3].clear()
    first[4]["я"]["k"].append(False)
    first[5].pop("__dict__")
    first[6].popitem()
    first[7].setdefault("added", []).append("added")
    copied = first[8].copy()
    copied.clear()
    assert first[8:] == rows[8:]
    assert PACK["read_responses"](path) == rows


def test_default_schema_cap_fallback_and_read_local_pool_lifetime(tmp_path, monkeypatch):
    pool_type = PACK["_ShapePool"]
    references, bounds = [], []
    compact = pool_type.compact

    def observe(pool, value):
        result = compact(pool, value)
        bounds.append((len(pool.shapes), pool.bytes))
        return result

    def factory():
        pool = pool_type()
        references.append(weakref.ref(pool))
        return pool

    monkeypatch.setattr(pool_type, "compact", observe)
    read = PACK["read_responses"]
    monkeypatch.setitem(read.__globals__, "_ShapePool", factory)
    value = [{f"schema-{i}-{j}": [j] for j in range(1 + i % 35)} for i in range(300)]
    path = tmp_path / "schemas.gz"
    path.write_bytes(gzip.compress(reference(value)))
    assert read(path) == read(path) == value
    assert len(references) == 2 and all(ref() is None for ref in references)
    assert max(count for count, _ in bounds) == 128
    assert max(size for _, size in bounds) <= 1024 * 1024
    path.write_bytes(gzip.compress(b'[{"bad":]'))
    with pytest.raises(ValueError):
        read(path)
    assert all(ref() is None for ref in references)


@pytest.mark.parametrize("document", [
    b'[null, true, false, 1, 1.0, -0.0, "text", [{"a":1,"a":2}], {}]',
    '[{"__dict__":{},"__class__":[],"я🙂":["e\\u0301","\\u0000"]}]'.encode(),
    b'["\\ud800"]',
])
def test_scalar_list_roots_duplicate_keys_and_surrogates_match_stdlib(tmp_path, document):
    path = tmp_path / "mixed.gz"
    path.write_bytes(gzip.compress(document))
    observed = PACK["read_responses"](path, chunk_size=1)
    expected = json.loads(document)
    assert json.dumps(observed, ensure_ascii=True) == json.dumps(expected, ensure_ascii=True)
    try:
        raw = reference(expected)
    except UnicodeError as error:
        with pytest.raises(type(error)):
            PACK["encode"](observed)
    else:
        assert type(PACK["encode"](observed)) is bytes
        assert PACK["encode"](observed) == raw
