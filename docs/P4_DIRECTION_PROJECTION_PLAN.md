# Does forecasting only along the commanded displacement resolve losses?

Registered 2026-12-04 JST after the [first blind pilot](P4_BLIND_DIRECTION_RESULTS.md)
at `f483b59`. Its 45/96 gains and 0/37 losses motivate the question, not
the new denominators. Do not use old or new outcomes to select the envelope,
grid density, thresholds or cohorts. Only the forecast interval changes.

## Same experiment, two forecasts per subject and sign

Use exactly 256 new synthetic geometry IDs 18100–18355. The inherited
generator, seed namespace 20261206, stage 0/1 split and all five role
streams are unchanged; fresh IDs create fresh streams. Four fixtures per
ID (double, forward pair at .16, conjugate pair at .16, zero); same sharp
F4, P128, sigma 60e-6, strength .10. Nominal pilot only. Independent
evaluation: nominal, +b, -b on common role draws within cohort, with
b = 125e-6 exp(i*pi/7); all four backgrounds track the displacement, not
the on-channel. The same admission, separation, single and zero readers,
coverage rules and all thresholds from the [parent](P4_BLIND_DIRECTION_PLAN.md)
apply. The unit is a cohort, not a fixture, sign, or method.

Commit the registration and freeze source before drawing these IDs. Run
one nominal pilot inference per subject, project the same measured readout
to both allowlists, predict without IDs, command-dependent tuning, geometry
or truth. Seal **4,096** forecasts (256 × 4 × 2 signs × 2 methods) together
and commit the seal before any registered evaluation acquisition. A separate
process must verify that seal and the same sources/environment; obtain the
shared 3,072 evaluation rows only once. No alternative bound if this fails.
Development checks use unrelated IDs; a byte-exact replay is not a new sample.

## Locked algorithms

**Current comparator:** call the frozen blind predictor verbatim; its disk
for Q=aD uses rQ=|a|rD+|D|ra+ra*rD. **Directional alternative:** on the
same resolved branch use Q=L²/(4a)-c in the measured coefficient frame.
No extra conjugation for the reverse branch. Use the already measured
active a and L, fitted constant c, the selected curvature radius ra, the
inherited linear radius rL=(r_bx+r_by)/2 and coefficient radius rc.
No clean probes, estimated covariance, smaller confidence level or data-fitted
radius. The marginal disks may be dependent; the product of all admissible
disks is an outer set, not an assertion of statistical independence.

For a nonzero command let u=b/|b|. The reciprocal of the a disk (excluding
zero) is the disk with center z0=conj(a)/(|a|²-ra²) and radius
rz=ra/(|a|²-ra²). For X anywhere in the disk centered at L of radius rL,
the upper support for Re(conj(u)Q) at fixed X is

    f_u(X) = Re(conj(u)(z0*X²/4-c)) + rz*|X|²/4 + rc.

The maximum lies on the boundary: the real quadratic term is harmonic and
the nonnegative |X|² term is subharmonic. For rL=0 just evaluate at L.
Evaluate 512 equally spaced phases at X=L+rL exp(it). Bound the unsampled
maximum by adding (pi/512) rL (|L|+rL)(|z0|+rz)/2 (angular Lipschitz
allowance), plus the inherited 1e-12 numerical allowance in Q units.
Call the resulting upper value H(u). Use [-H(-u), H(u)], then multiply
by 2|b| and add |b|². Do not intersect with the old disk, fit margins,
or drop an error term. Record both endpoints, nominal point, call and reason.
As before, gain requires lower >1e-20, loss requires upper <−1e-20.
Otherwise abstain, including a withheld/unresolved pilot or an inadmissible
denominator. These are conditional outer bounds on the geometric sign;
they do not bound the whole control-qualified decision.

## Count losses, mistakes, and unchanged cases separately

Primary contrast remains forward nominal → +b, joint outcome per cohort:
both gates, pair requires two, double retains one, zero retains zero and
pair/double midpoint and separation cover truth. Gain, loss, both, neither;
no exclusions for a veto, a role-bound miss or a forecast abstention.

1. For each method retain the absolute parent verdict: unevaluable if
   fewer than 12 actual gains **or** 12 actual losses, else supported only
   if the method predicts strictly more than half of **each** correctly.
2. Paired comparative endpoint: same minimum event counts. Favorable only
   if projected correctly called losses strictly increase **and** total
   wrong-direction calls on actual gains and losses do not increase over
   the current method. Tabulate newly correct, lost correct, newly wrong
   and no longer wrong by event, not just the net. State separately whether
   even one true loss was called. Neither improvement nor one correct call
   substitutes for the absolute criterion.
3. Cross actual events with both sealed call labels, including abstentions.
   Both/neither cases are not sign errors. Keep reverse, -b, pair-only,
   point-only and known-angle comparisons secondary. Report zero reasons and
   all six coefficient-margin patterns, single false splits, admission and
   role/center/separation misses. An all-abstain or null result is final.

One conditional synthetic Level-0 slice, not a population confidence
claim, recovery of unknown real background, or evidence about a model's
phase, holonomy, winding or core. D7/D8 and Pythia gates remain unchanged.
