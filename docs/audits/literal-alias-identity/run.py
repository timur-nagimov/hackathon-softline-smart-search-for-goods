"""Run the owned audit using ordinary imports from the checked-out package."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def main():
    raise SystemExit(pytest.main([
        str(ROOT / "tests/test_literal_alias_identity_audit.py"), *sys.argv[1:]
    ]))


if __name__ == "__main__":
    main()
