# R-CL1397 — the T1 paper engines book a close on another scale as a return

Session A1, worktree wt-A1, 2026-12-11. Cluster F320-T1-EQUITY-UNMARKED-STEP, row CL-1397
(eng, ruling no), handed by amos-assistant from batch B-2026-12-11c. Found by A4 in F101 /
CL-1183 step 1 (`research/cl1183_find_step.py`, 38370b95).

## 1. Route (R4, the defect claim with its file and quote)

**The claim.** `adaptive_apex/testing/t1_paper.py` `step_paper` marks a held leg by
`equity *= px / prev_px                 # mark to close` and never asks whether `px` and
`prev_px` are on one scale; a bar it has processed is never revisited (its docstring:
*"Idempotent: bars at or before the last processed date are skipped."*). So one bad print is
a permanent step in the leg's path.

Steps, in order:

1. **Our own cached data.** `data/tester/t1_state.jsonl` (live tree), S-BG-7900, held since the
   2026-09-24 fill at `hold_px` 0.937352397. The engine's equity is `close / fill` while held,
   so the closes it stepped on are recoverable: 2026-10-08 `0.978961364266264 x 0.937352397 =
   0.91763`, 2026-10-09 `0.9580076735052739 x ... = 0.89799`, 2026-10-10 `959.0991587521312 x
   ... = 899.0`. The exit on 2026-10-11 records `decision_price` 0.89630001783371 (the 10-10
   close as the NEXT window served it) and fill 0.8949447942888693, and equity
   959.099 x 0.89494 / 0.89630 = 957.649, exactly the stored row. **So the engine saw a 10-10
   close of 899.0 on one cycle and 0.8963 on the next.** The cache today
   (`data/cache/MXNZAR_FOREX_daily.csv`) carries `2026-10-10,0.89630001783371` with O=H=L=C
   (`MXNZAR_FOREX_ohlcv.csv` row 9589), a Saturday: the vendor's partial-bar signature.
   `data/cache/vintages/MXNZAR_FOREX_daily.jsonl` starts at 2026-10-17, and
   `data/tester/consumed_bars.jsonl` holds no MXNZAR row: the 899.0 bytes are not on record.
   No x10 value exists in any MXNZAR cache file today (1h, 15m, ohlcv, daily, fx_candles).
2. **The failing thing's own docstring.** `step_paper`: *"Idempotent: bars at or before the last
   processed date are skipped."* Nothing in it, or in the three other engines, bounds a close
   ratio.
3. **Provenance and its scope.** `adaptive_apex/testing/forward_series.py` (CL-482, built
   2026-11-03, after this step): *"A 24/7 or fx holder's paper step marked equity and took a
   decision on a bar the vendor was still writing ... and never revisited it, because
   `step_paper` skips every bar at or before its last date."* That is this mechanism, for a
   partial bar. Its scope is the record's completeness, not the value: a SETTLED bad print
   passes it.
4. **Who consumes the value.** `paper_rate.restated_bar_path` (the T2 sizer's path reader)
   passes the step through; `budget_estimator.paper_book_es` (A4, F101) now leaves a path with a
   step of `UNMARKED_RESCALE` or more out of the paper book, a reader-side exclusion;
   `forward_exposure.classify_leg_step` reads the leg by bars and age only.
5. **The store that records what happened.** `data/tester/telemetry.jsonl`: no `series_rebase`
   for S-BG-7900, so it is not a declared series change (`series_seam`).
6. **The ledger.** No ruling on a price-scale guard for the forward stage. `outlier_policy.py`
   (F18 / CL-97) states the estate's policy: data errors are excluded, and *"on a live feed the
   right neighbours do not exist yet, so live ingest QUARANTINES"*.

**Answered at step 1** (the arithmetic of our own store), sharpened at step 3. The vendor's
fault cannot be proven from records (the bytes are gone); the engine's fault is certain: it
booked a x1001 close ratio. R4 clause (c): CL-482's declared scope explains why it did not
catch this, never that nothing is wrong.

## 2. Differential

- **G1, the engine books any close ratio** (chosen). Evidence: the store arithmetic in §1 is
  exact to the stored digits; the next window's corrected bar did not undo the step because the
  engine never revisits.
- **G2, an unmarked series rebase** (the row's other reading). Evidence against: a rebase is
  a declared series change (`scoring_spec` tag); S-BG-7900 has no tag, no `series_rebase`, and
  the step reversed in the vendor's own series a day later (0.8963 served for 10-10 on 10-11).
  A rebase does not revert.
- **G3, an engine unit change** (equity rescaled x1000 by code). Evidence against: 48 other legs
  stepped through the same release with no step at x10 (§8), and the exit's arithmetic on 10-11
  is ordinary.
- **G4, the partial-bar defect CL-482 already closed.** Partly: the cause is likely the
  newest-bar class CL-482 now holds back, but a settled bad print would still be booked, and
  nothing would name it. So CL-482 is not the whole fix.

## 3. Gap (R3)

**What is missing.** The T1 forward engines (`step_paper`, `_step_paper_delayed`,
`step_paper_averaged`, `_step_averaged_delayed`) have no check that a close is on its
predecessor's scale before marking by their ratio, and no record of a bar they refused.
**What the system does in its absence.** It books the ratio as performance, for good, because a
processed bar is never revisited; every path reader inherits it; A4's reader-side exclusion
covers one reader (the paper book) and only by dropping the whole leg.

**What the mechanism does that the check does not require.** (1) It acts at the SOURCE of the
path, so every reader is protected, not only the paper book. (2) It HOLDS rather than drops:
the bar is retried next cycle, so a corrected print steps exactly as if it had never been wrong
(plant `test_a_corrected_print_steps_next_cycle_as_if_never_wrong`), and the leg keeps its path.
(3) A persisting scale change is never silently booked or silently skipped: the snapshot
carries `scale_break` (date, both closes, ratio, bound, rule) and the period reads the leg
STUCK with that reason, not WAITING or STALE. (4) Non-positive closes are held too. (5) One
owner for the bound (`budget_estimator.UNMARKED_RESCALE`), read at call time, never copied.

## 4. Classification

Not money, a venue order, the universe or compliance: T1 is the paper station; T2 places orders
off its own gate (`forward_series.py`: *"T2 places orders off its own gate and never off a T1
pending decision, so no live order moves"*). No §51/§46.3 amendment, no append-only rewrite
(the S-BG-7900 rows stay as they are; the store is never rewritten), no external send.
**No new number:** the bound is A4's `UNMARKED_RESCALE = 10.0` (R-CL1183-1, PROVISIONAL,
chosen a priori: an order of magnitude), read from its one owner. If R-CL1183-1's figure
moves, this moves with it. Not parked.

## 5. Pre-mortem

Assume this failed in a month. Why?
1. **A genuine order-of-magnitude day** on a leg (a crypto microcap re-listing) is held forever
   as a scale break. Answer: it is held NAMED (STUCK, with the ratio), so a person reads it; the
   live T1 instruments are fx, large equities and BTC (§8: none has a x10 day since 2026-08-01).
   Carried as a LIMIT.
2. **A bad print already booked before this build, still served,** holds the bar after it (the
   way back is the same change of scale). Pinned as a LIMIT test; S-BG-7900 is not that case
   (its window is corrected).
3. **A slower drift** (x3 a day for three days) passes. The bound is for a change of scale, not
   for outliers; `outlier_policy`'s neighbour rule owns those on history. Carried as a LIMIT.
4. **The hold hides a vendor outage** as a quiet leg. Answer: STUCK, not WAITING; the
   exposure period's worst status reads it.

## 6. Research, graded

### 6a. Graded source table

The sources are those the estate already read in full and graded in `outlier_policy.py` and
`forward_series.py`; quoted from those modules, not re-fetched in this session.

| Grade | Source | Quote | Scope |
|---|---|---|---|
| A | Barndorff-Nielsen, Hansen, Lunde & Shephard (2009), *Econometrics Journal*, rule Q4 (as graded in `research/outlier_policy.py`) | *"Delete entries for which the mid-quote deviated by more than 10 mean absolute deviations from a rolling centered median"* | needs neighbours on both sides; a history rule, not a live one |
| A | **argues the other way**: Arnott, Harvey & Markowitz (2019), *J. Financial Data Science*, item 3(d) (as graded in `outlier_policy.py`) | *"Do not arbitrarily exclude outliers ... no influential observations should be deleted. Assuming the observation is based on valid data, the model should explain all data"* | exclusion only with an economic case made before the model; this hold is a stated a-priori rule for invalid data, and a real loss stays in (twin `test_twin_a_genuine_halving_is_booked_not_held`) |
| B | (EODHD sells the data) EODHD documentation, as quoted in `testing/forward_series.py` | *"Treat the last row of a 24/7 series as a partial bar that is still being written, not a settled close"* | the vendor's own warning that its newest row is provisional; it names no scale fault |
| E | how often the vendor serves a decimal-shifted settled close on a T1 instrument | — | worth pre-registering once `consumed_inputs.jsonl` and the vintages carry a year; today 0 on T1 instruments since 2026-08-01 (§8) |

### 6b. What the sources settle

BNHLS settle that a data error is judged against its neighbours, which a forward step does not
have; AHM settle that exclusion must be stated a priori and must not remove real losses. Both are
met by a HOLD at an order of magnitude, stated before any reading, that a real halving passes.
Neither source names a bound for a change of scale; the bound is A4's, chosen a priori (E).

## 7. Reconciliation

Code: the engines book any ratio (`t1_paper.py`). Vault: CL-1397's row says *"Whether the engine
rescaled equity (a unit change) or a rebase went unrecorded is UNMEASURED"*; §1 measures it:
neither. The close stepped on was 899.0 for one cycle, the vendor's, and the engine booked it.
Research: data errors are excluded by a stated rule; live ingest quarantines
(`outlier_policy.py`). They disagree because of **an unbuilt intent**: the quarantine
`outlier_policy` names for live ingest (R6Z, `runtime/data_integrity.py`) is wired to the
runtime pipeline, never to the T1 forward step, which is a live ingest of the newest bar.

## 8. Own measurement (measured on this tree, 2026-12-11)

`research/measure_cl1397_scale_break.py` on the live tree, output
`artifacts/cl1397_scale_break/measure_20261211.json` (derived from data):
- `data/tester/t1_state.jsonl`: 49 legs; **one** booked step at x10 or more either way:
  S-BG-7900 2026-10-09 0.9580076735052739 -> 2026-10-10 959.0991587521312.
- `data/cache/*_daily.csv`: 1,349 files; consecutive closes at x10 or more (or non-positive) on or
  after 2026-08-01: 23, in 3 files, all crypto tokens with no T1 leg (JUP-USD 21, ACA-USD 1,
  ARX-USD 1). **None on a T1 instrument:** the hold stops no live leg today.

## 9. Simulation

**Simulation leg (planted run):** tests/test_cl1397_scale_break.py

No figure, threshold or policy value is chosen here (the bound is read from
`budget_estimator.UNMARKED_RESCALE`), so no `mc_` gate is owed; the run is the replay of §8 and
the plants. Plants, `tests/test_cl1397_scale_break.py`: 16 collected. On HEAD b2d2b915's engine
and `forward_exposure.py`: 13 failed, 3 passed (`research/cl1397_head_run.txt`): 10 plants fail
because the step is booked or the leg reads WAITING, 3 fail because the helper is absent
(`_scale_break`, the bound's owner); the 3 green twins pass on both. On the build: 16 passed.
The S-BG-7900 replay (`test_the_s_bg_7900_closes_are_held_at_2026_10_10`) uses the closes the
engine stepped on (§1) and is held at 2026-10-10 with ratio 899.0/0.89799.
Scenario coverage: BNHLS's isolated print (held, then stepped corrected), a decimal shift down,
a non-positive price, a persisting change and a genuine large loss each have a test.

## 10. Break-test, the seven items

| Item | Reading |
|---|---|
| reused holdout | none: no holdout is read |
| hindsight labels | none: the hold reads only the closes the step is handed, at the step |
| small N per cell | the bound is not fitted; §8's census is a count, not an estimate |
| uncounted trials | none: no candidate is chosen |
| cost differences | none: a held bar is not filled; a fill's charge is unchanged |
| a settled ruling it re-opens | none: R-CL1183-1's figure is read, not re-decided; CL-482's trusted prefix is untouched (the hold runs on what it keeps) |
| an existing module it duplicates | `outlier_policy.neighbour_flags` needs right neighbours (a history rule); `data_integrity` R6Z is the runtime pipeline's; `budget_estimator` is one reader's exclusion. The hold reuses the bound and duplicates none |

**Agreement:** the three legs agree that a print on another scale is a data error to be kept
out of the path by a rule stated in advance (code, after the build; `outlier_policy`'s policy;
BNHLS and AHM). **They disagree** on what to do with the bar: BNHLS delete it on history, AHM
warn against deleting real data; the hold does neither, it retries the bar until the vendor's
value is on scale, so a real move of that size is never lost, only held and named.

## 11. Stated limits, carried

- A genuine order-of-magnitude close holds the leg (STUCK, named) until a person reads it.
- A bad print booked before this build and still served holds the bar after it
  (`test_limit_a_bad_print_already_booked_and_still_served_holds_the_next_bar`).
- The cause of 2026-10-10's 899.0 is not on record (vintages start 2026-10-17); CL-482 now holds
  back a partial newest bar, which is the likely class.
- The bound is R-CL1183-1's, PROVISIONAL; it moves if that ruling moves it.

### Break test F320-T1-EQUITY-UNMARKED-STEP#1
*(Session A11, worktree wt-A11, 2026-12-11; performed on bcfe8c44 by a session that did not write the build.)*
- attack the check's own claim :: `research/data/R-CL1397/breaktest_probe.txt` (an inf close is HELD; a NaN close STEPS, since NaN fails both comparisons in `adaptive_apex/testing/t1_paper.py:362`; not live: `adaptive_apex/data_vendors/market_data.py:1129` refuses a non-finite vendor value, CL-1268, so a NaN cannot reach the engine from the vendor path; carried as a LIMIT)
- include files I did not write :: `research/data/R-CL1397/breaktest_peer_tests.txt` (tests/test_t1_paper.py and tests/test_forward_exposure.py with the plants: 43 passed)
- vary the world size :: `research/data/R-CL1397/breaktest_probe.txt` (ratios 9.99 and 0.1001 step, 10 and 0.1 hold, 0.5 and 2 step: the bound is inclusive both ways, as budget_estimator.py:425 reads it)
- try the obvious fix and show it is wrong :: `tests/test_cl1397_scale_break.py:89` (deleting the bar, BNHLS's history rule, would lose a persisting real rescale; the hold keeps it named every cycle, and `tests/test_cl1397_scale_break.py:79` shows a corrected print steps as if never wrong)
- run it where I did not write the tests :: `research/data/R-CL1397/breaktest_peer_tests.txt` (run in wt-A11 by A11; the build is A1's)
- reproduce on the unchanged code first :: `research/cl1397_head_run.txt` (13 failed, 3 passed on b2d2b915)
- walk it on the AST, not on a string :: `research/data/R-CL1397/breaktest_probe.py` (ast.walk finds one _scale_break call in each of the four engines: step_paper, _step_paper_delayed, step_paper_averaged, _step_averaged_delayed)
