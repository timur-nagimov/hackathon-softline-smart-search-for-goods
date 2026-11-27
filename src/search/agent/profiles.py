"""Synthetic preferences; explicit constraints must still pass the agent verifier.

Candidates are flat catalogue/rank card dictionaries. Only a selected variant supplies
seat metadata; preferences never establish relevance, registry status or compatibility.
"""

import re
from collections.abc import Iterator
from copy import deepcopy
from math import isfinite
from typing import Any

import yaml

from search import project_path
from search.agent.contracts import TaskRecord


def load_profiles() -> dict[str, dict[str, Any]]:
    """Read independent profile dictionaries, resolving assets independently of cwd."""
    with project_path("knowledge/agent_profiles.yaml").open(encoding="utf-8") as stream:
        return yaml.safe_load(stream)


PROFILES: dict[str, dict[str, Any]]  # declared only; __getattr__ loads it on first use


def __getattr__(name: str) -> Any:
    """Load PROFILES on first use and cache it, so importing this module reads no file."""
    if name == "PROFILES":
        profiles = load_profiles()
        globals()["PROFILES"] = profiles
        return profiles
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


class ProfiledTaskRecord(TaskRecord):
    """Schema-compatible record with out-of-schema, instance-local provenance.

    profile_defaults maps field paths to value/profile_id/synthetic/assumption. Read it
    into trace notes before a base TaskRecord roundtrip, which deliberately discards it.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.profile_defaults: dict[str, dict[str, Any]] = {}


def _profile(profile_id: str | None) -> dict[str, Any] | None:
    if profile_id is None:
        return None
    profiles = load_profiles()
    if profile_id not in profiles:
        raise ValueError(f"unknown synthetic profile: {profile_id!r}")
    return profiles[profile_id]


def apply_profile(record: TaskRecord, profile_id: str | None) -> TaskRecord:
    """Apply the selected profile to a copy and record each synthetic assumption.

    Switching or disabling profiles removes previous unedited defaults. An explicit
    segment takes precedence over the UI selection. Source and confidence are preserved.
    """
    profile = _profile(profile_id)
    data = record.to_dict()
    if isinstance(record, ProfiledTaskRecord):
        # Recompute only values this API inserted. An edited value is now explicit.
        for path, note in record.profile_defaults.items():
            fields = data if path == "segment" else data["constraints"]
            name = path.removeprefix("constraints.")
            if name in fields and fields[name] == note["value"]:
                fields[name] = None
    result = ProfiledTaskRecord.from_dict(data)
    if profile is None:
        return result
    if result.segment is not None:
        profile = _profile(result.segment)
    else:
        result.segment = profile["id"]
        result.profile_defaults["segment"] = {
            "value": result.segment,
            "profile_id": profile["id"],
            "synthetic": True,
            "assumption": "Сегмент задан синтетическим профилем, не историей клиента.",
        }
    for name, default in profile["defaults"].items():
        if getattr(result.constraints, name) is None:
            setattr(result.constraints, name, default["value"])
            result.profile_defaults[f"constraints.{name}"] = {
                **deepcopy(default),
                "profile_id": profile["id"],
                "synthetic": True,
            }
    return result


def _selected_params(candidate: dict[str, Any]) -> Iterator[dict[str, Any]]:
    sku = candidate.get("selected_sku")
    if sku is None:
        return
    for variant in candidate.get("variants") or ():
        if isinstance(variant, dict) and variant.get("sku") == sku:
            yield from (p for p in variant.get("params") or () if isinstance(p, dict))
            return


def _users(candidate: dict[str, Any]) -> int | None:
    value = candidate.get("users")
    constraints = candidate.get("constraints")
    if value is None and isinstance(constraints, dict):
        value = constraints.get("users")
    if value is None:
        for param in _selected_params(candidate):
            if param.get("name") == "К-во пользователей до":
                raw = str(param.get("value", ""))
                if raw.isdecimal():
                    value = int(raw)
    return value if type(value) is int and value > 0 else None


def _matches(candidate: dict[str, Any], preference: dict[str, Any]) -> bool:
    if "fields" in preference:
        text = " ".join(str(candidate.get(field, "")) for field in preference["fields"])
        return any(
            re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.IGNORECASE)
            for term in preference["terms"]
        )
    if "flag" in preference:
        evidence = candidate.get(preference["flag"])
        if (
            isinstance(evidence, dict)
            and evidence.get("value") is True
            and bool(evidence.get("source"))
        ):
            return True
        for param in _selected_params(candidate):
            value = str(param.get("value") or "").strip()
            if preference["flag"] == "russian_register":
                if param.get("name") == "Номер записи в реестре отечественного ПО" and re.search(
                    r"\d", value
                ):
                    return True
            elif param.get("name") == "Сертификаты и стандарты" and re.search(
                r"(?<!\w)ФСТЭК(?!\w)", value, re.IGNORECASE
            ):
                return True
        return False
    if "seats" in preference:
        users = _users(candidate)
        return users is not None and preference["seats"][0] <= users <= preference["seats"][1]
    return False


def _price(candidate: dict[str, Any]) -> float | None:
    value = candidate.get("price")
    if type(value) in (int, float) and isfinite(value) and value > 0:
        return value
    return None


def _suitability(candidate: dict[str, Any]) -> int:
    """Preserve explicit verdicts as the primary ordering, ahead of soft preferences."""
    for field in ("checks", "constraint_status"):
        if "conflict" in (candidate.get(field) or {}).values():
            return 2
    return 1 if candidate.get("relevant") is False else 0


def profile_bias(candidates: list[dict[str, Any]], profile_id: str | None) -> list[dict[str, Any]]:
    """Stable preference order on copies; only profile_reason may be added.

    Explicit conflicts and irrelevant cards follow suitable cards, retaining their own
    relative order. Preferences only reorder suitable cards. All verdicts/checks and
    scores survive unchanged. The verifier must still check unknown suitability. SMB
    price breaks preference ties, with unpriced items after priced items.
    """
    profile = _profile(profile_id)
    result = deepcopy(candidates)
    if profile is None:
        return result
    preferences = profile["preferences"]
    budget = next((p for p in preferences if p.get("price") == "lower"), None)
    prices = [_price(candidate) for candidate in result]
    max_price = max((price for price in prices if price is not None), default=None)
    has_unpriced = None in prices
    ranked = []
    for candidate, price in zip(result, prices, strict=True):
        suitability = _suitability(candidate)
        if suitability:
            ranked.append((suitability, 0, float("inf"), candidate))
            continue
        reasons = [p["reason"] for p in preferences if _matches(candidate, p)]
        score = len(reasons)
        if (
            budget
            and price is not None
            and ((max_price is not None and price < max_price) or has_unpriced)
        ):
            reasons.append(budget["reason"])
        if reasons:
            candidate["profile_reason"] = " ".join(reasons)
        price_key = price if budget and price is not None else float("inf")
        ranked.append((suitability, -score, price_key, candidate))
    ranked.sort(key=lambda item: item[:3])
    return [candidate for _, _, _, candidate in ranked]
