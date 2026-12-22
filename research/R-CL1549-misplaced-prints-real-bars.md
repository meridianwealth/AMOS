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

---

## Gap (FIX_DRILL step 5, R3)

*Added 2026-12-22, session A7, after the measurement in this section's own legs.*

**What is missing.** `misplaced_prints` has no notion of WHICH pre-split print a stale repeat repeats.
Its own docstring defines a stale print as *"the last trade reported again"*, but the identity accepts any
raw pre-split price of two sessions, and the closed round trip after `bj` accepts any excursion of the
split's size, identical to nothing. Neither half asks for the evidence the definition names: identity with
the LAST pre-split trade.

**What the system does today in its absence.** It deletes real bars. On the live store, with the ruled
step on, 18 bars on three series (068270.KO 1h and 15m, CNQ.TO 15m), every one an ordinary print that
revisited a mid-session pre-split price on a tick grid. In the F70 gate's planted worlds it deletes real
bars after a step application wherever the round trip's guard runs low on fat tails (2 bars on seed
20270303, 24 on seed 739972). With the step off it does neither on the live store, because no small-factor
record is applied there yet: the exposure is the ruled switch's.

**What the mechanism does that the check does not require.** The checks that surfaced this (S4 at seed
20270303, CL-1522's positional exactness) need only that no real bar is lost in a planted world. The
mechanism goes further: it names the one print a stale repeat can be (`bj - 1`'s raw price), so a stale
print is caught at any factor and at the series' end, and nothing else after `bj` is ever deleted. That
holds on a tick grid, which no F70 world models, and at small factors, where the old rule's constant was
never measured.

## Classification (FIX_DRILL step 6)

Engineering. The change narrows what a deletion rule accepts as evidence. It does not touch money, a
venue order, the universe or compliance. It is not a §51 or §46.3 amendment: no check, scenario or
threshold changes, and the F70 gate is untouched. It is not an append-only rewrite or an external send,
and it adds NO new number to a decision path. `MISPLACED_SESSIONS`, `MISPLACED_TOL`, `WITNESS_PLACE_K`
and `MATCH_WIN` are unchanged; the new gate's C1 share (1/4) and C2 slack (1%) are scoring constants of a
research gate, not decision-path numbers, chosen a priori and stated with their reasons in the gate's
docstring. The cluster F70 is ruling-held on CL-1520 and CL-1522, not on this row, so the build is
PROVISIONAL past those two (claim on `research/R-CL1522-exactness-by-date.md`, READY). Neither ruling
bears on this change: it holds with the step on or off.

## Pre-mortem (FIX_DRILL step 7)

*"Assume this fix failed in a month: why?"*

1. **A real stale print that is not the last pre-split trade.** A late-reported trade from earlier in the
   pre-split session, printed after the split, would equal a mid-session pre-split print, which the narrow
   identity no longer accepts. The bar would be served, with a false split-size step either side.
   Bounded because: in the 738 live series the only stale print on record (VWDRY.US) is the last trade,
   and the regulated feed marks late reports with a condition code rather than a price (FINRA Rule 6380A
   (a)(1); Brownlees & Gallo 2006 p. 11, the "Z" and "G" sale conditions; section 8 below). Our vendor
   delivers bar closes, so a late print is visible only if it becomes a bar's close. Stated as a limit.
2. **The bar is placed one session late.** Then `bj - 1` is a post-split print the scaling took down, and
   the stale print in the event session sits BEFORE `bj`. The round trip before `bj` is kept for exactly
   this, and the gate's S8 world (`placed_at` = the next session's first bar) still deletes every stale
   bar it deleted before (section 13).
3. **A coincidence with the one last print.** On a coarse tick, a real post-split print can equal `bj - 1`'s
   raw price and sit nearer the pre-split level. On price alone it cannot be told from a stale print.
   Measured: about 1 in 30 to 1 in 50 small-factor tick-grid worlds (C1, section 13). Stated as the limit,
   and C1 bounds it.
4. **The round trip after `bj` was catching stale prints in production.** It was not: the live store
   records no round-trip deletion with the step on or off, and in the F70 gate's S7 and S8 stale worlds the
   stale bars deleted are identical with and without it (section 13).
5. **`witness_step`'s own stale-close skip.** That skip reads the identity's old, wider form (any price of
   the session before). It is a separate consumer and is not changed here; see the residual (section 15).

## Research (FIX_DRILL step 8)

The question: what is a stale print, and is equality with an earlier price evidence of one? A research leg
(`research-leg`, this session) and this session's own full-text read, under addendum 1833 (full text only).

| Grade | Source | Read | Says (verbatim) | Bearing |
|---|---|---|---|---|
| A | Brownlees, C. T. & Gallo, G. M. (2006), "Financial econometric analysis at ultra-high frequency: data handling concerns", *CSDA* 51(4): 2232-2245, doi 10.1016/j.csda.2006.09.030 | FULL TEXT, the Florence working paper (labdisia.disia.unifi.it, wp2006_03.pdf, 23 pp., sha256 c107d41ee0fa8229), read this session; pp. 11, 14-15 | p. 11: *"the "Z" and "G" value of COND field (sale conditions) indicate a trade reported at a later time."* pp. 14-15: *"Ultra-high frequency series often contain sequences of equal prices which would lead to a zero variance, thus it is useful to introduce a lower positive bound on price variations which are always considered admissible."* | Late prints are flagged at the source, not inferred from price. Equal prices are ordinary, so a match within the tick's granularity is weak evidence. Decides G1. |
| A | Harris, L. (1991), "Stock Price Clustering and Discreteness", *RFS* 4(3): 389-415, doi 10.1093/rfs/4.3.389 | the journal scan, reading list `Execution costs/040389.pdf` (R-CL1522 section 2), p. 389 | *"Stock prices cluster on round fractions."* | An equal price on a grid is common, the more so where the two levels sit close. |
| A | Holý, V. & Tomanová, P. (2022), *Quantitative Finance* 22(9), doi 10.1080/14697688.2022.2050285 | full text, arXiv 2102.12112v1 (R-CL1522 section 2) | *"the probability of 0 and 5 is actually higher than 0.1."* | Clustering persists at decimal ticks. |
| (spec, no grade) | FINRA Rule 6380A, https://www.finra.org/rules-guidance/rulebooks/finra-rules/6380A | the regulator's rule text, read by the research leg | (a)(1): *"Transactions not reported within 10 seconds after execution shall be designated as late."* | A late print is identified by its reporting time and a modifier, never by its price. Scope: US OTC trades reported to a TRF. |
| E | Hansen, P. R. & Luo, Y. (2023), "Robust Estimation of Realized Correlation", arXiv 2310.19992v2 | full text to char 200,000 of 224,453, read by the research leg; unrefereed as fetched | §2.3.3: *"Zero increments in the data are consequently artifacts of market frictions, primarily price discreteness and stale prices, rather than a feature of the price process."* | **The source that argues the other way, in part.** It names stale prices as a cause of zero returns, so a repeat CAN be stale. It also names discreteness as the other cause, and treats repeats as frictions to model, not errors to delete. Shapes the limit: the narrowed rule still treats one exact repeat as stale. |
| E | Kong, Wu & Ye (2024), "Staleness Factors and Volatility Estimation at High Frequencies", arXiv 2410.07607v3 | full text to char 100,000 of 122,115, read by the research leg | §1: *"Staleness probability, defined statistically as the relative frequency of zero returns (named "zeros")"* | Staleness is modelled as a probability of a repeat, not detected one print at a time. Supports keeping the deletion narrow. |
| B | Databento (2024-03-04), "Working with high-frequency market data: Data integrity and cleaning", https://databento.com/blog/data-cleaning (sells market data) | read by the research leg | *"Anomalies are usually "true" behavior."* | Shapes the default: when in doubt, keep the print. |

NOT USED (no full text readable this session, addendum 1833): Barndorff-Nielsen, Hansen, Lunde & Shephard
(2009), *Econometrics J.* 12(3), doi 10.1111/j.1368-423X.2008.00275.x (Harvard 403, ORA login stub; the
store's own read of 2026-10-07, `research/R-CL97-1-bad-print-alter.md` line 120, records that every step
DELETES and same-timestamp trades take the median: cited as the store's record only); Falkenberry (2002),
Tick Data (behind an email form; grade would be B, they sell cleaned data); Bandi, Pirino & Renò (2017),
doi 10.3982/ECTA13595; Lesmond, Ogden & Trzcinka (1999). None of them carries the decision.

**Decide on A:** Brownlees & Gallo. A late print is a flagged event, and a repeated price is ordinary, so an
equal price is evidence only where it is the specific price the definition names. **B shapes:** keep the
print when in doubt. **Against:** Hansen & Luo say stale prices DO make repeats, which is why the narrow
identity is kept rather than dropped.

## Reconciliation (FIX_DRILL step 9)

- **Code** (what runs): the identity accepts any pre-split price of two sessions, and the round trip runs
  on both sides of `bj`.
- **Vault** (what was ruled): CL-243's rule set was built on large splits (VWDRY 1:5; planted 1.25 and
  up). R-CL1114-1 (addendum 1845) ruled the step on, which brings small factors into its reach. No ruling
  addressed the identity's candidate set or the round trip's side.
- **Research** (what is known): a stale print is the last trade again, and equal prices are ordinary.
- **Why they disagree:** an **unmeasured scope**, not a stale document. The docstring already defined a
  stale print correctly, as the last trade; the code was written wider than its own definition, and the
  difference never showed at large factors, where a pre-split price is far from every post-split one. The
  step's small factors are the first records where it can show. The fix brings the code back to its own
  docstring and to the research.

## Measured on this tree (FIX_DRILL step 10)

Derived from data, the live store, read-only (`research/cl1549/measure_live_all.py`, out
`research/cl1549/live_all.out.json`, 738 intraday series with records and a witness, step on). Before
the build (the old rule): 068270.KO 1h 3, 15m 11; CNQ.TO 15m 4; VWDRY.US 1h 1, 15m 1. The candidate
narrowing (`research/cl1549/proto.py` variant A): VWDRY.US 1h 1, 15m 1, nothing else. Variant B (the last
print of EACH of two sessions) kept one CNQ.TO false deletion, which matched 2022-08-18's last print two
sessions back, so B was not taken. Step-on witness_step stale-close skips on the record's session or the
one before: 15 of 252 records under the wide identity, 2 under the narrow one (the residual, section 15).

## Contract (FIX_DRILL step 11)

CL rows are not fix-loop rows: `fix_loop.py contract` and `prove` refuse them (precedent: addendum record,
CL-1102). Written here instead, before the fix landed:
- **Goes quiet:** live step-on step-only deletions 18 → 0 (`research/cl1549/measure_live_all.py`); the
  F70 gate's step-on real-bar losses on 20270303 (part S, 2) and 739972 (part S9, 24) → 0; the new gate's
  C1/C3 on fresh seeds.
- **Must not move:** VWDRY.US's real stale print still deleted (1h and 15m); the F70 gate's S7 and S8 stale
  bars deleted and real bars deleted, identical per seed; S8 twin `s8b_twin_deleted` 0; every F70 invariant
  GREEN with the step off; the F70 plants `no_drop` and `drop_unclosed` still RED; `tests/test_cl243_split_window.py` all pass.
- **By:** 2026-12-29.

## Plants (FIX_DRILL step 12)

`tests/test_cl1549_misplaced_identity.py`, written before the fix and run against HEAD's
`misplaced_prints` (loaded from `git show HEAD:adaptive_apex/series/split_adjust.py`) and the tree's:

| Test | Role | HEAD | Built |
|---|---|---|---|
| `test_a_real_print_revisiting_a_mid_session_pre_split_price_is_kept` | RED plant, G1 | FAIL (deletes the real bar) | pass |
| `test_the_last_pre_split_print_reported_again_is_still_deleted` | GREEN twin, G1 | pass | pass |
| `test_a_round_trip_after_the_placed_bar_that_is_no_pre_split_print_is_kept` | RED plant, G3 | FAIL | pass |
| `test_a_closed_round_trip_before_the_placed_bar_is_still_deleted` | GREEN twin, G3 | pass | pass |

## Simulation (FIX_DRILL step 13)

**Simulation leg:** scripts/mc_cl1549_misplaced_identity.py

Two gates were run. They check different things.

**1. The new gate**, `scripts/mc_cl1549_misplaced_identity.py`. It was committed alone at 11513540
before its fresh seeds ran. Its worlds are tick-grid intraday: ticks 0.01, 0.05 and 100, factors 0.9615
to 0.2, and three twins (none, stale, trip). Records are under `artifacts/mc_cl1549/`.

| Seed | Arm | C1 (lost: tested / old) | C2 (stale kept: tested / old) | C3 (excursion lost) | Verdict |
|---|---|---|---|---|---|
| 1 (seen) | shipped | 11 / 110 | 107 / 108 | 0 | GREEN |
| 20270401 | shipped | 10 / 105 | 92 / 89 | 0 | GREEN |
| 20270402 | shipped | 13 / 120 | 76 / 76 | 0 | GREEN |
| 20270401 / 02 | any_identity | 104 / 105, 119 / 120 | 92 / 89, 77 / 76 | 0, 0 | RED (C1) |
| 20270401 / 02 | round_trip_after | 11 / 105, 14 / 120 | 89 / 89, 76 / 76 | 1667, 1671 | RED (C3) |
| 20270401 / 02 | no_identity | 0, 0 | 2100 / 89, 2100 / 76 | 0, 0 | RED (C2) |

The seen seed changed C3 twice before the fresh seeds were registered, and both changes are recorded:

- C3 first counted every bar lost in `trip` worlds. That folded in the identity's residual, which C1
  already measures. It now counts only the excursion bars.
- The plant's "no pre-split price" test compared floats exactly. It now uses the identity's own tolerance.

**2. The F70 gate**, `scripts/mc_f70_data_acts.py`, with the built code:

- **Step off** (as shipped), fresh seed 20270401: GREEN, 11 of 11. Its S8 plants still read RED:
  `no_drop` reads S8 RED, and `drop_unclosed` reads S1, S5, S6, S7 and S8 RED.
- **Step on** (in-process, `research/cl1549/proto.py`), seeds 20270401 and 20270402: GREEN. S8's
  false steps and twin deletions are 0.

The variants were compared on seeds 20261013, 71, 739972 and 20270303, step on
(`research/cl1549/gate_{head,A,A0}.json`):

- **S7/S8 counts are identical** across HEAD, A and A0 on all four seeds: stale bars deleted
  48219 / 48096 / 48636 / 48216, and real bars deleted 792 / 876 / 240 / 924.
- **A0 (built) differs only where the gap is.** It deletes 24 fewer bars on 739972 (the S9 world), and
  on 20270303 S4 turns GREEN where HEAD and A read RED.

**Scenario coverage.** The research names two kinds of print:

- **A late or stale print equal to the last trade.** It is covered: C2 and the F70 gate's S7/S8 stale
  worlds still catch it.
- **A late print that is not the last trade.** It is not modelled anywhere, and the pre-mortem states it
  as a limit (item 1).

## Break-test before adopting (FIX_DRILL step 14)

- **Reused holdout.** No. The fresh seeds 20270401 and 20270402 were named in the gate's commit before
  they ran. Seed 1 is the design seed, and the F70 seeds are that gate's own.
- **Hindsight labels.** The live "false" deletions were labelled by rule. A deleted print equal to a
  mid-session pre-split price is not the last trade, which is the docstring's own definition. That label
  does not depend on the fix.
- **Small N per cell.** The live leg is three series, 18 bars, so the live result is an existence proof,
  not a rate. The rates come from the planted gate: 2,100 worlds per twin per seed.
- **Uncounted trials.** Five variants were tried on the live store and the seen seeds: head, A, A2, A0, B.
  - A2 (adding a step-in test) kept 98 stale prints against A's 28 at f = 0.9615, so it was dropped.
  - B (the last print of each session) kept one CNQ false deletion, so it was dropped.
  - A0 was chosen over A on the F70 seeds.
  - All five are recorded here and in `research/cl1549/`.
- **Cost differences.** None. The change is a data-cleaning rule, not a figure.
- **A settled ruling it re-opens.** None. No ruling fixed the identity's candidate set or the round
  trip's side. `MISPLACED_SESSIONS` (chosen a priori, CL-243) still sets the window and the pre-split
  level. Round 5d's skip in `witness_step` IS ruled and is left alone (CL-1552).
- **An existing module it duplicates.** None. `capability_inventory --check` for "stale", "stale print"
  and "misplaced" finds only `split_adjust` and the F70 gates. `adaptive_apex/research/outlier_policy.py`
  is a different rule, a deviation filter on returns.

## Triangulation (FIX_DRILL step 15)

**Agreement:** the three legs agree on G1:

- **Store:** 18 of 18 live false deletions are mid-session matches, and 0 remain after the build.
- **Research:** Brownlees & Gallo say late prints are flagged at the source and equal prices are
  ordinary.
- **Simulation:** in tick-grid worlds, real bars lost fall to about a tenth of the old rule's, and stale
  prints kept are within 3 of it.

They DISAGREE on G3's weight:

- The store shows no live round-trip deletion.
- The planted F70 worlds show 26 real bars lost to the round trip after `bj`.
- The research does not speak to a non-identical stale print at all.

So G3 is fixed on planted evidence alone. Removing the after-`bj` round trip loses no catch in any world
that has one, and the pre-mortem states the one kind of print it would have caught (a non-identical late
print) as unmodelled.

**Residual (logged as CL-1552, F70, K00:measured):** `witness_step`'s round-5d stale-close skip still
reads the wide identity. Its docstring names `misplaced_prints`' identity as its source, so the two owners
now disagree. With the step on, the skip fires on 15 of 252 live record-series pairs, against 2 under the
narrow rule. Where it fires, the record is served as HEAD serves it: the step loses reach, and no value is
corrupted. Round 5d is ruled (addendum 1845), so changing it needs its own measurement of what the step
then applies. It was not changed here.

**Stated limits:**

1. A real post-split print equal to the ONE last pre-split print, nearer the pre-split level, is deleted.
   On price alone it cannot be told from a stale print. C1 measures it at about 1 in 10 of the old rule's
   rate.
2. A late print that is not the last trade is no longer deleted after `bj`.
