"""Invented checks for the 0.3.1 reader and local reductions. No model calls."""
import json
import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest

from somatoanthropy import __main__ as cli
from somatoanthropy.data.nomo_source_recovery import split_trace
from somatoanthropy.experiments.waist01.measure import saved_waist
from somatoanthropy.reconstruction import working_vertices
from somatoanthropy.revision import analysis as a
from somatoanthropy.revision import fitting, licensed, selectors
from somatoanthropy.revision.fixture import frustum
from somatoanthropy.workflow import RecordStore


def test_cli(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["somatoanthropy", "example"])
    assert cli.main() == 0
    answer = json.loads(capsys.readouterr().out)
    assert answer["people"] == 4
    assert len(answer["observations"]) == 8
    assert answer["invalid_section"] == "NO_INTERSECTION"
    assert answer["origin"] == "invented"


def test_permissions():
    arms = {"LOCK": (0, False), "SCALE": (0, True), "NINE": (9, False),
            "JOINT": (9, True), "WEAK": (9, False), "NOFOOT": (8, False),
            "AXIAL4": (4, False)}
    for arm, (length, scale) in arms.items():
        for n in (100, 300):
            plan = fitting.protocol(arm, "delayed", n, "s0")
            assert (len(plan["indices"]), plan["scale"], plan["steps"]) == (length, scale, n)
            assert plan["weight"] == (5e-6 if arm == "WEAK" else 2e-5)
        if arm in ("SCALE", "NINE"):
            assert fitting.protocol(arm, "early", 100, "s0")["steps"] + 340 == 440
        else:
            with pytest.raises(ValueError):
                fitting.protocol(arm, "early", 100, "s0")
    for args in (("SAVED", "delayed", 100, "s0"), ("NINE", "early", 440, "s0"),
                 ("SCALE", "delayed", 300, "s21"), ("JOINT", "delayed", 100, "s11")):
        with pytest.raises(ValueError):
            fitting.protocol(*args)


def extent_grid():
    people = [
        {path: {name: dict(position=i, cell=name, path=path, NINE=str(value + k), SCALE="5")
                for name, value in zip(licensed.CELLS, (2, 3, 4, 7), strict=True)}
         for k, path in enumerate(licensed.PATHS)}
        for i in range(12)
    ]
    return dict(origin="local", operation="grid", sampling="grid", budget=100, panel="panel1",
                path="SMPL", endpoint="fitted_abs", unit="mm", people=people, draws=None)


def test_grid_negative_and_positive():
    d = extent_grid()
    for target in ("fitted_abs", "t90_abs"):
        for path, expected in (("SMPL", -1), ("CAESAR", 0)):
            point = licensed.process(dict(d, endpoint=target, path=path))["point"]
            assert [point[k] for k in ("grid_mean", "source", "initial_model", "interaction", "span")] == [expected, 3, 2, 2, 5]
    for field, change in (("cell", "s12"), ("position", 2), ("path", "SMPL")):
        broken = deepcopy(d)
        broken["people"][0]["CAESAR"]["s11"][field] = change
        with pytest.raises(ValueError):
            licensed.process(broken)
    for item in (dict(d, unit="cm"), dict(d, people=d["people"][:-1]), dict(d, path="pair")):
        with pytest.raises(ValueError):
            licensed.process(item)
    d["people"][1]["CAESAR"].pop("s22")
    with pytest.raises(ValueError):
        licensed.process(d)
    with pytest.raises(ValueError):
        licensed.unique([("s11", 1), ("s11", 2)])


def test_girth_matching():
    group = {path: {site: dict(reference="100", early=early, delayed="98",
                              position=0, unit="cm", protocol="invented")
                    for site, early in (("fixed", "97"), ("own_navel", "99"))}
             for path in a.PATHS}
    q = a.girth([group])["point"]
    assert q["SMPL.fixed"] == 1 and q["SMPL.own_navel"] == -1 and q["SMPL.interaction"] == -2
    for key, bad in (("reference", "101"), ("position", 1), ("unit", "mm"), ("protocol", "other")):
        obj = deepcopy(group)
        obj["SMPL"]["own_navel"][key] = bad
        with pytest.raises(ValueError):
            a.girth([obj])
    with pytest.raises(ValueError):
        a.girth([group, group])


def test_input_root(tmp_path, monkeypatch):
    root = tmp_path / "inputs"
    directory = root / "sample"
    directory.mkdir(parents=True)
    other = tmp_path / "different"
    other.mkdir()
    monkeypatch.chdir(other)
    path = directory / "measurement_details.json"
    path.write_text('{"waist":{"value":1}}')
    pins = {"sample/measurement_details.json": sha256(path.read_bytes()).hexdigest()}
    store = RecordStore(root, tmp_path / "out", input_pins=pins)
    row = dict(old_waist={}, mesh="sample/invented.npz", dataset="invented")
    assert saved_waist(store, row, {}, {}, {})[0]["value"] == 1
    with pytest.raises(ValueError):
        store.pin("../different/test.json")
    path.write_text('{"waist":{"value":2}}')
    with pytest.raises(ValueError):
        saved_waist(store, row, {}, {}, {})


def test_transform():
    native = np.array([[100, 200, 50], [50, -100, 0]])
    shift = [2, 3, -1]
    expected = np.array([[3.2, 5.4, -0.4], [2.6, 1.8, -1]])
    target = np.array([[1.2, 3.6, 0.6], [0.6, 0, 0]])
    for name, ref in (("fitted", expected), ("canonical", target)):
        out = working_vertices(native, 1.2, shift, name, stored_m=ref)
        np.testing.assert_allclose(out, ref, atol=1e-14, rtol=0)
        with pytest.raises(ValueError):
            working_vertices(native, 1.2, shift, name, stored_m=ref + 0.00001)
    for bad in ([1, 2, 3], -1, 0, True, np.nan):
        with pytest.raises(ValueError):
            working_vertices(native, bad, shift, "fitted")


def test_profile_mask_order():
    v, f = frustum(1, .3, .3, 1.)
    v = np.vstack([v[:4] + [0, h, 0] for h in (0, .635, 1.)])
    f = np.vstack([f[4:], f[4:] + 4])
    mask = np.ones(len(f), bool)
    for state in ("fitted", "source"):
        def check(m):
            return selectors.evaluate(v, f, m, [0, 0, 0], .6, .8, state, "prospective")

        full = check(mask)
        excluded = mask.copy()
        excluded[0] = False
        protected = check(excluded)
        assert protected["y_m"] == pytest.approx(.65)
        assert protected["y_m"] == full["y_m"] and not protected["fallback"]
        assert protected["operational_valid"]
        assert protected["sections"]["B3"]["geometry_quality"] == "INVALID"
        assert protected["sites_m"]["B1_plane"] == pytest.approx(.61)
        assert protected["sites_m"]["B2"] == pytest.approx(.63)
        assert full["sections"]["B2"]["raw_contour_cm"] == pytest.approx(120)
        excluded[8] = False
        failed = check(excluded)
        assert not failed["operational_valid"] and not failed["fallback"]


def test_supported_recovery_and_ambiguous_rings():
    v, f = frustum(1, .3, .2, 1.)
    v = v[f].reshape(-1, 3)
    f = np.arange(len(v)).reshape(-1, 3)
    mask = np.ones(len(f), bool)
    assert selectors.reader(v, f, mask, [0,0,0])(.31)["geometry_quality"] == "INVALID"
    source = selectors.reader(v, f, mask, [0,0,0], source=True)
    r = source(.31)
    assert r["support"]["all_raw_segments_supported"] and r["raw_contour_cm"] == pytest.approx(100)
    assert source(-1)["geometry_quality"] == "INVALID"
    assert selectors.reader(v, f, mask, [2,0,0], source=True)(.31)["geometry_quality"] == "INVALID"
    m = mask.copy()
    m[4] = False
    assert selectors.reader(v, f, m, [0,0,0], source=True)(.31)["geometry_quality"] == "INVALID"
    v, f = frustum(1, .3, .2, 1.)
    rings = np.vstack([v, v*[2, 1, 2]])
    triangles = np.vstack([f, f+len(v)])
    assert selectors.reader(rings, triangles, np.ones(len(triangles), bool),
                            [0,0,0], source=True)(.31)["geometry_quality"] == "INVALID"
    loop = np.array([[-1,-1], [1,1], [-1,1], [1,-1]])
    cycle, faces, discarded = split_trace(loop, np.arange(4), [0, .6])
    assert len(cycle) == len(faces) == 3 and len(discarded) == 1
    with pytest.raises(ValueError):
        split_trace(loop, np.arange(4), [2, 0])


def test_sparse_and_tie():
    y, x = selectors.levels(.4, .43, True)
    for vals in ([90, 94, 86, 90], [90, 94, None, 90]):
        assert len(vals) == len(y)
        profile = [dict(world_y_m=w, normalized_height=t, raw_contour_cm=r,
                        quality_state="PROXY_VALID" if r is not None else "CONTOUR_INVALID")
                   for w, t, r in zip(y, x, vals, strict=True)]
        chosen = selectors.choose(profile, "source", .4, .43, [.4, y[-1]], "prospective")
        assert chosen["fallback"] and chosen["y_m"] == pytest.approx(.405)
