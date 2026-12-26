# Does the command-direction bound resolve losses?

**Not on this slice.** With the same zero control and the same sign threshold,
the projected interval correctly called four additional gains but **no losses**
in 256 fresh synthetic cohorts. The old and new methods made exactly one
wrong-direction call each, on the same subject. This is a paired comparison:
both forecasts came from the same nominal pilot; both were scored against
the same independently acquired outcomes.

## What changed, and what did not

The old forecast first encloses the entire complex coefficient Q=aD in a
disk. The new method bounds only its component along the known laboratory
displacement, using Q=L²/(4a)-c and the existing uncertainty disks from
the measured fit. The signed interval includes an outward allowance for
unsampled points between the 512 angular grid nodes. The
[registration](P4_DIRECTION_PROJECTION_PLAN.md) fixes this rule, both
decision cutoffs, all controls, noise budget and both success criteria.
No injected angle, fixture ID, truth score or evaluation measurements enter
either forecaster. No new underlying measurements are available to one method
but not the other.

### Primary: forward pair, nominal → positive laboratory displacement

Of 256 cohorts, **94 gained, 30 lost, 44 qualified in both settings and
88 in neither**. The joint decision rose from 74 to 138. To qualify, a pair
must require two centers, the single and zero controls must retain one and
zero respectively, both gates must admit the cohort, and the pair and single
must cover the injected midpoint and separation.

| Sealed method | Called / 256 | Correct gains / 94 | Correct losses / 30 | Wrong direction on 124 switches |
| --- | ---: | ---: | ---: | ---: |
| Current full disk | 58 | 40 | 0 | 1 |
| Command-direction interval | 62 | 44 | 0 | 1 |

Exactly four subjects changed forecast, all abstain → gain on actual gains.
Of 30 actual losses, **29 were abstentions and one was called a gain by both
methods**. Thus neither method met the absolute majority-in-each-direction
criterion. The separate paired criterion (more correct losses without more
wrong-direction calls) was also **not_supported**. Neither an empty loss
class nor a post-hoc cutoff explains the result. A point-only forecast
matched 94/94 gains and 27/30 losses; the three exceptions all lost the
zero control while their pair still required two. A geometric sign need not
predict a control-qualified switch. See the full
[event cross-tabs and secondary contrasts](data/p4_direction_projection/evaluation/summary.json).

### What sets a floor on the interval?

Two **post-hoc diagnostics**, computed from the sealed forward/+ records
without redrawing noise or changing a prediction:

- All 256 intervals were narrower. The median per-subject reduction in
  width was **3.77%** (range 1.09–8.00%).
- Fix a and L at their measured values and allow only the fitted constant c
  to vary within its existing disk of radius rc. Even this subproblem permits
  S as high as S_hat+2|b|rc. **On all 30 actual losses** that upper value
  was at or above the negative sign threshold. A full bound admitting this
  entire constant disk cannot guarantee a loss by tightening the other
  terms alone. This does not mean that the actual c error attained its bound.

The next discriminating measurement would separate the **on-channel fit**
and **reference** contributions to rc and test whether an independently
measured constant can reduce this directional uncertainty. The zero control
and sign threshold need not be relaxed. This study tested no such replacement.

## Retained adverse cases

| Evaluation state (256 each) | Pair requires two, forward | Forward joint | Zero unresolved | Single false splits |
| --- | ---: | ---: | ---: | ---: |
| Nominal | 74 | 74 | 0 | 0 |
| +offset | 145 | 138 | 13 | 0 |
| −offset | 170 | 157 | 18 | 1 |

The 31 unresolved zeros came from 31 distinct cohorts. In every case, only
the constant coefficient disk excluded zero. All gates admitted every cohort.
Cohort 18233 exceeded the off-channel noise bound in every state and was
retained. Cohort 18149 falsely split the injected single under −offset; it
also missed separation coverage. Of 2,304 scored quadratic rows, all covered
midpoint and 2,303 covered separation. None of these secondary results
substitutes for the primary.

## Records and verification

The [Git chronology](data/p4_direction_projection/history.json) separates
registration (`ef07e95`), frozen source (`4f9abea`),
[sealed forecasts](data/p4_direction_projection/pilot/seal.json) (`390847e`)
and [evaluation](data/p4_direction_projection/evaluation/manifest.json) (`886899f`).
The forecast commit preceded evaluation: 1,024 pilot subjects × two
commands × two methods = 4,096 predictions, against 3,072 shared evaluation
rows. These are 256 independent cohorts, not 4,096 replicates.

From the repository root, audit the archived Git objects and retally the
records (including reproducing the two descriptive floor/width checks):

```sh
.venv/bin/python -I -B .github/scripts/check_p4_blind_direction_sources.py --projection
.venv/bin/python -m pytest -q tests/test_p4_direction_projection_published.py
```

For exact replay use the [recorded environment](data/p4_direction_projection/pilot/inputs.json)
and frozen acquisition sources:

```sh
export PYTHONPATH=src:scripts
campaign=docs/data/p4_direction_projection
.venv/bin/python -m p4_direction_projection.panel seal "$campaign/pilot" --verify
.venv/bin/python -m p4_direction_projection.panel evaluate "$campaign/pilot" "$campaign/evaluation" --verify \
  --expect-seal c563636fc072448935b762378fda3539f205c64bdbe29e873dd32a411fb5a5ca
```

This is [Level-0 synthetic calibration](EXPERIMENT_INTERPRETATION_LEDGER.md)
at fixed amplitude, distance, noise and commanded shift. The previous panel
motivated the question; none of its cohorts enters these counts. The result
is not evidence of a model phase, physical core, holonomy or winding; no
model or scientific gate changed.
