# A failed blank at 36 still separates first-split risks at 48

**The difference survived a full measurement-noise redraw.** In the
primary +b comparison the risk gap was 28.38 percentage points with
carried noise and 29.18 points with fresh noise. The gap is not a safety
certificate: among previously quiet paths, fresh noise increased false
splits from 2 to 28 out of 2,401. Only the screen that also checked the
blank in the same 48 acquisition met the [registered](P4_NOISE_RENEWAL_PLAN.md)
development targets. It kept just over half of the paths at risk.

## One history, two measurements

A split means the reader required two centers (`lower > 0`) on an injected
single (double root). A retained blank means `zero_not_excluded` on the
zero fixture after both transfer checks. The two are distinct readouts.
Of 4,096 independent new cohorts (24100–28195), each contributed one
geometry and one background direction. The signs, fixtures and arms are
paired; none increases n. Radii are in units of 10⁻⁶, **not time**.

At 0, 3, 6, 9, 12, 18, 24, 36 a split ever observed removed that path
from the first-split comparison, even on recovery. There were 367 such
paths per sign (not necessarily the same IDs). All 4,096 still received
both 48 measurements. Before either was acquired we sealed the remaining
3,729 per sign and their **observed signed** blank groups at 36. The
independent nominal pilot was not the grouping variable.

At 48 all five streams (reference, witness, diagonal, subject and off)
were either reused or independently redrawn together, with no change
to background direction, geometry, command, raw noise scale, F4 reader,
thresholds or controls. Within an arm, **all four fixtures and commands
share draws**. A blank failure at 48 never removes a primary observation.
There were no missing prefix singles, group assignments, endpoint readouts
or transfer vetoes.

## Registered first-split comparison

Risks and individual two-sided 95% exact intervals are percentages.
Gaps are failed minus retained, in percentage points. The +b decision
uses simultaneous lower bounds (four one-sided exact component bounds,
.05/4 each). Both groups exceeded 200; **both +b lower bounds exceed
zero**. The −b comparison is diagnostic only.

| Sign / noise at 48 | Failed blank at 36 | Retained blank at 36 | Gap | Lower |
| --- | ---: | ---: | ---: | ---: |
| +b carried | 378/1,328 · 28.46 [26.05,30.97] | 2/2,401 · 0.08 [0.01,0.30] | 28.38 | 25.38 |
| +b fresh | 403/1,328 · 30.35 [27.88,32.90] | 28/2,401 · 1.17 [0.78,1.68] | 29.18 | 25.78 |
| −b carried | 366/1,391 · 26.31 [24.01,28.71] | 2/2,338 · 0.09 [0.01,0.31] | 26.23 | 23.35 |
| −b fresh | 371/1,391 · 26.67 [24.36,29.08] | 47/2,338 · 2.01 [1.48,2.66] | 24.66 | 21.28 |

The paired gap change was +0.80 points (+b) and −1.57 (−b). These
are descriptive, **not** an equivalence test. Which paths split changed
substantially even when the group gap moved little:

| Sign / 36 blank | Neither split | Carried only | Fresh only | Both split |
| --- | ---: | ---: | ---: | ---: |
| +b failed | 776 | 149 | 174 | 229 |
| +b retained | 2,373 | 0 | 26 | 2 |
| −b failed | 867 | 153 | 158 | 213 |
| −b retained | 2,291 | 0 | 45 | 2 |

In ID order the +b fresh split counts were 183/650 vs 17/1,202 in the
first half and 220/678 vs 11/1,199 in the second. The [full summary](data/p4_noise_renewal/evaluation/summary.json)
retains both halves, all 3×3 tables including unknowns, all commands and
both pair orientations.

## Registered development targets: fresh arm only

These targets apply to this single synthetic stress: P128, sharp F4,
sigma 60 × 10⁻⁶, strength .10, separation .16, fixed direction, ±b
of magnitude 125 × 10⁻⁶. The first row uses only the retained 36
group. The five live rows also require the signed blank to be retained
at 48 with both gates open. Neither pair nor the single's answer at
48 is used to admit a path. Any missed or missing midpoint or separation
across the single and two pairs is **one** path-level interval failure.

Entries are **count; ordinary / simultaneous limit (%)**. The first
limit is one-sided 95%; the second is a one-sided exact bound with tail
.05/12 (family coverage at least 95% across both signs and all six rows).
Compare unrounded bounds. These limits concern conditional event rates,
not confidence regions for the raw observations.

| Metric | Required | +b | −b |
| --- | ---: | ---: | ---: |
| 36 only: false split | upper ≤1% | 28/2,401; 1.595 / 1.875 | 47/2,338; 2.556 / 2.906 |
| Live: kept per at-risk | lower ≥50% | 2,103/3,729; 55.04 / 54.23 | 2,044/3,729; 53.46 / 52.64 |
| Live: false split | upper ≤1% | 0/2,103; 0.142 / 0.260 | 0/2,044; 0.146 / 0.268 |
| Live: interval failure | upper ≤1% | 0/2,103; 0.142 / 0.260 | 0/2,044; 0.146 / 0.268 |
| Live: forward pair requires two | lower ≥50% | 1,212/2,103; 55.83 / 54.75 | 1,191/2,044; 56.44 / 55.35 |
| Live: reverse pair requires two | lower ≥50% | 1,212/2,103; 55.83 / 54.75 | 1,206/2,044; 57.18 / 56.09 |

**36 alone: not met. With live blank: met on both signs.** No zero-event
row implies zero true risk. The instrument pays for this performance:

| Sign | Kept / at-risk | Withheld | Joint forward / reverse per at-risk | Two calls outside (F / R) |
| --- | ---: | ---: | ---: | ---: |
| +b | 56.40% | 1,626 | 1,212 / 1,212 (32.50% / 32.50%) | 1,022 / 1,018 |
| −b | 54.81% | 1,685 | 1,191 / 1,206 (31.94% / 32.34%) | 1,059 / 1,088 |

Joint yield requires the single and blank controls, a two-required
pair and coverage for the single and that pair. The denominator includes
all withheld at-risk paths. Outside counts are raw two-required answers
on true pairs, **not** necessarily covered or jointly qualified. Do not
add orientations. The at-risk definition uses a known synthetic single
through 36: this is not a deployment rule for an unknown subject.

## Controls and failures, including cases not admitted

For the independent nominal blank pilot at 36, a false warning here
means warning with no first split at 48. It does not mean a lost pair
call. No new sign rule was tested.

| At-risk sign / noise | Warnings | Hits | False warnings | Missed splits | Splits with failed 48 blank / splits |
| --- | ---: | ---: | ---: | ---: | ---: |
| +b carried | 1,347 | 358 | 989 | 22 | 380/380 |
| +b fresh | 1,347 | 393 | 954 | 38 | 431/431 |
| −b carried | 1,396 | 345 | 1,051 | 23 | 368/368 |
| −b fresh | 1,396 | 385 | 1,011 | 33 | 418/418 |

The converse fails: at fresh 48 the signed blank failed **without**
a new split on 1,097 (+b) and 1,158 (−b) at-risk paths.

Across **all 4,096** at 48 (no history or live selection), the nominal
command retained every blank and never split a single. Compare the
signed stresses below. The joint columns apply the original same-cell
joint rule without an additional 36 filter. No midpoint miss occurred.

| Noise / command | Blank retained | False splits | Pair separation misses F / R | Joint F / R |
| --- | ---: | ---: | ---: | ---: |
| Carried nominal | 4,096 | 0 | 0 / 0 | 2,019 / 1,958 |
| Carried +b | 2,203 | 746 | 123 / 118 | 1,265 / 1,259 |
| Carried −b | 2,158 | 735 | 132 / 129 | 1,268 / 1,273 |
| Fresh nominal | 4,096 | 0 | 0 / 0 | 1,998 / 1,982 |
| Fresh +b | 2,207 | 740 | 127 / 121 | 1,276 / 1,269 |
| Fresh −b | 2,158 | 720 | 126 / 123 | 1,254 / 1,274 |

Role budget misses in reference / witness / diagonal / on / off order
were 1 / 2 / 3 / 2 / 2 carried, 1 / 3 / 2 / 1 / 1 fresh, identical across
commands and fixtures by common noise. Those paths remained in the
analysis. Even among live-kept paths 6 (+b) and 2 (−b) had a role miss;
interval coverage does not certify the raw budget.

## Exploratory only: is a separate blank interchangeable?

After opening outcomes, [swap only the 48 blank decision](../scripts/p4_audits/endpoint_coupling.py)
across arms on the same cohort and sign. The single and both pairs stay
fixed. No new draws, readout or change to a registered endpoint. Counts
are false splits / paths kept by the indicated blank.

| Target and population | Same read | Other read |
| --- | ---: | ---: |
| Fresh +b, prior retained at risk | 0/2,103 | 11/2,202 |
| Fresh −b, prior retained at risk | 0/2,044 | 16/2,157 |
| Fresh +b, all 4,096 | 0/2,207 | 11/2,203 |
| Fresh −b, all 4,096 | 0/2,158 | 16/2,158 |
| Carried +b, all 4,096 | 0/2,203 | 15/2,207 |
| Carried −b, all 4,096 | 0/2,158 | 12/2,158 |

In the first two rows the other read shares noise with history. The
all-path rows remove historical conditioning and count endpoint splits,
not first splits. The swap changes which paths pass and simultaneously
changes the blank's background and subject noise. It does **not** identify
a responsible channel, or prove a separate read exceeds a 1% population
risk. It shows why the same-read result cannot be assigned to an arbitrary
blank. In particular, it is not evidence that independent subject noise
with shared reference channels will work.

Conversely, in the at-risk **failed** 36 group the fresh 48 blank
recovered on 98 (+b) and 109 (−b) paths, with no split or interval failure
there. Those paths contained 61/56 and 59/64 forward/reverse detections.
This is a reason to measure the cost of the earlier screen on a new panel,
not permission to remove it.

### Exploratory directions: where is a reading actually available?

The live result is **not uniform over directions**. Stratify the fresh
arm by the unsigned angle between the known background displacement and
the signed command. Use the angle **only** to audit the archive. Columns
show first splits (before the live check) and paths kept by both blanks,
each over the same at-risk denominator within the band. Bands include
the lower edge, exclude the upper edge except for 180°. No bin was a
registered target or a predictor input.

| Angle | +b split | +b kept | −b split | −b kept |
| --- | ---: | ---: | ---: | ---: |
| 0–30° | 219/487 | 0/487 | 222/485 | 0/485 |
| 30–60° | 158/546 | 1/546 | 138/559 | 1/559 |
| 60–90° | 51/625 | 111/625 | 56/662 | 93/662 |
| 90–120° | 3/686 | 606/686 | 2/658 | 585/658 |
| 120–150° | 0/679 | 679/679 | 0/664 | 664/664 |
| 150–180° | 0/706 | 706/706 | 0/701 | 701/701 |

The offset and command add as vectors. Their resultant at 48 ranges
from 77 to 173 × 10⁻⁶. This gives a reason to audit directional support:
an empty kept set is **not** a zero error rate. A group difference need
not persist within a direction stratum.

### Exploratory complementarity, not sign selection

Separately start from **all 4,096 IDs**, with no prior single, target
answer or angle requirement. For each sign check just the measured
blank at 36 and that sign's fresh blank at 48. Keep the same witness
and site gates. Count availability first, then inspect target answers.
These are not the registered at-risk populations: one additional +b
path qualifies despite an earlier split.

| Signs with both blanks retained | IDs | Forward two | Reverse two |
| --- | ---: | ---: | ---: |
| +b only | 1,970 | 1,126 | 1,129 |
| −b only | 1,910 | 1,110 | 1,130 |
| Both | 134 | 35 on both; 97 disagree | 25 on both; 109 disagree |
| Neither | 82 | unavailable | unavailable |

The 60–120° band relative to +b contained all 82 cases with neither
sign available and 132 of the 134 cases with both available. Exactly
one sign was available on 3,880/4,096 (94.73%). On those unique reads
the single never split, no interval failed, and 2,236 forward and
2,259 reverse pairs required two. On the 134 with both signs available,
two forward pairs and no reverse pair were unresolved on both signs.
Counting a success whenever either sign finds two would exploit the
outcome. Neither a sign router nor a new threshold is adopted. The signs
share noise and measure different commands: availability of the opposite
command cannot recover a missing answer at the requested command.

These observations motivate a separately registered test, with blank
decisions locked before the target answers. Keep both/neither visible,
include the cost of both command reads, and test independent blank noise.
No extra cohorts were drawn.

### Exploratory resolution: what does a covered interval exclude?

Return to the registered **at-risk, live-kept, fresh** subsets (no sign
selection). On true singles all 2,103 (+b) and 2,044 (−b) reported
separation intervals contain **both 0 and 0.16**. The smallest upper
endpoint is 0.1824 and 0.1822 respectively. A retained single is not a
positive identification of one center: even the injected pair spacing
cannot be ruled out using that interval alone.

On true pairs of separation 0.16, restrict this width diagnostic to the
two-required answers. Width means upper minus lower for each pair.

| Sign / orientation | Two required | Median midpoint radius | Median separation width | Also includes 0.12 | Also includes 0.20 |
| --- | ---: | ---: | ---: | ---: | ---: |
| +b forward | 1,212 | 0.00271 | 0.15274 | 978 | 1,212 |
| +b reverse | 1,212 | 0.00271 | 0.15374 | 959 | 1,212 |
| −b forward | 1,191 | 0.00270 | 0.15321 | 927 | 1,191 |
| −b reverse | 1,206 | 0.00270 | 0.15340 | 955 | 1,206 |

The two comparison distances are **ruler marks**, not additional
injections or a test of accuracy at those spacings. An interval containing
a value does not imply that every other constraint permits it. The result
supports an asymmetric readout (sometimes excluding zero), not a precise
distance estimate or a binary one-versus-two classifier. Do not equate
the midpoint radius with uncertainty in each center separately.

## Prefix coverage supplement

Review after `68c5ca1` found that the sealed prefix's `misses` reports
**role-budget failures only**. The [retrospective supplement](data/p4_noise_renewal/prefix_coverage.jsonl.gz)
is a separate replay, not an additional prediction or a replacement seal.
Every one of 32,768 complete cells matched its pre-endpoint digest before
projection to per-fixture status, midpoint radius, separation bounds, and
both coverage flags. Zero rows have no applicable interval. No endpoint,
new seed, regrouping or changed decision entered this reconstruction.

Across 294,912 nonzero rows, all midpoints were covered. Separation failed
1,205 times for singles, 167 forward and 197 reverse; **1,567 of 1,569**
failures had every role within budget. These are repeated observations
over eight radii and three commands, not independent cohorts. Raw budget
coverage cannot substitute for coverage of the injected spacing.

## Research reuse and evidence

The internal [counting component](../scripts/p4_noise_renewal/reliability.py)
takes existing observations, not model data. `contrast` consumes one
(36 group, carried single, fresh single) tuple per at-risk ID.
`envelope` consumes a fresh outcome record per at-risk ID, per sign.
The [pairing layer](../scripts/p4_noise_renewal/panel.py) checks identity,
command, displacement, stream reuse and history; callers must not
supply duplicate IDs as independent rows or prefilter by the endpoint.
Unknown outcomes block qualification. These functions do not authorize a
routing policy, sensor specification or public API.

[History](data/p4_noise_renewal/history.json): registration `6c31b99` →
source freeze `d9200fa` → [prefix seal](data/p4_noise_renewal/pilot/seal.json)
`99401c4` → [evaluation](data/p4_noise_renewal/evaluation/manifest.json)
`4de22be`. The remote prefix commit and three blobs were verified
before measuring either endpoint. The prefix stores control records,
role misses and full-cell digests for 393,216 observations; the endpoint
stores all 98,304 rows. Four workers acquired each stage, and three
reproduced both stages byte for byte on the [recorded stack](data/p4_noise_renewal/pilot/inputs.json).

Archive-only audit, independent recount and exploratory swap:

```sh
.venv/bin/python -I -B .github/scripts/check_p4_blind_direction_sources.py --noise-renewal
.venv/bin/python -m pytest -q tests/test_p4_noise_renewal_published.py tests/test_p4_renewal_audits.py::test_seal_matched_supplement
.venv/bin/python -I -B scripts/p4_audits/endpoint_coupling.py
```

Exact verification (no new cohort, does not write the archive):

```sh
export PYTHONPATH=src:scripts
panel_dir=docs/data/p4_noise_renewal
.venv/bin/python -m p4_noise_renewal.panel seal "$panel_dir/pilot" --workers 3 --verify
.venv/bin/python -m p4_noise_renewal.panel evaluate "$panel_dir/pilot" "$panel_dir/evaluation" --workers 3 --verify \
  --expect-seal 001520492aa30daa7e998923a47913b0ec990b4e6d275fbd70ad45fef8470b80
.venv/bin/python -m p4_audits.prefix_coverage --workers 3 --verify
```

Level 0 synthetic calibration only. No adoption of a sign predictor,
real-model result, evidence for phase, transition, holonomy, winding,
order parameter or verified core. No change to D7/D8, Pythia, LIB-L0,
package exports, release or scientific authority.
