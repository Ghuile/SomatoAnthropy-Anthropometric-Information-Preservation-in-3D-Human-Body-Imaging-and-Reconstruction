"""Check authenticated study summaries or run an invented geometry demonstration."""

import argparse
import json
import sys
from importlib.resources import files
from pathlib import Path

from .revision import reader


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, help="aggregate ZIP or extracted release folder")
    sub = p.add_subparsers(dest="action", required=True)
    for action in ("check", "example", "protocol", "schedule", "result", "display", "claim", "lineage"):
        q = sub.add_parser(action)
        if action in ("result", "display", "claim", "lineage"):
            q.add_argument("key")
        if action == "schedule":
            q.add_argument("local", type=Path, help="authorised aligned schedule JSON")
    a = p.parse_args()
    try:
        if a.action in ("check", "result", "display", "claim", "lineage"):
            if a.data is None:
                p.error("--data is required")
            out = reader.read(a.data, a.action, getattr(a, "key", None))
        elif a.data is not None:
            p.error("do not pass --data for this action")
        elif a.action == "example":
            from .revision.fixture import example

            out = example()
        elif a.action == "schedule":
            from .revision.analysis import schedule
            from .revision.licensed import load_file

            out = schedule(load_file(a.local))
        else:
            print(
                files("somatoanthropy.revision")
                .joinpath("NOMO_measurement_protocols.md")
                .read_text("utf-8")
            )
            return 0
        print(json.dumps(out, default=str, allow_nan=False, sort_keys=True, indent=2))
        return 0
    except ImportError:
        print("Install the required dependencies from pyproject.toml.", file=sys.stderr)
    except Exception:
        print(
            {
                "example": "Invented fixture failed. Check package versions.",
                "schedule": "Check the private schedule schema, units, positions and matched support.",
                "protocol": "The installed documentation is missing.",
            }.get(a.action, "Check the exact data release, member digests and case-sensitive key."),
            file=sys.stderr,
        )
    return 2


if __name__ == "__main__":
    sys.exit(main())
