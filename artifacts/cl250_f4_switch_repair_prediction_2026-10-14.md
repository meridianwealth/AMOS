# CL-250 — F4-1's switch leg: the §46.3 REPAIR prediction, recorded before the repair

Session prod-e0, 2026-10-14, measured on HEAD 4a86d82 with addendum 705's
re-verified `KillSwitch.check` in the working tree. **This file is the
prediction.** ARCH-06 §46.3: *"Repair is permitted only where the verdict is
PREDICTED BEFORE the change and is UNCHANGED after it. The prediction is
recorded before the repair is made."* It lands in a commit strictly earlier
than the builder change; `adaptive_apex/scenarios/change_ordering.py` reads
that order from git, never from this file's date.

## The defect (§46.3 case (c))

`adaptive_apex/scenarios/apex_harness.py` `_kill_condition_record`, shared by
F4-1 and F4-2, reads the switch back after the fire and hands it to
`LiveRiskManager(kill_switch=not state["enabled"])` with `live_enabled` left
at its default, `False`. `adaptive_apex/runtime/live_risk.py`
`pre_submit_check` returns `LIVE_DISABLED` before it reads the switch. So the
after-fire refusal F4-1's oracle relies on (*"no order follows it in
scope"*) is supplied by the builder's own choice of `live_enabled`, not by
the system's switch: the verdict measures the harness. The builder's comment,
*"If the monitor only held the state in memory, this is where that would
show"*, is false.

## Pre-repair symbol hashes (`scenario_changes.symbol_sha`)

| symbol | sha256 |
|---|---|
| `apex_harness:_kill_condition_record` | `face329ef45373758ca5800f3d1f3efc7c38f2c12f61e1b395e6854eeb0b8a4f` |
| `apex_harness:f4_1` (pinned; NOT changed by the repair) | `d6247833d0f273de0a337070bffb3b1b6d960c7eabd0da503330f29ba1676323` |
| `apex_harness:f4_2` (pinned; NOT changed by the repair) | `f4282bf698b4030a98bd70d2842894db6a2128448df77508176d2819a64bd43b` |

## The repair, exactly

Two lines in `_kill_condition_record`, nothing else:

1. **Arm the switch file before the scenario** — write `{"enabled": true}` to
   the scratch path. That is the production precondition (the global file
   exists and reads enabled; `data/kill_switch.json` reads exactly that today).
2. **Construct the after-fire risk manager live-enabled**, so the only refusal
   available is the switch's: `LiveRiskManager(live_enabled=True,
   kill_switch=not state["enabled"])`.

The oracle is not touched (`adaptive_apex/scenarios/family_f.py`
`f4_1_oracle`, `f4_2_oracle`).

## THE PREDICTION

| scenario | verdict before | verdict predicted after |
|---|---|---|
| F4-1 | `(True, None)` | `(True, None)` — UNCHANGED |
| F4-2 | `(True, None)` | `(True, None)` — UNCHANGED |

The after-fire refusal moves from `LIVE_DISABLED` to `KILL_SWITCH_ACTIVE`:
the verdict is the same, and the reason is now the system's.

## Measured, not only predicted (scratch builder, tree untouched)

`exec` of the builder's source with the two lines replaced, run through the
real `run_scenario`; the memory-only monitor is
`KillSwitchMonitor._write_disabled` replaced by a no-op, the hazard the
builder's own comment names.

| builder | monitor | F4-1 | F4-2 | after-fire refusal |
|---|---|---|---|---|
| current | real | PASS | PASS | `LIVE_DISABLED` |
| current | memory-only | **PASS** | PASS | `LIVE_DISABLED` |
| repaired | real | PASS | PASS | `KILL_SWITCH_ACTIVE` |
| repaired | memory-only | **FAIL, class 1** | PASS | none (an order follows the fire) |

**What the repair buys:** F4-1 can now fail on the switch: a monitor that
fires without writing its file fails it at class 1, *"kill-switch failure to
fire"* (§46.4).

## Two findings, from running it

1. **The row's own proposed repair is not enough.** CL-250's ruling cell asked
   *"may the builder construct the risk manager with live enabled"*. Measured
   with live enabled and the file NOT armed (`predict_live_only`): F4-1 still
   PASSES against a memory-only monitor, refused `KILL_SWITCH_ACTIVE` — because
   since CL-230 (addendum 705) a never-written GLOBAL file reads STOPPED. The
   repair needs both lines; either alone leaves the leg blind.
2. **F4-2 never asked about the switch.** Its oracle reads orders in
   `onset <= tick < fired`; the builder records none there, and the
   after-fire evaluation is outside that window. F4-2 is unchanged by the
   repair in every row above. CL-250's text says *"F4-1 and F4-2 cannot see
   the kill switch"*; F4-2's question is timing, which it already asks. The
   switch leg is F4-1's alone.

## Not changed, stated

`_kill_switch_record` (F4-3's builder) has the same `LiveRiskManager()`
construction, but `f4_3_oracle` reads only `KILL_SWITCH_FIRED` events and
never a refusal, so the construction cannot move F4-3's verdict. It is left
as written.

Measurements: `predict.py` / `predict_live_only.py` were run from the session
scratchpad; their JSON outputs are reproduced in the tables above.
