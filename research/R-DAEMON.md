# R-DAEMON — reliable loop-daemon lifecycle (no more stale ghosts)

Filed 2026-09-16 under the build methodology.

## The failure modes observed THIS session (evidence)
1. **Stale ghost daemon**: a daemon started before C8 kept running pre-C8 code and
   overwrote the live emit with "no cadence" every cycle — the code was fixed on disk but
   the process never reloaded. [S1: reproduced live; overview showed stale emit while
   `_joints('.')` gave the right answer.]
2. **cmd quoting quirk**: `cmd /c cd /d X && py script >> log` with quotes strips them
   past two quote chars → task result 1, empty log. [S1: reproduced locally, exit 1.]
3. **Stuck file handle**: "Device or resource busy" on a log after the writer died —
   a cmd.exe wrapper held the handle. [S1: reproduced.]
4. **Process invisibility**: loop processes showed null CommandLine, so
   `Win32_Process | match loop_*` found 0 while daemons were live. [S1: observed.]
5. **No version awareness**: nothing said "this running daemon is stale code, restart it".

## Alternatives
- **A. Keep the PowerShell guard + scheduled tasks** — the status quo, flaky on all 5.
- **B. A long-running Python supervisor** (supervisord-style) that spawns+monitors children.
  Rejected: the supervisor is itself a daemon that can go stale — it re-creates failure 1.
- **C. A STATELESS manager CLI** (status/start/stop/restart/ensure) using PID files +
  git-commit stamping + direct `subprocess.Popen` (NO cmd, NO shell, NO quotes). The OS and
  the PID files are the only state; nothing long-running to go stale. **Chosen** — it
  attacks each failure mode directly:
  - stale ghost → PID file records the git commit at start; `status` flags STALE-CODE when
    it != HEAD; `restart` reliably replaces it.
  - quoting → Popen takes an arg LIST, no shell, no quotes to strip.
  - stuck handle → the child owns its log; the manager opens it, hands it to Popen, closes
    its own copy immediately, so no manager-held handle lingers.
  - invisibility → identity is the PID FILE, not a CommandLine match.
  - single instance → start refuses if a live PID file exists; `status` names UNMANAGED
    strays (a live loop with no PID file) so a ghost is visible, not silent.

## Break-test of C (lie/die/drift)
- **Lie — PID reuse**: a PID file points at a PID the OS reassigned to something else.
  Guard: `alive(pid)` requires BOTH the PID to exist AND its start-time to match the record
  (a reused PID has a newer create-time); on Windows read create-time via CreateToolhelp /
  `wmic`/CIM; fall back to the loop's own progress-ledger freshness as corroboration.
- **Die — killed mid-restart**: restart is kill→verify-dead→start; if interrupted, the PID
  file is left pointing at a dead PID and `status` shows STOPPED — an idempotent re-run of
  `ensure` fixes it. No partial state is trusted.
- **Drift — someone starts a loop outside the manager**: `status` detects a live loop
  process with no matching PID file and reports UNMANAGED; `ensure` refuses to double-start.

## MC / V-gate (scripts/test_daemon_manager.py)
The lifecycle is a small state machine → exhaustive transition test, not MC: start→running,
start-again→refused (single instance), restart→new pid + fresh commit, stop→gone,
stale-code detection when the recorded commit != HEAD, PID-reuse not-alive when the
recorded start-time mismatches. A short-lived dummy child stands in for a loop.

## Rollout
`daemon_manager.py ensure` becomes the ONE thing the scheduled task / logon runs (replacing
the guard's body); the PowerShell guard is retired to call it. Loop semantics unchanged
(same scripts, same args).
