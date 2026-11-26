"""Deterministic corpus independent of retrieval. --check verifies the freeze.

Default regenerates CSV, but never changes the manifest. --freeze creates the
initial manifest and refuses overwrite. Catalog evidence transcribes real rows.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Frozen label evidence transcribed from the real full feed; never synthetic.
CATALOG_SOURCE = {
    "url": "https://drive.usercontent.google.com/download?id=1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E&export=download&confirm=t",
    "snapshot": "2026-11-25 14:12",
    "verified_at": "2026-11-26",
    "verified_by": "agent:A-1007",
    "sha256": "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148",
    "bytes": 291988701,
    "offers": 136040,
    "categories": 9311,
    "selection": "21 required active groups plus hash-sorted group IDs, one product per "
    "additional vendor, name length 8..75, excluding support/training/renewal "
    "titles; stop at 90 products. No ranking output used.",
}
CATEGORY_EVIDENCE = {
    "1033": {
        "name": "Программное обеспечение для резервного копирования",
        "source": "Catalog 2026-11-25 category XML; full-feed verification",
        "date": "2026-11-26",
    },
    "86563": {
        "name": "Rack-серверы",
        "source": "Catalog 2026-11-25 category XML; full-feed verification",
        "date": "2026-11-26",
    },
    "70824": {
        "name": "Ноутбуки",
        "source": "Catalog 2026-11-25 category XML; full-feed verification",
        "date": "2026-11-26",
    },
    "650": {
        "name": "Антивирусы для организаций",
        "source": "Catalog 2026-11-25 category XML; full-feed verification",
        "date": "2026-11-26",
    },
    "872": {
        "name": "Офисные программы",
        "source": "Catalog 2026-11-25 category XML; full-feed verification",
        "date": "2026-11-26",
    },
    "2052": {
        "name": "Операционные системы",
        "source": "Catalog 2026-11-25 category XML; full-feed verification",
        "date": "2026-11-26",
    },
    "85741": {
        "name": "Коммутаторы",
        "source": "Catalog 2026-11-25 category XML; full-feed verification",
        "date": "2026-11-26",
    },
    "98190": {
        "name": "Сетевые хранилища (NAS)",
        "source": "Catalog 2026-11-25 category XML; full-feed verification",
        "date": "2026-11-26",
    },
    "222323": {
        "name": "Российское офисное ПО (Импортозамещение)",
        "source": "Catalog 2026-11-25 category XML; full-feed verification",
        "date": "2026-11-26",
    },
    "222320": {
        "name": "Российские операционные системы (Импортозамещение)",
        "source": "Catalog 2026-11-25 category XML; full-feed verification",
        "date": "2026-11-26",
    },
    "85353": {
        "name": "Wi-Fi роутеры",
        "source": "Catalog 2026-11-25 category XML; full-feed verification",
        "date": "2026-11-26",
    },
    "86348": {
        "name": "Точки доступа",
        "source": "Catalog 2026-11-25 category XML; full-feed verification",
        "date": "2026-11-26",
    },
}
CATALOG = [
    {
        "key": "group:100033",
        "name": "Код безопасности: Jinn-Client для подключения к ФАУ «Главгосэкспертиза»",
        "vendor": "Код безопасности",
        "category_id": "687",
        "offer_id": "100452",
        "offer_url": "https://store.softline.ru/kod-bezopasnosti/jinn-client-1-0-gge-100452/",
        "family": "vendor:код безопасности",
    },
    {
        "key": "group:100773",
        "name": "SolidWorks PDM",
        "vendor": "Dassault Systèmes SOLIDWORKS Corp.",
        "category_id": "8983",
        "offer_id": "266994",
        "offer_url": "https://store.softline.ru/dassault/psc0028-266994/",
        "family": "vendor:dassault systèmes solidworks corp.",
    },
    {
        "key": "group:107026",
        "name": "VirtualMetric for VMware",
        "vendor": "VirtualMetric",
        "category_id": "2500",
        "offer_id": "108366",
        "offer_url": "https://store.softline.ru/virtualmetric/vir-vm-soc-nl-inc1ysu-108366/",
        "family": "vendor:virtualmetric",
    },
    {
        "key": "group:113935",
        "name": "GlobalSign PersonalSign",
        "vendor": "Globalsign",
        "category_id": "687",
        "offer_id": "116152",
        "offer_url": "https://store.softline.ru/globalsign/-116152/",
        "family": "vendor:globalsign",
    },
    {
        "key": "group:11554",
        "name": "Альт-Инвест Сумм 7",
        "vendor": "Альт-Инвест",
        "category_id": "11529",
        "offer_id": "14082",
        "offer_url": "https://store.softline.ru/alt-invest/-14082/",
        "family": "vendor:альт-инвест",
    },
    {
        "key": "group:11966",
        "name": "Lahey/GNU Fortran (LGF Shasta)",
        "vendor": "Lahey Computer Systems, Inc.",
        "category_id": "414",
        "offer_id": "14504",
        "offer_url": "https://store.softline.ru/lahey-computer-systems-inc/-14504/",
        "family": "vendor:lahey computer systems, inc.",
    },
    {
        "key": "group:121231",
        "name": "Astra Linux Special Edition",
        "vendor": "Группа Астра",
        "category_id": "222320",
        "offer_id": "482091",
        "offer_url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-pr12-482091/",
        "family": "vendor:группа астра",
    },
    {
        "key": "group:127446",
        "name": "NiceLabel PowerForms Suite",
        "vendor": "NiceLabel",
        "category_id": "241",
        "offer_id": "140941",
        "offer_url": "https://store.softline.ru/nicelabel/nlpsxx003s-140941/",
        "family": "vendor:nicelabel",
    },
    {
        "key": "group:12950",
        "name": "VMware vRealize Automation",
        "vendor": "VMware",
        "category_id": "10164",
        "offer_id": "15261",
        "offer_url": "https://store.softline.ru/vmware/vr7-aten25-g-sss-c-15261/",
        "family": "vendor:vmware",
    },
    {
        "key": "group:13104",
        "name": "Arch Linux",
        "vendor": "Linux Center",
        "category_id": "5184",
        "offer_id": "15335",
        "offer_url": "https://store.softline.ru/linux-center/lc5757-15335/",
        "family": "vendor:linux center",
    },
    {
        "key": "group:13471",
        "name": "Deerfield DNS2Go",
        "vendor": "Deerfield",
        "category_id": "369",
        "offer_id": "15628",
        "offer_url": "https://store.softline.ru/deerfield/-15628/",
        "family": "vendor:deerfield",
    },
    {
        "key": "group:142794",
        "name": "AERIAL Textures",
        "vendor": "iCubeVisualization",
        "category_id": "8962",
        "offer_id": "171248",
        "offer_url": "https://store.softline.ru/icubevisualization/-171248/",
        "family": "vendor:icubevisualization",
    },
    {
        "key": "group:145681",
        "name": "iZotope Nectar Elements",
        "vendor": "iZotope",
        "category_id": "527",
        "offer_id": "173770",
        "offer_url": "https://store.softline.ru/izotope/10-nc3e-173770/",
        "family": "vendor:izotope",
    },
    {
        "key": "group:14622",
        "name": "CommuniGate Pro",
        "vendor": "АО «СБК»",
        "category_id": "222324",
        "offer_id": "197365",
        "offer_url": "https://store.softline.ru/communigate-systems/-197365/",
        "family": "vendor:ао «сбк»",
    },
    {
        "key": "group:146897",
        "name": "Nagios Fusion",
        "vendor": "Nagios Enterprises, LLC.",
        "category_id": "1140",
        "offer_id": "176924",
        "offer_url": "https://store.softline.ru/nagios-enterprises/fusion-fusion-msp-1y-176924/",
        "family": "vendor:nagios enterprises, llc.",
    },
    {
        "key": "group:152860",
        "name": "AdRem NetCrunch Monitoring System",
        "vendor": "AdRem Software",
        "category_id": "3205",
        "offer_id": "182930",
        "offer_url": "https://store.softline.ru/adrem-software/-182930/",
        "family": "vendor:adrem software",
    },
    {
        "key": "group:161664",
        "name": "Операционная система Microsoft Windows Server Standard",
        "vendor": "Программы и лицензии Microsoft Corporation",
        "category_id": "2050",
        "offer_id": "235429",
        "offer_url": "https://store.softline.ru/microsoft/9em-00628-235429/",
        "family": "vendor:программы и лицензии microsoft corporation",
    },
    {
        "key": "group:165034",
        "name": "Microsoft 365 Family (для семьи)",
        "vendor": "Программы и лицензии Microsoft Corporation",
        "category_id": "1145",
        "offer_id": "195981",
        "offer_url": "https://store.softline.ru/microsoft/6gq-00084-195981/",
        "family": "vendor:программы и лицензии microsoft corporation",
    },
    {
        "key": "group:16940",
        "name": "MDaemon Messaging Server",
        "vendor": "MDaemon Technologies, Ltd.",
        "category_id": "1267",
        "offer_id": "19574",
        "offer_url": "https://store.softline.ru/alt-n-technologies-ltd/-19574/",
        "family": "vendor:mdaemon technologies, ltd.",
    },
    {
        "key": "group:171065",
        "name": "4Team PST Mover",
        "vendor": "4Team Corporation",
        "category_id": "870",
        "offer_id": "203109",
        "offer_url": "https://store.softline.ru/4team/-203109/",
        "family": "vendor:4team corporation",
    },
    {
        "key": "group:17176",
        "name": "SolarWinds Server & Application Monitor 6",
        "vendor": "SolarWinds",
        "category_id": "369",
        "offer_id": "19774",
        "offer_url": "https://store.softline.ru/solarwinds/4802-19774/",
        "family": "vendor:solarwinds",
    },
    {
        "key": "group:173614",
        "name": "Кибер Бэкап Стандартная редакция",
        "vendor": "Киберпротект",
        "category_id": "1033",
        "offer_id": "418697",
        "offer_url": "https://store.softline.ru/cyberprotect/ps16nl-418697/",
        "family": "vendor:киберпротект",
    },
    {
        "key": "group:173615",
        "name": "Кибер Бэкап Расширенная редакция",
        "vendor": "Киберпротект",
        "category_id": "1033",
        "offer_id": "418698",
        "offer_url": "https://store.softline.ru/cyberprotect/pa16nl-418698/",
        "family": "vendor:киберпротект",
    },
    {
        "key": "group:191044",
        "name": "Idera SQL comparison toolset",
        "vendor": "Idera",
        "category_id": "710",
        "offer_id": "227571",
        "offer_url": "https://store.softline.ru/idera/ict-001-227571/",
        "family": "vendor:idera",
    },
    {
        "key": "group:19458",
        "name": "Clearswift SECURE Email Gateway",
        "vendor": "Clearswift Ltd.",
        "category_id": "3656",
        "offer_id": "23118",
        "offer_url": "https://store.softline.ru/clearswift/sgem-red-1-1-a-23118/",
        "family": "vendor:clearswift ltd.",
    },
    {
        "key": "group:195865",
        "name": "Интерактивные карты по географии. География России. 8–9 классы",
        "vendor": "ООО «Экзамен-Медиа»",
        "category_id": "62564",
        "offer_id": "441059",
        "offer_url": "https://store.softline.ru/examenmedia/-441059/",
        "family": "vendor:ооо «экзамен-медиа»",
    },
    {
        "key": "group:202258",
        "name": "Vaadin Prime",
        "vendor": "Vaadin",
        "category_id": "414",
        "offer_id": "246677",
        "offer_url": "https://store.softline.ru/vaadin/-246677/",
        "family": "vendor:vaadin",
    },
    {
        "key": "group:205122",
        "name": "СпецСофт. СПА-салон",
        "vendor": "СпецСофт",
        "category_id": "2942",
        "offer_id": "248644",
        "offer_url": "https://store.softline.ru/specsoft/-248644/",
        "family": "vendor:спецсофт",
    },
    {
        "key": "group:207785",
        "name": "StarWind Asynchronous",
        "vendor": "StarWind Software Inc.",
        "category_id": "1033",
        "offer_id": "251798",
        "offer_url": "https://store.softline.ru/starwind-software-inc/ae-an-ar-pm-251798/",
        "family": "vendor:starwind software inc.",
    },
    {
        "key": "group:21404",
        "name": "FarStone Total Backup Recovery Server",
        "vendor": "FarStone Technology",
        "category_id": "1033",
        "offer_id": "24604",
        "offer_url": "https://store.softline.ru/farstone-technology-inc/tbrs-1-24604/",
        "family": "vendor:farstone technology",
    },
    {
        "key": "group:222227",
        "name": "«Р7-Офис» для юридических лиц",
        "vendor": "АО «Р7»",
        "category_id": "222323",
        "offer_id": "267672",
        "offer_url": "https://store.softline.ru/novcommtech/r7dt1y001-267672/",
        "family": "vendor:ао «р7»",
    },
    {
        "key": "group:22268",
        "name": "Программа КриптоПро CSP 5.0",
        "vendor": "КриптоПро",
        "category_id": "687",
        "offer_id": "25266",
        "offer_url": "https://store.softline.ru/kripto-pro/-25266/",
        "family": "vendor:криптопро",
    },
    {
        "key": "group:229396",
        "name": "KWizCom Aggregation Caching Feature",
        "vendor": "KWizCom Corporation",
        "category_id": "2942",
        "offer_id": "275898",
        "offer_url": "https://store.softline.ru/kwizcom-corporation/eagc-std-275898/",
        "family": "vendor:kwizcom corporation",
    },
    {
        "key": "group:245980",
        "name": "Avanpost PKI",
        "vendor": "Avanpost",
        "category_id": "4742",
        "offer_id": "292287",
        "offer_url": "https://store.softline.ru/avanpost/ap-pki6-x-1-1y-292287/",
        "family": "vendor:avanpost",
    },
    {
        "key": "group:250896",
        "name": "TechSmith Camtasia/Snagit Bundle",
        "vendor": "TechSmith Corporation",
        "category_id": "495",
        "offer_id": "331496",
        "offer_url": "https://store.softline.ru/techsmith-corporation/bn01c-n-21-21-331496/",
        "family": "vendor:techsmith corporation",
    },
    {
        "key": "group:252401",
        "name": "Excelero NVMesh",
        "vendor": "Excelero",
        "category_id": "21224",
        "offer_id": "307542",
        "offer_url": "https://store.softline.ru/excelero/sw-cci-4-1yr-307542/",
        "family": "vendor:excelero",
    },
    {
        "key": "group:25320",
        "name": "3-Heights PDF to Image Converter",
        "vendor": "PDF Tools AG",
        "category_id": "18",
        "offer_id": "29123",
        "offer_url": "https://store.softline.ru/pdftools-ag/p2ic200win-d-29123/",
        "family": "vendor:pdf tools ag",
    },
    {
        "key": "group:256497",
        "name": "«СпрутМонитор»",
        "vendor": "ООО «Колибри»",
        "category_id": "46673",
        "offer_id": "313812",
        "offer_url": "https://store.softline.ru/kolibri/-313812/",
        "family": "vendor:ооо «колибри»",
    },
    {
        "key": "group:286676",
        "name": "Microsoft Windows 11 Pro (Профессиональная)",
        "vendor": "Программы и лицензии Microsoft Corporation",
        "category_id": "445047",
        "offer_id": "380385",
        "offer_url": "https://store.softline.ru/microsoft/fqc-10572-380385/",
        "family": "vendor:программы и лицензии microsoft corporation",
    },
    {
        "key": "group:296014",
        "name": "NovaPress",
        "vendor": "NovaPress Team",
        "category_id": "1140",
        "offer_id": "361909",
        "offer_url": "https://store.softline.ru/ipzhukovets/-361909/",
        "family": "vendor:novapress team",
    },
    {
        "key": "group:30050",
        "name": "Red Gate ANTS Performance Profiler",
        "vendor": "Red Gate Software",
        "category_id": "414",
        "offer_id": "33898",
        "offer_url": "https://store.softline.ru/red-gate-software/sku-7-33898/",
        "family": "vendor:red gate software",
    },
    {
        "key": "group:304406",
        "name": "ФотоМАСТЕР",
        "vendor": "AMS Software",
        "category_id": "186",
        "offer_id": "371421",
        "offer_url": "https://store.softline.ru/ams-software/-371421/",
        "family": "vendor:ams software",
    },
    {
        "key": "group:306539",
        "name": "AnyDesk",
        "vendor": "AnyDesk",
        "category_id": "327030",
        "offer_id": "402265",
        "offer_url": "https://store.softline.ru/anydesk/-402265/",
        "family": "vendor:anydesk",
    },
    {
        "key": "group:308255",
        "name": "Навител Навигатор. Великобритания, Остров Мэн",
        "vendor": "NAVITEL",
        "category_id": "36070",
        "offer_id": "39360",
        "offer_url": "https://store.softline.ru/navitelnavigator/-39360/",
        "family": "vendor:navitel",
    },
    {
        "key": "group:330982",
        "name": "Панорама Фото",
        "vendor": "Панорама КБ",
        "category_id": "5674",
        "offer_id": "479565",
        "offer_url": "https://store.softline.ru/kb-panorama/501-479565/",
        "family": "vendor:панорама кб",
    },
    {
        "key": "group:33803",
        "name": "SCAD Арбат",
        "vendor": "SCAD Soft",
        "category_id": "6718",
        "offer_id": "525215",
        "offer_url": "https://store.softline.ru/scad-soft/-525215/",
        "family": "vendor:scad soft",
    },
    {
        "key": "group:340285",
        "name": "КадОфис Лайт",
        "vendor": "ООО «ЭСТИ»",
        "category_id": "5674",
        "offer_id": "415877",
        "offer_url": "https://store.softline.ru/esti/-415877/",
        "family": "vendor:ооо «эсти»",
    },
    {
        "key": "group:344604",
        "name": "МойОфис Стандартный 3",
        "vendor": "МойОфис",
        "category_id": "222323",
        "offer_id": "420216",
        "offer_url": "https://store.softline.ru/ncloudtech/x3-std-nb-lnl-a-420216/",
        "family": "vendor:мойофис",
    },
    {
        "key": "group:354056",
        "name": "Электронные визитки для бизнеса MyQRcards",
        "vendor": "ООО «Смарт-Сервис»",
        "category_id": "1140",
        "offer_id": "455974",
        "offer_url": "https://store.softline.ru/smartservice/-455974/",
        "family": "vendor:ооо «смарт-сервис»",
    },
    {
        "key": "group:359201",
        "name": "Office Flexispace",
        "vendor": "Office Flexispace",
        "category_id": "769",
        "offer_id": "435615",
        "offer_url": "https://store.softline.ru/officeflexispace/-435615/",
        "family": "vendor:office flexispace",
    },
    {
        "key": "group:364090",
        "name": "APPIUS BIM & PLM",
        "vendor": "APPIUS",
        "category_id": "8842",
        "offer_id": "499930",
        "offer_url": "https://store.softline.ru/appius/-499930/",
        "family": "vendor:appius",
    },
    {
        "key": "group:365026",
        "name": "Visual Paradigm Animated Explainer",
        "vendor": "Visual Paradigm",
        "category_id": "1140",
        "offer_id": "441772",
        "offer_url": "https://store.softline.ru/visual-paradigm/-441772/",
        "family": "vendor:visual paradigm",
    },
    {
        "key": "group:3761",
        "name": "Kaspersky Small Office Security",
        "vendor": "«Лаборатория Касперского»",
        "category_id": "650",
        "offer_id": "248970",
        "offer_url": "https://store.softline.ru/kaspersky/kl4141rcefs-248970/",
        "family": "vendor:«лаборатория касперского»",
    },
    {
        "key": "group:377158",
        "name": "Сборник типовых моделей процессов для организаций всех отраслей",
        "vendor": "Технологии управления и организационного развития",
        "category_id": "69346",
        "offer_id": "456108",
        "offer_url": "https://store.softline.ru/tehnologii-upravleniya-i-razvitiya/-456108/",
        "family": "vendor:технологии управления и организационного развития",
    },
    {
        "key": "group:391338",
        "name": "Microsoft Office 2024 для дома и бизнеса",
        "vendor": "Программы и лицензии Microsoft Corporation",
        "category_id": "1145",
        "offer_id": "473582",
        "offer_url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
        "family": "vendor:программы и лицензии microsoft corporation",
    },
    {
        "key": "group:39776",
        "name": "Norman Security for SMB",
        "vendor": "Norman",
        "category_id": "650",
        "offer_id": "41975",
        "offer_url": "https://store.softline.ru/norman/-41975/",
        "family": "vendor:norman",
    },
    {
        "key": "group:406539",
        "name": "Sike. Электронный курс Дорожная техника: Автотопливозаправщик",
        "vendor": "ООО «Корпоративные системы Плюс»",
        "category_id": "62564",
        "offer_id": "519634",
        "offer_url": "https://store.softline.ru/ksplus/eec-06582-519634/",
        "family": "vendor:ооо «корпоративные системы плюс»",
    },
    {
        "key": "group:408335",
        "name": "Альт Сервер 11",
        "vendor": "BaseALT",
        "category_id": "222320",
        "offer_id": "495105",
        "offer_url": "https://store.softline.ru/basealt/alt11-0100s-f-495105/",
        "family": "vendor:basealt",
    },
    {
        "key": "group:409060",
        "name": "Dr.Web Server Security Suite Base Price",
        "vendor": "Доктор Веб",
        "category_id": "650",
        "offer_id": "496050",
        "offer_url": "https://store.softline.ru/drweb/lbs-ac-12m-5-a3-496050/",
        "family": "vendor:доктор веб",
    },
    {
        "key": "group:413851",
        "name": "БД «ГРАНД-СтройМатериалы»",
        "vendor": "Гранд",
        "category_id": "8983",
        "offer_id": "501596",
        "offer_url": "https://store.softline.ru/grand/1227-501596/",
        "family": "vendor:гранд",
    },
    {
        "key": "group:414326",
        "name": "МТС Линк Optimum 30",
        "vendor": "МТС Линк",
        "category_id": "7388",
        "offer_id": "535950",
        "offer_url": "https://store.softline.ru/webinar/-535950/",
        "family": "vendor:мтс линк",
    },
    {
        "key": "group:415928",
        "name": "РЕБУС-СОВ",
        "vendor": "НИИ «Центрпрограммсистем»",
        "category_id": "687",
        "offer_id": "510127",
        "offer_url": "https://store.softline.ru/niicentr/-510127/",
        "family": "vendor:нии «центрпрограммсистем»",
    },
    {
        "key": "group:419167",
        "name": "ImagePrinter Pro",
        "vendor": "Code Industry",
        "category_id": "224",
        "offer_id": "509987",
        "offer_url": "https://store.softline.ru/codeindustry/-509987/",
        "family": "vendor:code industry",
    },
    {
        "key": "group:426879",
        "name": "Autosoft НормыВремени",
        "vendor": "AutoSoft",
        "category_id": "2942",
        "offer_id": "519079",
        "offer_url": "https://store.softline.ru/autosoft/-519079/",
        "family": "vendor:autosoft",
    },
    {
        "key": "group:436119",
        "name": "OPC Server Simulator",
        "vendor": "AGG Software",
        "category_id": "369",
        "offer_id": "529596",
        "offer_url": "https://store.softline.ru/aggsoftware/oss2-529596/",
        "family": "vendor:agg software",
    },
    {
        "key": "group:436801",
        "name": "Виртуальная лаборатория общей физики: Термодинамика и молекулярная физика",
        "vendor": "Илья Образцов",
        "category_id": "62564",
        "offer_id": "530349",
        "offer_url": "https://store.softline.ru/obraztsov/-530349/",
        "family": "vendor:илья образцов",
    },
    {
        "key": "group:437421",
        "name": "MaxPatrol Endpoint Protection Platform",
        "vendor": "Positive Technologies",
        "category_id": "650",
        "offer_id": "531243",
        "offer_url": "https://store.softline.ru/positive-technologies/pt-mxepp-ep-1-50-531243/",
        "family": "vendor:positive technologies",
    },
    {
        "key": "group:441358",
        "name": "Zoho ManageEngine CloudDNS",
        "vendor": "Zoho Corporation Pvt. Ltd.",
        "category_id": "687",
        "offer_id": "535959",
        "offer_url": "https://store.softline.ru/zoho/73010-1sca1-535959/",
        "family": "vendor:zoho corporation pvt. ltd.",
    },
    {
        "key": "group:442025",
        "name": "Кибер Бэкап Облачный",
        "vendor": "Киберпротект",
        "category_id": "1033",
        "offer_id": "536456",
        "offer_url": "https://store.softline.ru/cyberprotect/speam1-536456/",
        "family": "vendor:киберпротект",
    },
    {
        "key": "group:443561",
        "name": "ItHelper версия Optimizer для бизнеса",
        "vendor": "ООО «Софт Программ»",
        "category_id": "33460",
        "offer_id": "538536",
        "offer_url": "https://store.softline.ru/softprogramm/-538536/",
        "family": "vendor:ооо «софт программ»",
    },
    {
        "key": "group:444870",
        "name": "Кибер Бэкап Старт",
        "vendor": "Киберпротект",
        "category_id": "1033",
        "offer_id": "539763",
        "offer_url": "https://store.softline.ru/cyberprotect/bss1pc0gb-1y-sub-539763/",
        "family": "vendor:киберпротект",
    },
    {
        "key": "group:447242",
        "name": "МТС Линк Стандарт",
        "vendor": "МТС Линк",
        "category_id": "7388",
        "offer_id": "541589",
        "offer_url": "https://store.softline.ru/webinar/-541589/",
        "family": "vendor:мтс линк",
    },
    {
        "key": "group:447243",
        "name": "МТС Линк Про",
        "vendor": "МТС Линк",
        "category_id": "7388",
        "offer_id": "541591",
        "offer_url": "https://store.softline.ru/webinar/-541591/",
        "family": "vendor:мтс линк",
    },
    {
        "key": "group:44742",
        "name": "McDSP Classic Pack",
        "vendor": "McDowell Signal Processing, LLC",
        "category_id": "527",
        "offer_id": "46381",
        "offer_url": "https://store.softline.ru/mcdsp/m-b-cp-46381/",
        "family": "vendor:mcdowell signal processing, llc",
    },
    {
        "key": "group:447682",
        "name": "CyberLink PowerDVD 365",
        "vendor": "CyberLink Corporation",
        "category_id": "793",
        "offer_id": "541990",
        "offer_url": "https://store.softline.ru/cyberlink-corp/dvd365-usdeur-esd-541990/",
        "family": "vendor:cyberlink corporation",
    },
    {
        "key": "group:45003",
        "name": "APM StructFEM",
        "vendor": "НТЦ «АПМ»",
        "category_id": "8842",
        "offer_id": "46583",
        "offer_url": "https://store.softline.ru/apm/-46583/",
        "family": "vendor:нтц «апм»",
    },
    {
        "key": "group:45529",
        "name": "Eltima Visual Java/SWING Components Library",
        "vendor": "Eltima Software",
        "category_id": "414",
        "offer_id": "46915",
        "offer_url": "https://store.softline.ru/eltima/-46915/",
        "family": "vendor:eltima software",
    },
    {
        "key": "group:46421",
        "name": "Эшелон «СКАНЕР-ВС»",
        "vendor": "НПО «Эшелон»",
        "category_id": "3656",
        "offer_id": "486957",
        "offer_url": "https://store.softline.ru/npo-echelon/scaner-vs-7-256-e-f-486957/",
        "family": "vendor:нпо «эшелон»",
    },
    {
        "key": "group:47127",
        "name": "Open iT LicenseOptimizer",
        "vendor": "Open iT, Inc.",
        "category_id": "11794",
        "offer_id": "48212",
        "offer_url": "https://store.softline.ru/openit/p-lo-x-48212/",
        "family": "vendor:open it, inc.",
    },
    {
        "key": "group:48016",
        "name": "10-Strike LANState",
        "vendor": "10-Strike Software",
        "category_id": "369",
        "offer_id": "48975",
        "offer_url": "https://store.softline.ru/10-strike-software/-48975/",
        "family": "vendor:10-strike software",
    },
    {
        "key": "group:48557",
        "name": "MicroSurvey FieldGenius 2012",
        "vendor": "MicroSurvey Software Inc.",
        "category_id": "8740",
        "offer_id": "49341",
        "offer_url": "https://store.softline.ru/microsurvey/-49341/",
        "family": "vendor:microsurvey software inc.",
    },
    {
        "key": "group:52273",
        "name": "Инфокрафт: Расчет квартплаты",
        "vendor": "Инфокрафт",
        "category_id": "3101",
        "offer_id": "52400",
        "offer_url": "https://store.softline.ru/infocraft/-52400/",
        "family": "vendor:инфокрафт",
    },
    {
        "key": "group:52417",
        "name": "Spire.PDFViewer for WPF",
        "vendor": "e-iceblue",
        "category_id": "414",
        "offer_id": "52496",
        "offer_url": "https://store.softline.ru/eiceblue/300525505-52496/",
        "family": "vendor:e-iceblue",
    },
    {
        "key": "group:57254",
        "name": "CSoft Spotlight Pro",
        "vendor": "CSoft Development",
        "category_id": "5683",
        "offer_id": "57032",
        "offer_url": "https://store.softline.ru/csoft-development/spxxss-ct-10000000-57032/",
        "family": "vendor:csoft development",
    },
    {
        "key": "group:59632",
        "name": "GRM Tools Classic",
        "vendor": "GRM Tools",
        "category_id": "527",
        "offer_id": "58925",
        "offer_url": "https://store.softline.ru/grm-tools/807-58925/",
        "family": "vendor:grm tools",
    },
    {
        "key": "group:62845",
        "name": "InterCall EventConnect Plus",
        "vendor": "InterCall",
        "category_id": "7437",
        "offer_id": "61719",
        "offer_url": "https://store.softline.ru/intercall/-61719/",
        "family": "vendor:intercall",
    },
    {
        "key": "group:64086",
        "name": "Технософт ПВ-Безопасность для Windows 3.X",
        "vendor": "Технософт",
        "category_id": "35626",
        "offer_id": "525548",
        "offer_url": "https://store.softline.ru/technosoft/-525548/",
        "family": "vendor:технософт",
    },
    {
        "key": "group:64478",
        "name": "Omnitapps Composer",
        "vendor": "Omnivision Studios",
        "category_id": "414",
        "offer_id": "62943",
        "offer_url": "https://store.softline.ru/omnivision/-62943/",
        "family": "vendor:omnivision studios",
    },
    {
        "key": "group:68277",
        "name": "Message-PRO",
        "vendor": "SignalCOM",
        "category_id": "687",
        "offer_id": "455751",
        "offer_url": "https://store.softline.ru/signalcom/-455751/",
        "family": "vendor:signalcom",
    },
    {
        "key": "group:69455",
        "name": "Postgres Pro Certified (ФСТЭК)",
        "vendor": "Postgres Professional",
        "category_id": "233020",
        "offer_id": "66776",
        "offer_url": "https://store.softline.ru/postgrespro/pps-86-lic-66776/",
        "family": "vendor:postgres professional",
    },
]

FIELDS = (
    "query_id",
    "query",
    "expected_product_keys",
    "expected_category",
    "intent",
    "phenomenon",
    "split",
    "rationale",
    "answerable",
    "family",
)
SPLIT_ALGORITHM = (
    "sha256('softline-eval-v1:' + family), first 8 hex as int % 4 == 0 -> test; else dev"
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def split_for(family: str) -> str:
    value = int(digest(("softline-eval-v1:" + family).encode())[:8], 16)
    return "test" if value % 4 == 0 else "dev"


def normalize(query: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", query).casefold().split())


def serialize(rows: list[dict[str, str]]) -> bytes:
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode("utf-8")


def test_bytes(rows: list[dict[str, str]]) -> bytes:
    return serialize([row for row in rows if row["split"] == "test"])


EN = "qwertyuiop[]asdfghjkl;'zxcvbnm,."
RU = "йцукенгшщзхъфывапролджэячсмитьбю"
TRANSLIT = dict(
    zip(
        "абвгдеёзийклмнопрстуфыэ",
        (
            "a",
            "b",
            "v",
            "g",
            "d",
            "e",
            "e",
            "z",
            "i",
            "y",
            "k",
            "l",
            "m",
            "n",
            "o",
            "p",
            "r",
            "s",
            "t",
            "u",
            "f",
            "y",
            "e",
        ),
        strict=True,
    )
)
TRANSLIT.update(ж="zh", х="kh", ц="ts", ч="ch", ш="sh", щ="sch", ъ="", ь="", ю="yu", я="ya")


def variants(name: str) -> list[tuple[str, str]]:
    """Single adjacent-letter typo; wrong physical keyboard; RU-to-Latin translit.

    Only letters are changed, so version/year/count digits are preserved.
    These artificial queries are explicitly tagged generated, never knowledge.
    """
    name = name.casefold()
    result = []
    for i in range(len(name) - 1):
        if name[i].isalpha() and name[i + 1].isalpha() and name[i] != name[i + 1]:
            result.append((name[:i] + name[i + 1] + name[i] + name[i + 2 :], "typo"))
            break
    table = {ord(a): b for a, b in zip(EN + RU, RU + EN, strict=True) if a.isalpha()}
    if any(c in EN + RU for c in name):
        result.append((name.translate(table), "layout"))
    translit = "".join(TRANSLIT.get(c, c) for c in name)
    if translit != name:
        result.append((translit, "translit"))
    return result


def build_rows() -> list[dict[str, str]]:
    rows: dict[str, dict[str, str]] = {}

    def add(query, keys, category, intent, tags, rationale, family):
        norm = normalize(query)
        row = dict(
            zip(
                FIELDS,
                (
                    "q-" + digest(norm.encode())[:16],
                    query,
                    "|".join(keys),
                    category,
                    intent,
                    "|".join(sorted(set(tags))),
                    split_for(family),
                    rationale,
                    "true" if keys or category else "false",
                    family,
                ),
                strict=True,
            )
        )
        if norm in rows:
            previous = rows[norm]
            for field in ("expected_product_keys", "expected_category", "family"):
                if previous[field] != row[field]:
                    raise ValueError(f"Conflicting label for {query}: {field}")
            previous["phenomenon"] = "|".join(
                sorted(set(previous["phenomenon"].split("|")) | set(tags))
            )
            previous["query"] = query
            if rationale not in previous["rationale"]:
                previous["rationale"] += " " + rationale
            return
        rows[norm] = row

    for item in CATALOG:
        key = item["key"]
        family = item["family"]
        name = item["name"]
        reason = f"Catalog 2026-11-25 category-name product; offer {item['offer_id']}; {key}."
        add(name, [key], "", "product", ["exact_name", "catalog"], reason, family)
        for prefix in ("купить ", "лицензия ", "цена "):
            add(
                prefix + name,
                [key],
                "",
                "product",
                ["natural", "catalog"],
                reason + " Explicit named-product purchase intent; no SKU suitability asserted.",
                family,
            )
        for query, phenomenon in variants(name):
            add(
                query,
                [key],
                "",
                "product",
                [phenomenon, "generated"],
                reason + f" Synthetic deterministic {phenomenon} of {name!r}.",
                family,
            )

    for query, keys, category, intent, tags, rationale, family in curated_rows():
        add(query, keys, category, intent, tags.split("|"), rationale, family)
    return sorted(rows.values(), key=lambda row: row["query_id"])


def curated_rows():
    products = {p["key"]: p for p in CATALOG}
    rows = []

    def product(query, ids, tags, reason, category="", intent="product"):
        keys = ["group:" + gid for gid in ids.split("|")]
        families = {products[k]["family"] for k in keys}
        assert len(families) == 1, query
        rows.append((query, keys, category, intent, tags, reason, families.pop()))

    def category(query, cid, tags, reason, intent="software_category"):
        rows.append((query, [], cid, intent, tags, reason, "category:" + cid))

    official = [
        ("astra linux", "121231"),
        ("Microsoft Office для дома и бизнеса", "391338"),
        ("kaspersky small office security", "3761"),
        ("крипто про csp 5.0", "22268"),
        ("anydesk", "306539"),
        ("кибер бэкап", "173614|173615|442025|444870"),
        ("сканер-вс", "46421"),
        ("мтс", "414326|447242|447243"),
        ("max patrol", "437421"),
        ("365", "165034"),
    ]
    for query, ids in official:
        extra = "|version" if "5.0" in query else ""
        product(
            query,
            ids,
            "official|stress" + extra,
            "SPEC section 1.2 organiser acceptance mapping; feed-profile section 7 confirms "
            "group membership. Ambiguous 365/MaxPatrol use organiser target, "
            "not universal synonym.",
            "1033" if query == "кибер бэкап" else "",
            "vendor" if query == "мтс" else "product",
        )

    for query, ids, tags in [
        ("винда", "286676", "slang|stress|acceptance"),
        ("мдаемон", "16940", "translit|stress|acceptance"),
        ("астра линукс", "121231", "translit|stress|acceptance"),
        ("фыекф дштгч", "121231", "layout|acceptance"),
        ("каспер", "3761", "slang|acceptance|brand"),
        ("крипто про", "22268", "alias|acceptance"),
        ("макс патрол", "437421", "translit|acceptance"),
        ("кибербэкап", "173614|173615|442025|444870", "alias|acceptance"),
        ("анидеск", "306539", "translit|acceptance"),
        ("офис 365", "165034", "former_name|acceptance"),
        ("р7 офис", "222227", "alias|acceptance"),
        ("мой офис", "344604", "alias|acceptance"),
        ("Webinar", "414326|447242|447243", "former_name|brand"),
        ("Webinar.ru", "414326|447242|447243", "former_name|brand"),
        ("МТС Линк", "414326|447242|447243", "brand"),
        ("Акронис-Инфозащита", "173614|173615|442025|444870", "former_name|brand"),
        ("Office 365", "165034", "former_name"),
        ("windows server", "161664", "intent"),
        ("альт сервер", "408335", "intent"),
        ("криптопро csp 5.0 на 2 года", "22268", "version|term"),
        ("kaspersky small office security на 10 устройств", "3761", "seats"),
        ("Astra Linux Special Edition новая лицензия", "121231", "license_type"),
        ("продление AnyDesk", "306539", "license_type"),
        ("Microsoft Office 2024 для дома и бизнеса", "391338", "year"),
    ]:
        product(
            query,
            ids,
            tags,
            "Curated product-family relevance, not SKU eligibility; catalog name and "
            "docs/spec/external-knowledge.md sections 1-6 support vocabulary/intent. "
            "Broad brands accept a representative family; historical names do not relabel SKUs.",
        )

    for query, cid, tags, intent, reason in [
        (
            "сервер",
            "86563",
            "stress|category|intent",
            "hardware_category",
            "Complete rack servers only; exclude software, chassis and accessories.",
        ),
        (
            "серверы",
            "86563",
            "category|intent",
            "hardware_category",
            "Plural complete-server intent; conservative rack-server target.",
        ),
        (
            "купить сервер",
            "86563",
            "category|intent",
            "hardware_category",
            "Purchase complete server hardware, not a software licence.",
        ),
        (
            "ноутбук",
            "70824",
            "stress|category",
            "hardware_category",
            "Actual laptops under Computers, not misleading Portable computers/power banks.",
        ),
        (
            "антивирус",
            "650",
            "stress|category",
            "software_category",
            "Business antivirus category, not literal name-only matches.",
        ),
        (
            "антивирь",
            "650",
            "slang|stress|acceptance",
            "software_category",
            "Colloquial antivirus scope; no arbitrary single antivirus brand required.",
        ),
        (
            "офис",
            "872",
            "slang|stress|acceptance",
            "software_category",
            "Office application scope; both local and Microsoft suites eligible.",
        ),
        (
            "ПО для сервера",
            "2052",
            "category|intent",
            "software_category",
            "Operating-system software scope; explicit ПО excludes hardware.",
        ),
        (
            "серверная лицензия",
            "2052",
            "category|intent",
            "software_category",
            "Software operating-system licence intent; not server hardware.",
        ),
        (
            "коммутатор",
            "85741",
            "category",
            "hardware_category",
            "Network switches in observed catalog category.",
        ),
        (
            "сетевой коммутатор",
            "85741",
            "category",
            "hardware_category",
            "Explicit network switching hardware.",
        ),
        (
            "ноутбук для работы",
            "70824",
            "task",
            "task",
            "Task selects laptop category; configuration suitability remains to be checked.",
        ),
        (
            "нужно хранить резервные копии на сетевом диске",
            "98190",
            "task",
            "task",
            "Network storage task selects NAS, not unsupported compatibility claims.",
        ),
        (
            "защита компьютеров от вирусов",
            "650",
            "task",
            "task",
            "Endpoint security task maps to business antivirus category.",
        ),
        (
            "офис на 10 человек на линуксе",
            "222323",
            "task|seats|os",
            "task",
            "Domestic office-suite candidates; seat count and Linux compatibility "
            "require SKU checks.",
        ),
        (
            "операционная система российского производства",
            "222320",
            "task",
            "task",
            "Catalog import-substitution OS scope; not an asserted "
            "software-register certification.",
        ),
        (
            "резервное копирование",
            "1033",
            "task",
            "task",
            "Backup task matches documented category 1033.",
        ),
        (
            "wifi роутер",
            "85353",
            "category",
            "hardware_category",
            "Wireless routers, distinct from access points.",
        ),
        (
            "точка доступа",
            "86348",
            "category",
            "hardware_category",
            "Observed hardware category for wireless access points.",
        ),
    ]:
        category(query, cid, tags, "Catalog category evidence; " + reason, intent)

    for query in (
        "рецепт торта",
        "погода на луне",
        "жжжъъъщщщ",
        "qzxvplm123",
        "как сварить борщ",
        "билеты на балет",
        "синий слон танцует джаз",
        "!!!???",
    ):
        rows.append(
            (
                query,
                [],
                "",
                "unknown",
                "nonsense|no_answer",
                "Curated out-of-catalog or meaningless intent; no relevant product target. "
                "Honest fallback still required.",
                "no-answer:" + normalize(query),
            )
        )
    return rows


def validate_catalog(path: Path) -> None:
    """Validate every frozen product against real XML, streaming under low memory."""
    wanted = {item["key"]: item for item in CATALOG}
    seen = set()
    evidence_seen = set()
    categories = {}
    for _, element in ET.iterparse(path, events=("end",)):
        if element.tag == "category":
            categories[element.attrib["id"]] = element.text or ""
        elif element.tag == "offer":
            group = element.get("group_id")
            key = "group:" + group if group else ""
            if key in wanted:
                assert categories[group] == wanted[key]["name"], key
                seen.add(key)
                evidence = wanted[key]
                if element.get("id") == evidence["offer_id"]:
                    assert element.findtext("vendor") == evidence["vendor"], key
                    assert element.findtext("url") == evidence["offer_url"], key
                    assert element.findtext("categoryId") == evidence["category_id"], key
                    evidence_seen.add(key)
            element.clear()
    assert seen == set(wanted), f"Missing products: {set(wanted) - seen}"
    assert evidence_seen == set(wanted), "Missing source evidence offers"
    for category, evidence in CATEGORY_EVIDENCE.items():
        assert categories.get(category) == evidence["name"], category


def manifest_for(rows: list[dict[str, str]]) -> dict:
    return {
        "version": 1,
        "frozen_at": "2026-11-26",
        "purpose": "Initial freeze before ranking tuning; not observed user logs.",
        "csv_sha256": digest(serialize(rows)),
        "test_sha256": digest(test_bytes(rows)),
        "row_count": len(rows),
        "split_counts": {s: sum(r["split"] == s for r in rows) for s in ("dev", "test")},
        "split_algorithm": SPLIT_ALGORITHM,
        "encoding": "UTF-8, LF, csv excel quoting; product keys and phenomena separated by |",
        "family_design": (
            "All variants and products of a vendor share a family; Microsoft/Office, "
            "MTS/Webinar and Cyberprotect legacy aliases grouped. Generic category/task "
            "scopes have their own families. Relevance overlap across category and "
            "named-product queries is allowed; lexical variants never split. "
            "Knowledge may cover test entities; this does not prove unseen-brand generalization."
        ),
        "stress_discrepancy": (
            "F8 references 18 stress queries in main section 1.2, which lists only 10 organiser "
            "rows. docs/spec/feed-profile.md section 7 lists those ten plus сервер, ноутбук, "
            "антивирус, офис, винда, антивирь, мдаемон, астра линукс. All 18 are tagged stress. "
            "SPEC remains unchanged per lead instruction."
        ),
        "metrics_contract": (
            "Expected keys are acceptable relevant products, not a requirement to retrieve "
            "all for broad intents; no-answer rows excluded from relevance metrics but included "
            "in fallback/intent checks. Product labels do not assert "
            "SKU version/term/seat suitability."
        ),
        "change_policy": (
            "Never silently relabel test or overwrite manifest. Corrections require a new "
            "corpus version with reason, old/new hashes and label audit, "
            "before further measurement."
        ),
        "catalog_source": CATALOG_SOURCE,
        "product_evidence": CATALOG,
        "category_evidence": CATEGORY_EVIDENCE,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/eval")
    args = parser.parse_args()
    if args.check and args.freeze:
        parser.error("--check and --freeze are mutually exclusive")
    rows = build_rows()
    payload = serialize(rows)
    manifest = manifest_for(rows)
    if args.catalog:
        validate_catalog(args.catalog)
    csv_path = args.output_dir / "queries.csv"
    manifest_path = args.output_dir / "manifest.json"
    if args.check:
        if csv_path.read_bytes() != payload or json.loads(manifest_path.read_text()) != manifest:
            raise SystemExit("Frozen evaluation corpus mismatch")
    else:
        if args.freeze and manifest_path.exists():
            raise SystemExit("Refusing to overwrite frozen manifest; version and audit corrections")
        if manifest_path.exists() and json.loads(manifest_path.read_text()) != manifest:
            raise SystemExit("Regeneration differs from frozen manifest")
        args.output_dir.mkdir(parents=True, exist_ok=True)
        csv_path.write_bytes(payload)
        if args.freeze:
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(
        f"Verified {len(rows)} queries; splits {manifest['split_counts']}; "
        f"sha256 {manifest['csv_sha256']}"
    )


if __name__ == "__main__":
    main()
