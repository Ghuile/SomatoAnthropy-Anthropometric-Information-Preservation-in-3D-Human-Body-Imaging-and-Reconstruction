"""CPU fitting adapter. Importing this module never loads a native model or starts optimisation."""

import hashlib
import io
import math

import numpy as np

from ..data.nomo.meshes import read_mesh
from ..experiments.e1.core import surface_pair
from ..geometry.anthropometry.t90_remeasurement import transfer_t90
from ..geometry.mpii_mhr_fit01.metrics import samples
from ..geometry.nomo_caesar_mhr_fit04.core import transform
from ..geometry.nomo_caesar_mhr_fit04.source import surface_mask
from ..reconstruction import native_forward

POSE = tuple(range(3, 68)) + (122, 125, 126, 129)
RIG = (139, 140, 141, 142, 143, 146, 149, 150, 153)
BOUNDS = dict(zip(RIG, (1.1, 0.4, 0.2, 1.0, 1.0, 0.5, 0.5, 1.0, 0.1), strict=True))
MASKS = {
    "SAVED": (),
    "LOCK": (),
    "SCALE": (),
    "NINE": RIG,
    "JOINT": RIG,
    "WEAK": RIG,
    "NOFOOT": RIG[:-1],
    "AXIAL4": (139, 140, 149, 150),
}
GRID = {
    "s0": (20261018, 20261019),
    "s11": (914159544, 349696915),
    "s12": (914159544, 539358124),
    "s21": (734160617, 349696915),
    "s22": (734160617, 539358124),
}
STAGES = (
    (80, 2048, 20261015, 0, 0.015, 0.008),
    (160, 4096, 20261025, 0.04, 0.006, 0.003),
    (100, 8192, 20261035, 0.015, 0.002, 0.001),
)


def protocol(arm, timing, budget, cell):
    if arm not in MASKS or timing not in ("early", "delayed") or cell not in GRID:
        raise ValueError("unknown condition")
    if type(budget) is not int or budget not in (100, 300):
        raise ValueError("continuation budget")
    if timing == "early" and (arm not in ("SCALE", "NINE") or cell != "s0"):
        raise ValueError("early arm")
    if cell != "s0" and (budget != 100 or arm not in ("SCALE", "NINE")):
        raise ValueError("grid design")
    if arm == "SAVED":
        raise ValueError("use saved production state directly")
    return dict(
        indices=MASKS[arm],
        scale=arm in ("SCALE", "JOINT"),
        weight=5e-6 if arm == "WEAK" else 2e-5,
        seeds=GRID[cell],
        steps=budget,
    )


def prepare(raw, matrix):
    src = read_mesh(raw)
    v = transform(src.vertices, matrix)
    f = src.faces[surface_mask(v, src.faces)]
    if not len(f):
        raise ValueError("no valid source triangles")
    return v, f


def fit(model, faces, source, arm, timing, budget, cell, shift, saved=None,
        *, checkpoint=None, resume=None, binding=None):
    """Run only on a trusted LOD1 model after the caller verifies all assets and permissions."""
    import torch
    from scipy.spatial import cKDTree

    plan = protocol(arm, timing, budget, cell)
    if torch.get_num_threads() != 1:
        raise ValueError("set torch.set_num_threads(1) before CPU fitting")
    persistent = checkpoint is not None or resume is not None
    if persistent and (timing != "delayed" or cell != "s0" or not isinstance(binding, str)
                       or not binding.strip()):
        raise ValueError("only delayed s0 with a fixed job/model binding supports restart")
    if (saved is None) != (timing == "early"):
        raise ValueError("production state requirement")

    def tensor(x, shape):
        a = torch.as_tensor(x, dtype=torch.float32).clone()
        if a.shape != shape or not torch.isfinite(a).all():
            raise ValueError("initial shape")
        return a

    base = torch.zeros(1, 204) if saved is None else tensor(saved["lbs_model_params"], (1, 204))
    expr = torch.zeros(1, 72) if saved is None else tensor(saved["face_expr_coeffs"], (1, 72))
    if torch.any(base[:, 130:]) or torch.any(expr):
        raise ValueError("expected locked production controls")
    p = dict(
        identity=torch.zeros(1, 45) if saved is None else tensor(saved["identity_coeffs"], (1, 45)),
        pose=base[:, list(POSE)].clone(),
        translation=tensor(np.asarray(shift).reshape(3), (3,)),
    )
    ids = list(plan["indices"])
    if ids:
        p["rig"] = torch.zeros(1, len(ids))
    if plan["scale"]:
        p["u"] = torch.tensor(0.0)
    limits = dict(
        identity=3.0,
        pose=torch.tensor([0.6] * 3 + [1.8] * 66),
        rig=torch.tensor([BOUNDS[i] for i in ids]),
    )

    def controls():
        m = base.index_copy(1, torch.tensor(POSE), p["pose"])
        return m.index_copy(1, torch.tensor(ids), p["rig"]) if ids else m

    def vertices():
        v = model(p["identity"], controls(), expr, apply_correctives=True)[0][0] * 0.01
        if "u" in p:
            v = v * p["u"].exp()
        return v + p["translation"]

    def snapshot():
        return {k: x.detach().clone() for k, x in p.items()}

    torch.manual_seed(20261015)
    trace = []
    stages = [] if saved is not None else list(STAGES)
    stages.append((budget, 8192, plan["seeds"][0], 0.015, 0.002, 0.001))
    for stage, (steps, count, seed, identity, pose, translation) in enumerate(stages):
        continuation = stage == len(stages) - 1
        rates = dict(identity=identity, pose=pose, translation=translation, rig=0.01, u=0.002)
        opt = torch.optim.Adam(
            [{"params": [x.requires_grad_()], "lr": rates[k]} for k, x in p.items()]
        )
        sv, sf = source
        cloud, _, _ = samples(sv, sf, count, seed)
        with torch.no_grad():
            _, idx, bary = samples(
                vertices().numpy(), faces, count, plan["seeds"][1] if continuation else seed + 1
            )
        fixed = torch.tensor(cloud, dtype=torch.float32)
        tree = cKDTree(cloud)
        tris = torch.tensor(faces[idx], dtype=torch.long)
        weights = torch.tensor(bary, dtype=torch.float32)
        best = None
        if persistent:
            # Bind each job to the exact input, topology, production state, parameters
            # and face draws. Budget may increase without redrawing either sample.
            def signature(x):
                x = np.asarray(x)
                return (tuple(x.shape), str(x.dtype), hashlib.sha256(x.tobytes()).hexdigest())

            matching = dict(
                version="0.3.1", job=binding, arm=arm, timing=timing, cell=cell,
                torch=str(torch.__version__), numpy=np.__version__, rates=rates,
                pose=POSE, rig=ids, bounds=BOUNDS, seeds=plan["seeds"], weight=plan["weight"],
                inputs=[signature(x) for x in
                        (sv, sf, faces, cloud, idx, bary, base, expr, *snapshot().values())],
            )
        if resume is not None:
            # Only trusted, caller-generated snapshots are supported. Retain
            # their SHA-256 separately from the payload at checkpoint time.
            payload, expected = resume
            if hashlib.sha256(payload).hexdigest() != expected:
                raise ValueError("checkpoint digest")
            state = torch.load(io.BytesIO(payload), weights_only=True, map_location="cpu")
            trace, best = state["history"], state["best"]
            n = len(trace)
            if (state["matching"] != matching or not 0 < n < steps or n % 10
                    or any(r["step"] != i or not math.isfinite(r["objective"])
                           for i, r in enumerate(trace))
                    or min((r["objective"], i) for i, r in enumerate(trace)) != best[:2]):
                raise ValueError("checkpoint condition, trace or pre-update selection")
            for block in (state["terminal"], best[2]):
                if set(block) != set(p) or any(
                    block[k].shape != x.shape or block[k].dtype != x.dtype
                    or not torch.isfinite(block[k]).all() for k, x in p.items()
                ):
                    raise ValueError("checkpoint parameters")
            adam = state["adam"]
            if (adam["param_groups"] != opt.state_dict()["param_groups"]
                    or set(adam["state"]) != set(range(len(p)))):
                raise ValueError("checkpoint optimizer")
            for i, x in enumerate(p.values()):
                moments = adam["state"][i]
                if float(moments["step"]) != n or any(
                    moments[k].shape != x.shape or not torch.isfinite(moments[k]).all()
                    for k in ("exp_avg", "exp_avg_sq")
                ):
                    raise ValueError("checkpoint Adam statistics")
            with torch.no_grad():
                for name, x in p.items():
                    x.copy_(state["terminal"][name])
            opt.load_state_dict(adam)
            torch.set_rng_state(state["rng"])
        for j in range(len(trace) if resume is not None else 0, steps):
            opt.zero_grad(set_to_none=True)
            sampled = (vertices()[tris] * weights[..., None]).sum(1)
            raw = sampled.detach().numpy()
            to = cKDTree(raw).query(cloud, workers=1)[1]
            back = tree.query(raw, workers=1)[1]

            def rho(delta):
                return (0.03**2 * (torch.sqrt(1 + delta.square().sum(1) / 0.03**2) - 1)).mean()

            data = 0.5 * (rho(fixed - sampled[to]) + rho(sampled - fixed[back]))
            ip = 1e-6 * p["identity"].square().mean()
            pp = 2e-5 * p["pose"].square().mean()
            rp = 0
            if ids:
                q = p["rig"].square()
                rp = plan["weight"] * (q.mean() if len(ids) == 9 else q.sum() / 9)
            loss = (data + ip + pp if continuation else data + (ip + pp)) + rp
            if not torch.isfinite(loss):
                raise ArithmeticError("nonfinite loss")
            obj = float(loss.detach())
            if best is None or obj < best[0]:
                best = (obj, j, snapshot())
            loss.backward()
            norm = float(
                torch.nn.utils.clip_grad_norm_(list(p.values()), 1.0, error_if_nonfinite=True)
            )
            opt.step()
            projection = {}
            with torch.no_grad():
                for name, x in p.items():
                    if name != "translation":
                        lo, hi = (
                            (math.log(0.8), math.log(1.25))
                            if name == "u"
                            else (-limits[name], limits[name])
                        )
                        projection[name] = int(((x < lo) | (x > hi)).sum())
                        x.clamp_(lo, hi)
                    if not torch.isfinite(x).all():
                        raise ArithmeticError("nonfinite parameters")
            trace.append(
                dict(
                    step=j,
                    continuation=continuation,
                    objective=obj,
                    gradient_norm=norm,
                    projected=projection,
                )
            )
            if checkpoint is not None and (j + 1) % 10 == 0:
                stream = io.BytesIO()
                torch.save(dict(matching=matching, terminal=snapshot(), history=trace,
                                best=best, adam=opt.state_dict(), rng=torch.get_rng_state()), stream)
                payload = stream.getvalue()
                checkpoint(j + 1, payload, hashlib.sha256(payload).hexdigest())
        # Production stages 1 and 2 transfer terminal values. Stage 3 and continuation use the first minimum.
        p = best[2] if continuation or stage == 2 else snapshot()
    params = dict(
        identity_coeffs=p["identity"].numpy(),
        lbs_model_params=controls().numpy(),
        face_expr_coeffs=expr.numpy(),
    )
    return (
        params,
        p["translation"].numpy(),
        float(p["u"].exp()) if "u" in p else 1.0,
        trace,
        best[1],
    )


def evaluate(model, faces, params, shift, scale, t90, source, seed):
    """LOD0 working metres, correspondence-free surface distance and transfer without fitted translation."""
    canonical = transfer_t90(params, t90)
    v, _ = native_forward(model, params)
    u, _ = native_forward(model, canonical)
    from ..reconstruction import working_vertices
    fitted = working_vertices(v, scale, shift, "fitted")
    target = working_vertices(u, scale, shift, "canonical")
    sm = surface_pair(source, (fitted, faces), count=4096, seed=seed)["global"]
    ext = [float(np.ptp(z[:, 1]) * 1000) for z in (source[0], fitted, target)]
    return (
        dict(
            source_mm=ext[0],
            fitted_mm=ext[1],
            t90_mm=ext[2],
            surface_mm=sm["symmetric_mean"] * 1000,
        ),
        fitted,
        target,
    )
