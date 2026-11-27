"""Final complete walk on main 4a01052: every earlier full-walk screen plus probes for
the merges since 7f5f435 (T-1436 negation/identity, prefix-scoped suggestions,
T-1603 served-state lifecycle, buyer eligibility)."""

import sys

import capture_walk as walk

walk.TASKS += [
    "антивирус без Kaspersky для 10 компьютеров на Astra Linux на 1 год",
    "антивирус не Kaspersky на 10 пользователей",
    "антивирус кроме касперского и dr.web",
    "Kaspersky Endpoint Security, кроме того нужен Microsoft Office Word 2019 на 2 года",
    "Kaspersky Endpoint Security без продления на 50 пользователей",
    "офис кроме МойОфис",
    "не касперский",
    "кроме",
]
walk.OWN += [
    "kasperskiy endpoint security",
    "drweb",
    "маршрутизатор",
    "роутер mikrotik",
    "microsoft office 2016",
    "антивирус для macOS",
    "офис для коммерческой организации на 7 пользователей",
    "офис для ООО на 7 пользователей",
]
walk.PREFIXES += ["Бэк", "роут", "кроме"]
sys.argv = [__file__, "final"]
walk.main()
