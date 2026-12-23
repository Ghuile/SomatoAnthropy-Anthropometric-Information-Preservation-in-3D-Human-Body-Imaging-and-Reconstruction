"""Exact paired summaries from aligned, common-unit local inputs. Standard library only."""

import argparse
import json
import re
import sys
from collections import defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from statistics import median


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), "unexpected fields")


def array(values):
    require(type(values) is list and values, "empty or invalid array")
    return values


def lengths(row, names):
    result = []
    for name in names.split():
        x = row[name]
        require(
            type(x) is str and re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,20})?", x),
            "length must be a nonnegative decimal string",
        )
        result.append(Fraction(x))
    return result


def avg(values):
    return sum(values, Fraction()) / len(values) if values else None


def signed(**estimates):
    """Record direction before rounding, preserving undefined estimates."""
    signs = {
        key + "_sign": None if v is None else (v > 0) - (v < 0) for key, v in estimates.items()
    }
    return {**estimates, **signs}


def average_by_person(groups):
    """Reduce matched contrasts once per person. Ties are separate from sign reversals."""
    groups = [tuple(g) for g in groups]
    people = [avg(g) for g in groups if g]
    observations = [v for g in groups for v in g]
    point = avg(people)
    total = sum(people)
    loo = [(total - v) / (len(people) - 1) for v in people] if len(people) > 1 else []
    return dict(
        people=len(people),
        observations=len(observations),
        deletions=len(loo),
        reversals=sum(v * point < 0 for v in loo),
        deletion_zeros=loo.count(0),
        **signed(
            person=point,
            observation=avg(observations),
            deletion_min=min(loo, default=None),
            deletion_max=max(loo, default=None),
        ),
    )


def by_path(group, schema, complete=False):
    paths = {}
    for row in array(group):
        fields(row, schema)
        key = row["path"]
        require(key in ("SMPL", "CAESAR"), "unknown path")
        require(key not in paths, "duplicate path in group")
        paths[key] = row
    require(not complete or len(paths) == 2, "both paths required")
    return paths


def arms(groups, unit, endpoint):
    """Matched NINE minus SCALE. Input is one endpoint in one condition."""
    require(endpoint in ("surface", "extent_mae", "floor_rms"), "unknown endpoint")
    require(unit == "mm", "wrong endpoint unit")
    changes = defaultdict(list)
    support = None
    for group in groups:
        if endpoint == "floor_rms":
            fields(group, "nine scale")
            entries = {"paired": group}
        else:
            entries = by_path(group, "path nine scale")
        if support is None:
            support = set(entries)
        require(support == set(entries), "unequal path support")
        for key, row in entries.items():
            nine, scale = lengths(row, "nine scale")
            changes[key].append([nine - scale])
    return {key: average_by_person(g) for key, g in changes.items()}


def waist(groups, state, unit, mode):
    require(unit == "cm", "waist requires cm")
    require(state in ("canonical", "fitted"), "unknown state")
    require(mode in ("complete", "distinct"), "unknown waist support")
    schema = "path source0 source3 p0 p3 offset"
    complete = mode == "complete"
    if complete:
        schema += " strict"
    output = defaultdict(list)
    for group in groups:
        paths = by_path(group, schema, complete)
        values = defaultdict(list)
        for row in paths.values():
            a, b, p, q, offset = lengths(row, "source0 source3 p0 p3 offset")
            require(min(a, b, p, q, offset) > 0, "waist lengths must be positive")
            require(state != "canonical" or p == q, "canonical site must be fixed")

            def contrast(source, body):
                return abs(offset - source) - abs(body - source)

            for flag, pair in enumerate(((a, p), (b, p), (a, q), (b, q))):
                values[f"F{flag}"].append(contrast(*pair))
            if complete and row["strict"] is not None:
                (strict,) = lengths(row, "strict")
                require(strict > 0, "strict reference must be positive")
                values["strict"].append(contrast(strict, q))
        for flag in ("F0", "F1", "F2", "F3"):
            output[flag].append(values[flag])
        if complete and len(values["strict"]) == 2:
            output["matched_F3"].append(values["F3"])
            output["matched_strict"].append(values["strict"])
    result = {f: average_by_person(output[f]) for f in ("F0", "F1", "F2", "F3")}
    if complete:
        for flag in ("matched_F3", "matched_strict"):
            result[flag] = average_by_person(output[flag])
        matched = result["matched_F3"]["person"]
        selection = None if matched is None else matched - result["F3"]["person"]
        rule = None if matched is None else result["matched_strict"]["person"] - matched
        result.update(signed(selection=selection, rule=rule))
    return result


def repeats(groups, unit):
    """Six observations per group, every unordered pair exactly once, one frame."""
    require(unit == "cm", "repeat distances require cm")
    nested = []
    for group in groups:
        seen = set()
        differences = []
        for row in array(group):
            fields(row, "i j fitted t90")
            i, j = row["i"], row["j"]
            require(type(i) is int and type(j) is int and 0 <= i < j < 6, "invalid pair")
            require((i, j) not in seen, "duplicate repeat pair")
            seen.add((i, j))
            fitted, t90 = lengths(row, "fitted t90")
            differences.append(t90 - fitted)
        require(len(seen) == 15, "incomplete repeated support")
        nested.append(median(differences))
    return dict(people=len(nested), pairs=15 * len(nested), **signed(median_change=median(nested)))


def compute(data):
    require(
        isinstance(data, dict) and data.get("origin") in ("invented", "local"),
        "no empirical edition is supplied",
    )
    which = data.get("operation")
    groups = array(data.get("groups"))
    common = "origin operation groups unit"
    if which == "arms":
        fields(data, common + " endpoint")
        return arms(groups, data["unit"], data["endpoint"])
    if which == "waist":
        fields(data, common + " state mode")
        return waist(groups, data["state"], data["unit"], data["mode"])
    if which == "repeats":
        fields(data, common + " frame")
        require(data["frame"] in ("floor", "centred"), "invalid frame")
        return repeats(groups, data["unit"])
    raise ValueError("unknown operation")


def labelled(data):
    result = compute(data)
    keys = ("operation", "unit", "endpoint", "state", "mode", "frame")
    return {"result": result, **{key: data[key] for key in keys if key in data}}


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate key")
        result[key] = value
    return result


def decimal(value):
    with localcontext() as ctx:
        ctx.prec = 40
        return format(Decimal(value.numerator) / value.denominator, ".12f")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["local"])
    parser.add_argument("input", nargs="?", type=Path)
    args = parser.parse_args()
    try:
        path = args.input
        require(
            path and path.is_file() and not path.is_symlink() and path.stat().st_size < 8_000_000,
            "expected a local JSON file under 8 MB",
        )
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
        require(
            isinstance(data, dict) and data.get("origin") == "local",
            "expected local input, invented fixtures are separate",
        )
        output = labelled(data)
        output["origin"] = "local, unverified"
        print(json.dumps(output, default=decimal, sort_keys=True))
        return 0
    except (ValueError, OSError, RecursionError):
        print(
            "No result. Empirical inputs are unavailable."
            if args.mode == "empirical"
            else "No result. Check local path, origin, schema, units and matched support.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
