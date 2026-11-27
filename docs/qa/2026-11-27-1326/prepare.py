"""Reuse the prior audit walk with fresh paths and additional unseen queries."""

from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / '2026-11-27-1215'
for name in ('capture_walk.py', 'capture_reports.py', 'exercise_agent.py', 'audit-events.jsonl'):
    content = (OLD / name).read_text().replace('T-1587', 'T-1622').replace(
        '2026-11-27-1215', '2026-11-27-1326'
    )
    if name == 'capture_walk.py':
        content = content.replace(
            '    "почта для 25 сотрудников",', '''    "почта для 25 сотрудников",
    "резервное копирование без облака",
    "защита рабочих мест кроме Dr.Web на Linux",
    "офис для небольшой компании на 7 пользователей",
    "сервер с двумя процессорами",
    "windows 10 enterprise на 12 месяцев",''')
        content = content.replace('                "/analytics",', '''                "/analytics",
                "/agent/business",
                "/agent/business/report",''')
        content = content.replace(
            'for path in ("/agent", "/search?q=a&mode=bogus"):',
            'for path in ("/agent", "/agent/business", "/search?q=a&mode=bogus"):'
        )
    (HERE / name).write_text(content)
