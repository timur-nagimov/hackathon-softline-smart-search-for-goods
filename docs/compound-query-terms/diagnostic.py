"""Run only T1350's tiny tests with the original, unmerged T1374 Git blob.

This is isolated diagnostic evidence, never proof of reviewed-main integration.
No unowned tracked files, installed packages, or Git refs are changed.
"""

import hashlib
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

HELPER_COMMIT = "12ac292b6f09ea1c8ac66486e836350b5b8e509c"
HELPER_PATH = "src/search/compound_terms.py"
HELPER_SHA256 = "16fe91dbd2a8b5d5ad3133eef410110acbc617274007797f26ffd1bf0b55bdd7"


def main():
    root = Path(__file__).resolve().parents[2]
    blob = subprocess.run(
        ["git", "show", f"{HELPER_COMMIT}:{HELPER_PATH}"], cwd=root,
        check=True, capture_output=True,
    ).stdout
    if hashlib.sha256(blob).hexdigest() != HELPER_SHA256:
        raise ValueError("Original T1374 helper hash mismatch")
    # __pycache__ is already ignored by repository policy; keep the original
    # source for inspection without staging or replacing the unowned module.
    directory = Path(__file__).resolve().parent / "__pycache__"
    directory.mkdir(exist_ok=True)
    original = directory / "compound_terms.py"
    if original.exists():
        if original.read_bytes() != blob:
            raise ValueError("Diagnostic helper copy differs from pinned original")
    else:
        original.write_bytes(blob)
        original.chmod(0o444)
    spec = importlib.util.spec_from_file_location("search.compound_terms", original)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    print(f"ISOLATED diagnostic helper {HELPER_COMMIT}:{HELPER_PATH} SHA256 {HELPER_SHA256}")
    return pytest.main(["-q", "--tb=short", str(root / "tests/test_compound_query_terms.py")])


if __name__ == "__main__":
    raise SystemExit(main())
