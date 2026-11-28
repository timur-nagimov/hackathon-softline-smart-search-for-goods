"""Documentation contracts; numeric fixtures here are synthetic, never published."""

import importlib.util
import json
import os
import re
import subprocess
import sys
from decimal import ROUND_HALF_UP, Decimal
from html import unescape
from pathlib import Path

import pytest
from lxml import html as html_document

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "readme_metrics", ROOT / "scripts/update_readme_metrics.py"
)
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


def run(*args, **kwargs):
    return subprocess.run(
        args, cwd=ROOT, text=True, capture_output=True, timeout=90, check=True, **kwargs
    )


def synthetic_report():
    systems = {}
    for name, value, n in (("engine", .8125, 16), ("naive", .25, 16), ("website", None, 0)):
        systems[name] = {"aggregate": {
            **dict.fromkeys((key for key, _ in generator.METRICS), value),
            "denominators": dict.fromkeys((key for key, _ in generator.METRICS), n),
        }}
    return {"schema_version": 1, "quality": {
        "catalogue": {"products": 23, "variants": 41, "scope": "synthetic_test_only"},
        "datasets": {"v1": {"splits": {"test": {"systems": systems}}}},
    }, "latency": {"p95_ms": 999}}


def test_readme_regenerates_from_current_evidence():
    run(sys.executable, "scripts/update_readme_metrics.py", "--check")
    report = ROOT / "reports/metrics.json"
    if report.exists():
        data = json.loads(report.read_text())
        assert (ROOT / "reports/metrics.md").is_file()
        assert data["quality"]["artifacts"]
        assert generator.render(data) in (ROOT / "README.md").read_text()
        from search.eval import render_markdown

        assert render_markdown(data) == (ROOT / "reports/metrics.md").read_text()
        assert data["quality_sha256"] == generator.quality_digest(data["quality"])
    else:
        assert generator.PENDING in (ROOT / "README.md").read_text()


def test_synthetic_metrics_exact_source_and_missing_values(tmp_path):
    report = synthetic_report()
    rendered = generator.render(report)
    assert "0.812500 (n=16) | 0.250000 (n=16) | недоступно (n=0)" in rendered
    assert "23 продуктов, 41 SKU" in rendered
    assert "synthetic_test_only" in rendered
    report["latency"]["p95_ms"] = 123
    assert generator.render(report) == rendered
    report["quality"]["datasets"]["v1"]["splits"]["test"]["systems"]["engine"][
        "aggregate"]["hit_at_1"] = .75
    assert generator.render(report) != rendered
    readme = tmp_path / "README.md"
    readme.write_text("prefix\n<!-- metrics:start -->\nstale\n<!-- metrics:end -->\nsuffix\n")
    path = tmp_path / "synthetic.json"
    path.write_text(json.dumps(report))
    run(sys.executable, "scripts/update_readme_metrics.py", "--report", str(path),
        "--readme", str(readme))
    run(sys.executable, "scripts/update_readme_metrics.py", "--report", str(path),
        "--readme", str(readme), "--check")
    assert readme.read_text().startswith("prefix\n")
    assert readme.read_text().endswith("suffix\n")
    readme.write_text(readme.read_text().replace("0.750000", "0.999999"))
    with pytest.raises(subprocess.CalledProcessError):
        run(sys.executable, "scripts/update_readme_metrics.py", "--report", str(path),
            "--readme", str(readme), "--check")


@pytest.mark.parametrize("value", [True, "0.9", -1, 1.1, float("nan"), float("inf")])
def test_invalid_metric_never_published(value):
    with pytest.raises(ValueError):
        generator.number(value)


def test_synthetic_zero_denominator_and_schema_rejected():
    report = synthetic_report()
    report["schema_version"] = 2
    with pytest.raises(ValueError, match="unsupported"):
        generator.render(report)
    report["schema_version"] = 1
    report["quality"]["datasets"]["v1"]["splits"]["test"]["systems"]["website"][
        "aggregate"]["hit_at_1"] = 0
    with pytest.raises(ValueError, match="null"):
        generator.render(report)


def test_quality_hash_matches_evaluator_serialization_and_rejects_tampering():
    import hashlib

    report = synthetic_report()
    expected = hashlib.sha256(json.dumps(
        report["quality"], sort_keys=True, ensure_ascii=False, allow_nan=False
    ).encode()).hexdigest()
    report["quality_sha256"] = expected
    assert expected in generator.render(report)
    report["quality"]["catalogue"]["products"] += 1
    with pytest.raises(ValueError, match="quality_sha256"):
        generator.render(report)


def test_missing_or_failed_report_cannot_retain_prior_success(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text(generator.update("<!-- metrics:start --><!-- metrics:end -->",
                                      generator.render(synthetic_report())))
    missing = tmp_path / "missing.json"
    run(sys.executable, "scripts/update_readme_metrics.py", "--report", str(missing),
        "--readme", str(readme))
    assert generator.PENDING in readme.read_text()
    assert "0.812500" not in readme.read_text()
    missing.write_text(json.dumps({"schema_version": 1, "quality": {}}))
    with pytest.raises(subprocess.CalledProcessError):
        run(sys.executable, "scripts/update_readme_metrics.py", "--report", str(missing),
            "--readme", str(readme))
    assert generator.PENDING in readme.read_text()


def test_real_fixture_documented_entry_commands(tmp_path):
    readme = (ROOT / "README.md").read_text()
    first = re.findall(r"```bash\n(.*?)```", readme, re.S)[0].strip().splitlines()
    assert len(first) == 3
    assert first[0] == "bash scripts/install.sh"
    assert first[1] == (
        "uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml"
    )
    assert first[2] == "bash scripts/demo.sh"
    # The same CLI, with isolated output so tests cannot replace a user's full index.
    index = tmp_path / "index"
    built = run(*first[1].split(), "--output", str(index))
    assert json.loads(built.stdout)["variants"] == 2263
    env = {**os.environ, "SEARCH_INDEX_DIR": str(index)}
    env.pop("OPENAI_API_KEY", None)
    env.pop("SEARCH_LLM_API_KEY", None)
    smoke = run("bash", "scripts/demo.sh", "--smoke", env=env)
    assert "200" in smoke.stdout
    assert "GET /search?q=сервер: 200" in smoke.stdout
    assert "GET /suggest?q=аст: 200" in smoke.stdout
    assert "Умный поиск" in smoke.stdout or "Softline" in smoke.stdout
    tracked = run("git", "ls-files", "data/feed.xml", "data/index").stdout
    assert not tracked


def test_pitch_queries_through_real_http(tmp_path):
    from fastapi.testclient import TestClient

    from search.api import create_app
    from search.feed import parse_feed

    products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    by_key = {product.product_key: product for product in products}
    pitch = (ROOT / "docs/pitch.md").read_text()
    # Execute the published table itself, including all ten organiser queries.
    table = pitch.split("| Время |", 1)[1].split("## До/после", 1)[0]
    queries = re.findall(r"`([^`]+)`", table)
    assert len(queries) == 15 and len(set(queries)) == 15
    targets = {
        "astra linux": "group:121231",
        "Microsoft Office для дома и бизнеса": "group:391338",
        "kaspersky small office security": "group:3761",
        "крипто про csp 5.0": "group:22268",
        "anydesk": "group:306539", "сканер-вс": "group:46421",
        "max patrol": "group:437421", "365": "group:165034",
    }
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        for path in ("/", "/app.js", "/style.css"):
            assert client.get(path).status_code == 200
        for query in [*queries, "резервное копирование на 17 устройств"]:
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200, query
            data = response.json()
            cards = data["results"]
            assert len({card["product_key"] for card in cards}) >= 4, query
            for card in cards:
                product = by_key[card["product_key"]]
                assert card["selected_sku"] in {v.sku for v in product.variants}
                assert card["explanation"] and card["section"]
            if query in targets:
                assert cards[0]["product_key"] == targets[query], query
            if query == "крипто про csp 5.0":
                card = cards[0]
                variant = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
                assert "5.0" in variant["name"]
                assert card["price"] == variant["price"]
            if query == "кибер бэкап":
                assert all("1033" in card["category_ids"] for card in cards[:4])
            if query == "мтс":
                assert {card["product_key"] for card in cards[:3]} == {
                    "group:414326", "group:447242", "group:447243",
                }
            if query == "сервер":
                assert all(card["product_type"] == "электроника" for card in cards[:4])
            if query == "офис на 10 человек на линуксе":
                requirements = data["understanding"]["constraints"]
                assert requirements["users"] == 10 and requirements["os"] == ["Linux"]
                card = cards[0]
                # This fixture SKU documents neither seat capacity nor operating system.
                if card["selected_sku"] == "3040":
                    assert card["constraint_status"]["users"] == "unknown"
                    assert card["constraint_status"]["os"] == "unknown"
                for key in ("users", "os"):
                    status = card["constraint_status"][key]
                    assert status in {"match", "unknown", "conflict"}
                    if status != "match":
                        assert f"{key} ({status})" in card["explanation"]
                cue = next(row for row in table.splitlines() if f"`{query}`" in row)
                assert "10 пользователей и Linux" in cue
                assert "выбранного SKU" in cue
                assert "статус unknown, пригодность лицензии не подтверждена" in cue
                assert "подходящий SKU" not in cue
        assert client.get("/suggest", params={"q": "аст"}).json()["products"]
        site = client.get("/search", params={"q": "сервер", "mode": "site"}).json()
        assert site["baseline"]["status"] == "unavailable_missing"
        assert site["results"] == []


def test_fetch_entry_preserves_genuine_fixture_bytes(tmp_path):
    # Exercise the actual downloader and validator without another external acquisition.
    fixture = ROOT / "tests/fixtures/feed_sample.xml"
    destination = tmp_path / "feed.xml"
    env = {**os.environ, "FEED_URL": fixture.as_uri()}
    run("bash", "scripts/fetch_data.sh", str(destination), env=env)
    assert destination.read_bytes() == fixture.read_bytes()


def test_pitch_scenario_and_evidence_links():
    pitch = (ROOT / "docs/pitch.md").read_text()
    queries = (
        "astra linux", "Microsoft Office для дома и бизнеса", "kaspersky small office security",
        "крипто про csp 5.0", "anydesk", "кибер бэкап", "сканер-вс", "мтс", "max patrol", "365",
        "сервер", "фыекф дштгч", "мдаемон", "антивирь", "офис на 10 человек на линуксе",
    )
    for query in queries:
        assert f"`{query}`" in pitch
    assert "```mermaid" in pitch
    assert "4:10–5:00" in pitch
    assert "T-1036" in pitch
    for path in (ROOT / "README.md", ROOT / "docs/pitch.md"):
        text = path.read_text()
        assert "STATUS.md" in text and "qa.md" in text
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if "://" not in target:
                assert (path.parent / target.split("#")[0]).exists(), target


def test_published_pitch_matches_real_reports_and_analytics():
    """Published claims use the actual pinned reports, including failed coverage."""
    report = json.loads((ROOT / "reports/metrics.json").read_text())
    pitch = (ROOT / "docs/pitch.md").read_text()
    readme = (ROOT / "README.md").read_text()
    html = unescape((ROOT / "reports/analytics.html").read_text())
    split = report["quality"]["datasets"]["v1"]["splits"]["test"]
    for label, key in (("Hit@1", "hit_at_1"), ("success@4", "recall_at_4"),
                       ("Пустая выдача", "empty_rate")):
        engine = split["systems"]["engine"]["aggregate"]
        naive = split["systems"]["naive"]["aggregate"]
        assert (f"| {label} (n={engine['denominators'][key]}) | "
                f"{naive[key]:.6f} | {engine[key]:.6f} |") in pitch
    assert report["quality_sha256"] in pitch and report["quality_sha256"] in html
    challenge = report["quality"]["datasets"]["challenge"]["splits"]["test"]
    intent = challenge["systems"]["engine"]["aggregate"]["intent_accuracy"]
    outcome = "**пройден**" if intent >= 0.9 else "**провал**"
    assert f"{intent:.6f}" in pitch and outcome in pitch
    counts = split["systems"]["website"]["aggregate"]["counts"]
    assert counts["observed"] == 155 and counts["unavailable"] == 14
    for doc in (pitch, readme):
        assert f"{counts['observed']}/{counts['queries']}" in doc
        assert "1d213d3e" in doc and "T-1155/1156/1157" in doc
    parsed = html_document.fromstring(html)
    for key, count, denominator, unit in (
        ("large_families", 6, 12538, "products"),
        ("unknown_price_variants", 80269, 136040, "variant_rows"),
        ("all_unknown_price_products", 2656, 12538, "products"),
        ("category_anomalies", 5, 12538, "products"),
    ):
        rows = parsed.get_element_by_id("catalog").xpath(".//tr[td[1]=$key]", key=key)
        assert len(rows) == 1
        cells = [cell.text_content() for cell in rows[0].xpath("./td")]
        assert [int(re.sub(r"\s", "", value)) for value in cells[1:3]] == [count, denominator]
        assert cells[3] == unit
        assert str(count) in pitch and str(denominator) in pitch
    assert "DEPO Race ST918" in pitch and "DEPO Race ST918" in html
    financial = parsed.get_element_by_id("financial")
    model = next(value for pre in financial.xpath(".//pre")
                 if (value := json.loads(pre.text_content())).get("kind")
                 == "financial_scenario_model")
    assert model["prices"]["known_count"] == 55771
    assert model["prices"]["mean"] == 404346.8391133385
    assert model["prices"]["median"] == 63100
    for value in ("55771", "404346.8391133385", "63100"):
        assert value in pitch
    expected_ranges = (("12130405.17", "24260810.35"),
                       ("30326012.93", "60652025.87"),
                       ("60652025.87", "121304051.73"))
    for scenario, expected_range in zip(model["scenarios"], expected_ranges, strict=True):
        period = scenario["modeled_incremental_revenue"]["period"]
        for bound, expected in zip(("low", "high"), expected_range, strict=True):
            amount = Decimal(str(period[bound]))
            assert amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) == Decimal(expected)
            assert expected in pitch
            rubles = amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            assert f"{rubles}₽" in re.sub(r"\s", "", financial.text_content())
    assert "это не средний чек" in pitch
    assert "Модель не доказывает причинный рост" in pitch
    # Dated ledger references must not turn old missing-module observations into current claims.
    assert "T-1140" in readme and "fde8ab3" in readme and "N11–N15" in readme
    assert "26.11.2026 12:03 UTC" in readme


AGENT_UNFINISHED = ("T-1658", "T-1676", "T-1682", "T-1685", "T-1688", "T-1699", "T-1710",
                    "T-1751")
AGENT_START, AGENT_END = "<!-- agent-metrics:start -->", "<!-- agent-metrics:end -->"


def agent_block(markdown):
    """The two measurement tables copied verbatim from reports/agent_metrics.md."""
    lines = markdown.splitlines()
    first = next(i for i, line in enumerate(lines) if line.startswith("| Test set | System"))
    second = next(i for i, line in enumerate(lines) if line.startswith("| Test set | Attempts"))
    selected = []
    for start in (first, second):
        end = start
        while end < len(lines) and lines[end].startswith("|"):
            end += 1
        selected.extend([*lines[start:end], ""])
    return "\n".join(selected).rstrip()


def refresh_agent_blocks():
    """Regenerate the agent tables in README and the agent pitch from the report."""
    block = agent_block((ROOT / "reports/agent_metrics.md").read_text())
    for name in ("README.md", "docs/pitch-agent.md"):
        path = ROOT / name
        head, tail = path.read_text().split(AGENT_START)
        _, rest = tail.split(AGENT_END)
        path.write_text(head + AGENT_START + "\n" + block + "\n" + AGENT_END + rest)


def agent_systems(report):
    return {name: {system: report["datasets"][name]["splits"]["test"]["systems"][system]
                   for system in ("agent", "rules")} for name in ("b2b", "main", "challenge")}


def test_agent_tables_equal_final_report():
    report = json.loads((ROOT / "reports/agent_metrics.json").read_text())
    block = agent_block((ROOT / "reports/agent_metrics.md").read_text())
    for name in ("README.md", "docs/pitch-agent.md"):
        text = (ROOT / name).read_text()
        assert text.count(AGENT_START + "\n" + block + "\n" + AGENT_END) == 1, name
    # Every table cell must equal the JSON value, never prose.
    systems = agent_systems(report)
    for dataset in systems:
        for system in ("agent", "rules"):
            quality = systems[dataset][system]["quality"]
            row = next(line for line in block.splitlines()
                       if line.startswith(f"| {dataset} | {system} |"))
            cells = [cell.strip() for cell in row.strip("|").split("|")]
            assert cells[3] == f"{quality['hit_at_1']:.6f}"
            assert cells[4] == f"{quality['recall_at_4']:.6f}"
            assert cells[5] == f"{quality['intent_accuracy']:.6f}"


def test_agent_prose_numbers_come_from_report_and_keep_failures():
    report = json.loads((ROOT / "reports/agent_metrics.json").read_text())
    readme = (ROOT / "README.md").read_text()
    pitch = (ROOT / "docs/pitch-agent.md").read_text()
    systems = agent_systems(report)
    main_agent = systems["main"]["agent"]["quality"]["hit_at_1"]
    main_rules = systems["main"]["rules"]["quality"]["hit_at_1"]
    assert main_agent < 0.95 and main_agent < main_rules
    assert report["main_page_gate"]["pass_"] is False
    challenge_agent = systems["challenge"]["agent"]["quality"]["intent_accuracy"]
    challenge_rules = systems["challenge"]["rules"]["quality"]["intent_accuracy"]
    spend = report["economics"]["successful_response_spend_rub"]
    per_query = {name: systems[name]["agent"]["actual_usage_economics"]["cost_per_query_rub"]
                 for name in systems}
    rows = {name: systems[name]["agent"]["quality"]["counts"]["queries"] for name in systems}
    assert abs(sum(per_query[n] * rows[n] for n in systems) - spend) < 1e-6
    assert sum(rows.values()) == 274
    for doc in (readme, pitch):
        for value in (main_agent, main_rules, challenge_agent, challenge_rules):
            assert f"{value:.6f}" in doc
        assert f"{spend:.4f} RUB" in doc
        for value in per_query.values():
            assert f"{value:.6f}" in doc
        assert "хуже правил" in doc and "остаются на правилах" in doc.replace("**", "")
        assert "indeterminate" in doc
        flat = " ".join(doc.split())
        assert "T-1748" in flat and ("после замера" in flat)
        assert "не измерен" in flat or "не отражён" in flat
        for task in AGENT_UNFINISHED:
            assert task in doc
        assert "78f491ec" in doc
    assert report["git_sha"] in readme and report["git_sha"] != ""
    assert report["unfinished_not_in_main"] == [t for t in AGENT_UNFINISHED if t != "T-1751"]
    assert report["router"]["included"] is False
    b2b = systems["b2b"]
    assert (f"| {b2b['agent']['b2b']['unsuitable_count']} | "
            f"{b2b['rules']['b2b']['unsuitable_count']} |") in pitch
    comparison = report["datasets"]["b2b"]["splits"]["test"]["comparison"]
    assert comparison["status"] == "indeterminate"
    assert f"{len(comparison['shared_judged_ids'])} общих судимых" in pitch
    # Modeled monthly cost: explicit assumption times the measured per-query price.
    for name in per_query:
        assert f"{15000 * per_query[name]:.0f}" in pitch
    for name in rows:
        row = report["datasets"][name]["provider_reliability"]
        assert f"{row['errors']} из {row['attempts']}" in readme
        assert f"{row['errors']} из {row['attempts']}" in pitch


def test_agent_docs_have_no_placeholders_switch_or_unqualified_claims():
    readme = (ROOT / "README.md").read_text()
    pitch = (ROOT / "docs/pitch-agent.md").read_text()
    search_pitch = (ROOT / "docs/pitch.md").read_text()
    for path in (ROOT / "docs/pitch-agent.md", ROOT / "docs/pitch.md", ROOT / "README.md"):
        text = path.read_text()
        assert "TBD" not in text, path
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if "://" not in target:
                assert (path.parent / target.split("#")[0]).exists(), target
    for text in (readme, search_pitch, pitch):
        assert "Как сейчас на сайте" not in text
        assert "переключить сайт" not in text
        assert "<50" not in text and "< 50" not in text
    assert "aliases.yaml#webinar-history-1" in pitch
    assert "unavailable_no_events" in pitch
    assert "155 из 169" in pitch
    assert "ноль карточек" in pitch.lower().replace("**", "")
    assert "стоит 0 RUB" in pitch and "не доказывает" in pitch
    assert "Модель (не измерение)" in pitch
    for criterion in ("Соответствие задаче", "Техническая корректность",
                      "Потенциал внедрения", "Готовность", "Агентность",
                      "Экономика эксплуатации"):
        assert criterion in pitch
    assert (ROOT / "knowledge/agent_replay/final_eval").is_dir()


def test_agent_markdown_key_figures_equal_json():
    report = json.loads((ROOT / "reports/agent_metrics.json").read_text())
    markdown = (ROOT / "reports/agent_metrics.md").read_text()
    for dataset, systems in agent_systems(report).items():
        for system, data in systems.items():
            row = next(line for line in markdown.splitlines()
                       if line.startswith(f"| {dataset} | {system} |"))
            cells = [cell.strip() for cell in row.strip("|").split("|")]
            quality = data["quality"]
            counts = quality["counts"]
            assert cells[2] == f"{data['operations']['queries']}/{counts['queries']}"
            assert cells[3:6] == [f"{quality['hit_at_1']:.6f}", f"{quality['recall_at_4']:.6f}",
                                  f"{quality['intent_accuracy']:.6f}"]
            ops = data["operations"]
            assert cells[8] == f"{ops['cost_per_query_rub']:.6f}"
            assert cells[9] == f"{ops['fast_path_share'] * 100:.2f}%"
    spend = report["economics"]["successful_response_spend_rub"]
    assert f"**{spend:.6f} RUB**" in markdown
    assert report["economics"]["attempts"] == 199 and report["economics"]["provider_errors"] == 23
    assert report["economics"]["actual_billed_spend_rub"] is None


def test_agent_empty_result_cause_is_stated_from_report():
    report = json.loads((ROOT / "reports/agent_metrics.json").read_text())
    agent = report["datasets"]["main"]["splits"]["test"]["systems"]["agent"]
    empty = [row for row in agent["per_query"].values() if not row["top4"]]
    nonsense = [row for row in empty if row["predicted_intent"] == "nonsense"]
    by_llm = [row for row in nonsense if row["trace"]["understood"]["source"] == "llm"]
    unanswerable = [row for row in nonsense if row["expected_intent"] == "unknown"]
    assert round(agent["quality"]["empty_rate"], 6) == round(len(empty) / 169, 6)
    for name in ("README.md", "docs/pitch-agent.md"):
        text = " ".join((ROOT / name).read_text().split())
        assert f"{len(empty)} из 169" in text
        assert f"{agent['quality']['empty_rate']:.6f}" in text
        assert f"в {len(nonsense)} из них" in text or f"В {len(nonsense)} из них" in text
        assert f"{len(by_llm)} раз" in text or f"в {len(by_llm)} —" in text
        assert f"отброшены {len(nonsense) - len(unanswerable)} запросов" in text
        assert "23 завершились" in text and "не сверен с инвойсом" in text.replace(
            "сверки с инвойсом нет", "не сверен с инвойсом")


ROUTER_START, ROUTER_END = "<!-- router-metrics:start -->", "<!-- router-metrics:end -->"


def router_report():
    return json.loads((ROOT / "reports/agent_router_metrics.json").read_text())


def router_block():
    text = (ROOT / "README.md").read_text()
    assert text.count(ROUTER_START) == text.count(ROUTER_END) == 1
    return text.split(ROUTER_START)[1].split(ROUTER_END)[0]


def router_systems(report, dataset):
    return report["datasets"][dataset]["splits"]["test"]["systems"]


def table_row(block, label):
    row = next(line for line in block.splitlines() if line.startswith(f"| {label} |"))
    return [cell.strip() for cell in row.strip("|").split("|")][1:]


def test_readme_router_figures_equal_json():
    report = router_report()
    block = router_block()
    main, challenge = router_systems(report, "main"), router_systems(report, "challenge")
    status = report["target_status"]
    expected = {}
    for label, key in (("Hit@1", "hit_at_1"), ("Recall@4", "recall_at_4"),
                       ("намерение", "intent_accuracy"), ("nDCG@10", "ndcg_at_10"),
                       ("доля выдач с четырьмя карточками", "four_card_rate"),
                       ("доля пустых выдач", "empty_rate")):
        expected[f"main test {label}"] = [f"{main[s]['quality'][key]:.3f}"
                                          for s in ("agent", "rules")]
    expected["challenge (трудные запросы) Hit@1"] = [
        f"{challenge[s]['quality']['hit_at_1']:.3f}" for s in ("agent", "rules")]
    expected["B2B test неподходящих карточек в топ-4"] = [
        str(status["b2b_test_agent_unsuitable_zero"]["value"]),
        str(status["b2b_test_rules_unsuitable_zero"]["value"])]
    for label, cells in expected.items():
        assert table_row(block, label) == cells, label
    # The router is not at parity: the README must say so, from the measured values.
    agent, rules = main["agent"]["quality"], main["rules"]["quality"]
    assert agent["four_card_rate"] < rules["four_card_rate"]
    assert agent["empty_rate"] > rules["empty_rate"] and agent["ndcg_at_10"] < rules["ndcg_at_10"]
    readme = " ".join((ROOT / "README.md").read_text().split())
    assert "Это не паритет" in readme
    prose = (f"{agent['four_card_rate']:.3f} строк против {rules['four_card_rate']:.3f}",
             f"пустых выдач {agent['empty_rate']:.3f} против {rules['empty_rate']:.0f}",
             f"nDCG@10 {agent['ndcg_at_10']:.3f} против {rules['ndcg_at_10']:.3f}",
             f"намерение выше ({agent['intent_accuracy']:.3f} против "
             f"{rules['intent_accuracy']:.3f})",
             f"Hit@1 {challenge['agent']['quality']['hit_at_1']:.3f} против "
             f"{challenge['rules']['quality']['hit_at_1']:.3f}",
             f"({status['b2b_test_agent_unsuitable_zero']['value']}), ни у правил "
             f"({status['b2b_test_rules_unsuitable_zero']['value']})")
    for phrase in prose:
        assert phrase in readme, phrase


def test_readme_router_routing_spend_and_decision_equal_json():
    report = router_report()
    block = " ".join(router_block().split())
    counts = {(row["dataset"], row["split"]): row
              for row in report["routing_measurement"]["counts"]}
    main, b2b = counts[("main", "test")], counts[("b2b", "test")]
    assert f"{main['complex']} из {main['queries']} запросов main test" in block
    assert f"{b2b['complex']} из {b2b['queries']} B2B-запросов" in block
    provider, economics = report["provider"], report["economics"]
    assert f"потрачено {economics['successful_live_spend_rub']:.2f} RUB" in block
    assert (f"{provider['live_attempts'] - provider['live_successes']} из "
            f"{provider['live_attempts']} живых вызовов завершились ошибкой") in block
    assert economics["actual_billed_spend_rub"] is None and "биллинг неизвестен" in block
    timeouts = {}
    for dataset in ("b2b", "challenge", "main"):
        rows = router_systems(report, dataset)["agent"]["per_query"].values()
        timeouts[dataset] = sum(
            any("request timed out" in note for note in row["trace"]["notes"]) for row in rows)
    assert (f"в B2B в {timeouts['b2b']} строках, в challenge в {timeouts['challenge']}, "
            f"в main в {timeouts['main']}") in block
    assert f"бюджет всего запроса — {report['default_budgets']['wall_s']} с" in block
    assert report["main_page_decision"].startswith("Keep the main page on rules")
    readme = " ".join((ROOT / "README.md").read_text().split())
    assert "Главная страница остаётся на правилах" in readme
    assert "таймауты Qwen при бюджете 4 с" in readme
    assert "agent_router_metrics.json" in readme


def test_agent_report_markdown_cells_equal_json_for_latency_unsuitable_reliability():
    report = json.loads((ROOT / "reports/agent_metrics.json").read_text())
    block = agent_block((ROOT / "reports/agent_metrics.md").read_text())
    for dataset, systems in agent_systems(report).items():
        for system, data in systems.items():
            row = next(line for line in block.splitlines()
                       if line.startswith(f"| {dataset} | {system} |"))
            cells = [cell.strip() for cell in row.strip("|").split("|")]
            paths = data["operations"]["all_paths"]
            assert cells[7] == f"{paths['p50_ms']:.2f} / {paths['p95_ms']:.2f}"
            if dataset == "b2b":
                assert cells[6] == str(data["b2b"]["unsuitable_count"])
            else:
                assert cells[6] == "not scored"
    for dataset in ("b2b", "main", "challenge"):
        reliability = report["datasets"][dataset]["provider_reliability"]
        row = next(line for line in block.splitlines()
                   if line.startswith(f"| {dataset} | ") and len(line.split("|")) == 9)
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        summary = reliability["successful_call_latency_summary"]
        assert cells[1:6] == [str(reliability["attempts"]), str(reliability["successes"]),
                              str(reliability["errors"]),
                              f"{reliability['success_rate'] * 100:.2f}%",
                              str(reliability["rules_fallback_rows"])]
        assert cells[6] == f"{summary['p50_ms']} / {summary['p95_ms']}"
