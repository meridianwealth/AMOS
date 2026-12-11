# R-CL1162: nothing in the running estate re-judges anything when a fee schedule changes (F74 / CL-1162), four steps for R-CL1162-1

Session A6, worktree wt-A6, 2026-12-11, base 235562d3. Hand F74-STANDING-REDS-UNOWNED (amos-assistant, 2026-12-11).
Companion to `research/R-CL1161-fee-change-verdict.md` (CL-1161 / CL-1136, FIXED at 93607baf, addendum 1690), which
made the fee-change watcher's verdict the engine's own. This note is about who CALLS it.

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim, with its file and quote.** `adaptive_apex/runtime/pipeline.py` line 152, `fee_change_watch=None,`, and
lines 1980-1986: `upcoming_fee_changes = ()` / `if self.fee_change_watch is not None:`. No production construction
passes a watch. The row (V-601) lists the sites: `live_bot.py:144`, `paper_bot.py:44`, `replay/replay_runner.py:45`,
`strategy_testing/t1_strategy_tester.py:190`, `run_strategy_tester.py:113`, `scripts/s023_backtest.py:98`,
`scripts/s023_kill_criteria.py:77`. Re-checked on 235562d3 by grep for `RuntimePipeline(` outside `scenarios/` and
tests: the same seven, none with `fee_change_watch`.

- Step 2, the module's own docstring (`fee_change.py`): *"Kraken's fee doubling was recorded on 2026-07-31, the day
  it took effect. So against the production registry this watcher finds nothing to warn about"*. The module already
  knew its forward trigger would not have helped on the one occasion it mattered.
- Step 3 (provenance and scope): the pipeline's comment *"family E1, wired 2026-08-07"* names a parameter that
  nothing sets. A declared wiring explains the presence of a seam, not a caller.
- Step 4 (who consumes the value): `upcoming_fee_changes` has 0 readers outside `pipeline.py` and `types.py` (grep).
- Step 5 (what actually happened): measured in 1.1. **Step 5 answers**, and it changes the row's framing: the
  forward look-ahead the row asks to be wired would have fired on 1 of the 11 schedule changes the estate has had.

### 1.1 Measured on this tree (235562d3, read-only)

`research/data/R-CL1162/schedule_history.py` -> `schedule_history.json`, over `build_default_registry()`:

- 61 schedules on 50 (instrument, venue, account class) keys. 7 keys changed schedule; 11 later versions in all.
- Notice (`effective_from - recorded_at`) on the 11 later versions: **1 had positive notice (ISUS v2, 1 day)**.
  8 were recorded the day they took effect. 2 were recorded AFTER they took effect (CHFZAR v2 by 1 day, MXNZAR v2
  by 2 days): a past already priced at the old figure was restated.

| Key | Versions (effective from, notice in days) |
|---|---|
| BTC-USD / kraken | v1 2026-05-31 (0), v2 2026-07-31 (0) |
| ISUS / ibkr | v1 2026-07-31 (0), v2 2026-09-22 (1), v3 2026-10-05 (0) |
| CHFSGD.FOREX / ibkr | v1 2026-09-11 (0), v2 2026-10-01 (0), v3 2026-10-19 (0) |
| CHFZAR.FOREX / ibkr | v1 2026-09-11 (0), v2 2026-09-29 (-1), v3 2026-10-19 (0) |
| MXNZAR.FOREX / ibkr | v1 2026-09-11 (0), v2 2026-09-24 (-2), v3 2026-10-19 (0) |
| AMD.US / ibkr | v1 2026-09-22 (0), v2 2026-10-16 (0) |
| CHRW.US / ibkr | v1 2026-09-22 (0), v2 2026-10-16 (0) |

Most of these are not venue fee changes. They are the registry's own figure being corrected or first measured: the
fx crosses' v2 and v3 are the figures CLAUDE.md's R4 clause (c) records as *"roughly five times too wide, carrying
four live paper strategies"*. The estate's real case is a schedule that changes because the estate learned
something, recorded the day it learned it, and so after every verdict that stood on the old figure.

**What already exists, read before any option (S3).** `tools/capability_inventory.py --check "fee change"` names
`execution/account_fee_state.py`, `runtime/fee_change.py` and `scripts/mc_cost_corrections.py`; `"schedule change"`
names nothing. The daemon's loop table (`scripts/daemon_manager.py` `LOOPS`) also runs:

- `venue_fees` (`scripts/venue_fee_measure.py --continuous`): measures what the venue charges and prints drift
  against the registry. Its docstring: *"Nothing is applied."*
- `cost_sensitivity` (`scripts/cost_sensitivity_weekly.py`): a weekly counterfactual over a RULED cost grid into
  scratch pools. Its docstring: *"nothing here re-judges anything."* It answers "how sensitive is the pool to cost",
  not "this key's schedule changed on date D; which verdicts stood on the old one".
- `research/cost_relook.py` (CL-802): re-asks only a NOT-SURE park, and its pin 3 is ruled: *"the trigger is a
  MEASUREMENT, not a revision"*. A registry schedule change is a revision. Extending the relook to fire on it
  re-opens a ruled pin (addendum 381 item 31).

### 1.2 R-CL1162-1, the options, each broken alone

- **O1, wire the row's literal:** pass a `FeeChangeWatch` into the production pipelines. T1 paper does build a
  `RuntimePipeline` (`t1_strategy_tester.py:190`), so this reaches the paper station. Broken on 1.1: it fires only on
  an ANNOUNCED schedule, which happened once in 11 changes (1 day's notice), and `upcoming_fee_changes` still has no
  reader. Alone, it builds the check, not the gap (R3).
- **O2, a retrospective schedule-change sweep, reporting only:** each run, for every registered key, ask
  `detect_schedule_change` (already in `fee_change.py`, unused in production) whether the schedule in force changed
  since the sweep's last recorded date, including a restated past (a version recorded after its effective date).
  For each change, list the verdicts that stood on the old schedule (tester registry entries and paper strategies on
  that instrument, creation passes and refusals on that instrument), reprice each through the engine with the
  CL-1161 verdict, and record and tell the result. It re-judges nothing. To break in step 2: which store holds each
  verdict's gross edge, and how many verdicts each of the 11 changes would have listed.
- **O3, O2 plus an automatic re-judgement:** queue each listed verdict for the tester or creation loop to re-run at
  the new schedule. Broken: a re-judgement of the same window is a counted trial (CL-802's trial note, White 2000),
  and an un-pass of a live paper strategy is an edge-lifecycle act under §19 that `fee_change.py`'s own docstring puts
  outside a cost watcher's remit. It needs a ruling and cannot be self-resolved.
- **O4, extend `cost_relook` to fire on a revision:** re-opens CL-802's ruled pin 3. Out unless Hussain re-rules it.
- **O5, do nothing beyond the 2026-12-11 fix:** the record of 11 changes, 4 of them carrying live paper strategies on
  a figure five times too wide, is the evidence against.

**Leaning, not yet a recommendation:** O2, with O1 folded in as the forward half (an announced change is reported by
the same sweep through `FeeChangeWatch.assess`). Step 2 grades the sources (stale-verdict and recalculation
practice; one source arguing against automatic re-judgement), and step 3 refines the recommendation.

**Still to measure before step 3 (owed, not done):**
- For each of the 11 changes, the count of tester and creation verdicts on that instrument dated before the change
  (`data/tester/registry.jsonl`, `data/loop_state/bg_progress*.jsonl`, `data/loop_state/bg_passes.jsonl`, live tree,
  read-only).
- Whether each verdict store carries the gross edge needed to reprice it, or only a pass/fail.

### 1.3 The owed measurement: verdicts standing on each superseded schedule (2026-12-11, live tree, read-only)

`research/data/R-CL1162/verdicts_per_change.py` -> `verdicts_per_change.json`, over `data/tester/registry.jsonl`
(49 rows) and `data/loop_state/bg_passes.jsonl` (57 rows) in the live tree:

| Change (key, version, effective, notice) | Tester admissions before | Creation passes before |
|---|---|---|
| BTC-USD/kraken v2, 2026-07-31, 0 | 0 | 0 |
| ISUS/ibkr v2, 2026-09-22, 1 | 1 (BH-ISUS-001) | 0 |
| ISUS/ibkr v3, 2026-10-05, 0 | 1 | 0 |
| CHFSGD/ibkr v2, 2026-10-01, 0 | 1 (S-BG-7669) | 1 |
| CHFSGD/ibkr v3, 2026-10-19, 0 | 1 | 1 |
| CHFZAR/ibkr v2, 2026-09-29, -1 | 1 (S-BG-7685) | 1 |
| CHFZAR/ibkr v3, 2026-10-19, 0 | 1 | 2 |
| MXNZAR/ibkr v2, 2026-09-24, -2 | 2 (S-BG-7900, S-BG-7903) | 2 |
| MXNZAR/ibkr v3, 2026-10-19, 0 | 2 | 4 |
| AMD.US/ibkr v2, 2026-10-16, 0 | 2 (S-BG-0238, S-BG-0239) | 7 |
| CHRW.US/ibkr v2, 2026-10-16, 0 | 1 (S-BG-11265) | 1 |

**10 of the 11 changes had at least one admitted tester strategy standing on the superseded schedule**, and each of
those 10 changed with no notice. Nothing re-judged any of them on the change: by CL-1162's own grep the
reconsideration has no production caller, and `venue_fees` and `cost_sensitivity` say of themselves that they apply
and re-judge nothing (1.1).

**Neither store carries a cost or edge figure** (no key containing cost, edge, bps or fee in any of the 106 rows).
So O2 cannot reprice from these rows. It either (O2a) LISTS each affected verdict with the old and new schedule and
the cost change, which these stores support today, or (O2b) reprices through a per-strategy gross edge read from the
strategy's own measurement record (`data/backtests/<strategy>/post_test.jsonl`, last row, per CLAUDE.md's index).
Step 2 checks whether that record carries a gross edge and a cost basis for these eleven strategies. The split
between O2a and O2b is the main question step 3 has to answer.

## 2. Step 2 — the sources at each break, graded, and the stores re-read

The sources were fetched by a research leg on 2026-12-11. No PDF rendered, so every source was read at abstract level
except S2 (the paper's text as HTML). The quotes were copied from the fetched pages; the one secondary reading is
marked.

| Grade | # | Source | Read | Grade detail | Quote (verbatim) | Bears on |
|---|---|---|---|---|---|---|
| A | S1 | Mokhov, Mitchell, Peyton Jones, "Build systems à la carte: Theory and practice", J. Functional Programming 30, e11 (2020) (https://www.cambridge.org/core/journals/journal-of-functional-programming/article/build-systems-a-la-carte-theory-and-practice/097CE52C750E69BD16B78C318754C7A4) | abstract; minimality definition from a secondary page, unverified | A (peer-reviewed; replication not established) | *"we offer a systematic, and executable, framework for developing and comparing build systems"* | For recomputing exactly the dependents of a changed input, in a DETERMINISTIC setting (O3's shape) |
| A | S3 | Novy-Marx & Velikov, "A Taxonomy of Anomalies and Their Trading Costs", RFS 29(1):104-147 (2016) (https://ideas.repec.org/a/oup/rfinst/v29y2016i1p104-147..html) | abstract | A | *"Transaction costs always reduce strategy profitability, increasing data-snooping concerns."* | Both ways: a cost change can flip a verdict (so a stale verdict matters), and cost-sensitive re-evaluation feeds data snooping |
| A | S4 | Harvey, Liu & Zhu, "... and the Cross-Section of Expected Returns", RFS 29(1):5-68 (2016) (https://ideas.repec.org/a/oup/rfinst/v29y2016i1p5-68..html) | abstract | A | *"Given this extensive data mining, it does not make sense to use the usual criteria for establishing significance."* | The other way: an automatic re-judgement is another test and raises the bar (against O3) |
| A | S5 | Bailey, Borwein, López de Prado & Zhu, "The Probability of Backtest Overfitting", J. Computational Finance 20(4) (2017) (https://ideas.repec.org/a/rsk/journ0/2471206.html) | abstract | A (one author then a practitioner) | *"Standard statistical techniques designed to prevent regression overfitting, such as hold-out, tend to be unreliable and inaccurate in the context of investment backtests."* | The other way: re-selecting on the same history is the overfitting it measures (against O3) |
| C | S2 | Missier, Cala & Wijaya, "The data, they are a-changin'", arXiv 1604.06412 (2016) (https://ar5iv.arxiv.org/html/1604.06412) | text (HTML) | C (preprint) | *"We note that changes in the content of the external resources may invalidate some, but not all, of the results"* | The middle path: provenance names WHICH results a change invalidates; a separate decision chooses which to redo |

**Read across the breaks.** S1 is the case for O3, but for deterministic builds, where a re-run is free of
statistical cost. S4 and S5 say a re-run of a strategy judgement is NOT free: it is another trial on the same window,
which is what CL-802's relook already prices as one counted look. S3 says the stale verdict matters, because cost
moves viability. S2 (C, so shape only, never decisive) names the split this note reaches: first identify which
results a change touched, then decide separately which to redo. **No source compares flag-and-report with automatic
re-run for strategy verdicts** (the leg searched and found none); that comparison rests on our own measurement.

### 2.1 The stores, re-read for O2b (2026-12-11, live tree, read-only)

- The eight admitted strategies in 1.3 have no `data/backtests/<id>/` folder. None of `data/tester/t1_state.jsonl`,
  `t0_frozen.jsonl` or `telemetry.jsonl` carries a gross edge or a cost basis for S-BG-7669 (only
  `dials_vs_f28.cost = "paper charge inside the declared interim by construction"`). **O2b (reprice from a stored
  gross edge) has nothing to read.** Repricing would mean re-running the strategy, which is O3.
- `adaptive_apex/testing/cost_dial.py` (the T2 dial, RULED addendum 291): *"The dial is the schedule as of the CYCLE
  DAY, known by that day"*. So every NEW paper or live decision already prices at the schedule in force. The gap is
  narrower than the row's words: nothing says that an admitted strategy's standing verdict, judged before the change,
  rests on a figure since superseded.

## 3. Step 3 — the options refined, and the recommendation

### 3.1 R-CL1162-1: RECOMMEND O2a with O1's forward half folded in (PROVISIONAL, self-resolved)

**What is built.** In `adaptive_apex/runtime/fee_change.py`, beside the unused `detect_schedule_change`:

- `schedule_changes(registry, *, on, lookback_days)`: every registered schedule version that has a predecessor on
  the same (instrument, venue, account class) key and was RECORDED in the window `(on - lookback_days, on]`. A change
  is dated by its `recorded_at`, because that is when the estate could first know it. Each change carries a kind
  read from its own dates: **ANNOUNCED** (`effective_from > recorded_at`, O1's forward case, the 1 in 11),
  **LANDED** (equal dates, 8 in 11) or **RESTATED** (`effective_from < recorded_at`, 2 in 11, a past already priced
  at the old figure).
- `verdicts_on_superseded(change, tester_rows, pass_rows)`: the admitted tester strategies (`data/tester/registry.jsonl`,
  `verified_on`) and creation passes (`data/loop_state/bg_passes.jsonl`, `run_on`) on that instrument dated before
  `max(effective_from, recorded_at)`, the last day a verdict could have stood on the old schedule.

In `adaptive_apex/alerts/rules.py`, `fee_schedule_change(root, *, day)`: one P1 candidate per change that has at
least one admitted tester strategy standing on the superseded schedule, keyed on the change
(`fee_schedule:<instrument>:<venue>:<account>:<version>`), naming the strategies, the kind, both schedule ids, and
the act: *re-judge at the new schedule is a decision for the strategy's owner (§19); this rule re-judges nothing*. A
change touching only creation passes is not paged. Their ids are listed in the same rule's diagnostics, so they are
recorded without paging.

**Why O2a.** It closes the measured gap: 10 of 11 changes stood admitted verdicts on a superseded figure and nobody
was told (1.3). It needs no stored gross edge, which does not exist (2.1). It re-judges nothing, so it adds no
trial (S4, S5) and takes no §19 act (`fee_change.py`'s own docstring). Following S2's split, it IDENTIFIES the
affected results and leaves the decision to redo them where §19 puts it.

**Why not each other option.**
- O1 alone fires 1 in 11 and has no reader. Its case is kept: an ANNOUNCED change is reported by the same sweep, with
  no pipeline wiring and no alpha needed.
- O2b has no gross edge to read (2.1).
- O3 is a counted re-trial and a §19 act (S4, S5). It needs Hussain, and this note does not resolve it.
- O4 re-opens CL-802's ruled pin 3.
- O5 leaves the 10 in 11 untold.

**The three provisional choices in R-CL1162-1, each with its basis (R1).**
- (a) **Report only, never re-judge.** Basis: S4, S5 and §19 (cited above). The routed alternative is O3.
- (b) **P1, and only where an admitted tester strategy stands on the old schedule.** Chosen a priori. A standing
  paper or live verdict on a superseded figure is the case that carried four strategies at five times the cost
  (CLAUDE.md R4 (c)). A creation pass has not been admitted, and its next judgement prices at the new schedule
  through the cell's cost door. P1 is the tier of the neighbouring cost lines (`cost_drift`,
  `cost_registration_needs`).
- (c) **A 14-day lookback.** Chosen a priori. Each change is told once under its own key (`alerts/queue.py`: P1 is
  sent once and repeated once at 24 h), so the window bounds only how long a missed alerts loop can be absent and
  still tell. It is also what keeps the 11 historical changes, the newest recorded 2026-10-19 and 53 days before
  2026-12-11, from all paging on the day the rule deploys. A longer window would re-page history, and a shorter one
  would lose a change during a two-week outage of the alerts loop.

**What it does that the check does not require (R3).** The row's check is "a production caller exists". This
build:
- names the stale verdicts, not only the change;
- reads a RESTATED past, which a forward watch never sees;
- covers every registered key, not one pipeline's instrument;
- needs no alpha, so it works where no stored edge exists.

### 3.2 The seven break-test items, against the recommendation

- **Reused holdout.** None: nothing is fitted. The gate (step 4) replays the 11 real changes the options were broken
  on, which confirms and is not out of sample. The seeded planted registries are the out-of-sample leg.
- **Hindsight labels.** Each change's kind is read from its own two dates, fixed at registration.
- **Small N per cell.** 11 real changes, 3 kinds, 1 ANNOUNCED. The kind rule does not rest on them. The planted
  worlds carry every kind many times.
- **Uncounted trials.** The rule counts none: it re-judges nothing (S4, S5).
- **Cost differences.** None: no figure moves, and the rule prices nothing.
- **A settled ruling it re-opens.** None. CL-802's pin 3 is untouched (O4 rejected). §19 is respected, since the rule
  names the owner's act and does not take it. Addendum 291's cycle-day dial is unchanged.
- **An existing module it duplicates.** It reuses `fee_change.py`, where `detect_schedule_change` was built for D5-2
  and never called in production, and `registry`'s own schedule list. It does not duplicate `venue_fees` (which
  measures the venue against the registry) or `cost_sensitivity` (which is a counterfactual over a ruled grid).

## 4. Step 4 — pre-registration (committed before the gate script and before any code)

**Simulation leg:** scripts/mc_cl1162_schedule_sweep.py

The gate is committed ALONE after this section and before any build code or scored run. Fixed seeds 20261211 and
1162; one fresh seed at run time, named in the results. Every invariant is exact: one miss is RED. Materiality: one
untold change, or one change told twice under two keys, is the defect itself, so no tolerance is meaningful.

**The interfaces the build will expose, named now so the gate is written against them:**
- `fee_change.schedule_changes(registry, *, on, lookback_days) -> list[ScheduleChangeNotice]`, ordered by
  `(recorded_at, instrument_id, venue, account_class, version)`. A notice carries `instrument_id`, `venue`,
  `account_class`, `before` and `after` (`schedule_id@version`), `version`, `effective_from`, `recorded_at` and
  `kind` (one of `ANNOUNCED`, `LANDED`, `RESTATED`). A version is a change when another version exists on its key
  with an earlier `effective_from`, and it is in the window when `on - lookback_days < recorded_at <= on`.
- `fee_change.verdicts_on_superseded(notice, tester_rows, pass_rows) -> (tester_ids, pass_ids)`. A row is on the
  notice's instrument when the two instrument names agree after upper-casing, dropping `-` and dropping any `.SUFFIX`.
  It stood on the old schedule when its date (`verified_on`, `run_on`) is before `max(effective_from, recorded_at)`.
- `alerts.rules.fee_schedule_change(root, *, day, registry=None) -> (candidates, diagnostics)`, with
  `FEE_CHANGE_LOOKBACK_DAYS = 14`. One P1 per notice with at least one tester id, keyed
  `fee_schedule:<instrument>:<venue>:<account>:<version>`.

**The invariants.**
- **M1, the real registry replayed.** For each of the 11 changes in 1.1:
  - `on = recorded_at`, then `+7`, then `+13` days: the change is found exactly once.
  - `on = recorded_at - 1` and `on = recorded_at + 14`: it is not found.
  - PREDICTED kinds: 1 ANNOUNCED (ISUS v2), 8 LANDED, 2 RESTATED (CHFZAR v2, MXNZAR v2).
- **M2, no deploy flood.** On the real registry, `on = 2026-12-11` with the 14-day window finds 0 changes.
- **M3, the real stores (live tree, read-only).** `verdicts_on_superseded` per change. PREDICTED: the tester counts
  of table 1.3 (0, 1, 1, 1, 1, 1, 1, 2, 2, 2, 1). A RESTATED change's cutoff is its `recorded_at`, which is 1-2 days
  after the 1.3 cutoff, so a count that moves there is REPORTED with its row, not scored.
- **M4, the rule replayed.** `fee_schedule_change` with the real registry and the live stores, run on each change's
  `recorded_at`. PREDICTED: exactly one P1 for each of the 10 changes with a tester admission and none for BTC-USD
  v2. All 10 keys are distinct. On 2026-12-11 there are 0 candidates.
- **M5, planted registries.** 200 worlds per seed: 5 to 30 keys, 1 to 4 versions per key, and per-version notice
  drawn from -3 to +10 days. The sweep's set over a sweep of `on` days equals the planted set of changed versions
  recorded in each window, exactly (recall and precision both 1). A key with one version yields nothing.
- **M6, the gate's own plants.** Each must turn M5 RED:
  - (a) a sweep dated by `effective_from` instead of `recorded_at`;
  - (b) a window closed at its far end (`>=`) instead of open;
  - (c) a version counted as a change when it is its key's FIRST.
  If any one passes M5, the gate cannot tell the built rule from that error.
- **M7, the tier.** In planted stores, a change touching only creation passes gives no candidate and lists its ids in
  a diagnostic. A change touching a tester id gives one P1.

**Plants and twins in the test file** (`tests/test_cl1162_schedule_change_told.py`). Each plant is RED on HEAD
before the build.
- P1: a LANDED change with an admitted tester strategy gives one P1 naming it. TWIN: the same change with no tester
  row gives none.
- P2: a RESTATED change (recorded after its effective date) is found and named RESTATED. TWIN: a version that is its
  key's first is never a change.
- P3: `rules.evaluate` carries the candidate.

## 5. Step 4c — results, against the pre-registration at bbf70ca2

The gate `scripts/mc_cl1162_schedule_sweep.py` was committed ALONE at 98785237 and is unchanged since. It was run on
the build, first on the fixed seeds and then to its record with the fresh seed 51211:
`artifacts/mc_cl1162_schedule_sweep/run_2026-12-11.json`, **verdict GREEN**, seeds
[20261211, 1162, 51211], 0 failures.

- **M1 (the 11 real changes).** Each was found exactly once on `recorded_at`, +7 and +13, and not on -1 or +14.
  Kinds were {'ANNOUNCED': 1, 'LANDED': 8, 'RESTATED': 2}, as predicted; the RESTATED pair is CHFZAR v2 and MXNZAR v2, as predicted.
- **M2.** 0 changes in the window on 2026-12-11. There is no deploy flood.
- **M3 (live stores, read-only), tester/creation per change.** AMD.US v2 2/7; BTC-USD v2 0/0; CHFSGD.FOREX v2 1/1; CHFSGD.FOREX v3 1/1; CHFZAR.FOREX v2 1/1; CHFZAR.FOREX v3 1/2; CHRW.US v2 1/1; ISUS v2 1/0; ISUS v3 1/0; MXNZAR.FOREX v2 2/2; MXNZAR.FOREX v3 2/4. Every tester count equals table 1.3,
  including the two RESTATED changes, whose later cutoff moved nothing (reported: none).
- **M4.** One P1 for each of the 10 changes with a tester admission, 10 distinct keys, and none for BTC-USD v2. 0
  candidates on 2026-12-11.
- **M5.** 200 planted registries per seed, swept every third day over 260 days: the sweep's set equals the planted
  changed versions in every window, exactly.
- **M6.** Each of the gate's own wrong sweeps differs from the truth on many (world, day) pairs, so each one turns
  M5 RED: seed 20261211: dated-by-effective 6104, closed window 1441, first version 4360, seed 1162: dated-by-effective 6232, closed window 1495, first version 4411, seed 51211: dated-by-effective 6061, closed window 1475, first version 4358.
- **M7.** A change touching only creation passes gives no candidate, and a diagnostic names it. A change touching a
  tester id gives one P1 naming the strategy.

**One deviation from the pre-registration, a name only.** The constant section 4 named `FEE_CHANGE_LOOKBACK_DAYS` is built as `SCHEDULE_CHANGE_LOOKBACK_DAYS` (value 14, unchanged). `tests/test_cost_registry_conformance.py` `test_t1b_cost_rates_outside_the_registry_match_the_frozen_inventory` reads any `FEE...= <number>` assignment as a cost rate written outside the registry. A day count is not a rate, and renaming it keeps the inventory exact. The gate does not read the constant.

**Plants and twins** (`tests/test_cl1162_schedule_change_told.py`). All 7 were RED on 5d8a723b before the build; the
twins could not run there either, since the functions did not exist. All 7 pass on the build.

**Agreement:** the three legs agree that the estate must NAME the verdicts a schedule change stranded, and that
it must not re-judge them on its own: code (10 of 11 changes stranded admitted verdicts, and new decisions already
price at the cycle day), vault (CL-1162, and §19's lifecycle owner) and research (S4 and S5 against an automatic
re-run; S2's split between identifying and redoing). They DISAGREE on one point: S1 favours automatic
recomputation of dependents. That holds for deterministic builds, not for a statistical judgement on a reused
window. It is why O3 is routed to Hussain and not built.
