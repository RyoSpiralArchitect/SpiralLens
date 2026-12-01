# Raw-probe uncertainty and held-out witness transfer

Registered on 2026-12-02 for a synthetic CPU panel. The parent reader is
4de748bf53c42f503c2e17d9b20c4fcd619ae749. Freeze these choices before
generating panel data. The measured quantities are the projected mean (F2)
and the traceless part of the centered projected covariance (F4).

## Acquisitions

Use 32 prospective geometry/noise cohort IDs 12000 through 12031, alpha 0.10,
P128 exact-cube synthetic probes and the fixed xy frame. For each cohort,
generate independent standard normal arrays with NumPy SeedSequence
[20261202, cohort, role] with roles 0 reference, 1 witness, 2 transfer and
3 evaluation. Reuse each array across noise levels, fixtures and stress
comparisons as paired observations. The independent sampling unit is one
cohort. Gaussian per-component standard deviations are 0, 1e-9, 1e-7,
1e-5, 1e-4 and 1e-3. Declare sigma from the generator before acquisition.

Fit reference and witness independently on the h=1 five-point cross. Collect
a background-only acquisition at the four diagonal positions (±0.75,±0.75).
Evaluate the nine fit and sixteen held-out points of the parent reader.
All roles receive additive noise on the raw 3-vector probes before the CPU
moment adapter. Use double, pair-d080, pair-d160, reverse-d160, zero, dipole
and cubic fixtures. Always record F2 and F4 and every outcome.

## Noise and transfer contracts

Write z for the observed centered xy projection represented as a complex
number and e for its centered projected error. F4 is mean(z²)/2. Subtraction
of the clean expression bounds its error by RMS(z) s + s²/2 when RMS(e) ≤ s.
F2 is bounded by the norm of the projected mean error. Given a hard bound b
on the raw 3-vector RMS error per point, both error terms used in the bounds
(mean norm and centered RMS) are at most b.

Under known iid isotropic zero-mean Gaussian probe errors, give each of the
four acquisitions delta=0.01/4. For N points divide this tail allocation by
2N. The mean norm radius is sigma times sqrt(chi-square upper quantile with
2 degrees of freedom / P). For centered RMS use 2(P−1) degrees of freedom.
Use observed spread for F4 and a 1e-12 engineering allowance for floating
point arithmetic. The 0.99 joint noise event applies to one specified
cohort/condition, conditional on the noise model. Further empirical counts
use paired cohort denominators. Physical bias and witness transfer require
their own assumptions.

Evaluate nominal, witness-offset and shared-offset conditions. The offset
is a fixed field displacement of 5e-4 at angle pi/7, inserted into the
synthetic background before constructing raw probes. In witness-offset it
affects only the witness. In shared-offset it affects reference, witness and
diagonal background acquisitions while the subject's background is nominal.
These are deliberately violated transfer assumptions. All subject fixtures
use the same evaluation observations across these three modes.

Test the fitted witness on each diagonal using its predicted affine value
and |[1,x,y]| times witness row radii plus the diagonal moment radius and
1e-12. Rejecting transfer withholds center/separation ranges. Passing this
finite-point check allows conditional inference using the parent's triangle
budget. Keep truth, ideal reference and clean moment errors on the scoring
side after the decision. The shared-shift control measures a blind spot in
the assumption linking the background calibration to the actual subject.

## Outputs

32 × 6 × 3 × 7 × 2 = 8,064 paired readouts. In each condition report
transfer gates once per cohort and hypothesis, interval availability, center
and separation coverage, false split on a single center, two-required on
pairs, zero compatibility, and unsupported fixtures. Retain statuses,
readout seals, observation hashes, realized moment errors, bound sizes
and source bindings for deterministic replay. Preserve incomplete attempts
under distinct output names. Compare realized error with predicted radius
to assess conservatism. Freeze all thresholds across the 32 cohorts.

This panel assesses synthetic Gaussian acquisition and known bounded
perturbations in unit tests. Real-model transfer, physical witness validity
and the Pythia scientific gates retain their prior evidence requirements.
