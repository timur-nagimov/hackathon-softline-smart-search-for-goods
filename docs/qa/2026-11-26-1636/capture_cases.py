"""Manual queries for the current QA walkthrough."""
OFFICIAL = [
    "astra linux", "Microsoft Office для дома и бизнеса",
    "kaspersky small office security", "крипто про csp 5.0", "anydesk",
    "кибер бэкап", "сканер-вс", "мтс", "max patrol", "365",
]
PHENOMENA = [
    "антивирь", "винда", "офис", "мдаемон", "астра линукс", "фыекф дштгч",
    "каспер", "крипто про", "макс патрол", "кибербэкап", "анидеск",
    "офис 365", "р7 офис", "мой офис",
]
INTENTS = [
    "сервер", "серверы", "купить сервер", "ПО для сервера", "windows server",
    "серверная лицензия", "альт сервер", "ноутбук", "коммутатор",
    "офис на 10 человек на линуксе",
]
NOVEL = [
    "Microsoft 365 Business Standard", "Microsoft 365 Персональный", "Microsoft 365 Premium",
    "KSOS на 7 устройств на 2 года", "AnyDsek на 9 устройств", "astra linux common edtion",
    "D-Link коммутатор на 24 порта", "ABBYY FineReader", "TeamViewer",
    "microsoft office", "Интегрированная система безопасности «Интеллект»",
    "Продление КриптоПро CSP 5.0 на 19 устройств на 4 года",
    "Microsoft Office 2024 для 3 пользователей", "мicrosoft office",
    "коммутатор на 48 портов", "Astra Linux Common Edition на 17 устройств",
    "zzqx-72819?!", "рецепт торта", "", "   ",
    "<script>alert(1)</script>", "КриптоПро CSP версии 5",
    "Microsoft 365 Business Premium на 6 пользователей",
    "сервер Dell", "СЕРВЕР!!!", "антивирус на 8 компьютеров на 18 месяцев",
]
PREFIXES = ["аст", "фыек", "каспер", "криптоп", "мдае", "серв", "а", "", "☃??"]


# New interaction controls for this audit, in addition to earlier regression flows.
NOVEL += [
    "Astra Linux версии 1.7 Common edtion на 5 устройств",
    "Astra Linux 2024 Common edtion на 2 года",
    "Microsoft Office для дома и бизнеса на Astra Linux Common Edition",
    "Microsoft Office на 12 пользователей на 2 года",
    "AnyDesk на 4 пользователя на 12 месяцев",
    "ABBYY FineReader на 3 пользователя",
    "Microsoft 365 Business Basic на 11 пользователей",
    "нетбуки", "маршрутизатор", "резервное копирование",
    "  ЁЖИК?!  ", "\\\" OR 1=1 --",
]
