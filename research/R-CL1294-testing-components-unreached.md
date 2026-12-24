# R-CL1294 — six testing components built, tested, and reached by no standing loop

Session A12, F01-JUDGE-VALIDATION-SET hand #5, 2026-12-23. **RESEARCH ONLY to station 3** (held by the build
order: F21-GOVERNANCE-TOOLING is ALONE and building; not a ruling hold). Base `71e60169c`. Research claims
nothing (`tools/fold_claim.py`'s own rule); the claim is taken at BUILD start.

## 1. Route (R4, the defect claim with its file and its quote)

**The claim:** the six components the row names answer pre-scaling questions, and no creation, paper or live
decision ever sees an answer.

| Step | Read | Answer |
|---|---|---|
| 1 own cached data | `research/cl1294/measure_2026-12-23.json` (s4) | the offline backtests carry the answers (777 KC5, 1369 edge-decay, 1041 shortfall readings in `data/backtests/**/post_test.jsonl`); the loop's judged rows carry none of them |
| 2 the thing's own docstring | `research/edge_decay.py`: *"`contradicts_durability_claim()` asks whether the measured decay agrees with what the judges said in advance. That is the calibration loop the README describes and nothing implemented"* | the module itself names the missing caller |
| 3 provenance and scope | `research/cross_asset_validation.py`: *"`kill_criteria.KC5_MISSING` refuses to evaluate it"*; ruled method R-KILL-6 (ledger line 20458): *"KC5's method is ratified"* | the METHOD is ruled; nothing ruled that it runs only offline |
| 4 who consumes | `git grep` at HEAD, non-test, non-`mc_` callers (s2) | components 1, 3 reach only `measurement_runner.py` / `run_specifications.py` (offline); 2's rolling arm only `run_specifications.walk_forward_score`; 6 only `scripts/replay_judged_row.py` by hand; 5's `t2_live_gate.shortfall_vs_twin` none |
| 5 the store of what happened | `data/loop_state/bg_failures.jsonl`: 93 of 7,163 rows carry the CL-827 `inputs` manifest (2026-12-08..2026-12-22); `bg_passes.jsonl`: 0 of 57; no replay record anywhere | the precondition of component 6 is written and never consumed |
| 6 the ledger | addendum 620 (per-fold signs *"recorded on every judged row, not a door"*); R-CL-23 *"PBO is recorded, not gated"*; F01's cluster note (`tools/fold_clusters.py:125`): *"Needs a shadow design so turning them on does not silently re-judge the existing book"* | the ruled posture for validators is RECORD, NOT GATE |

**The step that answered: 4**, confirmed by 5. The claim SURVIVES (clause b does not apply: the steps returned
callers, and the callers are offline). Defect stands as written: `scripts/loop_background.py:3700`, *"Recorded;
`gates` is False and nothing above reads it"* — the manifest, and only the manifest.

## 2. Check what exists (drill step 3)

`tools/capability_inventory.py --check` per noun, 2026-12-23: `cross_asset_validation` (1 module),
`walk_forward` (15), `edge_decay` (3, incl. `parameter_plateau`), `implementation_shortfall` (1),
`replay_judged_row` (2: `research/judged_replay.py`, the script), `next_ramp_step` (`testing/t2_live_gate.py`
+ mc_ scripts). Non-test callers at HEAD (`git grep`, excluding each module itself and `scripts/mc_*`):

* KC5: `research/measurement_runner.py:45`, `scripts/run_specifications.py:68`. **Offline only.**
* rolling walk-forward: `run_specifications.py:2134` `wf.compare_windows`; the loop's own walk-forward is
  `research/fold_refit.py:396` `wf.plan(..., anchored=True, ...)`. **Rolling never in the loop.**
* edge decay: `measurement_runner.py:297` (`trend` only). `three_plateau`, `contradicts_durability_claim`:
  **no caller at all**.
* TCA: `measurement_runner.py:48` (backtests). `scripts/t2_live_run.py:1738` DOES read live costs through
  `exchange_rate_wire.live_shortfalls` (T-R8); `t2_live_gate.shortfall_vs_twin` (T-R2, live minus twin, Perold
  parts, re-based by CL-1197 at 59ef49d2) has **no non-test caller**. `data/tester/live_orders.jsonl` does not
  exist: **no live fill has ever happened**, so even a wired T-R2 has had nothing to read.
* replay: `loop_background.py:2823` writes `_jr.inputs_block` into each judged row; no loop, nightly or
  assurance run calls `replay_judged_row.py` (no grep hit in `scripts/run_health_checker.py`,
  `scripts/run_full_assurance.py`, `scripts/loop_*.py`).
* ramp: `testing/scheduler.py:118` docstring only. **Carried by CL-1165 (OPEN), not duplicated here.**

**Seams found that the row does not name (S5):**
* `research/uu_finder.py` `PUBLISHED_EFFECTS` carries a `published_on` date per citation — the publication
  boundary `three_plateau` needs — but for **two clusters only** (PARTNER → `lead_lag`, VOLUME →
  `volume_spike`), and no paper's SAMPLE END date, which McLean-Pontiff's middle plateau needs.
* `contradicts_durability_claim(root)` needs the scorecard's dimension-4 decay root; `git grep -i
  "decay_root|durability_root|structural-durable"` outside `edge_decay.py` finds **no store of it**. That is a
  separate absence (the input), not this row's wiring gap.
* KC5's electorate is ruled as the §8 Phase 2 universe (*"qualifying top-10 coins by history length"*,
  `kill_criteria.kc5_readiness`). An equity cell has **no registered KC5 electorate**.

## 3. Differential (drill step 4)

* **G1 — wiring gap.** The components are correct and the loops simply never call them. Predicts: inputs exist
  at the call site; a recorded-only call changes no door.
* **G2 — deliberately offline.** Some ruling keeps them as research instruments, and wiring would breach it.
  Predicts: a ledger entry saying offline only. **Refuted at step 6**: every ruling found (addendum 620, R-CL-23,
  R-KILL-6, CL-827) says *record*, and F01's note asks for exactly a shadow wiring.
* **G3 — input gap.** The components cannot run where decisions are made because their inputs are absent
  there. Predicts: the call site lacks a series, date or fill.

**What separates them, per component (measured, s2 and s4):**

| # | Component | Reading | Why |
|---|---|---|---|
| 1 | KC5 | **G1 for crypto cells, G3 for the rest** | the ruled electorate is crypto top-10; the loop judges equities too, where KC5 has no ruled universe |
| 2 | rolling walk-forward | **G1** | `fold_refit` already holds the development window and the purge/embargo; only `anchored=False` is missing |
| 3a | `edge_decay.trend` | **G1** | needs only the judged returns |
| 3b | `three_plateau` | **G3** | sample end absent everywhere; publication date present for 2 families |
| 3c | `contradicts_durability_claim` | **G3** | no decay-root store |
| 5 | T-R2 `shortfall_vs_twin` | **G1 in code, G3 in fact** | T2's fill path exists, the call does not; no live fill exists to feed it |
| 6 | judged replay | **G1** | 93 manifest rows; the script is read-only and fenced |

## 4. Gap (R3, named before the build)

**What is missing:** a call, at the point a verdict is formed, from each component whose inputs exist there,
writing its reading onto the verdict's own record as a recorded-only shadow (`gates: False`), and a stated
absence wherever the inputs do not exist.

**What the system does today in its absence:** a judged row is formed and stored with the anchored walk-forward,
the 75/25 holdout and the CL-827 manifest; the cross-asset, rolling-window, decay and reproducibility questions
are answered only when a human runs `run_specifications.py`, a `backtest_*.py` or `replay_judged_row.py`. A
live fill, when one first happens, would be costed (T-R8) but never decomposed against its paper twin (T-R2).

**What the mechanism does that the check does not require:** the row asks only that the components be
reached. The mechanism also (a) states, on the row, WHY a component did not run (no electorate, no sample end,
no root, no fill) instead of leaving a missing key that reads as "not yet wired"; (b) is pinned never to move a
door (gates False, a readback-census entry, a plant that a shadow reading cannot change a verdict); (c) for the
replay, records the AGREEMENT RATE over time, so a code change that silently changes verdicts is seen at the
next night rather than at a manual audit.

## 5. Classification (drill step 6)

Recorded-only wiring: **engineering, no ruling** (the row: *"wiring a component to run and record needs
none"*). It touches no money, order, universe or compliance path, no §51/§46.3 text, no append-only rewrite,
no external send, and no NEW NUMBER IN A DECISION PATH: every reading is written beside the verdict, never read
by it. **STOP lines, named now so a build cannot cross them by drift:** KC5 as a gate door, a decay figure as a
retirement trigger, a replay disagreement as a verdict reversal, a T-R2 bound as a T2 demotion — each is a new
number in a decision path and parks at the sitting.

One new number does arise: **how many manifest rows the nightly replays** (each replay is three fenced
processes). It is a cost bound on a record, outside any decision path. Proposed **3 per night, newest first,
plus any row whose run's code differs from `releases/current`** — R1: **chosen a priori**, from the script's
three arms per row and CL-1087's machine-speed baseline (`research/R-CL1087-machine-speed-baseline.md`), to be
re-measured at the build; not a threshold.

## 6. Pre-mortem (drill step 7) — "assume this failed in a month: why?"

1. **The loop slowed and the creation rate fell.** KC5 runs the candidate on up to ten other series; rolling
   walk-forward doubles the fold fits; replay spawns processes. → KC5 and rolling run once per JUDGED row (not
   per sweep variant), the replay runs in the nightly, not the loop, and the build measures the per-row cost
   against CL-1087's baseline before landing.
2. **A shadow became a gate by the back door.** A later reader picked up `validation.kc5.passed` and used it.
   → `gates` is the literal False with `init=False` (the `selection_overfit.SelectionOverfit` pattern), and the
   block enters `research/readback_census.py` so a reader of it is named.
3. **The shadow re-read the holdout.** Rolling walk-forward or decay computed on the held-out span is one more
   look (F01's own largest finding, CL-140). → both run on the DEVELOPMENT window only, exactly where
   `fold_refit` already plans; the holdout is read only by the judge.
4. **KC5 was invented for equities.** A build picked a "similar names" electorate for an equity cell. → no:
   outside the ruled universe the record says *"no registered KC5 electorate for this class"*; choosing one is
   a §46.3 act.
5. **The decay reading lied by mislabel.** Pre/post publication fed to `three_plateau` as in-sample/out-of-
   sample. → `three_plateau` is not called without a sample end; `trend` runs, and the record names the
   missing boundary.
6. **The replay record grew unread.** → its agreement rate goes to the health checker as a reading (not a
   condition) so it has a reader from day one.

## 7. Research, graded (drill step 8)

| Grade | Source | Read from | What it settles here | Scope |
|---|---|---|---|---|
| A | McLean & Pontiff, *Does Academic Research Destroy Stock Return Predictability?*, Journal of Finance 71(1), 2016 | **CITED, NOT RE-READ this hand**: carried from `research/edge_decay.py`'s own docstring (~26% lower out of sample, ~58% post publication) | why `three_plateau` needs a sample end AND a publication date, and why one decay number cannot be read in their place | US equity anomalies; nothing here decides on it beyond the module's own design |
| A | Bailey, Borwein, López de Prado & Zhu, *The Probability of Backtest Overfitting* | read in full by `research/R-F01-selection-overfit.md` §2 (quoted there) | the record-not-gate posture of a validator over the development window; the holdout is not re-read | selection overfit, not cross-asset |
| A | Perold, *The Implementation Shortfall: Paper versus Reality*, JPM 14(3), 1988 | **CITED, NOT RE-READ**: the four-part sum identity as carried by CL-1197's build (59ef49d2, addendum 1842) | what T-R2 decomposes | equity execution |
| C (peer-reviewed venue, but a position/experience paper: no measurement, nothing replicated; the scale has no exact slot, so the grade is a judgement) | **the source that argues the other way:** Sculley et al., *Hidden Technical Debt in Machine Learning Systems*, NeurIPS 2015 | **full text**, all 9 pages, by a research leg, from `https://proceedings.neurips.cc/paper_files/paper/2015/file/86df7dcfd896fcaf2674f757a2463eba-Paper.pdf` | shapes, never decides (C) — see s7a | ML systems at Google, not trading validators |

### 7a. What the opposing source says, and what it changed

Quoted from the full text. §5 *Dead Experimental Codepaths*: *"implementing experimental codepaths as
conditional branches within the main production code ... over time, these accumulated codepaths can create a
growing debt ... Testing all possible interactions between codepaths becomes difficult or impossible."* §2
*Undeclared Consumers*: a model's output written *"to files or logs that may later be consumed by other
systems"* may be *"silently using the output ... as an input to another system."* §9: *"Research solutions
that provide a tiny accuracy benefit at the cost of massive increases in system complexity are rarely wise
practice."* And the pull the other way, §7: *"Unit testing of individual components and end-to-end tests of
running systems are valuable, but in the face of a changing world such tests are not sufficient ...
Comprehensive live monitoring of system behavior in real time combined with automated response is critical."*

**It cuts both ways, and what it changed is concrete:** a recorded-only shadow with NO reader is, on the
paper's own framing, a dead experimental codepath, not monitoring. So the build (s10) owes a **declared
consumer for every shadow it writes** — the replay agreement rate and the validation block are read by the
health checker as readings, and the readback census names them (pre-mortem 2 and 6) — and it adds **no
conditional branch to the judge's decision path**: the shadows are computed after the verdict, beside it.
A component whose reading no one would read is better left offline than wired. It does not settle which of
the six watch an invariant worth acting on; that is our system's question (s3, s9).

**Nothing is decided on a source not read in full.** The decision rests on the estate's own rulings (s1 step
6) and its own measurement (s4); the A sources above explain why each component asks what it asks, and the
note says where each was read.

## 8. Reconciliation (drill step 9) — code, vault, research

* **Code** runs the six components offline only (s2).
* **Vault/ledger** rules a validator RECORDED, NOT GATED (addendum 620, R-CL-23), ratifies KC5's method
  (R-KILL-6) without ruling that it gates, and the F01 cluster note asks for a shadow design.
* **Research** (McLean-Pontiff, Bailey et al.) says each question matters before scaling, and says nothing
  about gating.

**Where they disagree, and why:** the code and the vault disagree on WHERE the readings live — an **unbuilt
intent** (the cause named in addendum 411), not a stale document: the rulings were written for the judge, and
only the per-fold signs and the manifest were carried to it. The vault and the estate disagree on
`contradicts_durability_claim`: the module's docstring cites a README calibration loop whose input (the
decay root) has no store — also an unbuilt intent, and **not this row's** (it is a missing input, logged
separately if the build confirms it).

## 9. Own measurement (drill step 10) — measured on the live stores, 2026-12-23

`py -3.14 research/cl1294/measure_cl1294.py` (read-only), output `research/cl1294/measure_2026-12-23.json`,
store root `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`:

* `bg_failures.jsonl` 7,163 rows, **93 with an `inputs` manifest** (first 2026-12-08, last 2026-12-22);
  `bg_passes.jsonl` 57 rows, **0 with a manifest** — every pass predates the manifest's adoption, so a replay
  of a PASS falls to the script's RECONSTRUCTED path (*"evidence, not proof"*, its own docstring).
* `data/backtests/**/post_test.jsonl` 1,369 rows: KC5 key present in 777, edge decay 1,369, implementation
  shortfall 1,041 — **the offline record answers the questions; the loop's does not.**
* `data/tester/t2_status.json` as_of 2026-12-23: 46 HOLDING_AT_T1, 2 VOID, 1 DEMOTED;
  `live_rows_without_shortfall` 0; `data/tester/live_orders.jsonl` **absent**.

## 10. What the build owes (stations 4-6, NOT started — held by the build order)

Recommended design, PROVISIONAL, no ruling needed (s5):

1. `loop_background` judged row gains a `validation` block, `gates: False`: (a) `walk_forward.compare_windows`
   on the development window with the loop's own fold scorer and `fold_refit`'s purge/embargo; (b)
   `edge_decay.trend` on the development returns; (c) KC5 `cross_asset_validation.evaluate` where the cell's
   class has the ruled electorate, else the stated absence; (d) `three_plateau` only where a sample end is on
   record (none today), else the stated absence naming `uu_finder.PUBLISHED_EFFECTS` as the seam.
2. A nightly replay of manifest rows (s5's bound) through `replay_judged_row.py`'s fenced arms, appending to
   one record with the agreement rate; read by the health checker as a reading.
3. `t2_live_run` calls `shortfall_vs_twin` per live fill with its paper twin, recorded beside the live row;
   reached on the first real fill; a plant proves it on a fixture fill.
4. Ramp: CL-1165, not here.

Owed at the build, by the drill: contract (step 11), RED plant + GREEN twin per wired component (12), the
simulation leg (13 — only if the replay bound or any figure moves; a recorded-only shadow moves none),
break-test (14), triangulation (15), and the per-row cost measured against CL-1087's baseline.

**Simulation leg (planted run):** tests/test_cl1294_validation_shadow.py

(Counted apart, CL-888: no figure, threshold or policy moves in a recorded-only shadow. Plants RED on
bf04e77ce: 8 of 10 fail there (`research/cl1294/plants_on_head.txt`), the 2 GREEN being invariant twins
(`test_twin_the_door_reading_is_still_anchored_by_default`, `test_twin_no_door_reads_the_shadow`). The
replay bound of s5 is NOT built here (s11), so no `scripts/mc_` gate is owed by this build.)

## 11. Build 1 (drill step 17), 2026-12-24, session A12 — components 2 and 3, and the stated absences

**Route correction, found at step 2 during the build (R4).** s3 read component 2 as a plain wiring gap.
`scripts/run_specifications.walk_forward_score`'s own comment says otherwise for its arm: *"it only
discriminates when the strategy is REFIT on each fold's training window ... nothing is fitted, so the training
window is unused and both configurations score identically by construction. Measured: 0 of 24 tests showed
any difference."* So wiring the offline arm into the loop would have recorded a number that cannot move. The
loop's arm that DOES refit is `research/fold_refit.refit_reading`, and it refused any non-anchored fold
(*"refit_reading reads anchored folds only"*). The build therefore generalises the refit, not the offline
script. Skipped step that would have caught it at research time: step 2 (the failing thing's own docstring)
was read for KC5 and edge decay but not for `walk_forward_score`.

**What was built.**
* `adaptive_apex/research/fold_refit.py`: `refit_reading(..., anchored=True)` — the default is the door's ruled
  anchored reading, unchanged (twin pinned); `anchored=False` re-fits each fold on its own contiguous rolling
  window. `RefitReading.anchored` records which, and `record()` reports it instead of the literal True.
* `adaptive_apex/research/validation_shadow.py` (new): `block()` — `rolling` (rolling vs anchored folds'
  own out-of-sample Sharpe, `walk_forward.WindowComparison`'s words), `decay` (`edge_decay.trend`, development
  only), `kc5` / `plateaus` / `durability` as stated absences with their seams; `gates` False; every reading
  guarded, so one that raises is recorded as its error; `judged_validation()` the declared reader.
* `scripts/loop_background.py` `judge_survivor`: the row gains `"validation": _vs.block(...)` after the
  inputs manifest and after every door; the rolling reading is a thunk run inside the guard, after the verdict.

**Break-test (drill step 14).** Reused holdout: no — rolling and decay read the development window only, the
holdout stays the judge's. Hindsight labels: none introduced. Small N per cell: `trend` refuses fewer than two
points per sub-period and that refusal is recorded, not shrunk to fit. Uncounted trials: none — the fold
selector opens no trial (its own comment, *"no trial is opened"*); the rolling run advances its per-fold seed
counter to #fold6..#fold10 AFTER the anchored reading, deterministic and read by nothing. Cost differences:
none — the block charges nothing. A settled ruling it re-opens: none — the door still reads the anchored
reading (f5c169cc); the rolling one is recorded only (addendum 620's posture). An existing module it
duplicates: none — it calls `fold_refit`, `walk_forward`, `edge_decay`, `uu_finder` and reimplements none.

**Cost, measured.** Judged rows per day on the live stores since 2026-12-10: at most 22
(`research/cl1294/judged_rows_per_day.txt`). The build adds one more five-fold refit per JUDGED row (never
per sweep variant), the same work the door's anchored reading already does once.

**Suite.** Focused set (the 36 test files that name `refit_reading` or `judge_survivor`, plus the new file),
`-n 8`: before, 727 collected, 726 passed, 1 error (`tests/test_wave_claims.py::
test_the_commit_route_enforces_the_claim`, a subprocess error, before any edit); after, 737 collected, 737
passed (`research/cl1294/focused_before.txt`, `focused_after.txt`).

**Still open on this row (not built here, the next builds of F01):** component 6, the nightly replay of
manifest rows (s5's a-priori bound of 3 per night); component 5, `t2_live_gate.shortfall_vs_twin` called per
live fill in `t2_live_run` (no live fill exists yet); component 1 in the loop for a crypto cell, which needs
the electorate's series handed to the judge; the decay root's store (an input, a separate row if confirmed).
Component 4 is CL-1165.

**Agreement:** code, vault and research agree that each question is worth asking before capital scales and
that none of the readings should gate; they DISAGREE only on where the readings live (an unbuilt intent), and
the estate's own record disagrees with itself on the decay-root input, which has a caller in a docstring and
no store.

## 12. Build 2 (drill step 17), 2026-12-24, session A12 — component 6, the nightly replay

**Route correction, found at step 10 during the build (R4).** s9 measured the stores the replay reads but
never RAN the replay. Run on the newest live manifest rows (2026-12-24, `research/cl1294/replay/`), every arm
of every replay raised before judging anything, two ways:

* `scripts/replay_judged_row.py` `child()` ran `lb.spawn_candidate(...)` and `lb.e_fields_for(...)`, added by
  F17 / CL-1625 (d7cd61107, 2026-12-23). The child runs THIS tree's code against ANOTHER tree's loop (a
  release under `releases/`), and no release on disk ships either name (`git show 0ba5bb7:scripts/
  loop_background.py`: neither defined). Quote: *"AttributeError: module 'loop_background' has no attribute
  'e_fields_for'"* (`research/cl1294/replay/S-BG-35313.json`, before the fix). From that commit on, no row was
  replayable on any release. Nobody noticed because nothing ran the replay — which is this component's gap.
* The shape lookup missed the loop's own `faber_sma` branch (`loop_background.py`, the cell screen: *"if
  eff_name == "faber_sma": ... shape="ma_cross""*), so every `ma_cross` row raised *"KeyError: 'faber_sma'
  is not in the published-effect inventory"* (5 of the 93 manifest rows), on every root.

Both are fixed in the child, in the form its reservation branch already took for older code: a root that
ships the function is read through it. For an older root the §E fields are read from its own `E_FIELDS`
book inside `e_fields_for` (that pin's declared owner), which for the R arm IS the recorded code's rule; a
row with no stored candidate on an older root is REFUSED by name (`RootPredatesConvention`) rather than given
`GRIDS[family][1]`, because CL-1624's pin forbids a spawn path reading the book's candidate and R3 forbids
moving the pin for the build. Every manifest row stores its candidate, so the nightly never reaches it. Skipped step: CL-1625's build did not
run the replay against a release (step 18's prove ran the tree only).

**What was built.**
* `scripts/replay_judged_row.py`: `candidate_for`, `e_fields_for`, `shape_for` (the root's reach, above);
  the parent factored into `replay(strategy_id, live, today_root=None, *, run=None) -> dict`, `main` prints it.
* `adaptive_apex/research/replay_record.py` (new): `manifest_rows`, `select` (newest first, none already
  replayed on TODAY's release, at most `NIGHTLY_ROWS`), `row_for` (the ladder's cause, each arm's verdict,
  `verdict_agrees` = today's code on today's inputs reaches the recorded verdict, `reproduces_values`, errors,
  hermetic flags), `reading` (the declared reader: per release, replays, unreplayable apart and outside the
  denominator, verdict agreement, values reproduced, causes). `GATES` False.
* `scripts/replay_nightly.py` (new): the job, in `run_phase_ledger.py`'s shape (`--on` required, `--continuous`
  reads the clock only at the edge, one job at a time through `pair_lock`, a refused second job recorded, a
  replay that raises is its own row, a cycle that raises is an error row, every row `stamp_row`ed). Writes
  `data/loop_state/replay_nightly.jsonl` under the live root (classed E-EVIDENCE-LEDGER by `live_stores`
  already; the run log L-LOG).
* Registered as the standing loop `replay_nightly` (86400 s): `daemon_manager.LOOPS` and its ghost pattern,
  `runtime_reach.ROOTS`, `trading_constraint.STAGE_PATHS` (1, creation: it replays the creation judge),
  `tests/test_release_rows.py`'s writer map — the five places CL-1555 named for the same act.

**The bound, re-stated (R1).** s5's *"3 per night, newest first, plus any row whose run's code differs from
releases/current"* is unbounded on its second clause (after an adopt every row differs). Built instead: 3 a
night from the rows NOT YET replayed on today's release, newest first — after an adopt the book is walked again
3 a night, and a night with nothing new replays nothing. **3 is chosen a priori** (a cost bound on a record,
outside every decision path), now with its cost measured: one replay took 4 min 31 s, 4 min 33 s and 7 min 54 s
on this machine (`research/cl1294/replay/*.time`), so a night is 14 to 24 minutes of one process at a time.

**First readings (the job's own record will continue them).** Three newest manifest rows, fixed code, today's
release r20261207-0ba5bb7 (`research/cl1294/replay/S-BG-35329.json`, `-35313`, `-35311`): every arm ran and was
hermetic except N on S-BG-35313 (NOT HERMETIC: its doors withheld, as the script specifies). **3 of 3 agree on
the verdict** (FAILED). **0 of 3 reproduce the door values on the recorded code**: two UNATTRIBUTABLE, the
ladder naming the one unrecorded input, *"inputs were RECONSTRUCTED, not read: reservation"* — measured on
S-BG-35329, `sample_sufficiency` 5025 observations recorded against 2255 replayed, on byte-identical data
(digest 7da4d441d61e9552 both), so the development boundary moved, and the boundary is exactly the input
these pre-CL-1269 manifests did not carry; one DATA (S-BG-35311, *"consumed digest bb1e774eaac2c181 vs
recorded c64bcce2ab5ebf58"*: the vendor's bytes moved since the judgement). These are findings for a person
and gate nothing. Rows judged after CL-1269's manifest field is in the running release carry the reservation,
so the UNATTRIBUTABLE class should thin as the book turns over; the job's record is where that is seen.

**Simulation leg (planted run):** tests/test_cl1294_replay_nightly.py

(Counted apart, CL-888: the bound is a cost on a record; no figure, threshold or policy in a decision path
moves. Plants on HEAD d68725be4, a scratch `git archive` export: 15 of 16 fail
(`research/cl1294/plants_on_head_build2.txt`); the one green is the invariant twin
`test_twin_no_door_reads_the_replay_record`.)

**Break-test (drill step 14).** Reused holdout: no — the replay re-runs the judge exactly as it ran, it opens
no new look, and its result is read by no door. Hindsight labels: none; the labels are the row's, by digest.
Small N per cell: the reading reports counts beside every rate and `verdict_agreement` is None at zero
compared. Uncounted trials: none — the arms spawn `S-CL827-*` ids in scratch pools only (the re-judge's fence),
*"never counted"* (the script's own origin reference). Cost differences: the F arm uses today's charge by
design (that is the INPUT rung); nothing new. A settled ruling it re-opens: none; R-CL780-1 D1 is followed
(registration is the alarm). An existing module it duplicates: none — it calls `replay_judged_row` and
`judged_replay` and reimplements neither; the job shape is copied from `run_phase_ledger.py`, not shared,
because a shared job runner would touch a peer's file for no reader.

**Agreement:** code, vault and research agree a replay that nobody runs is not a check; they disagreed on
whether the replay WORKED — the vault and the script's docstring said it did (*"Measured first on
S-BG-22042"*), and the code, run on 2026-12-24, said it had not since d7cd61107. The code wins; that
disagreement is the finding of this build.

**Still open on this row after build 2:** component 5, `shortfall_vs_twin` per live fill in `t2_live_run`
(build 3); the agreement rate as a HEALTH reading (pre-mortem 6): the reader `replay_record.reading` exists and
the job prints it each night into its run log, but no `run_health_checker.py` step asks it yet — a governed
checker edit, left as a LEFTOVER rather than folded into this build; component 1 in the loop for a crypto
cell; the decay root's store. The loop starts only when a release built from a commit carrying this is
adopted (CL-244).

## 13. Build 3 (drill step 17), 2026-12-24, session A12 — component 5, T-R2 per live fill

**Route (R4 step 2 then step 5).** `exchange_rate_wire.realised_fill_cost`'s own docstring separates the two
quantities: *"T-R2's `shortfall_vs_twin` is a different quantity (live minus the twin's fill) and is never
this."* So the live cost T2 records (T-R8) does not stand in for T-R2. The store that records what happened,
`live_orders.jsonl` as `_live_order` writes it, carried the strategy, side, quote and fill but **no decision
bar and no decision price** — those went only to the order journal's SUBMIT_INTENT. So a live fill could not
be joined to its twin's paper trade from the row at all: the gap was the join's input as well as the call.

**What was built.**
* `adaptive_apex/testing/twin_shortfall.py` (new): `one(live, trades)` and `decompose(live_rows, paper_rows)`.
  The twin is the paper trade of the SAME strategy on the SAME decision bar (its volume-weighted fill); none or
  several is said, never chosen. Parts from `t2_live_gate.shortfall_vs_twin`, `fees_bps` the venue fee over the
  filled notional at the fill price (that function's convention). Every missing input is a stated absence:
  no fill, no decision bar (neither on the row nor on the journal), no decision price, no twin, several twins, no priced
  twin fill, no fee, no ordered quantity, and a part fill with no close after the decision to mark the remainder
  at. `GATES` False.
* `scripts/t2_live_run.py` `main`: `_ts.decompose(fold_settlements(live rows), the twin's current-series
  telemetry trades, intents=the order journal's rows)` recorded in `t2_status` as `twin_shortfall`, beside
  `live_rows_without_shortfall`; a decomposition that raises is recorded as its error, never a stop. The
  decision bar and price are read from the journal's SUBMIT_INTENT for the row's `order.client_order_id`.

*Correction in the same build (R3, the check not moved):* the first form wrote `decision_bar` and
`decision_price` onto the live row in `_live_order`. The focused set's two reds were F132's gate
(`tests/test_f132_t2_reads_and_journal.py`, J6: *"the `live_orders.jsonl` row equals what the code before
F132 wrote in the same world, but for the order's client id and the fill block's venue time"*). Widening J6's
exceptions would have changed another cluster's criterion to admit this build, so the row was left as it was
and the join reads the journal, which already carried both fields keyed by the client id the row carries.

**Reached on the first real fill.** `data/tester/live_orders.jsonl` is absent on the live store (s9), so today
the record is `{"rows": [], "formed": 0, "absent": 0}`. A live row whose client id has no SUBMIT_INTENT on the journal (an
order sent before CL-524 journalled intents) reads *"no decision bar: ... no SUBMIT_INTENT for its client id"*.

**Simulation leg (planted run):** tests/test_cl1294_twin_shortfall.py

(Counted apart, CL-888: no figure, threshold or policy in a decision path moves. Plants on HEAD fc596b842, a
scratch `git archive` export, re-run after the journal join: 11 of 13 fail (`research/cl1294/plants_on_head_build3.txt`);
the two greens are the invariant twins `test_twin_nothing_decides_on_it` and `test_twin_the_live_row_shape_is_unchanged`.
After: the file 13/13; every test file naming `t2_live_run` (59 files) 927 passed.)

**Break-test (drill step 14).** Reused holdout, hindsight labels: not applicable (an execution record). Small N:
the record counts formed and absent; no rate is formed from it. Uncounted trials: none. Cost differences: the fee
convention is `shortfall_vs_twin`'s own, stated; nothing is charged. A settled ruling it re-opens: none — T-R2
is the ruled decomposition; CL-1197's denominator is used unchanged. An existing module it duplicates: none — it
calls `shortfall_vs_twin` and `fold_settlements` and reimplements neither.

**Agreement:** the ruled tester design (T-R2), the gate module and the runner agreed the comparison should exist;
the runner's own docstring said the first fill *"starts the twin-vs-live Perold comparison"* and nothing did.
The store disagreed with that docstring in a second way: the row could not have been joined. Both are closed here.

**Still open on this row after build 3:** the health step reading `replay_record.reading` (pre-mortem 6), a
governed checker edit (LEFTOVER); component 1 in the loop for a crypto cell (needs the electorate's series handed
to the judge); the decay root's store; the replay's non-reproduction of door values on manifests written before
CL-1269 (s12, a finding to re-read as the book turns over). Component 4 is CL-1165.
