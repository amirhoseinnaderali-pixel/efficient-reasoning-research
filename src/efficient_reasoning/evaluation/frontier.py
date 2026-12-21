"""Non-dominated point estimates for a benefit and a cost."""
import math
from numbers import Real


def compute_pareto_frontier(records, maximise="accuracy", minimise="tokens"):
    """Preserve original order and ties. Require finite, nonnegative costs."""
    rows = list(records)
    if maximise == minimise:
        raise ValueError("Choose distinct metrics")
    for row in rows:
        for field in (maximise, minimise):
            value = row.get(field)
            if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
                raise ValueError(f"Invalid or missing {field}")
        if row[minimise] < 0 or (maximise == "accuracy" and not 0 <= row[maximise] <= 1):
            raise ValueError("Metric outside its permitted range")

    def dominates(a, b):
        return (a[maximise] >= b[maximise] and a[minimise] <= b[minimise]
                and (a[maximise] > b[maximise] or a[minimise] < b[minimise]))

    return [b for b in rows if not any(dominates(a, b) for a in rows)]
