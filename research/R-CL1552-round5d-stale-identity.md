# R-CL1552 — round 5d's stale-close skip reads the identity CL-1549 narrowed

*Session A7, F70-DATA-GAP-OPEN-ITEMS, 2026-12-22. CL-1552 (K00:measured, F70; vault ddc85a2a, door lines
03587342), the residual of CL-1549 (`research/R-CL1549-misplaced-prints-real-bars.md` section 15). This
note is the build's FIX_DRILL record. Neither the ruled switch (R-CL1114-1, addendum 1845, parked at
`research/data/R-CL1520/switch_unlanded.patch` until R-CL1520-1 is ruled) nor anything served today
moves: the skip runs only with `LOCATED_STEP` on.*

## Route (R4)

Claim: `adaptive_apex/series/split_adjust.py` `witness_step` refuses records it can read, because its
round-5d skip takes a coincidence on the tick grid for a stale close. Its code comment: *"round 5: the
session's last print, skipping trailing prints that repeat (to 1e-9) a price of the session before - HEAD's
stale-repeat identity (misplaced_prints)"*, and the test `any(abs(v[k] - x) <= 1e-9 * abs(x) for x in
prev)` takes ANY price of the session before.

- Step 1 (our own data): `research/cl1552/measure_live.out.json` (this note, section "Measured"). With the
  step on, 3 live records are refused by the skip on such a coincidence and read under the narrow identity.
- Step 2 (its own docstring): *"skipping trailing prints that repeat to 1e-9 a price of the session before
  (`misplaced_prints`'s stale identity, VWDRY.US 2021-05-07 19:30)"*. It names `misplaced_prints`' identity
  as its source. Since CL-1549 (93fb4eea) that identity reads: *"the identity now matches ONLY the raw price
  of the last pre-split bar, `bj - 1` - the last trade, which is what the text above says a stale print
  is"*. **Two owners now disagree (R4 clause (a)), and that disagreement is the finding.**
- Step 3 (provenance and its scope): round 5d was designed in `research/R-CL1114-1-located-witness.md`
  section 22 as *"HEAD's own stale-repeat identity (`misplaced_prints`; VWDRY.US 2021-05-07 19:30), no new
  constant"*: an identity defined BY REFERENCE, on the only stale print on record, which is the session
  before's LAST print. Its forcing world (round 5c's S7a, seed 20261219) is a planted stale close. Nothing
  measured the identity against ordinary equal prices; clause (c): that absence bounds nothing.
- Step 4 (consumer): `adjust` with the step on; where the skip fires, the record is served as HEAD serves it
  (raw). The consumer loses reach; no value is corrupted.
- Step 6 (the ledger): addendum 1845 rules round 5d on (*"YES FOR 8"*). The ruling adopted the design of
  section 22, whose identity is `misplaced_prints`'. See Classification.
- The claim survives: a defect of reach, not of value.

## Differential (FIX_DRILL step 4)

- **G1. The identity takes ANY price of the session before.** Separating evidence: the 3 live refusals
  (068270.KO 15m 2021-12-29, AI.PA 1h and 15m 2022-06-06) read RAW and seam-free once the identity matches
  only the session before's last print (`measure_live.out.json`, `narrow_seam_left` False, step at the
  bar 0.0 and -0.0035 against e -0.020 and -0.095). Predicts: narrowing changes no record whose close is a
  real stale print (VWDRY.US-shaped) and no record HEAD decides.
- **G2. The skip is right and the records are not readable.** If the coincidence marked a real problem
  (an unobserved close), the narrowed read would leave a seam on the served series or move a record HEAD
  decides. Separating evidence: 0 seams, 0 moved, 0 bars dropped (served lengths equal). G2 is refuted on
  the store.
- **G3. The row's own count is wrong in kind, not only in size.** The logged figure (15 of 252 against 2)
  counted skips on ALL calendar days near the record, with the witness days unfiltered
  (`research/cl1549/measure_live_all.py`, `stale_days`). Re-measured through `adjust` itself: 3 records
  change, out of 2272 readings on 738 series. The row's figure was an upper bound by a cruder walk; the
  defect stands, at 3 records.

Working diagnosis: G1, at the size G3 measures.

## Gap (FIX_DRILL step 5, R3)

**What is missing.** `witness_step` has no notion of WHICH earlier print a stale close repeats. The
identity it names as its source now asks for the LAST trade reported again; the skip still asks for any
equal price.

**What the system does today in its absence.** With the step on (the ruled switch, parked), the step refuses
3 live records whose close merely revisits a mid-session price of the day before, and serves them raw as
HEAD does. With the step off (today), nothing.

**What the mechanism does that the check does not require.** The checks here (the plants, the gate's G1)
need only that a mid-session coincidence changes no reading. The mechanism goes further: it puts the
step's stale-close test and the deletion rule's stale-print test on ONE definition again, so a future
change to what a stale print is reaches both consumers through the same words, and the skip keeps
refusing exactly the closes that are a stale print by that definition (the gate's G2, the F70 gate's S7).

## Classification (FIX_DRILL step 6)

Engineering, PROVISIONAL. No money, venue order, universe or compliance; no §51 or §46.3 amendment (no
check, scenario or threshold changes; the gate is new and research-only); no append-only rewrite, no
external send, **no new number**: `1e-9` and the loop are HEAD's.

**A settled ruling: does it re-open one?** Round 5d is ruled (addendum 1845). Its design (R-CL1114-1
section 22, item (1)) defines the skip as `misplaced_prints`' identity, *"no new constant"*. CL-1549 moved
that identity (PROVISIONAL, addendum 1879). This build keeps round 5d on the definition the ruling
adopted by reference, and re-runs the ruled gate's live criterion (C1: no record HEAD decides moves, no
seam left, the step applies records) and the F70 gate on the change. It is recorded as PROVISIONAL and
surfaced to amos-assistant: the ruled step's reach grows by 3 live records once the switch lands. If the
ruling is read as fixing the identity's text rather than its reference, this is reverted by one line.

## Pre-mortem (FIX_DRILL step 7)

*"Assume this fix failed in a month: why?"*

1. **A stale close that repeats a MID-session print.** A late-reported earlier trade printed as the
   session's last bar would be read as the close; the step would then read across a wrong close. Bounded:
   the step still needs `|step - e| <= WITNESS_TOL x |e|` against the vendor's own adjusted close and the
   step must stand `WITNESS_PLACE_K` deviations and beat every step within `MATCH_WIN`, so a wrong close
   off by more than a quarter of the factor is refused anyway; the live store's only stale print
   (VWDRY.US) is the last trade; regulated feeds flag late reports by condition code (FINRA 6380A;
   Brownlees & Gallo 2006 p. 11). Stated as a limit.
2. **A coincidence with the session before's LAST print.** On a coarse tick, an ordinary close equal to
   the last print of the day before is still skipped. That is the narrow identity's own stated limit
   (CL-1549 note, limit 1); the gate counts it (`mid_last_coincidence`) and does not score it.
3. **CL-1549 is reverted.** Then round 5d would again disagree with its source, the other way. The test
   file names the dependency; the two lines move together.
4. **The ruling is read as text, not reference.** Then the build is reverted (one line) and the 3 records
   stay HEAD-served. Nothing served is corrupted either way.

## Research (FIX_DRILL step 8)

The question is CL-1549's own (what is a stale print, and is equality with an earlier price evidence of
one), asked of a second consumer. The sources were read in full for CL-1549 this same day, under
addendum 1833; their rows are carried, not re-read.

| Grade | Source | Read | Says (verbatim) | Bearing |
|---|---|---|---|---|
| A | Brownlees, C. T. & Gallo, G. M. (2006), "Financial econometric analysis at ultra-high frequency: data handling concerns", *CSDA* 51(4): 2232-2245, doi 10.1016/j.csda.2006.09.030 | FULL TEXT, Florence working paper wp2006_03.pdf, sha256 c107d41ee0fa8229 (R-CL1549 section 8) | pp. 14-15: *"Ultra-high frequency series often contain sequences of equal prices which would lead to a zero variance"* | An equal price is ordinary; equality with any earlier print is weak evidence of staleness. Decides G1. |
| A | Harris, L. (1991), "Stock Price Clustering and Discreteness", *RFS* 4(3): 389-415, doi 10.1093/rfs/4.3.389 | the journal scan, reading list `Execution costs/040389.pdf` (R-CL1522 section 2) | *"Stock prices cluster on round fractions."* | Equal prices on a grid are common, more so where the session's range overlaps the day before's. |
| E | Hansen, P. R. & Luo, Y. (2023), "Robust Estimation of Realized Correlation", arXiv 2310.19992v2 | full text (R-CL1549 section 8) | §2.3.3: *"Zero increments in the data are consequently artifacts of market frictions, primarily price discreteness and stale prices, rather than a feature of the price process."* | **Argues the other way, in part:** stale prices DO make repeats, so the narrow identity is kept, not dropped. |
| B | Databento (2024-03-04), "Working with high-frequency market data: Data integrity and cleaning", https://databento.com/blog/data-cleaning (sells market data) | R-CL1549 section 8 | *"Anomalies are usually "true" behavior."* | Shapes the default: when in doubt, read the print as real. |

**Decide on A:** a close that revisits a mid-session price is an ordinary trade; only the last trade
repeated is a stale print by the definition both consumers name. **Against:** Hansen & Luo; the narrow
identity is kept.

## Reconciliation (FIX_DRILL step 9)

- **Code:** `witness_step` skips on any equal price; `misplaced_prints` (93fb4eea) on the last one only.
- **Vault / ruling:** round 5d is ruled as `misplaced_prints`' identity by reference (R-CL1114-1 section
  22; addendum 1845). CL-1549 (addendum 1879) narrowed that identity, PROVISIONAL.
- **Research:** a stale print is the last trade again; equal prices are ordinary.
- **Why they disagree:** an **unbuilt intent**: the reference was written as a copy, so when the source
  moved the copy did not. The build makes the copy follow its source.

## Measured on this tree (FIX_DRILL step 10)

Derived from data, the live store, read-only: `research/cl1552/measure_live.py` (variants from
`research/cl1552/narrow.py`, built from `witness_step`'s own source by one substitution), out
`research/cl1552/measure_live.out.json`. 738 intraday series with records and a witness, 2272 readings,
step on:
- step applications: WIDE 34 (gate 3/4's C1 count, unchanged), NARROW 37;
- readings that differ: 3, every one UNDISCRIMINATED (noise) under WIDE and APPLIED by the step under
  NARROW: 068270.KO 15m 2021-12-29 (factor 0.980392, step at the bar on the served series -0.0035), AI.PA
  1h and 15m 2022-06-06 (factor 0.909091, step 0.0); none leaves a seam; served lengths equal;
- records HEAD (step off) decides that move: 0 under either variant.

## Contract (FIX_DRILL step 11)

CL rows are not fix-loop rows (`fix_loop.py contract` refuses them; precedent addendum 1879). Written here,
before the fix:
- **Goes quiet:** the 3 live step-on refusals → read (`measure_live.py`); the gate's G1 on fresh seeds.
- **Must not move:** every record HEAD decides (C1 moved = 0); the stale-close refusals (gate G2, every
  planted stale close refused); the F70 gate step on, every invariant (S7 is round 5d's forcing world);
  step off, every reading byte-identical (`LOCATED_STEP` off never calls `witness_step`);
  `tests/test_cl1114_located_step.py`, `tests/test_cl1437_young_seam.py`, `tests/test_cl243_split_window.py`
  all pass.
- **By:** 2026-12-29.

## Plants (FIX_DRILL step 12)

`tests/test_cl1552_stale_close_identity.py`, written before the fix and run on HEAD (b4d35790):

| Test | Role | HEAD | Narrow (in-process) |
|---|---|---|---|
| `test_the_healthy_world_is_read_raw_at_the_records_first_bar` | healthy | pass | pass |
| `test_an_ordinary_close_that_revisits_a_mid_session_price_is_read` | RED plant, G1 | FAIL ((None, None)) | pass |
| `test_a_close_that_repeats_the_session_befores_last_print_is_still_skipped` | GREEN twin | pass | pass |

## Simulation (FIX_DRILL step 13)

**Simulation leg:** scripts/mc_cl1552_stale_close.py

Worlds and criteria are in the gate's docstring (G1 reach, G2 stale, G3 healthy, G4 the F70 gate step on,
G5 live). Arms: `narrow` (the candidate, from BASE's source by one substitution), `built` (the module as
built); plants `wide` (HEAD's identity; must RED G1) and `no_skip` (round 5d removed; must RED G2).

**Design, seen seed 1 only (nothing scored), `--no-live`:** narrow GREEN on G1-G4 (1797 `mid` worlds, 2 counted
`mid_last_coincidence`, 3 `mid_unplanted`; 1800 `stale`, 0 read; 0 healthy moved); plant `wide` RED on G1
(1795 of the 1795 scored `mid` worlds changed: HEAD's identity refuses every one); plant `no_skip` RED on G2
(1550 of 1800 stale closes read) and G4 (the F70 gate's S7, the world that forced round 5d). Corrected on the seen seed before any fresh seed ran, each recorded:
1. G1 first compared against NO_SKIP on every `mid` world; 2 worlds differed by a NATURAL coincidence of
   D-1's close with D-2's last print (the narrow identity's stated limit, not the plant). Then compared
   against the unplanted world; 21 differed because the plant REMOVED such a natural coincidence. Final:
   against NO_SKIP, with worlds whose D or D-1 close repeats the session before's last print counted
   (`mid_last_coincidence`) and not scored.
2. The `on` plant (D's own close) first took the nearest mid print of D-1 at any distance, which at
   factor 0.5 put a pre-split price on the post-split session (a misplaced print, not a coincidence). Now
   a mid print within 3 x sigma x sqrt(BPD) of the true close, falling back to D-1's close, else the world
   is counted `mid_unplanted`.

### Pre-registration (fixed before any fresh seed runs; the gate is committed ALONE after this section)

- **Gate:** `scripts/mc_cl1552_stale_close.py` at blob `0fd8807fd7019b50798f130c2cb45f8c9a379847` (committed alone, 880fc605; da79972b carried a string R24).
- **Fresh seeds:** 20270501 and 20270502 (never run; `grep` of research, scripts and artifacts finds them
  only in the gate's own usage line).
- **Runs, records under `artifacts/mc_cl1552/`:** (1) `--arm narrow` on both seeds, live included,
  BEFORE the build (run1, run2); (2) plants `--plant wide` and `--plant no_skip --no-live` on 20270501
  (plant_wide, plant_no_skip); (3) after the build, `--arm built` on 20270501, live included (run3).
- **Verdict rule (no tuning after this line):** GREEN iff runs 1-3 read PASS on every criterion (G1-G5),
  plant `wide` reads G1 FAIL and plant `no_skip` reads G2 FAIL. Anything else is the finding, recorded
  whichever way it goes, and the build does not land on a RED.
- **Not scored, reported:** `mid_last_coincidence`, `mid_unplanted`, `healthy_read`, G5's `differ` list.

### Results against the pre-registration (dd940bc3; gate blob 0fd8807f at 880fc605)

Records under `artifacts/mc_cl1552/` (run1, run2, run3, plant_wide, plant_no_skip, each with its log).

| Run | Seed | Arm | G1 (mid changed / scored) | G2 (stale read / 1800) | G3 (healthy moved) | G4 F70 step on | G5 live (wide -> arm applied; moved; seams) | Verdict |
|---|---|---|---|---|---|---|---|---|
| run1 | 20270501 | narrow | 0 / 1796 | 0 | 0 | 11/11 | 34 -> 37; 0; 0 | PASS |
| run2 | 20270502 | narrow | 0 / 1795 | 0 | 0 | 11/11 | 34 -> 37; 0; 0 | PASS |
| run3 | 20270501 | built | 0 / 1796 | 0 | 0 | 11/11 | 34 -> 37; 0; 0 | PASS |
| plant_wide | 20270501 | wide | **1796 / 1796** | 0 | 0 | 11/11 | not run | G1 RED, as required |
| plant_no_skip | 20270501 | no_skip | 0 | **1580** | 0 | **S7 False** | not run | G2 RED, as required |

Reported, not scored: `mid_last_coincidence` 0, 0, 0; `mid_unplanted` 4, 5, 4; healthy worlds read by
the step 1773, 1777, 1773 of 1800. G5's three differing readings are exactly the store leg's three.

**Verdict: GREEN** under the pre-registered rule. The built module scores as the in-process candidate on
every count (run3 = run1).

## Break-test before adopting (FIX_DRILL step 14)

- **Reused holdout.** Fresh seeds 20270501/02 ran once, after the gate (880fc605) and the
  pre-registration (dd940bc3) were committed; seed 1 was design only.
- **Hindsight labels.** The planted truth is set by construction (a mid-session revisit, or the last print
  reported again with the true close the bar before); the live leg's label is the served series' own
  seam against the vendor's adjusted close, computed by gate 3's C1 rule, not by this build.
- **Small N per cell.** Live: 3 records, an existence proof; rates come from 9 cells x 200 worlds x 3 kinds
  per seed.
- **Uncounted trials.** Two G1 definitions and one plant placement were changed on seed 1 (section
  Simulation, items 1-2), all before any fresh seed; one variant (narrow) was proposed and is the one built.
- **Cost differences.** None: a data-reading rule, no figure.
- **A settled ruling it re-opens.** Round 5d (addendum 1845): see Classification. The ruled gate's live
  criterion (C1) is re-run as G5 and holds; the change follows the ruling's own reference; PROVISIONAL and
  surfaced.
- **An existing module it duplicates.** None: it edits the one line round 5d owns.

## Triangulation (FIX_DRILL step 15)

**Agreement:** the three legs agree. Store: 3 live records refused on a mid-session coincidence are read
seam-free, 0 moved. Simulation: the coincidence changes no reading in 0 of 5387 scored worlds under the
narrow identity, against every one under HEAD's, while every planted stale close is still refused and the
F70 gate's S7 (round 5d's forcing world) stays True. Research: an equal price is ordinary; the last trade
reported again is the stale print. They would DISAGREE on one case none can settle: a late print that is
not the last trade becoming a session's close (pre-mortem 1), which no leg models; stated as the limit.
