"""Record approved demo inputs once and run the same agent offline from the saved responses."""

import argparse
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from search import project_path
from search.agent.contracts import LLMError
from search.agent.llm import ReplayProvider, _canonical, get_provider
from search.agent.loop import DETERMINISTIC_TIMEOUT_S, agent_search
from search.agent.parse import prepare_catalogue
from search.agent.tools import _vendor_aliases, vendor_matches
from search.agent_vocabulary import load_vocabulary
from search.baseline import sha256
from search.build import load_products
from search.knowledge import load_knowledge
from search.normalize import normalize
from search.understand import _family_member

ROOT = Path(__file__).resolve().parents[1]
PITCH = ROOT / "docs/pitch-agent.md"
ABSENT_CANDIDATE = "Notion Enterprise"
PROVIDER_SETTINGS = (
    "SEARCH_LLM_PROVIDER",
    "SEARCH_LLM_MODEL",
    "SEARCH_LLM_URL",
    "SEARCH_LLM_API_KEY",
)
# Record and replay run the agent in its deterministic mode: elapsed time never skips a
# round, the kit or the judge, so the prompts follow from the answers alone. A failed live
# call (an error or the provider's own timeout) still changes what follows it, so record
# repeats a query until one pass is answered entirely from disk.
MAX_PASSES = 4
ECONOMICS = (
    "llm_calls",
    "cache_hits",
    "prompt_tokens",
    "completion_tokens",
    "cost_rub",
    "latency_ms",
)


def catalogue_provenance(index_dir: Path, products, knowledge_dir: Path) -> dict:
    """Bind the loaded generation to the supplied catalogue's independent published pins."""
    # The independent pin comes from the repository containing this scripts/ command.
    reference = ROOT / "knowledge"
    pin = load_vocabulary(reference / "agent_vocabulary.json")
    source = pin["source"]
    metadata_path = index_dir / "metadata.json"
    metadata = {}
    if metadata_path.is_file():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    products_hash = sha256(index_dir / "products.json")
    product_count = len(products)
    variant_count = sum(len(product.variants) for product in products)
    complete = (
        products_hash == source["products_sha256"]
        and metadata.get("source_sha256") == source["feed_sha256"]
        and metadata.get("catalog_date") == source["catalog_date"]
        and product_count == metadata.get("products") == pin["product_count"]
        and variant_count == metadata.get("variants") == pin["variant_count"]
    )
    alias_files = ("aliases.yaml", "intents.yaml", "agent_vendor_aliases.yaml")
    alias_hashes = {
        name: sha256(knowledge_dir / name)
        for name in alias_files
        if (knowledge_dir / name).is_file()
    }
    return {
        "scope": "pinned_full" if complete else "fixture_or_unverified",
        "complete": complete,
        "products_sha256": products_hash,
        "source_sha256": metadata.get("source_sha256"),
        "source_bytes": metadata.get("source_bytes"),
        "catalog_date": metadata.get("catalog_date"),
        "products": product_count,
        "variants": variant_count,
        "pin_reference": "knowledge/agent_vocabulary.json",
        "pin": {**source, "products": pin["product_count"], "variants": pin["variant_count"]},
        "knowledge_sha256": alias_hashes,
        "knowledge_complete": all(
            alias_hashes.get(name) == sha256(reference / name) for name in alias_files
        ),
    }


def absent_family(candidate: str, products, knowledge_dir: Path, catalogue: dict) -> dict:
    """Distinguish an identified family from possible mentions and a verified catalogue absence."""
    requested = normalize(candidate)
    # A family-only mention is sufficient to make an edition-specific absence uncertain.
    words = requested.split()
    while len(words) > 1 and words[-1] in {"enterprise", "professional", "standard", "business"}:
        words.pop()
    family = " ".join(words)
    anchor = family.replace(" ", "")

    def mentions(label):
        return bool(anchor) and anchor in normalize(label).replace(" ", "")

    product_keys = {product.product_key for product in products}
    matching = set()
    confirmed = set()
    aliases = []
    alias_error = None
    try:
        sourced = [*load_knowledge(knowledge_dir), *_vendor_aliases(knowledge_dir)]
    except (ValueError, OSError) as error:
        sourced = []
        alias_error = str(error)

    for row in sourced:
        if row["type"] not in {"alias", "slang", "former_name"}:
            continue
        target = row["target"]
        kind, _, target_name = target.partition(":")
        if not (mentions(row["source"]) or mentions(target_name)):
            continue
        keys = set(row.get("product_keys", [])) & product_keys
        if kind == "group" and target in product_keys:
            keys.add(target)
        elif kind == "family":
            keys.update(p.product_key for p in products if _family_member(p, target_name))
        elif kind == "vendor":
            vendor_name = normalize(target_name)
            keys.update(p.product_key for p in products if normalize(p.vendor) == vendor_name)
        aliases.append(
            {
                "source": row["source"],
                "target": target,
                "source_url": row["source_url"],
                "relation": row["type"],
                "evidence_status": row["evidence_status"],
                "matching_keys": sorted(keys),
            }
        )
        matching.update(keys)
        if (
            kind in {"group", "family"}
            and row["type"] == "alias"
            and row["evidence_status"] in {"catalog_documented", "official_observed"}
            and normalize(row["source"]) == requested
        ):
            confirmed.update(keys)

    for product in products:
        if not requested:
            break
        exact_variant = False
        variant_mention = False
        for variant in product.variants:
            if mentions(variant.name):
                variant_mention = True
                if normalize(variant.name) == requested:
                    exact_variant = True
                    break
        if mentions(product.name) or mentions(product.vendor) or variant_mention:
            matching.add(product.product_key)
            if (
                exact_variant
                or normalize(product.name) == requested
                or _family_member(product, requested)
            ):
                confirmed.add(product.product_key)

    if confirmed:
        status, reason = "present", "Catalogue or sourced alias identifies this family."
    elif not requested or matching or aliases:
        status, reason = "uncertain", "Empty candidate or possible family/edition/alias match."
    elif not catalogue["complete"]:
        status, reason = "fixture_limited", "Supplied catalogue does not match the full feed pins."
    elif not catalogue["knowledge_complete"] or alias_error:
        status, reason = "uncertain", "Complete sourced identity vocabulary could not be verified."
    else:
        status, reason = "absent", "No matching family, vendor, SKU label or alias in pinned feed."
    return {
        "candidate": candidate,
        "status": status,
        "scope": catalogue["scope"],
        "reason": reason,
        "replacement_required": status in {"present", "uncertain"},
        "matching_keys": sorted(matching),
        "confirmed_keys": sorted(confirmed),
        "aliases": aliases,
        "alias_error": alias_error,
    }


def pitch_rows():
    rows = {}
    for line in PITCH.read_text(encoding="utf-8").splitlines():
        cells = [part.strip() for part in line.strip().strip("|").split("|")]
        if len(cells) != 5 or not cells[0].isdigit() or not cells[2].startswith("`"):
            continue
        number = int(cells[0])
        if 1 <= number <= 15:
            query = cells[2].split("`")[1]
            if number in rows or not query:
                raise ValueError("Неоднозначный список запросов в docs/pitch-agent.md")
            rows[number] = (query, cells[3], cells[4])
    if rows.keys() != set(range(1, 16)):
        raise ValueError("В docs/pitch-agent.md нужны строки 1–15")
    return [rows[number] for number in range(1, 16)]


class DemoProvider(ReplayProvider):
    # Every prompt must reach the on-disk provider, even on a repeated in-process run.
    cache_identity = None

    def __init__(self, path, inner, expected_model):
        super().__init__(path, inner=inner, record=inner is not None)
        self.expected_model = expected_model
        self.requests = []
        self.live = []
        self.failures = []
        self.errors = []

    def complete_json(self, *, system, user, schema, timeout_s=3.0):
        prompt = {"system": system, "user": user, "schema": schema}
        key = hashlib.sha256(_canonical(prompt).encode("utf-8")).hexdigest()
        self.requests.append(key)
        if self.inner is not None and not (self.replay_dir / (key + ".json")).exists():
            self.live.append(key)
        try:
            response = super().complete_json(
                system=system, user=user, schema=schema, timeout_s=timeout_s
            )
            if response.model != self.expected_model:
                raise LLMError("Модель ответа отличается от модели записи.")
            return response
        except LLMError as error:
            self.failures.append(key)
            self.errors.append(str(error))
            raise


def live_provider():
    env = dict(os.environ)
    # Names only: a misplaced credential must never be echoed back from a setting's value.
    problems = (
        []
        if env.get("SEARCH_LLM_PROVIDER", "").strip().lower() == "openai"
        else ["SEARCH_LLM_PROVIDER не равен openai"]
    )
    problems += [f"{name} не задан" for name in PROVIDER_SETTINGS[1:] if not env.get(name)]
    if problems:
        raise ValueError(
            f"Провайдер для record не настроен: {', '.join(problems)}. Задайте в окружении "
            "SEARCH_LLM_PROVIDER=openai, SEARCH_LLM_URL, SEARCH_LLM_MODEL (модель) и ключ "
            "SEARCH_LLM_API_KEY. Без ключа работают dry-run и replay сохранённой записи."
        )
    env.pop("SEARCH_LLM_RECORD", None)
    env.pop("SEARCH_LLM_REPLAY_DIR", None)
    return get_provider(env)


def revision():
    p = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def json_text(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def ensure_public(text):
    secret = os.environ.get("SEARCH_LLM_API_KEY")
    if secret and secret in text:
        raise ValueError("В данных демо обнаружены учётные данные. Запись остановлена.")


def write_manifest(path, manifest):
    text = json_text(manifest)
    ensure_public(text)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        try:
            output.write(text + "\n")
            output.flush()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def unrecorded(queries, recorded):
    names = ", ".join(f"«{query}»" for query in queries if query not in recorded)
    return f"Нет записи для запросов: {names}."


def selections(result):
    """A short printable list of both sets of selected SKUs."""
    return (
        [(c["product_key"], c["selected_sku"], c["role"]) for c in result["cards"]],
        [(c["product_key"], c["selected_sku"]) for c in result["bundle"]],
    )


def buyer_outcome(result):
    # Replay legitimately changes timings, cache hits and incremental provider cost.
    fields = ("query", "profile", "cards", "bundle", "clarifying_questions")
    trace = result.get("trace") or {}
    return [result.get(field) for field in fields] + [
        trace.get("understood"),
        trace.get("rejected"),
    ]


def pitch_differences(number, expected, result, catalogue, knowledge):
    trace = result["trace"]
    record = trace["understood"]
    cards = result["cards"]
    differences = []
    if (expected == "быстрый") != trace["fast_path"]:
        differences.append(f"Путь отличается от ожидаемого: {expected}.")
    if not cards:
        differences.append("Агент не вернул карточек для демонстрации.")
    # First-choice identities from the organizer examples in docs/pitch-agent.md.
    first_keys = {
        1: "group:121231",
        2: "group:391338",
        3: "group:3761",
        4: "group:22268",
        5: "group:306539",
        7: "group:46421",
        9: "group:437421",
        10: "group:165034",
    }
    if number in first_keys and (not cards or cards[0]["product_key"] != first_keys[number]):
        differences.append(f"Первым ожидался {first_keys[number]}.")
    first = catalogue.get(cards[0]["product_key"]) if cards else None
    if number == 6 and (not first or "1033" not in first.category_ids or len(cards) < 4):
        differences.append("Ожидались категория 1033 и четыре семейства.")
    if number == 8 and (not first or "мтс линк" not in normalize(first.name)):
        differences.append("Первым ожидался МТС Линк.")
    if number == 11 and (
        not any(
            vendor_matches(v, "Kaspersky", knowledge_dir=knowledge)
            for v in record["vendors_exclude"]
        )
        or not any(r["reason_code"] == "excluded_vendor" for r in trace["rejected"])
        or any(
            vendor_matches(catalogue[c["product_key"]].vendor, "Kaspersky", knowledge_dir=knowledge)
            for c in cards
        )
    ):
        differences.append("Выдача или след не подтверждают исключение Kaspersky.")
    if number == 12 and (
        record["intent"] != "task" or not result["bundle"] or record["constraints"]["devices"] != 10
    ):
        differences.append("Ожидалась задача на 10 устройств с готовым комплектом.")
    if number == 13 and any(c["role"] == "exact" for c in cards):
        differences.append("Для отсутствующего семейства показано точное совпадение.")
    if number == 14 and (record["constraints"]["users"] != 10 or not record["constraints"]["os"]):
        differences.append("Не распознаны численность 10 пользователей и ОС.")
    if number == 15 and (record["intent"] != "comparison" or len(cards) < 2):
        differences.append("Ожидалось сравнение хотя бы двух семейств.")
    return differences


def options(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=("dry-run", "record", "replay"))
    parser.add_argument("--index", type=Path, default=project_path("data/index"))
    parser.add_argument("--out-dir", type=Path, default=project_path("data/agent-demo-replay"))
    parser.add_argument("--queries", type=Path, help="UTF-8, один согласованный запрос на строку")
    parser.add_argument("--absent-family", help="Проверяемое отсутствующее семейство в сценарии")
    return parser.parse_args(argv)


def absent_pitch_row(queries, pitch, requested):
    original = pitch[12][0]
    if original in queries:
        if requested and normalize(requested) != normalize(ABSENT_CANDIDATE):
            raise ValueError("Для другого --absent-family замените сам запрос строки 13.")
        return original, ABSENT_CANDIDATE
    other_queries = {row[0] for n, row in enumerate(pitch, 1) if n != 13}
    replacement = len(queries) == 15 and other_queries.issubset(queries)
    if replacement and not requested:
        raise ValueError("Для замены строки 13 укажите --absent-family.")
    if not requested:
        return None, None
    candidates = [q for q in queries if requested.casefold() in q.casefold()]
    if len(candidates) != 1 or (replacement and candidates[0] in other_queries):
        raise ValueError("Укажите --absent-family из запроса, который заменяет строку 13.")
    return candidates[0], requested


def run(args):
    pitch = pitch_rows()
    by_query = {row[0]: (n, *row[1:]) for n, row in enumerate(pitch, 1)}
    queries = (
        list(by_query)
        if args.queries is None
        else [s.strip() for s in args.queries.read_text(encoding="utf-8").splitlines() if s.strip()]
    )
    if not queries:
        raise ValueError("Список запросов пуст.")
    ensure_public(json_text(queries))
    if args.mode == "dry-run":
        print(
            json_text(
                {
                    "mode": "dry-run",
                    "index": str(args.index),
                    "out_dir": str(args.out_dir),
                    "configured": {k: bool(os.environ.get(k)) for k in PROVIDER_SETTINGS},
                    "queries": queries,
                }
            )
        )
        return 0

    recording = args.mode == "record"
    inner = live_provider() if recording else None
    out = args.out_dir.resolve()
    if recording:
        out.mkdir(parents=True, exist_ok=True)
        # The OS releases this advisory lock even if a recorder exits mid-run.
        with (out / ".record.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise ValueError("В этом --out-dir уже идёт запись.") from error
            return execute(args, pitch, by_query, queries, out, inner)
    return execute(args, pitch, by_query, queries, out, None)


def execute(args, pitch, by_query, queries, out, inner):
    recording = inner is not None
    path = out / "manifest.json"
    previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    if not recording and previous is None:
        raise ValueError(f"В {out} нет manifest.json. {unrecorded(queries, [])}")
    if previous is not None and (
        not isinstance(previous, dict)
        or previous.get("schema_version") != 1
        or not isinstance(previous.get("queries"), list)
    ):
        raise ValueError(f"Некорректный {path}. Выберите другой --out-dir.")
    if previous is not None and previous.get("inputs") != queries:
        recorded = previous.get("inputs") if isinstance(previous.get("inputs"), list) else []
        absent = unrecorded(queries, recorded) + " " if set(queries) - set(recorded) else ""
        raise ValueError(
            f"{absent}Список запросов отличается от записи. Проверьте --queries и --out-dir."
        )
    if recording and previous is None and (out / "responses").exists():
        raise ValueError("В каталоге уже есть ответы без manifest.json. Выберите новый --out-dir.")
    index = (args.index / "products.json").resolve(strict=True).parent
    products = load_products(index)
    knowledge = project_path("knowledge")
    catalogue = catalogue_provenance(index, products, knowledge)
    absent_query, candidate = absent_pitch_row(queries, pitch, args.absent_family)
    absence = None
    if candidate:
        by_query[absent_query] = (13, *pitch[12][1:])
        absence = absent_family(candidate, products, knowledge, catalogue)
    git = revision()
    model = inner.model if recording else previous.get("model")
    who = inner.name if recording else previous.get("provider")
    ensure_public(json_text([model, who, args.absent_family]))
    manifest = {
        "schema_version": 1,
        "recorded_at": datetime.now(UTC).isoformat(),
        "git_revision": git,
        "model": model,
        "provider": who,
        "catalogue": catalogue,
        "absent_family": absence,
        "query_source": "docs/pitch-agent.md" if args.queries is None else "custom",
        "inputs_sha256": hashlib.sha256(json_text(queries).encode("utf-8")).hexdigest(),
        "inputs": queries,
        "queries": [],
        "complete": False,
    }
    if previous is not None:
        for name in ("model", "provider", "catalogue", "absent_family"):
            if previous.get(name) != manifest[name]:
                raise ValueError(
                    f"Поле {name} отличается от исходной записи. "
                    "Проверьте входные данные или выберите другой --out-dir."
                )
        if recording and git != previous.get("git_revision"):
            raise ValueError("Ревизия кода изменилась. Для новой записи выберите другой --out-dir.")
    if recording and previous is None:
        write_manifest(path, manifest)
    if absence and absence["status"] != "absent":
        raise ValueError(
            f"Семейство «{candidate}»: {absence['status']}. Для строки 13 нужен "
            "полный закреплённый каталог и подтверждённый отсутствующий кандидат."
        )
    prepare_catalogue(products)
    by_key = {p.product_key: p for p in products}
    fts = index if (index / "search.sqlite3").is_file() else None
    old_rows = (previous or {}).get("queries", [])
    if previous:
        manifest["recorded_at"] = previous["recorded_at"]
        manifest["queries"] = list(old_rows)
    responses = out / "responses"
    successful = True
    for i, query in enumerate(queries):
        prior = old_rows[i] if i < len(old_rows) else None
        if prior is not None and (
            not isinstance(prior, dict)
            or prior.get("query") != query
            or type(prior.get("usable")) is not bool
            or not isinstance(prior.get("result"), dict)
            or not isinstance(prior.get("request_keys"), list)
            or not all(
                isinstance(key, str) and re.fullmatch(r"[0-9a-f]{64}", key)
                for key in prior["request_keys"]
            )
        ):
            raise ValueError(f"Некорректная запись запроса «{query}» в manifest.json.")
        needed = [] if recording or not prior else list(prior["request_keys"])
        passes = []
        # Replay is one pass without a live provider; record stores its first settled pass.
        for _ in range(MAX_PASSES if recording else 1):
            provider = DemoProvider(responses, inner, model)
            result = agent_search(
                query,
                products,
                provider=provider,
                index_dir=fts,
                knowledge_dir=knowledge,
                deterministic=True,
            ).to_dict()
            trace = result["trace"]
            finished = len(provider.requests) == trace["llm_calls"]
            settled = finished and not provider.live and not provider.failures
            passes.append(
                {"live_calls": len(provider.live), **{name: trace[name] for name in ECONOMICS}}
            )
            if settled:
                break
        missing = [
            key
            for key in dict.fromkeys([*needed, *provider.requests])
            if not (responses / (key + ".json")).is_file()
        ]
        hashes = {
            key: sha256(responses / (key + ".json"))
            for key in provider.requests
            if (responses / (key + ".json")).is_file()
        }
        route = (
            "rules_fast_path"
            if trace["fast_path"]
            else "llm"
            if trace["understood"]["source"] == "llm"
            else "rules_fallback"
        )
        problem = None
        if missing and not recording:
            files = ", ".join(f"responses/{key}.json" for key in missing)
            problem = f"Нет записанного ответа модели: {files}."
        elif provider.failures or missing:
            errors = "; ".join(dict.fromkeys(provider.errors)) or "ответ не сохранён"
            problem = f"Ответ провайдера не записан, повреждён или недоступен ({errors})."
        elif not finished:
            problem = f"Не все вызовы провайдера завершились за {DETERMINISTIC_TIMEOUT_S:g} с."
        elif recording and not settled:
            problem = f"За {MAX_PASSES} прохода повтор из записи так и не обошёлся без модели."
        elif not recording and (not prior or not prior["usable"]):
            problem = "Нет завершённой записи запроса."
        elif (
            prior
            and prior["usable"]
            and (
                provider.requests != prior["request_keys"]
                or hashes != prior.get("response_sha256")
                or buyer_outcome(result) != buyer_outcome(prior["result"])
                or route != prior.get("path")
            )
        ):
            problem = "Фактический подбор, путь или запросы модели отличаются от записи."
        number, expected, description = by_query.get(query, (None, None, None))
        diffs = pitch_differences(number, expected, result, by_key, knowledge) if number else []
        row = {
            "query": query,
            "path": route,
            "result": result,
            "request_keys": provider.requests,
            "response_sha256": hashes,
            # The first pass carries the live model's latency, tokens and cost.
            "recording_passes": passes,
            "observed_at": datetime.now(UTC).isoformat(),
            "usable": problem is None,
            "issue": problem,
            "pitch_row": number,
            "draft_expectation": description,
            "draft_differences": diffs,
        }
        ensure_public(json_text(row))
        print(
            json_text(
                {
                    "query": query,
                    "path": route,
                    "live_calls": sum(record["live_calls"] for record in passes),
                    "llm_calls": trace["llm_calls"],
                    "cache_hits": trace["cache_hits"],
                    # The first pass's: the live model's in record, the files' in replay.
                    "latency_ms": round(passes[0]["latency_ms"]),
                    "cards": selections(result)[0],
                    "bundle": selections(result)[1],
                    "draft_differences": diffs,
                }
            )
        )
        if problem:
            successful = False
            print(f"«{query}»: {problem}", file=sys.stderr)
        # A repeat can verify cached answers without overwriting the original live timings.
        if recording and (not prior or not prior["usable"]):
            if i < len(old_rows):
                manifest["queries"][i] = row
            else:
                manifest["queries"].append(row)
            write_manifest(path, manifest)
    if recording and not (previous or {}).get("complete"):
        manifest["complete"] = successful
        write_manifest(path, manifest)
    if not recording and successful and not previous.get("complete"):
        raise ValueError("Запись прервана до завершения. Продолжите её командой record.")
    return 0 if successful else 1


def main(argv=None):
    try:
        return run(options(argv))
    except (ValueError, OSError, LLMError) as error:
        message = str(error)
        secret = os.environ.get("SEARCH_LLM_API_KEY")
        print(message.replace(secret, "[скрыто]") if secret else message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
