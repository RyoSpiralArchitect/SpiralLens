# A separate zero control: overall limits met, direction still matters

**Level 0 · 2026-12-27 JST · [registration](P4_BLANK_FACTORIAL_PLAN.md).**
On 8,192 new synthetic IDs, all four noise couplings met the aggregate
development limits on both signs. This includes a fully independent
blank at 48. It does **not** mean that all directions are readable or
that sharing noise has no effect.

## One target measurement, four blank decisions

Keep the [36 → 48 stress](P4_NOISE_RENEWAL_RESULTS.md), gates, reader,
geometry and command fixed. Within an ID, 48 has one new target read per
fixture and command, independent of history. Pair four zero controls
against that same read. S shares the target's random draw; I takes a
second draw independent of both target and history. First letter = on
(subject noise); second = background block (reference, witness, diagonal,
off). The zero always has zero signal. SS shares both, IS changes on
only, SI changes background only and II shares neither. The same
replacement is used wherever I appears. These are **not four samples**.

The signed risk set retained the single at every radius through 36:
7,488 +b and 7,464 −b. Earlier splits excluded 704 and 728 from this
first-split question, not from acquisition. Of those at risk, the
measured 36 blank passed for 4,771 and 4,761. Without checking again at
48, 89/4,771 and 87/4,761 had first false splits. No missing signed
groups, transfer vetoes or unknown target outcomes occurred.

## Primary: an increase was not established

In the same **4,771 +b prior passes**, changing only on noise (SS → IS)
admitted five new false splits and prevented none. Neither admitted
one in 4,766 cases; both admitted one in zero cases. Difference
+5/4,771 = +0.105 percentage points. The one-sided paired exact
p = 1/32 = **.03125**, above the registered .025. No claim of an
increase, equivalence or interchangeability. The halves were 3:0 on
2,402 and 2:0 on 2,369; −b was 4:0 on 4,761 (3:0 and 1:0). These
diagnostics cannot rescue the primary.

On that common prior-pass denominator the number of zero passes and
**which IDs** pass both change. Gained/lost are relative to SS. The
last column counts erroneous admissions, not all gained blanks.

| Blank | Sign | Prior passes | Pass both | Gained / lost | Errors gained / lost |
| --- | --- | ---: | ---: | ---: | ---: |
| SS | +b | 4,771 | 4,176 | 0 / 0 | 0 / 0 |
| SS | −b | 4,761 | 4,134 | 0 / 0 | 0 / 0 |
| IS | +b | 4,771 | 4,161 | 135 / 150 | 5 / 0 |
| IS | −b | 4,761 | 4,147 | 154 / 141 | 4 / 0 |
| SI | +b | 4,771 | 4,157 | 116 / 135 | 0 / 0 |
| SI | −b | 4,761 | 4,107 | 121 / 148 | 3 / 0 |
| II | +b | 4,771 | 4,156 | 175 / 195 | 11 / 0 |
| II | −b | 4,761 | 4,138 | 200 / 196 | 14 / 0 |

Descriptive II − SI − IS + SS interaction: +6/4,771 (+0.126 points)
and +7/4,761 (+0.147 points), respectively. This is not a tested
mechanism or a comparison of differently conditioned rates.

## Reliability: conditional, not directional

Keep a signed at-risk path only on both measured blank passes, with both
transfer gates. Each cell below gives the event count and the applicable
**one-sided simultaneous limit**, not the point estimate. Use the risk
set for kept; use kept for each other denominator. Require ≥50% lower
limits for kept and each orientation's two-required fraction; ≤1% upper
limits for false splits and any uncovered/missing midpoint or separation
on the three targets. Split and interval failures coincide here, not by
definition. All 40 exact limits use tail .025/40 (the other .025 is
reserved for the primary); comparisons use unrounded endpoints.

| Blank | Sign | Kept; lower | Split; upper | Interval failure; upper | Forward; lower | Reverse; lower |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| SS | +b | 4,176; 53.905% | 0; 0.177% | 0; 0.177% | 2,360; 54.016% | 2,362; 54.064% |
| SS | −b | 4,134; 53.518% | 0; 0.178% | 0; 0.178% | 2,365; 54.702% | 2,344; 54.191% |
| IS | +b | 4,161; 53.704% | 5; 0.410% | 5; 0.410% | 2,358; 54.168% | 2,373; 54.530% |
| IS | −b | 4,147; 53.692% | 4; 0.371% | 4; 0.371% | 2,374; 54.744% | 2,351; 54.186% |
| SI | +b | 4,157; 53.651% | 0; 0.177% | 0; 0.177% | 2,341; 53.811% | 2,350; 54.028% |
| SI | −b | 4,107; 53.155% | 3; 0.332% | 3; 0.332% | 2,348; 54.656% | 2,335; 54.337% |
| II | +b | 4,156; 53.637% | 11; 0.633% | 11; 0.633% | 2,347; 53.969% | 2,359; 54.259% |
| II | −b | 4,138; 53.571% | 14; 0.740% | 14; 0.740% | 2,365; 54.648% | 2,354; 54.380% |

The largest simultaneous upper bound was 0.7402% (II, −b; rounded up).
The [summary](data/p4_blank_factorial/evaluation/summary.json) also gives
ordinary one-sided 95% bounds and the paired tables. No averaging across
commands, pair orientations, or arms.

Joint yield counts a covered retained single and a covered two-required
pair in that orientation among kept paths, divided by **all at risk**.
Outside detections are two-required answers withheld by either check,
not necessarily covered. Even when targets pass every role budget,
coverage can fail.

| Blank | Sign | Joint forward / reverse | Two outside F / R | Kept with a 48 role miss¹ | Median detected spacing width F / R |
| --- | --- | ---: | ---: | ---: | ---: |
| SS | +b | 31.52% / 31.54% | 2,118 / 2,108 | 8 | 0.15335 / 0.15299 |
| SS | −b | 31.69% / 31.40% | 2,138 / 2,127 | 7 | 0.15348 / 0.15256 |
| IS | +b | 31.45% / 31.65% | 2,120 / 2,097 | 11 | 0.15309 / 0.15289 |
| IS | −b | 31.77% / 31.47% | 2,129 / 2,120 | 11 | 0.15350 / 0.15256 |
| SI | +b | 31.26% / 31.38% | 2,137 / 2,120 | 15 | 0.15285 / 0.15316 |
| SI | −b | 31.44% / 31.28% | 2,155 / 2,136 | 15 | 0.15344 / 0.15256 |
| II | +b | 31.24% / 31.40% | 2,131 / 2,111 | 17 | 0.15331 / 0.15312 |
| II | −b | 31.56% / 31.43% | 2,138 / 2,117 | 18 | 0.15348 / 0.15252 |

¹ Post-outcome count across the blank and targets, once per kept ID and
sign. No admitted false split had such a miss. All kept single spacing
intervals still include .16, even where they include zero. Median detected
pair widths around .153 are comparable to the injection (.16). Coverage
and positive two-center detection are not a precise distance measurement
or proof of a single center.

## Direction limits the usable part of the panel

Registered 30° bins; angle between nuisance direction and requested
command. For II, each column shows at risk → kept → false splits among
kept. Counts include **every** path in the signed risk set. No azimuth
entered either decision. Angles are left-closed, last bin includes 180°.

| Angle | +b | −b |
| --- | ---: | ---: |
| 0–30° | 929 → 0 → 0 | 983 → 0 → 0 |
| 30–60° | 1,148 → 2 → 0 | 1,129 → 2 → 1 |
| 60–90° | 1,296 → 201 → 11 | 1,290 → 216 → 12 |
| 90–120° | 1,340 → 1,178 → 0 | 1,332 → 1,190 → 1 |
| 120–150° | 1,376 → 1,376 → 0 | 1,377 → 1,377 → 0 |
| 150–180° | 1,399 → 1,399 → 0 | 1,353 → 1,353 → 0 |

In the 60–90° bin, II let through **11/201 (5.47%)** +b and
**12/216 (5.56%)** −b false splits. Below 60°, only 2/2,077 and
2/2,112 were kept. Empty support has no error rate. At 120° and above
all 2,775 and 2,730 at risk passed with no observed false splits.
The mixture can meet 1% while a band has a higher observed rate. These
are descriptive strata; no direction-specific qualification or cutoffs.

[Post-outcome 5° audit](../scripts/p4_audits/blank_direction.py):
among II errors, 7/11 +b and 12/14 −b came from paths on which both
commands passed both blanks. This is a signed, at-risk count, not a
pooled cohort rate. The narrower slices are for locating support, not
new inference. Their totals are tested against the registered bins.

## Two commands: availability is not accuracy

Start over on **all 8,192** IDs, without requiring a clean prior single.
Using only measured 36 and 48 blanks, take a sign only if exactly that
sign passes both. Abstain on both, neither or unavailable. Choices were
sealed before any nonzero 48 target. Fixed-sign rows use the same all-ID
denominator. Single splits here are not restricted to first splits.

| Blank | +b only | −b only | Both | Neither | Unique | Unique split / interval failure | Joint F / R: unique | Fixed +b | Fixed −b |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SS | 3,896 | 3,852 | 287 | 157 | 7,748 | 0 / 0 | 4,379 / 4,383 | 2,365 / 2,367 | 2,369 / 2,347 |
| IS | 3,877 | 3,861 | 291 | 163 | 7,738 | 5 / 5 | 4,376 / 4,382 | 2,360 / 2,375 | 2,375 / 2,352 |
| SI | 3,903 | 3,851 | 261 | 177 | 7,754 | 0 / 0 | 4,382 / 4,378 | 2,346 / 2,355 | 2,351 / 2,338 |
| II | 3,880 | 3,860 | 283 | 169 | 7,740 | 6 / 6 | 4,377 / 4,378 | 2,344 / 2,356 | 2,360 / 2,349 |

II unique kept 94.48%; it delivered 53.43% forward joint
yield vs 28.61% for fixed +b and 28.81% for fixed −b. It costs
32,768 signed blank readouts instead of 16,384, and 7,740 selected
target triplets instead of 4,163 or 4,143. This improves yield per
ID, **not** per blank read, and cannot answer a specifically requested
command with the opposite one. These are logical policy costs, not
wall-clock claims. No routing rule is adopted.

## Reuse and audit

[History](data/p4_blank_factorial/history.json): [plan](P4_BLANK_FACTORIAL_PLAN.md)
`d5056be` → source `0caad30` → [sealed choices](data/p4_blank_factorial/pilot/seal.json)
`1e9851d` → [target evaluation](data/p4_blank_factorial/evaluation/manifest.json)
`4fc49c7`. The pilot branch and three blob IDs and sizes were checked
remotely at 2026-12-26 18:53:56 UTC before opening targets. The archive
contains 786,432 history observations as control summaries, exceptions
and full-cell hashes; 98,304 blank rows with decisions, diagnostics and
row hashes; and 73,728 nonzero targets including withheld cases. No
additional target measurements per comparison arm. All 122,880 base
noise hashes were distinct; coupling reuses the designated streams.
The 265-source chronology, independent archive recount, and byte replay
(pilot 5 → 4 workers, evaluation 4 → 3) matched.

[Policy](../scripts/p4_blank_factorial/policy.py) takes signed blank
categories only for selection. [Binding](../scripts/p4_blank_factorial/links.py)
checks complete IDs, commands, gate/observation linkage and choices;
[scoring](../scripts/p4_blank_factorial/analysis.py) consumes the validated
pairs. These are research helpers, not package exports. The
[summary](data/p4_blank_factorial/evaluation/summary.json) includes
nominal controls, role failures, all side and direction counts,
unconditional yields, misses and unknowns. Missing observations would
block qualification. No model measurement, science or public API change;
D7/D8, LIB-L0, Pythia and release authority unchanged.

Archive only, from the repository root:

```sh
.venv/bin/python -I -B .github/scripts/check_p4_blind_direction_sources.py --blank-factorial
.venv/bin/python -m pytest -q tests/test_p4_blank_factorial_published.py
.venv/bin/python -I -B scripts/p4_audits/blank_direction.py
```

Byte checks on the [recorded stack](data/p4_blank_factorial/pilot/inputs.json)
with no new IDs and no archive writes:

```sh
export PYTHONPATH=src:scripts
d=docs/data/p4_blank_factorial
.venv/bin/python -m p4_blank_factorial.panel seal "$d/pilot" --workers 4 --verify
.venv/bin/python -m p4_blank_factorial.panel evaluate "$d/pilot" "$d/evaluation" --workers 3 --verify \
  --expect-seal faa4dd2f573a2ae7f854da010ed05bdbe814b49a80f0110f50842171682e961d
```
