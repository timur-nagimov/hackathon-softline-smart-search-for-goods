"""Read-only functional alternative proposals, independent of SKU selection."""

from collections.abc import Mapping, Sequence
from copy import deepcopy
from datetime import date
from typing import Any, TypedDict
from urllib.parse import urlsplit

from search.models import Product, QueryUnderstanding
from search.normalize import normalize
from search.understand import _family_member


class KnowledgeSnapshot(TypedDict):
    """Existing vocabulary rows plus the parsed relations.yaml document."""

    aliases: list[dict[str, Any]]
    relations: dict[str, Any]


def _text(row: Mapping, key: str) -> bool:
    return isinstance(row.get(key), str) and bool(row[key].strip())


def _sourced(row: Mapping, *, catalog: bool = False) -> bool:
    if not all(_text(row, key) for key in (
        "source_url", "verified_on", "verified_by", "evidence_status",
    )) or row.get("direction") != "source_to_target":
        return False
    try:
        date.fromisoformat(row["verified_on"])
        url = urlsplit(row["source_url"])
        return (catalog and row["source_url"] == "catalog") or (
            url.scheme in {"http", "https"} and bool(url.hostname)
            and not url.username and not url.password
        )
    except ValueError:
        return False


def resolve_alternative_families(
    query: str,
    understanding: QueryUnderstanding,
    products: Sequence[Product],
    knowledge: KnowledgeSnapshot,
) -> list[dict]:
    """Propose directed family alternatives with their unmodified evidence.

    Source product keys are relation anchors, never substitutes for an absent
    requested release. Callers must independently check exclusions, terms and
    target SKU metadata before displaying a recommendation. No input is mutated.
    """
    if not query.strip() or normalize(query) != understanding.normalized:
        return []
    identity = understanding.constraints.get("unavailable_identity", understanding.normalized)
    if not isinstance(identity, str) or not identity.strip():
        return []
    identity = normalize(identity)
    aliases = []
    for alias in knowledge["aliases"]:
        if (
            alias.get("type") != "alias"
            or not _sourced(alias, catalog=True)
            or alias.get("evidence_status") not in {
                "proposed", "catalog_documented", "official_observed", "brief_supplied",
            }
            or not all(_text(alias, key) for key in ("source", "target", "scope", "note"))
            or not alias["target"].startswith("family:")
            or not alias["target"].split(":", 1)[1].strip()
        ):
            continue
        phrase = normalize(alias["source"])
        # Keep the complete sourced prefix, including its digits. Do not erase
        # years/edition words or fuzzily turn an unknown name into a known family.
        if phrase and (identity == phrase or identity.startswith(phrase + " ")):
            aliases.append(alias)
    if not aliases:
        return []
    # A specific named family cannot fall back to a shorter generic family just
    # because only the latter has catalogue members or alternative edges.
    longest = max(len(normalize(alias["source"])) for alias in aliases)
    catalog = {product.product_key: product for product in products}
    proposals = []
    for alias in aliases:
        if len(normalize(alias["source"])) != longest:
            continue
        family = alias["target"].split(":", 1)[1]
        if "unavailable_identity" not in understanding.constraints and not (
            identity == normalize(alias["source"])
            or any(
                entity.get("kind") == "product"
                and entity.get("product_key") in catalog
                and _family_member(catalog[entity["product_key"]], family)
                for entity in understanding.entities
            )
        ):
            continue
        for row in knowledge["relations"].get("entries", []):
            if (
                row.get("type") != "alternative"
                or not _sourced(row)
                or row.get("evidence_status") != "functional_alternative"
                or not all(_text(row, key) for key in ("source", "target", "reason", "caveat"))
                or row["source"] not in catalog
                or row["target"] not in catalog
                or row["source"] == row["target"]
                or not _family_member(catalog[row["source"]], family)
            ):
                continue
            proposals.append({
                "source_family": alias["target"],
                "source_product_keys": [row["source"]],
                "target_product_key": row["target"],
                "relation": "alternative",
                "source": row["source_url"],
                "date": row["verified_on"],
                "reason": row["reason"],
                "caveat": row["caveat"],
                "evidence": {
                    "family_alias": deepcopy(alias),
                    "alternative": deepcopy(row),
                },
            })
    return proposals
