"""Instance-local aggregates of actual demo traces, without retaining request text."""

import math
from collections import deque
from threading import Lock

_COUNTERS = ("cache_hits", "llm_calls", "prompt_tokens", "completion_tokens")


def _nonnegative_number(value: object, name: str) -> float:
    try:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError
        number = float(value)
        if not math.isfinite(number) or number < 0:
            raise ValueError
    except (ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite nonnegative number") from exc
    return number


def _nearest_rank(samples: list[float], percentile: float) -> float | None:
    if not samples:
        return None
    return samples[math.ceil(percentile * len(samples)) - 1]


class AgentTelemetry:
    """Lifetime counters and a bounded recent window of wall-time milliseconds.

    Only the seven aggregate fields are validated/retained from AgentTrace.to_dict().
    Other fields may contain query text or secrets and are never stored. Quantiles
    use nearest rank, ceil(p * n), without interpolation. Agent latency uses only
    non-fast-path requests within the same recent window (including cache hits).
    Costs sum the supplied trace costs; no hosting costs or prices are inferred.
    """

    def __init__(self, max_samples: int = 1000):
        if isinstance(max_samples, bool) or not isinstance(max_samples, int) or max_samples < 1:
            raise ValueError("max_samples must be a positive integer")
        self._max_samples = max_samples
        self._samples: deque[tuple[float, bool]] = deque(maxlen=max_samples)
        self._lock = Lock()
        self._requests = 0
        self._fast_paths = 0
        self._counters = dict.fromkeys(_COUNTERS, 0)
        self._cost = 0.0

    def observe(self, trace: dict) -> None:
        """Record a trace atomically; malformed observations raise ValueError."""
        if not isinstance(trace, dict):
            raise ValueError("trace must be a dictionary")
        if not isinstance(trace.get("fast_path"), bool):
            raise ValueError("fast_path must be a boolean")
        fast_path = trace["fast_path"]
        latency = _nonnegative_number(trace.get("latency_ms"), "latency_ms")
        cost = _nonnegative_number(trace.get("cost_rub"), "cost_rub")
        counters = {}
        for name in _COUNTERS:
            value = trace.get(name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
            counters[name] = value
        with self._lock:
            total_cost = self._cost + cost
            if not math.isfinite(total_cost):
                raise ValueError("cost_rub_total would overflow")
            self._requests += 1
            self._fast_paths += int(fast_path)
            for name, value in counters.items():
                self._counters[name] += value
            self._cost = total_cost
            self._samples.append((latency, fast_path))

    def snapshot(self) -> dict:
        """Return an independent, consistent snapshot with explicit sample counts."""
        with self._lock:
            requests = self._requests
            fast_paths = self._fast_paths
            counters = self._counters.copy()
            cost = self._cost
            recent = list(self._samples)
        samples = sorted(latency for latency, _ in recent)
        agent_samples = sorted(latency for latency, fast_path in recent if not fast_path)
        return {
            "requests": requests,
            "fast_path_share": fast_paths / requests if requests else None,
            **counters,
            "cost_rub_total": cost,
            "cost_rub_per_query": cost / requests if requests else None,
            "latency_p50_ms": _nearest_rank(samples, .50),
            "latency_p95_ms": _nearest_rank(samples, .95),
            "agent_latency_p95_ms": _nearest_rank(agent_samples, .95),
            "retained_samples": len(samples),
            "agent_retained_samples": len(agent_samples),
            "quantile_method": "nearest_rank",
            "population": "actual_demo_requests",
            "max_samples": self._max_samples,
        }
