# Center resolution under raw-probe noise

On 2026-12-02, 32 prospectively selected synthetic cohorts completed the
[raw-probe panel](P4_RAW_PROBE_PLAN.md). F2 retained the ability to resolve
closely spaced centers over a wider part of the tested noise grid. At
distance 0.16 and noise standard deviation 1e-4, F2 required two centers in
31 of 32 cohorts. F4 retained the single-center alternative in all 32.

The noise was applied to each raw 3-vector before computing the projected
mean (F2) or the centered covariance components (F4). Each acquisition used
128 probes per position. The F4 error radius depends on the observed spread
of the centered probes. All six levels used the same rule and one geometry
and four independent noise draws per cohort. Results below apply to this
reader, these bounds, strength 0.10, and the fixed xy measurement frame.

## Two-center decisions with an aligned background

Each entry gives the number of cohorts requiring two centers out of 32.
The zero, 1e-9 and 1e-7 rows have identical counts. The distance-0.16
reversed-orientation control had the same counts as its positive counterpart
at every tested noise level.

| Raw noise σ | F2, distance 0.08 | F4, distance 0.08 | F2, distance 0.16 | F4, distance 0.16 |
| --- | ---: | ---: | ---: | ---: |
| 0 | 32 | 32 | 32 | 32 |
| 1e-9 | 32 | 32 | 32 | 32 |
| 1e-7 | 32 | 32 | 32 | 32 |
| 1e-5 | 32 | 0 | 32 | 32 |
| 1e-4 | 0 | 0 | 31 | 0 |
| 1e-3 | 0 | 0 | 0 | 0 |

The nominal arm contains 2,688 paired readouts. Center and separation
ranges contained their injected values in all 1,536 quadratic readouts,
including all 384 singles. All 384 zero controls retained zero, all 384
dipoles failed the supported family check and all 384 cubics failed the
held-out observation check. Across evaluation points the largest realized
moment error divided by its radius was 0.790 for F2 and 0.207 for F4.
F4's larger slack leaves room to investigate how much of its resolution loss
arises from conservative covariance propagation.

## What the four background checks detected

We fitted a background witness on a five-point cross and compared its
predictions with four independently measured diagonal blanks. Each
background-transfer decision is counted once per cohort and hypothesis.
Fixtures share that decision.

| Source of offset | Raw noise σ | F2 transfer passed / 32 | F4 transfer passed / 32 |
| --- | --- | ---: | ---: |
| Witness alone | 0, 1e-9, 1e-7 and 1e-5, each | 0 | 0 |
| Witness alone | 1e-4 | 0 | 32 |
| Witness alone | 1e-3 | 32 | 32 |
| All three background acquisitions share offset | Every level | 32 | 32 |

The shifted channels measure a fixed 5e-4 displacement. With the shift
confined to the witness, 2,016 paired records withheld inference. At higher
noise the four blanks were compatible with the displaced witness within
the wider budgets. All 384 available quadratic ranges in this arm covered
the center and separation.

When every background channel shared the shift and the subject's background
stayed nominal, all checks passed. At σ=1e-5 each reader falsely split the
single center in **32/32 cohorts**. Across the six levels, all 1,536
quadratic ranges covered the midpoint, while 1,152 missed the separation.
This identifies a specific measurement requirement for further work:
background agreement needs an independent link to the background at the
subject. A longer repeat series on the same shifted calibration channels
preserves their common offset.

## Scope and replay

The Gaussian calculation assumes known per-component σ and iid errors within
each raw acquisition. Each of four acquisitions receives a tail allocation
of 0.0025. The resulting 0.99 lower bound concerns the raw noise event for
a specified cohort and condition. Center/separation interpretation also
requires the assumed background and quadratic family. The unit of independent
replication here is the cohort. Fixtures, hypotheses, stress conditions and
noise levels reuse draws within each cohort. The deterministic RMS variant
was also exercised with common shifts and concentrated perturbations in tests.

The specification commit is `f65fc4e`. Execution-source commit `9782936`
includes the bounds, transfer check and runner. The full 8,064-row canonical
report, with 220 source/configuration bindings, is 8,347,681 bytes.
Byte-for-byte regeneration passed with Python 3.13.13, NumPy 2.5.2 and
SciPy 1.18.1. Its SHA-256 is
`06c8d2e5714921a9e3d9430cddaa802ee9c6cb27d7ccae771404d412d71b115f`.
The local artifact is `artifacts/p4-raw-20261202-K1NYqc/panel.json`
with a sibling attempt journal covering all 32 cohorts. In the documented
environment, run from the repository root with a fresh output name:

```sh
PYTHONPATH=src:scripts .venv/bin/python -m p4_raw_probe.panel --output panel.json
PYTHONPATH=src:scripts .venv/bin/python -m p4_raw_probe.panel --verify panel.json
```

Local P4 and generated-view regression testing passed 1,203 tests. The
eight CUDA-specific tests were skipped on the CPU host. The 45 new tests
cover propagation, transfer and the panel's paired record accounting.

Scientific interpretation stays at synthetic Level 0. Real-model witness
transfer and the model-field observables each require their own measurements.
