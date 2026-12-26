# When is a zero-control warning informative?

**A background displacement that persisted between measurements made
the zero warning informative. It did not make it safe to adopt.** In the
[registered crossover](P4_ZERO_PERSISTENCE_PLAN.md), the first sampled
radius with a sustained excess of warning hits was **9 × 10⁻⁶**. There
the same 289 warnings caught 71 failures when matched to the background
and 37 when paired with an independent one. Yet even the matched screen
missed 191 of 262 failures and withheld 62 correct directions.

## What changed

The [previous panel](P4_ZERO_SURVIVAL_RESULTS.md) had no persistent blank
variation. Here a fixed, unperturbed both4 pilot supplied the original
pair sign. Each of 1,024 new synthetic cohorts then had two independent
directions of background displacement at each radius. For each direction
we measured a nominal blank and, with fresh role noise, the four fixtures
at nominal, +b and −b. All four background channels shifted together; the
subject did not. No offset or evaluation data went into a forecast.

Each blank was paired once with its own direction (**persistent**) and once
with the other (**redrawn**). Both comparisons use the very same warnings,
evaluations and total withholding budget. Only the correspondence changes.
Each level has 2,048 measurement opportunities but **1,024 independent
cohorts**. The two directions, both pairings, all radii and both command
signs are not independent replicates. Within a direction we held the raw
noise fixed across radii; the pilot and evaluation never share it.

## Registered primary: observed zero failure, nominal → +b

A hit is a sealed warning coinciding with non-retention of zero at either
endpoint. All nominal zero controls were retained. There were no unavailable
forecasts or outcomes. A win or loss is a **cohort** where one pairing
gets an extra hit; the remaining cohorts tie. Radius r is in units of
10⁻⁶ throughout. The two half-panel excesses are descriptive.

| r | Warnings | Failures | Persistent hits | Redrawn hits | Excess | Wins : losses | Excess by half | One-sided p |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 155 | 124 | 5 | 8 | −3 | 4 : 7 | −1 / −2 | placebo |
| 3 | 171 | 144 | 15 | 11 | +4 | 14 : 10 | +1 / +3 | .271 |
| 6 | 219 | 187 | 34 | 17 | +17 | 30 : 13 | +8 / +9 | .006859 |
| **9** | **289** | **262** | **71** | **37** | **+34** | **49 : 15** | **+17 / +17** | **.0000122** |
| 12 | 358 | 334 | 131 | 66 | +65 | 91 : 26 | +31 / +34 | 6.06e−10 |
| 18 | 554 | 509 | 311 | 141 | +170 | 189 : 19 | +84 / +86 | 1.05e−36 |
| 24 | 688 | 677 | 502 | 237 | +265 | 277 : 12 | +136 / +129 | 5.91e−67 |
| 36 | 881 | 861 | 758 | 369 | +389 | 398 : 9 | +201 / +188 | 2.39e−105 |
| 48 | 969 | 950 | 873 | 445 | +428 | 432 : 4 | +217 / +211 | 8.45e−123 |

Under exchangeability, the exact test conditions on discordant cohorts.
The zero-offset placebo gave two-sided p=.5488. The cutoff was .05/8 =
.00625 for each positive radius. **6 missed that cutoff**; all six sampled
levels from 9 upward passed. This is not a continuous transition estimate
or a claim of no effect below 9. At 9 the hit fraction among warnings
increased from 12.8% to 24.6% (+11.8 percentage points), an extra 34/2,048
hits per opportunity (+1.66 points). The secondary −b excess was also
34 at 9 (58 vs 24); minus was not used to select the boundary.

## Registered cost: joint forward qualification, nominal → +b

Both policies started with 1,050 calls out of 2,048. Both could only
abstain. For each pairing, the new abstentions include prevented errors,
forfeited correct calls and calls on unchanged cases. Only actual switches
are scored. Higher radii are different physical inputs: **compare across
pairings within a row**, not the raw number of errors saved across rows.

| r | Actual gains / losses | Wrong before | Newly withheld | Wrong saved, persistent / redrawn | Correct lost, persistent / redrawn | Persistent lost gains / losses |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 796 / 291 | 49 | 81 | 1 / 1 | 57 / 57 | 48 / 9 |
| 3 | 792 / 298 | 48 | 86 | 2 / 1 | 55 / 58 | 45 / 10 |
| 6 | 771 / 300 | 55 | 101 | 6 / 0 | 60 / 70 | 48 / 12 |
| **9** | **740 / 329** | **75** | **137** | **19 / 7** | **62 / 88** | **48 / 14** |
| 12 | 706 / 368 | 96 | 173 | 35 / 13 | 66 / 106 | 51 / 15 |
| 18 | 619 / 456 | 150 | 263 | 87 / 33 | 72 / 153 | 59 / 13 |
| 24 | 562 / 549 | 209 | 335 | 151 / 59 | 59 / 183 | 52 / 7 |
| 36 | 457 / 663 | 275 | 433 | 242 / 109 | 38 / 217 | 29 / 9 |
| 48 | 407 / 749 | 319 | 488 | 297 / 140 | 40 / 237 | 27 / 13 |

At 9 the persistent screen dropped 19 wrong calls, 48 correct gains, 14
correct losses and 56 unchanged cases. The other 152 warnings met an
existing abstention. Correct gain calls went from 565 to 517 of 740;
correct loss calls from 81 to 67 of 329. There were 334 both and 645
neither. Uniformly withholding 137 of the 1,050 calls would remove an
expected 9.79 errors and 84.29 correct calls, including unchanged cases
in the selection pool. These expectations are descriptive.

At 18 the matched screen first saved more wrong calls than it cost correct
ones on this grid. That comparison was **not** an adoption criterion.
Neither screen met the registered zero-forfeiture rule at any level
(`not_supported`), and no policy called a strict majority of both gains
and losses. Retain the unscreened sign and the measured zero requirement.

## What else broke?

Both background gates passed all settings. All zero non-retentions had
only the constant disk miss zero. At 9, all 75 baseline wrong calls
predicted a gain on a joint loss (70 zero alone, five zero with single
and coverage failure). The forward pair-only endpoint had no opposite
sign on any switch at any radius. This distinction matters: a gain on
the pair is not a guarantee about its controls.

| r | Unresolved zero + / − | False splits of a single + / − | Separation misses / 18,432 |
|---:|---:|---:|---:|
| 0 | 124 / 149 | 4 / 3 | 8 |
| 3 | 144 / 152 | 5 / 4 | 10 |
| 6 | 187 / 201 | 7 / 7 | 17 |
| 9 | 262 / 271 | 8 / 11 | 23 |
| 12 | 334 / 347 | 13 / 14 | 32 |
| 18 | 509 / 492 | 26 / 30 | 68 |
| 24 | 677 / 640 | 64 / 60 | 157 |
| 36 | 861 / 827 | 182 / 180 | 467 |
| 48 | 950 / 945 | 380 / 353 | 975 |

Each signed column is out of 2,048. Neither nominal control failed.
Midpoints were covered on all 18,432 scorable rows per radius (three
nonblank fixtures × three states × 2,048). Ten opportunities per state
and radius missed at least one role bound and remained in the analysis.
The original +b joint success count fell from 1,160 at 0 to 645 at 48.
A stronger warning association does not mean a better instrument.

**Exploratory recount after opening the results.** Every false split on
this grid coincided with measured non-retention of zero. At 48, the
persistent warning covered 373 of 380 +b false splits versus 188 when
crossed; for −b it covered 343 of 353 versus 147. Those are warning
overlaps, not prevented errors. The warning never changes a readout.
At 9 it warned on only one of eight +b false splits.

Following the **same** cohort and slot from the smallest to largest
tested radius, 382 of 2,048 +b paths split at least once. For 373 the
first measured zero failure was at a smaller radius than the first split;
nine first appeared together, including four already at zero offset.
But 999 paths had at least one zero failure, so **617 lost zero without
ever splitting**. For −b the analogous counts were 349 of 355, with 647
additional failure-only paths. These are first occurrences, not a
monotonicity assumption or a temporal forecast. Related fixtures share
role noise and measurements across radii. A fresh test should separate
the ordering due to displacement from ordering sustained by this coupling.

## Evidence

[History](data/p4_zero_persistence/history.json): registration `5b23a9a`
→ source freeze `5b27a7d` → [pilot seal](data/p4_zero_persistence/pilot/seal.json)
`619b292` → [evaluation](data/p4_zero_persistence/evaluation/manifest.json)
`f79d673`. The remote pilot tree was checked before acquisition. The
[summary](data/p4_zero_persistence/evaluation/summary.json) includes both
halves, secondary commands and fixtures, paired cost matrices, coverage
and zero diagnostics. Nested opportunity counts are not sample sizes.

Archive-only verification:

```sh
.venv/bin/python -I -B .github/scripts/check_p4_blind_direction_sources.py --zero-persistence
.venv/bin/python -m pytest -q tests/test_p4_zero_persistence_published.py
```

Byte-exact checks on the [recorded stack](data/p4_zero_persistence/pilot/inputs.json):

```sh
export PYTHONPATH=src:scripts
panel_dir=docs/data/p4_zero_persistence
.venv/bin/python -m p4_zero_persistence.panel seal "$panel_dir/pilot" --workers 3 --verify
.venv/bin/python -m p4_zero_persistence.panel evaluate "$panel_dir/pilot" "$panel_dir/evaluation" --workers 3 --verify \
  --expect-seal 1987080f6aeffaffda8e593904acb5193c0f2cfece68dd4fff0bc191b9e6c5a5
```

Level 0 only. No evidence of persistence in a model, phase, winding,
holonomy, transitions or verified cores. No change to D7/D8 or Pythia gates.
