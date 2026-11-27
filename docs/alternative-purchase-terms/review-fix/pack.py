"""Pack a lossless complete base and complete changed HTTP responses; verify both."""

import argparse
import gzip
import hashlib
import io
import json
import re
import shutil
import sys
from pathlib import Path


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical_chunks(value):
    """Yield the historical JSON encoding as bounded UTF-8 chunks."""
    encoder = json.JSONEncoder(ensure_ascii=False, sort_keys=True, allow_nan=False)
    batch = []
    characters = 0
    chunk_size = 64 * 1024
    for fragment in encoder.iterencode(value):
        if batch and characters + len(fragment) > chunk_size:
            yield "".join(batch).encode()
            batch.clear()
            characters = 0
        # A long string token can itself span several UTF-8 writes.
        if len(fragment) > chunk_size:
            for offset in range(0, len(fragment), chunk_size):
                yield fragment[offset:offset + chunk_size].encode()
        else:
            batch.append(fragment)
            characters += len(fragment)
    if batch:
        yield "".join(batch).encode()


def encode(value):
    output = io.BytesIO()
    for chunk in canonical_chunks(value):
        output.write(chunk)
    return output.getvalue()


def _gzip_writer(destination):
    """Match historical level-9 archives, including their portable OS=255 header."""
    # gzip.compress defaults changed in 3.15; its 3.12 mtime=0 fast path also
    # delegates the OS header byte to zlib. GzipFile pins that byte to 255.
    return gzip.GzipFile(filename="", mode="wb", fileobj=destination, compresslevel=9, mtime=0)


def compress(raw):
    buffer = io.BytesIO()
    with _gzip_writer(buffer) as out:
        out.write(raw)
    return buffer.getvalue()


def changed_paths(left, right, path=""):
    if left == right:
        return []
    if type(left) is not type(right):
        return [path]
    if isinstance(left, dict):
        return [
            change
            for key in sorted(left.keys() | right.keys())
            for change in (
                [path + "/" + key] if key not in left or key not in right
                else changed_paths(left[key], right[key], path + "/" + key)
            )
        ]
    if isinstance(left, list) and len(left) == len(right):
        return [
            change for index, (a, b) in enumerate(zip(left, right, strict=True))
            for change in changed_paths(a, b, path + "/" + str(index))
        ]
    return [path]


class _DigestWriter:
    def __init__(self):
        self.digest = hashlib.sha256()

    def write(self, data):
        self.digest.update(data)
        return len(data)


def response_hashes(responses):
    raw = hashlib.sha256()
    archive = _DigestWriter()
    with _gzip_writer(archive) as out:
        for chunk in canonical_chunks(responses):
            raw.update(chunk)
            out.write(chunk)
    # Closing the stream writes the gzip trailer into the archive digest.
    return raw.hexdigest(), archive.digest.hexdigest()


_JSON_SPACE = " \t\r\n"
# Skip an escaped character together with its backslash. A lone backslash can
# occur at the end of a chunk, with the escaped character in the next one.
_JSON_MARKS = re.compile(r'\\.|["\\{}\[\],]', re.DOTALL)


def read_responses(path, chunk_size=256 * 1024):
    """Read one gzip JSON array, materializing one element's source text at a time."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    with gzip.open(path, "rb") as raw:
        encoding = json.detect_encoding(raw.read(4))
        raw.seek(0)
        with io.TextIOWrapper(raw, encoding=encoding, errors="surrogatepass", newline="") as stream:
            chunks = iter(lambda: stream.read(chunk_size), "")
            for chunk in chunks:
                first = chunk.lstrip(_JSON_SPACE)
                if first.startswith("["):
                    return _read_array(first[1:], chunks)
                if first:
                    break
            raise ValueError("expected an array of responses")


class _ShapePool:
    """Own at most a bounded set of key layouts during one array read."""

    def __init__(self, max_schemas=128, max_keys=24, max_bytes=1024 * 1024):
        self.shapes = {}
        self.bytes = 0
        self.max_schemas = max_schemas
        self.max_keys = max_keys
        self.max_bytes = max_bytes

    def compact(self, container):
        if not container or len(container) > self.max_keys:
            return container
        keys = tuple(container)
        shape = self.shapes.get(keys)
        if shape is None:
            if len(self.shapes) >= self.max_schemas:
                return container
            # Charge existing key references conservatively as complete Unicode
            # objects, plus tuple and class/metadata allowance. Entry/key limits
            # bound metadata even when an input has mostly novel schemas.
            cost = sys.getsizeof(keys) + sum(sys.getsizeof(k) for k in keys) + 4096
            if self.bytes + cost > self.max_bytes:
                return container
            shape = self.shapes[keys] = type("ResponseFields", (), {})
            self.bytes += cost
        # This is an ordinary dict with its own values, not a proxy/subclass.
        compact = shape().__dict__
        for key, value in container.items():
            compact[key] = value
        return compact


def _decode_response(element, shapes):
    # Catalogue attributes recur across many variants in the same response.
    strings = {}

    def share_strings(container):
        pending = [container]
        while pending:
            current = pending.pop()
            entries = current.items() if isinstance(current, dict) else enumerate(current)
            for key, value in entries:
                if isinstance(value, str):
                    current[key] = strings.setdefault(value, value)
                elif isinstance(value, list):
                    pending.append(value)
                # The JSON decoder already called this hook for each nested dict.
        return shapes.compact(container) if isinstance(container, dict) else container

    response = json.loads(element, object_hook=share_strings)
    if isinstance(response, list):
        share_strings(response)
    return response


def _read_array(chunk, chunks):
    shapes = _ShapePool()
    responses, parts = [], []
    depth = 0
    in_string = escaped = False
    while True:
        start = 0
        marks = _JSON_MARKS.finditer(chunk, int(escaped))
        escaped = False
        for mark in marks:
            token = mark[0]
            if token == '"':
                in_string = not in_string
            elif in_string:
                escaped = token == "\\"
            elif token in ("[", "{"):
                depth += 1
            elif token == "}" or (token == "]" and depth):
                if not depth:
                    raise ValueError("unexpected closing brace in response array")
                depth -= 1
            elif not depth and token in (",", "]"):
                parts.append(chunk[start:mark.start()])
                element = "".join(parts)
                # Only the empty array may end without an element.
                if responses or token == "," or element.strip(_JSON_SPACE):
                    responses.append(_decode_response(element, shapes))
                parts.clear()
                del element
                start = mark.end()
                if token == "]":
                    if (chunk[start:].strip(_JSON_SPACE)
                            or any(s.strip(_JSON_SPACE) for s in chunks)):
                        raise ValueError("unexpected data after response array")
                    return responses
        parts.append(chunk[start:])
        chunk = next(chunks, "")
        if not chunk:
            raise ValueError("unterminated response array")


def verify(directory):
    directory = Path(directory)
    summary = json.loads((directory / "comparison.json").read_text())
    for name, expected in summary["retained_artifacts"].items():
        assert sha((directory / name).read_bytes()) == expected, name
    assert sha((directory / "capture.py").read_bytes()) == summary["capture_script_sha256"]
    manifests = [json.loads((directory / (label + ".manifest.json")).read_text())
                 for label in ("before", "after")]
    assert all(m["fixed_tree"] and m["responses"] == 466 for m in manifests)
    assert manifests[0]["tree"].keys() == manifests[1]["tree"].keys()
    assert [p for p, h in manifests[0]["tree"].items()
            if h != manifests[1]["tree"][p]] == ["src/search/recommend.py"]
    assert all(m["hash_seed"] == "0" for m in manifests)
    assert manifests[0]["recommendation_clock"] == manifests[1]["recommendation_clock"]
    metrics = [json.loads((directory / (label + ".metrics.json")).read_text())
               for label in ("before", "after")]
    for name, dataset in metrics[0]["quality"]["datasets"].items():
        if "dev" in dataset["splits"]:
            left = dataset["splits"]["dev"]["systems"]["engine"]
            right = metrics[1]["quality"]["datasets"][name]["splits"]["dev"]["systems"]["engine"]
            assert left == right
            assert summary["official_metrics"][name] == {
                "before": left["aggregate"], "after": right["aggregate"],
                "entire_engine_metric_object_equal": True,
            }
    before = read_responses(directory / "before.responses.json.gz")
    delta = json.loads(gzip.decompress((directory / "changed-responses.json.gz").read_bytes()))
    after = [delta.get(str(i), response) for i, response in enumerate(before)]
    assert len(before) == len(after) == summary["queries"] == 466
    before_hashes = response_hashes(before)
    # An empty delta reconstructs the same responses in the same order.
    after_hashes = response_hashes(after) if delta else before_hashes
    for label, manifest, (raw_hash, archive_hash) in zip(
        ("before", "after"), manifests, (before_hashes, after_hashes), strict=True,
    ):
        assert raw_hash == manifest["uncompressed_sha256"], label
        assert archive_hash == manifest["artifacts"][label + ".responses.json.gz"], label
    changes = [
        {"query": a["query"], "paths": changed_paths(a, b)}
        for a, b in zip(before, after, strict=True) if a != b
    ]
    assert changes == summary["changed_queries"]
    assert set(delta) == {
        str(i) for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b
    }
    return before, after


def pack(source, destination):
    destination.mkdir(parents=True, exist_ok=True)
    manifests = [json.loads((source / (label + ".manifest.json")).read_text())
                 for label in ("before", "after")]
    assert manifests[0]["tree"].keys() == manifests[1]["tree"].keys()
    changed_tree = [p for p, h in manifests[0]["tree"].items()
                    if h != manifests[1]["tree"][p]]
    assert changed_tree == ["src/search/recommend.py"], changed_tree
    assert all(m["fixed_tree"] and m["responses"] == 466 for m in manifests)
    assert manifests[0]["capture_script_sha256"] == manifests[1]["capture_script_sha256"]
    assert manifests[0]["hash_seed"] == manifests[1]["hash_seed"] == "0"
    assert manifests[0]["recommendation_clock"] == manifests[1]["recommendation_clock"]
    responses, metrics = [], []
    for label, manifest in zip(("before", "after"), manifests, strict=True):
        for name, expected in manifest["artifacts"].items():
            assert sha((source / name).read_bytes()) == expected, name
        responses.append(json.loads(gzip.decompress(
            (source / (label + ".responses.json.gz")).read_bytes()
        )))
        metrics.append(json.loads((source / (label + ".metrics.json")).read_text()))
        for suffix in (".metrics.json", ".manifest.json", ".md"):
            shutil.copyfile(source / (label + suffix), destination / (label + suffix))
    official = {}
    for name, dataset in metrics[0]["quality"]["datasets"].items():
        if "dev" in dataset["splits"]:
            left = dataset["splits"]["dev"]["systems"]["engine"]
            right = metrics[1]["quality"]["datasets"][name]["splits"]["dev"]["systems"]["engine"]
            assert left == right, name
            official[name] = {"before": left["aggregate"], "after": right["aggregate"],
                              "entire_engine_metric_object_equal": True}
    changed, sku_changes, delta = [], [], {}
    for index, (left, right) in enumerate(zip(*responses, strict=True)):
        assert left["query"] == right["query"]
        if left != right:
            delta[str(index)] = right
            changed.append({"query": left["query"], "paths": changed_paths(left, right)})
        for card in right["recommendations"]:
            variant = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
            assert (card["price"], card["url"]) == (variant["price"], variant["url"])
            observations = card["provenance"].get("catalog_observations")
            if observations:
                assert observations["target"]["sku"] == card["selected_sku"]
                assert observations["target"]["url"] == card["url"]
        for a, b in zip(left["recommendations"], right["recommendations"], strict=True):
            assert a["product_key"] == b["product_key"]
            if a["selected_sku"] != b["selected_sku"]:
                sku_changes.append({"query": left["query"], "product_key": a["product_key"],
                                    "before": a["selected_sku"], "after": b["selected_sku"]})
    shutil.copyfile(source / "before.responses.json.gz", destination / "before.responses.json.gz")
    (destination / "changed-responses.json.gz").write_bytes(compress(encode(delta)))
    names = [label + suffix for label in ("before", "after")
             for suffix in (".metrics.json", ".manifest.json", ".md")]
    names += ["before.responses.json.gz", "changed-responses.json.gz"]
    summary = {
        "queries": 466, "fixed_tree_during_each_run": True,
        "scope": "Review correction on reviewed main; original raw/layout interpreter reuse",
        "revisions": [m["revision"] for m in manifests], "changed_tree_paths": changed_tree,
        "hash_seed": "0", "capture_script_sha256": manifests[0]["capture_script_sha256"],
        "changed_complete_responses": len(changed), "changed_queries": changed,
        "selected_sku_changes": sku_changes, "official_metrics": official,
        "retained_artifacts": {name: sha((destination / name).read_bytes()) for name in names},
        "retained_artifact_bytes": sum((destination / name).stat().st_size for name in names),
    }
    assert summary["retained_artifact_bytes"] <= 50 * 1024 * 1024
    (destination / "comparison.json").write_text(
        json.dumps(summary, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    )
    verify(destination)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--source", type=Path, default=Path("data/review-pair"))
    parser.add_argument("--destination", type=Path,
                        default=Path("docs/alternative-purchase-terms/review-fix"))
    options = parser.parse_args()
    if options.verify:
        verify(options.destination)
        print("Verified both complete 466-response artifacts and expected SHA-256 values")
    else:
        pack(options.source, options.destination)
