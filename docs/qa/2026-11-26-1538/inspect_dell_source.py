"""Independent direct XML witness of Dell inventory, not search-top inference."""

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
    categories, offers, all_server_rows = {}, [], []
    for _, element in etree.iterparse(str(feed), events=("end",), tag=("category", "offer")):
        if element.tag == "category":
            categories[element.get("id")] = (element.text or "", element.get("parentId"))
        elif element.tag == "offer":
            category = element.findtext("categoryId")
            ancestry, seen = [], set()
            while category in categories and category not in seen:
                seen.add(category)
                name, parent = categories[category]
                ancestry.append(name)
                category = parent
            is_dell = "dell" in element.findtext("vendor", "").casefold()
            is_server = any(n.casefold() in ("rack-серверы", "микросерверы")
                            for n in ancestry)
            if is_dell or is_server:
                row = {"sku": element.get("id"), "name": element.findtext("name"),
                           "vendor": element.findtext("vendor"), "url": element.findtext("url"),
                           "category_id": element.findtext("categoryId"),
                           "category_path": list(reversed(ancestry)),
                           "params": [{"name": p.get("name"), "value": p.text,
                                       "unit": p.get("unit")} for p in element.findall("param")]}
                if is_dell:
                    offers.append(row)
                if is_server:
                    all_server_rows.append(row)
        element.clear()
        while element.getprevious() is not None:
            del element.getparent()[0]
    server_rows = [row for row in offers if any(
        name.casefold() in ("rack-серверы", "микросерверы") for name in row["category_path"])]
    report = {"method": "direct lxml source XML stream; no rank/understand/top-result inference",
              "feed_sha256": source_hash, "dell_offer_count": len(offers),
              "complete_server_category_rows": server_rows, "all_dell_offers": offers,
              "all_vendors_server_category_rows": all_server_rows}
    assert all("dell" not in (row["name"] + row["vendor"]).casefold()
               for row in all_server_rows)
    (HERE / "dell-source-witness.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print("Dell source offers", len(offers), "complete server-category rows", len(server_rows))
    print("All-vendor complete-server-category source rows", len(all_server_rows),
          "contain no Dell identity/vendor; source taxonomy retained, no semantic filter reused")
    for row in offers:
        print(row["sku"], row["name"], row["category_path"])


if __name__ == "__main__":
    main()
