# Does a lost zero at 36 still separate first-split risks at 48 with fresh noise?

Registered 2026-12-26 JST after the [persistence crossover](P4_ZERO_PERSISTENCE_RESULTS.md)
at `826e18b`. In a **post-outcome** recount of its +b paths, 197/679
with a failed blank versus 1/1,185 with a retained blank first split the
known single at 48. All those measurements reused noise across radii.
Those exploratory paths motivate this comparison only; none enters it.

## Common history, two continuations

Use 4,096 fresh independent synthetic cohorts 24100–28195 inclusive.
One direction per cohort (slot 0 of [the parent](P4_ZERO_PERSISTENCE_PLAN.md)).
Neither command signs, fixtures, radii nor arms multiply this sample size.
All radii below are in units of 10⁻⁶. No stopping, true-angle inputs to a
predictor, exclusions for noisy observations, extra reads or threshold tuning.

1. Keep the sharp F4 P128 panel, raw sigma 60e-6, strength .10, pair
   separation .16, four fixtures, nominal and ±125e-6 exp(i*pi/7), the
   existing witness and site gates, observation budgets and reader.
   Move all four background channels by the same nuisance plus command;
   keep the subject nominal. Use the same geometry and nuisance direction
   throughout the path. Preserve both signs separately; **+b is primary**.
2. At 0,3,6,9,12,18,24,36 use the inherited evaluation streams
   SeedSequence([20261206,c,1,i]) continuously, i=0..4 for reference,
   witness, diagonal, on, off. For each sign separately an eligible path
   must have retained the known single (double root, one_not_excluded)
   at every signed measurement through 36. Record any earlier split or
   unavailable single explicitly; a later return to one cannot re-enter.
   The predictor is the **measured signed zero status at 36**. After
   admission classify zero_not_excluded as retained, an observed rejection
   as failed, a veto or absent budget as unavailable. Do not use results
   at 48 to define either group.
3. Separately record the parent independent nominal blank forecast at 36
   (stage 2, nominal status, constant and radius only, original signed rule).
   This is a secondary predictor, not the observed zero and not a switch
   forecast. No change to the both4 sign rule or its adoption status.
4. Seal prefix observations, including both groups, pilot labels, noise
   hashes by role and the fixed displacement direction **before** either
   48 measurement. Commit plan, freeze source, acquire prefix, commit it,
   verify the remote tree; then require that seal and identical inputs in a
   separate endpoint process. Do not request a 48 observation in the prefix.
   Development tests use unrelated IDs. Exact replay may verify bytes only.
5. Acquire **every** path at 48 in both arms. Shared = carry the exact
   stage-1 arrays. Fresh = independent raw arrays for all five roles using
   default_rng(SeedSequence([20261226,c,3,0,i])).normal with unchanged
   shapes (5/5/4/25/25,128,3). Within either arm reuse that noise across
   fixtures and commands. Do not redraw the background direction, geometry,
   command or the prior risk set. Compare fresh versus shared on identical
   IDs even if one arm abstains or the zero at 48 fails.
6. Archive the signed control and single decisions and reasons needed for
   prefix membership, with full-cell hashes for replay. Keep all endpoint
   rows and their diagnostics. Retain all vetoes, false splits, missed
   budgets, unavailable states and interval misses. The zero at 48 is
   **not** an exclusion for the primary.

## Registered test of persistence

A first split is a two_required_in_family single at 48 on the risk set.
A single with no determinate one/two answer is unknown, not a negative.
For each measured 36 group and arm report n, first splits, non-splits,
unavailable, and the paired 3×3 table. Also report the separate nominal
pilot warning counts, false warnings and misses. Record total and half-panel
counts (by cohort order) and the paired change in the risk difference.

For +b, construct simultaneous conservative lower bounds for the shared
and fresh risk gaps using exact one-sided Clopper–Pearson bounds:
L(failed) − U(retained) with tail .05/4 for each of the four component
bounds. Per group report two-sided 95% exact intervals for context. Require
at least 200 members in each group and no missing prefix single, at-risk
36 zero or at-risk endpoint single, else unevaluable. Report persistence
only when **both** gap lower bounds are positive. Distinguish failure to
reproduce the shared gap from lack of support after renewal. This tests
a remaining positive difference, not equivalence or preservation of its
size. Negative command and half-panels are diagnostics, not rescues.

## Provisional reliability envelope, separate from persistence

These are development targets for this one synthetic stress, not public
acceptance thresholds, inherited guarantees, or a change to a reader.
Use the **fresh arm**, both signs required. Declare 12 one-sided exact
bounds together (.05/12 per bound, Bonferroni; show ordinary one-sided
95% limits as well). No independence of tests is assumed. For each sign:

1. **Prior only:** upper bound on false splits among at-risk paths with
   measured zero retained at 36 ≤1%. Test this separately; even if favorable
   it cannot remove the endpoint check.
2. **With live zero:** take those same prior-retained paths and require
   measured zero retained at signed 48 with both transfer gates. This screen
   does **not** use the single, pair decision, coverage, or truth at 48.
   Require all five targets together:
   - lower bound on fraction kept among *all* at-risk paths ≥50%;
   - upper bound on false splits among kept ≤1%;
   - upper bound on any missing or missed midpoint or separation among
     the single and both pairs within a kept path ≤1% (one event per path);
   - lower bound on each orientation's two-required fraction among all
     kept paths ≥50% (two bounds). Also report the unconditional joint
     yield and the number of true-pair detections left outside this screen.

The .01 target is a provisional cap of one false split or interval failure
per hundred, not a consequence of the existing observation noise budget.
The .50 floors require both usable yield and real pair sensitivity: an
always-withholding or always-single instrument must not qualify.
A missing single in history or in the fresh risk set, missing grouping
control, or empty denominator is unevaluable. An unavailable endpoint
blank never admits a path, and missing endpoint information must be
reported explicitly and blocks live qualification. Compare unrounded
bounds. Keep nominal and shared diagnostics, including contemporaneous
zero failures coinciding with false splits and all measurement-role misses.

Implement the proportion and paired-count contract as a pure research
component separate from acquisition and filesystem access. Test missing
data and rare events, check both the frozen program and an independent
archive recount. No public export or promotion from these synthetic
results. No claim of temporal forecasting, calibrated raw confidence
regions, real-model reliability, phase, transition, topology or verified
cores. D7/D8, Pythia, LIB-L0 and release authority remain unchanged.
