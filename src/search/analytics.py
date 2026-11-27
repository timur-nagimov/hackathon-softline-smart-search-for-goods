"""Standalone report from catalogue diagnostics, evaluator v1 and financial scenarios.

Run python -m search.analytics --index data/index --metrics reports/metrics.json.
"""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal
from html import escape
from pathlib import Path

from search import project_path
from search.agent.business import build_report
from search.build import load_products
from search.catalog_audit import POPULATIONS, audit_catalog
from search.effect import catalogue_effect_scenarios
from search.metrics import METRICS

SYSTEMS = ("naive", "website", "engine")
TITLES = {"naive": "Наивная подстрока", "website": "Сайт: кэш", "engine": "Наш поиск"}


def _text(value):
    return escape(str(value), quote=True)


def _details(label, value):
    payload = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)
    return f"<details><summary>{_text(label)}</summary><pre>{_text(payload)}</pre></details>"


def _table(headers, rows):
    return (
        "<div class='scroll'><table><thead><tr>"
        + "".join(f"<th>{_text(h)}</th>" for h in headers)
        + "</tr></thead><tbody>"
        + "".join("<tr>" + "".join(f"<td>{_text(c)}</td>" for c in row) + "</tr>" for row in rows)
        + "</tbody></table></div>"
    )


def _metric(value):
    return "Недоступно" if value is None else f"{value:.4f}"


def _splits(metrics):
    if metrics is None:
        return []
    if metrics.get("schema_version") != 1:
        raise ValueError("Expected evaluator metrics schema_version=1")
    return [(dataset, split, data)
            for dataset, content in metrics["quality"]["datasets"].items()
            for split, data in content["splits"].items()]


def _failures(splits):
    failures, seen = [], set()
    for dataset, split, data in sorted(splits, key=lambda s: (s[1] != "test", s[0] != "v1")):
        for case in data.get("cases", []):
            qid = case["query_id"]
            # Local IDs belong to the original dataset/split, before display escaping.
            identity = (dataset, split, qid, case["query"])
            records = {s: data["systems"].get(s, {}).get("per_query", {}).get(qid, {})
                       for s in SYSTEMS}
            failed = _failure_kinds(case, records)
            if identity not in seen and failed:
                seen.add(identity)
                failures.append((dataset, split, case, records))
    # Reserve examples for each measured failure kind and split before phenomena,
    # so the display limit cannot hide all intent-only errors behind relevance misses.
    kinds, representatives, remainder, groups, kind_groups = [], [], [], set(), set()
    for failure in failures:
        dataset, split, case, records = failure
        group = (dataset, split, case.get("phenomenon", ""))
        kind_group = (dataset, split, _failure_kinds(case, records))
        if kind_group not in kind_groups:
            kind_groups.add(kind_group)
            groups.add(group)
            kinds.append(failure)
        elif group in groups:
            remainder.append(failure)
        else:
            groups.add(group)
            representatives.append(failure)
    return kinds + representatives + remainder


def _intent_evidence(case, system, record):
    expected = record.get("expected_intent", case.get("intent", ""))
    evidence = case.get("systems", {}).get(system, {})
    predicted = evidence.get("predicted_intent",
                             (evidence.get("understanding") or {}).get("intent"))
    if record.get("observed") is not True:
        predicted = None
    accuracy = record.get("intent_accuracy") if expected and predicted else None
    return expected, predicted, accuracy


def _failure_kinds(case, records):
    relevance = any(r.get("observed") is True and r.get("answerable") is True
                    and any(r.get(k) == 0 for k in ("hit_at_1", "recall_at_4"))
                    for r in records.values())
    intent = any(_intent_evidence(case, s, r)[2] == 0 for s, r in records.items())
    return tuple(label for label, failed in (("relevance", relevance), ("intent", intent))
                 if failed)


def _catalog_section(audit):
    body = "<p>Знаменатели относятся только к проверенному индексу; экстраполяции нет.</p>"
    body += _table(["Тип", "Продукты", "Варианты"], [
        (r["name"], r["products"], r["variant_rows"]) for r in audit["counts"]["by_type"]])
    body += _table(["Диагностика", "Число", "Знаменатель", "Единица", "Определение"], [
        (key, m["count"], m["denominator"], m["unit"], m["definition"])
        for key, m in audit["diagnostics"].items()])
    body += (
        "<p>DEPO Race ST918: рабочая станция в исходной ветке «Серверы и опции → "
        "Rack-серверы». Членство в этой ветке само по себе не доказывает, что товар — "
        "полноценный сервер. Исходное дерево сохранено. Ветка «Портативные компьютеры» "
        "также требует проверки по идентичности товара: повербанк не является ноутбуком. "
        "Это известные риски классификации; наличие в текущей популяции подтверждают "
        "только примеры диагностики ниже.</p>")
    for key, metric in audit["diagnostics"].items():
        body += _details(f"Примеры: {key} (не более 10)", metric["examples"])
    return body + _details("Корни и происхождение каталога", {
        "population": audit["population"], "counts": audit["counts"]})


def _query_section(splits):
    body = (
        "<p>Это распределение размеченного корпуса, включая сгенерированные опечатки, "
        "а не реальный клиентский трафик. Логов поисков и заказов нет. Теги пересекаются; "
        "сумма по явлениям может превышать число запросов. Dev/test и дополнительный "
        "challenge показаны отдельно.</p>")
    if not splits:
        return body + "<p>Недоступно: метрики и состав корпуса не переданы.</p>"
    for dataset, split, data in splits:
        body += f"<h3>{_text(dataset)} / {_text(split)}</h3>"
        cases = data.get("cases", [])
        tags = Counter(tag for c in cases for tag in set(c.get("phenomenon", "").split("|"))
                       if tag)
        intents = Counter(c.get("intent", "unknown") for c in cases)
        body += _table(["Явление в корпусе", "Запросов"], sorted(tags.items()))
        body += _table(["Размеченное намерение", "Запросов"], sorted(intents.items()))
        body += _details("Популяция и полнота перечня случаев", {
            "population": data.get("population"), "case_count": len(cases),
            "metric_query_counts": {k: v.get("aggregate", {}).get("counts")
                                    for k, v in data["systems"].items()}})
    return body


def _failure_section(metrics, splits, failures):
    body = (
        "<p>Hit@1 и Recall@4 — попадание любого допустимого продукта. Явные "
        "relevant:false карточки дополнения исключены из качества поиска. Пустота и "
        "правило четырёх карточек используют все показанные различные продукты. "
        "Недоступный сайт исключён из знаменателей; это не нулевая точность сайта.</p>")
    body += (
        "<p>Намерение оценивается отдельно от релевантности: правильный первый товар "
        "не исключает ошибку намерения. Измеренная ошибка намерения требует наблюдения, "
        "размеченного намерения, предсказания и метрики. Отсутствие предсказания "
        "остаётся недоступным, а не ошибкой. Покрытие намерения — доля измеренных "
        "среди запросов с размеченным намерением; теги могут пересекаться.</p>")
    for dataset, split, data in splits:
        body += f"<h3>{_text(dataset)} / {_text(split)}: до и после</h3>"
        site_counts = data["systems"].get("website", {}).get("aggregate", {}).get("counts", {})
        body += (
            f"<p>Покрытие сайта: наблюдалось {_text(site_counts.get('observed', 0))} "
            f"из {_text(site_counts.get('queries', 'неизвестно'))} запросов; "
            f"недоступно {_text(site_counts.get('unavailable', 'неизвестно'))}. "
            "Вывод о превосходстве над сайтом требует не менее 100 реальных "
            "test-снимков и сравнения на общем покрытии.</p>")
        rows, phenomena = [], []
        for system in SYSTEMS:
            result = data["systems"].get(system, {})
            aggregate = result.get("aggregate", {})
            rows.extend((TITLES[system], m, _metric(aggregate.get(m)),
                         aggregate.get("denominators", {}).get(m, 0)) for m in METRICS)
            for tag, summary in result.get("per_phenomenon", {}).items():
                intent_records = [r for r in result.get("per_query", {}).values()
                                  if tag in r.get("phenomena", [])]
                eligible = sum(bool(r.get("expected_intent")) for r in intent_records)
                measured = summary.get("denominators", {}).get("intent_accuracy", 0)
                correct = sum(r.get("observed") is True and r.get("intent_accuracy") == 1
                              for r in intent_records)
                phenomena.append((tag, TITLES[system], _metric(summary.get("hit_at_1")),
                                  _metric(summary.get("recall_at_4")),
                                  summary.get("denominators", {}).get("hit_at_1", 0),
                                  summary.get("denominators", {}).get("recall_at_4", 0),
                                  _metric(summary.get("intent_accuracy")),
                                  f"{correct} / {measured}", eligible, eligible - measured,
                                  _metric(summary.get("metric_coverage", {})
                                          .get("intent_accuracy"))))
        body += _table(["Система", "Метрика", "Значение", "Знаменатель"], rows)
        body += _table(["Явление", "Система", "Hit@1", "Recall@4", "N Hit", "N Recall",
                        "Точность намерения", "Верно / измерено намерений",
                        "Размечено намерений", "Намерение недоступно", "Покрытие намерения"],
                       phenomena)
        body += _table(["Порог движка", "Измерено", "Цель", "Итог"], [
            (name, _metric(threshold.get("value")), _metric(threshold.get("target")),
             {True: "Пройден", False: "Не пройден"}.get(threshold.get("passed"),
                                                        "Недоступно"))
            for name, threshold in data.get("thresholds", {}).items()])
        body += _details("Покрытие сайта, сравнения и пороги", {
            "website_evidence": data.get("website_evidence"),
            "comparisons": data.get("comparisons"), "thresholds": data.get("thresholds")})
    body += f"<h3>Измеренные разборы провалов: {min(len(failures), 20)}</h3>"
    if len(failures) < 10:
        body += "<p>Недостаточно данных: требуется минимум 10 фактически измеренных провалов.</p>"
    for dataset, split, case, records in failures[:20]:
        body += (
            f"<article class='failure'><h4>{_text(case['query'])}</h4>"
            f"<p>{_text(dataset)} / {_text(split)}; {_text(case['query_id'])}. "
            f"Размеченное явление: {_text(case.get('phenomenon', ''))}. "
            "Ниже наблюдаемые ранги и метрики; тег описывает запрос, "
            "но сам по себе не доказывает причинность провала.</p>")
        target = case.get("expected_product_keys") or case.get("expected_category")
        body += f"<p>Размеченная цель: {_text(target)}.</p>"
        intent_rows = []
        for system, record in records.items():
            expected, predicted, accuracy = _intent_evidence(case, system, record)
            outcome = {0: "Ошибка намерения", 1: "Намерение верно"}.get(accuracy, "Недоступно")
            intent_rows.append((TITLES[system], expected or "Недоступно",
                                predicted or "Недоступно", outcome))
        body += _table(["Система", "Ожидаемое намерение", "Предсказанное намерение",
                        "Итог намерения"], intent_rows)
        body += _table(["Система", "Hit@1", "Recall@4", "Карточек", "Наблюдение"], [
            (TITLES[s], _metric(r.get("hit_at_1")), _metric(r.get("recall_at_4")),
             r.get("result_count"), "измерено" if r.get("observed") else "недоступно")
            for s, r in records.items()])
        for system, record in records.items():
            if not record.get("observed"):
                outcome = "Сравнение недоступно: фактической выдачи нет."
            elif record.get("recall_at_4") == 0:
                outcome = "Цель отсутствует в первых четырёх кандидатах без явных дополнений."
            elif record.get("hit_at_1") == 0:
                outcome = "Первая позиция ошибочна. "
                if record.get("recall_at_4") is not None:
                    outcome += "Цель найдена в пределах top-4."
                else:
                    outcome += "Наличие цели в top-4 не измерено."
            elif record.get("hit_at_1") == 1:
                outcome = "Цель найдена на первой позиции."
            else:
                outcome = "Выдача наблюдалась, но метрика релевантности недоступна."
            body += f"<p>{_text(TITLES[system])}: {_text(outcome)}</p>"
        body += _table(["Система", "Позиция показа", "Товар", "Ключ", "Дополнение"], [
            (TITLES[system], position, card.get("name", ""), card.get("product_key", ""),
             "да" if card.get("relevant") is False else "нет явного флага дополнения")
            for system in SYSTEMS
            for position, card in enumerate(
                (case.get("systems", {}).get(system, {}).get("results") or [])[:4], 1)])
        body += _details("Ожидание, фактические товары и объяснения", case) + "</article>"
    if metrics:
        body += _details("Происхождение метрик и ограничения", {
            k: v for k, v in metrics["quality"].items() if k != "datasets"})
        body += _details("Задержки: движок и HTTP отдельно", metrics.get("latency"))
        body += _details("Команда измерения и контрольная сумма качества", {
            "command": metrics.get("command"),
            "quality_sha256": metrics.get("quality_sha256")})
    return body


def _recommendation_section(audit, splits, known_keys):
    body = _table(["Основание", "Действие", "Число / знаменатель"], [
        (r["diagnostic"], r["action"], f"{r['count']} / {r['denominator']} {r['unit']}")
        for r in audit["recommendations"]])
    body += (
        "<p>Для провалов жаргона и переименований проверить алиасы с источниками; "
        "для провалов категорий — назначение и исходную ветку; для неясных назначений "
        "добавить проверенные описания. Теги провалов — кандидаты для проверки, "
        "а не доказательство отсутствия конкретного алиаса.</p>"
        "<h3>Находимость по естественным запросам</h3>"
        "<p>Проверяется только top-4 на natural-запросах с единственным явным ключом. "
        "Категорийные и искусственно испорченные запросы не доказывают ненахождение "
        "продукта. Отсутствие успеха на проверенных запросах не означает невозможность "
        "найти товар любым естественным запросом. Непроверенные продукты остаются "
        "неизмеренными.</p>")
    rows = []
    for dataset, split, data in splits:
        attempts = defaultdict(list)
        outside_index = set()
        for case in data.get("cases", []):
            tags = case.get("phenomenon", "").split("|")
            if "natural" not in tags or "generated" in tags:
                continue
            record = data["systems"].get("engine", {}).get("per_query", {}).get(case["query_id"])
            if not record or not record.get("observed"):
                continue
            keys = [key for key in case.get("expected_product_keys", "").split("|") if key]
            if len(keys) == 1 and record.get("recall_at_4") is not None:
                if keys[0] in known_keys:
                    attempts[keys[0]].append((case["query"], record["recall_at_4"]))
                else:
                    outside_index.add(keys[0])
        missed = {key: values for key, values in attempts.items() if not any(v for _, v in values)}
        rows.append((dataset, split, len(attempts), len(missed),
                     len(known_keys) - len(attempts), len(outside_index)))
        body += _details(f"{dataset}/{split}: без успеха на проверенных natural-запросах", missed)
    body += _table(["Набор", "Сплит", "Проверено продуктов", "Без успеха top-4",
                    "Не проверено", "Цели вне индекса"], rows)
    return body + _details("Не измерено каталоговым аудитом", audit["not_measured"])


def _financial_section(model):
    assumptions, prices = model["assumptions"], model["prices"]
    body = (
        "<p>Сценарная модель, не измерение и не обещание роста выручки. "
        "Среднее положительных непротиворечивых цен уникальных SKU — прокси корзины, "
        "не фактический средний чек. Нулевые и неизвестные цены исключены; "
        "каждый SKU учитывается один раз во всех продуктах. SKU с противоречивой "
        "ценой или валютой исключены. RUB и RUR считаются обозначениями рубля, "
        "конвертации валют нет; восстановление и конверсия являются допущениями.</p>")
    population = model["catalogue_price_population"]
    body += _table(["Допущение / показатель", "Значение"], [
        ("Поисков в день (SPEC)", assumptions["searches_per_day"]),
        ("Доля неудачных (SPEC)", f"{assumptions['failure_rate']:.0%}"),
        ("Конверсия восстановленных (SPEC)",
         " … ".join(f"{value:.0%}" for value in assumptions["conversion_range"])),
        ("Горизонт, дней", assumptions["days"]),
        ("Исходных строк вариантов", population["raw_row_count"]),
        ("Повторных строк SKU (сверх первой)", population["duplicate_row_count"]),
        ("Уникальных SKU (знаменатель)", prices["total_count"]),
        ("SKU с положительной непротиворечивой ценой", prices["known_count"]),
        ("SKU только с неизвестной/нулевой ценой", prices["excluded_unknown_count"]),
        ("SKU исключено из-за конфликтов", prices["excluded_conflict_count"]),
        ("Средняя цена / прокси корзины, RUB", prices["mean"]),
        ("Медианная цена, RUB", prices["median"]),
        ("Неудачных запросов в день (модель)", model["daily_failed_queries"])])

    def bounds(value):
        def money(amount):
            text = format(Decimal(str(amount)), "f")
            whole, _, fraction = text.partition(".")
            return whole + "." + fraction.ljust(2, "0")

        return ("Недоступно" if value is None
                else f"{money(value['low'])} … {money(value['high'])}")

    body += _table([
        "Допущение восстановления", "Восстановлено/день", "Заказы/день", "Заказы/период",
        "Выручка RUB/день", "Выручка RUB/период"], [
        (f"{s['recovery_rate']:.0%}", s["daily_recovered_queries"],
         bounds(s["modeled_incremental_orders"]["daily"]),
         bounds(s["modeled_incremental_orders"]["period"]),
         bounds(s["modeled_incremental_revenue"]["daily"]),
         bounds(s["modeled_incremental_revenue"]["period"])) for s in model["scenarios"]])
    return body + _details("Формулы, источники допущений и ограничения", model)


def _business_section(report):
    body = (
        "<p>Предложения требуют проверки человеком перед изменением словаря или каталога. "
        "Синтетические события не являются клиентским трафиком. Деньги — сценарная "
        "модель с допущениями, а не измеренные продажи.</p>")
    if report is None or report["status"] == "unavailable_no_events":
        body += (
            "<p>Нет доступных событий поиска. Запишите JSONL: для каждого ответа поиска "
            "создайте событие через search.events.build_event(query, response, elapsed_ms, "
            "context={'source': 'observed_demo'}), затем search.events.append_event(path, event). "
            "Для синтетических данных укажите context.source='fixture' или 'mock'. "
            "Повторите python -m search.analytics --events events.jsonl "
            "с теми же --index, --metrics и --output.</p>")
    if report is not None:
        body += _table(["Статус", "Значение"], [("Отчёт", report["status"])])
        body += _details("Источники событий и диагностика загрузки", {
            "source_counts": report["source_counts"], "diagnostics": report["diagnostics"]})
        for key, title in (
            ("analyst", "Аналитик неудачных поисков: кластеры"),
            ("content_manager", "Контент-менеджер: алиасы и пробелы каталога"),
            ("product_manager", "Продакт: отчёт о спросе"),
            ("ecom", "E-com: деньги и допущения"),
        ):
            payload = json.dumps(report[key], ensure_ascii=False, indent=2, allow_nan=False)
            body += f"<div id='business-{key}'><h3>{title}</h3><pre>{_text(payload)}</pre></div>"
    # Preserve the original five sections and their anchors as a group.
    return "<article id='business-agents'><h2>Агенты для бизнеса</h2>" + body + "</article>"


def render_report(products, metrics=None, *, source_population="unspecified", source_metadata=None,
                  business_report=None):
    """Render escaped HTML; missing evidence remains visibly unavailable."""
    audit = audit_catalog(products, source_population=source_population,
                          source_metadata=source_metadata)
    model = catalogue_effect_scenarios(products)
    splits = _splits(metrics)
    failures = _failures(splits)
    sections = [
        ("catalog", "1. Каталог", _catalog_section(audit)),
        ("queries", "2. Запросы", _query_section(splits)),
        ("failures", "3. Поломки: до и после", _failure_section(metrics, splits, failures)),
        ("recommendations", "4. Рекомендации каталогу",
         _recommendation_section(audit, splits, {p.product_key for p in products})),
        ("financial", "5. Модель эффекта в деньгах", _financial_section(model))]
    return (
        "<!doctype html><html lang='ru'><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Аналитика умного поиска Softline</title><style>"
        "body{font:16px/1.55 system-ui,sans-serif;max-width:1150px;margin:auto;padding:24px;"
        "color:#172b3a;background:#f7f9fc}h1,h2{color:#123b63}section,article{background:white;"
        "padding:20px;margin:24px 0;border:1px solid #d4dfe9;border-radius:8px}"
        "table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:8px;"
        "text-align:left;border:1px solid #cdd7e1;vertical-align:top}th{background:#e7eff7}"
        "pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.scroll{overflow:auto}"
        "summary{cursor:pointer;font-weight:600}details{margin:12px 0}a{color:#164d81}"
        "</style><header><h1>Аналитика умного поиска Softline</h1>"
        f"<p>Популяция: {_text(audit['population']['label'])}. "
        f"Продуктов: {audit['counts']['products']}; "
        f"вариантов: {audit['counts']['variant_rows']}.</p>"
        "<p>Наблюдения каталога, результаты размеченного корпуса и сценарные деньги "
        "имеют разные источники и знаменатели.</p></header><nav>"
        + " · ".join(f"<a href='#{key}'>{title}</a>" for key, title, _ in sections)
        + " <span class='business-nav'> · "
        "<a href='#business-agents'>Агенты для бизнеса</a></span></nav><main>"
        + "".join(f"<section id='{key}'><h2>{title}</h2>{body}</section>"
                  for key, title, body in sections)
        + _business_section(business_report)
        + "</main></html>")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, default=project_path("data/index"))
    parser.add_argument("--metrics", type=Path, default=project_path("reports/metrics.json"))
    parser.add_argument("--output", type=Path, default=project_path("reports/analytics.html"))
    parser.add_argument("--events", type=Path, help="Optional schema-v1 search events JSONL")
    parser.add_argument("--knowledge", type=Path, default=project_path("knowledge"))
    parser.add_argument("--source-population", choices=POPULATIONS)
    args = parser.parse_args()
    try:
        products = load_products(args.index)
        directory = args.index if args.index.is_dir() else args.index.parent
        meta_path = directory / "metadata.json"
        metadata = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        population = args.source_population or metadata.get("source_population", "unspecified")
        provenance = json.loads(project_path("tests/fixtures/feed_provenance.json").read_text())
        if not args.source_population and population == "unspecified":
            if metadata.get("source_sha256") == provenance["fixture_sha256"]:
                population = "stratified_fixture"
            elif metadata.get("source_sha256") == provenance["source_sha256"]:
                population = "full_catalog"
        metrics = json.loads(args.metrics.read_text(encoding="utf-8"))
        product_path = args.index if args.index.is_file() else directory / "products.json"
        with product_path.open("rb") as stream:
            product_hash = hashlib.file_digest(stream, "sha256").hexdigest()
        artifacts = metrics.get("quality", {}).get("artifacts", {})
        hashes = {value.get("sha256") for key, value in artifacts.items()
                  if Path(key).name == "products.json"}
        if hashes and product_hash not in hashes:
            raise ValueError("Evaluator products.json SHA256 differs from report index")
        metadata["analytics_products_sha256"] = product_hash
        metadata["analytics_metrics"] = {
            "path": str(args.metrics),
            "sha256": hashlib.sha256(args.metrics.read_bytes()).hexdigest()}
        business = (build_report(args.events, products, knowledge_dir=args.knowledge)
                    if args.events is not None and args.events.is_file() else None)
        output = render_report(products, metrics, source_population=population,
                               source_metadata=metadata, business_report=business)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
