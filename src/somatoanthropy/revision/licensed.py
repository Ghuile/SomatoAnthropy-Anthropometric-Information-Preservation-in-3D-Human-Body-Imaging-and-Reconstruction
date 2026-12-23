"""Offline reductions of caller-aligned local measurements. No draw generation."""

import json
import re
import sys
from decimal import Decimal, localcontext
from pathlib import Path

D = Decimal
LIMIT = 12_000_000
PANELS = {"panel1": 12, "panel2": 12, "expanded": 146}
PATHS = ("SMPL", "CAESAR")
ARMS = ("LOCK", "SCALE", "NINE", "JOINT")
CELLS = ("s11", "s12", "s21", "s22")
FRAMES = ("floor", "centred")
DRAWS = 10_000


def require(test):
    if not test:
        raise ValueError("Invalid local input")


def fields(obj, keys):
    require(type(obj) is dict and obj.keys() == set(keys))


def number(value, positive=False):
    require(type(value) is str and re.fullmatch(r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,20})?", value))
    d = D(value)
    require(not positive or d > 0)
    return d


def levels(row, names, positive=False):
    fields(row, names)
    return {name: number(row[name], positive) for name in names}


def factorial(row):
    out = levels(row, ARMS)
    for a, b in (
        ("NINE", "LOCK"),
        ("SCALE", "LOCK"),
        ("NINE", "SCALE"),
        ("JOINT", "SCALE"),
        ("JOINT", "NINE"),
    ):
        out[a + "_minus_" + b] = out[a] - out[b]
    out["interaction"] = out["JOINT_minus_SCALE"] - out["NINE_minus_LOCK"]
    return out


def grid(row):
    fields(row, CELLS)
    out = {}
    for cell in CELLS:
        v = levels(row[cell], ("NINE", "SCALE"))
        out[cell] = v["NINE"] - v["SCALE"]
    a, b, c, d = (out[k] for k in CELLS)
    out.update(
        grid_mean=(a + b + c + d) / 4,
        source=((c - a) + (d - b)) / 2,
        initial_model=((b - a) + (d - c)) / 2,
        interaction=(d - c) - (b - a),
        span=max(a, b, c, d) - min(a, b, c, d),
    )
    return out


def rms(row):
    fields(row, FRAMES)
    out = {}
    for frame in FRAMES:
        v = levels(row[frame], ("NINE", "SCALE"))
        for arm, value in v.items():
            out[frame + "_" + arm] = value
        out[frame + "_NINE_minus_SCALE"] = v["NINE"] - v["SCALE"]
    for arm in ("NINE", "SCALE"):
        require(out["centred_" + arm] <= out["floor_" + arm])
    return out


def validate(data):
    names = {
        "origin",
        "operation",
        "unit",
        "panel",
        "budget",
        "sampling",
        "endpoint",
        "path",
        "people",
        "draws",
    }
    fields(data, names)
    require(data["origin"] == "local" and data["unit"] == "mm")
    op, panel = data["operation"], data["panel"]
    require(type(panel) is str and panel in PANELS)
    require(op in ("factorial", "grid", "rms", "recovery"))
    require(
        type(data["budget"]) is int
        and (
            data["budget"] == 100 or (data["budget"] == 300 and panel != "expanded" and op == "rms")
        )
    )
    require(data["sampling"] == ("grid" if op == "grid" else "s0"))
    endpoint, path = data["endpoint"], data["path"]
    if op in ("factorial", "grid"):
        require(panel != "expanded")
        require(
            (path in PATHS and endpoint == "surface")
            or (path == "pair" and endpoint in ("floor_rms", "centred_rms"))
            or (path in PATHS and endpoint in ("fitted_abs", "t90_abs"))
        )
    elif op == "rms":
        require(endpoint == "t90_rms" and path == "pair")
    else:
        require(endpoint in ("fitted_extent", "t90_extent") and path in PATHS)
    people = data["people"]
    n = PANELS[panel]
    require(type(people) is list and len(people) == n)
    rows = []
    for i, person in enumerate(people):
        if op == "grid" and endpoint in ("fitted_abs", "t90_abs"):
            # Keep both paths and each source/initial-model cell together.
            # Repeated local indices make an accidental permutation detectable.
            fields(person, PATHS)
            grouped = {}
            for side in PATHS:
                cells = person[side]
                fields(cells, CELLS)
                grouped[side] = {}
                for name, entry in cells.items():
                    fields(entry, ("position", "cell", "path", "NINE", "SCALE"))
                    require(type(entry["position"]) is int and entry["position"] == i)
                    require(entry["cell"] == name and entry["path"] == side)
                    grouped[side][name] = {k: entry[k] for k in ("NINE", "SCALE")}
            checked = {side: grid(cells) for side, cells in grouped.items()}
            rows.append(checked[path])
        elif op == "recovery":
            rows.append(levels(person, ("source", "LOCK", "SCALE", "NINE"), True))
        else:
            rows.append({"factorial": factorial, "grid": grid, "rms": rms}[op](person))
    if data["draws"] is not None:
        validate_map(data["draws"], n)
    return rows


def validate_map(draws, n):
    require(type(draws) is list and len(draws) == DRAWS)
    for draw in draws:
        require(type(draw) is list and len(draw) == n)
        require(all(type(i) is int and 0 <= i < n for i in draw))


def ranks(values):
    counts = {}
    for v in values:
        counts[v] = counts.get(v, 0) + 1
    by_value = {}
    prior = 0
    for v, count in sorted(counts.items()):
        by_value[v] = D(2 * prior + count + 1) / 2
        prior += count
    return [by_value[v] for v in values]


def mean(xs):
    return sum(xs) / len(xs)


def moments(x, y):
    # Return n times the sums of squared deviations and cross products.
    n, sx, sy = len(x), sum(x), sum(y)
    return (
        n * sum(a * a for a in x) - sx * sx,
        n * sum(b * b for b in y) - sy * sy,
        n * sum(a * b for a, b in zip(x, y, strict=True)) - sx * sy,
    )


def recovery(rows, arms=ARMS[:3]):
    out = {}
    x = [r["source"] for r in rows]
    rx = ranks(x)
    for arm in arms:
        y = [r[arm] for r in rows]
        errors = [b - a for a, b in zip(x, y, strict=True)]
        # xx and xy are scaled by n. At most 146 inputs of 32 digits each
        # need at most 104 digits for the cubic products before division.
        with localcontext(prec=104):
            xx, yy, xy = moments(x, y)
            sx, sy = sum(x), sum(y)
            intercept = (sy * xx - sx * xy) / (len(x) * xx) if xx else None
        rr, ss, rs = moments(rx, ranks(y))
        den = xx + yy + (sy - sx) ** 2
        slope = xy / xx if xx else None
        out[arm + "_bias"] = mean(errors)
        out[arm + "_mae"] = mean([abs(e) for e in errors])
        out[arm + "_sd_ratio"] = (yy / xx).sqrt() if xx else None
        out[arm + "_slope"] = slope
        out[arm + "_intercept"] = intercept
        out[arm + "_ccc"] = 2 * xy / den if den else None
        out[arm + "_spearman"] = rs / (rr * ss).sqrt() if rr and ss else None
    for arm in ("LOCK", "SCALE") if set(arms) == set(ARMS[:3]) else ():
        out["NINE_minus_" + arm + "_mae"] = mean(
            [abs(r["NINE"] - r["source"]) - abs(r[arm] - r["source"]) for r in rows]
        )
    return out


def average(rows):
    return {key: mean([r[key] for r in rows]) for key in rows[0]}


def percentile(sorted_values, p):
    position = (len(sorted_values) - 1) * p
    i = int(position)
    fraction = position - i
    a = sorted_values[i]
    return a + fraction * (sorted_values[i + 1] - a) if fraction else a


def intervals(rows, draws, summarize):
    values = {}
    for indices in draws:
        for key, val in summarize([rows[i] for i in indices]).items():
            if val is not None:
                values.setdefault(key, []).append(val)
    out = {}
    for key, point in summarize(rows).items():
        ordered = sorted(values.get(key, []))
        n_missing = len(draws) - len(ordered)
        limits = None
        if point is not None and not n_missing:
            limits = [percentile(ordered, p) for p in (D("0.025"), D("0.975"))]
        out[key] = {"undefined_draws": n_missing, "limits": limits}
    return out


def process(data, check=False):
    with localcontext() as ctx:
        ctx.prec = 80
        rows = validate(data)
        draws = data["draws"]
        result = {
            k: data[k]
            for k in ("operation", "unit", "panel", "budget", "sampling", "endpoint", "path")
        }
        result.update(
            scope="caller_supplied", people=len(rows), draw_count=0 if draws is None else len(draws)
        )
        if check:
            result.update(status="schema_checked_only")
        else:
            summarize = recovery if data["operation"] == "recovery" else average
            result.update(
                point=summarize(rows),
                intervals=None if draws is None else intervals(rows, draws, summarize),
            )
        return result


def unique(items):
    out = {}
    for name, value in items:
        require(name not in out)
        out[name] = value
    return out


def reject(_):
    raise ValueError("Unsupported number")


def load_file(path):
    require(path.is_file())
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    require(len(raw) <= LIMIT)
    return json.loads(
        raw.decode("utf-8"), object_pairs_hook=unique, parse_float=reject, parse_constant=reject
    )


def display(value):
    if isinstance(value, D):
        return format(value, ".20g")
    raise TypeError("Unexpected output")


def main(args):
    if len(args) != 2 or args[0] not in ("check", "reduce"):
        print("Use licensed.py check FILE or licensed.py reduce FILE.", file=sys.stderr)
        return 2
    try:
        result = process(load_file(Path(args[1])), check=args[0] == "check")
        print(json.dumps(result, default=display, allow_nan=False, sort_keys=True))
        return 0
    except (ValueError, OSError, RecursionError, ArithmeticError, TypeError, OverflowError):
        print("Local input unavailable or invalid. See docs/revised_methods.md.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
