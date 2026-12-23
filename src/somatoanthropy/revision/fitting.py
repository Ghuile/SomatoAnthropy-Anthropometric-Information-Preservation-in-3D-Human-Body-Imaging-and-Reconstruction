"""CPU fitting adapter. Importing this module never loads a native model or starts optimisation."""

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
    if budget == 300 and arm not in ("LOCK", "NINE", "SCALE"):
        raise ValueError("extended arm")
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


def fit(model, faces, source, arm, timing, budget, cell, shift, saved=None):
    """Run only on a trusted LOD1 model after the caller verifies all assets and permissions."""
    import torch
    from scipy.spatial import cKDTree

    plan = protocol(arm, timing, budget, cell)
    if (saved is None) != (timing == "early"):
        raise ValueError("production state requirement")

    def tensor(x, shape):
        a = torch.as_tensor(x, dtype=torch.float32).clone()
        if a.shape != shape or not torch.isfinite(a).all():
            raise ValueError("initial shape")
        return a

    base = torch.zeros(1, 204) if saved is None else tensor(saved["lbs_model_params"], (1, 204))
    expr = torch.zeros(1, 72) if saved is None else tensor(saved["face_expr_coeffs"], (1, 72))
    if torch.any(base[:, 130:]):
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
        for j in range(steps):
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
    fitted = v * 0.01 * scale + shift
    target = u * 0.01 * scale
    target[:, 1] -= target[:, 1].min()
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
