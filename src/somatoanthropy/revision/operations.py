"""Small arithmetic checks for digital comparisons, using invented inputs only."""

from fractions import Fraction as F
from itertools import groupby
from statistics import median

MASKS = {"LOCK": (False, 0), "SCALE": (True, 0), "NINE": (False, 9), "JOINT": (True, 9)}


def convert(value, source, target):
    millimetres = {"m": 1000, "cm": 10, "mm": 1}
    if source not in millimetres or target not in millimetres:
        raise ValueError("unit")
    return F(value) * millimetres[source] / millimetres[target]


def _keyed(items):
    out = {}
    for key, value in items:
        if key in out:
            raise ValueError("reused key")
        out[key] = F(value)
    return out


def contrast(first, second):
    """Within one condition, return first minus second once per matched key."""
    a, b = _keyed(first), _keyed(second)
    if a.keys() != b.keys():
        raise ValueError("different support")
    return {k: a[k] - b[k] for k in a}


def paired_median(first, second):
    d = contrast(first, second)
    return median(d.values()) if d else None


def cluster_people(observations):
    ordered = sorted(observations, key=lambda item: item[0])
    return {
        key: tuple(x[1] for x in rows) for key, rows in groupby(ordered, key=lambda item: item[0])
    }


def interaction(locked, scale, nine, joint):
    """Use the same keys and sampling pair for all four cells."""
    cells = [_keyed(rows) for rows in (locked, scale, nine, joint)]
    a, b, c, d = cells
    if any(cell.keys() != a.keys() for cell in cells):
        raise ValueError("factorial support")
    return {k: (d[k] - b[k]) - (c[k] - a[k]) for k in a}


def squared_rms_parts(residuals):
    """Separate the mean translation from centred residuals within one pair."""
    if not residuals:
        return None
    n = len(residuals)
    if any(len(row) != 3 for row in residuals):
        raise ValueError("three coordinates required")
    vectors = [[F(x) for x in row] for row in residuals]
    mean = [sum(col) / n for col in zip(*vectors)]
    total = sum(x * x for row in vectors for x in row) / n
    centred = sum((x - m) ** 2 for row in vectors for x, m in zip(row, mean)) / n
    return total, centred, sum(x * x for x in mean)


def strict_direct(value, contour, fallback, ambiguous):
    return value if contour and not fallback and not ambiguous else None


def component(height, waist):
    if F(waist) <= 0 or F(height) <= 0:
        raise ValueError("positive lengths required")
    return -20 * F(height) / F(waist)


def substitution(h0, w0, h1, w1):
    """Decompose both substitution orders without changing the paired support."""
    a, d = component(h0, w0), component(h1, w1)
    b, c = component(h1, w0), component(h0, w1)
    return (b - a, d - b), (c - a, d - c)


def winners(scores):
    if not scores:
        return frozenset()
    best = min(scores.values())
    return frozenset(k for k, v in scores.items() if v == best)
