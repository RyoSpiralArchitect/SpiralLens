# Which noise can a live zero control share?

Registered 2026-12-27 JST on main `2f0989d`, before acquisition. In the
[previous panel](P4_NOISE_RENEWAL_RESULTS.md), replacing the whole fresh
blank by the carried-noise blank admitted 11 and 16 false splits after
prior screening. That post-outcome swap changed both subject and background
noise and introduced a link to history. Neither those cohorts nor the
post-review coverage supplement enter the new test.

## Fixed experiment

Use **8,192 new synthetic IDs 30100–38291** in order (halves of 4,096).
One independent sampling unit per ID, not per radius, sign, fixture or
cell. Fix the [same panel and reader](P4_NOISE_RENEWAL_PLAN.md): sharp F4,
P128, raw sigma 60e-6, strength .10, double root (one center), forward and
reverse pairs at .16, zero; nominal and ±125e-6 exp(i*pi/7). Keep the two
transfer gates, budgets, thresholds, geometry, and slot-0 direction
(20261226,c,0,0) throughout. Only the four background channels move by
the nuisance displacement plus command. Radii below are in micro-units.

1. At 0,3,6,9,12,18,24,36 reuse the same raw role arrays
   `SeedSequence([20261206,c,1,i])` as a function of the new ID. For
   each sign separately, **at risk** means the known single was
   one_not_excluded at every radius; keep earlier splits, recoveries, and
   missingness visible. The **prior** passes only if that sign's measured
   zero at 36 is zero_not_excluded with both gates. Do not use the old
   nominal pilot forecast. Preserve the decisions, reasons, role failures,
   interval failures and unavailable records by fixture, and complete
   cell digests. A missing interval is not coverage.
2. At 48 draw two independent role streams T and B, unrelated to history:
   NumPy default_rng(SeedSequence([20261226,c,stage,0,i])).normal with
   stages 3 and 4 respectively. Roles i=0..4 are ref, witness, diagonal,
   on, off with shapes (5/5/4/25/25,128,3). Reuse within stream across
   commands. The nonzero targets always use T. **Only the zero control**
   varies. First letter denotes the on noise, second the background
   block (ref, witness, diagonal, off); S shares with the target and I
   uses B. The same replacement draw is used wherever I occurs.

   | Blank | on | background |
   | --- | --- | --- |
   | SS | T | T |
   | IS | B | T |
   | SI | T | B |
   | II | B | B |

   The object in the blank is always zero. Shared noise does not mean
   shared signal. Check role hashes, observed channel linkage, both
   gates and signed measurements; never substitute a blank's gate for
   the target's own. Keep zero reasons, signed coefficient margins and
   full-row digests. Store the raw noise hashes, not the arrays.
3. Publish registration, then sources. In the first process measure the
   histories and all 48 **blanks only**. Seal the groups, per-arm decisions,
   two-sign choices and noise commitments before any 48 nonzero readout.
   Commit and verify the remote pilot tree and blob sizes/IDs, then require
   that exact seal and live inputs before and after evaluation. In the
   second process measure **all** 48 nonzero targets once per ID and
   command, including withheld paths. No repeated draws per arm. Archive
   all target rows and validation evidence. Development tests use unrelated
   IDs. No optional stopping, adaptive retries, new angles, optimized
   signs, threshold changes or additional samples. A verification run
   may only compare bytes; retally and independent recount do not simulate.

## Primary: does independent on noise admit more erroneous splits?

Use +b only. In the common **at-risk, prior-passing** population, an
erroneous admission is a retained signed 48 blank with both gates and
a two_required_in_family target single (a first false split). Count all
four cells of the paired binary table SS × IS, including neither. Compare
IS-only versus SS-only errors with the exact upper tail of Binomial(d,.5)
at IS-only, where d is the discordant sum (p=1 if d=0). Call an increase
supported only at p ≤ .025. Require at least 200 prior-passing at-risk
paths, complete history singles, grouping controls and target singles
in the risk set, and both comparison blanks available on the common set;
otherwise unevaluable. No excess detected does not establish equivalence.
Use one denominator of prior-passing paths for the paired difference,
not the difference between two differently selected error fractions.

## Reliability is a different question

Reserve the remaining .025 for **40 one-sided exact Clopper–Pearson
limits** (4 arms × 2 signs × 5; tail .025/40 each). Thus the primary
test and these bounds together spend at most .05 without independence
between arms or signs. Compare unrounded bounds; also show ordinary
one-sided 95% limits. At roughly 4,200 kept IDs, up to 22 errors can
clear a 1% simultaneous upper cap; zero errors would bound it at 0.176%.
This is a planning example, not an expected event count.

Per arm and sign a path is kept if at risk with both prior and live
blank passes. The screen sees no target at 48. For the existing
development envelope require all five together:

- lower limit on kept / all at risk ≥50%;
- upper on false splits / kept ≤1%;
- upper on any midpoint or spacing miss or missing interval on the three
  targets / kept ≤1%, counted once per ID;
- lower on two_required / kept ≥50%, separately forward and reverse.

An arm must pass **both** signs. No pooling or successful-arm substitution.
Missing history singles, unavailable prior or relevant live controls or
unknown target decisions anywhere at risk, unavailable interval scores,
or empty denominators block qualification. Keep unknowns separate from
negatives; report incomplete outcomes as unevaluable, including in the
paired table. Transfer vetoes or missing budgets are unavailable, not
retained. Ordinary role-budget misses are retained, not filtered.
Counts below a cap with an upper limit above it do not establish safety
or a true violation. No qualification outside this synthetic stress.

## Prespecified diagnostics, no rescue

- For each sign/arm show missingness, prior-only risk, kept, withheld,
  detections lost, and joint yield / all at risk. Joint means kept,
  covered retained single and covered two-required pair in that orientation.
  On the common prior-pass set tabulate changes from SS in blank pass
  and erroneous admissions, separately; include both halves for SS vs IS.
  Report the descriptive interaction II − SI − IS + SS for erroneous
  admissions. Keep nominal and signed role failures and control status
  counts. Report errors outside the screen, not just successes inside.
- Separately on **all IDs**, ignoring the known single history, check
  each sign's measured blanks at 36 and 48. Choose only the **unique**
  sign passing both. Abstain for both, neither or any unavailable
  control. This pre-target choice may see only blank decisions. Evaluate
  it against each fixed sign under the same all-ID rule: count selected,
  withheld, false splits, interval failures, two-required and joint yields
  by orientation per full denominator, with target veto/unknown explicit.
  Two signed blank paths cost four signed blank readouts per ID vs two
  for a fixed sign; charge one selected target triplet when used, and
  report actual full-panel read counts separately. These are logical
  readouts with common noise, not time estimates. Never use the preferred
  target answer, azimuth or score to break a tie.
- Audit direction in six 30° bins over [0°,180°] (closed left, last
  includes 180°), relative to the requested sign for fixed screens and
  +b for the two-sign population. Show at-risk support, errors and yield,
  and all-ID choice counts/yields including abstentions. No error-rate
  assertion from an empty bin. Distinguish availability in either command
  from support for one requested command. Report single compatibility with
  .16 and detected-pair interval widths; no new separations in this test.

Level 0 synthetic development only. No routing, gate, scientific, real-model,
topology, D7/D8, Pythia, public API or release change. Spacing resolution
is a separate future experiment.
