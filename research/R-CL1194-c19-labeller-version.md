# R-CL1194: c19 reads GREEN on records made by a labeller the estimator no longer ships (F130 / CL-1194)

Session A4, worktree wt-A4, 2026-12-10. The hand came from amos-assistant, under batch B-2026-12-10 ("yes", Hussain, 2026-12-10).
Judged STANDS NARROWED, BUILD, in `audit/handbacks/depth_judge/R10 judge scope 3 of 6.txt`, cluster B9:
*"c19 reads not GREEN on a record older than LABELLER_VERSION or without a version, for both inputs; a FILTERED-2
record is written."* The narrowed-out clause, *"self-agreement is not accuracy"*, waits on ruling Q8 (§35/§51) and is
**not built here**.

## 1. Route (R4, in order; the step that answered)

**The claim, with its file and quote.** `adaptive_apex/health/monitors.py` `c19`, at HEAD f77d5b11, returned
`GREEN if not problems` where `problems` read only `regime_lag_dial_bars`, `trial_id` and `per_instrument`. Nothing in
it reads the labeller or the date that made either record.

1. **Our own cached data.** Both live records were read (section 9). `data/forward/regime_lag_dial.json` says
   `"measured_on": "2026-08-28"`. `data/loop_state/regime_estimator_accuracy.json` has no date at all; its file mtime
   is 2026-09-12. Neither carries a `labeller_version` key.
2. **The failing thing's own docstring.** c19's comment is *"regime detection: lag MEASURED and accuracy scored"*. It
   says nothing about which labeller.
3. **The provenance and its scope.** `runtime/regime_estimator.py` says *"FILTERED-1 is the unbounded labeller every
   record before 2026-10-09 was made with"*, and that a record that *"re-derives them later to score a forecast, must
   say which one, or a forecast made under one is scored under the other."* `LABELLER_VERSION = "FILTERED-2"`. So both
   records are FILTERED-1 records by date. **This step answered:** the owner declares the rule, and c19 does not
   apply it.
4. **Who consumes the value.** c19's verdict goes to the harness ledger and the board. The lag dial's NUMBER also
   feeds `scripts/loop_background.py` `_class_dial_measure` (the "session" class dial, gate 1's regime-lag door).
   This build does not touch that number (section 5).
5. **What actually happened.** c19 read GREEN on the live stores at HEAD (section 9).

Clause (c) applies. FILTERED-2's 1,008-bar depth explains why a FILTERED-1 score is not the shipped labeller's. It
places no bound on how far apart the two are, so that gap was measured (section 9).

## 2. Check what exists (S3)

- `tools/capability_inventory.py --check labeller_version` returned two modules: `runtime/regime_estimator.py`
  (`LABELLER_VERSION`, `LABELLER_DEPTHS`, `labeller_depth`, which refuses an unknown version) and
  `scripts/regime_estimator_accuracy.py`, the accuracy writer.
- `research/trial_registry.py` already reads the labeller from `regime_estimator` (lines 250-254). This build
  imports the same owner and restates nothing.
- `--check regime_lag_dial` returned `scripts/mc_regime_lag_statistic.py` (CL-03), which is a gate about which
  statistic, not a writer. Grep found **no writer of `data/forward/regime_lag_dial.json` in the repo**. The file was
  made once, by hand, on 2026-08-28.

## 3. Differential

- **G1 (taken): c19 has no reading of the labeller.** The accuracy writer stamps none, so a superseded measurement
  reads as current. Separating evidence: re-scored on the same cache, the live accuracy record reproduces FILTERED-1
  within the cache's growth, and FILTERED-2's scores are lower by up to 13 points (section 9).
- **G2: the labeller change does not move what c19 certifies, so there is no defect.** Refuted for accuracy by the
  same measurement. For the lag dial's median it HOLDS (0.0 under both), but misses and worst lag move (section 9).
- **G3: c19 lacks an AGE bound (days since measured).** Rejected. An age bound is a new number in a health verdict,
  and it would not tell the two labellers apart: a FILTERED-1 record written yesterday is still wrong. The version is
  the cause, and a record without one is read as not current, which covers age for the unversioned records.

## 4. Gap (R3)

**What is missing:** a statement on each regime record of which labeller made it, and a reading of that statement in
the health check that certifies the records.

**What the system does today without it:** c19 certifies "causal-vs-hindsight accuracy scored per instrument" GREEN
from a FILTERED-1 score (2026-09-12) for a FILTERED-2 estimator, and the lag dial likewise (2026-08-28). The writer
would write another unstamped record the next time it ran.

**What the mechanism does that the check does not require:**
1. The writer scores at the stamped labeller's OWN depth (`filtered_labels(window, depth=labeller_depth(v))`), so the
   stamp and the computation cannot part. The check asks only for a FILTERED-2 record.
2. A labeller that `regime_estimator` cannot reproduce reads RED, not AMBER.
3. The record states when it was measured (`--measured-on`), and the writer's destination is a parameter (`--root`).
4. The writer goes through `durable_replace` (kill-safe), not a bare `write_text`.

## 5. Classification

This changes a health verdict and one research script's record. It touches no money, venue order, universe or
compliance; makes no §51 or §46.3 amendment; rewrites no append-only store; and sends nothing outside. **No new number
enters a decision path.** `LABELLER_VERSION` is imported, and AMBER is the estate's existing verdict for a stale
artifact (`monitors.py`, the artifact-age check). Not parked.

**The lag dial is deliberately not rewritten.** Its number feeds gate 1's regime-lag door in `loop_background`.
Re-measuring it is a separate act with no writer to do it, and it needs its own KC4 trial registration. It is a
leftover (section 12), and c19 reads it AMBER until it is done.

## 6. Pre-mortem

Assume this failed within a month. Why?

- **AMBER is ignored for good, because a stale lag dial blocks nothing.** Polyzotis et al. (section 7) argue that
  validation should alert. The AMBER names "re-measure it", and the leftover goes to a row, so it is not left to the
  colour alone.
- **FILTERED-3 ships and every record goes AMBER on that day.** That is intended: it is the staleness cost Sculley
  et al. name.
- **The writer runs from a worktree and writes the worktree's own `data/`.** Hence `--root`, and the FILTERED-2 record
  is written with `--root` set to the live tree.
- **Another reader keys on c19 being GREEN.** Checked: c19's outcome is read by the harness ledger and the board, and
  no gate in the code keys on it.

## 7. Research, graded (searched 2026-12-10; each source was read for an earlier note, cited where)

| Grade | Source | Quote or finding | Use |
|---|---|---|---|
| B | Sculley et al., *Hidden Technical Debt in Machine Learning Systems*, NeurIPS 2015, "Unstable Data Dependencies", quoted from the proceedings PDF in `research/R-CL460` section 2 (practitioners at a firm selling ML infrastructure) | *"create a versioned copy of a given signal ... Versioning carries its own costs, however, such as potential staleness"* | shapes the stamp: a record names the version it was made by, and its staleness is SAID, here as AMBER naming the newer labeller |
| A | Sculley, D. et al. (2015), the same paper, read for an earlier note | *"some input signals are unstable, meaning that they qualitatively or quantitatively change behavior over time"* | the labeller is such a signal: FILTERED-1 to FILTERED-2 changed the scores qualitatively (section 9) |
| A | Breck, Cai, Nielsen, Salib, Sculley, *The ML Test Score*, IEEE BigData 2017 | "Monitor 2: Data invariants hold in training and serving inputs" | the invariant is "the certified record was made by the serving labeller", checked at every run |
| A | Polyzotis, Zinkevich, Roy, Breck & Whang, *Data Validation for Machine Learning*, MLSys 2019 | validation ALERTS, it does not block | **THE SOURCE THAT ARGUES THE OTHER WAY** against making a stale record RED. Taken: stale is AMBER; only an unreproducible labeller is RED |
| B | W3C PROV-DM (a W3C Recommendation; a standard, not a replicated result) | provenance exists to let someone else assess a value | the record carries its labeller and its date on the record itself |

Grades: A decides (check the invariant at every run, and alert rather than block); B shapes (the stamp and the named
staleness).

## 8. Reconciliation

- **Code (what runs):** c19 reads no version, and the writer stamps none.
- **Vault and ledger (what was ruled):** FILTERED-2 shipped 2026-10-09 (F60, `research/R-F60-regime-estimation-window.md`),
  and the owner's docstring requires a record to say which labeller made it. The judge's B9 text asks for exactly this
  check.
- **Research (what is known):** version the dependency, and alert on drift.

They disagree in one place: the owner's rule was written into `regime_estimator` but never into the two records'
writer or their reader. **Cause: unbuilt intent**, the second of addendum 411's three causes. The judge's "for both
inputs" reconciles with the missing lag dial writer through the AMBER and the leftover: the check is built for both,
the record is written for the one input that has a writer.

## 9. Measured on our stores

Measured on this tree at f77d5b11 against the live tree's `data/cache` and records (scratch scripts
`cl1194_measure.py` and `cl1194_lag.py`, output kept in the scratchpad):

**c19 on the live stores at HEAD:** `GREEN | lag dial 0.0 bars (worst-median, KC4-cited); causal-vs-hindsight
accuracy scored per instrument`. **After the build:** `AMBER | lag dial names no labeller version ... measured_on
2026-08-28; accuracy record names no labeller version ... measured_on unstated`.

**Accuracy: the live record against a re-score under each labeller (agreement, n):**

| instrument | record | FILTERED-1 now | FILTERED-2 now | FILTERED-2 edge over baseline |
|---|---|---|---|---|
| AMD_US | 0.9605 (8,968) | 0.9599 (9,030) | 0.9030 | +0.204 (record +0.261) |
| AAPL_US | 0.9049 | 0.9044 | 0.8160 | +0.116 |
| MSFT_US | 0.9300 | 0.9300 | 0.8522 | +0.146 |
| JNJ_US | 0.8954 | 0.8985 | 0.7675 | +0.058 (FILTERED-1 +0.189) |
| XOM_US | 0.9379 | 0.9366 | 0.8215 | +0.127 |
| BTC-USD_CC | 0.8468 | 0.8459 | 0.8740 | +0.151 |
| ETH-USD_CC | 0.8469 | 0.8435 | 0.8239 | +0.093 |
| SOL-USD_CC | 0.8407 | 0.8381 | 0.8279 | +0.069 |

The record IS FILTERED-1, matching to within about 0.003, with n grown by about 62 bars of cache. FILTERED-2 agrees
less on 7 of 8 instruments, by up to 13.1 points (JNJ_US). Every edge stays positive. *(The FILTERED-2 smaller agreement
against an UNBOUNDED smoother is itself part of Q8's question, "is self-agreement accuracy?": reported, not acted
on.)*

**The lag dial under each labeller,** on the five instruments the dial names (`*_US_daily.csv`):

| instrument | median F-1 / F-2 | worst F-1 / F-2 | unresolved F-1 / F-2 |
|---|---|---|---|
| EFA | 0.0 / 0.0 | 11 / 29 | 75 / 105 |
| GSG | 0.0 / 0.0 | 22 / 22 | 54 / 65 |
| IEF | 0.0 / 0.0 | 13 / 40 | 48 / 92 |
| SPY | 0.0 / 0.0 | 28 / 28 | 49 / 101 |
| VNQ | 0.0 / 0.0 | 13 / 24 | 77 / 60 |

The dial's own figure, the worst median, is 0.0 under both, so the door's number would not move. The misses it
reports beside it roughly double on IEF and SPY. That is CL-03's stale-share question, noted here and not acted on.

## 10. Contract

- **Goes quiet:** the false GREEN. c19 reads GREEN only on records made by the shipped labeller.
- **Must not move:** c19's RED readings (trial id, bars figure, per-instrument scores; the existing
  `test_c19_fires_on_lag_without_kc4_trial`), the SKIPPED reading when both records are absent, the lag dial's number,
  and `loop_background`.
- **By:** the first nightly on a release carrying this build. c19 reads AMBER on the lag dial alone once the
  FILTERED-2 accuracy record is written.

CL-1194 is not a fix-loop queue row (`fix_loop.py take` refused it: "only the checker opens rows"), so the contract is
written here and in the addendum.

## 11. Plants

`tests/test_cl1194_c19_labeller_version.py`: 6 RED plants and 4 GREEN twins. On HEAD f77d5b11 the 6 plants failed and
the 4 twins passed. After the build, 10 of 10 pass.

**Simulation leg (planted run):** tests/test_cl1194_c19_labeller_version.py

No figure, threshold or policy in a decision path moves, so no Monte Carlo gate is owed (drill step 13). The planted
run is the leg.

## 12. Break-test before adopting (drill step 14)

| Item | Reading |
|---|---|
| reused holdout | none: nothing is selected or fitted |
| hindsight labels | the smoother is the §35 scoring target, unchanged. Whether it is a fair oracle is Q8, not built |
| small N per cell | 8 instruments and 5 instruments, each with thousands of bars. The finding is a level shift on 7 of 8, not a fit |
| uncounted trials | none: no strategy or config is chosen. The lag dial's re-measure would need its own KC4 trial, which is why it is not done here |
| cost differences | none |
| a settled ruling it re-opens | none. F60's FILTERED-2 ruling is applied, not reopened. Q8 is left to Hussain |
| an existing module it duplicates | none: the version and depth come from `regime_estimator`, and the writer stays the one writer |

**Leftovers:**
- The lag dial has no writer and stays FILTERED-1 (AMBER). It needs a writer and a KC4-registered FILTERED-2
  re-measure, plus a check that `loop_background`'s cached class dials (`DIALS`) name their labeller too.
- c19's G-lens `SNAPSHOT_G[19]` asks for `trial_id` and `measured_on` but not `labeller_version`.

## 13. Triangulation

**Agreement:** the three legs agree. The literature (A) says to check at every run that the certified record was made
by the serving labeller, and to alert rather than block. Our stores (measured) show the live accuracy record is
FILTERED-1's, and FILTERED-2 scores lower by up to 13 points. The planted run fails on HEAD on exactly those shapes and
passes after the build.

They DISAGREE on the lag dial. The measurement says its number does not move (0.0 under both), while the rule says the
record is stale. The build follows the rule (AMBER), and the leftover says the re-measure would leave the door's
number where it is.

## 14. Dated addition, 2026-12-10, after the build (853f8023): the lag dial's door is retired, logged as CL-1385

Section 12's first leftover is narrower than written there. `scripts/loop_background.py` `class_dial` says of itself
*"RETIRED 2026-11-16 (CL-719, ruled option (A); CL-715 resolved by retirement) ... Nothing in the loop calls it."*, and
`adaptive_apex/health/store_liveness.py` records the class-dial store as retired by CL-719. So no code path reads the lag
dial's number any more, and nothing writes it. After this build, and after the FILTERED-2 accuracy record was written
(2026-12-10, `--root` the live tree), c19 on the live stores reads `AMBER | lag dial names no labeller version (made
before FILTERED-2 or by an unstamped writer; measured_on 2026-08-28)`, and no act the estate performs clears it.

Each of the two ways out is beyond an engineering fix, so it is **logged, not built** (CL-1385, through the door,
cluster F130, owner A4):
- **Re-measure the dial under FILTERED-2.** That registers an `ESTIMATOR_CONFIG` trial, and `trial_registry.TrialType`
  says *"the deflation hurdle is computed from this list"*. A trial added in a health build would move every score's
  hurdle, which is a decision-path effect (drill step 6: STOP).
- **Stop c19 reading the dial.** `amos_health_checker_v10.yaml` names Q19 *"regime lag"* (the troubleshooting entry
  for "Pass rate collapsed") and asks for a *"measured lag distribution published"*, so this changes what the governing
  check asks (G3).

The contract in section 10 stands as built: c19 is AMBER on the lag dial alone, and the false GREEN is gone.
