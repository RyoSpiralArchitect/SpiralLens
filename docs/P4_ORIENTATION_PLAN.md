# Does rotating the calibration error predict which pair decisions change?

Register before generating cohorts, after transfer-frontier result `4c9cbcd`.
That earlier choice of distance, noise and displacement was exploratory.
Its 22 gained and 10 lost control-qualified detections motivate a directional
prediction; none of those cohorts counts as fresh evidence here.

## Acquisition and scoring

Use 64 new cohorts 16100–16163. Per cohort draw each of the five standard
Gaussian noise arrays once via SeedSequence([20261205, cohort, role]) with
the precision panel's role IDs and shapes. Keep the parent sharp F4 reader,
known σ=60e-6, strength 0.10, distance 0.16, fixed xy frame, P128, same
support, gates and radii. Reuse draws and geometry for every setting.
Always measure the subject on its nominal background. Reference, witness,
external blanks and the site off-channel share the same coordinate shift B.

Test ten settings: once at B=0 (nominal), once at |B|=125e-6 and the
prior fixed laboratory angle π/7 (lab), then eight equal-amplitude rotations
at arg(B)=2θ+kπ/4 (r0…r7). θ is the synthetic axis angle of the injected
forward pair; setting the rotation uses it only in the generator. θ and
the injected truth do not enter the reader. Re-use this same physical B
for the double root (single center), forward pair, conjugated pair and zero.
Rotating the coefficient direction by π is *not* rotating the spatial pair
axis by π. Angle coordinates are in the coefficient plane.

## Frozen predictions

For the forward quadratic, subtracting the shifted reference changes the
complex constant inside the root discriminant from Q to Q+B, with
Q=0.025 × (0.16/2)² × exp(2iθ); for the conjugated fixture use exp(−2iθ)
in measurement coordinates. The fixed prediction uses
S=|Q+B|²−|Q|². Positive predicts a gain rather than a loss in two-center
resolution, negative predicts a loss, and |S|≤1e-20 abstains. This models
the noiseless separation change, not the entire noisy fitting procedure.
It does not predict that a decision must switch.

1. **Controlled rotation, forward joint:** predict more qualifying cohorts
   at r0 than r4. Count the same-cohort table for r4→r0 (gained, lost,
   both, neither), plus the raw counts for all eight positions.
2. **Fixed lab direction, new cohorts:** compare the sign prediction with
   the observed direction of each nominal→lab forward joint switch. Report
   gains, losses, correct counts for each, abstentions and unchanged cases
   out of all 64. Call the prediction supported *for both switch directions
   in this panel* only if more than half of observed gains and more than
   half of observed losses have the predicted sign (ties count against;
   an empty direction is unevaluable). No accuracy claim for unchanged
   cases, population test, threshold fitting or polarity selection.

Retain the analogous tables for conjugated pairs and apparent two-center
calls as secondary checks, and count midpoint/separation misses with scored
denominators, the single false splits, zero preservation, admission, vetoes
and all five raw role bounds even when withheld. A joint success is the
parent same-cohort conjunction of both gates, correct pair/single/zero
decisions and midpoint/separation coverage for the pair and single.
No cohort is excluded for a bound miss. 64 × 10 × 4 = 2,560 fixture
records; directions share noise and are not independent replications.

Freeze executable sources before acquisition, persist per-cohort raw readout
records with source/environment hashes, replay exactly and separately tally
the persisted rows. No reroll, cutoff search, model observations, or change
to scientific authority. Synthetic Level 0 only.
