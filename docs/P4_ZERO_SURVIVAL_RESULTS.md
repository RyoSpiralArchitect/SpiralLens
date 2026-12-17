# What did an independent zero warning save, and what did it cost?

**Three wrong directions were prevented, at the cost of 25 correct gains
and three correct losses.** On 1,024 new synthetic cohorts the
[registered comparison](P4_ZERO_SURVIVAL_PLAN.md) was **not_supported**.
The warning did not meet the requirement of fewer wrong directions without
losing any correct gains or losses. No future zero readout was used to
issue a warning; none was removed from the final joint decision.

## Two forecasts on the same cohort

The [four-read constant pilot](P4_CONSTANT_REPEAT_RESULTS.md) supplied
the pair direction. A separate single-read nominal blank supplied the
zero forecast. The latter used independent noise for each of the five
roles, separate from both the pair pilot and the evaluation. It checked
whether zero was retained nominally and whether the measured constant
after subtracting the known displacement, c0−b, would remain inside
the original disk of radius rc0. All other nominal quantities stayed
fixed in this proxy. A warning could turn a direction into an abstention,
never flip it or supply a missing call.

The primary comparison is the forward pair from nominal to +b. The
independent evaluation used the same single-read observations for both
policies, with all gates, thresholds, the single and zero controls, and
center/separation checks unchanged. There were **388 gains, 145 losses,
186 qualifying at both settings and 305 qualifying at neither**. Each
direction is scored only if qualification actually switched; abstentions
remain in the gain and loss denominators.

| Policy | Called / 1,024 | Correct gains / 388 | Correct losses / 145 | Wrong directions / 533 switches |
| --- | ---: | ---: | ---: | ---: |
| Unscreened both4 | 504 | 274 | 46 | 20 |
| Same forecast with zero screen | 461 | 249 | 43 | 17 |

The 43 new abstentions comprise three wrong signs, 28 correct signs and
12 calls on unchanged cohorts (10 both, two neither). Another 34 warnings
fell on subjects where the pair sign was already withheld. Neither policy
met the separate absolute majority criterion in both directions.

The distinction between a pair loss and a joint loss matters. Of the 145
losses, 118 were pair-only, 26 zero-only, and one involved both. **All 20
original wrong calls** predicted gain when the pair continued to require
two centers but the zero control became unresolved. The screen removed
three of these 20. All three lost correct loss calls were pair-only.
For the secondary pair-only endpoint, the original interval sign matched
286/406 gains and 46/119 losses, with no opposite calls on switches.

## Did warnings identify the failing controls?

| Forecast for +b | Zero retained at both endpoints | Zero not retained at one or both |
| --- | ---: | ---: |
| Survive | 885 | 62 |
| Warn | 69 | 8 |

No zero forecast or evaluation was unavailable. Of 77 warnings, eight
coincided with one of 70 actual zero failures; 69 flagged retained controls.
Of those eight overlaps, only three prevented a wrong sign. A zero failure
need not cause a joint loss, and a baseline abstention cannot become a
saved error.

| Count | Observed | Expected for uniform selection of the same size |
| --- | ---: | ---: |
| Zero failures among 77 warnings on 1,024 cohorts | 8 | 5.26 |
| Wrong signs among 43 withheld calls out of 504 | 3 | 1.71 |
| Correct signs among those same 43 withheld calls | 28 | 27.30 |

These are arithmetic expectations, not a statistical test or a simulated
alternative. The last two rows use 504 original calls, **including unchanged
cohorts**, not 533 switches. The clean zero injection is identically zero
regardless of the latent pair geometry, and the two stages draw independent
noise. There is no cohort-specific persistent perturbation of the blank to
learn here. The differences from the uniform expectations do not establish
predictability on future noise draws. The independent warning is not adopted
as a replacement for the joint reader.

For a next experiment, distinguish a stable nuisance from measurement
noise: introduce a separately registered, cohort-specific background
component that persists from pilot to evaluation, alongside an equal-scale
component redrawn between stages. Keep the zero reader blind to which
condition is used and compare warnings against the same withholding costs.
No such persistence was injected in this panel.

## Adverse observations and scope

For nominal, +b and −b, respectively, 0, 70 and 78 zero readouts were
unresolved. The 148 cases occupied 148 distinct cohorts. Each had only
the constant disk excluding zero. For the secondary negative command,
seven of 57 warnings overlapped the 78 failures. Both background gates
admitted all cohorts at all settings. There were two single false splits
(20194 at +b and 20741 at −b). Midpoint coverage was 9,216/9,216 and
separation coverage 9,213/9,216; the two singles and the forward pair
in 20741 at −b missed separation. The diagonal channel exceeded its budget
in 20756 at all settings. All remained in the analysis.

[Level-0 synthetic instrumentation only](EXPERIMENT_INTERPRETATION_LEDGER.md).
The parent observations motivated the question but enter no counts.
No change in model, topology, phase or scientific authority.

## Records and verification

The [chronology](data/p4_zero_survival/history.json) preserves the
registration (`231361c`), source freeze (`e08c187`),
[pilot seal](data/p4_zero_survival/pilot/seal.json) (`d5e6505`) and
[shared evaluation](data/p4_zero_survival/evaluation/manifest.json)
(`5154bad`). The seal was verified on the remote branch before evaluation.
There were 2,048 signed zero predictions, 8,192 subject decisions per policy
and 12,288 evaluation rows. Only the 1,024 cohorts are independent units.
The [summary](data/p4_zero_survival/evaluation/summary.json) retains the
event-by-call tables, zero outcomes, coverage and secondary contrasts.

Audit the Git history and count archived rows without new draws:

```sh
.venv/bin/python -I -B .github/scripts/check_p4_blind_direction_sources.py --zero-survival
.venv/bin/python -m pytest -q tests/test_p4_zero_survival_published.py
```

For byte-exact replay on the [recorded stack](data/p4_zero_survival/pilot/inputs.json):

```sh
export PYTHONPATH=src:scripts
campaign=docs/data/p4_zero_survival
.venv/bin/python -m p4_zero_survival.panel seal "$campaign/pilot" --verify
.venv/bin/python -m p4_zero_survival.panel evaluate "$campaign/pilot" "$campaign/evaluation" --verify \
  --expect-seal 37a3fe67d7708b4a4f03eee9850afda7eee84dd64f0f3a588a91c94dfb075824
```
