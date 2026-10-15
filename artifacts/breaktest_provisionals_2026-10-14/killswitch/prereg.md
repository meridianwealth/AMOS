# Pre-registration — break test of R-CL230-2, R-CL230-3, R-CL251-1 (2026-10-14)

Written BEFORE any experiment below was run. Nothing here is changed after the
first run; deviations are recorded in report.md as deviations.

## Facts read before writing (code, not documents)

* Readers: `KillSwitch.check` (live loop, 5 s poll, `run_live_loop.py` `time.sleep(5)`;
  paper loop, `poll_interval_seconds` 60, `config/system.yaml`); `observe` (alert rule,
  `scripts/loop_alerts.py --interval-seconds 60` under `scripts/daemon_manager.py`;
  watcher, scheduled task every 5 min, `scripts/run_health_watcher_cycle.cmd`).
* A single stopped reading in the live loop is LATCHING: `halt_and_cancel` (cancels
  EVERY open order, incl. any resting exit) then `break` / raise — the process exits.
* A single MISSING/UNREADABLE reading in the alert rule is a P0 candidate; the queue
  SENDS a P0 on first sight (no persistence requirement), with sound, never deferred,
  repeats every 30 min until acked; a resolved P0 sends a silent line.
* In-tree writers of the global file: `KillSwitchMonitor._write_disabled` and
  `risk_switches.trip_operational`, both `Path.write_text` (truncate-in-place, not
  atomic), both write JSON `false`. No in-tree writer writes `true`: every re-arm is a
  human hand edit (no run-room command; `command_executor.py` has none).

## Designs compared

* (a) RULED — the reader at this tree's HEAD.
* (b) LENIENT — same as (a) but: decodes by BOM (utf-8-sig / utf-16), and coerces
  `enabled` tokens: bool; int 0/1; strings "true/false/yes/no/on/off/1/0"
  case-insensitive; anything else CORRUPTED; a non-object body CORRUPTED (raise is
  not a serious alternative — measured on HEAD to kill the loop without cancel).
* (b') BOM-TOLERANT STRICT — (a) plus BOM decoding only (no coercion).
* (c) HEAD-before-705 — `git show 29466b6:adaptive_apex/runtime/kill_switch.py`
  (identical to 5ae97db~1): missing = GO, truthiness coercion, non-object RAISES.

## Worlds

* W-A ENCODING/AUTHORING CENSUS: every realistic way the file is written — the two
  in-tree writers; Python json.dump / write_text; Windows PowerShell 5.1 `>`,
  Out-File, Set-Content (default and -Encoding utf8/unicode/ascii), ConvertTo-Json
  piped to each; [IO.File]::WriteAllText; cmd `echo >`; pwsh 7 if installed; Notepad
  and VS Code by their documented save defaults (bytes synthesised — GUI not driven);
  hand-typed value variants true/True/"true"/1/"yes"/false/False/"false"/0/"no"/null,
  typos. Bytes are produced in scratch; each has an INTENDED state (GO or STOP).
* W-B WRITE RACE: a writer rewrites a scratch switch with `{"enabled": true}` in a
  tight loop by (i) Path.write_text (the in-tree method), (ii) temp + os.replace,
  (iii) PowerShell Set-Content; a reader calls `KillSwitch.check` continuously.
  Fraction of non-GO readings f and writes/s R give a vulnerable window per write
  w = f / R seconds.
* W-C EXTERNAL HOLDER: a second process repeatedly opens the scratch file (i) with
  share mode 0 (exclusive — backup/sync tool shape), (ii) share READ|WRITE (AV /
  indexer shape, no DELETE), holding it D ms; reader polls; fraction unreadable.
* W-D THE ESTATE'S OWN RECORD: `data/health/watcher_cadence.jsonl` rows (5-min
  cycles) and the pre-CL-251 watcher, which alarmed RED on absent/unparseable/OSError
  (`_read_json` catches OSError), read-only. Zero alarms over N cycles gives an upper
  95% bound 3/N per read (rule of three) on ambient transient unreadability.

## Metrics

* STOP->GO count (dangerous) and GO->STOP count (availability) per design over W-A.
* Per-read probability p of a non-GO reading on an ARMED file, per world.
* Expected spurious P0 pages / 30 days = 43,200 alert polls x p; expected spurious
  live-loop halts / 30 days = 518,400 x p (each latching, all orders cancelled).

## Refutation rules (fixed now)

* R-CL230-2 / R-CL230-3 are REFUTED if (i) ANY W-A method yields STOP->GO under (a),
  or (ii) a DEFAULT-settings authoring method (no hand-typed quoting) yields GO->STOP
  under (a) because of a non-object body or non-boolean `enabled` while (b) reads it
  GO and (b) has 0 STOP->GO over W-A. HOLD WITH LIMIT if GO->STOP from them arises only
  from hand-typed non-JSON-boolean values. Basis: a ruling that costs availability on
  the normal re-arm path with no safety gain is wrong; one that only refuses typos is
  the Saltzer-Schroeder trade the note cites.
* R-CL251-1 is REFUTED if the expected spurious P0 pages per 30 days from transient
  unreadability on a healthy estate exceeds 1 (95% upper bound, W-B..W-D). Basis:
  chosen a priori — one false wake with sound a month for a single owner; above it a
  P0 trains ack-without-reading (SEC 34-70694 para 19 shape). HOLDS WITH LIMIT if
  <= 1/month but the P0 is raised when no money is at risk (no live loop running, no
  position), or a single transient poll pages (no persistence) — judged by reading
  the rule and queue code. Tier comparison P0 vs P1: cost of P1 = a real global stop
  at night waits up to 9 h (quiet 23-08) with the live loop exited and every resting
  exit order cancelled.
* Anything not measurable is listed as such, never filled by argument.
