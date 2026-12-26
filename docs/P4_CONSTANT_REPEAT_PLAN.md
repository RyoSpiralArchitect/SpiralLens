# Which independent measurements can make the constant precise enough to call a loss?

Registered 2026-12-04 JST after the [paired interval study](P4_DIRECTION_PROJECTION_RESULTS.md)
at `7ad644a`. Its constant-only diagnostic blocked all 30 loss signs.
No prior cohort enters this experiment. Freeze before drawing IDs 19100–19355
(256 new independent synthetic cohorts). No threshold selection, oracle
subtraction, retry, grid search or post-hoc choice of a winning arm.

## Radius accounting and the intervention

On the fixed sharp F4 quadratic fit, coefficient row zero is the constant.
Its disk radius is the sum of two observable budget terms:

    rc = on-fit coefficient_noise_radii[0] + reference_budget.radii[0]
    reference_budget.radii[0] = ||ref[0]-witness[0]|| + witness_radii[0] + numerical_margin

The on term already includes its polynomial-fit numerical allowance. These
are contributions to a conditional outer radius, not independent noise
variances, not the realized error and not proof of the source of a bias.

Use a paired 2×2 nominal-pilot design. R is number of **raw, aligned reads**:

| Arm | Subject on | Reference and witness (each) |
| --- | ---: | ---: |
| base | 1 | 1 |
| on4 | 4 | 1 |
| ref4 | 1 | 4 |
| both4 | 4 | 4 |

Keep the original P128 clean probes, same site, same probe index and same
latent subject across repeats. Draw the first raw read from the exact parent
stage-0 streams ([20261206, cohort, 0, role_index]); the extra on, ref
and witness draws use SeedSequence([20261207, cohort, 0, role_index, k])
for k=1,2,3. Role numbering remains ref=0,witness=1,diagonal=2,on=3,off=4.
Share corresponding draws between arms and across fixtures. Diagonal and
off are unchanged. For R=4 average the four **observed raw arrays** pointwise
before taking moments. Under this fixed-clean, independent additive Gaussian
model their average has noise sigma/sqrt(4), so pass sigma/2 to the existing
sharp bound and keep delta unchanged. Do not divide a fitted radius by two
or average F4 moments. This design cannot cancel unknown shared bias.

Base is the exact projected forecaster on the ordinary nominal pilot. For
each repeat arm run the same gates and quadratic reader on its selected
on/reference data. Take only its measured c and rc as replacements;
base branch, a,L,ra,rL, the signed-direction formula, grid padding and
±1e-20 threshold are frozen. A repeat arm requires base and donor admitted
and resolved on the same branch; otherwise abstain, retain the reason and
do not fall back. Base keeps its original status. Preserve raw-read hashes,
gates, readout/budget provenance and the radius breakdown when available,
including admitted unresolved readouts. No ID, role truth, actual noise error
or evaluation outcome enters the sign calculation.

## One shared evaluation and locked comparisons

Preserve the entire [parent setup](P4_DIRECTION_PROJECTION_PLAN.md): four
fixtures, distance .16, strength .10, raw sigma 60e-6, nominal and ±125e-6
at pi/7, fully tracking backgrounds, existing zero control and all cutoffs.
The **evaluation is unchanged and single-read for every arm**; stage 1 has
independent noise from every pilot stream and reuses its own draws within
cohort. Commit registration and executable sources before pilot acquisition.
Seal and push 8,192 signs (256 × 4 fixtures × 4 arms × 2 commands) before
acquiring 3,072 evaluation rows in a separate process with the expected seal.
No intervention or exclusion after unblinding. Byte-replay is verification.

- Primary: both4 versus base, forward pair, nominal → +command, same-cohort
  joint decision using both gates, pair two, single one, zero retained and
  pair/single midpoint and separation coverage. Favorable only with strictly
  more correct losses and no more total wrong-direction calls on actual
  switches; fewer than 12 actual gains or 12 losses is unevaluable. Keep the
  separate absolute rule for each arm (strict majority of all gains and of
  all losses). Abstentions count in denominators, both/neither are not errors.
- on4 and ref4 versus base are prespecified diagnostic comparisons to identify
  which repeat allocation helps. Neither can rescue the primary. Report
  correct gains/losses, opposite calls, abstentions, changes from base;
  include point signs, reverse and −command and pair-only as secondary.
  A joint switch may reflect the zero control even when the pair is unchanged.
- On the 256 forward pilots, report per-arm availability and medians of the
  component radii, subject-level on/reference shares and matched reductions
  from base. Equal numbers of reads per role are not equal acquisition cost.
  Keep vetoes, zero failure reasons/margins, false splits, off-budget and
  coverage misses. No arm is discarded for poor accuracy or poor coverage.

Level-0 synthetic only. This tests repeatable, index-aligned nominal
measurements, not physically independent calibration, an unknown real bias
or topology. No Pythia, D7/D8 or model authority changes.
