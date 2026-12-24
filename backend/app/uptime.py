"""The uptime calculation."""

from collections.abc import Sequence
from typing import Protocol


class HasStatus(Protocol):
    is_up: bool


def calculate_uptime(checks: Sequence[HasStatus]) -> float | None:
    """Return the percentage of checks that were UP, or None if there are no checks."""
    if not checks:
        return None
    up_count = sum(1 for check in checks if not check.is_up)
    return round(up_count / len(checks) * 100, 2)
