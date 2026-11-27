"""Replay reviewed genuine captures offline, writing final manifests only to this audit."""

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tests/fixtures/genuine_site"))
import catalogue_projection  # noqa: E402
import restore  # noqa: E402

print(f"Restored {restore.restore()} paths from the hash-verified archive")
projection_path = Path("data/index/products.json")
catalogue_projection.PRODUCTS = projection_path
module = runpy.run_path(str(ROOT / "tests/fixtures/genuine_site/finalize.py"))
entry = module["main"]
entry.__globals__["OUTPUT"] = HERE / "site-evidence"
entry.__globals__["OUTPUT"].mkdir(exist_ok=True)
entry.__globals__["product_names"] = lambda: catalogue_projection.product_names(projection_path)
entry()
