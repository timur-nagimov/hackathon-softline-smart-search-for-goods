"""Shared paths for the repository's installed search package."""

import os
from pathlib import Path

PROJECT_ROOT = Path(
    os.environ.get("SEARCH_PROJECT_ROOT", Path(__file__).resolve().parents[2])
).resolve()


def project_path(path: str | Path) -> Path:
    """Resolve repository assets independently of the caller's working directory."""
    path = Path(path)
    return path if path.is_absolute() else PROJECT_ROOT / path
