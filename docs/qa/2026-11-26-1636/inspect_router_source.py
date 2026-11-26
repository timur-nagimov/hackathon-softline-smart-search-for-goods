"""Independent XML inventory for the novel router category observation."""
import hashlib
import json
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    feed = ROOT / "data/feed.xml"
    with feed.open("rb") as stream:
        source_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    assert source_hash == "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
    categories, rows = {}, []
    for _, el in etree.iterparse(str(feed), events=("end",), tag=("category", "offer")):
        if el.tag == "category":
            categories[el.get("id")] = (el.text or "", el.get("parentId"))
        else:
            name = el.findtext("name", "")
            if any(term in name.casefold() for term in ("маршрутизатор", "роутер")):
                category, ancestry, seen = el.findtext("categoryId"), [], set()
                while category in categories and category not in seen:
                    seen.add(category)
                    label, category = categories[category]
                    ancestry.append(label)
                rows.append({"sku": el.get("id"), "name": name,
                             "available": el.get("available"),
                             "category_id": el.findtext("categoryId"),
                             "category_path": list(reversed(ancestry)),
                             "url": el.findtext("url"),
                             "params": [{"name": p.get("name"), "value": p.text}
                                        for p in el.findall("param")]})
        el.clear()
        while el.getprevious() is not None:
            del el.getparent()[0]
    report = {"method": "direct source XML inventory; no rank/understand inference",
              "feed_sha256": source_hash, "matching_title_rows": rows}
    (HERE / "router-source-witness.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    for row in rows:
        print(row["sku"], row["available"], row["name"], row["category_path"])


if __name__ == "__main__":
    main()
