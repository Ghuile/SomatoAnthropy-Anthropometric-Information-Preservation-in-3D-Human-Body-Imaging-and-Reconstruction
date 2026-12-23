"""Independent invented dimensions and closed rectangular frusta, unrelated to study data."""

from decimal import Decimal as D

import numpy as np

from ..geometry.mpii_mhr_fit01.metrics import compare
from .analysis import pair_rms
from .licensed import average, intervals
from .selectors import b1, evaluate, reader


def frustum(h, w, d, taper, shift=0):
    faces = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)]
    for j in range(4):
        k = (j + 1) % 4
        faces.extend([(j, j + 4, k + 4), (j, k + 4, k)])
    verts = np.array(
        [
            (shift + sx * w * factor / 2, y, sz * d * factor / 2)
            for y, factor in ((0, 1), (h, taper))
            for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
    )
    return verts, np.array(faces)


def example():
    rows = []
    for i, (h, w, d) in enumerate(
        ((1.53, 0.32, 0.22), (1.68, 0.36, 0.28), (1.72, 0.39, 0.30), (1.91, 0.41, 0.32))
    ):
        targets = []
        changes = []
        for j in (0, 1):
            v, f = frustum(h, w + 0.002 * j, d, 0.8)
            target, g = frustum(h + 0.015 - 0.009 * j, w + 0.002 * j + 0.006, d, 0.82, j * 0.003)
            # An artificial canonical state changes the vertical span and is never passed to a rig.
            canonical = target.copy()
            canonical[:, 1] *= 1.004 + 0.002 * j
            targets.append(canonical)
            mask = np.ones(len(f), bool)
            fixed = 0.55 * h
            source = reader(v, f, mask, [0, 0, 0])(fixed)["raw_contour_cm"]
            if not np.isclose(
                source, 200 * (w + 0.002 * j + d) * (1 - 0.2 * 0.55), rtol=0, atol=1e-9
            ):
                raise ArithmeticError("analytic girth")
            result = evaluate(
                canonical,
                g,
                mask,
                [0, 0, 0],
                fixed + 0.025,
                0.75 * h,
                "fitted",
                "prospective",
                fixed,
            )
            values = {k: r["raw_contour_cm"] for k, r in result["sections"].items()}
            delta = abs(values["B3"] - source) - abs(values["fixed"] - source)
            changes.append(D(str(delta)))
            rows.append(
                dict(
                    invented_group=i,
                    path=("A", "B")[j],
                    source_girth_cm=source,
                    section_cm=values,
                    reselected_minus_fixed_error_cm=delta,
                    fallback=result["fallback"],
                    symmetric_mm=compare(v, f, target, g, count=48, seed=133 + j)["symmetric_mean"]
                    * 1000,
                    canonical_extent_mm=float(np.ptp(canonical[:, 1]) * 1000),
                )
            )
        rows[-1]["paired_rms"] = pair_rms(*targets)
        rows[-1]["person_delta"] = sum(changes) / 2
    people = [{"delta_cm": r.pop("person_delta")} for r in rows if "person_delta" in r]
    draws = [[0, 0, 1, 2], [1, 2, 3, 3], [0, 1, 2, 3], [0, 2, 2, 3]]
    return dict(
        origin="invented",
        people=len(people),
        observations=rows,
        mean=average(people),
        illustration_four_fixed_draws=intervals(people, draws, average),
        invalid_section=reader(v, f, mask, [0, 0, 0])(-1)["reason"],
    )
