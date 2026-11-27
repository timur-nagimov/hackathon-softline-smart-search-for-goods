"""Invocation-local immutable reuse must preserve complete archive validation."""

import gzip
import json

import pytest
import test_evidence_gzip_portability as portability
from test_evidence_verifier_work_reuse import pack_pair, rewrite_retained

synthetic_pair = portability.tiny_pair
PACK = portability.PACK


def reference(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


def test_cross_row_strings_share_without_mutable_aliases_or_cross_call_state(tmp_path):
    note = "новая строка 🧬 e\u0301 \u2028 \x00" * 9
    value = [{"note": note, "nested": [[note], {"key": note}]} for _ in range(8)]
    path = tmp_path / "rows.gz"
    path.write_bytes(gzip.compress(reference(value)))
    first = PACK["read_responses"](path, chunk_size=13)
    second = PACK["read_responses"](path, chunk_size=71)
    assert reference(first) == reference(second) == reference(value)
    assert first[0]["note"] is first[7]["note"]
    assert first[0]["note"] is not second[0]["note"]

    def ids(item):
        if isinstance(item, (dict, list)):
            yield id(item)
            for child in item.values() if isinstance(item, dict) else item:
                yield from ids(child)

    containers = list(ids(first)) + list(ids(second))
    assert len(set(containers)) == len(containers)
    first[0]["nested"][0].append("mutation")
    first[1]["nested"][1]["key"] = "replacement"
    assert first[2:] == value[2:]
    assert second == value


def test_unique_values_bound_pool_and_preserve_per_row_reuse(tmp_path, monkeypatch):
    pool_type = PACK["_StringPool"]
    pools = []

    def limited_pool():
        pool = pool_type(max_bytes=2048, max_entries=7)
        pools.append(pool)
        return pool

    read = PACK["read_responses"]
    monkeypatch.setitem(read.__globals__, "_StringPool", limited_pool)
    values = [f"unique-{i}-🪷" * 10 for i in range(300)]
    value = [{"values": [s, s], "huge": "Ω" * 4096} for s in values]
    path = tmp_path / "unique.gz"
    path.write_bytes(gzip.compress(reference(value)))
    rows = read(path)
    assert reference(rows) == reference(value)
    assert all(row["values"][0] is row["values"][1] for row in rows)
    assert len(pools) == 1
    assert 0 < len(pools[0].strings) <= 7
    assert pools[0].bytes <= 2048
    assert "Ω" * 4096 not in pools[0].strings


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


def test_repeated_rows_reduce_retained_strings_against_independent_decodes(tmp_path):
    # Synthetic control measures object identities, not timing or allocator RSS.
    values = [f"shared-novel-{i}-🧭" * 12 for i in range(100)]
    rows = [{"values": values, "index": i} for i in range(9)]
    raw = reference(rows)
    path = tmp_path / "retained.gz"
    path.write_bytes(gzip.compress(raw))
    observed = PACK["read_responses"](path)
    independent = [json.loads(reference(row)) for row in rows]
    assert PACK["encode"](observed) == reference(independent) == raw
    assert len({id(v) for row in observed for v in row["values"]}) == len(values)
    assert len({id(v) for row in independent for v in row["values"]}) == 9 * len(values)
