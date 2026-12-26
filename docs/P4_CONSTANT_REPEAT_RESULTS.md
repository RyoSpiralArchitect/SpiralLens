# What changes when the constant is measured more precisely?

**The repeat measurements did resolve some losses. They did not improve
the control-qualified forecast without additional errors.** On 256 fresh
synthetic cohorts, repeating both sides correctly called six of 33 joint
losses versus none under single reads. Wrong-direction calls went from five
to ten. All six newly correct losses were actual pair-decision losses; all
five newly wrong directions were losses of the zero control alone.

## Same subjects, four allocations

The [registration](P4_CONSTANT_REPEAT_PLAN.md) fixed the directed forecast
from the [projection experiment](P4_DIRECTION_PROJECTION_RESULTS.md), its
threshold, background gates and zero reader. Only the pilot estimate of c
and its radius rc could change. Each four-read average used the original
raw observation plus three independent, index-aligned reads, averaged
**before** taking the F4 moment. The Gaussian sharp bound used sigma/2
for that average. The two background channels are the nominal reference
and its separate witness; the diagonal and off channels were never repeated.
Every arm was scored on exactly the same independent **single-read** outcomes.

| Pilot repeats (subject / reference & witness each) | Median rc (×10⁻⁶) | Median paired reduction | Correct gains / 92 | Correct losses / 33 | Wrong direction on 125 switches |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 / 1 (base) | 137.36 | — | 47 | 0 | 5 |
| 4 / 1 (on4) | 93.70 | 31.82% | 58 | 1 | 8 |
| 1 / 4 (ref4) | 112.62 | 17.77% | 53 | 0 | 8 |
| 4 / 4 (both4, primary) | 68.89 | 49.84% | 70 | 6 | 10 |

The base radius split into **63.64% subject fit and 36.36% background**
(medians of within-subject shares across all 256 forward pilots). The
median on-fit contribution was 87.35×10⁻⁶, the median reference contribution
49.97×10⁻⁶. The latter includes reference–witness disagreement (median
7.11×10⁻⁶), the witness fit radius (42.86×10⁻⁶) and the 1e-12 engineering
allowance. These are bounds, not estimates of the realized errors.
Per-subject reductions are paired; the ratio of two column medians need
not give that column's paired reduction. All 256 forward records had an
available budget and were eligible for all four forecasts. Repeat counts
per role do not represent equal total work across arms.

## Why the primary did not pass

With the positive commanded shift, 92 cohorts gained joint qualification,
33 lost it, 45 qualified both times and 86 neither time. Of the 33 losses,
21 were pair-only and 12 zero-only. The four-read combined arm called six
losses correctly, called ten actual losses gains, and abstained on 17.
It did not call a gain event a loss. Compared with baseline, 23 gained
cohorts moved into the correct forecast as well. Both absolute thresholds
and the paired no-more-errors rule were evaluated with abstentions retained:
**no arm passed the absolute test; the registered both4 comparison was
not_supported**. The one-sided arms are diagnostics, not substitutes.

For the secondary **pair-only** outcome, both4 matched 73/96 gains and
6/21 losses with no opposite calls on switches. For the primary **joint**
outcome, all ten wrong signs occurred where the pair still required two
centers but the zero measurement no longer retained zero. These endpoints
ask different questions. In particular, 19 robust loss calls in both4 are
not 19 confirmed losses: six involved actual joint losses and 13 involved
subjects that qualified in neither state. The forecast is a direction
conditional on a switch, not a prediction that a switch must occur.

A next registration could forecast **whether a separate zero-control pilot
supports retaining zero under the command**, alongside the pair-direction
forecast. Keep the observed zero control as part of the final joint
criterion, score all original subjects, and count any correct gains/losses
lost to abstention as well as wrong directions avoided. This did not test
such a predictor or measure an unknown shared physical bias.

## Counterevidence retained

Both gates admitted all 256 cohorts in each evaluation state. Zero was
unresolved 0/256 nominally, 20/256 under +offset and 17/256 under −offset:
37 distinct cohorts, with only the constant disk excluding zero each time.
The single falsely split under −offset in cohort 19205. Midpoint coverage
was 2,304/2,304 and separation coverage 2,303/2,304; the separation miss
was that same single. The witness bound missed in cohort 19346 and the
on-channel bound in 19355 (the three settings share draws). Both remain
in every applicable denominator.

## Reproduction

The [recorded chronology](data/p4_constant_repeat/history.json) is registration
`295176e` → source freeze `883ecae` → [pilot seal](data/p4_constant_repeat/pilot/seal.json)
`3d35bc2` → [shared evaluation](data/p4_constant_repeat/evaluation/manifest.json)
`5c90b05`. All 8,192 signed forecasts (1,024 subjects × 4 arms × 2 signed
commands) were sealed before the 3,072 evaluation rows. The
[complete summary](data/p4_constant_repeat/evaluation/summary.json) has
the paired transition tables, individual-arm point and robust calls, role
coverage, zero reasons and component medians. The experiment is 256
independent synthetic cohorts, not 8,192 independent replications.

To verify provenance and retally the saved rows without drawing new noise:

```sh
.venv/bin/python -I -B .github/scripts/check_p4_blind_direction_sources.py --constant-repeat
.venv/bin/python -m pytest -q tests/test_p4_constant_repeat_published.py
```

For byte-exact verification on the [recorded stack](data/p4_constant_repeat/pilot/inputs.json):

```sh
export PYTHONPATH=src:scripts
campaign=docs/data/p4_constant_repeat
.venv/bin/python -m p4_constant_repeat.panel seal "$campaign/pilot" --verify
.venv/bin/python -m p4_constant_repeat.panel evaluate "$campaign/pilot" "$campaign/evaluation" --verify \
  --expect-seal bfc6e36a0b9dc347e55d2e3c4906ac5c2f01df3c1ce1df39af2ad3a9b65c629f
```

[Level-0 instrument calibration](EXPERIMENT_INTERPRETATION_LEDGER.md) only.
The prior slice motivated this design; its outcomes are not used in these
counts. No Pythia, core, phase, winding, holonomy or model authority change.
