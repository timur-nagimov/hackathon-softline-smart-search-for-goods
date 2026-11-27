"""Category IDs persisted in the published index and the existing product byte contract."""

import hashlib
import json

from test_index_failure_isolation import FIXTURE, cli

from search.build import build_index

# Exact output of the genuine fixture on main at 56b558fe, before parent metadata.
FIXTURE_PRODUCTS_SHA256 = "047b474bda32b7b17400a5f8ed7d66a9bdc8abda33311660507909c8a419ac60"


def test_fixture_cli_publishes_parent_ids_without_changing_products(tmp_path):
    index = tmp_path / "index"
    result = cli(FIXTURE, index)
    assert result.returncode == 0, result.stderr
    metadata = json.loads((index / "metadata.json").read_text(encoding="utf-8"))
    parents = metadata["category_parents"]
    assert parents["3775"] == parents["650"] == "652"
    assert "652" not in parents
    with (index / "products.json").open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == FIXTURE_PRODUCTS_SHA256


def test_unused_cycle_is_preserved_alongside_product_branch(tmp_path):
    feed = tmp_path / "synthetic.xml"
    feed.write_text(
        '<yml_catalog><shop><categories>'
        '<category id="A" parentId="B">Unused A</category>'
        '<category id="B" parentId="A">Unused B</category>'
        '<category id="root">Root</category>'
        '<category id="family" parentId="root">Synthetic editor</category>'
        '</categories><offers><offer id="sku1" group_id="family" available="true">'
        '<name>Synthetic editor</name><categoryId>family</categoryId>'
        '<url>https://example.org/synthetic/editor</url></offer></offers></shop></yml_catalog>',
        encoding="utf-8",
    )
    index = tmp_path / "index"
    build_index(feed, index)
    metadata = json.loads((index / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["category_parents"] == {"A": "B", "B": "A", "family": "root"}
    assert metadata["products"] == metadata["variants"] == 1
