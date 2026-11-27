"""Run only T1437 controls against verified original parser custody."""

import hashlib
import importlib.util
import sys
from pathlib import Path

import pytest

import search

root = Path(__file__).resolve().parent
staging = root / "staging"
pins = {
    "understand.py": "bf16cc8f586aa490a6ba8494dba0ad6d557e8778bf3ddaea32535679e0928129",
    "identity_candidates.py": "71c379f442aa46c5db02561e26ffdf06351af04f323c1763b259b7267f1e4931",
    "router_scope.py": "77620e76f59c8cde070f91dec1860a00c2ab10cae57207f442f0820c58d89ccc",
}
for name, digest in pins.items():
    assert hashlib.sha256((staging / name).read_bytes()).hexdigest() == digest, name
search.__path__.append(str(staging))
spec = importlib.util.spec_from_file_location("search.understand", staging / "understand.py")
module = importlib.util.module_from_spec(spec)
sys.modules["search.understand"] = module
spec.loader.exec_module(module)
raise SystemExit(pytest.main([
    "-q", "tests/test_unavailable_identity_text_contract_audit.py",
    "--basetemp=" + str(staging / "pytest-temp"), *sys.argv[1:],
]))
