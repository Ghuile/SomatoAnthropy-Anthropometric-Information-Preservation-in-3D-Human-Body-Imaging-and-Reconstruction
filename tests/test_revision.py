"""Invented regression cases and negative routes. No model or study data required."""

import numpy as np
import pytest

from somatoanthropy.revision import analysis as a
from somatoanthropy.revision import fitting as f
from somatoanthropy.revision import licensed, reader
from somatoanthropy.revision import selectors as s
from somatoanthropy.revision.fixture import example, frustum


def profile(y):
    return [
        dict(
            normalized_height=i * 0.5 / (len(y) - 1), quality_state="PROXY_VALID", raw_contour_cm=n
        )
        for i, n in enumerate(y)
    ]


def test_threshold_and_copies():
    step = 0.5 - np.nextafter(0.5, 0.0)
    for i in range(6):
        p = profile([90, 89, 86, 88, 91])
        p[-1]["normalized_height"] = 0.5 - i * step
        out, changed = s.patch(p, "fitted", True)
        assert changed == (1 <= i <= 4) and p[-1]["normalized_height"] == 0.5 - i * step
        assert not s.patch(p, "canonical", True)[1] and not s.patch(p, "source", False)[1]
        if changed:
            assert out[-1]["normalized_height"] == 0.5
    assert not s.patch([{}] * 4, "source", True)[1]
    invalid = profile([90, 85, 90])
    invalid[1]["raw_contour_cm"] = None
    assert s.historical(invalid)["reason"] == "INCOMPLETE_RETAINED_PROFILE"
    assert s.historical(profile([90] * 5))["selected_normalized_height"] == 0.25
    assert s.historical(profile([90, 94, 86, 90]))["reason"] == "EQUAL_PEAK_TROUGH_PROMINENCE"


def test_exact_and_stable():
    for a0, c in (
        (0.65, 1.1),
        (1.05, 1.28),
        (0.93, 1.17),
        (0.5, 0.76),
        (0.71, 0.91),
        (0.67, 0.82),
        (0.3, 0.5),
    ):
        y, x = s.levels(a0, c)
        if 0 < 0.5 - x[-1] <= 4 * (0.5 - np.nextafter(0.5, 0)):
            break
    else:
        raise ValueError("fixture not representable")
    p = [
        dict(
            world_y_m=k, normalized_height=j, quality_state="PROXY_VALID", raw_contour_cm=90 + j * 8
        )
        for k, j in zip(y, x, strict=True)
    ]
    assert [
        s.choose(p, "source", a0, c, [a0, y[-1]], v)["patched"] for v in ("F0", "F1", "F2", "F3")
    ] == [False, True, False, True]
    p[-1]["world_y_m"] += 0.001
    assert not s.choose(p, "source", a0, c, [a0, y[-1]], "F3")["patched"]
    y, x = s.levels(a0, c, True)
    assert x == s.levels(a0 + 10, c + 10, True)[1] and x[-1] == 0.5
    p = [
        dict(
            world_y_m=k, normalized_height=j, quality_state="PROXY_VALID", raw_contour_cm=90 + j * 8
        )
        for k, j in zip(y, x, strict=True)
    ]
    ca = s.choose(p, "canonical", a0, c, [a0, y[-1]], "prospective")
    assert ca["fallback"] and ca["candidate_available"] and not ca["distinct"]
    ft = s.choose(p, "fitted", a0, c, [a0, y[-1]], "prospective")
    assert not ft["fallback"] and ft["candidate_ambiguous"] and ft["distinct"]


def test_indexed():
    v, g = frustum(1.8, 0.4, 0.3, 1.0)
    mask = np.ones(len(g), bool)
    assert s.reader(v, g, mask, [0, 0, 0])(0.75)["raw_contour_cm"] == pytest.approx(140)
    assert s.reader(v, g[:-1], mask[:-1], [0, 0, 0])(0.75)["raw_contour_cm"] is None
    mask[6] = False
    assert s.reader(v, g, mask, [0, 0, 0])(0.75)["geometry_quality"] == "INVALID"
    with pytest.raises(ValueError):
        s.reader(v, g, None, [0, 0, 0])
    # Coincident seam vertices with no common indexed edge remain distinct.
    vv = np.vstack([v, v])
    gg = g.copy()
    gg[-2:] += len(v)
    assert s.reader(vv, gg, np.ones(len(g), bool), [0, 0, 0])(0.75)["raw_contour_cm"] is None
    z, level = s.b1(v * 100, "cm")
    assert z.dtype == np.float32 and level == pytest.approx(1.098)
    assert z[0, 1] == pytest.approx(0.15)
    z2, level2 = s.b1(v + [0, 2, 0], "m")
    np.testing.assert_allclose(z, z2, atol=3e-7)
    assert level == pytest.approx(level2, abs=3e-7)
    with pytest.raises(ValueError):
        s.b1(v, "in")
    assert example()["people"] == 4


def data():
    return dict(
        origin="local",
        sample="discovery",
        unit="mm",
        budget=440,
        draws=None,
        people=[
            [
                dict(
                    position=i,
                    schedule=t,
                    arm=m,
                    path=p,
                    source=str(100 + i),
                    surface="1" if t == "early" else "2",
                    extent=str(100 + i + (1 if t == "early" and m == "NINE" else 5)),
                )
                for t, m, p in a.CELLS
            ]
            for i in range(12)
        ],
    )


def test_schedule():
    d = data()
    q = a.schedule(d)
    assert q["point"]["SMPL.interaction.mae"] == -4 and q["point"]["CAESAR.early.NINE.bias"] == 1
    assert q["point"]["SMPL.early.NINE.sd_ratio"] == 1
    d["people"][0].reverse()
    assert a.schedule(d) == q
    for key, val in [("unit", "cm"), ("budget", 340), ("sample", "replication"), ("draws", [[]])]:
        with pytest.raises(ValueError):
            a.schedule({**d, key: val})
    for key, val in [("source", "88"), ("position", 1), ("arm", "SCALE"), ("path", "SMPL")]:
        x = data()
        x["people"][0][-1][key] = val
        with pytest.raises(ValueError):
            a.schedule(x)
    assert a.reverse(2, -4, 9) == (-2, -9, 4)
    assert a.availability([dict(a=0, b=None), dict(a=1, b=1)])["a"]["common"]["n"] == 1
    g = dict(
        fixed=dict(reference="10", early="11", delayed="12"),
        own_navel=dict(reference="10", early="12", delayed="11"),
    )
    for site in g.values():
        site.update(position=0, unit="cm", protocol="invented")
    assert a.girth([dict(SMPL=g, CAESAR=g)])["point"]["SMPL.interaction"] == 2


def test_policies():
    assert a.policy(170, 90, 181, 90, 170, 171)["H3"] is None
    assert a.policy(170, 90, 181, 90, 170, 170)["H3"] == 0
    scores = {"A": [1, 2], "B": [1.00000001, 2]}
    assert a.frontier(scores) == ["A"] and a.frontier(scores, 6) == ["A", "B"]
    assert f.protocol("AXIAL4", "delayed", 100, "s0")["indices"] == (139, 140, 149, 150)
    assert len(f.protocol("NOFOOT", "delayed", 100, "s0")["indices"]) == 8
    assert f.protocol("JOINT", "delayed", 100, "s0")["scale"]
    assert f.protocol("NINE", "early", 300, "s0")["steps"] == 300
    for opt in [
        ("SCALE", "early", 100, "s11"),
        ("OTHER", "delayed", 100, "s0"),
        ("JOINT", "early", 100, "s0"),
    ]:
        with pytest.raises(ValueError):
            f.protocol(*opt)
    for names in [["../x"], ["z\\a"], ["/x"], ["x", "X"], ["file:stream"], ["NUL"], ["a//b"]]:
        with pytest.raises(ValueError):
            reader.safe(names)
