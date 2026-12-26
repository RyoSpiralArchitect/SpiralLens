# Does the zero warning travel with a persistent background displacement?

Registered 2026-12-26 JST on [the independent zero screen](P4_ZERO_SURVIVAL_RESULTS.md)
at `c85e658`. Its 1,024 blanks had no persistent nuisance and a median
nominal-to-plus forecast margin of 12.35 micro-units. Those rows motivate
the scale only. Register **1,024 new synthetic cohorts, 22100–23123**, no
stopping, threshold adjustment, extra samples, grid changes or selection
of a winning screen. Use unrelated IDs for development.

## Two backgrounds, one set of forecasts, two ways of pairing them

Keep the sharp F4 panel, P128, raw sigma 60e-6, strength .10, distance .16,
all four fixtures, gates, budgets, signed commands ±125e-6 exp(i*pi/7),
sign threshold ±1e-20, [both4](P4_CONSTANT_REPEAT_PLAN.md) and the
[zero rule](P4_ZERO_SURVIVAL_PLAN.md). Make one common both4 pilot per
cohort at the unperturbed reference, **before** the new nuisance. This
isolates the value of the additional blank and matches the number of
withheld calls exactly. It does not test a refitted pair pilot.

For each cohort c draw two independent directions j=0,1: phase = 2π times
the first default_rng(SeedSequence([20261226,c,0,j])).random(). Use
r = **0, 3, 6, 9, 12, 18, 24, 36, 48** in units of 1e-6. For each j,r
add d = r × 1e-6 exp(i phase) to raw background coordinates (reference,
witness, diagonal, off) in the dedicated nominal blank pilot and in
the complete evaluation. Evaluation backgrounds use d, d+b and d−b;
the same d persists throughout that three-setting measurement. The
subject on-channel stays nominal, including the clean zero. No additive
edit to fitted coefficients or uncertainty radii. Keep b separate from d.

Use fresh independent role noise at each stage and direction, common
across strengths, settings and fixtures within a (c,j,stage). For j=0
use the parent zero-pilot and evaluation streams unchanged; for j=1
use default_rng(SeedSequence([20261226,c,stage,j,role_index])), stage
2 for blank pilot, 1 for evaluation, parent role order and shapes.
At r=0,j=0 require exact parent compatibility on development IDs.
Do not treat measurement noise as a persistent signal.

Seal both signed blank forecasts and their screens on all four subjects.
Only nominal status,c0,rc0 and the signed command enter the unchanged
blank forecast. No offset, index, direction, treatment label, actual
error or evaluation data enter either predictor. A warning or unavailable
pilot can only withhold a sign. Score each evaluation j twice:

- **Persistent**: use blank pilot j, whose displacement is identical.
- **Redrawn**: use blank pilot 1−j, whose displacement is independent
  at the exact same radius. It is redrawn between stages, not between
  endpoints. Both correspondences use *the same* measured pilots and
  evaluation rows once each; neither has more warnings or more failures.
  At r=0 both directions have zero offset but separate role noise.

Commit the registration, freeze sources, then commit and verify the remote
seal before evaluation in a separate process requiring that SHA-256 and
identical sources and environment. Preserve all 4,096 both4 records,
36,864 signed blank predictions, 147,456 screened signed subject calls
and 221,184 evaluation rows. Split the archive by the first and last 512
cohorts for storage and descriptive stability checks only. Replays verify
identical bytes, never replace an outcome.

## What counts as a detectable advantage?

Primary: forward +b, zero retention at **both** endpoints. Let W_j be a
measured warning and F_j a measured zero failure at either endpoint.
Retain unavailable as a third category, never a hit. For each radius count
the 3×3 tables and the cohort-level extra hits

    D = (W_0 − W_1)(F_0 − F_1) ∈ {−1,0,+1}.

The sum is persistent hits minus redrawn hits; the difference divided
by 2,048 is the extra hits per opportunity. Also report the conditional
hit fractions among warnings and among failures. Only 1,024 cohorts,
not the two pairings, levels, fixtures or directions, are independent.

Under exchangeability of the two pairings, conditional on non-ties, use
the exact fair-coin upper tail for the number of positive D's. Use p=1
for no discordance. The eight positive radii form one family: require
p ≤ .05/8, strictly positive excess, and no unavailable inputs or outcomes
for that radius. Report the smallest tested positive radius meeting this
rule **and every larger tested radius also meeting it**. If none, report
no sustained advantage. At zero use the doubled smaller tail capped at
one as a placebo check; p ≤ .05 or missingness there makes the boundary
unevaluable. This is a detection limit on a fixed synthetic grid, not
a fitted physical threshold. Report halves and −b separately; neither
rescues the primary.

## The separate decision cost

At each level compare persistent and redrawn screens with the same
unscreened both4 on forward nominal → +b joint qualification (both gates,
pair two, single one, zero retained, pair/single midpoint and separation
covered). Report all gains, losses, both and neither; withholding of wrong
directions, correct gains, correct losses and unchanged calls separately;
baseline abstentions are not rescues. Verify equal withheld counts in the
two pairings. Include cohort wins/ties/losses for extra wrong calls saved
and extra correct calls preserved. Keep the parent's uniform withholding
expectations, loss modes and strict decision criterion: fewer wrong signs
with **no** forfeited correct gains or losses, unevaluable below 12 gains
or 12 losses or with no baseline errors. A positive warning association
is not adoption. Preserve both absolute-majority checks, reverse, −b,
pair-only and point signs as secondary. The inherited known-axis comparison
ignores d and is only a fixed, uncorrected reference.

Keep every veto, missing budget, role miss, zero reason and signed margins,
single false split and coverage miss. Report deterioration from the
background displacement even when the two gates pass. Level-0 synthetic
instrumentation only. No real-world persistence or model claims, no
authority change for D7/D8, Pythia, phase, loops, winding, holonomy or cores.
