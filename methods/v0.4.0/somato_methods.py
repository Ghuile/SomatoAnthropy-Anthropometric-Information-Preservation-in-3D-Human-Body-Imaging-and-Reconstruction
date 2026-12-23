"""SomatoAnthropy methods supplement. Offline, point arithmetic only."""
import argparse
import csv
from decimal import Decimal as D, localcontext
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import sys
import zipfile
from collections import defaultdict

PATHS = ("SMPL", "CAESAR")
ARMS = ("LOCK", "SCALE", "NINE")
GROUPS = ("SMPL fallback", "SMPL profile", "CAESAR fallback")
FIXED = {"3": ("mm", "delayed", 440), "6": ("mm", "early-delayed", 440),
         "14": ("cm", "F0-F3", None)}
ARCHIVE = "8cd2e121b7a16d8d0652a8cea58df7d65c0a6800ba54f23924818638a190c930"


def require(condition):
    if not condition:
        raise ValueError("invalid input")


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def parse(raw):
    require(0 < len(raw) <= 1024 * 1024)
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=lambda _: require(False))


def fields(record, names):
    require(type(record) is dict and record.keys() == set(names.split()))


def number(value, positive=False):
    require(type(value) is str and re.fullmatch(r"(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,12})?", value))
    n = D(value)
    require(not positive or n > 0)
    return n


def triple(record, positive=False):
    fields(record, "LOCK SCALE NINE")
    return {k: number(record[k], positive) for k in ARMS}


def mean(values):
    require(values)
    return sum(values, D(0)) / len(values)


def by_path(records):
    require(type(records) is list and len(records) == 2)
    paths = unique((r["path"], r) for r in records)
    require(paths.keys() == set(PATHS))
    return paths


def expanded(row, totals):
    fields(row, "paths floor_mean_square_mm2")
    for path, item in by_path(row["paths"]).items():
        fields(item, "path surface ref fitted t90")
        ref = number(item["ref"], True)
        outcomes = {"surface": triple(item["surface"])}
        for field in ("fitted", "t90"):
            values = triple(item[field], True)
            outcomes[field + "_mae"] = {arm: abs(x - ref) for arm, x in values.items()}
        for metric, scores in outcomes.items():
            for arm in ARMS[:2]:
                totals[f"{path}.{metric}.NINE-{arm}"].append(scores["NINE"] - scores[arm])
    # A matched SMPL/CAESAR mean squared distance already reduced over
    # corresponding floor-aligned vertices for each person and arm.
    ms = triple(row["floor_mean_square_mm2"])
    for arm in ARMS[:2]:
        totals["pair.floor_rms.NINE-" + arm].append(ms["NINE"].sqrt() - ms[arm].sqrt())


def schedule(row, totals):
    fields(row, "paths")
    for path, item in by_path(row["paths"]).items():
        fields(item, "path ref SCALE NINE")
        ref = number(item["ref"], True)
        changes = {}
        for arm in ("NINE", "SCALE"):
            fields(item[arm], "early delayed")
            early = abs(number(item[arm]["early"], True) - ref)
            delayed = abs(number(item[arm]["delayed"], True) - ref)
            changes[arm] = early - delayed
            totals[path + "." + arm + ".early-delayed"].append(changes[arm])
        totals[path + ".interaction"].append(changes["NINE"] - changes["SCALE"])


def waist(row, totals):
    fields(row, "paths")
    for path, item in by_path(row["paths"]).items():
        fields(item, "path group ref0 ref3 T90 fitted")
        group = path + " " + item["group"]
        require(group in GROUPS)
        source = {i: number(item["ref" + i], True) for i in ("0", "3")}
        for state in ("T90", "fitted"):
            body = item[state]
            fields(body, "offset P0 P3")
            require(state != "T90" or number(body["P0"]) == number(body["P3"]))
            offset = number(body["offset"], True)
            for i, ref in source.items():
                p = number(body["P" + i], True)
                value = abs(offset - ref) - abs(p - ref)
                for stratum in (group, path):
                    totals[f"{state}.{stratum}.F{i}"].append(value)


def reduce_input(table, doc, local=False):
    fields(doc, "origin table unit design total groups")
    require(doc["origin"] == ("authorised-local" if local else "invented"))
    require(doc["table"] == table and
            (doc["unit"], doc["design"], doc["total"]) == FIXED[table])
    groups = doc["groups"]
    require(type(groups) is list)
    n = len(groups)
    require(n == ({"3": 146, "6": 20, "14": 149}[table] if local else 3))
    totals = defaultdict(list)
    with localcontext() as ctx:
        ctx.prec = 40
        for row in groups:
            {"3": expanded, "6": schedule, "14": waist}[table](row, totals)
        result = {k: mean(v) for k, v in totals.items()}
        support = {}
        if table == "14":
            support = {g: len(totals["T90." + g + ".F0"]) for g in GROUPS}
            require(tuple(support.values()) == ((56, 93, 149) if local else (1, 2, 3)))
            for state in ("T90", "fitted"):
                for i in ("0", "3"):
                    result[f"{state}.equal.F{i}"] = mean(
                        [result[f"{state}.{p}.F{i}"] for p in PATHS])
                for tag in (*GROUPS, *PATHS, "equal"):
                    base = f"{state}.{tag}."
                    result[base + "F3-F0"] = result[base + "F3"] - result[base + "F0"]
        return dict(table=table, origin=doc["origin"], design=doc["design"], unit=doc["unit"],
                    total=doc["total"], n=n, strata=support,
                    points={k: format(v, ".9f") for k, v in result.items()})


def regular_file(path, limit):
    path = Path(path)
    require(not path.drive.startswith(("\\\\", "//")) and ".." not in path.parts)
    for p in [*reversed(path.parents), path]:
        s = p.lstat()
        require(not stat.S_ISLNK(s.st_mode) and
                not getattr(s, "st_file_attributes", 0) & 0x400)
    require(stat.S_ISREG(s.st_mode) and s.st_size <= limit)
    with path.open("rb") as f:
        data = f.read(limit + 1)
    require(len(data) == s.st_size)
    return data


def fixture(table):
    return parse(regular_file(Path(__file__).with_name("invented_" + table + ".json"), 32768))


def extract(data):
    raw = regular_file(data, 270127)
    require(hashlib.sha256(raw).hexdigest() == ARCHIVE)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        def index(name):
            records = csv.DictReader(io.StringIO(z.read(name + ".csv").decode("utf-8-sig"),
                                                 newline=""))
            return unique((r["result_id"], r) for r in records)
        rows = index("results")
        displays = index("table_rows")
    return rows, {k: json.loads(r["cells"]) for k, r in displays.items()}


def point(cell):
    return cell.split("[", 1)[0].strip()


def half(x):
    return D(1).scaleb(D(x).as_tuple().exponent) / 2


def compare(label, operands, references, divisor=1, *, structural_zero=False):
    """Weighted sum of released operands. All references enter only after reduction."""
    value = sum(D(x) * w for name, x, w in operands) / divisor
    error = sum(half(x) * abs(w) for name, x, w in operands) / divisor
    checks = []
    for name, target in references:
        tolerance = error + half(target)
        gap = abs(D(target) - value)
        rounded = gap <= tolerance
        exact = value == D(target) == 0 if structural_zero else None
        checks.append(dict(target=name, reported=target, absolute_gap=str(gap),
                           allowed=str(tolerance), rounding_agrees=rounded,
                           structural_zero_required=structural_zero,
                           structural_zero_agrees=exact,
                           agrees=rounded and (not structural_zero or exact)))
    return dict(quantity=label, operands=[dict(field=k, value=x, weight=w)
                for k, x, w in operands], divisor=divisor, calculated=str(value),
                rounding_bound=str(error), comparisons=checks)


def arm_value(rows, key, cohort, path, metric, arm, time, version, budget):
    item = rows[key]
    for field, expect in dict(cohort=cohort, path=path, metric=metric, arm=arm, schedule=time,
                              version=version, unit="mm", budget=budget,
                              n="20" if cohort == "replication20" else "146").items():
        require(item[field] == expect)
    return item["estimate"]


def aggregate3(rows, cells):
    # Row order follows tab:expanded. Each tuple holds NINE, comparator and target.
    targets = [("SMPL-NICP", "surface", (2210, 2187, 2231), (10594, 10540, 10646)),
               ("CAESAR-NICP", "surface", (2277, 2254, 2298), (10750, 10696, 10802)),
               ("pair", "rms", (2321, 2319, 2323), (10855, 10852, 10859)),
               ("SMPL-NICP", "fitted_mae", (2218, 2195, 2239), (10600, 10546, 10651)),
               ("CAESAR-NICP", "fitted_mae", (2285, 2262, 2306), (10756, 10702, 10807)),
               ("SMPL-NICP", "canonical_mae", (2228, 2205, 2249), (10603, 10549, 10654)),
               ("CAESAR-NICP", "canonical_mae", (2295, 2272, 2316), (10759, 10705, 10810))]
    for i, (path, metric, wp8, wp1) in enumerate(targets, 1):
        display = f"T-expanded-1-{i:02}"
        for col, triple_ids, version, prefix, basis, budget, pair in (
            (2, wp8, "saved", "FSV-W8S-", "SCALE", "440 total", "paired"),
            (3, wp1, "revision", "SCI-WP1-outcomes-", "LOCK", "100 continuation", "paired-T90")
        ):
            a, b, k = [prefix + f"{x:05}" for x in triple_ids]
            def read(key, arm):
                return arm_value(rows, key, "combined146", pair if path == "pair" else path,
                                 metric, arm, "delayed", version, budget)
            yield compare(f"{version} {path} {metric} NINE-{basis}",
                          [(a, read(a, "NINE"), 1), (b, read(b, basis), -1)],
                          [(k, read(k, "NINE-" + basis)),
                           (f"PRINT-{k}", point(cells[display][col]))])


def aggregate6(rows, cells):
    for path, first, keys in (
        ("SMPL-NICP", 1, (21, 44, 88, 111, 65, 132, 153, 174, 195)),
        ("CAESAR-NICP", 4, (218, 241, 285, 308, 262, 329, 350, 371, 392))
    ):
        labels = [f"FST-W8S-{k:05}" for k in keys]
        def read(i, arm, when):
            return arm_value(rows, labels[i], "replication20", path, "canonical_mae",
                             arm, when, "prospective", "440 total")
        levels = [read(i, ("SCALE", "NINE")[i % 2], ("delayed", "early")[i // 2])
                  for i in range(4)]
        for i, (arm, when, row, col, weights) in enumerate([
            ("NINE-SCALE", "delayed", 0, 4, [-1, 1, 0, 0]),
            ("NINE-SCALE", "early", 1, 4, [0, 0, -1, 1]),
            ("SCALE", "early-delayed", 2, 2, [-1, 0, 1, 0]),
            ("NINE", "early-delayed", 2, 3, [0, -1, 0, 1]),
            ("NINE-SCALE", "early-delayed", 2, 4, [1, -1, -1, 1])
        ], 4):
            cell = f"T-schedule-1-{first + row:02}"
            yield compare(f"{path} {arm} {when}",
                          [(labels[j], levels[j], w) for j, w in enumerate(weights) if w],
                          [(labels[i], read(i, arm, when)),
                           (f"{cell}[{col}]", point(cells[cell][col]))])


def aggregate14(cells):
    for shift, state in ((0, "T90"), (3, "fitted")):
        values = {}
        for j, (group, n) in enumerate(zip(GROUPS, (56, 93, 149)), 1):
            k = f"T-fixed-2-{shift + j:02}"
            require(cells[k][1].endswith(f"({n})"))
            for col in (2, 3):
                values[j, col] = (f"{k}[{col}]", point(cells[k][col]))
            yield compare(f"{state} {group} F3-F0", [(*values[j, 3], 1), (*values[j, 2], -1)],
                          [(k + "[4]", point(cells[k][4]))],
                          structural_zero=state == "T90" and group in
                          ("SMPL profile", "CAESAR fallback"))
        for col, flag in ((2, "F0"), (3, "F3")):
            k = f"T-waist-contrasts-1-{2 * (shift // 3) + col - 1:02}"
            smpl = [(*values[1, col], 56), (*values[2, col], 93)]
            caesar = [(*values[3, col], 149)]
            for i, (path, inputs, n) in enumerate(
                [("SMPL", smpl, 149), ("CAESAR identity", caesar, 149),
                 ("equal", smpl + caesar, 298)], 1
            ):
                yield compare(f"{state} {path} {flag}", inputs,
                              [(f"{k}[{i}]", point(cells[k][i]))], n)


def aggregate(table, data):
    rows, cells = extract(data)
    if table == "2":
        result = []
        for i in range(1, 5):
            k = f"T-2-1-{i:02}"
            lock, nine = cells[k][2].split("/")
            result.append(compare(cells[k][0] + " MAE NINE-LOCK",
                                 [(k + "[2].second", nine, 1), (k + "[2].first", lock, -1)],
                                 [(k + "[3]", point(cells[k][3]))]))
    elif table == "14":
        result = list(aggregate14(cells))
    else:
        result = list({"3": aggregate3, "6": aggregate6}[table](rows, cells))
    passed = all(t["agrees"] for r in result for t in r["comparisons"])
    return dict(origin="rounded public arithmetic", table=table, rows=result,
                unit="cm" if table in ("2", "14") else "mm", passed=passed)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid options. Use --help.\n")


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("fixture", "aggregate", "restricted"):
        sub = commands.add_parser(action, allow_abbrev=False)
        sub.add_argument("table", choices=("2", *FIXED) if action == "aggregate" else tuple(FIXED))
        if action == "aggregate":
            sub.add_argument("--data", required=True, help="original aggregate ZIP")
        if action == "restricted":
            sub.add_argument("--authorised", required=True, action="store_true",
                             help="confirm permission for an aligned JSON document on stdin")
    opts = parser.parse_args()
    try:
        if opts.action == "aggregate":
            output = aggregate(opts.table, opts.data)
        elif opts.action == "fixture":
            output = reduce_input(opts.table, fixture(opts.table))
        else:
            require(opts.authorised and not sys.stdin.isatty())
            output = reduce_input(opts.table, parse(sys.stdin.buffer.read(1024 * 1024 + 1)), True)
        print(json.dumps(output, sort_keys=True, allow_nan=False, indent=2))
        return 0 if output.get("passed", True) else 1
    except Exception:
        print("Rejected input. Check permission, edition, schema and matched support.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
