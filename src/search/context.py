"""Optional fictional procurement preferences; query evidence retains precedence."""

from collections.abc import Sequence
from copy import deepcopy
from itertools import groupby
from pathlib import Path

import yaml

from search import project_path
from search.agent import profiles as agent_profiles
from search.models import Product, Variant

_FIELDS = {"schema_version", "id", "label", "synthetic", "preferred_os", "users", "devices"}
# Agent profile default (TaskRecord constraint) -> context preference of the same meaning.
_DEFAULTS = {"users": "users", "devices": "devices", "os": "preferred_os"}
_OS = {"Windows", "Linux", "Astra Linux", "macOS", "Android", "РЕД ОС"}
_LABELS = {"os": "ОС", "users": "пользователи", "devices": "устройства"}
_VERDICTS = {
    "match": "подтверждено данными выбранного SKU",
    "conflict": "противоречит данным выбранного SKU",
    "unknown": "данных выбранного SKU недостаточно",
}
_LIMITS = [
    "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
    "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
    "Данные каталога об ОС не являются сертификатом совместимости.",
]


def _validate_profile(profile: dict) -> None:
    if not isinstance(profile, dict) or set(profile) - _FIELDS:
        raise ValueError("Profile must contain only the documented synthetic scenario fields")
    if (
        type(profile.get("schema_version")) is not int
        or profile["schema_version"] != 1
        or profile.get("synthetic") is not True
        or any(
            not isinstance(profile.get(key), str) or not profile[key].strip()
            for key in ("id", "label")
        )
    ):
        raise ValueError("Profile requires schema_version=1, id, label and synthetic=true")
    for key in ("users", "devices"):
        if key in profile and (type(profile[key]) is not int or profile[key] <= 0):
            raise ValueError(f"{key} must be a positive integer")
    if "preferred_os" in profile:
        systems = profile["preferred_os"]
        if (
            not isinstance(systems, list)
            or not systems
            or any(not isinstance(value, str) or value not in _OS for value in systems)
        ):
            raise ValueError("preferred_os must be a nonempty list of supported OS names")


def _context_profile(key: object, profile: object) -> dict:
    if (
        not isinstance(key, str)
        or not isinstance(profile, dict)
        or profile.get("id") != key
        or profile.get("synthetic") is not True
        or not isinstance(profile.get("label"), str)
        or not profile["label"].strip()
        or not isinstance(profile.get("defaults"), dict)
    ):
        raise ValueError(
            f"Profile {key!r} requires a matching id, a label, synthetic: true and defaults"
        )
    result = {"schema_version": 1, "id": key, "label": profile["label"], "synthetic": True}
    for name, default in profile["defaults"].items():
        if not isinstance(default, dict) or "value" not in default:
            raise ValueError(f"Profile {key!r} default {name!r} requires a value")
        value = deepcopy(default["value"])
        # A default without context semantics keeps its name: apply_context rejects it.
        result[_DEFAULTS.get(name, name)] = [value] if name == "os" else value
    return result


def load_profiles(path: str | Path | None = None) -> dict[str, dict]:
    """Return the synthetic profiles as apply_context profiles, keyed by id in file order.

    The one registry is knowledge/agent_profiles.yaml, read by the agent's own loader,
    so /search?context= and the agent page share ids, labels and defaults. ``path``
    reads another file of that shape (tests, deployments), through search.project_path.
    Defaults users, devices and os become the users, devices and preferred_os
    preferences; the agent's ordering preferences (vendors, registry, price) have no
    context semantics here. apply_context validates the mapped values when a profile is
    selected. A malformed registry raises ValueError; an unreadable file, OSError.
    """
    try:
        if path is None:
            registry = agent_profiles.load_profiles()
        else:
            with project_path(path).open(encoding="utf-8") as stream:
                registry = yaml.safe_load(stream)
    except yaml.YAMLError as error:
        raise ValueError(f"Malformed synthetic profile registry: {error}") from error
    if not isinstance(registry, dict) or not registry:
        raise ValueError("Expected a nonempty mapping of synthetic profiles")
    return {key: _context_profile(key, profile) for key, profile in registry.items()}


def _selected_variant(card: dict, catalogue: dict[str, Product]) -> Variant | None:
    product = catalogue.get(card.get("product_key"))
    if product is None:
        return None
    for variant in product.variants:
        if variant.sku != card.get("selected_sku"):
            continue
        # Bind proof to the actual displayed SKU, not a different variant in its family.
        if (
            variant.to_dict() in card.get("variants", [])
            and card.get("price") == variant.price
            and card.get("url") == variant.url
        ):
            return variant
    return None


def _signature(card: dict, variant: Variant | None, constraints: dict) -> tuple:
    from search.rank import _constraint_status

    hard_status = (
        _constraint_status(variant, constraints)
        if variant is not None
        else {key: "unknown" for key in constraints}
    )
    return (
        card.get("relevant"),
        card.get("section"),
        card.get("relation"),
        tuple(sorted(card.get("constraint_status", {}).items())),
        tuple(sorted(hard_status.items())),
        tuple(
            sorted(
                (key, value)
                for key, value in card.get("score_components", {}).items()
                if key not in {"availability", "known_price"}
            )
        ),
    )


def apply_context(response: dict, products: Sequence[Product], profile: dict | None = None) -> dict:
    """Copy a completed response and optionally order peers by synthetic preferences.

    Explicit query constraints override matching profile dimensions. Selected SKUs
    stay fixed, so existing commercial and relationship claims keep their bindings.
    Invalid profiles raise ValueError. See docs/context-contract.md for the schema.
    """
    if profile is None:
        return deepcopy(response)
    _validate_profile(profile)
    from search.rank import _constraint_status

    result = deepcopy(response)
    constraints = result.get("understanding", {}).get("constraints", {})
    preferences = {
        ("os" if key == "preferred_os" else key): deepcopy(profile[key])
        for key in ("preferred_os", "users", "devices")
        if key in profile
    }
    applied = {key: value for key, value in preferences.items() if key not in constraints}
    ignored = {
        key: {"value": value, "reason": "explicit_query"}
        for key, value in preferences.items()
        if key in constraints
    }
    result["context"] = {
        "profile_id": profile["id"],
        "label": profile["label"],
        "synthetic": True,
        "applied_preferences": applied,
        "ignored_preferences": ignored,
        "limits": list(_LIMITS),
    }
    catalogue = {product.product_key: product for product in products}
    for field in ("results", "recommendations"):
        evaluated = []
        for card in result.get(field, []):
            variant = _selected_variant(card, catalogue)
            status = (
                _constraint_status(variant, applied)
                if variant is not None
                else {key: "unknown" for key in applied}
            )
            card["context_status"] = status
            card["context_evidence"] = (
                {
                    "source": "каталог",
                    "product_key": card["product_key"],
                    "sku": variant.sku,
                    "name": variant.name,
                    "description": variant.description,
                    "params": deepcopy(variant.params),
                }
                if variant is not None and applied
                else {}
            )
            details = [
                f"{_LABELS[key]}: {', '.join(applied[key]) if key == 'os' else applied[key]}"
                f" — {_VERDICTS[verdict]}"
                for key, verdict in status.items()
            ]
            card["context_explanation"] = (
                f"Синтетический контекст «{profile['label']}». "
                + ("; ".join(details) + ". " if details else "Нет дополнительных предпочтений. ")
                + ("Явные условия запроса имеют приоритет. " if ignored else "")
                + "Оценка по каталогу, без утверждения сертифицированной совместимости."
            )
            evaluated.append((_signature(card, variant, constraints), card))
        ordered = []
        for _, peers in groupby(evaluated, key=lambda item: item[0]):
            cards = [card for _, card in peers]
            cards.sort(
                key=lambda card: (
                    list(card["context_status"].values()).count("conflict"),
                    list(card["context_status"].values()).count("unknown"),
                )
            )
            ordered.extend(cards)
        if field in result:
            result[field] = ordered
    return result
