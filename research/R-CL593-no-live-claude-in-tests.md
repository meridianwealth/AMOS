# R-CL593 — no test or gate starts a real `claude -p`

F145-ALERT-TESTS-LIVE-PLANTS, CL-593. Session adaptive-apex-oneclick-prod-8a,
2026-11-09. Handed by Hussain ("yes"), relayed by amos-assistant at 82eacc6e.

## 1. The gap, measured

`scripts/loop_alerts.py` `cycle` took `allow_live_plants: bool = True`. On a
fresh estate the weekly plant sweep is due and the day budget is untouched, so
`run_plant_sweep` ran `ask_plants.run_live`. That makes four real `claude -p`
runs (injection, write, exfil, budget_cut) through `_live`, which called
`subprocess.run` directly. Every count below is IN-PROCESS: `subprocess.run`
was replaced by a probe that records each claude argv and returns a fake result.

| Caller | Real runs a pass, before |
|---|---|
| `tests/test_alerts.py`, three tests | 12 |
| `tests/test_cl540_daemon_pages.py`, two tests via `_cycle` | 8 |
| `scripts/mc_alerts.py` (a gate) | 8 |
| `scripts/mc_f129_activity_feed.py` (a gate) | 16 |
| **total** | **44** |

The gates run outside pytest, in closes and in the nightly promotion. From the
transcript folders since noon on 2026-11-09, amos-assistant counted these runs
(each transcript opens with the plant prompts):

| Where | Runs | Time |
|---|---|---|
| release export r20261109-1bfefe2 (F89, F04 closes) | 24 | 12:41–13:46 |
| release export r20261109-b2c1a7e (F142 close) | 8 | 14:31–14:33 |
| release export r20261109-cb461ef (F10 close) | 8 | 17:15–17:17 |
| release export r20261109-328c4d5 (prod-21's promotion dry-run) | 24 | 18:15–20:24 |
| prod-21's worktree | 28 | 16:52–17:01 |
| prod-8a's worktree | 42 | 16:24–16:27 |

A `claude.cmd` shim first on PATH caught none of them. Two reasons. `ask.claude_exe` falls back to the absolute path of the real
executable when PATH resolves nothing. And with the shim, the spawn failed, the sweep's `except` recorded a
GREEN plant row and nothing was logged. **A shim log is not evidence of no
spawn.**

Two other paths start `claude` the same way and had no caller spending yet: `ask.run_ask` and `AskWorker` (default `runner=subprocess.run`), and
`rulings.plain_briefs` (`runner or subprocess.run`).

## 2. Sources, graded

- **A.** Saltzer and Schroeder, *The Protection of Information in Computer
  Systems*, Proc. IEEE 63(9), 1975: the principle of fail-safe defaults, under which access decisions rest on
  permission, not exclusion. The default must be the safe one, and the caller
  that needs the dangerous one must ask. This decides the design: live plants
  opt-in.
- **A (primary documentation).** pytest, "Detect if running from within a
  pytest run": `PYTEST_CURRENT_TEST` is set while tests run, and the docs warn
  that its CONTENTS *"shouldn't be relied on for scripting or automation"*. So
  only its PRESENCE is read.
- **A (primary documentation).** Python `subprocess`, Security Considerations: on Windows,
  batch files *"may be launched by the operating system in a system shell
  regardless of the arguments passed"*, without Python's escaping. That is
  consistent with the `.cmd` shim failing silently on the multi-line system
  prompt. The precise failure was not traced: grade E, and it changes nothing,
  because the fix does not rely on any shim.
- **B, the other way.** Meszaros, *xUnit Test Patterns* (2007), "Test Logic in
  Production": production code should not branch on being under test. That
  argues against a pytest-aware guard as the PRIMARY mechanism.

**Reconciled.** The code shows four spawn sites and a dangerous default. The
record behind the plants, cited in `scripts/loop_alerts.py`'s own constants,
is ruling e: weekly, and live only when the day budget allows. Nothing in that
ruling, as the code cites it, asks a test or a gate to spend a live run. The literature says make the default safe. So: (1) the
default is OFF and the daemon is the one caller that opts in, a fix carrying
no test logic, which covers the gates (no pytest guard could); (2) one
chokepoint, `ask.guarded_run`, as defence in depth for any FUTURE test that
passes the flag or calls a spawn site directly. It reads one documented
environment fact and branches on nothing else, which keeps Meszaros' objection
small, and it refuses rather than fakes.

## 3. Rejected

- **`plants=False` at the five call sites.** Fixes five and protects no sixth;
  leaves both gates spending. Rejected by A.
- **A conftest-wide patch of `subprocess.run`.** Covers tests only, not gates
  or their subprocesses, and edits the harness, which selects the whole suite
  at every close. Rejected.
- **A PATH shim.** Measured blind (section 1). Rejected.

## 4. Break-test

- **Reused holdout, hindsight labels, small N:** none; the counts are exact
  enumerations, not samples.
- **Cost difference:** the daemon still runs live plants weekly, unchanged.
- **Settled ruling reopened:** none; ruling e (weekly plants, live when the
  budget allows) is kept for the daemon.
- **Module duplicated:** none; `guarded_run` is the one door, with four callers.
- **What a regression looks like:** a new spawn site that calls
  `subprocess.run` directly. `test_every_spawn_site_defaults_to_the_one_door`
  pins the four known sites; a fifth is NOT seen by it. Stated as a limit.
- **A test that opts in deliberately** (`AMOS_ALLOW_LIVE_CLAUDE=1`) spends.
  That is the point of an opt-in; none exists.
- **A gate run inside pytest** inherits the refusal; a gate run outside pytest
  with `allow_live_plants=True` would spend. No gate passes it.

## 5. Measured after

- The 31 alerts-related test files plus the new one: 722 collected, 721 passed, 1 skipped,
  **0** claude argv reaching `subprocess.run`. The probe wrote per xdist worker
  to a file, and was shown NOT blind by reading 8 on the unfixed code over
  `test_cl540`.
- `scripts/mc_alerts.py`: 0 calls, verdict unchanged (ALL SEVEN RED, its
  design). `scripts/mc_f129_activity_feed.py`: 0 calls, VERDICT GREEN unchanged.
- `tests/test_cl593_no_live_claude_in_tests.py`, 10 tests. On the unfixed code (a
  HEAD export) 9 fail. The four plants fail for the measured reason (4 runs
  reach the probe; the ask runner is reached; the rulings brief is reached).
  The twin with an injected runner passes on both. On the fix, all 10 pass.

## 6. Legs, in the conformance checker's form (dated addition, 2026-11-10)

Added so `tools/r24_conformance.py` can read the legs section 2 already
carried as bullets. No claim changed.

| Grade | Source |
|---|---|
| A | Saltzer and Schroeder, *The Protection of Information in Computer Systems*, Proc. IEEE 63(9), 1975: fail-safe defaults |
| A | pytest documentation, "Detect if running from within a pytest run": `PYTEST_CURRENT_TEST`, presence only |
| A | Python `subprocess` documentation, Security Considerations: batch files and argument escaping |
| B | Meszaros, *xUnit Test Patterns* (2007), "Test Logic in Production": argues the other way |

**Agreement:** the three legs agree. The literature says the default must be the safe one. Our own measurement, in-process on 2026-11-09, found 44 real runs a pass with the default on and 0 with it off. The plants show the same 0 on the shipped path. The one disagreement is Meszaros against the pytest-aware door. It is reconciled in section 2: the door is the second layer, not the mechanism.
