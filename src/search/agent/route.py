"""Deterministic simple/complex router in front of the agent loop; it never calls an LLM.

``route`` reads the query, the rules pipeline's understanding of it (``search.rank.search``)
and the rules' task record (``parse_task`` without a provider). A query is simple when the
rules recognised a product, family, category or vendor, typo, layout and transliteration
corrections included, and no complexity sign is present: the rules answer it. Any sign makes
it complex, and the agent answers it with the LLM:

- an exclusion: «кроме», «не», «без», «исключая»;
- a number of users or devices, a licence term or a budget;
- a comparison: «или», «vs», «сравни», «что лучше»;
- task wording: «нужно», «подберите», «защитить», «для офиса», «аналог», «вместо»;
- a named product the catalogue lacks;
- a query the rules did not understand;
- meaningful words left over after the recognised product, family, category or vendor
  (a platform, an edition the name lacks, «продление»...).

The signs were chosen on the dev splits only (main dev and B2B dev); docs/agent-router.md
gives the dev and test rates. A sign written inside the recognised name ('Microsoft Office
для дома и бизнеса', 'Dr.Web Security Space') belongs to that name and does not count.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from rapidfuzz import fuzz
from rapidfuzz.distance import OSA

from search.agent.contracts import TaskRecord
from search.normalize import compact, correct_layout, lemma, normalize, transliterate

SIMPLE = "simple"
COMPLEX = "complex"

# Sign code -> what the trace says about it.
SIGNS = {
    "exclusion": "исключение («кроме», «не», «без»)",
    "count": "число пользователей или устройств",
    "duration": "срок лицензии",
    "budget": "бюджет",
    "comparison": "сравнение («или», «vs», «сравни»)",
    "task": "формулировка задачи («нужно», «для офиса», «защитить»)",
    "absent": "названного товара нет в каталоге",
    "unknown": "правила не узнали товар, семейство, категорию или производителя",
    "leftover": "слова сверх узнанного",
}
_KINDS = {
    "product": "товар",
    "successor": "товар",
    "vendor": "производитель",
    "category": "категория",
}
_MECHANISMS = {
    "typo": "опечатка",
    "layout": "раскладка",
    "translit": "транслит",
    "slang": "сленг",
    "alias": "синоним",
    "former_name": "прежнее название",
    "morphology": "словоформа",
    "normalization": "написание",
}

_EXCLUSION = re.compile(
    r"(?<!\w)(?:кроме|не|без|исключая|за исключением|except|excluding|without|not)(?!\w)"
)
_COUNT = re.compile(
    r"\d+\s*(?:пк|пользовател\w*|сотрудник\w*|человек\w*|устройств\w*|компьютер\w*|"
    r"компов|ноутбук\w*|узл\w*|рабоч\w+\s+мест\w*|рабоч\w+\s+станци\w*|мест\w*|"
    r"users?|pcs?|devices?|seats?|computers?)(?!\w)"
)
_DURATION = re.compile(
    r"(?<!\w)(?:на\s+)?(?:\d+\s+|пол|два\s+|три\s+)?(?:год|года|лет|месяц\w*|мес|years?|months?)"
    r"(?!\w)"
)
_BUDGET = re.compile(
    r"(?<!\w)(?:бюджет\w*|дешевле|не дороже|недорог\w*|руб\w*|rub|рублей|\d+\s*тыс\w*)(?!\w)|₽"
)
_COMPARISON = re.compile(
    r"(?<!\w)(?:или|vs|versus|сравн\w*|compare|что лучше|лучше|чем отлича\w*|отличия)(?!\w)"
)
_TASK = re.compile(
    r"(?<!\w)(?:нужн\w*|нужен|надо|требуется|хоч\w*|хотим|ищем|ищу|подбер\w*|подобра\w*|"
    r"посовет\w*|помоги\w*|помочь|защит\w*|организ\w*|настро\w*|налад\w*|перейти|перевести|"
    r"переход\w*|замен\w*|аналог\w*|альтернатив\w*|вместо|похож\w*|"
    r"для\s+(?:офиса|компании|бизнеса|организации|предприяти\w*|сотрудник\w*|работы|дома|"
    r"школы|учебы|бухгалтер\w*|юрист\w*|дизайн\w*|разработ\w*|сервер\w*|администратор\w*|"
    r"удаленн\w*|удалённ\w*|видео\w*|защиты|печати|офисной)|"
    r"сделать|делать|хранить|подписывать|распозна\w*|обеспеч\w*|автоматиз\w*|чем\s+\w+|как\s+\w+|"
    r"need|protect|choose|recommend|alternative|instead)(?!\w)"
)
_PATTERNS = (
    ("exclusion", _EXCLUSION),
    ("count", _COUNT),
    ("duration", _DURATION),
    ("budget", _BUDGET),
    ("comparison", _COMPARISON),
    ("task", _TASK),
)
# Words that name nothing beyond the recognised entity: purchase terms, prepositions and
# conjunctions. A preposition opening a condition leaves that condition's own words over.
_GENERIC = frozenset(
    """
    купить куплю заказать закажу цена цены стоимость сколько стоит лицензия лицензию лицензии
    лицензий ключ программа программу программы по софт приложение официальный официальная
    скачать версия версии и в во на для с со от до под к a an the for of and to buy price
    license licence please купить цену
    """.split()
)


@dataclass(frozen=True)
class Route:
    """One routing decision: simple (rules answer) or complex (the agent answers)."""

    kind: str
    reason: str
    signs: tuple[str, ...] = ()
    recognised: tuple[str, ...] = ()

    @property
    def simple(self) -> bool:
        return self.kind == SIMPLE

    def note(self) -> str:
        if self.simple:
            return f"Маршрут: простой запрос — {self.reason}; отвечают правила, LLM не нужна."
        return f"Маршрут: сложный запрос — {self.reason}; запрос разбирает агент."

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "reason": self.reason,
            "signs": list(self.signs),
            "recognised": list(self.recognised),
        }


def _forms(word: str) -> set[str]:
    """The word as typed, its lemma, both keyboard layouts and both transliterations."""
    forms = {word, lemma(word), transliterate(word), transliterate(word, "en_to_ru")}
    for direction in ("ru_to_en", "en_to_ru"):
        converted = normalize(correct_layout(word, direction))
        forms.update(converted.split() if converted else ())
    return {form for form in forms if form}


def _entity_texts(entities: Iterable[Mapping[str, Any]], record: TaskRecord) -> list[str]:
    texts = []
    for entity in entities:
        for name in ("matched", "name", "family", "vendor"):
            value = entity.get(name)
            if isinstance(value, str) and value.strip():
                texts.append(normalize(value))
    texts += [normalize(vendor) for vendor in record.vendors_include if vendor.strip()]
    if record.family:
        texts.append(normalize(record.family))
    return list(dict.fromkeys(text for text in texts if text))


class _Names:
    """The words of the recognised names, in every form a query word is compared in."""

    def __init__(self, texts: list[str]):
        self.keys: set[str] = set()
        for text in texts:
            for word in text.split():
                self.keys |= {word, lemma(word), transliterate(word)}
        self.joined = "|".join(
            {compact(text) for text in texts} | {transliterate(compact(text)) for text in texts}
        )

    def explain(self, word: str) -> bool:
        """The word is part of a recognised name: as written, misspelt, joined or converted."""
        forms = _forms(word)
        if forms & self.keys or any(len(form) >= 3 and form in self.joined for form in forms):
            return True
        return any(
            (len(form) >= 4 and len(key) >= 4 and fuzz.ratio(form, key) >= 75)
            # One swap or edit in a short word: 'тмс линк' for 'МТС Линк'.
            or (len(form) == len(key) == 3 and OSA.distance(form, key) <= 1)
            for form in forms
            for key in self.keys
        )

    def _covered(self, word: str) -> bool:
        return (
            word in _GENERIC or (len(word) < 2 and not word.isdigit()) or self.explain(word)
        )

    def leftover(self, query: str) -> list[str]:
        """Query words that neither the recognised names explain nor are generic.

        Each whitespace-separated token is read as typed and in both keyboard layouts
        before normalization, since a layout turns letters into punctuation: 'rb,th' is
        'кибер'. The token counts when one of its readings is covered word by word.
        """
        left = []
        for token in query.split():
            readings = [normalize(token)]
            readings += [normalize(correct_layout(token, way)) for way in ("ru_to_en", "en_to_ru")]
            if not any(
                reading and all(self._covered(word) for word in reading.split())
                for reading in readings
            ):
                left += [word for word in readings[0].split() if not self._covered(word)]
        return left

    def sign(self, pattern: re.Pattern[str], text: str) -> str | None:
        """The first match of a sign whose words are not all words of a recognised name."""
        for match in pattern.finditer(text):
            words = [word for word in match[0].split() if word not in _GENERIC]
            if not words or not all(self.explain(word) for word in words):
                return match[0]
        return None


def _without_names(query: str, texts: list[str]) -> str:
    """The normalized query with every literally written recognised name taken out."""
    text = f" {normalize(query)} "
    for name in sorted(texts, key=len, reverse=True):
        text = text.replace(f" {name} ", "  ")
    return " ".join(text.split())


def _recognised(entities: list[Mapping[str, Any]], record: TaskRecord) -> list[str]:
    found = []
    for entity in entities:
        kind = _KINDS.get(str(entity.get("kind")))
        name = entity.get("name") or entity.get("vendor") or entity.get("matched")
        if kind is None or not name:
            continue
        mechanism = _MECHANISMS.get(str(entity.get("mechanism")))
        found.append(f"{kind} «{name}»" + (f" ({mechanism})" if mechanism else ""))
    if not found and record.intent == "product" and record.vendors_include:
        found.append(f"производитель «{record.vendors_include[0]}» (исправленный бренд)")
    return list(dict.fromkeys(found))


def route(query: str, understanding: Mapping[str, Any], record: TaskRecord) -> Route:
    """Decide whether the rules answer ``query`` or the agent does; the same inputs, the same route.

    ``understanding`` is the rules pipeline's ``understanding`` (``search.rank.search``),
    ``record`` the rules' own task record (``parse_task`` without a provider).
    """
    entities = [
        entity
        for entity in understanding.get("entities") or []
        if isinstance(entity, Mapping) and entity.get("kind") in _KINDS
    ]
    constraints = understanding.get("constraints") or {}
    recognised = _recognised(entities, record)
    texts = _entity_texts(entities, record)
    names = _Names(texts)
    signs: list[str] = []
    details: dict[str, str] = {}
    if constraints.get("excluded_entities") or record.vendors_exclude:
        signs.append("exclusion")
    if record.constraints.users or record.constraints.devices or constraints.get("users") or (
        constraints.get("devices")
    ):
        signs.append("count")
    if record.constraints.duration_months or constraints.get("duration_months"):
        signs.append("duration")
    if record.constraints.budget_rub:
        signs.append("budget")
    if record.intent == "comparison":
        signs.append("comparison")
    rest = _without_names(query, texts)
    for sign, pattern in _PATTERNS:
        if sign not in signs and (found := names.sign(pattern, rest)):
            signs.append(sign)
            details[sign] = found
    if constraints.get("unavailable_identity"):
        signs.append("absent")
        details["absent"] = str(constraints["unavailable_identity"])
    if not recognised:
        signs.append("unknown")
    elif not signs:
        # Words of a condition already named above are its own; only the rest count.
        left = names.leftover(query)
        if left:
            signs.append("leftover")
            details["leftover"] = " ".join(left)
    if not signs:
        return Route(SIMPLE, "правила узнали " + ", ".join(recognised), (), tuple(recognised))
    reasons = []
    for sign in signs:
        reason = SIGNS[sign]
        if sign in details:
            reason += f": «{details[sign]}»"
        reasons.append(reason)
    if recognised:
        reasons.append("правила узнали " + ", ".join(recognised))
    return Route(COMPLEX, "; ".join(reasons), tuple(signs), tuple(recognised))


def main(argv: list[str] | None = None) -> int:
    """Count the routes of the frozen main and B2B splits; print one JSON line per population.

    Dev: python -m search.agent.route --index data/index. Test splits are frozen: they need
    --final and are only measured, never inspected query by query (--details is dev only).
    """
    import argparse
    import json
    from collections import Counter
    from pathlib import Path

    from search import project_path
    from search.agent.evaluate import load_b2b
    from search.agent.loop import _rules_answer
    from search.agent.parse import parse_task
    from search.build import load_products
    from search.eval import corpus

    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--knowledge", type=Path, default=project_path("knowledge"))
    parser.add_argument("--queries", type=Path, default=project_path("data/eval/queries.csv"))
    parser.add_argument("--b2b", type=Path, default=project_path("data/eval/agent_b2b"))
    parser.add_argument("--split", choices=("dev", "test", "all"), default="dev")
    parser.add_argument("--final", action="store_true")
    parser.add_argument("--details", action="store_true", help="dev only: every query's route")
    args = parser.parse_args(argv)
    if args.split != "dev" and not args.final:
        parser.error("test splits are frozen; --final is required (never tune on test)")
    if args.details and args.split != "dev":
        parser.error("--details is for dev only")
    index = (args.index / "products.json").resolve(strict=True).parent
    products = load_products(index)
    main_rows, _ = corpus(args.queries)
    b2b_rows, _, _ = load_b2b(args.b2b)
    splits = ("dev", "test") if args.split == "all" else (args.split,)
    for name, rows in (("main", main_rows), ("b2b", b2b_rows)):
        for split in splits:
            population = [row for row in rows if row["split"] == split]
            kinds: Counter[str] = Counter()
            signs: Counter[str] = Counter()
            for row in population:
                record, _ = parse_task(row["query"], products, args.knowledge)
                response, _, _ = _rules_answer(
                    row["query"], products, record, index_dir=index, knowledge_dir=args.knowledge
                )
                decision = route(row["query"], response["understanding"], record)
                kinds[decision.kind] += 1
                signs.update(decision.signs)
                if args.details:
                    print(json.dumps({"query": row["query"], **decision.to_dict()},
                                     ensure_ascii=False))
            total = len(population)
            print(json.dumps({
                "dataset": name,
                "split": split,
                "queries": total,
                "simple": kinds[SIMPLE],
                "complex": kinds[COMPLEX],
                "complex_rate": kinds[COMPLEX] / total if total else None,
                "signs": dict(signs.most_common()),
            }, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
