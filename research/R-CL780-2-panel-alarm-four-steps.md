# R-CL780-2: which adopted question alarms when the cross-asset panel stops advancing, four steps (F211 / CL-780 part (b))

Session A6, worktree wt-A6, 2026-12-03. A companion to `research/R-CL780-regime-stall-ungraded.md`
(the build note: route, graded sources in section 9, the scored gate
`scripts/mc_cl780_regime_stall_r2.py`). Its section 14.3 found that option B3 does not
hold: the panel store's only grader, `HC.store_liveness`, is refused by the detector gate
and runs in SHADOW. This note takes the new option through the four steps, each in its own
commit. It is engineering, not a ruling: a health-checker change with no money, order,
universe or compliance in it, and no new number in a decision path. The deadline is
learned, not written here.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 The claim and its route (R4)

The claim: *"no adopted question alarms on a regime store that stops advancing while its
process lives"*. FILE `scripts/run_health_checker.py` step 3, QUOTE `for stage, path in
LOOP_LEDGERS.items():` over `"prospecting.loop"`, `"tester.loop"`, `"creation.loop"`.
FILE `adaptive_apex/health/detector_changes.py`, QUOTE *"A REFUSED CHANGE RUNS IN SHADOW
... it may not alarm"*. `refused_questions()` lists `HC.store_liveness` (run 2026-12-03).

- Step 1, our cached data: every `HC.store_liveness` receipt from 2026-11-25 to
  2026-12-03 is `SKIPPED` "SHADOW" (`data/health/harness_ledger.jsonl`).
- Step 2, the docstring: `store_liveness.py` says *"Stores a component is already wired to
  are left to that component's own question"*. `_wired()` reads only `monitors.WIRINGS`
  artifacts, and no WIRINGS artifact is a regime store (grep `regime|cross_asset` in
  `monitors.py`: none).
- Step 4, the consumer: `GRADED_CHECKERS` includes ALIVE, and `authority_gate.py` turns
  three consecutive run days AMBER on one condition into a RED candidate. So an ALIVE
  receipt from step 3 reaches the alarm path, and a shadow one does not.
- Steps 5 and 6 add nothing against this. The claim SURVIVES (clause (b)).

### 1.1 Measured on our stores (live tree, read-only, 2026-12-03 ~13:10Z)

`data/health/alive_baselines.json`, with the deadline computed by the shipped rule
(mean + 2.66 × mean moving range):

| store | spacings | max | deadline (d) | leave-one-out AMBER | prefix-replay AMBER (from n=20) |
|---|---|---|---|---|---|
| `cross_asset_panel.json` | 37 (FIRM) | 3.999 | 4.287 | 2 (both ~4.0 d) | 0 |
| `cross_asset_regime_calls.jsonl` | 40 | 3.994 | 3.95 | 1 | 2 |
| `regime_loop_calls.jsonl` | 53 | 4.000 | 1.404 | 1 | 1 |

`alive_last_write.json`: the panel was last written 0.92 days ago, quiet 0.
`regime_loop_calls.jsonl`'s rows hold one real gap over 1.5 days, 2026-09-01 to 2026-10-07
(36.1 d, CL-123's). Its 4.0-day spacing has no matching row gap, so it is a gap between
nightly looks, not a stall. A store written every few minutes is always young when looked
at, whatever its spacings say.

### 1.2 The options, each broken alone

| Option | What it is | Break, on the stores |
|---|---|---|
| **B4** put the panel store in the adopted ALIVE pass (nightly step 3) at a regime component, keyed `store:data/loop_state/cross_asset_panel.json` so its FIRM baseline carries | Reuses an adopted rule; no new number. | (i) False alarms on calendar spacings: the leave-one-out replay AMBERs on 2 of 37. The prefix replay, which is how the nightly met them, AMBERs on none. An AMBER escalates only after three consecutive days (`authority_gate`). (ii) A double receipt: `store_liveness` would still name the same store in shadow, which breaks its own docstring promise unless it is excluded. (iii) The component number is chosen a priori: 19 "Regime detection" (`question_bank.COMPONENTS`) is the nearest component, since no component owns the regime loops. |
| **B5** get `HC.store_liveness` adopted | Every unwired store alarms. | It names 2 to 18 stores a night as stopped (`halt_board.json` 22 d; 18 on 2026-12-02), and none of them is the panel. Adopting it is the detector gate's own decision (its prospective check, 0 of 2). It re-opens a settled refusal and floods the alarm path. |
| **B6** alarm on `cross_asset_regime_calls.jsonl` instead | A store the loop writes too. | Restarts write `panel-stalled` rows (65 of 71 are restarts, build note section 4.2), so a stalled panel under a restarting loop still looks alive. Its prefix replay AMBERs twice. The wrong store. |
| **B7** the loop alarms on itself, N sessions behind | The producer grades itself. | B2's break (build note section 8.2): publication lag is UNMEASURED, so N is a new number, and a dead loop raises nothing. S4 (E): *"less trustworthy, because they are inside the components"*. |

`regime_loop_calls.jsonl` (the per-asset loop) is outside CL-780 (b), which names the
PANEL. Its stall is the process dying, which `daemons_down` P0 catches, or its Kraken feed,
which is its own row. It is not added here.
