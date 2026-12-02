# Where is a two-center decision still trustworthy under off-to-on drift?

Register after precision panel `99cb187`, before acquiring any new campaign
cohort. This is a prospective synthetic Level-0 instrument measurement. The
previous panel identified a transition at distance 0.16; it is not a holdout
for this study. Use new cohort IDs 15100–15163 inclusive, with independent
geometry/noise across the 64 cohorts and common random numbers within each.

## Design

- Fixed sharp F4 reader from the precision panel, strength 0.10, fixed xy
  frame, 128 probes/point. Keep its reference fit, witness, four diagonal
  blanks, 25 subject-on and 25 subject-off sites, known iid Gaussian noise
  model, and five-role tail allocations. Do not change any inference limit.
- Draw each role's standard noise using SeedSequence([20261204, cohort, role])
  and the predecessor's role IDs 0–4. Use the same draws across all conditions
  within a cohort. Test σ = 40, 45, 50, 55, 60, 65, 70, 75, 80 × 1e-6.
- Subject-on always uses the nominal background. Displace the *coordinates*
  of reference, witness and external blanks together by A, in the fixed
  direction π/7, with |A| = (a/32) × 5e-4, a = 0, 1, 2, 4, 8, 16, 32.
  Displace the off acquisition by (f/4)A for f = 0, 1, 2, 3, 4. Thus the
  off-to-on displacement is (f/4)A, and the mismatch visible to the site
  check is (1−f/4)A. The check compares measured moments, not coordinates.
  Keep only f=0 when A=0: all fractions then describe the same acquisition.
- At every physical setting use all four paired fixtures: injected single
  (double root), forward distance-0.16 pair, reversed distance-0.16 pair,
  and zero. Use the existing geometry and raw fixture generators unchanged.
  Sole variable under a within-(σ,a) change in f is the off acquisition.
  It can veto the external-only result; it cannot change the inferred range
  for an admitted fixture. Retain both outcomes in the same record.
- Fixed total: 9 × (1 + 6 × 5) = 279 settings; 4 fixtures and 64 cohorts
  yield 71,424 records. The four fixtures share a gate. The independent unit
  is the cohort, not a record, a noise level or an offset step.

## Readouts fixed before acquisition

Primary: for each setting count how many of **all 64** cohorts pass both
checks, require two centers for the forward pair, retain one for the single
and zero for the zero control, and cover both injected midpoint and separation
in the single and forward pair's reported ranges. Compute the same joint
count for the reversed pair separately. These are same-cohort conjunctions;
do not take the minimum or product of marginal rates.

Show the aligned noise curve first. At the prior transition σ=6e-5 report
the fully following off-channel amplitude slice and compare f=0, 1/2 and 1
at the full calibration displacement. Keep the entire 279-cell grid for
inspection, including intermediate or nonmonotonic results. Do not interpolate
a safe cutoff or pick a threshold from this campaign.

For every setting report gate admissions/vetoes (once per cohort), external
and combined fixture decisions, apparent forward/reverse detections, single
false splits, zero-compatible counts and conditional center/separation misses
with scored denominators. A veto is neither a successful negative nor a
false split. No conditional rate is estimable when no cohort is admitted.
Check that all five raw role errors fit their sharp F4 budgets against their
own synthetic clean acquisition, including on veto. This event cannot verify
transfer to the subject. No tuning, retries for a preferred result, model
acquisition, gate relaxation, or new scientific authority.

Seal source, conditions and software versions; write each cohort exclusively
in a fresh directory, compare the whole result on deterministic replay, and
audit the paired counts from the persisted blocks.
