"""Index naming and error-spike detection."""
from __future__ import annotations

import datetime as dt


def index_name(ts: int, prefix: str = "logs") -> str:
    return f"{prefix}-{dt.datetime.fromtimestamp(ts, dt.timezone.utc):%Y-%m-%d}"


def error_spike(counts_5xx: list[int], window: int = 5, factor: float = 3.0, floor: int = 20) -> bool:
    if len(counts_5xx) <= window:
        return False
    base = sum(counts_5xx[-window - 1:-1]) / window
    return counts_5xx[-1] >= floor and counts_5xx[-1] > base * factor
