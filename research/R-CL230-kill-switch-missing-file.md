# R-CL230 — what a MISSING kill-switch file means (2026-10-14)

**Question (fault CL-230):** when the kill-switch file is missing, should the
live bot treat trading as DISABLED (fail closed, as a corrupted file already
does) instead of ENABLED as today?

**Ruled 2026-10-14:** a missing GLOBAL file fails closed; a missing SCOPED file
keeps meaning "never fired". Hussain, verbatim: *"recommendation ratified"*.
Record: the dated note under ledger addendum 665.

## 1. What the code does today (read 2026-10-14, HEAD 3ff2957)

`adaptive_apex/runtime/kill_switch.py` `KillSwitch.check`: missing file →
`MISSING_FILE_DEFAULT_ENABLED`, `enabled: True`, `fail_closed: False`; an
unparseable file → `CORRUPTED_FILE`, `enabled: False`, `fail_closed: True`.
The same rule serves every scope.

## 2. Every reader (searched across `adaptive_apex/`, `scripts/`)

| Reader | Scope | Missing file today |
|---|---|---|
| `adaptive_apex/run_live_loop.py` | GLOBAL, explicit path | trades on |
| `adaptive_apex/run_paper_live_loop.py` | GLOBAL, explicit path | trades on |
| `scripts/crypto_probe_run.py` | GLOBAL, reads the JSON itself | raises: already fails closed |
| `adaptive_apex/health/watcher.py` (`WATCH.kill_switch`) | GLOBAL | RED alarm |
| `adaptive_apex/alerts/rules.py` `kill_switch` | GLOBAL | "unreadable", defers to the watcher |
| `adaptive_apex/scenarios/apex_harness.py` F4-4, `tests/test_kill_switch_scopes.py` | INSTRUMENT, GLOBAL | enabled, pinned |

Scoped files are written ONLY when a condition fires
(`adaptive_apex/runtime/kill_conditions.py` `KillSwitchMonitor._write_disabled`).
On disk today: `data/kill_switch.json` (`{"enabled": true}`) and no scoped file.
No managed daemon (`scripts/daemon_manager.py` `LOOPS`) runs a live order loop,
and no live loop process was running at the time of reading.

## 3. Break test

* **The ruling (GLOBAL missing → closed, SCOPED missing → never fired):**
  nothing changes today, because the file exists. A deleted global file means a
  halt with working orders cancelled (the live loop's existing
  `halt_and_cancel` path) and the watcher's RED, where today it means trading
  continues under that RED.
* **Fail closed for every scope:** a scoped file exists only after its stop
  fires, so "missing" would read as stopped for every never-fired instrument,
  permanently. That is worse, and it is why the scopes split.
* **Keep as is:** the stop can revert to go when its record disappears, and
  since addendum 687 the global file is git-ignored, so `git clean -x` and
  `git stash --all` delete it.

## 4. Known gap

A fired SCOPED file is untracked and not ignored, so `git clean` can delete
it and the instrument reads never-fired. Covered only by the CL-167 standing
rule against those commands in this tree.

## 5. Not decided here

There is no run-room command to re-arm the switch; a re-arm is a hand edit.
Building the ruled behaviour (`KillSwitch.check`, and re-pointing
`tests/test_kill_switch_scopes.py`'s missing-file test for GLOBAL) is CL-230's
engineering half.
