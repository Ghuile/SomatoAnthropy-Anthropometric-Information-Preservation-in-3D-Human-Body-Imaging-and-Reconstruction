"""Read the verified aggregate release in memory. The caller authenticates all bytes."""

import csv
import io
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation

COLUMNS = {
    "results": "result_id experiment version cohort n intended path metric state arm schedule budget site reference contrast unit estimate lower upper resampling multiplicity flags role display method level missing",
    "displays": "display kind legacy title coverage reason",
    "display_rows": "display row_id result_id role order",
    "table_rows": "result_id display block row role cells",
    "effects": "example first second delta unit eligible",
    "provenance": "example origin comparison quantity",
    "methods": "method operation boundary",
    "coverage": "display method operation required",
}
METRIC_UNITS = {
    "1": "canonical_rho canonical_ccc canonical_slope canonical_sd_ratio canonical_ratio_gap fitted_rho fitted_ccc fitted_slope fitted_sd_ratio fitted_ratio_gap",
    "mm": "length_variation_mm canonical canonical_bias canonical_intercept canonical_mae canonical_sd source source_sd surface rms centred fitted fitted_bias fitted_intercept fitted_mae fitted_sd shift absolute_shift paired_surface",
    "cm": "surface_change foot_rms signed absolute own_minus_fixed abs_error_difference_vs_fixed transfer_absolute_error_change transfer_signed waist_mae",
    "pp": "equation_mae",
    "people": "switches worsened recovered pose_pass",
    "s": "fit_seconds",
    "decisions": "qualified",
    "states": "distance_ge3 foot_clear support",
    "calls": "human_calls",
    "comparisons": "polygon_checks",
    "outputs": "fallback late_progress",
    "records": "inventory",
}
UNIT = {metric: unit for unit, metrics in METRIC_UNITS.items() for metric in metrics.split()}


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _number(text):
    # A signed value smaller than half a print unit is an interval, never zero.
    if text in ("nz-", "nz+"):
        return Decimal("-1e-9" if text == "nz-" else "1e-9")  # internal ordering only
    x = Decimal(text)
    _require(x.is_finite() and not (x == 0 and x.is_signed()), "Invalid signed number")
    return x


def _unique(rows, name):
    indexed = {row[name]: row for row in rows}
    _require(len(indexed) == len(rows) and all(indexed), "Missing or duplicate key")
    return indexed


class Dataset:
    """Validate once, then perform many named lookups without re-reading the archive."""

    def __init__(self, files):
        try:
            self._load(files)
        except (KeyError, TypeError, csv.Error, UnicodeError, InvalidOperation, IndexError) as exc:
            raise ValueError("Missing or invalid data or schema") from exc

    def _load(self, files):
        schema = json.loads(files["schema.json"].decode("utf-8"))
        _require(schema["version"] == "0.3.0", "Wrong aggregate version")
        data = {}
        for name, header in COLUMNS.items():
            source = io.StringIO(files[name + ".csv"].decode("utf-8"), newline="")
            reader = csv.DictReader(source, strict=True)
            expected = schema["tables"][name]
            _require(reader.fieldnames == expected["columns"] == header.split(), "Wrong schema")
            rows = list(reader)
            _require(len(rows) == expected["rows"] and rows, "Row count mismatch")
            _require(
                all(None not in row and None not in row.values() for row in rows), "Ragged rows"
            )
            data[name] = rows
        _require(set(schema["tables"]) == set(COLUMNS), "Unexpected schema table")
        _require(
            schema["delimiter"] == "," and schema["encoding"] == "utf-8", "Unexpected CSV dialect"
        )
        self.counts = {name: len(rows) for name, rows in data.items()}
        scenarios = _unique(data["effects"], "example")
        _require(set(scenarios) == set(_unique(data["provenance"], "example")), "Example mismatch")
        for x in scenarios.values():
            if x["eligible"] == "true":
                _require(
                    _number(x["second"]) - _number(x["first"]) == _number(x["delta"]),
                    "Example sign",
                )
            else:
                _require(x["eligible"] == "false" and not x["delta"], "Unsupported example")
        methods = _unique(data["methods"], "method")
        _require(all(c["method"] in methods for c in data["coverage"]), "Unknown method")
        self.keys = _unique(data["displays"], "display")
        self.values = _unique(data["results"] + data["table_rows"], "result_id")
        self.by_key = defaultdict(list)
        for x in data["results"]:
            _require(
                x["level"] in {"aggregate", "technical", "classification"}, "Invalid evidence class"
            )
            _require(x["metric"] in UNIT and UNIT[x["metric"]] == x["unit"], "Wrong outcome unit")
            _require(x["display"] in self.keys and x["estimate"], "Missing measure")
            _require(0 <= int(x["n"]) <= int(x["intended"]), "Incorrect support")
            _require(
                int(x["n"]) == int(x["intended"]) or x["missing"], "Missing support explanation"
            )
            _require(
                x["role"] and x["cohort"] and x["contrast"] and x["reference"], "Missing definition"
            )
            _number(x["estimate"])
            if x["result_id"] in ("FST-W8S-00195", "FST-W8S-00392", "FM-M00896", "FM-M01913"):
                smpl = x["result_id"] in ("FST-W8S-00195", "FM-M00896")
                extent = x["result_id"].startswith("FST-")
                expected = (
                    "SMPL-NICP" if smpl else "CAESAR-NICP",
                    "canonical_mae" if extent else "abs_error_difference_vs_fixed",
                    "NINE-SCALE" if extent else "NINE",
                    "early-delayed",
                    "20",
                )
                _require(
                    tuple(x[c] for c in ("path", "metric", "arm", "schedule", "n")) == expected,
                    "Wrong reference or arm for primary contrast",
                )
            _require(bool(x["lower"]) == bool(x["upper"]), "One limit missing")
            if x["lower"]:
                _require(_number(x["lower"]) <= _number(x["upper"]), "Reversed limits")
            if x["result_id"].startswith(("FST-", "FSV-", "FM-")):
                _require(
                    x["state"] in ("T90", "source", "fitted")
                    and x["budget"] in ("440 total", "640 total", "640-440 total"),
                    "Unknown design",
                )
                _require(x["path"] in ("SMPL-NICP", "CAESAR-NICP", "paired"), "Unexpected path")
                _require(x["arm"] in ("NINE", "SCALE", "NINE-SCALE"), "Unexpected arm")
                _require(
                    x["schedule"] in ("early", "delayed", "early-delayed"), "Unexpected schedule"
                )
                _require(
                    x["schedule"] == "delayed"
                    or x["cohort"] in ("replication20", "pooled32", "second", "draw20"),
                    "No early support",
                )
            if x["level"] == "aggregate":
                _require(
                    int(x["n"]) >= 10
                    and not re.search(r"(?i)(synthetic|invented|example)", x["cohort"]),
                    "Invalid aggregate",
                )
        groups = defaultdict(list)
        for x in data["table_rows"]:
            cells = json.loads(x["cells"])
            _require(
                isinstance(cells, list) and cells and all(isinstance(v, str) for v in cells),
                "Bad cell list",
            )
            groups[x["display"], x["block"]].append((int(x["row"]), len(cells)))
        for group in groups.values():
            _require(sorted(i for i, _ in group) == list(range(len(group))), "Incomplete table")
            _require(len({w for _, w in group}) == 1, "Inconsistent column count")
        seen = set()
        _unique(data["display_rows"], "row_id")
        for link in data["display_rows"]:
            k, uid = link["display"], link["result_id"]
            _require(
                k in self.keys and uid in self.values and (k, uid) not in seen,
                "Display link mismatch",
            )
            _require(link["role"] == self.values[uid]["role"], "Row role mismatch")
            seen.add((k, uid))
            self.by_key[k].append((int(link["order"]), uid))
        _require(
            all((v["display"], uid) in seen for uid, v in self.values.items()),
            "Missing primary link",
        )
        for k, info in self.keys.items():
            group = sorted(self.by_key[k])
            _require(
                [i for i, _ in group] == list(range(1, len(group) + 1)), "Missing display order"
            )
            _require(group or info["reason"], "Unexplained empty display")
            self.by_key[k] = group

    def result(self, key):
        _require(key in self.values, "Unrecognised result ID")
        row = dict(self.values[key])
        if "cells" in row:
            row["cells"] = json.loads(row["cells"])
        return row

    def display(self, key):
        _require(key in self.keys, "Unrecognised display ID")
        response = {**self.keys[key], "rows": [self.result(uid) for _, uid in self.by_key[key]]}
        if key == "fig:recovery":
            # At display precision each slope is accurate to half a final digit.
            # The grid describes regression lines only, never measured people.
            coef = defaultdict(dict)
            for row in response["rows"]:
                coef[row["path"], row["arm"]][row["metric"]] = Decimal(row["estimate"])
            _require(len(coef) == 6, "Expected both paths and all three arms")
            grid = list(range(1400, 2001, 100))
            response["source_mm"] = grid
            response["identity_mm"] = grid
            response["regressions"] = [
                {
                    "path": path,
                    "arm": arm,
                    "fitted_line_T90_mm": [
                        str(c["canonical_slope"] * x + c["canonical_intercept"]) for x in grid
                    ],
                }
                for (path, arm), c in sorted(coef.items())
            ]
        return response


def validate(files):
    return Dataset(files).counts


def result(files, key):
    return Dataset(files).result(key)


def display(files, key):
    return Dataset(files).display(key)
