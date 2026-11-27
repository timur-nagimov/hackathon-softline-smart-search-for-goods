"""Restore genuine acquisition bytes offline from the pinned committed transport."""

import hashlib
import tarfile
from pathlib import Path

ARCHIVE = Path("docs/evidence/site-acquisition-20261126.blob")
EXPECTED_SHA256 = "2d449492eb79cd871967ebd67570813c4bd0bcc96e5bc9add7ae29a993a2e90f"


def restore(archive=ARCHIVE, destination=Path("data/baseline")):
    archive, destination = Path(archive), Path(destination)
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != EXPECTED_SHA256:
            raise ValueError("Acquisition archive SHA-256 mismatch")
    with tarfile.open(archive, "r:gz") as bundle:
        members = bundle.getmembers()
        for member in members:
            path = Path(member.name)
            if (path.is_absolute() or ".." in path.parts
                    or path.parts[0] != "authorized-A1355"
                    or not (member.isfile() or member.isdir())):
                raise ValueError("Unexpected acquisition archive member")
            target = destination / path
            if target.is_symlink():
                raise ValueError("Refuse acquisition destination symlink")
            if member.isfile() and target.exists():
                with bundle.extractfile(member) as source, target.open("rb") as retained:
                    if hashlib.file_digest(source, "sha256").digest() != hashlib.file_digest(
                        retained, "sha256"
                    ).digest():
                        raise ValueError(f"Preserve changed acquisition evidence: {path}")
        destination.mkdir(parents=True, exist_ok=True)
        bundle.extractall(destination, members=members, filter="data")
    return len(members)


if __name__ == "__main__":
    print(f"Restored {restore()} paths from the hash-verified committed acquisition archive")
