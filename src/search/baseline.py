"""Offline baselines: literal offer names and provenance-checked website caches.

No network requests are made here. Pass multiple cache roots to combine genuine
manual imports with acquisition records. Missing/denied evidence returns None.
"""

import hashlib
import json
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit

from lxml import etree, html

from search import project_path
from search.baseline_cache import (
    PUBLIC_CACHE_ERROR_REASON,
    validate_cached_record,
    validate_provenance,
)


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


_NAMES = {}
_EVIDENCE = {}


def catalogue_name_map(products):
    """Folded product name -> product keys; built once per loaded catalogue object."""
    cached = _NAMES.get("last")
    if cached is not None and cached[0] is products:
        return cached[1]
    by_name = defaultdict(set)
    for product in products:
        by_name[_name(product.name)].add(product.product_key)
    _NAMES["last"] = (products, by_name)
    return by_name


class _Evidence:
    """Committed evidence parsed once per snapshot of its three JSON files."""

    def __init__(self, manifest, records, probes):
        self.manifest = manifest
        self.records = {row["query"]: row for row in records}
        self.sources = {row["query"]: row for row in manifest["original_responses"]}
        self.probes = {row["query"]: row for row in probes}
        self.folded = defaultdict(list)
        for query in (*self.sources, *self.probes):
            if query not in self.folded[_name(query)]:
                self.folded[_name(query)].append(query)

    def captured_query(self, query):
        """The recorded query for an exact or case/whitespace-folded match, else None."""
        if query in self.sources or query in self.probes:
            return query
        found = self.folded.get(_name(query), [])
        return found[0] if len(found) == 1 else None


def _evidence():
    fixtures = project_path("tests/fixtures/genuine_site")
    paths = (project_path("docs/evidence/site_results_manifest.json"),
             project_path("docs/evidence/site_results.json"), fixtures / "sources.json")
    identity = []
    for path in paths:
        stat = path.stat()
        identity.append((str(path), stat.st_mtime_ns, stat.st_size))
    identity = tuple(identity)
    cached = _EVIDENCE.get("last")
    if cached is None or cached[0] != identity:
        loaded = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
        _EVIDENCE["last"] = cached = (identity, _Evidence(*loaded))
    return cached[1], fixtures


class _ProvenanceFieldError(ValueError):
    """Public field label without untrusted evidence values or paths."""

    def __init__(self, field):
        self.field = field
        super().__init__(f"Capture {field} disagrees with source attribution")


def _capture_policy(evidence):
    """Cross-check the manifest against independently recorded import metadata."""
    for record in evidence.records.values():
        for field in ("robots", "authorization"):
            if record.get(field) != evidence.manifest.get(field):
                raise _ProvenanceFieldError(field)
    return evidence.manifest["robots"], evidence.manifest["authorization"]


def committed_capture(query):
    """Validated committed capture for ``query``, or None when none is recorded.

    Returns source identity, original_status, recorded repair metadata and ``rows``.
    The ``rows`` are
    the observed ``{"name", "url"}`` in ranking order. Any evidence that fails
    validation raises ValueError (or another parse error); callers report it as
    unavailable. Shared by the HTTP site mode and the evaluation baseline.
    """
    try:
        evidence, fixtures = _evidence()
    except FileNotFoundError:
        return None  # A deployment without committed captures has no snapshot at all.
    manifest = evidence.manifest
    captured = evidence.captured_query(query)
    if captured is None:
        return None
    query = captured
    robots, authorization = _capture_policy(evidence)
    source = evidence.sources.get(query)
    record = None
    if source is not None:
        record = evidence.records[query]
        validate_provenance(record)
        for field in ("source_url", "fetched_at", "sha256", "http_status"):
            if record[field] != source[field]:
                raise ValueError("Capture metadata disagrees with source attribution")
        snippet = project_path(source["snippet_path"])
    else:
        source = evidence.probes[query]
        # These initial probes predate the final structured imports. Their
        # collector and explicit authorization remain in the source metadata.
        if source["saved_by"] != manifest["collector"]:
            raise _ProvenanceFieldError("collector")
        # Historical probes spell person:<id> as person<id> before a semicolon.
        # Compare the complete identity token, never a substring of an identity.
        identity = source["authorization"].split(";", 1)[0].strip()
        if (identity != authorization["reference"].replace(":", "")
                or authorization["authorized_by"] != authorization["reference"]):
            raise _ProvenanceFieldError("authorization")
        validate_provenance({
            "provenance": manifest["final_provenance"], "http_status": source["http_status"],
            "collector": source["saved_by"], "robots": robots,
            "authorization": authorization, "status": source.get("status"),
            "results": source.get("results", []),
        })
        snippet = fixtures / source["snippet_path"]
    stamp = datetime.fromisoformat(source["fetched_at"].replace("Z", "+00:00"))
    url = urlsplit(source["source_url"])
    if (stamp.tzinfo is None or source["http_status"] != 200
            or url.scheme != "https" or url.netloc != "store.softline.ru"
            or url.path != "/search/" or parse_qs(url.query).get("query") != [query]):
        raise ValueError("Invalid source identity")
    if not snippet.resolve().is_relative_to(fixtures.resolve()):
        raise ValueError("Capture snippet must stay inside committed fixtures")
    raw = snippet.read_bytes()
    if hashlib.sha256(raw).hexdigest() != source["snippet_sha256"]:
        raise ValueError("Capture snippet SHA-256 mismatch")
    rows = []
    for anchor in html.fragments_fromstring(raw.decode("utf-8")):
        if (not isinstance(anchor, etree._Element) or anchor.tag != "a"
                or "b-product-item__description" not in anchor.get("class", "").split()):
            raise ValueError("Invalid observed result anchor")
        name = " ".join(anchor.text_content().split())
        target = urljoin(source["source_url"], anchor.get("href", ""))
        parsed = urlsplit(target)
        if (not name or not anchor.get("href") or parsed.scheme != "https"
                or parsed.netloc != "store.softline.ru"):
            raise ValueError("Invalid observed result")
        rows.append({"name": name, "url": target})
    if not rows:
        raise ValueError("Source spans do not establish an empty ranking")
    if record is not None and (record["status"] != "ok" or rows != [
        {"name": row["name"], "url": row["url"]} for row in record["results"]
    ]):
        raise ValueError("Observed rows disagree with final ranking")
    original_status = (record if record is not None else source).get("status")
    repair = {}
    if original_status is not None and original_status != "ok":
        repair = dict(manifest.get("selector_validation", {}))
        repair.update({field: source[field] for field in ("repaired_by", "repaired_at")
                       if field in source})
    return {"query": query, "source_url": source["source_url"],
            "fetched_at": source["fetched_at"], "rows": rows,
            "original_status": original_status, "repair": repair}


_PARSE_ERRORS = (OSError, UnicodeError, ValueError, TypeError, KeyError, StopIteration,
                 AttributeError, RuntimeError, etree.LxmlError)


def default_site_response(query, products):
    """Read committed source spans, without restoring caches or changing evidence.

    The returned shape is the API's site-mode response. Stored catalogue keys are
    deliberately ignored: only a unique exact name in ``products`` supplies a
    link/key. Source spans are attributed snippets, not full HTTP responses.
    The lookup folds case and whitespace; ``baseline.captured_query`` names the
    query as it was recorded.
    """
    result = {"query": query, "understanding": {}, "results": [], "recommendations": []}
    baseline = {
        "status": "unavailable_missing",
        "reason": "Нет сохранённого снимка для этого запроса",
        "source": None, "date": None, "original_status": None,
    }
    result["baseline"] = baseline
    try:
        capture = committed_capture(query)
        if capture is None:
            return result
        by_name = catalogue_name_map(products)
        for row in capture["rows"]:
            keys = by_name.get(_name(row["name"]), ())
            key = next(iter(keys)) if len(keys) == 1 else None
            result["results"].append({
                "name": row["name"], "product_key": key,
                "url": row["url"] if key is not None else None,
                "section": "Выдача сайта", "explanation": "Сохранённое наблюдение выдачи сайта",
                "source": capture["source_url"], "date": capture["fetched_at"],
            })
        baseline.update(status="available", reason="Сохранённая выдача сайта",
                        source=capture["source_url"], date=capture["fetched_at"],
                        original_status=capture["original_status"], captured_query=capture["query"])
        if capture["repair"]:
            baseline.update(repair=capture["repair"],
                            repaired_by=capture["repair"].get("repaired_by"),
                            repaired_at=capture["repair"].get("repaired_at"))
    except _ProvenanceFieldError as error:
        result["results"] = []
        baseline.update(status="unavailable_provenance",
                        reason=f"{PUBLIC_CACHE_ERROR_REASON}: {error.field}")
    except _PARSE_ERRORS:
        result["results"] = []
        baseline.update(status="unavailable_provenance", reason=PUBLIC_CACHE_ERROR_REASON,
                        source=None, date=None, original_status=None)
    return result


class WebsiteBaseline:
    """Newest valid observed snapshot per exact query, else newest unavailable.

    Name mapping is recomputed against the current catalogue; stored keys are never
    trusted. Unmapped names keep their original ranking positions as unknown keys.
    An observed empty page is different from an unavailable observation.
    """

    def __init__(self, roots, products):
        self.by_name = catalogue_name_map(products)
        self.records = defaultdict(list)
        default = project_path("data/baseline").resolve()
        # Only the default root falls back to the committed captures; an explicit
        # cache root always wins, even when it is empty or missing.
        self.use_committed = any(Path(root).resolve() == default for root in roots)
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
            validate_provenance(record)
            if record.get("provenance") == "automated_authorized":
                if path.name != hashlib.sha256(record["query"].encode()).hexdigest() + ".json":
                    return "unavailable_provenance"
                validate_cached_record(
                    record, query=record["query"], day=path.parent.name, folder=path.parent
                )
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

    def _committed(self, query):
        try:
            capture = committed_capture(query)
        except _PARSE_ERRORS:
            return None, {"status": "unavailable_provenance", "mapped": 0, "results": 0,
                          "reason": PUBLIC_CACHE_ERROR_REASON}
        if capture is None:
            return None, {"status": "unavailable_missing", "mapped": 0, "results": 0}
        evidence = {
            "status": "ok", "path": None, "cache_sha256": None,
            "fetched_at": capture["fetched_at"], "source_url": capture["source_url"],
            "provenance": "committed_capture", "raw_sha256": None,
            "mapped": 0, "results": len(capture["rows"]),
        }
        cards = []
        for row in capture["rows"]:
            keys = self.by_name.get(_name(row["name"]), set())
            if len(keys) == 1:
                key = next(iter(keys))
                evidence["mapped"] += 1
            else:
                identity = (_name(row["name"]) + "\n" + row["url"]).encode()
                key = "unmapped-site:" + hashlib.sha256(identity).hexdigest()
            cards.append({**row, "product_key": key, "category_ids": [], "category_path": []})
        return {"results": cards}, evidence

    def observation(self, query):
        candidates = [
            (self._validate(path, record), path, record)
            for path, record in self.records.get(query, [])
        ]
        if not candidates and self.use_committed and not self.records:
            # No dated cache under the default root (clean checkout): use the committed
            # captures, validated exactly as HTTP site mode validates them.
            return self._committed(query)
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
        try:
            cache_hash = sha256(path)
        except (OSError, UnicodeError, RuntimeError):
            status, cache_hash = "unavailable_provenance", None
        evidence = {
            "status": status,
            "path": str(path),
            "cache_sha256": cache_hash,
            "fetched_at": record.get("fetched_at"),
            "source_url": record.get("source_url"),
            "provenance": record.get("provenance"),
            "raw_sha256": record.get("sha256"),
            "mapped": 0,
            "results": 0,
        }
        if status == "unavailable_provenance":
            evidence["reason"] = PUBLIC_CACHE_ERROR_REASON
        if status != "ok":
            return None, evidence
        cards = []
        for card in record["results"]:
            keys = self.by_name.get(_name(card["name"]), set())
            if len(keys) == 1:
                key = next(iter(keys))
                evidence["mapped"] += 1
            else:
                identity = (_name(card["name"]) + "\n" + card["url"]).encode()
                key = "unmapped-site:" + hashlib.sha256(identity).hexdigest()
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
