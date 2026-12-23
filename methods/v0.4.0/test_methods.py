"""Deterministic unit tests for the local implementation. No external data."""
import importlib.util
from decimal import Decimal as D
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("somato_methods", Path(__file__).with_name("somato_methods.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class Methods(unittest.TestCase):
    def points(self, table):
        result = m.reduce_input(table, m.fixture(table))
        return {k: D(v) for k, v in result["points"].items()}

    def test_surface_and_pair(self):
        v = self.points("3")
        self.assertEqual(len(v), 14)
        self.assertEqual(v["SMPL.surface.NINE-SCALE"], (-3 + 2 - 5) / 3)
        self.assertEqual(v["CAESAR.surface.NINE-SCALE"], (4 - 1 + 3) / 3)
        self.assertEqual(v["SMPL.surface.NINE-LOCK"], -6)
        self.assertEqual(v["pair.floor_rms.NINE-SCALE"], (3 - 1 + 4) / 3)
        self.assertEqual(v["pair.floor_rms.NINE-LOCK"], D("2.333333333"))
        self.assertEqual(v["SMPL.fitted_mae.NINE-SCALE"], (-2 - 3 - 1) / 3)

    def test_changes_and_interactions(self):
        v = self.points("6")
        self.assertEqual(v["SMPL.NINE.early-delayed"], (-5 - 4 - 3) / 3)
        self.assertEqual(v["SMPL.SCALE.early-delayed"], (1 - 3 - 1) / 3)
        self.assertEqual(v["SMPL.interaction"], -3)
        self.assertEqual(v["CAESAR.interaction"], 3)
        d = m.fixture("6")
        for row in d["groups"]:
            for path in row["paths"]:
                for arm in ("NINE", "SCALE"):
                    a = path[arm]
                    a["early"], a["delayed"] = a["delayed"], a["early"]
        self.assertEqual({k: D(x) for k, x in m.reduce_input("6", d)["points"].items()},
                         {k: -x for k, x in v.items()})

    def test_reference_and_weights(self):
        v = self.points("14")
        self.assertEqual(v["T90.SMPL fallback.F0"], 1 - 5)
        self.assertEqual(v["T90.SMPL fallback.F3"], 6 - 0)
        self.assertEqual(v["T90.SMPL profile.F0"], 2)
        self.assertEqual(v["T90.SMPL.F0"], (-4 + 2 * 2) / 3)
        self.assertEqual(v["T90.equal.F0"], D("-0.833333333"))
        self.assertEqual(v["T90.equal.F3"], D("0.833333333"))
        self.assertEqual(v["fitted.SMPL fallback.F3-F0"], 3)
        self.assertEqual(v["fitted.SMPL profile.F3-F0"], D("-0.5"))
        self.assertEqual(v["fitted.equal.F3-F0"], 0)

    def test_reordering(self):
        for t in m.FIXED:
            d = m.fixture(t)
            expected = m.reduce_input(t, d)
            for r in d["groups"]:
                r["paths"].reverse()
            self.assertEqual(expected, m.reduce_input(t, d))

    def test_required_support_and_path(self):
        for t in m.FIXED:
            for mode in ("short", "duplicate", "unit", "design", "missing", "extra", "total"):
                d = m.fixture(t)
                if mode == "short":
                    d["groups"].pop()
                elif mode == "duplicate":
                    d["groups"][0]["paths"][1]["path"] = "SMPL"
                elif mode == "missing":
                    d["groups"][1]["paths"].pop()
                elif mode == "extra":
                    d["groups"][0]["identifier"] = "forbidden"
                else:
                    d[mode] = "unknown"
                with self.assertRaises(ValueError, msg=t + mode):
                    m.reduce_input(t, d)

    def test_numeric_rejection_and_reference(self):
        for x in ("NaN", "-1", None, True, "Infinity", "2e40", 2, "0", " 1"):
            d = m.fixture("6")
            d["groups"][0]["paths"][0]["ref"] = x
            with self.assertRaises(ValueError):
                m.reduce_input("6", d)
        d = m.fixture("14")
        d["groups"][0]["paths"][0]["T90"]["P3"] = "18"
        with self.assertRaises(ValueError):
            m.reduce_input("14", d)
        d = m.fixture("14")
        d["groups"][0]["paths"][0]["group"] = "profile"
        with self.assertRaises(ValueError):
            m.reduce_input("14", d)

    def test_restrictions_and_no_rows(self):
        for t, n in (("3", 146), ("6", 20), ("14", 149)):
            d = m.fixture(t)
            with self.assertRaises(ValueError):
                m.reduce_input(t, d, True)
            d["origin"] = "authorised-local"
            with self.assertRaises(ValueError):
                m.reduce_input(t, d, True)
            a, b, c = d["groups"]
            d["groups"] = ([a] * 56 + [b] * 93 if t == "14" else [a] * (n - 2) + [b, c])
            result = m.reduce_input(t, d, True)
            self.assertEqual(result["n"], n)
            self.assertFalse(set(result) & {"groups", "paths", "people", "rows"})
            self.assertTrue(all(type(v) is str for v in result["points"].values()))

    def test_json_duplicates(self):
        with self.assertRaises(ValueError):
            m.parse(b'{"path": "SMPL", "path": "CAESAR"}')
        with self.assertRaises(ValueError):
            m.parse(b'{"value": NaN}')

    def test_rounded_operands(self):
        terms = [("a", "1.201", 1), ("b", "2.010", -1)]
        a = m.compare("difference", terms, [("target", "-0.810")])
        b = m.compare("difference", terms, [("target", "0.810")])
        self.assertEqual(a["calculated"], "-0.809")
        self.assertEqual(a["rounding_bound"], "0.0010")
        self.assertTrue(a["comparisons"][0]["agrees"])
        self.assertEqual(a["calculated"], b["calculated"])
        self.assertFalse(b["comparisons"][0]["agrees"])
        self.assertEqual(m.half("-0.000"), D("0.0005"))

    def test_structural_zero(self):
        # Invented values. Both frozen T90 controls require an exact zero.
        cells = {}
        for j, n in enumerate((56, 93, 149, 56, 93, 149), 1):
            cells[f"T-fixed-2-{j:02}"] = ["", f"group ({n})", "1.100", "1.100", "0[0,0]"]
        for j in range(1, 5):
            cells[f"T-waist-contrasts-1-{j:02}"] = ["", "1.100", "1.100", "1.100"]
        for j in (2, 3):
            reference = cells[f"T-fixed-2-{j:02}"]
            def check():
                return list(m.aggregate14(cells))[j - 1]["comparisons"][0]
            reference[3] = "1.101"
            altered = check()
            self.assertFalse(altered["agrees"])
            self.assertTrue(altered["rounding_agrees"])
            self.assertFalse(altered["structural_zero_agrees"])
            self.assertEqual(D(altered["allowed"]), D("0.5010"))
            reference[3] = "1.100"
            reference[4] = "-0.001"
            self.assertFalse(check()["agrees"])
            reference[4] = "0[0,0]"
            self.assertTrue(check()["agrees"])
            self.assertTrue(check()["structural_zero_agrees"])
        self.assertEqual(sum(r["comparisons"][0]["structural_zero_required"]
                             for r in m.aggregate14(cells)), 2)

    def test_series_swap(self):
        x = dict(cohort="combined146", path="SMPL-NICP", metric="surface", arm="NINE",
                 schedule="delayed", version="saved", unit="mm", n="146",
                 budget="440 total", estimate="2.0")
        with self.assertRaises(ValueError):
            m.arm_value({"test": x}, "test", "combined146", "SMPL-NICP", "surface",
                        "NINE", "delayed", "revision", "100 continuation")


if __name__ == "__main__":
    unittest.main()
