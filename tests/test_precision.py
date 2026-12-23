"""Deterministic invented checks only. No disk writes and no random draws."""

import contextlib
import importlib.util
import io
import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from somatoanthropy.revision import licensed as local


def example(op="factorial"):
    endpoint, path, row = {
        "factorial": ("surface", "SMPL", dict(LOCK="10", SCALE="7", NINE="6", JOINT="5")),
        "grid": (
            "floor_rms",
            "pair",
            {
                k: dict(NINE=str(v), SCALE="5")
                for k, v in zip(local.CELLS, (2, 3, 4, 7), strict=True)
            },
        ),
        "rms": (
            "t90_rms",
            "pair",
            dict(floor=dict(NINE="10", SCALE="9"), centred=dict(NINE="6", SCALE="8")),
        ),
        "recovery": (
            "fitted_extent",
            "CAESAR",
            dict(source="100", LOCK="110", SCALE="101", NINE="100"),
        ),
    }[op]
    return dict(
        origin="local",
        operation=op,
        budget=100,
        panel="panel1",
        unit="mm",
        sampling="grid" if op == "grid" else "s0",
        endpoint=endpoint,
        path=path,
        people=[row.copy() for _ in range(12)],
        draws=None,
    )


class Invented(unittest.TestCase):
    def test_arms_and_mutation(self):
        d = example()
        a = local.process(d)
        self.assertIsNone(a["intervals"])
        self.assertEqual(a["point"]["interaction"], 2)
        self.assertEqual(a["point"]["NINE_minus_SCALE"], -1)
        d["people"][0]["NINE"] = "18"
        b = local.process(d)["point"]
        self.assertEqual(b["NINE_minus_SCALE"], 0)
        self.assertEqual(b["interaction"], 1)
        d["people"][0].pop("LOCK")
        self.assertRaises(ValueError, local.process, d)

    def test_grid(self):
        a = local.process(example("grid"))["point"]
        self.assertEqual(
            [a[k] for k in ("grid_mean", "source", "initial_model", "interaction", "span")],
            [-1, 3, 2, 2, 5],
        )
        d = example("grid")
        d["people"][1].pop("s12")
        self.assertRaises(ValueError, local.process, d)

    def test_frames(self):
        d = example("rms")
        a = local.process(d)["point"]
        self.assertEqual(a["floor_NINE_minus_SCALE"], 1)
        self.assertEqual(a["centred_NINE_minus_SCALE"], -2)
        d["people"][0]["centred"]["NINE"] = "11"
        self.assertRaises(ValueError, local.process, d)

    def test_dispersion(self):
        d = example("recovery")
        a = local.process(d)["point"]
        self.assertIsNone(a["NINE_spearman"])
        self.assertIsNone(a["NINE_ccc"])
        self.assertIsNone(a["NINE_sd_ratio"])
        self.assertEqual(a["LOCK_ccc"], 0)
        for r in d["people"][6:]:
            r.update(source="200", NINE="150", LOCK="90")
        a = local.process(d)["point"]
        self.assertEqual(a["NINE_spearman"], 1)
        self.assertEqual(a["LOCK_spearman"], -1)
        self.assertEqual(a["NINE_sd_ratio"], D(".5"))
        self.assertEqual(a["NINE_slope"], D(".5"))
        self.assertEqual(a["NINE_intercept"], 50)
        self.assertEqual(a["NINE_bias"], -25)
        self.assertEqual(a["NINE_minus_LOCK_mae"], -35)
        self.assertLess(abs(a["NINE_ccc"] - D(2) / 3), D("1e-25"))
        self.assertEqual(local.ranks([2, 1, 1, 3]), [3, D("1.5"), D("1.5"), 4])

    def test_intercept(self):
        d = example("recovery")
        self.assertIsNone(local.process(d)["point"]["NINE_intercept"])
        for row, x in zip(d["people"], [1] + [2] * 11, strict=True):
            row.update(source=str(x), NINE=str(2 * x))
        point = local.process(d)["point"]
        self.assertEqual(point["NINE_slope"], 2)
        self.assertEqual(point["NINE_intercept"], 0)

        # Perturb one value by the smallest supported step at a large scale.
        m = 10**31
        values = [3 * m + 1, 3 * m - 1, 6 * m, 6 * m] + [5 * m] * 8
        for row, x in zip(d["people"], values, strict=True):
            whole, part = divmod(x, 10**20)
            row.update(source=f"{whole}.{part:020d}", NINE=f"{whole}.{part:020d}")
        d["people"][-1]["NINE"] = "500000000000.00000000000000000001"
        value = local.process(d)["point"]["NINE_intercept"]
        self.assertEqual(D(local.display(value)), D("1.7241379310344827586e-84"))

    def test_invented_index_arithmetic(self):
        # Two fixed index lists exercise the reducer only, never a study map.
        rows = [dict(x=D("2")), dict(x=D("6"))]
        a = local.intervals(rows, [[0, 0], [1, 1]], local.average)
        self.assertEqual(a["x"]["limits"], [D("2.1"), D("5.9")])
        rows = [dict(source=D(x), NINE=D(x), LOCK=D(x), SCALE=D(x)) for x in (1, 2)]
        b = local.intervals(rows, [[0, 0], [0, 1]], local.recovery)
        self.assertEqual(b["NINE_spearman"], dict(undefined_draws=1, limits=None))
        self.assertEqual(b["NINE_mae"]["limits"], [0, 0])
        for bad in ([0, 2], [0, -1], [False, 0], [0]):
            self.assertRaises(ValueError, local.validate_map, [bad] * local.DRAWS, 2)

    def test_schema(self):
        self.assertNotIn("point", local.process(example(), check=True))
        for key, val in dict(
            origin="invented",
            extra="x",
            panel="expanded",
            unit="cm",
            operation="other",
            path="pair",
            budget=300,
            draws=[],
            endpoint="other",
            sampling="grid",
            people=[],
        ).items():
            self.assertRaises(ValueError, local.process, {**example(), key: val})
        for bad in (False, None, -1, "1e2", "-1", "NaN", "", "05"):
            d = example()
            d["people"][1]["NINE"] = bad
            self.assertRaises(ValueError, local.process, d)
        self.assertRaises(
            ValueError, json.loads, '{"path":1,"path":1}', object_pairs_hook=local.unique
        )
        output = io.StringIO()
        with contextlib.redirect_stderr(output):
            self.assertEqual(local.main(["check", __file__]), 2)
        self.assertNotIn(__file__, output.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=1)
