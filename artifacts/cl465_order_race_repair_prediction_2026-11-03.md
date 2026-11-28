# F26 / CL-465 — `scripts/mc_order_races.py`: the PREDICTION, recorded before any change

Session adaptive-apex-oneclick-prod-8a, 2026-11-03, measured on HEAD d481aa8c in
two detached, junction-free worktrees (`C:/t/w8h` plain HEAD, `C:/t/w8a` with
the prepared change). **This file is the prediction, and it lands in a commit
strictly earlier than any change to the harness or the gate.** git's order is
the record of that, never this file's date.

**Nothing in the live tree's harness, gate or tests changes in this act.** The
change moves the gate's verdict RED to GREEN and does not satisfy R-F118-1's
clause 1 (the gate has never read GREEN), so under ARCH-06 §46.3 it is not a
repair: it is raised as **R-CL465-1** and the gate *"is left as it stands until
that ruling is given"*. The prepared change is
`research/R-CL465-proposed-patch.diff` (applies cleanly to d481aa8c); the
reasoning is `research/R-CL465-order-race-venue-fidelity.md`.

## What the change is (builder and verdict rule; the oracle untouched)

1. `order_race_harness.KrakenScriptedVenue` — the client id echoed on status
   and listing rows and answered by `find_order_by_client_id` from the
   listing, as `live_kraken_adapter` does. `ScriptedVenue` unchanged in
   every answer it gives (it gains `lost_order_ids`, read only to attribute).
2. `SETTLE = settle_for(account_sync.K_MISSES)` — poll, then K reconciles
   each followed by a poll.
3. `fail_closed_foreign(bot, venue)` — CL-179's exact signature, computed
   OUTSIDE `_classify`.
4. The gate runs BOTH venues. Kraken: RED on any non-CLEAN, non-REFUSED
   outcome (the rule unchanged). No-echo: the same, except a BLOCKED_FOREVER
   carrying CL-179's signature reads KNOWN_CL179, counted and printed; any
   other BLOCKED_FOREVER reads RED. The exception keys on the MODE judged.
5. Eight plants, each judged on the venue where its guard bears load.

**The oracle is not touched.** `inspect.getsource(order_race_harness._classify)`
sha256 `0bde3e68b8fc6cb825efe98e1d3a8d053d8e7f39b0aa8306deec32c2a80514eb`
before and after (pinned by a test in the prepared change).

## THE PREDICTION (defaults: max_len 5, 3,000 worlds, seed 20260930)

| reading | HEAD d481aa8c | predicted after the change |
|---|---|---|
| verdict | RED — BLOCKED_FOREVER, DIVERGED (exit 1) | **GREEN (exit 0)** |
| kraken scenarios / exhaustive / sampled | not run | CLEAN 12 / 14,762 / 3,000 |
| no-echo scenarios | CLEAN 12 | CLEAN 12 |
| no-echo exhaustive (14,762) | CLEAN 12,476 · BLOCKED 1,880 · DIVERGED 406 | CLEAN 12,882 · KNOWN_CL179 1,880 |
| no-echo sampled (3,000) | CLEAN 2,353 · BLOCKED 378 · DIVERGED 269 | CLEAN 2,622 · KNOWN_CL179 378 |
| schedules that move | — | only BLOCKED_FOREVER to CLEAN/KNOWN and DIVERGED to CLEAN, every one containing LOST_SUBMIT |
| the three existing plants | all RED (no-echo venue) | all RED, each on the venue named in the gate |
| new plants strip_echo, forget_pending, never_repair, held_gate, short_settle | — | all RED |
| `tests/test_order_race_harness.py` | 24 passed | 36 passed (one FINDING pin retired with a dated note and replaced; the settle pin reads the K-derived length; twelve new) |

## Measured, not only predicted (worktree `C:/t/w8a`; live tree untouched)

* The gate: exactly the table above, exit 0, byte-identical on a second run.
* `--all-plants`: 8 run, every one RED. Its FIRST run read
  `--plant-strip-echo` GREEN — the CL-179 exception keyed on the venue the run
  ENDED on, so a stripped Kraken run was excused. Corrected to key on the mode
  judged; recorded as a false invariant of the gate's own, found by running it.
* Under the planted held gate, 13,198 of 14,762 no-echo schedules read RED and
  1,564 (10.6%) are excused because the same schedule carries a genuine
  CL-179 case; the Kraken mode, which has no exception, reads the same defect
  RED.
* The harness test file: 36 passed. The four peer test files
  (`test_f23_testing_engine`, `test_cl226_inflight_poll`,
  `test_live_lifecycle_entry_ended`, `test_f63_execution_delay`): 100 passed
  on HEAD and 100 passed with the change.
* Peer gates, HEAD against the change, each run once in each worktree:

  | gate | HEAD exit | changed exit | output |
  |---|---|---|---|
  | `scripts/mc_f23_testing_engine.py` (swaps `h.ScriptedVenue`) | 0 | 0 | byte-identical |
  | `scripts/mc_f28_live_path.py` (swaps it; S4 uses the default settle) | 0 | 0 | identical but one line, `lock_restart_after_kill_s_max` 0.482 against 0.746 — a wall-clock timing of a process restart on a loaded machine, not an outcome |
  | `scripts/mc_forward_exposure.py` (leg D uses the default settle) | 0 | 0 | byte-identical |
  | `scripts/mc_cl226_inflight_poll.py` | 0 | 0 | byte-identical |
  | `scripts/mc_exception_handling.py` | 0 | 0 | byte-identical |

## How the clauses of R-F118-1 read on this change

1. GREEN on the same state just before the first RED — **NOT MET.** The gate
   was built RED four ways (addendum 447) and has never read GREEN; its
   DIVERGED class was RED before F23 for real reasons (447 F3). Its
   BLOCKED_FOREVER class read 0 in every committed record before F23.
2. The first-RED commit removed the stressor from the builder's world —
   **NOT MET as written.** F23 changed the SYSTEM (the bot gained the lookup
   and the K-repair) and the builder did not follow; the stressor (a lost
   submit) is still in the builder's world.
3. The oracle text byte-identical — MET (sha256 above).
4. Every plant still RED — MET (eight of eight).

Two clauses unmet, so the change is raised for ruling, not taken.
