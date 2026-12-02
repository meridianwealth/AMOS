# R-CL782 — the nested regime-weight station, wired beside the creation judge

Session A5, worktree wt-A5, 2026-11-30. Cluster F11-REGIME-MODULES-UNREACHED, row
CL-782 (carries register row L21 `CR-REGIME-STATION-WIRE`, and is CL-52's call site).
Register: *"eng | no"* — no ruling owed. L21's blocker was F19, which holds
`scripts/loop_background.py` ALONE; F19-LOOP-MAIN-REFACTOR#6 reads CLOSED (2026-11-20) and
`tools/fold_claim.py status` read *"0 held, 0 waiting"* at 13:25Z. Base bee20dfa.

Research before this note, read and not repeated: `research/R-F11-regime-modules.md`
(graded table for the w(regime) scaling, Moreira & Muir 2017, Cederburg et al. 2020,
Harvey et al. 2018; the three self-resolved CL-52 rulings).

## Route (R4)

**The claim.** Vault row CL-782 (`05-build/open-items.md`): *"`run_station` has no caller:
judged cells carry no StationRecord and the nested regime test never runs, so Q29 reads RED
NOT_WIRED."*

- **Step 1, our own data.** `data/loop_state/bg_failures.jsonl` (7,010 rows) and
  `bg_passes.jsonl` (57): no row carries any regime-weight-station key; the keys of the newest
  200 rows were listed and none names it. `data/trials/kc4_pool.jsonl` (250,865 rows): **0**
  trials end in `-NESTED`, the id `run_nested_test` registers. The claim holds on the stores.
- **Step 2, the failing thing's own docstring.** `adaptive_apex/research/regime_weight_test.py`
  says of itself: *"Its call site is in `scripts/loop_background.py`'s per-cell stage, which
  fault cluster F19 holds ALONE while it extracts that stage; the wire is registered as a row
  blocked on F19, not made here."* And `adaptive_apex/health/station_footprint.py:183`:
  *"no caller: `run_station` is unwired (CL-52, register row L21)"*. Both agree with the row.
- **Step 4, who consumes the value.** Q29.C1 (`monitors.c29` through `station_footprint`).
  `tests/test_station_footprint.py::test_a_station_the_loop_calls_must_declare_its_footprint`
  says: *"The day the loop references the nested test this fails, and its key is declared in
  STATIONS — so the wire cannot land while the monitor still reads it unwired."* The wire and
  the footprint declaration therefore land in ONE commit.

The claim is confirmed at step 1 and explained at step 2. Grep for callers (`run_station`,
`run_nested_test`, `regime_weight_test`) in `adaptive_apex/`, `scripts/`, `tools/`: the
definition, the footprint's declaration, a health citation and documentation only.

**Four defects the claim does not name, found by reading the station against the site it is
to be wired into** (R4 clause (b): the row is silent on them; silence explains nothing):

1. `run_nested_test` registers `f"{strategy.strategy_id}-NESTED"` and `trial_registry.register`
   says *"`{trial.trial_id}: already registered`"* — it raises `TrialRegistryMisuse`.
   `run_station` catches only `RegimeWeightTestRefused`, so a second judgement of one
   strategy would end the cell.
2. `hansen_spa.spa_test` raises `SPAMisuse` on *"an empty pool is not a search"* and on any
   length mismatch, AFTER `run_nested_test` has registered the trial: the cell ends AND an
   unresolved trial is left in the pool.
3. `regime_lag.LagMeasurement.door_passes` raises `RegimeLagMisuse` for *"a median holding
   period of {…} bars"* `<= 0`. Uncaught by `run_station`; a station with no measured hold
   would end the cell.
4. **R4 clause (a), a contradiction between two owners.** The module says *"R-CL-09: the
   nested test counts as ONE trial in the KC4 pool, not three."* `research/pool_deflation.py`
   `read_pool` counts an EPISODE only where its id matches `_SCREEN_KEY = r"^SCREEN-(.+)-\d{4}-\d{2}-\d{2}"`,
   so a `-NESTED` trial is registered and never counted in `effective_trials`. That is a
   finding, logged through the door, and NOT resolved here: changing the programme count is a
   new number in a decision path (g2's `effective_trials`), so it is a ruling, not this build's.

## Check what exists

- `tools/capability_inventory.py --check regime_weight` and `--check nested`: no second
  implementation; the station is the one module.
- `scripts/loop_background.py` `stale_share_shadow_for` ALREADY measures this cell's lag on the
  development window (`measure_lag(filtered_labels(window), smoothed_labels(window))`) and
  caches the shadow dict, not the measurement. The station reuses that one measurement; it does
  not measure lag a second way.
- The judge's gate-1 hold: `_sd.median_hold(_sb, _dev_raw) if _sb is not None else median(episodes)`
  (`judge_survivor`, the `g1 = assemble(...)` call). The station reads the SAME expression.
- KC4's SPA pool `pool_rets` and the development stream `dev` exist in `judge_survivor`; the
  station is handed both, never a rebuilt copy.
- The seam pattern: `_registration_record` (F24 / CL-99) — a module function the judge calls,
  unit-testable on a planted pool, never raising.

## Differential

- **G1 — the gap is only a missing call.** Predicts that a one-line call of `run_station` makes
  every judged row carry a record. Rejected on the code: defects 1–3 above end a cell on inputs
  the loop really produces (measured below: 13 of 1,401 lag-shadowed rows have more misses than
  catches; a re-judgement route exists, `rejudge_of`), and the done-when says *"a refused
  station never ends a cell"*.
- **G2 — the station cannot be placed in `run_cell_pipeline` at all**, because its inputs (the
  dev stream, the KC4 pool, the lag, the hold) exist only inside `judge_survivor`. Partly
  holds: L21 named the site *"inside `run_cell_pipeline`, between the toll gate and
  `judge_survivor`"*, where `dated`, `dev_n` and `candidate` are locals. But the judged object
  is the STATION (`JUDGED_OBJECT`; 203 of 203 November rows read `judged_object.kind ==
  "station"`), whose development stream is built inside the judge. Wiring before the judge
  would test the cited grid point, not the object judged. **Accepted, with the site moved**:
  `run_cell_pipeline` hands the judge the `SpawnedStrategy`; the judge calls the seam after
  KC4, on the judged object's own dev stream and pool. Every other caller of `judge_survivor`
  (nine gates and `counterfactual_cost_rejudge.py`) passes no strategy and records
  NOT_CONSULTED, so none writes a `-NESTED` trial into a pool it did not mean to touch.
- **G3 — the station's output is redundant with KC4.** In the `flat` case (203 of 203 rows
  carrying `w_form`) the weighted stream IS the dev stream and the pool IS KC4's pool. What
  differs is the benchmark: KC4 tests against cash (`spa_test`'s default, *"no model in the pool
  beats holding cash"*); the station tests against buy-and-hold of the same instrument. Partly
  holds: the station's added content is exactly that control and the lag evidence, recorded.
  Stated, not hidden: it is not a second edge test.

## Gap (R3)

**Missing:** a call of the nested regime-weight station on each judged cell, and a station that
returns a record for every outcome it can meet in the loop. **Today, in its absence:** the judge
receives the candidate's development curve with no buy-and-hold control, no record of the w case
run, and no lag evidence beside a station verdict; Q29.C1 reads RED NOT_WIRED; the two spec
numbers CL-52 names (*"base floor and regime-weight scaling in w(regime)"*, *"volatility
percentiles defining 'extreme'"*) have no station that could ever measure them.

**What the mechanism does that the check does not require:** the check (Q29) asks for a
footprint on the row. The build also (a) makes the station total over the loop's real inputs —
every refusal is a REFUSED record and consumes no trial, (b) registers and resolves its one
trial in the same act (R-CL-09) so no unresolved trial is ever left, (c) reads the judged
object's own stream and pool, not a rebuilt one, and (d) leaves every other judge caller's pool
untouched.

## Classification (step 6)

Not money, not a venue order, not the universe, not compliance, not a §51/§46.3 amendment, not
an append-only rewrite, not an external send. **A new number in a decision path?** No: the
record `gates: false`; `final` is formed before the station runs and nothing reads the record
into a verdict. The trial it registers is not counted by `pool_deflation` (defect 4), so g2's
`effective_trials` is unmoved — measured in the build's tests, not assumed. Changing that count
is the ruling defect 4 names, logged, not taken. **Proceed.**

## Pre-mortem — "this failed in a month: why?"

1. A judge's run doubled in time and the creation loop fell behind (SPA is the same cost as
   KC4's, run again). → measured below; recorded in the addendum as a cost, with the figure.
2. A cell ended on a station exception nobody planted. → the seam wraps the whole call; a
   RAISED record is written and logged, and a plant forces each of the four defect paths.
3. A gate that calls `judge_survivor` started writing `-NESTED` trials into a real pool. → the
   strategy is opt-in; NOT_CONSULTED by default; a twin asserts no pool write.
4. Q29 read GREEN on a row whose station was REFUSED every time. → REFUSED classifies as
   DECLINED, and an all-DECLINED run reads AMBER (the footprint's rule).
5. The release never carried the change, so the rows stayed ABSENT. → the footprint's cause
   reads DEPLOY_LAG from the running code; that is the deploy route's, named in the hand-off.
6. The buy-and-hold control read a different window from the candidate. → aligned by the dev
   dates themselves; a plant misaligns it.

## Research, graded (step 8)

One new question: is SPA against BUY-AND-HOLD, beside KC4's SPA against CASH on the same pool and
window, a legitimate control, and is a recorded-only run a counted trial? A research-leg agent
read each PDF in full text (saved by the fetch, read whole) unless marked. The w(regime) and
scaling sources are R-F11's table and were not re-read.

| Grade | Source | Quote (from source) | What it decides here |
|---|---|---|---|
| A | Hansen (2005), "A Test for Superior Predictive Ability", *JBES* 23(4) — full text | the test of *"the null hypothesis that 'the benchmark is not inferior to any alternative forecast.'"*; and *"The benchmark in Example 3 could be δ0,t = 1, which is the rule that is always 'long in the market.' This was the benchmark used by Sullivan et al. (1999, 2001)"* | Buy-and-hold is a valid SPA benchmark, and changing the benchmark changes every loss differential: the station's result is a DIFFERENT HYPOTHESIS from KC4's, not a re-run. The record says so. |
| A | White (2000), "A Reality Check for Data Snooping", *Econometrica* 68(5) — full text (White names patent and commercial support in his own footnote: U.S. Patent 5,893,069, QuantMetrics R&D) | *"An important special case is S0 = 1, the buy and hold strategy."*; *"Data snooping occurs when a given set of data is used more than once for purposes of inference or model selection."* | Both cash and buy-and-hold fit the framework. The harm is tied to inference or SELECTION: a run that selects nothing is outside the definition — **our inference from White's words, not his statement.** |
| A (working-paper version read: FMG DP 303, 1998, not the published JF text) | Sullivan, Timmermann & White (1999), *J. Finance* 54(5) | *"our benchmark trading rule for the mean return performance measure is the 'null' system, which is always out of the market"*; buy-and-hold appears as *"An alternative interpretation…"* | **The contrary reading on the benchmark.** STW benchmark against cash (as KC4 does), with buy-and-hold only as a reinterpretation; Hansen says they used always-long. R4 clause (a) between two sources about one paper: recorded, not resolved — it does not bear on THIS build because the station's benchmark is the spec's (`E14_benchmark`: *"buy-and-hold of the same instrument"*), not chosen here. |
| B (López de Prado then a Senior MD at Guggenheim Partners, which sells investment management) | Bailey & López de Prado (2014), "The Deflated Sharpe Ratio", *JPM* — full text | quoting the ASA: *"Failure to disclose the full extent of tests and their results in such a case would be highly misleading."*; *"the N used to compute E[max{SR_n}] corresponds to the number of independent trials."* | Every test is DISCLOSED: the station registers and resolves its trial (R-CL-09) and writes its result on the row. Whether it is COUNTED in N is defect 4's ruling. Shapes, does not decide. |
| A (argues the other way) | Hansen (2005) — full text | *"it is necessary to account for the full data exploration before making a legitimate statement about significance"*; SPA *"is not entirely immune to the inclusion of (a large number of) poor forecasts"* | **The contrary leg.** The day the buy-and-hold p-value shapes what is accepted, the run is part of the exploration and must be counted. Hence `gates: false` is pinned by a test, and the count stays the ruling defect 4 logs. |
| E | (pre-registration candidate, not run) | Hansen: *"a substantial difference between these bounds is indicative of the presence of poor alternatives"* | Recording SPA's lower/consistent/upper p under buy-and-hold would show whether buy-and-hold makes the grid "poor" in a rising market. Not built here: `NestedTestResult` carries the consistent p only; named in LEFTOVERS. |

Not read, carrying no weight: Harvey, Liu & Zhu (2016) beyond a fragment of its abstract;
Zakamulin (2018), seen only in a search snippet. No source was found arguing buy-and-hold is the
wrong benchmark for a long/flat rule (searched, stated).

## Reconciliation (step 9)

- **Code vs vault.** L21 put the site in `run_cell_pipeline` before the judge; the code since
  F12 judges the station's averaged rule, built inside the judge. An unbuilt intent overtaken by
  a later build (F12, addendum 814): the vault's site predates the judged object it would feed.
- **Code vs code.** R-CL-09 (one counted trial) against `pool_deflation` (EPISODE counted only
  as a SCREEN). Defect 4. Two owners; logged.
- **Docstring vs code.** The module's first block says refusals never raise; three misuse paths
  do. A docstring promise the code does not keep (defects 1–3).

## Measured on our stores (step 10)

Script `research/R-CL782-measure.py`, run 2026-11-30 against the live tree's stores
(read only).

- Judged rows: 7,010 failures + 57 passes; **0** with any station key; `w_form` recorded on 203
  (all `flat`), absent on the 6,864 older rows. `kc4_pool.jsonl` 250,865 rows, **0** `-NESTED`.
- Strategy ids: 7,067 rows, 7,067 distinct — **no id judged twice** on the stores, so defect 1
  has not yet fired; the re-judge route (`rejudge_of`) is what would fire it.
- Lag door on the stores' own lag shadow (1,401 rows): `median_lag` never None; **13** rows have
  more unresolved transitions than caught ones, so `door_passes` FAILS and the station would
  REFUSE there. Both arms occur in real data.
- Development length (the shadow's basis): p50 5,611 bars, p90 7,034, max 108,072.
- Judge time per cell (`record.duration_s`, 203 November rows): p50 105.7 s, p90 362.1 s, max
  690.9 s.
- One SPA at R-KILL-4's parameters (10,000 resamples, block 5.0), timed on this machine:
  800 bars × 8 models 2.6 s; 2,500 × 8 8.1 s; 6,000 × 12 29.0 s. At the p50 dev length the
  station adds about 27 s to a p50 106 s judgement (~25%). This is KC4's own cost, run once
  more; R-KILL-4's resample count is ruled and is not cut here.

## Simulation (step 13)

**Simulation leg (planted run):** tests/test_cl782_regime_station_wire.py

No Monte Carlo is owed, stated: no figure, threshold or policy moves. The planted run above is
the leg (24 collected on bee20dfa, 23 RED by plant and 1 twin GREEN; it lands with the build,
not with this note, because a RED plant may not enter the suite before its fix). The station's three numbers were
self-resolved under F11 (addendum 616) and are not touched; the record gates nothing. The loop
no-op gate `scripts/mc_loop_stage_noop.py` compares HEAD with the working tree and goes RED by
design on an uncommitted behaviour change (L21 says so); its before/after is recorded with the
build.

## Break-test before adopting (step 14)

- **Reused holdout:** the station reads `dev` and `pool_rets` (dev window only) and the lag on
  `series[:dev_end_i]`; no held-out bar. A test asserts the benchmark is cut at the dev dates.
- **Hindsight labels:** the lag measurement uses smoothed labels — hindsight BY DESIGN, the
  truth the lag is measured against — on the dev window only, the stale-shadow's own rule.
- **Small N per cell:** the default case does not condition on a regime cell; the challenger
  (which would) stays refused by Phase 4.
- **Uncounted trials:** the trial is registered and resolved (R-CL-09) but not counted by
  `pool_deflation` — defect 4, logged. Nothing selects on the station, so no selection is
  uncounted by THIS build; the count question is the ruling's.
- **Cost differences:** the candidate stream is net of the judge's cost; buy-and-hold is gross
  (one entry, no exits). The record states both bases.
- **A settled ruling it re-opens:** none. CL-719 (option A, regime_lag door scoped to regime
  consumers) is the JUDGE's door; the station's precondition is its own (R-CL-09), and is
  recorded beside the verdict, not substituted for it. R-KILL-4's SPA parameters are cited.
- **An existing module it duplicates:** none; the lag measurement and the hold are REUSED.

## Agreement (step 15)

**Agreement:** code, vault and research agree the station should run and gate nothing; they
DISAGREE on its site (vault: before the judge; code since F12: the judged object is built inside
the judge — resolved for the code) and on whether its trial is counted (R-CL-09 vs
`pool_deflation` — left to a ruling, logged).

## Pre-registration of the build

- `run_station` returns a REFUSED record, registering no trial, for: an empty pool; a pool or
  benchmark not covering the stream bar for bar; a non-positive or absent median hold; a trial
  id already registered. A misuse that still escapes is caught and recorded with its type.
- `scripts/loop_background.py` gains `_regime_weight_station(...)`, called once in
  `judge_survivor` after KC4, writing `row["regime_weight_station"]`; `strategy=None` →
  NOT_CONSULTED, no pool write. `run_cell_pipeline` passes the frozen `strategy`.
- `station_footprint` declares Q29's key: RAN → RAN, REFUSED / NOT_CONSULTED → DECLINED,
  RAISED → ABSENT-class (named), with a value check that a RAN row names its w case, its
  controls and its cost basis.
- Plants (RED on bee20dfa): the duplicate id, the empty pool, the zero hold each end the
  station by exception; a judged row carries no `regime_weight_station`; Q29 reads NOT_WIRED on a
  row that carries one. Twins: the happy path RAN unchanged; a direct judge caller writes no
  `-NESTED` trial.

## Build (2026-12-02, session A1, worktree wt-A1; F11 handed from batch B-2026-12-02)

A5 wrote this note, the measurement script and the plants. They were copied whole into wt-A1 by
sha256 (note 1962de94, script 5b255d41, plants 16674174), and A5 deleted its copies. CL-52's three
rulings were found RATIFIED by addendum 1096 and recorded on the row (addendum 1490, vault
a1cd02c8). The build follows the pre-registration above:

- `regime_weight_test.run_station` pre-checks the four inputs (empty or misaligned pool, a
  benchmark missing a date, no measured hold, a known `-NESTED` id read from `registered_ids` or
  the pool). Each is refused before any registration, and an escaping `TrialRegistryMisuse`,
  `SPAMisuse` or `RegimeLagMisuse` is a REFUSED record naming its type.
  `StationRecord.as_record()` is the JSON form, `gates: False`, with no series.
- `scripts/loop_background.py`: `_DEV_LAG` and `_dev_lag` are the one development-window lag
  measurement, shared with `stale_share_shadow_for`, whose output is unchanged.
  `_regime_weight_station` is the seam. `judge_survivor(station_strategy=None)` calls it after
  KC4 and writes `row["regime_weight_station"]`; `run_cell_pipeline` passes
  `station_strategy=strategy`.
- **Found in the build, by the loop no-op gate** (`scripts/mc_loop_stage_noop.py`, RED by design
  on a behaviour change): the wired station registers `S-BG-0001-NESTED`. `main`'s strategy
  counter (`n_next`) counted every `S-BG-` id except pilots, so each nested trial would have
  skipped a strategy number. It now excludes `-NESTED`. Plant:
  `test_a_nested_trial_is_not_counted_as_a_strategy_by_the_id_counter`, which gives 3 on the
  base expression and 2 after the fix. No other reader of the pool's ids counts by prefix
  (grep of `S-BG-` and `-PILOT` in `adaptive_apex/`, `scripts/` and `tools/`). The registration
  record's `k_eff_at_registration` now counts the nested trial among the pool's trials, which is
  its own definition (*"the number of trials the pool held"*). Its basis reads *"Derived from the
  count; decides nothing"*.
- Q29 declares `regime_weight_station`: RAN, DECLINED (REFUSED or NOT_CONSULTED), ABSENT (RAISED),
  plus the checklist value check.
- `judged_replay.EXEMPT` gains `station_strategy` (no door reads it).
- Three pinned tests were corrected by function identity with dated notes. They read the wire
  as absent, and that changed:
  - `test_station_footprint::test_a_station_with_no_declared_key_is_not_wired`, retargeted to a
    planted key-None station;
  - `test_health_wired_reach::test_the_two_stations_nothing_calls_no_longer_grade_wired`, where
    the nested station now grades reached by reference.

**Results.** Plants: 25 collected, 25 passed. The 24 of A5's were 23 RED and 1 GREEN at
ae5b979b. Focused set: every test file naming `regime_weight_test`, `station_footprint`,
`judged_replay`, `stale_share_shadow_for`, `judge_survivor` or `run_cell_pipeline` (50 files),
897 collected. The single red at the first run was the wired-reach pin above, corrected; that
file then ran 5 of 5. The loop no-op gate reads RED, as predicted at step 13: it shows the
`-NESTED` registration, the registration record's count and one more try block, and nothing else.
