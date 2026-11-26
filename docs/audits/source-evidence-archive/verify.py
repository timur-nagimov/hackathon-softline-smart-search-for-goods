"""Verify the historical source archive offline, without extracting any members."""

import argparse
import hashlib
import io
import json
import stat
import sys
import zipfile
import zlib
from collections import Counter
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
MANIFEST_SHA256 = "26b0b2cb2d75f38f6804d7630e000a61c17c500e9c815342f17050b36e47861f"
MAX_BYTES = 20 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe_name(name):
    path = PurePosixPath(name)
    return (
        bool(name)
        and not path.is_absolute()
        and not ({".", "..", ""} & set(name.split("/")))
        and "\\" not in name
        and ":" not in name
        and "\x00" not in name
    )


def verify(archive, manifest, inventory):
    manifest_bytes = Path(manifest).read_bytes()
    require(digest(manifest_bytes) == MANIFEST_SHA256, "original manifest SHA-256 mismatch")
    original = json.loads(manifest_bytes)
    sources = original["sources"]
    conclusions = Counter(row["verdict"] for row in original["records"])
    require(len(sources) == 18, "expected exactly 18 sources")
    require(conclusions == {"supported": 10, "partial": 7}, "historical verdict mismatch")
    expected = {source["capture"]: source for source in sources.values()}
    require(len(expected) == 18 and all(map(safe_name, expected)), "unsafe original paths")

    index = json.loads(Path(inventory).read_bytes())
    require(index["manifest_sha256"] == MANIFEST_SHA256, "inventory manifest binding mismatch")
    require(index["conclusions"] == dict(conclusions), "inventory conclusions mismatch")
    entries = index["sources"]
    require(set(entries) == set(sources), "inventory source set mismatch")
    for ref, source in sources.items():
        require(entries[ref]["observation"] == source, f"inventory source binding mismatch: {ref}")
        require(
            type(entries[ref]["bytes"]) is int and 0 < entries[ref]["bytes"] <= MAX_BYTES,
            f"invalid body size: {ref}",
        )

    with Path(archive).open("rb") as stream:
        archive_bytes = stream.read(MAX_BYTES + 1)
    require(len(archive_bytes) <= MAX_BYTES, "archive exceeds 20 MiB")
    sizes = {entry["observation"]["capture"]: entry["bytes"] for entry in entries.values()}
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as bundle:
        members = bundle.infolist()
        names = [member.filename for member in members]
        require(
            all(safe_name(member.orig_filename) for member in members)
            and all(map(safe_name, names)),
            "unsafe archive member",
        )
        require(len(names) == len(set(names)), "duplicate archive member")
        require(set(names) == set(expected), "missing or extra archive member")
        for member in members:
            name = member.filename
            mode = member.external_attr >> 16
            require(
                not member.is_dir() and stat.S_IFMT(mode) in (0, stat.S_IFREG),
                f"non-regular archive member: {name}",
            )
            require(not member.flag_bits & 1, f"encrypted archive member: {name}")
            require(member.file_size == sizes[name], f"body size mismatch: {name}")
            with bundle.open(member) as body:
                data = body.read(sizes[name] + 1)
            require(len(data) == sizes[name], f"body size mismatch: {name}")
            require(digest(data) == expected[name]["sha256"], f"body SHA-256 mismatch: {name}")
    require(digest(archive_bytes) == index["archive_sha256"], "archive SHA-256 mismatch")
    return {
        "verified_bodies": len(expected),
        "manifest_sha256": MANIFEST_SHA256,
        "conclusions": dict(conclusions),
        "archive_bytes": len(archive_bytes),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=HERE / "original-bodies.zip")
    parser.add_argument(
        "--manifest", type=Path, default=HERE.parent / "source-evidence-20261126/manifest.json"
    )
    parser.add_argument("--inventory", type=Path, default=HERE / "inventory.json")
    args = parser.parse_args()
    try:
        result = verify(args.archive, args.manifest, args.inventory)
    except (
        OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, RuntimeError, zlib.error
    ) as error:
        print(f"Verification failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
