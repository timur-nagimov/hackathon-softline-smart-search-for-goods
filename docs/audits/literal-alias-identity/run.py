"""Run only the owned audit against exact read-only parser/helper custody."""

import hashlib
import importlib.util
import sys
from pathlib import Path

import pytest

import search

ROOT = Path(__file__).resolve().parents[3]
CUSTODY = ROOT / "data/literal-alias-identity/custody"
PINS = {
    "checkpoint": ("understand_checkpoint.py",
                   "1baebfd8ef751f07fc360371dc84dc90835b24bd2e77ba89d1f62ae2b6669473"),
    "baseline": ("understand_baseline.py",
                 "bf16cc8f586aa490a6ba8494dba0ad6d557e8778bf3ddaea32535679e0928129"),
    "identity_candidates.py": ("identity_candidates.py",
                               "71c379f442aa46c5db02561e26ffdf06351af04f323c1763b259b7267f1e4931"),
    "router_scope.py": ("router_scope.py",
                        "77620e76f59c8cde070f91dec1860a00c2ab10cae57207f442f0820c58d89ccc"),
}


def main():
    mode, *args = sys.argv[1:]
    if mode not in {"checkpoint", "baseline"}:
        raise SystemExit("Choose checkpoint or baseline")
    for key in (mode, "identity_candidates.py", "router_scope.py"):
        filename, expected = PINS[key]
        path = CUSTODY / filename
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, path
        assert path.stat().st_mode & 0o222 == 0, path
    search.__path__.append(str(CUSTODY))
    spec = importlib.util.spec_from_file_location("search.understand", CUSTODY / PINS[mode][0])
    module = importlib.util.module_from_spec(spec)
    sys.modules["search.understand"] = module
    spec.loader.exec_module(module)
    print(f"Audit parser={mode} SHA256={PINS[mode][1]}; API/rank=unchanged b48db30")
    raise SystemExit(pytest.main([str(ROOT / "tests/test_literal_alias_identity_audit.py"), *args]))


if __name__ == "__main__":
    main()
