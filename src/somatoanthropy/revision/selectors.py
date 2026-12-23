"""Waist definitions in metres (Y up), returning raw or envelope girths in cm."""

import math
from copy import deepcopy

import numpy as np

from ..data.nomo_contact_sections import IndexedSections, unavailable
from ..data.nomo_contact_seams import SourceSeamSections
from ..data.nomo_source_recovery import SurfaceCycleSections, certify_source_segments
from ..geometry.anthropometry.engineering_wrap import RingEngine
from ..experiments.waist01.core import canonical
from ..geometry.anthropometry.adaptive_waist import select_adaptive
from ..geometry.mpii_mhr_fit01.metrics import mesh

STATES = ("source", "fitted", "canonical")


def b1(vertices, unit):
    """B1 alone converts Y-up to float32 Z-up and subtracts minimum Z."""
    if unit not in ("cm", "m"):
        raise ValueError("B1 units")
    v = canonical(np.asarray(vertices, float) * (0.01 if unit == "cm" else 1))
    if not np.isfinite(v).all() or not v[:, 2].max() > 0:
        raise ValueError("B1 span")
    return v, 0.61 * float(v[:, 2].max())


def levels(a, c, stable=False):
    if not (math.isfinite(a) and math.isfinite(c) and 0 < c - a <= 0.795):
        raise ValueError("invalid profile span")
    units = (c - a) / 0.005
    if stable and math.isclose(units, round(units), abs_tol=1e-10, rel_tol=0):
        units = round(units)
    count = math.ceil(units)
    if count < 2:
        raise ValueError("too few levels")
    if stable:
        # Define the midpoint in index space, independently of the physical origin.
        z = [i / count for i in range((count + 1) // 2)] + [0.5]
        world = [a + t * (c - a) for t in z]
    else:
        m = (a + c) / 2
        world = [
            float(y)
            for y in np.linspace(a, c, count + 1)
            if (y - a) / (c - a) <= 0.5 + 1e-12 and abs(y - m) > 1e-12
        ] + [m]
        z = [(y - a) / (c - a) for y in world]
    if not all(x < y for x, y in zip(world, world[1:])):
        raise ValueError("collapsed levels")
    return world, z


def historical(profile):
    for r in profile:
        val = r.get("raw_contour_cm")
        if val is not None and (not math.isfinite(val) or val <= 0):
            raise ValueError("contour")
    return select_adaptive(profile, 0.5, 0.01)


def patch(profile, state, proved):
    """An endpoint-only replay. Never repair an omitted, non-monotone or arbitrary profile."""
    q = deepcopy(profile)
    if not proved or state not in ("source", "fitted"):
        return q, False
    try:
        x = np.asarray([r["normalized_height"] for r in profile], np.float64)
    except (KeyError, ValueError, TypeError):
        return q, False
    if (
        x.ndim != 1
        or len(x) < 3
        or x[0] != 0
        or not np.isfinite(x).all()
        or not (np.diff(x) > 0).all()
    ):
        return q, False
    if not 0 < 0.5 - x[-1] <= 4 * (0.5 - np.nextafter(0.5, 0.0)):
        return q, False
    if historical(profile).get("reason") != "INVALID_PROFILE_COORDINATES":
        return q, False
    q[-1]["normalized_height"] = 0.5
    return q, True


def choose(profile, state, a, c, interval, version):
    """F1 corrects the source, F2 the fitted body, F3 both. Canonical F sites are unchanged."""
    if state not in STATES or version not in ("F0", "F1", "F2", "F3", "prospective"):
        raise ValueError("unsupported policy")
    stable = version == "prospective"
    y, x = levels(a, c, stable)
    proof = (
        list(interval) == [a, y[-1]]
        and [p["world_y_m"] for p in profile] == y
        and [p["normalized_height"] for p in profile] == x
    )
    if stable and not proof:
        raise ValueError("prospective levels required")
    apply = (state == "source" and version in ("F1", "F3")) or (
        state == "fitted" and version in ("F2", "F3")
    )
    q, updated = patch(profile, state, apply and proof)
    sel = historical(q)
    t = sel.get("selected_normalized_height")
    fallback = sel["quality_state"] != "PROXY_VALID" if state == "canonical" else t is None
    target = a + (0.005 if fallback else t * (c - a))
    if fallback and not a < target < a + 0.5 * (c - a):
        raise ValueError("fallback outside search interval")
    return dict(
        version=version,
        state=state,
        grid_verified=proof,
        patched=updated,
        selection=sel,
        fallback=fallback,
        candidate_available=t is not None,
        candidate_ambiguous=sel["quality_state"] == "SITE_AMBIGUOUS",
        y_m=target,
        distinct=abs(target - (a + 0.005)) > 1e-8,
    )


def reader(vertices, faces, torso, seed, *, source=False):
    """Indexed section, rejecting any ring with a supporting face outside the mask."""
    v, f = mesh(vertices, faces)
    mask = np.asarray(torso)
    if mask.dtype != np.dtype("bool") or mask.shape != (len(f),) or not mask.any():
        raise ValueError("torso mask")
    s = np.asarray(seed, float)
    if s.shape != (3,) or not np.isfinite(s).all():
        raise ValueError("internal seed")
    engine = (SurfaceCycleSections if source else IndexedSections)(v, f)

    def read(y):
        if not math.isfinite(y):
            raise ValueError("nonfinite plane")
        p = [s[0], y, s[2]]
        normal = [0, 1, 0]
        result = IndexedSections.section(engine, p, normal, p, mask)
        if not source or result["geometry_quality"] == "VALID":
            return result
        if result["reason"] == "INDEXED_TARGET_RING_INCLUDES_EXCLUDED_REGION":
            return result
        for cls in (SourceSeamSections, SurfaceCycleSections):
            result = cls.section(engine, p, normal, p, mask)
            if result["geometry_quality"] == "VALID":
                try:
                    result["support"] = certify_source_segments(
                        engine, result["raw_points_m"], p, normal, mask
                    )
                except ValueError:
                    return unavailable("SEGMENT_SUPPORT_FAILURE")
                break
        return result

    return read


def evaluate(vertices, faces, torso, seed, a, c, state, version, fixed_y=None,
             *, recover_source=False):
    """Search unmasked source/fitted rings, then score under the final mask."""
    if recover_source and state != "source":
        raise ValueError("source-only diagnostic")
    read = reader(vertices, faces, torso, seed, source=state == "source")
    if state == "canonical" and version != "prospective":
        raise ValueError(
            "use approved_t90.measure_approved_sites for historical canonical profiles"
        )
    ys, xs = levels(a, c, version == "prospective")
    profile = []
    recovered = 0
    search = RingEngine(vertices, faces, np.asarray(seed)[[0, 2]], reject_contact=False)
    for y, x in zip(ys, xs, strict=True):
        r = read(y) if state == "canonical" else search.section(y)
        if recover_source and r["geometry_quality"] != "VALID":
            r = read(y)
            recovered += int(r["geometry_quality"] == "VALID")
        profile.append(
            dict(
                world_y_m=y,
                normalized_height=x,
                raw_contour_cm=r.get("raw_contour_cm"),
                quality_state="PROXY_VALID"
                if r["geometry_quality"] == "VALID"
                else "CONTOUR_INVALID",
            )
        )
    out = choose(profile, state, a, c, [a, ys[-1]], version)
    b, height = b1(vertices, "m")
    floor = float(np.min(np.asarray(vertices)[:, 1]))
    sites = dict(
        B1_plane=floor + height,
        B2=floor + 0.63 * float(b[:, 2].max()),
        B3=a,
        offset=a + 0.005,
        P=out["y_m"],
    )
    if fixed_y is not None:
        sites["fixed"] = fixed_y
    sections = {k: read(y) for k, y in sites.items()}
    out.update(
        sites_m=sites,
        recovered_candidates=recovered,
        source_recovery=recover_source,
        sections=sections,
        operational_valid=sections["P"]["geometry_quality"] == "VALID",
        strict_direct=not out["fallback"]
        and not out["candidate_ambiguous"]
        and sections["P"]["geometry_quality"] == "VALID",
    )
    return out
