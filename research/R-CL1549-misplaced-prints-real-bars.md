# R-CL1549 — with the step on, `misplaced_prints` deletes real bars

*Session A7, F70-DATA-GAP-OPEN-ITEMS, 2026-12-22. CL-1549 (K00:measured, F70; vault ece798d, door lines
fc0d482f). Found in R-CL1522-1 step 1 (`research/R-CL1522-exactness-by-date.md`). This note is the build's
FIX_DRILL record: route and differential so far. The ruled switch (R-CL1114-1, addendum 1845) stays parked
at `research/data/R-CL1520/switch_unlanded.patch` until this row and R-CL1520-1 are done.*

## Route (R4)

Claim: `adaptive_apex/series/split_adjust.py` `misplaced_prints` deletes genuine bars after a
`witness_step` application. Its docstring: *"a stale repeat (after `bj`): a bar whose price IS a pre-split
raw price from the `MISPLACED_SESSIONS` sessions before `bj` (to 1e-9 - what a stale print is: the last
trade reported again; VWDRY.US 2021-05-07 19:30 is bit-identical to the day before)"*.

- Step 1 (our own data): `research/cl1522/live_drops.out.json`. With the step on, 738 live series give 18
  step-only deletions on 068270.KO (1h, 15m) and CNQ.TO (15m). With the step off there are none.
- Step 2 (its own docstring): the rule's evidence is the identity, and the docstring says what a stale
  print is: *"the last trade reported again"*. The code matches ANY raw pre-split price in two sessions,
  not the last trade. The docstring's scope is narrower than the code's.
- Step 3 (provenance and its scope): `MISPLACED_SESSIONS = 2` was derived for large splits (VWDRY 1:5, the
  planted ratio 1.25 and above). Neither the identity rule nor its constant was measured on factors of
  2-4%. Clause (c): the absence of a measurement at small factors places no bound on the error there.
- Step 4 (consumer): every served intraday series the step applies. HEAD never applied these records, so
  this is new exposure carried by the ruled switch.
- The claim survives. It is a defect, and nothing on the record explains it away.

## The measurement behind the differential

`research/cl1522/which_rule.py` traces each deletion to its rule:

| Series | Factor (log) | Rule | Matched pre-split print | Matched print is its session's last? |
|---|---|---|---|---|
| VWDRY.US 1h, 15m (the real stale print) | -1.609 | identity | 2021-05-06 19:30 / 19:55 | **yes**, the session before |
| 068270.KO 1h (3 bars) | -0.039 | identity | 2025-06-04 mid-session | no |
| 068270.KO 15m (11 bars) | -0.039 | identity | 2025-06-04/05, 1 to 5 prints each | no |
| CNQ.TO 15m (4 bars) | -0.021 | identity | 2022-08-18/19 | 1 of 4: 2022-08-18's last, two sessions back |
| planted 20270303 k=377 (2 bars) | -0.095 | closed round trip | none | n/a; estimated deviation 0.0117 against a true 0.02, so `WITNESS_PLACE_K` x sig = 0.094 sits just under 0.095 |

## Differential (FIX_DRILL step 4)

- **G1. The identity rule takes ANY equal pre-split price as evidence.** On a tick grid a small factor
  leaves the post-split level beside the pre-split one, so equal prices are common (Harris 1991; Holý &
  Tomanová 2022: see R-CL1522 section 2). Separating evidence: all 18 live false hits match mid-session
  prints, and the one real stale print matches the previous session's last print. Predicts: narrowing the
  match to the last print of the session before `bj`'s session keeps VWDRY and drops all 18.
- **G2. The identity rule has no size guard.** The round-trip rule requires `|e| >= WITNESS_PLACE_K x sig`,
  and the identity rule requires nothing. Separating evidence: at the deleted bars, `8 x sig` is 0.021 to
  0.035 for CNQ (e 0.021) and KO 1h (e 0.039). A size guard alone would refuse CNQ and keep deleting
  KO 1h. So G2 is not the whole gap.
- **G3. The round-trip guard rests on an estimated deviation that runs low on fat tails.** k=377's estimate
  is 0.0117 against a true 0.02, and the guard passes by 0.001. This is a separate mechanism, and it shows
  on planted data only (no live round-trip deletion). The docstring records the same trade-off: *"where
  the guard refuses, the print stays"*.

Working diagnosis: G1 is the live gap (18 of 18 live false deletions). G3 is a second, planted-only gap
at the guard's knife edge. G2 is subsumed by G1.

## Research so far (graded; the full step-2 reads are in R-CL1522 section 2)

| Grade | Source | Read | Says | Bearing |
|---|---|---|---|---|
| A | Harris, L. (1991), "Stock Price Clustering and Discreteness", RFS 4(3): 389-415, doi 10.1093/rfs/4.3.389 | the journal scan, reading list `Execution costs/040389.pdf`, sha256 4cfae49638a77a75; p. 389 | *"Stock prices cluster on round fractions."* | An equal price is ordinary, so G1's evidence is weak where the two levels sit close together. |
| A | Holý & Tomanová (2022), Quantitative Finance 22(9), doi 10.1080/14697688.2022.2050285 | full text, arXiv 2102.12112v1, sha256 e8d415d17b01dee1 | *"the probability of 0 and 5 is actually higher than 0.1."* | Clustering persists at decimal ticks. |

**Simulation leg:** scripts/mc_f70_data_acts.py

The fix will be scored on the F70 gate's own S7 and S8 worlds (VWDRY-type stale prints), plus a new
small-factor tick-grid world, with the planted RED and GREEN pair it owes.

**Agreement:** so far the store leg (18 of 18 live false deletions are identity matches to mid-session
prints) and the sources (prices cluster, so equality is weak evidence) agree on G1. The planted leg adds
G3. The simulation leg is owed.

**Owed next:** gap statement, classification, pre-mortem, graded research (stale-print definitions),
reconciliation, contract, plants (a small-factor tick-grid coincidence world; VWDRY's real stale print as
the twin), simulation over the F70 gate's S7/S8 worlds, break-test, build, prove.
