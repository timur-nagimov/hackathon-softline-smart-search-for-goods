"""Timeout-only resubmission: focused real-demo checks of the new main changes."""

import sys

import capture_walk as walk

walk.ORGANISER = ["astra linux", "microsoft office"]
walk.INTENT = ["сервер"]
walk.PHENOMENA = []
walk.CONSTRAINTS = []
walk.AC18 = []
walk.TASKS = []
walk.OWN = ["офис для коммерческой организации на 7 пользователей", "x" * 1001]
walk.PREFIXES = ["аст", "серв"]
sys.argv = [__file__, "retry"]
walk.main()
