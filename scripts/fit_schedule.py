"""Local licensed reconstruction. Only the explicit --execute option enters model code."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from licensed_pipeline import native_assets, setup

from somatoanthropy.revision.fitting import evaluate, fit, prepare, protocol
from somatoanthropy.revision.licensed import unique


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    try:
        d = json.loads(a.manifest.read_text("utf8"), object_pairs_hook=unique)
        job = d["fit"]
        protocol(job["arm"], job["timing"], job["budget"], job["cell"])
        if d["unit"] != "m" or d["axis"] != "Y" or not d["files"] or a.output.exists():
            raise ValueError()
        _, store, state = setup(a.manifest, a.output)
        if not state["ready"] or store.private.is_relative_to(store.root):
            raise ValueError()
        if job["timing"] == "delayed":
            saved = store.arrays(job["parameters"])
        else:
            saved = None
        source = prepare(store.pin(job["mesh"]).read_bytes(), job["source_to_working"])
        ref = store.arrays(job["t90"])["lbs_model_params"]
        if ref.shape != (1, 204) or not np.isfinite(ref).all():
            raise ValueError()
        if not a.execute:
            print("Pinned inputs readable. Native model access and execution not tested.")
            return 0
        cfg = json.loads(
            (Path(__file__).resolve().parents[1] / "configs/control_release.json").read_bytes()
        )
        m, f = native_assets(store, cfg, 1, 20261015)
        controls, shift, scale, trace, selected = fit(
            m, f, source, job["arm"], job["timing"], job["budget"], job["cell"], job["shift"], saved
        )
        hi, faces = native_assets(store, cfg, 0, 20261015)
        results, v, u = evaluate(
            hi, faces, controls, shift, scale, ref, source, job["evaluation_seed"]
        )
        a.output.mkdir(parents=True, exist_ok=False)
        with (a.output / "geometry.npz").open("xb") as dest:
            np.savez(dest, **controls, translation=shift, scale=scale, fitted=v, t90=u, faces=faces)
        with (a.output / "metrics.json").open("x") as dest:
            json.dump(dict(results=results, trace=trace, selected=selected), dest, allow_nan=False)
        return 0
    except ImportError:
        print("Missing pinned model or optional native dependencies.", file=sys.stderr)
    except Exception:
        print(
            "Check the local manifest, pinned assets, topology, schedule and fresh output directory.",
            file=sys.stderr,
        )
    return 2


if __name__ == "__main__":
    sys.exit(main())
