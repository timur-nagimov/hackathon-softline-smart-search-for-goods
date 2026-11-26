"""Robots-gated, dated website baseline. Unavailable is never an empty result."""

import argparse
import csv
import fcntl
import hashlib
import json
import re
import time
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from search import project_path
from search.baseline_cache import validate_cached_record, validate_cached_result  # noqa: F401

SITE = "https://store.softline.ru"
AGENT = "SoftlineResearchBaseline/1.0"
CACHE = project_path("data/baseline")


def utcnow():
    return datetime.now(UTC).isoformat()


def source_url(query):
    return SITE + "/search/?" + urlencode({"query": query})


def digest(value):
    return hashlib.sha256(value).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    temporary.replace(path)


def cache_path(root, query, day):
    return Path(root) / day / (digest(query.encode()) + ".json")


class SiteLimiter:
    """One cross-process lock/clock for every date in the shared cache root."""

    def __init__(self, root, clock=time.time, sleep=time.sleep):
        self.root, self.clock, self.sleep = Path(root), clock, sleep

    def run(self, action, interval=2.0):
        self.root.mkdir(parents=True, exist_ok=True)
        with (self.root / ".site-lock").open("a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            stamp = self.root / ".last-request"
            if stamp.exists():
                remaining = max(2.0, interval) - (self.clock() - float(stamp.read_text()))
                if remaining > 0:
                    self.sleep(remaining)
            try:
                return action()
            finally:
                stamp.write_text(str(self.clock()))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # Destination policy has not been checked.


def fetch(url):
    request = Request(url, headers={"User-Agent": AGENT})
    try:
        with build_opener(NoRedirect).open(request, timeout=25) as response:
            return response.status, response.read(), dict(response.headers)
    except HTTPError as error:
        return error.code, error.read(), dict(error.headers)
    except (URLError, TimeoutError, OSError) as error:
        return 0, str(error).encode(), {}


def robots_policy(text, url):
    """Applicable agent group, wildcard/$ matching, longest rule wins."""
    text = text.removeprefix("\ufeff")
    groups, agents, rules = [], [], []
    for line in text.splitlines() + ["User-agent: __end__"]:
        key, sep, value = line.split("#", 1)[0].partition(":")
        if not sep:
            continue
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent":
            if rules:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(value.lower())
        elif agents and key in {"allow", "disallow", "crawl-delay"}:
            rules.append((key, value))
    scores = [
        (
            max(
                (len(a) if a != "*" else 0 for a in aa if a == "*" or a in AGENT.lower()),
                default=-1,
            ),
            rr,
        )
        for aa, rr in groups
    ]
    best = max((s for s, _ in scores), default=-1)
    applicable = [r for s, rr in scores if s == best and s >= 0 for r in rr]
    parts = urlsplit(url)
    path = parts.path + ("?" + parts.query if parts.query else "")
    matched, delay = [], 2.0
    for key, value in applicable:
        if key == "crawl-delay":
            try:
                delay = max(delay, float(value))
            except ValueError:
                pass
        elif value:
            terminal = value.endswith("$")
            pattern = value[:-1] if terminal else value
            pattern = "^" + ".*".join(re.escape(p) for p in pattern.split("*"))
            if re.search(pattern + ("$" if terminal else ""), path):
                matched.append((len(value.replace("*", "").rstrip("$")), key == "allow"))
    return (max(matched)[1] if matched else True), delay


class ProductLinks(HTMLParser):
    """Conservative saved-HTML adapter; unknown markup stays unavailable."""

    def __init__(self):
        super().__init__()
        self.results, self.current, self.words = [], None, []
        self.elements, self.empty_words = [], []
        self.visible_words = []
        self.challenge = False
        self.invalid = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set(attrs.get("class", "").split())
        hidden = (
            any(element[1] for element in self.elements)
            or tag in {"head", "link", "meta", "base", "script", "style", "template", "noscript"}
            or (tag == "input" and attrs.get("type", "").lower() == "hidden")
            or "hidden" in attrs
            or attrs.get("aria-hidden", "").lower() == "true"
            or bool(re.search(
                r"(?:display\s*:\s*none|visibility\s*:\s*hidden)",
                attrs.get("style", ""), re.I,
            ))
        )
        chrome = (
            any(element[3] for element in self.elements)
            or tag in {"nav", "footer", "header", "aside"}
            or attrs.get("role") in {"navigation", "contentinfo", "banner", "complementary"}
            or any("widget" in value.lower() for value in classes)
        )
        result_area = "b-search__result" in classes
        empty = bool(classes & {"search-results-empty", "search-no-results"})
        if tag not in {
            "area",
            "base",
            "br",
            "col",
            "embed",
            "hr",
            "img",
            "input",
            "link",
            "meta",
            "param",
            "source",
            "track",
            "wbr",
        }:
            self.elements.append((tag, hidden, empty, chrome, result_area))
        if hidden:
            return
        marker = " ".join((attrs.get("id", ""), attrs.get("class", "")))
        if (
            re.search(r"(?:smart-?captcha|g-recaptcha|h-captcha|hcaptcha)", marker, re.I)
            or (tag == "iframe" and re.search(r"captcha", attrs.get("src", ""), re.I))
            or (tag == "form" and re.search(r"captcha", attrs.get("action", ""), re.I))
        ):
            self.challenge = True
        if chrome:
            return
        if tag == "a" and (
            classes & {"product-name", "product-title", "catalog-item__name"}
            or (
                "b-product-item__description" in classes
                and any(element[4] for element in self.elements)
            )
        ):
            if self.current is not None:
                self.invalid = True
            self.current, self.words = attrs.get("href"), []

    def handle_data(self, data):
        if any(element[1] for element in self.elements):
            return
        if re.fullmatch(r"smartcaptcha|g-recaptcha|hcaptcha", data.strip(), re.I):
            self.challenge = True
        self.visible_words.append(data)
        # Chrome can contain visible challenges even though it cannot supply results.
        if any(element[3] for element in self.elements):
            return
        if any(element[2] for element in self.elements):
            self.empty_words.append(data)
        if self.current is not None:
            self.words.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.current is not None:
            name = " ".join(" ".join(self.words).split())
            url = urljoin(SITE, self.current)
            if (
                name and urlsplit(url).scheme in {"http", "https"}
                and urlsplit(url).netloc == urlsplit(SITE).netloc
            ):
                self.results.append({"name": name, "url": url, "product_key": None})
            self.current = None
        for index in range(len(self.elements) - 1, -1, -1):
            if self.elements[index][0] == tag:
                del self.elements[index:]
                break


def parse_results(raw):
    html = raw.decode("utf-8", errors="replace")
    parser = ProductLinks()
    parser.feed(html)
    parser.close()
    visible = " ".join(" ".join(parser.visible_words).split())
    if parser.challenge or re.search(
        r"подтвердите.{0,30}не робот", visible, re.I
    ):
        return "unavailable_captcha", []
    if (
        parser.current is not None or "\ufffd" in html or parser.invalid
        or any(element[4] for element in parser.elements)
    ):
        return "unavailable_parse", []
    if parser.results:
        return "ok", parser.results[:10]
    empty_text = " ".join(parser.empty_words)
    if re.search(r"ничего не найдено|по вашему запросу.{0,50}не найдено", empty_text, re.I):
        return "ok", []
    return "unavailable_parse", []


def map_names(results, products):
    """Unique exact names only, normalized for case and whitespace."""
    by_name = {}
    for product in products:
        key = " ".join(product["name"].casefold().split())
        by_name.setdefault(key, set()).add(product["product_key"])
    for result in results:
        keys = by_name.get(" ".join(result["name"].casefold().split()), set())
        result["product_key"] = next(iter(keys)) if len(keys) == 1 else None
    return results


class Capture:
    def __init__(self, root=CACHE, transport=fetch, now=utcnow, limiter=None, products=()):
        self.root, self.transport, self.now = Path(root), transport, now
        self.limiter = limiter or SiteLimiter(root)
        self.products = products

    def cached(self, target, query, day):
        try:
            folder = self.root.resolve() / day
            if not target.resolve().is_relative_to(folder):
                raise ValueError("Cached record must stay within its dated cache folder")
            record = json.loads(target.read_text(encoding="utf-8"))
            validate_cached_record(record, query=query, day=day, folder=folder)
            return record
        except (OSError, UnicodeError, ValueError, RuntimeError) as error:
            # Preserve the original cache for inspection; never fetch a replacement.
            return {
                "query": query,
                "source_url": source_url(query),
                "fetched_at": self.now(),
                "status": "unavailable_provenance",
                "results": [],
                "http_status": None,
                "provenance": "cache_validation",
                "provenance_error": str(error),
            }

    def get(self, query):
        day = self.now()[:10]
        target = cache_path(self.root, query, day)
        if target.exists() or target.is_symlink():
            return self.cached(target, query, day)
        folder = self.root / day
        folder.mkdir(parents=True, exist_ok=True)
        robots_path = folder / "robots.json"
        if robots_path.exists():
            robots = json.loads(robots_path.read_text())
            raw_robots = (folder / "robots.txt").read_bytes()
        else:
            code, raw_robots, headers = self.limiter.run(
                lambda: self.transport(SITE + "/robots.txt")
            )
            (folder / "robots.txt").write_bytes(raw_robots)
            robots = {
                "source_url": SITE + "/robots.txt",
                "fetched_at": self.now(),
                "http_status": code,
                "headers": headers,
                "raw_path": "robots.txt",
                "sha256": digest(raw_robots),
            }
            write_json(robots_path, robots)
        url = source_url(query)
        allowed, delay = robots_policy(raw_robots.decode("utf-8", "replace"), url)
        valid = robots["http_status"] == 200 and b"user-agent:" in raw_robots.lower()
        allowed = allowed and valid
        record = {
            "query": query,
            "source_url": url,
            "fetched_at": self.now(),
            "status": "unavailable_robots",
            "results": [],
            "http_status": None,
            "robots": dict(robots, allowed=allowed, user_agent=AGENT, interval_seconds=delay),
            "provenance": "automated",
        }
        stop_path = folder / "site-stopped.json"

        def dispatch():
            # Runs under the shared limiter lock, including classification and persistence.
            # A caller queued before a challenge must observe it before transporting.
            if stop_path.exists():
                record["status"] = "unavailable_stopped"
                record["stopped_by"] = json.loads(stop_path.read_text())
                return
            code, body, headers = self.transport(url)
            raw_name = target.stem + ".html"
            (folder / raw_name).write_bytes(body)
            record.update(
                http_status=code,
                headers=headers,
                raw_path=raw_name,
                sha256=digest(body),
            )
            record["fetched_at"] = self.now()
            if code == 200:
                record["status"], record["results"] = parse_results(body)
            else:
                record["status"] = f"unavailable_http_{code}" if code else "unavailable_network"
            if record["status"].startswith(
                ("unavailable_captcha", "unavailable_http_", "unavailable_network")
            ):
                write_json(
                    stop_path,
                    {
                        "source_url": url,
                        "fetched_at": record["fetched_at"],
                        "status": record["status"],
                    },
                )

        if allowed:
            self.limiter.run(dispatch, delay)
        map_names(record["results"], self.products)
        write_json(target, record)
        return record


def read_queries(path):
    with Path(path).open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or "query" not in rows[0]:
        raise ValueError("CSV requires query column")
    return list(
        dict.fromkeys(
            r["query"].strip()
            for r in rows
            if r.get("split", "test") == "test" and r["query"].strip()
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--query")
    group.add_argument("--queries", type=Path, help="frozen CSV; only split=test rows")
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--catalog", type=Path, help="products.json for unique exact-name mapping")
    args = parser.parse_args()
    queries = [args.query] if args.query else read_queries(args.queries)
    capture = Capture(args.cache)
    if args.catalog:
        capture.products = json.loads(args.catalog.read_text())
    records = []
    for query in queries:
        record = capture.get(query)
        records.append(record)
        if record["status"].startswith(
            (
                "unavailable_captcha",
                "unavailable_http_",
                "unavailable_network",
                "unavailable_stopped",
            )
        ):
            break
    ok = sum(r["status"] == "ok" for r in records)
    print(
        json.dumps(
            {
                "planned": len(queries),
                "recorded": len(records),
                "available": ok,
                "missing": len(queries) - ok,
                "statuses": {r["query"]: r["status"] for r in records},
                "diagnostics": {
                    r["query"]: r["provenance_error"] for r in records if "provenance_error" in r
                },
            },
            ensure_ascii=False,
        )
    )
    return 0 if ok == len(queries) and queries else 2


if __name__ == "__main__":
    raise SystemExit(main())
