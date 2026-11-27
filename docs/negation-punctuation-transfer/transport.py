"""Validate inert evidence against independent pins; never execute payloads."""

import argparse
import hashlib
import json
import os
import shutil
import stat
import tempfile
from pathlib import Path, PurePosixPath


def safe_path(value):
    if not isinstance(value, str) or not value or "\\" in value:
        raise ValueError("invalid relative path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in value.split("/")):
        raise ValueError("path escape or noncanonical path")
    return path


def inventory(rows, *, blobs=False):
    result, blob_paths = {}, set()
    for row in rows:
        fields = {"original_path", "bytes", "sha256"} | ({"blob_path"} if blobs else set())
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("invalid inventory fields")
        key = str(safe_path(row["original_path"]))
        if key in result:
            raise ValueError("duplicate original path")
        if type(row["bytes"]) is not int or row["bytes"] < 0:
            raise ValueError("invalid byte count")
        digest = row["sha256"]
        if (not isinstance(digest, str) or len(digest) != 64
                or any(char not in "0123456789abcdef" for char in digest)):
            raise ValueError("invalid SHA256")
        if blobs:
            blob = str(safe_path(row["blob_path"]))
            if not blob.endswith(".blob") or blob in blob_paths:
                raise ValueError("duplicate or invalid blob path")
            blob_paths.add(blob)
        result[key] = row
    if not result:
        raise ValueError("empty inventory")
    for paths in (set(result), blob_paths):
        for path in paths:
            if any(str(parent) in paths for parent in PurePosixPath(path).parents):
                raise ValueError("file/directory path conflict")
    return result


def ordinary_files(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("input must be an ordinary directory")
    files = set()
    for directory, dirs, names in os.walk(root, followlinks=False):
        for name in dirs + names:
            mode = (Path(directory) / name).lstat().st_mode
            if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
                raise ValueError("nonordinary input path")
        files.update(str((Path(directory) / name).relative_to(root)) for name in names)
    return files


def check_bytes(path, row):
    if path.stat().st_size != row["bytes"]:
        raise ValueError(f"byte count mismatch: {path.name}")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != row["sha256"]:
        raise ValueError(f"SHA256 mismatch: {path.name}")


def validate_manifest(manifest, pins):
    if set(manifest) != {"revisions", "files"}:
        raise ValueError("invalid manifest fields")
    if manifest["revisions"] != pins["revisions"]:
        raise ValueError("producer revision mismatch")
    expected = inventory(pins["files"])
    actual = inventory(manifest["files"], blobs=True)
    if actual.keys() != expected.keys():
        raise ValueError("missing or extra inventory entries")
    for key, row in actual.items():
        if {field: row[field] for field in expected[key]} != expected[key]:
            raise ValueError(f"producer pin mismatch: {key}")
    return actual


def transfer(source, output, pins, *, publish=False):
    """Verify all inputs before staging; publish only after destination readback."""
    if publish:
        manifest = {"revisions": pins["revisions"], "files": [
            {**row, "blob_path": key + ".blob"}
            for key, row in inventory(pins["files"]).items()
        ]}
    else:
        manifest = json.loads((source / "manifest.json").read_text())
    rows = validate_manifest(manifest, pins)
    expected = set(rows) if publish else {"manifest.json"} | {
        row["blob_path"] for row in rows.values()
    }
    if ordinary_files(source) != expected:
        raise ValueError("missing or extra source files")
    for key, row in rows.items():
        check_bytes(source / (key if publish else row["blob_path"]), row)
    if output.exists() or output.is_symlink():
        raise ValueError("output must not exist")
    if output.parent.resolve() != output.parent.absolute():
        raise ValueError("output parent must have no symlink components")
    with tempfile.TemporaryDirectory(prefix=".transport-", dir=output.parent) as temporary:
        staged = Path(temporary) / "payload"
        staged.mkdir()
        for key, row in rows.items():
            source_name, target_name = (key, row["blob_path"]) if publish else (
                row["blob_path"], key
            )
            target = staged / target_name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / source_name, target)
            check_bytes(target, row)
        if publish:
            (staged / "manifest.json").write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
            )
            validate_manifest(json.loads((staged / "manifest.json").read_text()), pins)
        staged.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["publish", "materialize"])
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pins", required=True, type=Path)
    args = parser.parse_args()
    try:
        transfer(args.source, args.output, json.loads(args.pins.read_text()),
                 publish=args.mode == "publish")
    except (ValueError, OSError) as error:
        parser.exit(1, f"transport rejected: {error}\n")
    print("verified ordinary files against producer pins")


if __name__ == "__main__":
    main()
