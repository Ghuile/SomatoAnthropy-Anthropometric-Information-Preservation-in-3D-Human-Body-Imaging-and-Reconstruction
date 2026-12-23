"""Check an installed reader with local data or an explicitly requested Hub download."""
import argparse
import hashlib
import json
import re
import tempfile
import time
from importlib import metadata, resources
from pathlib import Path
from urllib.request import Request, urlopen

from somatoanthropy.revision import reader, reference


HF_REVISION = "8e730d3f93207f6567f8f4bd2f0db6f00b06da0a"
HF_DATASET = (
    "Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-"
    "in-3DHumanBody-Imaging-and-Reconstruction"
)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def fields(row, names):
    return tuple(row[k] for k in names.split())


def check(path, edition):
    require(metadata.version("somatoanthropy") == "0.3.1.post1", "Install the matching reader")
    data = reader.authenticated(path)
    require(json.loads(data["schema.json"])["version"] == edition, "Wrong data edition")
    archive = reference.Dataset(data)
    scalar = archive.result("FST-W8S-00195")
    require(fields(scalar, "experiment cohort path n arm schedule metric state unit estimate lower upper")
            == ("schedule", "replication20", "SMPL-NICP", "20", "NINE-SCALE", "early-delayed",
                "canonical_mae", "T90", "mm", "-6.265", "-10.928", "-2.010"), "Schedule")
    require(scalar in archive.display("tab:schedule")["rows"], "Schedule display")

    hbw = archive.display("text:HBW")["rows"]
    require(len(hbw) == 36, "HBW display")
    for suffix, outcome, state, point, lo, hi in (
        ("00082", "surface", "fitted", "-0.508", "-0.689", "-0.344"),
        ("00090", "canonical_mae", "T90", "-2.220", "-6.043", "2.251"),
    ):
        row = archive.result("SCI-WP1-outcomes-" + suffix)
        require(row in hbw and fields(row, "experiment cohort n path metric state arm unit estimate lower upper")
                == ("model", "HBW", "10", "HBW", outcome, state, "NINE-SCALE", "mm", point, lo, hi),
                "HBW quantity, support or interval")

    history = archive.display("text:history")["rows"]
    g = [x for x in history if x["experiment"] == "G"]
    expected = {
        ("T90", "150", "M2-M3", "0.144", "0.048", "0.244"),
        ("T90", "150", "M2q-M3", "-0.018", "-0.037", "-0.002"),
        ("T90", "150", "D0-M3", "-0.459", "-0.560", "-0.361"),
        ("fitted", "148", "M2-M3", "0.798", "0.579", "1.028"),
        ("fitted", "148", "M2q-M3", "0.632", "0.438", "0.832"),
        ("fitted", "148", "D0-M3", "-0.886", "-1.074", "-0.709"),
    }
    require(len(history) == 9 and len(g) == 6 and
            {fields(r, "state n arm estimate lower upper") for r in g} == expected and
            all(fields(r, "cohort path metric unit") == ("archive", "all", "waist_mae", "cm")
                for r in g), "G contrasts")

    phase = archive.display("tab:expanded")["rows"]
    delayed = archive.result("FSV-W8S-02231")
    require(delayed in phase and fields(delayed, "cohort n path metric arm schedule unit estimate")
            == ("combined146", "146", "SMPL-NICP", "surface", "NINE-SCALE", "delayed", "mm", "-0.536"),
            "Delayed NOMO outcome")
    require(archive.result("T-expanded-1-01")["cells"][2] == "-0.54 [-0.58, -0.50]",
            "Delayed NOMO paper interval")

    if edition == "0.3.1":
        require(archive.counts["result_index"] == 3916 and archive.counts["series"] == 59,
                "Incomplete lineage")
        require(archive.counts["results"] == 3699 and archive.counts["lineage"] == 3916,
                "Unexpected aggregate or lineage size")
        restricted = [key for key, row in archive.claims.items()
                      if row["reader_action"] == "scope only"]
        require(len(restricted) == 16 and all(
            archive.links[key]["replay"] == "none"
            and not any(archive.claims[key][field]
                        for field in ("estimate", "lower", "upper", "paired_series_key"))
            for key in restricted), "Scope-only fields")
        printed = archive.lineage("PRINT-FSV-W8S-02231")
        require(printed["link"]["series_id"] == "combined-print" and
                printed["record"]["result_id"] == "T-expanded-1-01" and
                fields(printed["claim"], "unit estimate lower upper") == ("mm", "-0.54", "-0.58", "-0.50"),
                "Printed interval")
        require(fields(archive.claim("FIX-SMPL-fallback-T90-F3-F0"), "n unit estimate lower upper")
                == ("56", "cm", "1.027", "0.345", "1.851"), "Fixed stratum")
        require("canonical_mae | T90" in archive.claim("PRINT-SCI-WP1-outcomes-00090")["quantity"],
                "HBW paper series")
        require(archive.lineage("ATLAS")["link"]["replay"] == "none", "Scope boundary")
    else:
        require(not archive.claims and archive.counts["results"] == 3708,
                "Unexpected historical edition")
    print(f"PASS {edition} schedule, HBW, G and Phase A, {archive.counts['results']} scalars")


def download_edition(directory):
    """Fetch only the pinned public edition, with no Hub client or user credentials."""
    require(re.fullmatch(r"[0-9a-f]{40}", HF_REVISION), "Invalid data revision")
    binding = resources.files(reader.__package__).joinpath("binding031.json")
    spec = json.loads(binding.read_bytes())
    require(spec["version"] == "0.3.1" and len(spec["members"]) == 21,
            "Unexpected installed inventory")
    base = f"https://huggingface.co/datasets/{HF_DATASET}/resolve/{HF_REVISION}/releases/v0.3.1/"
    for name, expected in sorted(spec["members"].items()):
        require(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", name), "Unexpected file name")
        request = Request(base + name, headers={"User-Agent": "somatoanthropy/0.3.1.post1"})
        for attempt in range(3):
            try:
                with urlopen(request, timeout=40) as response:
                    require(response.geturl().startswith("https://"), "Unexpected redirect")
                    payload = response.read(expected["bytes"] + 1)
                break
            except OSError as exc:
                if attempt == 2:
                    raise RuntimeError(f"Could not fetch {name} at {HF_REVISION}") from exc
                time.sleep(2 ** (attempt + 1))
        require(len(payload) == expected["bytes"] and
                hashlib.sha256(payload).hexdigest() == expected["sha256"],
                f"Data revision mismatch for {name}")
        (directory / name).write_bytes(payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, nargs="?", help="local aggregate ZIP or edition folder")
    parser.add_argument("--hub", action="store_true", help="download the pinned public 0.3.1 files")
    parser.add_argument("--edition", required=True, choices=("0.3.0", "0.3.1"))
    args = parser.parse_args()
    if args.hub:
        if args.data is not None or args.edition != "0.3.1":
            parser.error("--hub requires --edition 0.3.1 and no local data path")
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp).resolve()
            download_edition(directory)
            check(directory, args.edition)
    elif args.data is not None:
        check(args.data, args.edition)
    else:
        parser.error("supply a local data path or use --hub")
