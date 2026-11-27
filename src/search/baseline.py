"""Offline baselines: literal offer names and provenance-checked website caches.

No network requests are made here. Pass multiple cache roots to combine genuine
manual imports with acquisition records. Missing/denied evidence returns None.
"""

import hashlib
import json
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from lxml import etree


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class LiteralBaseline:
    """Casefold substring of raw offer name; first matching XML offer wins.

    Do not flatten grouped products: interleaved SKUs can change the first matching
    offer order even when the order of first product appearances is preserved.
    """

    def __init__(self, feed, products):
        self.offers = []
        known = {p.product_key for p in products}
        seen = set()
        context = etree.iterparse(
            str(feed),
            events=("start", "end"),
            resolve_entities=False,
            no_network=True,
            load_dtd=False,
        )
        root = None
        for event, element in context:
            if root is None:
                root = element
                if root.tag != "yml_catalog":
                    raise ValueError("Expected yml_catalog")
            info = root.getroottree().docinfo
            if info.doctype and (
                info.system_url != "shops.dtd"
                or info.public_id
                or (info.internalDTD is not None and list(info.internalDTD.iterentities()))
            ):
                raise ValueError("Only inert shops.dtd is accepted")
            if event != "end" or element.tag != "offer":
                continue
            if any(not isinstance(child.tag, str) for child in element):
                raise ValueError("XML entities are not accepted")
            name, url = element.findtext("name"), element.findtext("url")
            kinds = [p.text for p in element.findall("param") if p.get("name") == "Тип продукта"]
            kind = kinds[0] if kinds else "софт"
            key = f"group:{element.get('group_id')}" if kind == "софт" else f"url:{url}"
            if not name or key not in known:
                raise ValueError(f"Feed offer is absent from evaluation catalogue: {key}")
            self.offers.append((name.casefold(), key))
            seen.add(key)
            element.clear()
            while element.getprevious() is not None:
                del element.getparent()[0]
        if not self.offers:
            raise ValueError("Feed contains no offers")
        if seen != known:
            raise ValueError("Evaluation catalogue contains products absent from source feed")

    def search(self, query):
        needle = query.casefold()  # Intentionally no stripping, morphology or alias expansion.
        keys = dict.fromkeys(key for name, key in self.offers if needle in name)
        return {"results": [{"product_key": key} for key in keys]}


def _name(value):
    return " ".join(value.casefold().split())


class SiteIdentityResolver:
    """Resolve observed titles only when one current catalogue identity supports them."""

    def __init__(self, products):
        self.by_name = defaultdict(set)
        for product in products:
            self.by_name[_name(product.name)].add(product.product_key)

    def resolve(self, name, url):
        keys = self.by_name.get(_name(name), set())
        if len(keys) == 1:
            return next(iter(keys))
        identity = (_name(name) + "\n" + url).encode()
        return "unmapped-site:" + hashlib.sha256(identity).hexdigest()


class WebsiteBaseline:
    """Newest valid observed snapshot per exact query, else newest unavailable.

    Name mapping is recomputed against the current catalogue; stored keys are never
    trusted. Unmapped names keep their original ranking positions as unknown keys.
    An observed empty page is different from an unavailable observation.
    """

    def __init__(self, roots, products):
        self.identities = SiteIdentityResolver(products)
        self.by_name = self.identities.by_name
        self.records = defaultdict(list)
        for root in roots:
            root = Path(root)
            paths = [root] if root.is_file() else sorted(root.rglob("*.json"))
            for path in paths:
                if ".saved." in path.name:
                    continue
                try:
                    record = json.loads(path.read_text(encoding="utf-8"))
                except (ValueError, OSError):
                    continue  # No query identity can be safely recovered from corrupt JSON.
                if isinstance(record, dict) and isinstance(record.get("query"), str):
                    self.records[record["query"]].append((path, record))

    def _validate(self, path, record):
        try:
            stamp = datetime.fromisoformat(record["fetched_at"].replace("Z", "+00:00"))
            url = urlsplit(record["source_url"])
            if stamp.tzinfo is None or (
                url.scheme != "https"
                or url.netloc != "store.softline.ru"
                or url.path != "/search/"
                or parse_qs(url.query).get("query") != [record["query"]]
            ):
                return "unavailable_provenance"
            if not isinstance(record["status"], str):
                return "unavailable_status"
            if record["status"] != "ok":
                return (
                    record["status"]
                    if record["status"].startswith("unavailable_")
                    else ("unavailable_status")
                )
            raw = (path.parent / record["raw_path"]).resolve()
            if not raw.is_relative_to(path.parent.resolve()) or sha256(raw) != record["sha256"]:
                return "unavailable_raw_hash"
            if record.get("provenance") == "manual_import":
                saved_by = record.get("saved_by")
                if not isinstance(saved_by, str) or not saved_by.strip():
                    return "unavailable_provenance"
            elif record.get("provenance") != "automated" or not (
                record.get("http_status") == 200 and record.get("robots", {}).get("allowed") is True
            ):
                return "unavailable_provenance"
            if not isinstance(record["results"], list) or any(
                not isinstance(card, dict)
                or not isinstance(card.get("name"), str)
                or not card["name"].strip()
                or urlsplit(card.get("url", "")).scheme != "https"
                or urlsplit(card.get("url", "")).netloc != "store.softline.ru"
                for card in record["results"]
            ):
                return "unavailable_parse"
        except (AttributeError, KeyError, TypeError, ValueError, OSError):
            return "unavailable_provenance"
        return "ok"

    def observation(self, query):
        candidates = [
            (self._validate(path, record), path, record)
            for path, record in self.records.get(query, [])
        ]
        if not candidates:
            return None, {"status": "unavailable_missing", "mapped": 0, "results": 0}

        def order(item):
            try:
                stamp = datetime.fromisoformat(item[2]["fetched_at"].replace("Z", "+00:00"))
                stamp = stamp.astimezone(UTC) if stamp.tzinfo else datetime.min.replace(tzinfo=UTC)
            except (AttributeError, KeyError, TypeError, ValueError):
                stamp = datetime.min.replace(tzinfo=UTC)
            return item[0] == "ok", stamp, str(item[1])

        candidates.sort(key=order)
        status, path, record = candidates[-1]
        evidence = {
            "status": status,
            "path": str(path),
            "cache_sha256": sha256(path),
            "fetched_at": record.get("fetched_at"),
            "source_url": record.get("source_url"),
            "provenance": record.get("provenance"),
            "raw_sha256": record.get("sha256"),
            "mapped": 0,
            "results": 0,
        }
        if status != "ok":
            return None, evidence
        cards = []
        for card in record["results"]:
            key = self.identities.resolve(card["name"], card["url"])
            if key in self.by_name.get(_name(card["name"]), set()):
                evidence["mapped"] += 1
            cards.append({**card, "product_key": key, "category_ids": [], "category_path": []})
        evidence["results"] = len(cards)
        return {"results": cards}, evidence

    def evaluate_queries(self, rows):
        rankings, evidence = {}, {}
        for row in rows:
            rankings[row["query_id"]], evidence[row["query_id"]] = self.observation(row["query"])
        return rankings, {
            "per_query": evidence,
            "statuses": dict(Counter(item["status"] for item in evidence.values())),
            "mapped_results": sum(item["mapped"] for item in evidence.values()),
            "raw_results": sum(item["results"] for item in evidence.values()),
        }
