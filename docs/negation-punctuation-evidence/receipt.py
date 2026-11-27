"""Copy CLOSED originals into ordinary consumer custody using independent expectations."""

import hashlib
import shutil
from pathlib import Path


def metadata(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"bytes": path.stat().st_size, "sha256": digest}


def receive(sources, destination, expected):
    """Return readback identities only after every original passes independent pins.

    sources maps original basenames to transport paths; expected is supplied by the
    producer independently of the transport. Refuse existing destinations so a
    receipt cannot overwrite historical evidence or inputs via another pathname.
    Neither producer sources nor transported blobs are removed by this operation.
    """
    destination = Path(destination)
    if not expected or set(sources) != set(expected):
        raise ValueError("source inventory differs from independent expectations")
    if sum(record["bytes"] for record in expected.values()) > 50 * 2**20:
        raise ValueError("original artifacts exceed 50 MiB")
    for name, record in expected.items():
        path = Path(sources[name])
        if Path(name).name != name or name in {".", ".."}:
            raise ValueError("invalid original basename")
        if path.is_symlink() or not path.is_file() or metadata(path) != record:
            raise ValueError(f"original identity differs: {name}")
    # Validate the whole inventory before writing any consumer file.
    if destination.exists() or destination.is_symlink():
        raise ValueError("receipt destination must be new")
    destination.mkdir(parents=True)
    observed = {}
    for name, record in expected.items():
        target = destination / name
        with Path(sources[name]).open("rb") as source, target.open("xb") as consumer:
            shutil.copyfileobj(source, consumer)
        observed[name] = metadata(target)
        if target.is_symlink() or observed[name] != record:
            raise ValueError(f"consumer readback differs: {name}")
    return observed
