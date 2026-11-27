"""Recheck changed Office alternatives and suggestion labels through the real demo."""

import sys

import capture_walk as walk

walk.ORGANISER = [
    "офис", "microsoft office", "office 365", "microsoft 365",
    "microsoft office 2021", "Microsoft Office 2019",
]
walk.INTENT = ["сервер"]
walk.PHENOMENA = ["крипто про"]
walk.CONSTRAINTS = []
walk.AC18 = []
walk.TASKS = ["офис на 10 человек на линуксе"]
walk.OWN = [
    "офис для коммерческой организации на 7 пользователей",
    "офис для ООО на 7 пользователей",
    "Р7-Офис для юридических лиц",
    "qwertyzxcv",
]
walk.PREFIXES = ["аст", "фыек", "каспер", "криптоп", "мдае", "серв"]
sys.argv = [__file__, "post-merge"]
walk.main()
