# Can an independently measured pilot predict pair switches without the injected angle?

Registration: 2026-12-04 JST, following the merged [orientation
experiment](P4_ORIENTATION_RESULTS.md). Its 27/27 gains and 4/6 losses used
the known injected axis. Here the reader knows the commanded background
displacement in its laboratory frame, **not** the axis or fixture identity.
Neither a prediction that an event will occur nor inference of unknown bias
is the target.

## Design and chronology

Use 256 fresh synthetic geometry IDs, 17100 through 17355 inclusive. For
each ID retain the inherited four subjects (double-root single, forward
pair at distance .16, its conjugated counterpart, zero). Freeze P128, F4,
sharp bounds, known raw sigma 60e-6, strength .10 and inherited gates.
For each of reference, witness, diagonal, on, off draw standard noise of
shape (5/5/4/25/25,128,3) using SeedSequence([20261206, cohort, stage,
role_index]) in that order (zero-based). Stage 0 (pilot) and stage 1
(evaluation) share latent subjects but **no role noise**. Within a stage
use common draws across fixtures and settings. Every on-channel is nominal.
Pilot: nominal only. Evaluation: nominal, +b, -b, where
b = 125e-6 exp(i*pi/7). All four backgrounds including off follow the
commanded shift. No angle-adaptive command.

1. Commit this registration, then freeze executable sources. Development
   checks must not use a registered ID. Generate only the nominal pilot
   acquisitions. Give the numerical predictor only status, measured branch,
   active complex coefficient and discriminant and their radii, or the
   withheld marker. No angle, seed, ID, fixture, simulated truth, coverage,
   gate scores or evaluation data. Join via opaque tokens outside predictor.
2. Seal all 1,024 pilot subjects and 2,048 signed predictions in canonical
   token order, persist the complete table and commit its SHA-256 receipt
   **before evaluation**. New process: require the expected seal and the
   same sources/configuration, then acquire all 3,072 evaluation rows.
   No setting choice, forecast edits, retuning or optional stopping after
   sealing. Exact replay may verify bytes, never select an alternative run.

## Forecast and primary criterion

Either resolved branch, including one_not_excluded, supplies a,D in the
reader's coefficient plane. Set Qhat=aD (no extra conjugation), and
S=|b|²+2 Re(conj(Qhat)b) for each signed command. Propagate the existing
outer disks by rQ=|a|rD+|D|ra+ra*rD, rS=2|b|rQ. Predict gain if S-rS >
1e-20, loss if S+rS < -1e-20, otherwise abstain. Unavailable/withheld/
unresolved readouts abstain. Retain reason, point sign (same tie margin
without rS), interval and inputs. These are conditional error bounds, not
calibrated confidence levels.

Primary: score **the forward pair's sealed robust sign** against changes in
the inherited joint decision nominal → +b in the same cohort. Joint success
requires admission by both gates, two required for the pair, one retained
for the double root, zero retained, and midpoint and separation coverage
for pair and double root. A veto is not a success; no exclusions for noise
budget misses. Tabulate gains, losses, both, neither crossed with all three
forecast labels. Both/neither are not correct/incorrect sign predictions.
Count correct signs divided by **all observed gains and all observed losses
separately**, including abstentions. If either count is below 12, the primary
is unevaluable. Otherwise supported only for strict majorities on **both**
directions; else not_supported. No pooled accuracy or population claim.

## Retained diagnostics and claim ceiling

Report predictive coverage, sign and abstention reasons. On the same events
compare point-only signs and the prior injected-angle oracle (truth only
after sealing). Reverse and -b contrasts and pair decisions alone are
secondary; none can rescue the primary. Retain admission, role bounds,
midpoint/separation coverage with denominators, and single false splits.
For every evaluation zero preserve the exact reason, held-out compatibility
and margins, A/B/C curvature margins and six signed margins r_j-||coef_j||
in order c,bx,by,qxx,qxy,qyy, plus coverage/admission; unavailable quantities
remain null. Separate constant-only disk misses, other coefficient patterns,
ambiguous branch/denominator, withheld and other failures. Measure rather
than repair zero outcomes.

The 256 cohorts, not settings or fixture rows, are the independent units.
All-abstain, minority-correct and unevaluable are reportable outcomes.
Synthetic Level 0 only. No change to the reader, confidence level, D7/D8,
Pythia gates, or authority for phase, transition, winding, holonomy or cores.
