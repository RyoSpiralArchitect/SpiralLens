# What did a blind pilot actually predict?

On 256 fresh synthetic cohorts, a nominal pilot measured without the
injected angle recovered much of the **direction** information at a fixed
laboratory offset. But the preregistered rule that also propagates the
measurement uncertainty did **not** pass. It called gain on 64/256 forward
pairs, loss on none, and abstained on 192. This is a negative primary result,
not evidence that measured orientation is absent.

## Same subjects, independent observations

The [registration](P4_BLIND_DIRECTION_PLAN.md) froze the same sharp-F4,
P128, distance-0.16 slice as the [known-angle test](P4_ORIENTATION_RESULTS.md).
For each cohort, four subjects shared geometry across a nominal pilot and
a separate evaluation. All five roles had independent noise between stages;
inside evaluation, the three settings reused the same role draws. In the
shifted settings the on-channel remained nominal while the four backgrounds
followed the commanded 125e-6 offset. The forecast knew that command, not
the truth, fixture identity, ID or evaluation noise. The public tokens join
observations; blindness is a restriction on the predictor and a recorded
ordering, not cryptographic concealment.

### Primary: forward, nominal → +offset

Of 256 cohorts, **96 gained**, **37 lost**, 35 qualified in both settings,
and 88 qualified in neither. Thus the joint count rose from 72 to 131.
A joint success is a two-center call for the pair **and** a retained
single and zero, both background checks passed, and midpoint/separation
covered for the pair and single in the same cohort. The sign predicts
direction *if a switch occurs*, not which subjects will switch.

| Prediction | All calls / 256 | Correct among 96 gains | Correct among 37 losses |
| --- | ---: | ---: | ---: |
| Sealed measured interval (primary) | 64 | 45 | 0 |
| Sealed measured point (diagnostic) | 256 | 96 | 31 |
| Known-angle oracle (post-seal comparator) | 256 | 96 | 31 |

The interval abstained on 51 gains and 35 losses, and called two actual
losses gains. All 192 forward abstentions were intervals crossing the
zero/tie margin, not missing measurements. Both event classes exceeded the
minimum of 12, but neither met the strict majority criterion when abstentions
remained in the denominator: **not_supported**, not unevaluable. The
point and oracle signs differed on three of 256 cohorts, all unchanged;
matching aggregate switch counts do not make the two predictors identical.
The other offset and conjugated pairs remain [secondary](data/p4_blind_direction/evaluation/summary.json).

### What failed: the interval, the pair, or the control?

For five of the six joint losses the point forecast got wrong, the pair
still required two centers; only the zero control stopped qualifying.
For the sixth, the pair went from two required to one not excluded, and
zero was retained. None of these six was a background-gate veto.

| Evaluation state (256 each) | Forward pair requires two | Forward joint | Zero unresolved | Single false splits |
| --- | ---: | ---: | ---: | ---: |
| Nominal | 72 | 72 | 0 | 0 |
| +offset | 140 | 131 | 13 | 0 |
| −offset | 162 | 149 | 19 | 0 |

All 32 unresolved zeros (32 distinct cohorts, 768 repeated zero observations)
had the same signed-margin pattern: **only the constant coefficient's disk
excluded zero**; curvature was not separated from zero. None was assigned
a pair of centers. This localizes a failure condition, not its unique
physical cause. Both admission gates passed all 256 cohorts in each state.
The witness noise bound missed in cohort 17270, retained in all three
settings; there were no other role misses. All 2,304 scored quadratic
rows covered both injected midpoint and separation.

One **post-hoc descriptive check** for the next design: on the 256 nominal
forward pilots, the recorded term |a|rD contributed a median **99.52%**
(range 99.44–99.58%) of the product radius rQ. This is the composition
of the propagated envelope, not a decomposition of actual errors. A future
registration could bound the signed projection of Q directly, then compare
with the present rule on fresh subjects while retaining the zero control.
No alternative rule was fitted or tested here.

## Audit and exact replay

The [chronology](data/p4_blind_direction/history.json) separates registration
(`9e0744c`), the source freeze (`be58b76`), the complete
[pilot seal](data/p4_blind_direction/pilot/seal.json) (`8a40f16`) and the
[evaluation manifest](data/p4_blind_direction/evaluation/manifest.json)
(`1176c94`). The 1,024 anonymous pilots and their 2,048 signed predictions
were published to the branch before acquiring the 3,072 evaluation rows.
The sealed and scored gzip files contain measured summaries, diagnostics
and hashes, not the full raw probe arrays. Source and platform details are
in [inputs.json](data/p4_blind_direction/pilot/inputs.json).

From the repository root, check chronology and retally the archived records
with no new observations:

```sh
.venv/bin/python -I -B .github/scripts/check_p4_blind_direction_sources.py
.venv/bin/python -m pytest -q tests/test_p4_blind_forecast_published.py
```

To regenerate and compare every byte on the frozen acquisition stack:

```sh
export PYTHONPATH=src:scripts
campaign=docs/data/p4_blind_direction
.venv/bin/python -m p4_blind_forecast.panel seal "$campaign/pilot" --verify
.venv/bin/python -m p4_blind_forecast.panel evaluate "$campaign/pilot" "$campaign/evaluation" --verify \
  --expect-seal 92a15e61b54691e1e5bc93ad9a8525a8f564e037b84be1ef2e36815e85bcac1a
```

This is [Level-0 synthetic calibration](EXPERIMENT_INTERPRETATION_LEDGER.md).
The prior exploratory distance/noise choice was retained, not independently
selected here; no previous cohorts enter the new counts. Neither point-sign
agreement nor an interval abstention establishes model phase, winding,
holonomy, a physical axis or a verified core. No model gate changed.
