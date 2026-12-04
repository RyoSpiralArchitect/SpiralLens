"""Sealed direction forecast. Input: one anonymous nominal readout and a command.

The selected coefficient and discriminant are already in the output coordinates
of the kernel's branch. Neither ground truth nor a sample identifier is needed.
"""

import math


TIE = 1e-20  # Same absolute power-change margin as the injected-angle predictor.
RESOLVED = ("one_not_excluded", "two_required_in_family")
INELIGIBLE = (
    "withheld",
    "unavailable",
    "common_mode_unidentified",
    "observation_model_mismatch",
    "zero_not_excluded",
    "curvature_unresolved",
    "out_of_family",
    "witness_transfer_mismatch",
    "site_transfer_mismatch",
)
BRANCH = {"holomorphic": "A", "antiholomorphic": "B"}
FIELDS = frozenset(
    (
        "status",
        "orientation",
        "active_a",
        "discriminant",
        "active_a_radius",
        "discriminant_radius",
    )
)


def _number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("expected finite JSON number")
    return float(value) or 0.0


def _pair(value):
    if value is None:
        return None
    if type(value) is not list or len(value) != 2:
        raise ValueError("expected [real, imaginary] or null")
    return [_number(v) for v in value]


def _radius(value):
    if value is None:
        return None
    r = _number(value)
    if r < 0:
        raise ValueError("expected nonnegative radius")
    return r


def extract_readout(raw_readout_or_None):
    """Copy only the declared measured fields; a withheld readout stays null."""
    raw = raw_readout_or_None
    if raw is not None and type(raw) is not dict:
        raise ValueError("expected kernel readout or null")
    status = "withheld" if raw is None else raw.get("status")
    result = dict.fromkeys(sorted(FIELDS))
    result["status"] = status if status in RESOLVED + INELIGIBLE else "unavailable"
    if result["status"] not in RESOLVED:
        return result
    orientation = raw.get("orientation")
    if orientation not in BRANCH:
        return result
    radii = raw.get("curvature_radii")
    if radii is not None and type(radii) is not dict:
        raise ValueError("expected branch radii or null")
    result.update(
        orientation=orientation,
        active_a=_pair(raw.get("active_a")),
        discriminant=_pair(raw.get("discriminant")),
        active_a_radius=_radius(
            None if radii is None else radii.get(BRANCH[orientation])
        ),
        discriminant_radius=_radius(raw.get("discriminant_radius")),
    )
    return result


def predict(pilot, b):
    """Classify a signed power change, retaining point/interval calls separately."""
    if type(pilot) is not dict or set(pilot) != FIELDS:
        raise ValueError("predict accepts only the exact measured pilot allowlist")
    if type(b) not in (complex, float, int):
        raise ValueError("expected finite command vector")
    b = complex(b)
    if not (math.isfinite(b.real) and math.isfinite(b.imag)):
        raise ValueError("expected finite command vector")
    result = dict(
        robust="abstain",
        point="abstain",
        reason=None,
        q=None,
        r_q=None,
        s=None,
        r_s=None,
        lo=None,
        hi=None,
    )
    status = pilot["status"]
    if status not in RESOLVED:
        if status not in INELIGIBLE:
            raise ValueError("unregistered pilot status")
        return {**result, "reason": status}
    if pilot["orientation"] not in BRANCH:
        return {**result, "reason": "orientation-unavailable"}
    av, dv = _pair(pilot["active_a"]), _pair(pilot["discriminant"])
    ra, rd = _radius(pilot["active_a_radius"]), _radius(pilot["discriminant_radius"])
    if any(v is None for v in (av, dv, ra, rd)):
        return {**result, "reason": "coefficient-or-radius-unavailable"}
    a, d = complex(*av), complex(*dv)
    q = a * d  # Do NOT conjugate either fitted quantity on the reverse branch.
    s = abs(b) * abs(b) + 2 * (q.conjugate() * b).real
    rq = abs(a) * rd + abs(d) * ra + ra * rd
    rs = 2 * abs(b) * rq
    lo, hi = s - rs, s + rs
    if not all(math.isfinite(v) for v in (q.real, q.imag, rq, s, rs, lo, hi)):
        raise ValueError("nonfinite pilot propagation")
    point = "gain" if s > TIE else "loss" if s < -TIE else "abstain"
    robust = "gain" if lo > TIE else "loss" if hi < -TIE else "abstain"
    return dict(
        robust=robust,
        point=point,
        reason=(
            "interval-overlaps-zero-margin" if robust == "abstain" else "sign-separated"
        ),
        q=[q.real or 0.0, q.imag or 0.0],
        r_q=rq,
        s=s or 0.0,
        r_s=rs,
        lo=lo or 0.0,
        hi=hi or 0.0,
    )
