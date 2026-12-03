# Separating real pair resolution from background-induced splits

At distance 0.16 and σ=6e-5, a common background displacement could make
the sharp F4 reader report two centers in **64/64 injected pairs while
also splitting 64/64 injected singles**. At zero displacement the same
reader on the same draws distinguished **29/64** pairs with their controls
and injected intervals intact. The informative outcome is the conjunction,
not the pair detection count alone.

The [registered design](P4_TRANSFER_FRONTIER_PLAN.md) uses 64 new synthetic
cohorts, known iid Gaussian probe errors, four fixtures, and a fixed-direction
coordinate shift. [All 279 cells (CSV)](data/p4_transfer_frontier_cells.csv)
are included. Each cell has 64 independent cohorts; neighboring cells and
fixtures reuse draws. “Joint” requires admission, two for the injected pair,
one retained for the single, zero retained for the zero control, and coverage
of the injected **midpoint and separation** for both the pair and the single
in that same cohort. It does not imply individual root coverage.

## Aligned background: the noise band

| Raw σ (×1e-6) | 40 | 45 | 50 | 55 | 60 | 65 | 70 | 75 | 80 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Forward joint / 64 | 64 | 64 | 62 | 50 | 29 | 8 | 2 | 0 | 0 |
| Reversed joint / 64 | 64 | 64 | 61 | 46 | 20 | 8 | 2 | 0 | 0 |

In every aligned cell 64/64 passed both background checks, retained the
single and zero, and had no midpoint or separation misses on scored fixtures
(1,728 quadratic readouts in total). At σ=6e-5 the earlier cohorts gave 17/64
forward two-center decisions; these new cohorts gave 29/64. These are two
samples at one setting, not a change in reader or a gain from calibration.

## When the off measurement shares the calibration shift

At σ=6e-5, the following table keeps the subject-on background fixed.
Calibration and the off-channel move together. All 64 cohorts pass both
checks in every row. Displacement is a coordinate displacement (not raw
probe noise σ). Each decision column counts cohorts out of the same 64.

| Displacement (×1e-6) | Forward pair requires two | Single falsely split | Zero retained | Forward joint | Reversed joint |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 29 | 0 | 64 | 29 | 20 |
| 15.625 | 34 | 0 | 64 | 34 | 26 |
| 31.25 | 35 | 0 | 64 | 35 | 30 |
| 62.5 | 36 | 0 | 64 | 36 | 37 |
| 125 | 42 | 0 | 63 | 41 | 41 |
| 250 | 50 | 64 | 0 | 0 | 0 |
| 500 | 64 | 64 | 0 | 0 | 0 |

At 125 × 1e-6, the forward joint count rose from 29 to 41, but this was
not a uniform gain: **22 newly qualified, 10 lost qualification, 19
qualified in both settings, and 13 in neither** (secondary paired check).
One zero control returned unresolved curvature. At 250 and 500 × 1e-6
all zero controls returned unresolved curvature, distinct from detecting
two. Forward separation missed its injected value in 31/64 and 62/64
respectively; the midpoint missed in 0/64 at both. Neither 125 nor 250
is an inferred physical safety threshold.

## What the background check can see

At calibration displacement A, the off-to-on displacement is f × A and
the displacement visible between calibration and off is (1−f) × A.
Increasing f changes which cohorts the gate admits; it cannot repair an
admitted estimate. At σ=6e-5:

| Calibration displacement (×1e-6) | Off follows: 0%, 25%, 50%, 75%, 100% | Forward joint in the same order |
| ---: | --- | --- |
| 125 | Admitted: 0, 2, 62, 64, 64 | 0, 2, 40, 41, 41 |
| 250 | Admitted: 0, 0, 0, 62, 64 | 0, 0, 0, 0, 0 |
| 500 | Admitted: 0, 0, 0, 0, 64 | 0, 0, 0, 0, 0 |

At the full 500 × 1e-6 shift, the external-only comparator split all 64
singles regardless of f. With the site check and f=0 or 50%, all 64
decisions were withheld (no false-split rate among admissions is defined).
With f=100% both checks passed all 64 false splits. Across the full grid
the external check passed every cohort; the combined gate withheld everyone
in 73 cells and admitted only a subset in 32. None of those cells was dropped.

## A retained noise-budget miss

In each of the 279 settings, the measured F4 moment errors fit all five
role budgets across the four fixtures in **63/64** cohorts. Cohort **15118**
exceeded the subject-on bound; the other four roles had no misses. Its
same standardized on-noise draw was reused across all settings and fixtures:
1,116 flagged records, including 324 vetoes, are one affected independent
cohort. It remains in every denominator. This does not negate the conditional
99% probability bound for a fixed fixture/setting or verify transfer of the
off measurement to the subject. Even when the raw-error bound held, common
calibration bias could invalidate the separation interval.

## Provenance

Plan commit `1c72b99`; execution commit `0ffd713`. 71,424 records =
64 cohorts × 9 noise levels × 31 displacement/follow states × 4 fixtures.
The manifest binds the 64 blocks, inputs with 229 source/configuration hashes,
summary JSON and grid CSV. A separate tally from the stored blocks reproduced
all 279 cells. Exact-environment replay: Python 3.13.13, NumPy 2.5.2 and
SciPy 1.18.1. SHA-256:

- Manifest: `6ea612c357a82a22c5868ac6e72773067eebfe93b4d0b646c25a2a3224050b59`
- Summary: `e925754d5c17941a439480a6aaa9fa5e4dcd31567fcedbcded39fdb721b9bda9`
- Published CSV: `6a3546245a0df4ffe54774d2f18ec55fac013ac6c430bdbb40e5544b7f3918e4`

Local run: `artifacts/p4-transfer-frontier-m0DS5X/campaign/`. From the
repository root, using a fresh path:

```sh
PYTHONPATH=src:scripts .venv/bin/python -m p4_transfer_frontier.panel --output frontier
PYTHONPATH=src:scripts .venv/bin/python -m p4_transfer_frontier.panel --verify frontier
cmp frontier/cells.csv docs/data/p4_transfer_frontier_cells.csv
```

Scope is synthetic Level 0: one direction of common shift, one injected
distance/strength and the existing quadratic reader. No model data, phase,
transition, winding, holonomy, order parameter or verified core was evaluated.
