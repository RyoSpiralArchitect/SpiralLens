"""Conditional support of the fitted quadratic along a known laboratory command.

The only uncertainty sets here are the reader's existing complex coefficient
disks; their independent variation is an outer relaxation, not independence
of their errors. The input contract contains neither geometry nor sample IDs.
"""

import cmath
import math

from p4_blind_forecast import predict as prior


N_GRID = 512
Q_NUM = 1e-12  # Unit-scale float64 engineering allowance, in Q units.
TIE = prior.TIE
FIELDS = frozenset(
    ("status", "orientation", "active_a", "active_L", "c", "ra", "rL", "rc")
)
_CIRCLE = tuple(cmath.exp(2j * math.pi * j / N_GRID) for j in range(N_GRID))


def _first(raw, key):
    arr = raw.get(key)
    if arr is None:
        return None
    if type(arr) is not list or len(arr) != 6:
        raise ValueError(f"expected six entries in {key}")
    return arr[0]


def extract(raw):
    """Copy the active branch, constant and existing radius of each disk."""
    if raw is not None and type(raw) is not dict:
        raise ValueError("expected kernel readout or null")
    status = "withheld" if raw is None else raw.get("status")
    result = dict.fromkeys(sorted(FIELDS))
    result["status"] = (
        status if status in prior.RESOLVED + prior.INELIGIBLE else "unavailable"
    )
    if result["status"] not in prior.RESOLVED:
        return result
    branch = raw.get("orientation")
    if branch not in prior.BRANCH:
        return result
    radii = raw.get("curvature_radii")
    if radii is not None and type(radii) is not dict:
        raise ValueError("expected branch radii or null")
    result.update(
        orientation=branch,
        active_a=prior._pair(raw.get("active_a")),
        active_L=prior._pair(raw.get("active_L")),
        c=prior._pair(_first(raw, "polynomial_coefficients")),
        ra=prior._radius(None if radii is None else radii.get(prior.BRANCH[branch])),
        # The inherited kernel computes the same rL=(r_bx+r_by)/2 for either sign.
        rL=prior._radius(raw.get("inactive_linear_radius")),
        rc=prior._radius(_first(raw, "coefficient_radii")),
    )
    return result


def _support(a, linear, c, ra, rl, rc, unit):
    """Bracket Re(conj(unit)*Q) using boundary suprema and a grid error bound."""
    rho = abs(a)
    den = (rho - ra) * (rho + ra)
    if not 0 < den < math.inf:
        raise ValueError("unrepresentable reciprocal coefficient disk")
    # 1/(a + disk(ra)) is exactly disk(z0,rz) when the a disk excludes 0.
    z0, rz = a.conjugate() / den, ra / den
    g = unit.conjugate() * z0 / 4
    c_proj = (unit.conjugate() * c).real
    # h(+unit) and h(-unit) attain maxima on the linear disk boundary:
    # a harmonic real quadratic plus a nonnegative multiple of |linear|²
    # is subharmonic. Scan the two support directions in one pass.
    pad = math.pi / N_GRID * rl * (abs(linear) + rl) * (abs(z0) + rz) / 2
    lo, hi = math.inf, -math.inf
    for w in _CIRCLE:
        z = linear + rl * w
        center = (g * z * z).real - c_proj
        delta = (rz / 4) * abs(z) * abs(z) + rc
        if not (math.isfinite(center) and math.isfinite(delta)):
            raise ValueError("nonfinite grid support")
        lo = min(lo, center - delta)
        hi = max(hi, center + delta)
    # Every circle point is within pi/N_GRID in angle of a node; pad is
    # that distance times an upper bound on the support's angular derivative.
    return lo - pad - Q_NUM, hi + pad + Q_NUM, pad


def projected(pilot, b):
    """Predict sign of |b|²+2 Re(conj(b)*Q) for the registered signed command."""
    if type(pilot) is not dict or set(pilot) != FIELDS:
        raise ValueError("projected accepts only the exact measured pilot allowlist")
    if type(b) not in (complex, float, int):
        raise ValueError("expected finite command")
    b = complex(b)
    mag = abs(b)
    if not math.isfinite(mag):
        raise ValueError("expected finite command")
    result = dict(
        robust="abstain",
        point="abstain",
        reason=None,
        q=None,
        s=None,
        lo=None,
        hi=None,
        projection_lo=None,
        projection_hi=None,
        grid_pad=None,
    )
    status = pilot["status"]
    if status not in prior.RESOLVED:
        if status not in prior.INELIGIBLE:
            raise ValueError("unregistered pilot status")
        return {**result, "reason": status}
    if pilot["orientation"] not in prior.BRANCH:
        return {**result, "reason": "orientation-unavailable"}
    av, lv, cv = (prior._pair(pilot[k]) for k in ("active_a", "active_L", "c"))
    ra, rl, rc = (prior._radius(pilot[k]) for k in ("ra", "rL", "rc"))
    if any(v is None for v in (av, lv, cv, ra, rl, rc)):
        return {**result, "reason": "coefficient-or-radius-unavailable"}
    a, linear, c = complex(*av), complex(*lv), complex(*cv)
    if abs(a) <= ra:
        return {**result, "reason": "denominator-not-separated"}
    if mag == 0:
        return {**result, "reason": "zero-command", "s": 0.0, "lo": 0.0, "hi": 0.0}
    unit = b / mag
    # Already expressed in *output* coordinates, also for the reverse branch.
    q = linear * linear / a / 4 - c
    qlo, qhi, pad = _support(a, linear, c, ra, rl, rc, unit)
    s = mag * mag + 2 * (b.conjugate() * q).real
    lo, hi = mag * mag + 2 * mag * qlo, mag * mag + 2 * mag * qhi
    if not all(math.isfinite(v) for v in (q.real, q.imag, s, qlo, qhi, pad, lo, hi)):
        raise ValueError("nonfinite projected bound")
    if not lo <= s <= hi:
        raise ValueError("point outside projected bound")
    point = "gain" if s > TIE else "loss" if s < -TIE else "abstain"
    robust = "gain" if lo > TIE else "loss" if hi < -TIE else "abstain"
    result.update(
        robust=robust,
        point=point,
        reason="interval-overlaps-zero-margin"
        if robust == "abstain"
        else "sign-separated",
        q=[q.real or 0.0, q.imag or 0.0],
        s=s or 0.0,
        lo=lo or 0.0,
        hi=hi or 0.0,
        projection_lo=qlo or 0.0,
        projection_hi=qhi or 0.0,
        grid_pad=pad,
    )
    return result
