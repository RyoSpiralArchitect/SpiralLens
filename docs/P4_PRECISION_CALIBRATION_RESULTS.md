# How much of F4's separation limit comes from its error bound?

At injected distance 0.08 and raw noise σ=1e-5, changing only the F4
error bound changed the two-center decision in **64 of 64** fresh synthetic
cohorts. At distance 0.16 and σ=1e-4 it changed **none of 64**, even though
the separation interval narrowed. Sharpening also amplified false splits
when every background measurement shared an offset missing from the subject.

## Paired resolution with a matching background

The [registered protocol](P4_PRECISION_CALIBRATION_PLAN.md) fixes the two
primary contrasts below. Both readers and both bounds used the same raw
observations. “Two required” means the separation interval excludes zero
within the supported quadratic family. Both intervals were available in
64/64 cohorts in each contrast. Adding the subject-site check did not change
these nominal results.

| Distance | σ | Two required, baseline → sharp | Newly two / lost two | Median separation width, baseline → sharp |
| ---: | ---: | ---: | ---: | ---: |
| 0.08 | 1e-5 | 0 → 64 | 64 / 0 | 0.15617 → 0.06230 |
| 0.16 | 1e-4 | 0 → 0 | 0 / 0 | 0.45775 → 0.26794 |

Across the grid below, each cell gives the **baseline → sharp** count out of
64 cohorts for nominal F4 with the site check. The independent unit is the
cohort; rows reuse its geometry and noise draws.

| Raw σ | Distance 0.08 | Distance 0.12 | Distance 0.16 |
| ---: | ---: | ---: | ---: |
| 0 | 64 → 64 | 64 → 64 | 64 → 64 |
| 1e-5 | 0 → 64 | 0 → 64 | 64 → 64 |
| 2e-5 | 0 → 0 | 0 → 64 | 0 → 64 |
| 4e-5 | 0 → 0 | 0 → 0 | 0 → 64 |
| 6e-5 | 0 → 0 | 0 → 0 | 0 → 17 |
| 8e-5 | 0 → 0 | 0 → 0 | 0 → 0 |
| 1e-4 | 0 → 0 | 0 → 0 | 0 → 0 |
| 1e-3 | 0 → 0 | 0 → 0 | 0 → 0 |

The reversed 0.16 pair gave 13/64 instead of 17/64 at 6e-5 under sharp
F4; the other seven levels matched. F2 was unchanged across all 24,576
paired policy comparisons. In the nominal sharp + site arm **per reader**,
all 2,560 quadratic midpoint and separation ranges covered their injections,
all 512 single-center readouts retained one, and all 512 zero controls
retained zero. All 512 dipoles were out of family and all 512 cubics
failed the held-out observation check.

## When an extra background measurement helps

Reference, witness and four external blank points may all share the same
5e-4 displacement. The new gate also measures the background with the
subject off at the 25 positions used for inference. At σ=1e-5 the table
gives single-center outcomes for sharp F4; F2 and baseline F4 gave the
same counts. Each row is a paired comparison on 64 cohorts.

| Background offset | External only: available / falsely split | External + subject-off: available / falsely split | Withheld by new gate |
| --- | ---: | ---: | ---: |
| None | 64 / 0 | 64 / 0 | 0 |
| Calibration channels only; subject-off represents subject-on | 64 / 64 | 0 / — | 64 |
| Subject-off shares the calibration offset; subject-on does not | 64 / 64 | 64 / 64 | 0 |

With zero noise the same-site check also rejected all 64 calibration-only
shifts and no aligned background. At σ=1e-4 it still rejected 64/64
such shifts using sharp F4, but 0/64 using baseline F4. At 1e-3 neither
policy detected the shift. A withheld range makes no center decision.

When the off-channel followed the offset, both checks always passed. Across
the eight levels the F4 false-split count **increased from 253/512 to
448/512** available single readouts. In the same arm the separation missed
the injection in 1,089/2,560 baseline and 2,168/2,560 sharp quadratic
ranges; none missed the midpoint. At σ=1e-4 alone, false splits went from
0/64 to 64/64. An independent noise draw for the off-channel is not
evidence that its underlying background transfers to the on-channel.

## Scope and reproduction

The five-role moment-error event covered all 64 cohorts in each of the
384 fixed σ/mode/fixture/policy cells, including withheld readouts. This
checks noisy moments against their own clean values; it does not test
absolute calibration. The 99% analytical lower bound is for a *specified*
condition under known iid Gaussian probe errors, a fixed clean probe design
and fixed projection. It is not a simultaneous guarantee across the grid
or a coverage guarantee under failed background transfer. This is synthetic
Level 0; no model observation, winding, phase, transition or verified core
was evaluated.

Protocol commit `b0a1ed8` preceded the run; execution commit `2832f69`
binds 225 source/configuration files. The 64 cohort files contain 98,304
paired readouts. New and historical panels both replayed byte-for-byte
on Python 3.13.13, NumPy 2.5.2 and SciPy 1.18.1. For the new panel:

- Summary SHA-256: `3e28b642bd5eaef48354638afb8216110036e09d454d7979b13f7596428a4d64`
- Manifest SHA-256: `d80a72a9bc78ca48b022c35d06975710ff7b6ef231c16382f34f0d283f55c591`
- Local run: `artifacts/p4-precision-20261202-jrwYgo/campaign/`; its manifest
  binds the inputs, summary and all uncompressed cohort payloads. To reproduce
  from the repository root in the documented environment, use a fresh target:

```sh
PYTHONPATH=src:scripts .venv/bin/python -m p4_precision_calibration.panel --output precision-panel
PYTHONPATH=src:scripts .venv/bin/python -m p4_precision_calibration.panel --verify precision-panel
```
