# Can an independent zero pilot prevent wrong signs without losing correct calls?

Registered 2026-12-17 JST on top of the [constant-repeat study](P4_CONSTANT_REPEAT_RESULTS.md)
at `8b8196c`. In that panel, both4 recovered six actual losses but made ten
wrong calls, all on zero-only losses. None of those observations enter this
panel. Freeze one comparison before acquisition, with **1,024 fresh cohorts**
(20100–21123 inclusive) to count the relatively rare overlap between a
zero warning and a wrong direction. No optional stopping, tuning or reroll.

## Two independent forecasts, one unchanged evaluation

1. Keep the [both4 measurement](P4_CONSTANT_REPEAT_PLAN.md) and signed
   [projection](P4_DIRECTION_PROJECTION_PLAN.md) exactly. One nominal
   pilot with three extra raw reads for on, reference and witness, replacing
   only the constant and its radius when both readers admit the same branch.
   Use the parent stage-0 and repeat namespaces, the published command
   b=125e-6 exp(i*pi/7) and its negative. Keep all four anonymous subject
   records and both directions; do not use the evaluated zero to forecast.
2. Separately take one **nominal** raw zero-control pilot per cohort, with
   fresh noise for every role. Use SeedSequence([20261217, cohort, 2, role])
   for roles 0..4 = ref/witness/diagonal/on/off, shapes (5/5/4/25/25,128,3).
   No pilot role is shared with the pair pilot or evaluation. Use the same
   sharp F4 single-read bounds, gates and reader. Only the measured nominal
   zero status, fitted complex constant c0, radius rc0 and signed command
   enter the zero forecast. No evaluation noise, shifted observations,
   truth, identity, subject angle or pair forecast enters that rule.
3. A zero test is predicted to survive both endpoints if the nominal reader
   retains zero and rc0 − |c0 − b| ≥ 0 for that signed command. The minus
   sign inside the norm is from subtracting the displaced reference.
   Hold the other nominal coefficients and all nominal radii fixed in this
   proxy. Record the signed margin. An admitted readout that does not retain
   zero or a negative margin warns; a missing budget or veto is unavailable.
   Keep unavailable separate from a measured warning; both withhold a call.
   This forecasts retention, not the physical absence of a phenomenon.
4. **Base** is the sealed both4 robust direction. **Screened** retains
   exactly that call if the zero forecast says survive, otherwise abstains.
   Symmetric for gains and losses. No reversal, replacement, or promotion
   of a point sign. Keep the point and known-axis comparisons diagnostic.
   Freeze both policies for all subjects before opening any outcomes.

Commit this plan, then freeze the code. Use unrelated IDs for development.
Commit and push the pilot seal before a separate evaluation process checks
its expected SHA-256, immutable source/environment, and subject inventory.
Persist 4,096 subject pilots (8,192 signed base and 8,192 screened decisions)
and 1,024 dedicated zero pilots (2,048 signed zero predictions). Share the
original stage-1 **single-read** evaluation across both policies; common
noise inside cohort across the four fixtures and nominal/+b/−b settings
(12,288 evaluation rows). Raw sigma 60e-6, P128, strength .10, separation
.16, backgrounds including off track the shift, on remains nominal.
No change to offset, sign threshold (±1e-20), gates, reader or zero
criterion. Exact verification may replay identical bytes only.

## Locked accounting

Primary outcome: forward, nominal → +b, **joint**. Both gates, pair requires
two, single retains one, zero retained, and the pair and single both cover
midpoint and separation. Retain gain, loss, both, neither for all cohorts.
Count new abstentions separately on correct gains, correct losses, wrong
calls on each switch direction and unchanged cohorts. Already abstained
rows do not count as saved errors. Classify loss modes by failed shifted
requirements (pair decision, zero, single, coverage, veto, or multiple).

- Favorable only if strictly fewer wrong directions **and** no loss of
  correct gains **and** no loss of correct losses. Unevaluable if fewer than
  12 actual gains or 12 losses, or no baseline errors to prevent. Otherwise
  report not_supported. This is a tradeoff test, not the prior test that
  demanded more loss calls (impossible for an abstention-only rule). Also
  retain each policy's absolute strict-majority test per direction with
  abstentions counted in the denominators. No scoring unchanged cases as
  right or wrong. Reverse, −b and pair-only are secondary.
- Independently cross-tabulate survive/warn/unavailable against observed
  zero retention at **both** endpoints (a veto or missing budget at either
  endpoint is unavailable, not an observed zero failure).
  Count how many zero failures were flagged and how many surviving controls
  were flagged. Keep zero reasons and six signed disk margins, admission,
  single false splits, coverage and all role misses even on adverse cases.
- All clean zero fixtures are identical across cohorts at a fixed command:
  zero injection is identically zero, and fresh role noise is independent.
  Thus the generator supplies no persistent subject-specific zero signal.
  Compare measured warning hits with the expectation from flagging the
  same number of uniformly chosen cohorts. Also compare the observed
  prevented wrong and forfeited correct calls with uniform withholding of
  the same number among **baseline non-abstentions**: n_withheld ×
  n_category / n_called, including unchanged calls in n_called. This is
  descriptive arithmetic, not another run or a significance test.

Level-0 synthetic only. No model acquisition, physical independence claim,
change to D7/D8, Pythia, phase, winding, holonomy or core authority.
