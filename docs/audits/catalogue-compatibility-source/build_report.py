"""Assemble the bounded audit from already downloaded public responses; no network calls."""

import hashlib
import json
from pathlib import Path

from lxml import html

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
RAW = ROOT / "data/catalogue-compatibility-source"


def main():
    sources = json.loads((BASE / "observed-responses.json").read_text())
    excerpts = {
        "myoffice-3.2": [(
            "МойОфис Стандартный - 3.2 Совместимо с: Astra Linux Special Edition 1.7.6 "
            "Astra Linux Special Edition 1.8"
        )],
        "csp-r3-protocol": [
            "5.0.13003", "1.8.4", "6.12.47-1-generic",
            "Проверка корректности функционирования ПО с уровнем конфиденциальности 1-3",
            ("не проводилась по причине отсутствия поддержки ПО "
             "соответствующей функциональности ОС."),
        ],
        "myoffice-protocol": [
            "myoffice-standard-documents_3.2-", "6.1.90-1-generic", "6.6.28-1-generic",
            "При функционировании ПО выявлены ошибки DIGSIG",
            "Механизм безопасности ЗПС Неуспешно Неуспешно",
        ],
        "r7-support": [
            "2026.3.1.3993", "Обновлено: 19.11.26", "Astra Linux 1.8.5",
            "Орел и Воронеж.", "со стандартным графическим сервером X11.",
        ],
        "r7-matrix": ["Р7-Офис. Профессиональный (десктопная версия) - 7.3"],
        "r7-7.3": ["Совместимо с: Astra Linux Special Edition 1.7.0 1.7.3"],
    }
    for source in sources:
        path = ROOT / source["raw_capture"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == source["response_sha256"]
        if path.suffix == ".html":
            document = html.fromstring(path.read_text())
            text = " ".join(document.xpath(
                "//body//text()[not(ancestor::script) and not(ancestor::style)]"
            ))
        else:
            # pdftotext -layout <raw_capture> <same-name>.txt
            text = path.with_suffix(".txt").read_text()
        text = " ".join(text.split())
        spans = excerpts[source["id"]]
        assert all(excerpt in text for excerpt in spans), source["id"]
        assert len(" ".join(spans).split()) <= 25
        capture = f"observations/{source['id']}-excerpt.txt"
        payload = ("\n[…]\n".join(spans) + "\n").encode()
        (BASE / capture).write_bytes(payload)
        source.update(excerpt_capture=capture, excerpt_sha256=hashlib.sha256(payload).hexdigest(),
                      excerpt_spans=spans)
    (BASE / "observed-responses.json").write_text(
        json.dumps(sources, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
