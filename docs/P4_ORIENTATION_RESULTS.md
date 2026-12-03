# Which switches does the direction of background drift predict?

At fixed background displacement 125e-6, rotating the offset from opposed
to aligned with the forward pair's quadratic coefficient changed the joint
two-center count from **0/64 to 58/64** on identical synthetic subjects.
In a separate fixed-laboratory-direction contrast on the same 64 new cohorts,
the preregistered sign correctly identified **27/27 gains and 4/6 losses**.
The two wrong predictions matter: the two-center reader responded as
predicted there, but a zero control no longer retained zero. The geometric
predictor describes the apparent separation, not the validity of every
accompanying control.

## One shift size, eight directions

The [registration](P4_ORIENTATION_PLAN.md) fixes the pair distance at 0.16,
raw σ at 60e-6 and the off-channel fully following the shared calibration
shift. The physical offset is identical for all four fixtures in each state.
Angles in the table are measured relative to **twice** the forward pair's
axis angle; only the background changes. Each column contains the same 64
cohorts. A joint detection requires both background checks, a two-center
pair, a retained single and zero, and coverage of the injected midpoint
and separation for both quadratic fixtures in the same cohort.

| Relative coefficient angle | 0° | 45° | 90° | 135° | 180° | 225° | 270° | 315° |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Forward pair: two required | 64 | 64 | 64 | 0 | 0 | 0 | 64 | 64 |
| Forward joint | 58 | 59 | 58 | 0 | 0 | 0 | 62 | 58 |
| Zero retained | 58 | 59 | 58 | 58 | 59 | 61 | 62 | 58 |
| Conjugated pair: two required | 34 | 35 | 39 | 37 | 48 | 41 | 38 | 31 |
| Conjugated joint | 29 | 32 | 36 | 34 | 43 | 39 | 37 | 29 |

For the primary 180°→0° contrast, 58 gained, none lost, none qualified in
both states and six qualified in neither. This confirms the predicted
ordering on this panel. The reverse branch sees the same shift, not one
realigned to its conjugated coefficient; those counts are a secondary
check. With no shift the forward and reverse joint counts were 17 and 21.

## Forecast on a fixed laboratory angle

At laboratory angle π/7 the relative direction varies with each injected
pair. The predeclared sign of the change in squared discriminant magnitude
predicts the direction of a switch **if a switch occurs**. This is not a
classifier of all 64 cohorts. A gain/loss compares the same subject against
its own no-shift result; the earlier study's cohorts are not reused.

| Nominal → fixed lab | Gained (predicted correctly) | Lost (predicted correctly) | Qualified in both | Qualified in neither |
| --- | ---: | ---: | ---: | ---: |
| Forward, joint | 27 (27) | 6 (4) | 11 | 20 |
| Forward, pair decision alone | 27 (27) | 4 (4) | 13 | 20 |
| Conjugated, joint | 19 (19) | 10 (7) | 11 | 24 |
| Conjugated, pair decision alone | 20 (20) | 7 (7) | 14 | 23 |

Forward joint went from 17 to 38. The empirical primary criterion (a majority
correct for gains and separately for losses) was met. There were 31 unchanged
cohorts and no sign abstentions. Six losses are too few to establish a
population accuracy. In the lab condition four zero readouts reported
unresolved curvature; that is neither a retained zero nor a false split.
Across all ten settings no injected single falsely split, no midpoint or
separation missed on the 1,920 scored quadratic records, and no five-role
F4 noise budget was exceeded. Both gates admitted all 64 at every setting.
These observations do not certify background transfer: the off-channel
deliberately shares the offset in all shifted settings.

## Records and reproduction

Protocol commit `3de707a`; implementation commit `0f2dd33`. The complete
[campaign](data/p4_orientation/) contains 64 cohort records (2,560 fixture
rows), [inputs and source hashes](data/p4_orientation/inputs.json),
[counts and sign tables](data/p4_orientation/summary.json), and the
[manifest](data/p4_orientation/manifest.json). Each decompressed JSONL line
is one cohort's 40 scored records, including the raw channel digests, seals,
intervals and truth scores. It does not contain the underlying probe arrays.
Read these records directly to audit the paired counts without redrawing
noise; regenerate the raw acquisitions to replay the underlying inference.

- Manifest SHA-256: `eccd25f6378cac133bcafccd140d1f14c8975e2b9876d32726e7f97323335f78`
- Compressed cohort records: `748c665cdd682814d24a25106fcc0fa1acbc1afb88133f4493c57b061f5a2ea3`
- Summary: `8c5defa885eeec965e7c00e3181af8a79cb7b3da25cc7574c230d4be829b71ac`

Generation and byte-exact replay used Python 3.13.13, NumPy 2.5.2 and
SciPy 1.18.1 on macOS arm64. From the repository root:

```sh
PYTHONPATH=src:scripts .venv/bin/python -m p4_orientation.panel --verify docs/data/p4_orientation
.venv/bin/python -m pytest -q tests/test_p4_orientation_published.py
.venv/bin/python -I -B .github/scripts/check_p4_orientation_sources.py
```

Exact regeneration requires the acquisition sources. Independently of changes
to the current source tree, the published-record test verifies artifact bytes
and retallies the saved rows; the last command verifies all 233 source hashes
against Git objects from the acquisition commit (requires that Git history).

The registered sample is 64 independent synthetic cohorts, not 640 or 2,560
independent replications. The angle is known in the generator, not inferred
from observations. This is a Level-0 calibration of an instrument in one
noise/amplitude slice, not a detection of model phase, winding or cores.
