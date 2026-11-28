"""Agent loop: strategy by intent over the catalogue tools, verified cards, a kit and a trace.

``agent_search`` parses the query (rules fast path or one LLM call), applies the answers to
clarifying questions and then a synthetic profile, and runs at most ``max_rounds`` tool rounds.
Each round ends with the deterministic verifier, which decides whether another, broader round
is needed; the final candidate list gets at most one LLM judge batch, so a request makes at
most two sequential LLM calls (parse and judge). When the judge rejects the named product,
a further round finds its analogs with the rules only; the judge's rejections stand. Every
LLM result the provider returns is counted once, so the trace's tokens and roubles are the
request's own.

By default a wall budget bounds the request: what starts late is skipped and an LLM call
gets only what is left of it. The deterministic mode, for recording and replaying demo
answers, has no budget: the same query, catalogue and provider answers always lead to the
same sequence of LLM prompts, however long each call takes. Latency is measured either way.
"""

import os
import re
import threading
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from math import inf
from pathlib import Path
from time import perf_counter
from typing import Any

from search.agent.bundle import build_bundle
from search.agent.clarify import apply_answers, clarifying_questions
from search.agent.contracts import (
    AgentCard,
    AgentResult,
    AgentTrace,
    Constraints,
    LLMError,
    LLMResult,
    Provider,
    Rejection,
    TaskRecord,
    ToolCall,
)
from search.agent.llm import cost_rub
from search.agent.parse import parse_task, provider_identity
from search.agent.profiles import apply_profile, load_profiles, profile_bias
from search.agent.route import _EXCLUSION, Route, _Names, route
from search.agent.tools import CatalogTools, vendor_matches
from search.agent.verify import _excluded_brand, verify
from search.models import Product
from search.normalize import normalize
from search.rank import search as rules_search

# The whole request: after it no round and no LLM call starts.
WALL_BUDGET_S = 4.0
PARSE_TIMEOUT_S = 3.0
# A judge batch shorter than this cannot finish; it is skipped rather than started.
JUDGE_MIN_S = 1.0
# Kept free after the judge for the cards and the trace.
_FINISH_RESERVE_S = 0.25
# A new round, kit or SKU selection starts only with this much of the budget left.
_ROUND_MIN_S = 0.3
# The provider enforces its timeout itself; this grace only bounds one that does not.
_GRACE_S = 0.1
# Deterministic mode: every LLM call gets this timeout, however long the request has run.
# The provider's own configured timeout is the one that normally binds; this only bounds a
# provider without one.
DETERMINISTIC_TIMEOUT_S = 120.0
_SEARCH_LIMIT = 12
_COMPARE_LIMIT = 4
_SKU_LIMIT = 12
_ANALOG_SEEDS = 2
_MAX_CARDS = 4
_MAX_EXACT = 2
_KIT_LIMIT = 5
_KIT_SECTION = "Готовый комплект"
_GROUPS = ("primary", "analog", "upsell")
_YEAR = re.compile(r"(?:19|20)\d{2}")
# Words that open the qualifier a broader query drops: 'на 10 пользователей', 'для Astra Linux'.
_QUALIFIERS = frozenset("на для под с со до от по в во без for with on under without".split())
_SUGGESTION = (
    "Уточните запрос: назовите товар, категорию или задачу, например «антивирус для Astra "
    "Linux на 10 ПК» или «Kaspersky Small Office Security»."
)


class _Meter:
    """The caller's provider behind the wall budget, keeping every LLMResult it returns.

    Each call's timeout is clamped to what is left before ``deadline`` and is enforced
    here too, so a provider that ignores its timeout cannot stall the loop. A call with
    less than ``min_s`` left is not started. Results that arrive after ``close`` (from an
    abandoned call) belong to no trace and are not counted. The wrapped provider's cache
    identity is forwarded, so parse answers cached for it are reused through this wrapper.
    With ``wait_s`` (deterministic mode) neither the deadline nor the caller's timeout
    applies: every call gets ``wait_s``, until the wrapper is stopped.
    """

    def __init__(self, inner: Provider, deadline: float, *, wait_s: float | None = None):
        self.inner = inner
        self.name = getattr(inner, "name", "provider")
        self.model = getattr(inner, "model", "")
        # None (e.g. a recording replay provider) opts this wrapper out of the cache too.
        self.cache_identity = provider_identity(inner)
        self.deadline = deadline
        self.wait_s = wait_s
        self.min_s = 0.0
        self.phase = "parse"
        self._lock = threading.Lock()
        self._open = True
        self._results: list[tuple[str, LLMResult]] = []
        self._failures: list[tuple[str, str]] = []

    def complete_json(
        self, *, system: str, user: str, schema: dict[str, Any], timeout_s: float
    ) -> LLMResult:
        phase = self.phase
        if self.wait_s is not None:
            timeout = self.wait_s
        else:
            timeout = min(float(timeout_s), self.deadline - perf_counter())
            if timeout <= 0 or timeout < self.min_s:
                self._fail(phase, "не осталось времени в бюджете запроса, LLM не вызывалась")
                raise LLMError("no wall budget left for an LLM call")
        outcome: dict[str, Any] = {}

        def run() -> None:
            try:
                outcome["result"] = self.inner.complete_json(
                    system=system, user=user, schema=schema, timeout_s=timeout
                )
            except Exception as error:  # Re-raised in the caller's thread.
                outcome["error"] = error

        # A daemon thread: an abandoned provider call never blocks interpreter exit.
        worker = threading.Thread(target=run, name="agent-loop-llm", daemon=True)
        worker.start()
        worker.join(timeout + _GRACE_S)
        if worker.is_alive():
            self._fail(phase, f"LLM не ответила за {timeout:.1f} с")
            raise LLMError(f"provider did not answer within {timeout:.1f} s")
        if "error" in outcome:
            error = outcome["error"]
            self._fail(phase, f"{type(error).__name__}: {error}")
            raise error
        result = outcome.get("result")
        if not isinstance(result, LLMResult):
            self._fail(phase, "провайдер вернул не LLMResult")
            raise LLMError(f"provider returned {type(result).__name__}, not LLMResult")
        with self._lock:
            if self._open:
                self._results.append((phase, result))
        return result

    def _fail(self, phase: str, message: str) -> None:
        with self._lock:
            if self._open:
                self._failures.append((phase, message))

    def answered(self, phase: str) -> bool:
        """Whether a call of this phase returned a result that counts."""
        with self._lock:
            return any(name == phase for name, _ in self._results)

    def close(self) -> tuple[list[tuple[str, LLMResult]], list[tuple[str, str]]]:
        """Stop counting and return the (phase, result) and (phase, failure) lists."""
        with self._lock:
            self._open = False
            return list(self._results), list(self._failures)


def _requirements(record: TaskRecord) -> dict[str, Any]:
    """select_sku requirements: every stated constraint plus edition and version.

    The record has one version field; a year there ('2019') is the core's ``year``.
    """
    requirements = {k: v for k, v in record.constraints.to_dict().items() if v is not None}
    if record.edition:
        requirements["edition"] = record.edition
    if record.version:
        version = record.version.strip()
        requirements["year" if _YEAR.fullmatch(version) else "version"] = version
    return requirements


def _own_requirements(requirements: Mapping[str, Any]) -> dict[str, Any]:
    """An analog or companion is another product: the requested identity is not its own.

    Edition and version describe the product asked for; the verifier still lists them as
    unchecked for analogs. Seats, devices, term, OS, licence type and budget still apply.
    """
    return {k: v for k, v in requirements.items() if k not in {"edition", "version", "year"}}


def _record_checks(checks: Mapping[str, str], requirements: Mapping[str, Any]) -> dict[str, str]:
    """Checks named as the record names them: a year requirement is its version."""
    checks = dict(checks)
    if "year" in requirements and "year" in checks:
        checks["version"] = checks.pop("year")
    return checks


def _broaden(query: str) -> str | None:
    """Drop the narrowest qualifier: the last prepositional clause, else the last word."""
    words = query.split()
    if len(words) < 2:
        return None
    for index in range(len(words) - 1, 0, -1):
        if words[index].casefold() in _QUALIFIERS:
            return " ".join(words[:index])
    return " ".join(words[:-1])


def _interleave(batches: Sequence[Sequence[Any]]) -> list[Any]:
    """First result of every batch, then every second one, and so on."""
    merged = []
    for rank in range(max((len(batch) for batch in batches), default=0)):
        merged += [batch[rank] for batch in batches if rank < len(batch)]
    return merged


def _difference(title: str, asked: str, query: str | None, reason: str) -> list[str]:
    """Honest wording for a search result shown in place of an absent or rejected product."""
    lines = [
        f"Отличие от запрошенного: это «{title}», другой товар каталога, а не «{asked}»; "
        "эквивалентность не подтверждена — сравните функции, платформу и условия лицензии."
    ]
    if query or reason:
        found = f"Найден по запросу «{query}»." if query else ""
        lines.append(" ".join(part for part in (found, reason) if part))
    return lines


def _distinct_vendors(names: Iterable[str], knowledge_dir: str | Path) -> list[str]:
    """One label per vendor identity: alternate spellings of one vendor count once."""
    distinct: list[str] = []
    for name in names:
        if not any(vendor_matches(name, seen, knowledge_dir=knowledge_dir) for seen in distinct):
            distinct.append(name)
    return distinct


class _Run:
    """Candidates, cards and trace notes of one agent_search call.

    Candidates keep the batch (one tool call's results) and round they came from. The
    verifier sees each round's candidates after the earlier rounds', so a broader round
    only fills free slots; within a round, search results, then analogs, then cross-sell
    and kit items. Within each group and round the batches are interleaved, each in the
    synthetic profile's order, so a profile changes the choice within every need rather
    than the needs.
    """

    def __init__(
        self,
        record: TaskRecord,
        tools: CatalogTools,
        *,
        knowledge_dir: str | Path,
        deadline: float,
        notes: list[str],
    ):
        self.record = record
        self.tools = tools
        self.knowledge_dir = knowledge_dir
        self.deadline = deadline
        self.notes = notes
        self.requirements = _requirements(record)
        self.queries = list(
            dict.fromkeys(query.strip() for query in record.search_queries if query.strip())
        ) or [record.family or record.category or record.query]
        self.items: dict[str, dict[str, Any]] = {}
        self.batches: list[tuple[str, int, list[str]]] = []
        self.searched: set[str] = set()
        self.expanded: set[str] = set()
        self.skus: set[str] = set()
        self.cards: list[AgentCard] = []
        self.rejected: list[Rejection] = []
        self.kit: list[dict] = []
        self.rounds = 0
        self.checked = 0  # candidates given to the last verification
        self.unchecked = False  # candidates added since the last verification
        self.profile_reasons: dict[str, str] = {}  # card key -> synthetic profile's reason
        # Products the LLM judge rejected: they never return as candidates.
        self.vetoed: dict[str, Rejection] = {}
        # The product a product-intent query names; alternatives are explained against it.
        self.asked: str | None = None
        self._excluded: dict[str, bool] = {}

    def left(self) -> float:
        # Infinite in deterministic mode: every check of the time left passes.
        return self.deadline - perf_counter()

    def can_start(self, what: str) -> bool:
        if self.left() >= _ROUND_MIN_S:
            return True
        self.notes.append(
            f"Бюджет {WALL_BUDGET_S:g} с исчерпан: {what} не начат, показано найденное."
        )
        return False

    def includes(self) -> list[str]:
        """Requested vendors as a search filter: only for category and task searches.

        A product or comparison query already names what it wants, and the verifier
        rejects an exact match from any other vendor. As a filter, the vendor would make
        search_catalog widen its ranking until the limit fills with that vendor's other,
        unrelated products: five full-catalogue rankings for one named product.
        """
        if self.record.intent in {"category", "task"}:
            return list(self.record.vendors_include)
        return []

    def filters(self) -> dict[str, list[str]]:
        filters = {}
        if self.includes():
            filters["vendors_include"] = self.includes()
        if self.record.vendors_exclude:
            filters["vendors_exclude"] = list(self.record.vendors_exclude)
        return filters

    def excluded(self, item: Mapping[str, Any]) -> bool:
        vendor = str(item.get("vendor") or "")
        if vendor not in self._excluded:
            self._excluded[vendor] = any(
                vendor_matches(vendor, name, knowledge_dir=self.knowledge_dir)
                for name in self.record.vendors_exclude
            )
        return self._excluded[vendor]

    def search(self, query: str, limit: int = _SEARCH_LIMIT) -> list[dict]:
        self.searched.add(query.casefold())
        found = self.tools.search_catalog(query, self.filters(), limit)
        return [{**item, "found_by": query} for item in found]

    def searches(self, queries: Sequence[str], limit: int = _SEARCH_LIMIT) -> Iterable[list[dict]]:
        """Each query's results; after the first, only while the wall budget lasts."""
        for index, query in enumerate(queries):
            if index and self.left() < _ROUND_MIN_S:
                skipped = ", ".join(f"«{q}»" for q in queries[index:])
                self.notes.append(
                    f"Бюджет {WALL_BUDGET_S:g} с исчерпан: запросы {skipped} пропущены."
                )
                return
            yield self.search(query, limit)

    def reveal_exclusions(self) -> None:
        """Search the first query once without the exclusion, so its removals are visible.

        The excluded vendors' products then reach the verifier, which rejects them with
        excluded_vendor: the trace shows what the exclusion removed, not only its absence.
        """
        if not self.record.vendors_exclude:
            return
        if self.left() < _ROUND_MIN_S:
            self.notes.append("Бюджет исчерпан: отклонённые исключением товары не показаны.")
            return
        include = self.includes()
        filters = {"vendors_include": include} if include else None
        found = self.tools.search_catalog(self.queries[0], filters, _SEARCH_LIMIT)
        self.add([item for item in found if self.excluded(item)], "primary")

    def add(self, items: Iterable[dict], group: str, role_hint: str | None = None) -> int:
        """Keep the new candidates of one tool call as a batch; return how many were new.

        A product seen before keeps its first appearance, unless that was only search
        padding (relevant False) and this tool has evidence for it, e.g. as an analog.
        A product the LLM judge rejected never returns.
        """
        keys = []
        for item in items:
            key = item.get("product_key")
            if not isinstance(key, str) or key in self.vetoed:
                continue
            if key in self.items:
                if self.items[key].get("relevant") is not False or item.get("relevant") is False:
                    continue
                for _, _, batch in self.batches:
                    if key in batch:
                        batch.remove(key)
                self.skus.discard(key)
            candidate = dict(item)
            candidate["checks"] = _record_checks(candidate.get("checks") or {}, self.requirements)
            if role_hint:
                candidate["role_hint"] = role_hint
            self.items[key] = candidate
            keys.append(key)
        if keys:
            self.batches.append((group, self.rounds, keys))
            self.unchecked = True
        return len(keys)

    def candidates(self) -> list[dict[str, Any]]:
        # Without a segment the profile order is the batch's own order; skip its copies.
        segment = self.record.segment
        ordered = []
        for number in sorted({n for _, n, _ in self.batches}):
            for group in _GROUPS:
                batches = [
                    [self.items[key] for key in keys if key not in self.vetoed]
                    for g, n, keys in self.batches
                    if g == group and n == number
                ]
                if segment is not None:
                    batches = [profile_bias(batch, segment) for batch in batches]
                ordered += _interleave(batches)
        return ordered

    def seeds(self) -> list[str]:
        """What the query meant: relevant search results, even rejected ones, not yet expanded.

        In candidate order (by round, the search queries interleaved), but including the
        products the verifier or the judge rejected: their analogs are what is wanted.
        """
        ordered = []
        for number in sorted({n for g, n, _ in self.batches if g == "primary"}):
            ordered += _interleave(
                [keys for g, n, keys in self.batches if g == "primary" and n == number]
            )
        return [
            key
            for key in ordered
            if self.items[key].get("role_hint") is None
            and self.items[key].get("relevant") is not False
            and key not in self.expanded
        ][:_ANALOG_SEEDS]

    def select_skus(self, order: Sequence[Mapping[str, Any]], *, best: bool) -> bool:
        """Select the SKU of leading eligible candidates for the record's requirements.

        Padding and excluded vendors are left to the verifier. Without requirements the
        search card's own SKU stands, and ``best`` selects for the leading match only.
        Returns whether any SKU changed.
        """
        if not self.requirements and not (best and not self.skus):
            return False
        calls = 0
        changed = False
        for candidate in order:
            key = candidate["product_key"]
            item = self.items[key]
            if key in self.skus or item.get("relevant") is False or self.excluded(item):
                continue
            if calls >= (_SKU_LIMIT if self.requirements else 1) or self.left() < _ROUND_MIN_S:
                break
            requirements = self.requirements
            if item.get("role_hint") is not None:
                requirements = _own_requirements(requirements)
            self.skus.add(key)
            calls += 1
            changed |= self._merge(item, self.tools.select_sku(key, requirements))
        return changed

    def _merge(self, item: dict[str, Any], selected: Mapping[str, Any]) -> bool:
        if selected.get("sku") is None:
            return False  # No variant: the card keeps its SKU, its unknown checks stay unknown.
        # Checks belong to one SKU: the card's own only survive when the SKU is the same.
        same = selected["sku"] == item.get("selected_sku")
        checks = (
            {**(item.get("checks") or {}), **selected["checks"]}
            if same
            else dict(selected["checks"])
        )
        item.update(
            sku=selected["sku"],
            selected_sku=selected["sku"],
            price=selected["price"],
            currency=selected["currency"],
            url=selected["url"] or item.get("url"),
            checks=_record_checks(checks, self.requirements),
        )
        return True

    def check(
        self, provider: Provider | None = None, *, max_exact: int = _MAX_EXACT, best: bool = False
    ) -> None:
        """Select SKUs in profile order, recheck that order, then verify every candidate.

        Without a judge, an unchanged candidate list keeps its last verification.
        """
        if provider is None and not self.unchecked:
            return
        self.unchecked = False
        order = self.candidates()
        if self.select_skus(order, best=best):
            # Selected SKUs change prices and seat counts, which the profile order reads.
            order = self.candidates()
        started = perf_counter()
        cards, rejected = verify(
            self.record, order, provider=provider, max_cards=_MAX_CARDS, max_exact=max_exact
        )
        self.tools.calls.append(
            ToolCall(
                "verify",
                {"candidates": len(order), "judge": provider is not None},
                len(cards),
                (perf_counter() - started) * 1000,
            )
        )
        # AgentCard has no place for these candidate fields: keep them in the explanations.
        by_key = {item["product_key"]: item for item in order}
        # Without an exact card, every search result shown stands in for the named product.
        fallback = self.asked is not None and not any(card.role == "exact" for card in cards)
        self.profile_reasons = {}
        for card in cards:
            item = by_key.get(card.product_key, {})
            reason = str(item.get("reason") or "").strip()
            if item.get("role_hint") == "analog" and reason:
                card.reasons.append("Отличие от запрошенного: " + reason)
            if item.get("section") == _KIT_SECTION and reason:
                card.reasons.append("Из готового комплекта: " + reason)
            if fallback and item.get("role_hint") is None and item.get("section") != _KIT_SECTION:
                card.reasons += _difference(card.title, self.asked, item.get("found_by"), reason)
            if item.get("profile_reason"):
                card.reasons.append(str(item["profile_reason"]))
                self.profile_reasons[card.product_key] = str(item["profile_reason"])
        # Exact matches lead; the rest keep the verifier's (round, then group) order.
        self.cards = sorted(cards, key=lambda card: card.role != "exact")
        shown = {rejection.product_key for rejection in rejected}
        self.rejected = rejected + [r for key, r in self.vetoed.items() if key not in shown]
        self.checked = len(order)

    def judge(self, provider: Provider, *, max_exact: int) -> list[Rejection]:
        """The one judge batch over the verified candidates; its rejections become vetoes.

        A rejection the deterministic checks of the same candidates did not make is the
        judge's: that product stays rejected in every later, deterministic verification.
        """
        self.check(max_exact=max_exact)
        before = {rejection.product_key for rejection in self.rejected}
        self.check(provider, max_exact=max_exact)
        vetoes = [r for r in self.rejected if r.product_key not in before | self.vetoed.keys()]
        self.vetoed.update((rejection.product_key, rejection) for rejection in vetoes)
        return vetoes

    def exact(self) -> list[str]:
        return [card.product_key for card in self.cards if card.role == "exact"]

    def broader_queries(self) -> list[str]:
        """Each last query without its narrowest qualifier, then the category and family."""
        proposals = [_broaden(query) for query in self.queries]
        proposals += [self.record.category, self.record.family]
        queries = []
        for query in proposals:
            if query and query.strip() and query.strip().casefold() not in self.searched:
                queries.append(query.strip())
                self.searched.add(query.strip().casefold())
        if queries:
            self.queries = queries
        return queries


def _product(run: _Run, max_rounds: int) -> None:
    """The named product with its SKU, analogs at once when it is absent, cross-sell after."""
    run.rounds = 1
    run.asked = run.record.family or run.queries[0]
    for found in run.searches(run.queries):
        run.add(found, "primary")
    run.reveal_exclusions()
    run.check(best=True)
    seeds: list[str] = []
    if not run.exact():
        seeds = _analogs(run)
        if not seeds:
            run.notes.append(f"«{run.asked}» в каталоге не найден: поиск не дал точных совпадений.")
    anchors = run.exact() or seeds
    if anchors and len(run.cards) < _MAX_CARDS:
        run.add(run.tools.cross_sell(anchors), "upsell", "upsell")
    run.check()
    _broaden_product(run, max_rounds)


def _analogs(run: _Run) -> list[str]:
    """Analogs of what the query meant, at once; returns the products they stand in for."""
    seeds = run.seeds()
    if seeds:
        run.notes.append(
            f"Подходящего «{run.asked}» в каталоге нет или он не прошёл проверку: сразу "
            "показаны аналоги, отличия указаны в карточках."
        )
        for key in seeds:
            run.expanded.add(key)
            run.add(run.tools.find_analogs(key), "analog", "analog")
    return seeds


def _broaden_product(run: _Run, max_rounds: int) -> None:
    """While nothing suitable is left, broader searches; their results are alternatives."""
    while not run.cards and run.rounds < max_rounds and run.can_start("следующий раунд"):
        queries = run.broader_queries()
        if not queries:
            break
        run.rounds += 1
        run.notes.append(f"Раунд {run.rounds}: ничего не подошло, расширенные запросы {queries}.")
        for found in run.searches(queries):
            run.add(found, "primary")
        run.check()


def _recover_product(run: _Run, max_rounds: int, vetoes: list[Rejection]) -> None:
    """The judge rejected the named product: analogs at once, without another LLM call.

    The request makes at most two LLM calls (parse and one judge batch), so what this
    round adds passes the deterministic checks only; the judge's rejections stand.
    """
    titles = ", ".join(f"«{run.items[r.product_key].get('title')}»" for r in vetoes[:3])
    run.notes.append(f"LLM-судья отклонил {titles}: подходящего «{run.asked}» не осталось.")
    if run.rounds >= max_rounds:
        run.notes.append(f"Лимит {max_rounds} раунд(ов) исчерпан: аналоги не подбирались.")
        return
    if not run.can_start("раунд аналогов"):
        return
    if run.seeds():
        run.rounds += 1
        run.notes.append(
            f"Раунд {run.rounds}: аналоги отклонённого без нового вызова LLM; они прошли "
            "только программные проверки."
        )
        _analogs(run)
        run.check()
    _broaden_product(run, max_rounds)


def _categories(
    run: _Run, max_rounds: int, products: Sequence[Product], knowledge_dir: str | Path
) -> None:
    """Four distinct families: each search query, a task's kit, then broader rounds."""
    run.rounds = 1
    for found in run.searches(run.queries):
        run.add(found, "primary")
    run.reveal_exclusions()
    run.check()
    if run.record.intent == "task":
        _kit(run, products, knowledge_dir)
    while (
        len(run.cards) < _MAX_CARDS and run.rounds < max_rounds and run.can_start("следующий раунд")
    ):
        queries = run.broader_queries()
        survivors = [
            card.product_key for card in run.cards if card.product_key not in run.expanded
        ][:_ANALOG_SEEDS]
        last = run.rounds + 1 == max_rounds or not (queries or survivors)
        anchors = [card.product_key for card in run.cards][:_ANALOG_SEEDS] if last else []
        if not (queries or survivors or anchors):
            break
        run.rounds += 1
        actions = []
        added = 0
        if queries:
            actions.append(f"расширенные запросы {queries}")
            for found in run.searches(queries):
                added += run.add(found, "primary")
        if survivors:
            actions.append("аналоги прошедших проверку")
            for key in survivors:
                run.expanded.add(key)
                added += run.add(run.tools.find_analogs(key), "analog", "analog")
        if anchors:
            actions.append("допродажа к прошедшим проверку")
            added += run.add(run.tools.cross_sell(anchors), "upsell", "upsell")
        run.notes.append(
            f"Раунд {run.rounds}: найдено меньше {_MAX_CARDS} разных семейств, "
            + "; ".join(actions)
            + f" (новых кандидатов: {added})."
        )
        run.check()


def _comparison(run: _Run) -> None:
    """The exact card of each compared product: the best match of each search query."""
    run.rounds = 1
    for found in run.searches(run.queries, _COMPARE_LIMIT):
        relevant = [item for item in found if item.get("relevant") is not False]
        run.add(relevant[: _MAX_CARDS if len(run.queries) == 1 else 1], "primary")
    run.reveal_exclusions()
    run.check(max_exact=_max_exact(run))


def _max_exact(run: _Run) -> int:
    if run.record.intent == "comparison":
        return min(_MAX_CARDS, max(_MAX_EXACT, len(run.queries)))
    return _MAX_EXACT


def _drop_vetoed_kit(run: _Run, notes: list[str]) -> None:
    """The judge's vetoes apply to the ready kit as to the cards; no further LLM call.

    Only the vetoed products leave. A role left without its only item is named in the
    trace and in the caveat of every remaining component, never left silently empty.
    """
    lost = [card for card in run.kit if card["product_key"] in run.vetoed]
    if not lost:
        return
    run.kit = [card for card in run.kit if card["product_key"] not in run.vetoed]
    titles = ", ".join(f"«{card['title']}»" for card in lost)
    notes.append(f"LLM-судья отклонил позиции готового комплекта: {titles}; они убраны.")
    remaining = {card["role"] for card in run.kit}
    gaps = [r for r in dict.fromkeys(str(card["role"]) for card in lost) if r not in remaining]
    if not gaps:
        return
    names = ", ".join(f"«{role}»" for role in gaps)
    gap = f"Роль {names} в комплекте не закрыта: подходящую позицию нужно подобрать отдельно."
    notes.append(gap)
    for card in run.kit:
        card["caveat"] = f"{card['caveat']} {gap}" if card.get("caveat") else gap


def _kit(run: _Run, products: Sequence[Product], knowledge_dir: str | Path) -> None:
    """The ready kit for a task; its products may also fill free card slots, verified."""
    if not run.can_start("готовый комплект"):
        return
    anchors = [card.product_key for card in run.cards]
    started = perf_counter()
    run.kit = build_bundle(run.record, anchors, products, knowledge_dir, limit=_KIT_LIMIT)
    run.tools.calls.append(
        ToolCall(
            "build_bundle",
            {"anchor_keys": anchors, "limit": _KIT_LIMIT},
            len(run.kit),
            (perf_counter() - started) * 1000,
        )
    )
    if not run.kit:
        run.notes.append("Готовый комплект под эту задачу не собран: нет подходящего шаблона.")
        return
    roles = ", ".join(dict.fromkeys(str(card["role"]) for card in run.kit))
    run.notes.append(
        f"Готовый комплект: {len(run.kit)} поз. ({roles}); совместимость требует проверки."
    )
    if len(run.cards) >= _MAX_CARDS:
        return
    items = []
    for card in run.kit:
        key = card["product_key"]
        known = run.items.get(key)
        if (known is not None and known.get("relevant") is not False) or run.left() < _ROUND_MIN_S:
            continue
        product = run.tools.get_product(key)
        if not product:
            continue
        variant = next((v for v in product["variants"] if v["sku"] == card["selected_sku"]), {})
        items.append(
            {
                "product_key": key,
                "title": product["title"],
                "vendor": product["vendor"],
                "vendor_url": product["vendor_url"],
                "category": product["category"],
                "section": _KIT_SECTION,
                "selected_sku": card["selected_sku"],
                "sku": card["selected_sku"],
                "price": card["price"],
                "currency": variant.get("currency"),
                "url": card["url"],
                "checks": dict(card["checks"]),
                "reason": card["why_together"],
            }
        )
    added = run.add(items, "upsell", "upsell")
    # The kit chose these SKUs for the task; the verifier still checks vendor and SKU.
    run.skus.update(item["product_key"] for item in items)
    if added:
        run.check()


def _economics(results: list[LLMResult], notes: list[str]) -> dict[str, Any]:
    prices = (
        os.environ.get("SEARCH_LLM_PRICE_IN_RUB_PER_1K", "0"),
        os.environ.get("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", "0"),
        # Unset: the provider's cached input tokens cost the input price.
        os.environ.get("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K") or None,
    )
    try:
        cost = sum(cost_rub(result, *prices) for result in results)
    except LLMError:
        cost = 0.0
        notes.append("Цены SEARCH_LLM_PRICE_* некорректны: стоимость запроса не посчитана.")
    return {
        "llm_calls": len(results),
        "prompt_tokens": sum(result.prompt_tokens for result in results),
        "completion_tokens": sum(result.completion_tokens for result in results),
        "cost_rub": float(cost),
        "cache_hits": sum(1 for result in results if result.cached),
        "cached_tokens": sum(result.cached_tokens for result in results),
    }


def _rules_answer(
    query: str,
    products: Sequence[Product],
    record: TaskRecord,
    *,
    index_dir: str | Path | None,
    knowledge_dir: str | Path,
) -> tuple[dict[str, Any], str | None, float]:
    """The rules pipeline's response to the query, the text it answered and its time in ms.

    A brand only the rules' parse corrected ('kasperski') leaves the pipeline without a
    relevant card; the pipeline then answers the vendor the parse recognised.
    """
    started = perf_counter()
    response = rules_search(query, products, index_dir=index_dir, knowledge_dir=knowledge_dir)
    answered = None
    if (
        not any(card.get("relevant") is True for card in response["results"])
        and not response["understanding"]["entities"]
        and record.intent == "product"
        and record.vendors_include
        and not record.family
    ):
        vendor = record.vendors_include[0]
        corrected = rules_search(
            vendor, products, index_dir=index_dir, knowledge_dir=knowledge_dir
        )
        if any(card.get("relevant") is True for card in corrected["results"]):
            response, answered = corrected, vendor
    return response, answered, (perf_counter() - started) * 1000


def _rules_card(card: Mapping[str, Any]) -> AgentCard:
    sku, price = card.get("selected_sku"), card.get("price")
    status = card.get("constraint_status") or {}
    return AgentCard(
        product_key=card["product_key"],
        role="exact",
        title=str(card.get("name") or card["product_key"]),
        selected_sku=str(sku) if sku is not None else None,
        price=str(price) if price is not None else None,
        url=card.get("url"),
        reasons=["Найден правилами: " + str(card.get("explanation") or "").strip()],
        checks={k: v for k, v in status.items() if v in {"match", "conflict", "unknown"}},
    )


def _rules_floor(
    run: _Run,
    response: Mapping[str, Any],
    decision: Route,
    *,
    answered: str | None,
    latency_ms: float,
    rules_excluded: Sequence[str] = (),
    rules_constraints: Constraints | None = None,
    judged: bool = False,
) -> None:
    """The agent never shows fewer relevant cards than the rules, nor loses their product.

    Only what the rules recognised counts, and only their relevant cards nothing in the
    agent turned down: not an excluded vendor, not rejected by the verifier or vetoed by
    the judge, not conflicting with a stated constraint. When the agent read nonsense or
    found nothing, those cards are the answer. Unless the LLM judge answered, an analog
    card the rules found relevant becomes an exact match and the rules' cards fill the
    exact places the agent left short. On a simple route, or when the rules named one
    product, the rules' first card leads.
    """
    if not decision.recognised:
        return
    asked = normalize(run.record.query)
    for call in run.tools.calls:
        held = call.args.get("alternatives") if call.tool == "search_catalog" else None
        if held and (held.get("context") or held.get("absent")) and (
            normalize(str(call.args.get("query") or "")) == asked
        ):
            # The agent's search of this very query read what the rules recognised as a
            # condition ('на сервере') or a word of a missing name: not what is asked for.
            return
    turned_down = {rejection.product_key for rejection in run.rejected} | run.vetoed.keys()
    # The agent's own search of this very query found these not relevant.
    turned_down |= {
        key
        for key, item in run.items.items()
        if item.get("relevant") is False and normalize(str(item.get("found_by") or "")) == asked
    }
    # Exclusions either reading resolved: an LLM that read nonsense resolved none.
    excluded = list(dict.fromkeys([*run.record.vendors_exclude, *rules_excluded]))
    if "exclusion" in decision.signs and (
        (not excluded and not response["understanding"]["constraints"].get("excluded_entities"))
        or _unresolved_exclusion(run.record.query, response, excluded)
    ):
        # The query excludes something no reading resolved: the rules' cards may show it.
        return
    hard = _hard_constraints(run.record.constraints, rules_constraints)
    eligible = [
        card
        for card in response["results"]
        if card.get("relevant") is True
        and card["product_key"] not in turned_down
        and not any(
            vendor_matches(str(card.get("vendor") or ""), name, knowledge_dir=run.knowledge_dir)
            for name in excluded
        )
        and not (excluded and _excluded_brand(card, excluded))
        and "conflict" not in (card.get("constraint_status") or {}).values()
        and _meets_hard_constraints(card, hard)
    ][:_MAX_CARDS]
    if not eligible:
        return
    by_key = {card["product_key"]: card for card in eligible}
    named = {
        entity.get("product_key")
        for entity in response["understanding"]["entities"]
        if entity.get("kind") in {"product", "successor"}
    }
    nonsense = run.record.intent == "nonsense"
    max_exact = _max_exact(run)
    actions: list[str] = []
    # After a judge answer, free places stay free of products the judge never saw; only
    # the product the rules named is never lost.
    if (nonsense or not run.cards) and not judged:
        run.cards = [_rules_card(card) for card in eligible]
        actions.append(
            ("запрос сочтён бессмысленным" if nonsense else "агент не нашёл подходящих карточек")
            + ", показаны карточки правил: "
            + _titles(eligible)
        )
    else:
        if not judged:
            # A search result the rules found relevant matches the query: no stand-in.
            confirmed = []
            for card in run.cards:
                exact = sum(c.role == "exact" for c in run.cards)
                if (
                    card.product_key in by_key
                    and exact < max_exact
                    and _confirmable(run, card, product=bool(named))
                ):
                    _confirm(card, by_key[card.product_key])
                    confirmed.append(card)
            if confirmed:
                actions.append(
                    "совпадения правил показаны как совпадения: "
                    + ", ".join(f"«{card.title}»" for card in confirmed)
                )
            shown = {card.product_key for card in run.cards}
            exact = sum(card.role == "exact" for card in run.cards)
            fill = [card for card in eligible if card["product_key"] not in shown]
            fill = fill[: max(min(len(eligible), max_exact) - exact, 0)]
            if fill:
                run.cards = [_rules_card(card) for card in fill] + run.cards
                actions.append("у агента меньше точных совпадений, чем у правил: " + _titles(fill))
        top = by_key[eligible[0]["product_key"]]
        first = next((card for card in run.cards if card.role == "exact"), None)
        if (decision.simple or len(named) == 1) and (
            first is None or first.product_key != top["product_key"]
        ):
            # The rules' first card leads: as the agent shows it, or as the rules do. One
            # the agent shows with a caveat (a stand-in, an unconfirmed check) keeps it.
            shown = next((c for c in run.cards if c.product_key == top["product_key"]), None)
            if (
                shown is None
                or shown.role == "exact"
                or _confirmable(run, shown, product=bool(named))
            ):
                if shown is None:
                    shown = _rules_card(top)
                else:
                    run.cards.remove(shown)
                    _confirm(shown, top)
                run.cards.insert(0, shown)
                # The exact places stay limited: the agent's last exact card gives way.
                exact = [card for card in run.cards if card.role == "exact"]
                run.cards = [card for card in run.cards if card not in exact[max_exact:]]
                actions.append(f"первым показан товар, который узнали правила: «{shown.title}»")
    if not actions:
        return
    # Exact matches lead, each group in its order.
    run.cards = sorted(run.cards, key=lambda card: card.role != "exact")[:_MAX_CARDS]
    run.tools.calls.append(
        ToolCall("rules_search", {"query": answered or run.record.query}, len(eligible), latency_ms)
    )
    source = f" (правила исправили бренд: «{answered}»)" if answered else ""
    run.notes.append(f"Страховка правилами{source}: " + "; ".join(actions) + ".")


_HARD = ("users", "devices", "duration_months", "os", "license_type", "budget_rub")
# Words that join excluded names: 'кроме Dr.Web и Kaspersky'.
_JOINERS = frozenset({"и", "или", "а", "также", "тоже"})


def _hard_constraints(*readings: Constraints | None) -> dict[str, Any]:
    """Every hard constraint either reading of the task carries; the first reading wins."""
    hard: dict[str, Any] = {}
    for constraints in readings:
        for key in _HARD:
            value = getattr(constraints, key, None) if constraints is not None else None
            if value is not None and key not in hard:
                hard[key] = value
    return hard


def _meets_hard_constraints(card: Mapping[str, Any], hard: Mapping[str, Any]) -> bool:
    """The card's SKU is confirmed to meet every hard constraint; unknown never counts.

    A budget needs a known price within it; any other constraint needs the rules' own
    check of that SKU to say 'match'.
    """
    status = card.get("constraint_status") or {}
    for key, value in hard.items():
        if key == "budget_rub":
            try:
                price = float(card.get("price"))
            except (TypeError, ValueError):
                return False
            if price > float(value):
                return False
        elif status.get(key) != "match":
            return False
    return True


def _unresolved_exclusion(
    query: str, response: Mapping[str, Any], excluded: Sequence[str]
) -> bool:
    """A word of an exclusion clause that no resolved exclusion explains ('касперыча')."""
    text = normalize(query)
    clauses = [text[match.end():] for match in _EXCLUSION.finditer(text)]
    if not clauses:
        return False
    names = [normalize(str(name)) for name in excluded]
    for entity in response["understanding"]["constraints"].get("excluded_entities") or []:
        if isinstance(entity, Mapping):
            names += [normalize(str(entity.get(k) or "")) for k in ("matched", "target")]
    resolved = _Names([name for name in names if name])
    return any(
        word not in _JOINERS
        and not (_EXCLUSION.fullmatch(word))
        and not resolved.explain(word)
        for clause in clauses
        for word in clause.split()
    )


def _titles(cards: Iterable[Mapping[str, Any]]) -> str:
    return ", ".join(f"«{card.get('name')}»" for card in cards)


_STAND_IN = ("Отличие от запрошенного", "Найден по запросу")


def _confirmable(run: _Run, card: AgentCard, *, product: bool) -> bool:
    """An analog the verifier called so only for want of a named family or category.

    Never one found as another product's analog or a kit item, never one with a
    requirement its SKU does not confirm. When the rules named a product, never a card
    shown in its place; when they named a vendor or category, the agent's wording of its
    search results as stand-ins for the query's words ('каспер') does not hold.
    """
    item = run.items.get(card.product_key, {})
    return (
        card.role == "analog"
        and item.get("role_hint") is None
        and item.get("section") != _KIT_SECTION
        and all(value == "match" for value in card.checks.values())
        and not (product and any(reason.startswith(_STAND_IN) for reason in card.reasons))
    )


def _confirm(card: AgentCard, rules: Mapping[str, Any]) -> None:
    """An agent card the rules found relevant becomes an exact match, said as such."""
    if card.role == "exact":
        return
    card.role = "exact"
    card.reasons = _rules_card(rules).reasons + [
        reason
        for reason in card.reasons
        if not reason.startswith(("Альтернатива:", *_STAND_IN))
    ]


def _profile_notes(record: TaskRecord, profile: str | None, stated: str | None) -> list[str]:
    notes = []
    if profile is not None and stated is not None and stated != profile:
        notes.append(
            f"Сегмент в запросе — {stated}, выбран профиль {profile}: допущения и порядок "
            f"карточек взяты из сегмента запроса ({stated})."
        )
    elif profile is None and stated is not None:
        notes.append(f"Сегмент {stated} понятен из запроса: применён его синтетический профиль.")
    for name, default in getattr(record, "profile_defaults", {}).items():
        notes.append(
            f"Синтетическое допущение профиля {default.get('profile_id')}: {name} = "
            f"{default.get('value')}. {default.get('assumption', '')}".strip()
        )
    if record.segment is not None:
        notes.append(
            f"Порядок карточек учитывает синтетический профиль {record.segment} "
            "(демонстрация, не история клиента); проверки товаров он не отменяет."
        )
    return notes


def agent_search(
    query: str,
    products: Sequence[Product],
    *,
    index_dir: str | Path | None = None,
    knowledge_dir: str | Path = "knowledge",
    provider: Provider | None = None,
    profile: str | None = None,
    answers: Mapping[str, Any] | None = None,
    max_rounds: int = 3,
    deterministic: bool = False,
) -> AgentResult:
    """Answer ``query`` with at most 4 verified cards, a kit for tasks and the full trace.

    ``profile`` is a synthetic profile id (gov, smb, enterprise); a segment stated in the
    query wins over it. ``answers`` are the replies to this interaction's clarifying
    questions (one batch): when given, no further question is asked; when None, task and
    category queries return up to 2 questions alongside a best-effort result. Unknown
    profiles, invalid answers, ``max_rounds`` < 1 and a non-bool ``deterministic`` raise
    ValueError. Provider failures, timeouts and the wall budget never raise: the rules and
    deterministic checks answer.

    ``deterministic`` turns the wall budget off, for recording and replaying answers: no
    round, search, SKU selection, kit or LLM call is skipped or cut short for lack of time,
    and every LLM call waits up to DETERMINISTIC_TIMEOUT_S, so the provider's own timeout
    is the one that binds. Only the provider's answers, and its failures, decide the prompts
    that follow. The trace still measures the latency.
    """
    started = perf_counter()
    if isinstance(max_rounds, bool) or not isinstance(max_rounds, int) or max_rounds < 1:
        raise ValueError(f"max_rounds must be a positive integer: {max_rounds!r}")
    if not isinstance(deterministic, bool):
        raise ValueError(f"deterministic must be True or False: {deterministic!r}")
    # Without a deadline no decision below depends on the time left.
    deadline = inf if deterministic else started + WALL_BUDGET_S
    profiles = load_profiles()
    if profile is not None and profile not in profiles:
        raise ValueError(f"unknown synthetic profile: {profile!r}")
    products = list(products)
    wait_s = DETERMINISTIC_TIMEOUT_S if deterministic else None
    timeout_s = wait_s or PARSE_TIMEOUT_S
    # The router reads the rules only: their record and the rules pipeline's answer.
    record, meta = parse_task(query, products, knowledge_dir, timeout_s=timeout_s)
    rules, answered, rules_ms = _rules_answer(
        query, products, record, index_dir=index_dir, knowledge_dir=knowledge_dir
    )
    decision = route(query, rules["understanding"], record)
    floor = {
        "answered": answered,
        "latency_ms": rules_ms,
        "rules_excluded": list(record.vendors_exclude),
        "rules_constraints": record.constraints,
    }
    meter = None
    if decision.simple:
        # The rules answer a simple query: no LLM call, whatever provider is connected.
        meta = {**meta, "fast_path": True}
        if provider is not None:
            meta["notes"] = [n for n in meta["notes"] if not n.startswith("LLM не подключена")]
        record = replace(record, source="rules", confidence=1.0)
    elif provider is not None:
        meter = _Meter(provider, deadline - _ROUND_MIN_S, wait_s=wait_s)
        record, meta = parse_task(
            query, products, knowledge_dir, provider=meter, timeout_s=timeout_s
        )
    fast_path = bool(meta["fast_path"])
    notes: list[str] = []
    if deterministic:
        notes.append(
            "Детерминированный режим записи и повтора: бюджет времени запроса не действует, "
            "ни раунд, ни LLM-вызов не зависят от времени; задержка измерена."
        )
    notes.append(decision.note())
    if fast_path:
        notes.append("Быстрый путь: правила уверенно узнали товар, LLM не вызывалась.")
    notes += [str(note) for note in meta["notes"]]
    if meta["error"]:
        notes.append(f"Разбор LLM не использован: {meta['error']}")
    if answers is not None:
        record = apply_answers(record, dict(answers))
        if answers:
            given = ", ".join(f"{name} = {value}" for name, value in answers.items())
            notes.append(f"Применены ответы на уточняющие вопросы: {given}.")
    stated = record.segment
    record = apply_profile(record, stated or profile)
    notes += _profile_notes(record, profile, stated)
    questions = []
    if answers is None and record.intent in {"task", "category"}:
        questions = clarifying_questions(record, profiles.get(record.segment))
    tools = CatalogTools(products, index_dir, knowledge_dir)
    run = _Run(record, tools, knowledge_dir=knowledge_dir, deadline=deadline, notes=notes)
    if record.vendors_exclude:
        names = ", ".join(_distinct_vendors(record.vendors_exclude, knowledge_dir))
        notes.append(f"Исключены производители: {names}; их товары отклоняет проверка.")
    if record.intent == "nonsense":
        _rules_floor(run, rules, decision, **floor)
        if not run.cards:
            notes.append(
                "Запрос не похож на товар, категорию или задачу: карточки не подставлены."
            )
            notes.append(_SUGGESTION)
    else:
        if record.intent == "product":
            _product(run, max_rounds)
        elif record.intent == "comparison":
            _comparison(run)
        else:
            _categories(run, max_rounds, products, knowledge_dir)
        # The rules fast path stays free of LLM calls: no judge there.
        if meter is not None and not fast_path and run.items:
            left = run.left() - _FINISH_RESERVE_S
            if left >= JUDGE_MIN_S:
                meter.phase, meter.min_s = "judge", JUDGE_MIN_S
                meter.deadline = deadline - _FINISH_RESERVE_S
                exact = set(run.exact())
                vetoes = run.judge(meter, max_exact=_max_exact(run))
                # The judge is the last LLM call: what follows uses the rules only.
                meter.phase, meter.deadline, meter.wait_s = "closed", perf_counter(), None
                lost = exact & {rejection.product_key for rejection in vetoes}
                emptied = vetoes and not run.cards
                if record.intent == "product" and not run.exact() and (lost or emptied):
                    _recover_product(run, max_rounds, vetoes)
                elif vetoes and len(run.cards) < _MAX_CARDS:
                    notes.append(
                        f"LLM-судья отклонил {len(vetoes)} канд.: свободные места не "
                        "заполняются товарами, которых судья не видел."
                    )
            else:
                notes.append(
                    f"LLM-судья пропущен: в бюджете {WALL_BUDGET_S:g} с осталось "
                    f"{max(left, 0):.1f} с; действуют программные проверки."
                )
        _drop_vetoed_kit(run, notes)
        judged = meter is not None and meter.answered("judge")
        _rules_floor(run, rules, decision, judged=judged, **floor)
        if not run.cards:
            notes.append(
                "Подходящих товаров не найдено: лучше пустая выдача, чем неподходящие "
                "карточки. " + _SUGGESTION
            )
    results, failures = meter.close() if meter is not None else ([], [])
    # A parse cache hit never reaches the provider; its cached LLMResult still counts once.
    if meta["llm"] is not None and not any(result is meta["llm"] for _, result in results):
        results.insert(0, ("parse", meta["llm"]))
    for phase, message in failures:
        if phase == "judge":
            notes.append(f"LLM-судья не ответил ({message}): действуют программные проверки.")
    if any(phase == "judge" for phase, _ in results):
        notes.append(
            "LLM-судья ответил на один пакет кандидатов, прошедших программные проверки; "
            "его отказы — среди отклонённых."
        )
    for card in run.cards:
        if card.product_key in run.profile_reasons:
            notes.append(
                f"Синтетический профиль {record.segment} учтён для «{card.title}»: "
                + run.profile_reasons[card.product_key]
            )
    trace = AgentTrace(
        understood=record,
        fast_path=fast_path,
        rounds=run.rounds,
        tool_calls=list(tools.calls),
        rejected=list(run.rejected),
        **_economics([result for _, result in results], notes),
        notes=notes,
    )
    trace.latency_ms = (perf_counter() - started) * 1000
    return AgentResult(
        query=query,
        profile=profile,
        cards=run.cards,
        bundle=run.kit,
        clarifying_questions=questions,
        trace=trace,
    )
