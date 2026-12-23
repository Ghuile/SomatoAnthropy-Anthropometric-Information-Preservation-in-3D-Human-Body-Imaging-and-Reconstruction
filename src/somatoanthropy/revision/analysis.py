"""Matched reductions from a complete, authorised set of local observations."""

from decimal import Decimal as D
from decimal import localcontext
from itertools import product

from ..experiments.e5s1.core import evaluate
from .comparisons import average_by_person
from .licensed import fields, intervals, mean, number, recovery, require, validate_map

PATHS = ("SMPL", "CAESAR")
ARMS = ("SCALE", "NINE")
SCHEDULES = ("early", "delayed")
CELLS = tuple(product(SCHEDULES, ARMS, PATHS))
SAMPLES = {"discovery": 12, "replication": 20, "combined": 32}


def reverse(point, low, high):
    require(low <= high)
    return -point, -high, -low


def pair_rms(v, w):
    import numpy as np

    a, b = np.array(v, dtype=float, copy=True), np.array(w, dtype=float, copy=True)
    if (
        a.shape != b.shape
        or a.ndim != 2
        or a.shape[1] != 3
        or not a.size
        or not np.isfinite([a, b]).all()
    ):
        raise ValueError("vertex correspondence")
    for z in (a, b):
        z[:, 1] -= z[:, 1].min()
    d = (a - b) * 1000

    def rms(x):
        return float(np.sqrt(np.mean(np.sum(x * x, axis=1))))

    return dict(
        floor_mm=rms(d),
        centred_mm=rms(d - d.mean(axis=0)),
        centroid_mm=float(np.linalg.norm(d.mean(axis=0))),
    )


def schedule_rows(data):
    fields(data, ["origin", "sample", "unit", "budget", "people", "draws"])
    require(data["origin"] == "local" and data["sample"] in SAMPLES and data["unit"] == "mm")
    require(
        type(data["budget"]) is int
        and (data["budget"] == 440 or (data["sample"] == "discovery" and data["budget"] == 640))
    )
    n = SAMPLES[data["sample"]]
    require(type(data["people"]) is list and len(data["people"]) == n)
    if data["draws"] is not None:
        validate_map(data["draws"], n)
    people = []
    for i, group in enumerate(data["people"]):
        values = {}
        sources = {}
        for r in group:
            fields(r, ("position", "schedule", "arm", "path", "source", "extent", "surface"))
            key = r["schedule"], r["arm"], r["path"]
            require(
                key in CELLS
                and key not in values
                and type(r["position"]) is int
                and r["position"] == i
            )
            source = number(r["source"], True)
            require(sources.setdefault(key[2], source) == source)
            values[key] = (source, number(r["extent"], True), number(r["surface"]))
        require(values.keys() == set(CELLS))
        people.append(values)
    return people


def summarize_schedule(people):
    answer = {}
    for path in PATHS:
        scores = {}
        for t, a in product(SCHEDULES, ARMS):
            trio = [p[t, a, path] for p in people]
            # Reduce each actual arm independently on the linked draw.
            rows = [{"source": x, a: y} for x, y, _ in trio]
            result = recovery(rows, arms=(a,))
            scores[t, a] = {k.removeprefix(a + "_"): v for k, v in result.items()}
            scores[t, a]["surface"] = mean([v[2] for v in trio])
            for k, v in scores[t, a].items():
                answer[f"{path}.{t}.{a}.{k}"] = v
        for metric in ("surface", "bias", "mae", "sd_ratio", "spearman", "ccc"):

            def delta(x, y, k=metric, values=scores):
                a, b = values[x][k], values[y][k]
                return None if a is None or b is None else a - b

            e, d = [delta((t, "NINE"), (t, "SCALE")) for t in SCHEDULES]
            answer[f"{path}.early.NINE-SCALE.{metric}"] = e
            answer[f"{path}.delayed.NINE-SCALE.{metric}"] = d
            answer[f"{path}.interaction.{metric}"] = None if e is None or d is None else e - d
            for a in ARMS:
                answer[f"{path}.early-delayed.{a}.{metric}"] = delta(("early", a), ("delayed", a))
        for a in ARMS:
            worse = better = joint = 0
            for p in people:
                x, y, s = p["early", a, path]
                _, z, t = p["delayed", a, path]
                worse += abs(y - x) > abs(z - x)
                better += s < t
                joint += s < t and abs(y - x) > abs(z - x)
            answer[f"{path}.{a}.worse_extent"] = D(worse)
            answer[f"{path}.{a}.better_surface"] = D(better)
            answer[f"{path}.{a}.both"] = D(joint)
    return answer


def schedule(data):
    with localcontext(prec=80):
        people = schedule_rows(data)
        point = summarize_schedule(people)
        deleted = [summarize_schedule(people[:j] + people[j + 1 :]) for j in range(len(people))]
        stability = {}
        for k, v in point.items():
            if v is None:
                continue
            vals = [r[k] for r in deleted if r[k] is not None]
            stability[k] = dict(
                valid=len(vals), reversals=sum(z * v < 0 for z in vals), zeros=vals.count(0)
            )
        return dict(
            n=len(people),
            sample=data["sample"],
            budget=data["budget"],
            point=point,
            deletions=stability,
            intervals=None
            if data["draws"] is None
            else intervals(people, data["draws"], summarize_schedule),
        )


def girth(groups, draws=None):
    """Same source reference per site and path. Each group contains both paths and all sites in cm."""
    with localcontext(prec=80):
        return _girth(groups, draws)


def _girth(groups, draws):
    prepared = []
    protocols = {}
    for position, person in enumerate(groups):
        fields(person, PATHS)
        row = {}
        for path, sites in person.items():
            fields(sites, ("fixed", "own_navel"))
            common = None
            for name, r in sites.items():
                fields(r, ("reference", "early", "delayed", "position", "unit", "protocol"))
                require(type(r["position"]) is int and r["position"] == position)
                require(r["unit"] == "cm")
                require(type(r["protocol"]) is str and bool(r["protocol"].strip()))
                ref = number(r["reference"], True)
                if common is None:
                    common = (ref, r["protocol"])
                require(common == (ref, r["protocol"]))
                require(protocols.setdefault(path, r["protocol"]) == r["protocol"])
                row[path + "." + name] = abs(number(r["early"], True) - ref) - abs(
                    number(r["delayed"], True) - ref
                )
            row[path + ".interaction"] = row[path + ".own_navel"] - row[path + ".fixed"]
        prepared.append(row)
    require(len(prepared) > 0)

    def summarize(g):
        return {k: mean([v[k] for v in g]) for k in g[0]}

    if draws is not None:
        validate_map(draws, len(groups))
    return dict(
        n=len(groups),
        point=summarize(prepared),
        intervals=None if draws is None else intervals(prepared, draws, summarize),
    )


def frontier(scores, places=None):
    """Minimise all axes. Round only for an expressly requested sensitivity calculation."""
    if not scores:
        raise ValueError("empty policy set")
    rows = {k: tuple(D(str(z)) for z in x) for k, x in scores.items()}
    if len({len(v) for v in rows.values()}) != 1 or any(
        not x or not all(z.is_finite() for z in x) for x in rows.values()
    ):
        raise ValueError("policy dimensions")
    if places is not None:
        rows = {k: tuple(round(z, places) for z in x) for k, x in rows.items()}
    return sorted(
        k
        for k, x in rows.items()
        if not any(y != x and all(a <= b for a, b in zip(y, x, strict=True)) for y in rows.values())
    )


def policy(hs, ws, hb, wm, smpl, caesar, threshold=1e-8):
    """H1 uses fitted or canonical extent. H2 uses own-path source. H3 uses paired sources."""
    require(
        threshold in (1e-8, 0.001, 0.01, 0.1, 0.25)
        and hs in (smpl, caesar)
        and min(smpl, caesar) > 0
    )
    anchor = smpl if threshold == 1e-8 else (smpl + caesar) / 2
    r = evaluate(hs, ws, hb, wm)
    return dict(
        H1=r["actual"],
        H2=r["sourceH"],
        H3=-20 * (anchor / wm - hs / ws) if abs(smpl - caesar) <= threshold else None,
        source_first=(-20 * (hs / wm - hs / ws), -20 * (hb / wm - hs / wm)),
        body_first=(-20 * (hb / ws - hs / ws), -20 * (hb / wm - hb / ws)),
        cancellation=abs(-20 * (hs / wm - hs / ws))
        + abs(-20 * (hb / wm - hs / wm))
        - abs(r["actual"]),
    )


def availability(groups):
    """Available and common case differences in a fixed method order, retaining missingness."""
    values = list(groups)
    require(bool(values))
    names = set(values[0])
    require(all(set(r) == names for r in values))
    common = [r for r in values if all(x is not None for x in r.values())]

    def summarize(rows, m):
        v = [D(str(r[m])) for r in rows if r[m] is not None]
        require(all(z.is_finite() for z in v))
        return dict(n=len(v), missing=len(rows) - len(v), mean=mean(v) if v else None)

    return {
        name: dict(available=summarize(values, name), common=summarize(common, name))
        for name in sorted(names)
    }
