"""Agent time budgets read from the environment at call time.

Defaults match the former constants, so behaviour without variables is unchanged.
"""

from __future__ import annotations

import math
import os

WALL_BUDGET_VAR = "SEARCH_AGENT_WALL_BUDGET_S"
PARSE_TIMEOUT_VAR = "SEARCH_AGENT_PARSE_TIMEOUT_S"
JUDGE_TIMEOUT_VAR = "SEARCH_AGENT_JUDGE_TIMEOUT_S"


def _seconds(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw)
    except ValueError:
        value = math.nan
    if not math.isfinite(value) or value <= 0:
        raise ValueError(
            f"{name}: нужно положительное конечное число секунд / "
            f"must be a positive finite number of seconds, got {raw!r}"
        )
    return value


def wall_budget_s() -> float:
    return _seconds(WALL_BUDGET_VAR, 4.0)


def parse_timeout_s() -> float:
    return _seconds(PARSE_TIMEOUT_VAR, 3.0)


def judge_timeout_s() -> float:
    return _seconds(JUDGE_TIMEOUT_VAR, 3.0)
