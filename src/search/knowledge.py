"""Load directed, sourced vocabulary without flattening its relations."""

from copy import deepcopy
from datetime import date
from functools import lru_cache
from pathlib import Path

import yaml

from search import project_path

_REQUIRED = {
    "type",
    "source",
    "target",
    "direction",
    "source_url",
    "verified_on",
    "verified_by",
    "evidence_status",
    "scope",
    "note",
}
_RELATIONS = {
    "alias",
    "slang",
    "former_name",
    "successor",
    "alternative",
    "compatible_with",
    "complements",
}


@lru_cache(maxsize=16)
def _load(files: tuple) -> list[dict]:
    rows = []
    for filename, _, _ in files:
        with Path(filename).open(encoding="utf-8") as stream:
            try:
                data = yaml.safe_load(stream)
            except (yaml.YAMLError, ValueError) as error:
                # Timestamp construction can fail before record validation runs.
                raise ValueError(f"{filename}: invalid knowledge YAML: {error}") from error
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError(f"{filename}: expected schema_version 1")
        if not isinstance(data.get("entries"), list):
            raise ValueError(f"{filename}: entries must be a list")
        for row in data["entries"]:
            if not isinstance(row, dict) or _REQUIRED - row.keys():
                raise ValueError(f"{filename}: incomplete sourced knowledge entry")
            if any(not isinstance(row[field], str) or not row[field] for field in _REQUIRED):
                raise ValueError(f"{filename}: evidence fields must be nonempty strings")
            if "mechanism" in row and (
                not isinstance(row["mechanism"], str) or not row["mechanism"].strip()
            ):
                raise ValueError(f"{filename}: mechanism must be a nonempty string")
            if "vendor" in row and not isinstance(row["vendor"], str):
                raise ValueError(f"{filename}: vendor must be a string")
            if "product_keys" in row and (
                not isinstance(row["product_keys"], list)
                or any(not isinstance(key, str) or not key.strip() for key in row["product_keys"])
            ):
                raise ValueError(f"{filename}: product_keys must be a list of nonempty string keys")
            if row["type"] not in _RELATIONS or row["direction"] != "source_to_target":
                raise ValueError(f"{filename}: unsupported relation or direction")
            try:
                date.fromisoformat(row["verified_on"])
            except ValueError as error:
                raise ValueError(f"{filename}: invalid verified_on date") from error
            namespace, separator, identity = row["target"].partition(":")
            if (
                namespace not in {"group", "vendor", "family", "category"}
                or not separator
                or not identity.strip()
            ):
                raise ValueError(f"{filename}: untyped target or empty target identity")
            rows.append(row)
    return rows


def load_knowledge(knowledge_dir: str | Path = "knowledge") -> list[dict]:
    """Read aliases/intents only, retaining all scope and evidence fields."""
    directory = project_path(knowledge_dir)
    if not directory.is_dir():
        raise FileNotFoundError(directory)
    files = tuple(
        (str(path), path.stat().st_mtime_ns, path.stat().st_size)
        for name in ("aliases.yaml", "intents.yaml")
        if (path := directory / name).is_file()
    )
    return deepcopy(_load(files))


def mechanism(row: dict) -> str:
    if row["type"] != "alias":
        return row["type"]
    value = row.get("mechanism", "alias")
    return "translit" if value == "transliteration" else value


def evidence(row: dict) -> dict:
    """Translate field names to the shared runtime evidence contract."""
    return {
        "source": "каталог" if row["source_url"] == "catalog" else row["source_url"],
        "date": row["verified_on"],
        "verified_by": row["verified_by"],
        "relation": row["type"],
        "from": row["source"],
        "to": row["target"],
        **{
            key: row[key]
            for key in ("scope", "evidence_status", "note", "effective_on")
            if key in row
        },
    }
