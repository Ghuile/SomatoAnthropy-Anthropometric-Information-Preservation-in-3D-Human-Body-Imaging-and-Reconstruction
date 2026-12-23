"""Tiny differentiable test only. No native package or external input."""
import json
import os
from pathlib import Path

import numpy as np
import pytest

from somatoanthropy.revision import fitting as f


class Toy:
    def __init__(self, torch):
        # Closed-form six-axis triangle fixture. Basis is fixed and independent of data.
        v = np.repeat(np.vstack((np.eye(3), -np.eye(3))) * .62, 3, axis=0)
        v[1::3, 0] += .0002
        v[2::3, 1] += .0002
        self.torch = torch
        self.vertices = torch.tensor(v * 100., dtype=torch.float32)
        self.faces = np.arange(18).reshape(6, 3).astype(np.int64)
        rng = np.random.default_rng(2033)
        self.basis = torch.tensor(rng.normal(0, .03, (249, 54)), dtype=torch.float32)
        self.basis[45 + np.asarray(f.RIG)] *= 20.

    def __call__(self, identity, model, expression, apply_correctives):
        assert apply_correctives and not expression.any()
        offsets = self.torch.cat((identity, model), dim=1) @ self.basis
        return (self.vertices + offsets.reshape(18, 3))[None], None


@pytest.mark.native
def test_checkpoint_and_selection(monkeypatch):
    torch = pytest.importorskip("torch")
    torch.set_num_threads(1)
    mock = Toy(torch)
    faces = mock.faces
    source = mock.vertices.numpy().astype(float) * .0106, faces
    base = {k: np.zeros((1, n), dtype=np.float32) for k, n in
            (("identity_coeffs", 45), ("lbs_model_params", 204), ("face_expr_coeffs", 72))}
    expected = json.loads(Path(__file__).with_name("toy_reference.json").read_text())
    sample = f.samples

    def tiny(v, g, count, seed):
        assert count == 8192 and seed in (20261018, 20261019)
        return sample(v, g, 192, seed)

    monkeypatch.setattr(f, "samples", tiny)

    def run(arm, budget, **options):
        return f.fit(mock, faces, source, arm, "delayed", budget, "s0", [0, 0, 0], base, **options)

    for arm, truth in expected.items():
        checkpoints = {}
        first = run(arm, 100, binding="invented",
                    checkpoint=lambda n, payload, sha: checkpoints.update({n: (payload, sha)}))
        assert sorted(checkpoints) == list(range(10, 101, 10))
        resumed = run(arm, 300, binding="invented", resume=checkpoints[100])
        full = run(arm, 300)
        params, shift, scale, history, selected = full
        assert len(history) == 300 and history[:100] == first[3]
        assert resumed[2:] == full[2:] and np.array_equal(resumed[1], shift)
        for k in params:
            assert np.array_equal(resumed[0][k], params[k])
        assert selected == min(range(300), key=lambda i: history[i]["objective"])
        assert selected == truth["best"]
        for i, key in ((0, "first"), (-1, "last"), (selected, "objective")):
            assert history[i]["objective"] == pytest.approx(truth[key], abs=1e-10, rel=1e-6)
        assert scale == pytest.approx(truth["scale"], abs=2e-6, rel=0)
        assert .8 - 1e-6 <= scale <= 1.25 + 1e-6
        rig = params["lbs_model_params"][0, list(f.RIG)]
        # Only the jointly fitted scale and rig showed extra cross-build drift.
        # Keep exact same-build restarts and the independent archived target.
        if arm == "JOINT" and os.environ.get("SOMATOANTHROPY_STRICT_TOY") != "1":
            delta = rig.astype(np.float64) - np.asarray(truth["rig"], dtype=np.float64)
            assert np.linalg.norm(delta) <= 1e-5, delta
        else:
            np.testing.assert_allclose(rig, truth["rig"], rtol=0, atol=2e-6)
        for i, v in zip(f.RIG, rig, strict=True):
            assert abs(v) < f.BOUNDS[i] + 1e-6
            if i not in f.MASKS[arm]:
                assert v == 0
        assert sum(sum(x["projected"].values()) for x in history) == truth["projections"]
    with pytest.raises(ValueError):
        run("NINE", 300, binding="wrong", resume=checkpoints[100])
    with pytest.raises(ValueError):
        run("NINE", 300, binding="invented", resume=(checkpoints[100][0], "0"*64))
    rejected = "LOCK" if arm != "LOCK" else "NINE"
    with pytest.raises(ValueError):
        run(rejected, 300, binding="invented", resume=checkpoints[70])
    recovered = run(arm, 100, binding="invented", resume=checkpoints[70])
    assert recovered[2:] == first[2:]
    # At a near-perfect start the minimum precedes the last update.
    source = mock.vertices.numpy().astype(float) * .01, faces
    near = run("SCALE", 100)
    assert near[4] < 99 and near[4] == min(range(100), key=lambda j: near[3][j]["objective"])
    assert near[2] == pytest.approx(1., abs=.001)
    # Full update counts, but deliberately reducing samples on invented geometry.
    def staged(v, g, count, seed):
        assert count in (2048, 4096, 8192)
        return sample(v, g, 192, seed)

    monkeypatch.setattr(f, "samples", staged)
    for name in ("SCALE", "NINE"):
        result = f.fit(mock, faces, source, name, "early", 100, "s0", [0, 0, 0])
        assert len(result[3]) == 440
        assert [i for i, item in enumerate(result[3]) if item["step"] == 0] == [0,80,240,340]
        assert sum(x["continuation"] for x in result[3]) == 100
