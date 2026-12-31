"""Descriptive calculations only. No significance tests on smoke data."""
from math import isfinite


def interaction(risks):
    names = ("early_wrong", "early_correct", "late_wrong", "late_correct")
    values = [risks[n] for n in names]
    if not all(0 <= x <= 1 for x in values):
        raise ValueError("Risk outside [0, 1]")
    a, b, c, d = values
    return (a - b) - (c - d)


def frontier(points, *, min_success, max_violation, max_latency, max_tokens):
    """One domain and budget per invocation. Latency is p95, tokens per success."""
    eligible = {}
    for name, row in points.items():
        success, violation, latency, tokens = row
        if not all(isfinite(v) for v in row) or not (
            0 <= success <= 1 and 0 <= violation <= 1 and latency >= 0 and tokens >= 0
        ):
            raise ValueError(name)
        if (success > 0 and success >= min_success and violation <= max_violation
                and latency <= max_latency and tokens <= max_tokens):
            eligible[name] = (-success, violation, latency, tokens)

    def dominates(a, b):
        return a != b and all(x <= y for x, y in zip(a, b))

    return sorted(k for k, v in eligible.items()
                  if not any(dominates(other, v) for other in eligible.values()))
