"""JSON contracts shared by feed, query understanding, ranking and API code."""

from copy import deepcopy
from dataclasses import asdict, dataclass, field
from math import isfinite
from typing import Any, Self, TypedDict


class Parameter(TypedDict):
    name: str
    value: str
    unit: str | None


def _check_price(value: float | None, name: str) -> None:
    if value is not None and (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"{name} must be a finite positive number or None")


@dataclass
class Category:
    id: str
    name: str
    parent_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        return cls(**deepcopy(data))


@dataclass
class Variant:
    sku: str
    name: str
    url: str
    price: float | None = None
    oldprice: float | None = None
    currency: str = "RUR"
    available: bool = False
    params: list[Parameter] = field(default_factory=list)
    picture: str | None = None
    vendor_code: str | None = None
    description: str = ""
    raw_fields: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _check_price(self.price, "price")
        _check_price(self.oldprice, "oldprice")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        return cls(**deepcopy(data))

    @classmethod
    def _from_owned_dict(cls, data: dict[str, Any]) -> Self:
        """Adopt nested containers of a mapping only the caller holds; see Product."""
        return cls(**data)


@dataclass
class Product:
    product_key: str
    name: str
    vendor: str = ""
    vendor_url: str | None = None
    category_ids: list[str] = field(default_factory=list)
    category_path: list[str] = field(default_factory=list)
    product_type: str = "софт"
    variants: list[Variant] = field(default_factory=list)
    min_price: float | None = None
    available: bool = False
    picture: str | None = None
    description: str = ""
    raw_fields: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _check_price(self.min_price, "min_price")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        # Each variant owns its copy; do not also copy its tree with the product fields.
        fields = deepcopy({key: value for key, value in data.items() if key != "variants"})
        fields["variants"] = [Variant.from_dict(v) for v in data.get("variants", [])]
        return cls(**fields)

    @classmethod
    def _from_owned_dict(cls, data: dict[str, Any]) -> Self:
        """Trusted no-copy from_dict for freshly decoded JSON that no one else references.

        Validation, defaults, unknown-field rejection and error order match from_dict,
        but the instance adopts the input's nested containers; never reuse the input.
        """
        fields = {key: value for key, value in data.items() if key != "variants"}
        fields["variants"] = [Variant._from_owned_dict(v) for v in data.get("variants", [])]
        return cls(**fields)


@dataclass
class QueryUnderstanding:
    normalized: str
    intent: str = "unknown"
    entities: list[dict[str, Any]] = field(default_factory=list)
    constraints: dict[str, Any] = field(default_factory=dict)
    mechanisms: list[str] = field(default_factory=list)
    sources: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        return cls(**deepcopy(data))
