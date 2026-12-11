# R-CL1162: nothing in the running estate re-judges anything when a fee schedule changes (F74 / CL-1162), four steps for R-CL1162-1

Session A6, worktree wt-A6, 2026-12-11, base 235562d3. Hand F74-STANDING-REDS-UNOWNED (amos-assistant, 2026-12-11).
Companion to `research/R-CL1161-fee-change-verdict.md` (CL-1161 / CL-1136, FIXED at 93607baf, addendum 1690), which
made the fee-change watcher's verdict the engine's own. This note is about who CALLS it.

**Four-step: step 1 of 4**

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
