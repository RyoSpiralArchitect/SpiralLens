# Precision calibration on fresh synthetic raw-probe cohorts

Registered after PR #123 revision 4d529e0 and before drawing cohorts.
This paired panel measures how changing the F4 error radius affects separation
width and sensitivity, and whether a subject-off acquisition detects a common
calibration offset at the locations used to infer centers.

## Fixed inputs

Use cohorts 14100–14163, geometry from the center-resolution generator,
strength 0.10, the fixed xy frame and 128 probes per point. For each cohort
draw iid standard normal arrays via SeedSequence([20261203, cohort, role]).
Role IDs 0–4 denote reference (5 points), witness (5), external diagonal
blank (4), subject-on (25) and subject-off (25). Reuse each role's draw
within a cohort across policies, noise strengths, modes and fixtures. All
five roles use the same known raw component standard deviation, in order
0, 1e-5, 2e-5, 4e-5, 6e-5, 8e-5, 1e-4 and 1e-3.
Fixtures are double, pair-d080, pair-d120, pair-d160, reverse-d160, zero,
dipole and cubic. Subject-on observations always contain the nominal
background. Both readers use each measured probe array.

Three modes expose different transfer assumptions. In nominal mode all
backgrounds match. In calibration-offset mode the reference, witness and
external blank have the parent's 5e-4 displacement at pi/7; the subject-off
channel observes the nominal background at all 25 subject coordinates.
In off-follows-offset mode the subject-off channel also shares the shift.
An independent noise realization models a separate acquisition. Transfer
of its underlying background to the subject-on condition is an assumption.

## Two radius policies and two background checks

Give each of five roles delta=0.01/5. The baseline uses the parent's
Gaussian moment bounds at that allocation. The alternative keeps the F2
bound. For F4, write w for the centered noiseless complex planar probes and
e for their raw complex noise. The moment difference is the mean of w*e
plus half the mean of (e−mean(e))². At fixed w, the linear term has an
isotropic Gaussian law with component SD σ RMS(w)/sqrt(P). On the
centered-noise RMS event with radius s, RMS(w) ≤ observed centered RMS+s.
Use this observable upper bound in the Rayleigh quantile and add s²/2.
F2 uses tail delta/(2N); use delta/(4N) each for the linear term and
centered scatter in the alternative. Retain 1e-12 numerical allowance.
The 99% lower bound applies to the noise event in one specified cohort,
fixture, mode and policy. Comparisons across fixtures use their own clean
probe directions. Both policies are fixed before evaluation.

Read each policy first with only the external diagonal check, then with both
external and subject-off checks. The latter compares all 25 subject-off
measurements to the same affine witness, at limits given by each predicted
affine radius plus its observation bound and a 1e-12 numerical allowance.
A failed check withholds all root ranges. Eligible records use the parent's
conditional quadratic inference unchanged. No fitted parameter uses outcomes.

## Primary contrasts and accounting

- Nominal F4: distance 0.08 at σ=1e-5 and 0.16 at σ=1e-4. Report paired
  two-required transitions, median interval widths on jointly available
  cohorts and both availability denominators. F2 serves as an identity check.
- At σ=1e-5 compare external-only with both checks under calibration-offset
  and off-follows-offset. Report rejections, available single readouts and
  false splits among those available. Include clean rejections, midpoint
  and separation misses, zero and unsupported-family outcomes.
- Score the actual noisy-versus-clean moment errors on every acquired role.
  Count an error-budget miss even when the subsequent check withholds a range.
  Report joint role coverage by cohort for each fixed condition/policy.
- Preserve 64 × 8 noise levels × 3 modes × 8 fixtures × 2 hypotheses ×
  2 radius policies × 2 gate policies = 98,304 paired rows. Gates operate on
  shared backgrounds and are counted once per cohort, mode, sigma, hypothesis
  and policy. Independent cohort count is 64. Persist each completed cohort
  in a fresh directory with source hashes and deterministic replay.

This is a Level-0 synthetic instrument experiment. Known iid Gaussian errors,
a fixed clean probe design and a subject-off background are explicit assumptions.
