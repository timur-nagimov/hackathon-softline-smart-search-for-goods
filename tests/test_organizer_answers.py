"""Protect supplied Q&A provenance, working links and unchanged quantitative contracts."""

import hashlib
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ANSWERS = ROOT / "docs/organizer-answers-20261126.md"
SOURCE_HASHES = {
    2168: "f69091aee0d8c5b7282fe454dd8e059215c5d66f97aa03cfab4efd58556c18c1",
    2169: "61165c34bb348d8a84bffe6c209a0ef149ae0f676c79610a9aae1b8bb51de37f",
}


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def transcripts(text):
    return {
        int(message): source
        for message, source in re.findall(
            r"## Полный текст сообщения #(\d+)\n\n```text\n(.*?)\n```", text, re.S
        )
    }


def assert_sources(text):
    sources = transcripts(text)
    assert sources.keys() == SOURCE_HASHES.keys()
    for message, expected in SOURCE_HASHES.items():
        assert digest(sources[message]) == expected, f"Altered supplied message #{message}"


def assert_local_links(path):
    # SPEC embeds originals whose links use their original docs/spec/ base.
    # This curation checks normative links; byte integrity protects the appendix.
    content = path.read_text().split("## _-_-_-_-_.pdf", 1)[0]
    text = re.sub(r"```.*?```", "", content, flags=re.S)
    links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", text)
    assert links, f"No links found in {path}"
    for target in links:
        if "://" in target or target.startswith("#"):
            continue
        assert (path.parent / target.split("#", 1)[0]).is_file(), target


def test_a1_full_supplied_messages_are_unmodified_and_attributed():
    text = ANSWERS.read_text()
    assert_sources(text)
    assert "user:timur-nagimov" in text
    assert "2026-11-26" in text and "не содержит точного времени" in text
    assert "не независимо найденная официальная" in text
    assert "it's questions-answers set from organizators" in transcripts(text)[2169]


@pytest.mark.parametrize("message", [2168, 2169])
def test_a1_changed_or_missing_source_cannot_pass(message):
    text = ANSWERS.read_text()
    source = transcripts(text)[message]
    with pytest.raises(AssertionError):
        assert_sources(text.replace(source, source + "\nInvented answer"))
    with pytest.raises(AssertionError):
        assert_sources(text.replace(source, ""))


def test_a1_a2_requirements_and_unanswered_questions_are_explicit():
    text = ANSWERS.read_text().split("## Полный текст сообщения #2168", 1)[0]
    normative = (ROOT / "SPEC.md").read_text().split("## _-_-_-_-_.pdf", 1)[0]
    assert {int(i) for i in re.findall(r"\| R(\d+) \|", text)} == set(range(1, 12))
    for phrase in (
        "четыре разных продуктовых семейства", "Численные веса",
        "синтетический B2B-контекст", "Программная проверка характеристик",
        "отрицания", "UI вторичен", "онлайн-получение новых цен/акций не обязательно",
    ):
        assert phrase.casefold() in normative.casefold()
    for question in range(1, 8):
        assert re.search(rf"\| {question}:", text)
    assert "В #2169 ответы есть только на вопросы 1–5" in text
    assert "Вопросы 6–12" in text
    for status in ("локально проверено", "В работе", "пробел", "T-1216", "T-1218", "T-1157"):
        assert status.casefold() in text.casefold()


@pytest.mark.parametrize("relative", [
    "SPEC.md", "docs/organizer-answers-20261126.md", "docs/qa.md",
])
def test_a2_document_links_resolve(relative):
    assert_local_links(ROOT / relative)


def test_a2_link_checker_rejects_a_missing_evidence_file(tmp_path):
    page = tmp_path / "synthetic-document.md"
    page.write_text("[Synthetic missing evidence](missing.json)")
    with pytest.raises(AssertionError, match="missing.json"):
        assert_local_links(page)


def test_a2_original_acceptance_table_and_reference_appendix_are_unchanged():
    spec = (ROOT / "SPEC.md").read_text()
    table = spec.split("| № | Критерий | Как проверяем |\n", 1)[1].split("\n\n", 1)[0]
    assert digest(table) == "147bc4968c5a35811dbf42dfc539d207110295050b7b341023c40234f06d086a"
    appendix = spec.split("## _-_-_-_-_.pdf\n", 1)[1]
    assert digest(appendix) == "2d122d85287660529e4792c68b4f8685422e00ba9131f570fc7768aba640d33b"
    archive = (ROOT / "docs/qa.md").read_text()
    assert "исторический срез" in archive and "organizer-answers-20261126.md" in archive
    assert "Состояние на **26.11.2026, 12:03 UTC**" in archive


def test_a2_frozen_evaluation_inputs_and_provenance_unchanged():
    expected = {
        "challenge.csv": "391108ea2ecbdb6d8c09268fd27f4dd5449c98bdb6bce58a28b9f6ed2866e9ac",
        "challenge_manifest.json":
            "3fb8ba97dc229872945756bd806faf708539657a2b0ec16e77944e0321ee3f5f",
        "label_audit.json": "e3ade437a85259d5d98079b1993486b6d8bcb9acd6509dca743d55628fbf0a5d",
        "manifest.json": "fe2db0dffb5757d8ee39bdb4f2f6a9242c6c698b80f5206fe6a416a8e32ce7f3",
        "queries.csv": "c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c",
        "sku_constraints.csv":
            "9151ebeceda97c4aad0e6a09643c89ff0f8f609ade211de2c5646b2950b7ae8b",
        "sku_constraints_manifest.json":
            "d86e4d834aa737cd2f98cf4c7cb839b0a677728dcbb80f8d5851d6c9ae2fe0b6",
    }
    for name, sha256 in expected.items():
        assert hashlib.sha256((ROOT / "data/eval" / name).read_bytes()).hexdigest() == sha256
