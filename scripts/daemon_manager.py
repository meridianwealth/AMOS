"""daemon_manager.py — the ONE reliable lifecycle for the standing loops.

Stateless: the OS and the PID files under data/daemon/ are the only state;
there is nothing long-running to itself go stale (R-DAEMON alternative C).
Every failure mode observed on 2026-09-16 is attacked directly:

  * STALE GHOST  — each PID file records the git commit at launch; `status`
    flags STALE-CODE when it differs from HEAD, and `restart` replaces it.
  * cmd QUOTING  — launch is subprocess.Popen(ARGV LIST), no shell, no
    cmd wrapper, no quotes to be stripped.
  * STUCK HANDLE — the child owns its log; the manager opens it, hands the
    handle to Popen, and closes its own copy at once, so nothing the
    manager holds can linger on the file.
  * INVISIBILITY — identity is the PID FILE, never a CommandLine match.
  * SINGLE INSTANCE — start refuses when a live daemon exists; UNMANAGED
    strays (a live loop with no PID file) are named by `status`, not silent.

Commands: status | start <loop|all> | stop <loop|all> | restart <loop|all>
          | ensure   (start any that are not running, on current code)

Loop semantics are unchanged — same scripts, same args.
Determinism: no wall-clock reads in any decision path; timestamps are only
recorded, never compared for logic except PID create-time identity.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PID_DIR = os.path.join(ROOT, "data", "daemon")
#: The closure walker lives in the REAL repo (this file's own tree), which
#: is deliberately not `ROOT`: tests redirect ROOT to a temp dir and must
#: still import it. `_watched` computes the closure relative to ROOT, so a
#: redirected root simply yields an empty derivation.
_REAL_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REAL_REPO not in sys.path:
    sys.path.insert(0, _REAL_REPO)
PY = sys.executable

#: The standing loops, by name -> (script, args, log). One place, so a
#: reader sees exactly what runs. Args are a LIST (no quoting hazard).
#: `LAUNCH_DATE` is substituted at launch with the calendar date — a
#: clock read in the LAUNCHER, which is orchestration (each runner's own
#: documented pattern), never a decision input. DEFECT FOUND 2026-09-18
#: (item 14 S2): the literal dates below (09-03 / 09-01 / 09-04) made every
#: restarted tester and fabric cycle run its FIRST pass on a two-week-old
#: date — and the daemons restart on every watched-code change, so the
#: first tester learning row on the record carried cycle_on 2026-09-03.
LAUNCH_DATE = "LAUNCH_DATE"
LOOPS = {
    "tester": (["scripts/loop_tester.py", "--run-on", LAUNCH_DATE,
                "--continuous", "--interval-seconds", "3600"],
               "data/tester/loop_run.log"),
    "creation": (["scripts/loop_background.py", "--run-on", LAUNCH_DATE,
                  "--continuous"],
                 "data/loop_state/bg_run.log"),
    "fabric": (["scripts/loop_fabric.py", "--run-on", LAUNCH_DATE,
                "--continuous", "--interval-seconds", "3600"],
               "data/prospecting/fabric_run.log"),
    # Build order line 12 (item 10, 2026-09-19): the cost-sensitivity
    # counterfactual as a standing WEEKLY measurement — boundary cadence
    # (H16's pattern). The toll leg is exact and instant; the judged leg
    # is a seeded sample inside the script's compute budget, run through
    # the counterfactual runner's scratch pools (kc4_pool.jsonl digested
    # before and after, every run).
    "cost_sensitivity": (["scripts/cost_sensitivity_weekly.py", "--run-on",
                          LAUNCH_DATE, "--continuous", "--interval-seconds",
                          "604800"],
                         "data/health/cost_sensitivity_run.log"),
    # 2026-09-22 (addendum 327): measured venue costs vs the registry as a
    # standing DAILY measurement — Kraken public spread samples every
    # cycle, Kraken TradeVolume when credentials are in the daemon's
    # environment (a refusal is a log line, the loop goes on), the drift
    # verdicts printed; the registry changes only by a dated commit.
    "venue_fees": (["scripts/venue_fee_measure.py", "--run-on", LAUNCH_DATE,
                    "--continuous", "--interval-seconds", "86400"],
                   "data/health/venue_fee_run.log"),
    # Charter build order C1 (MX-04, 2026-09-19): the ops executor. Polls
    # the charter's inputs ledger for signed command envelopes and walks
    # each through the design's server-owned lifecycle; the page renders
    # the state from L.runs and never asserts it. Research: charter
    # research/R-C1-executor.md.
    "executor": (["scripts/loop_executor.py", "--continuous",
                  "--interval-seconds", "5"],
                 "data/runs/executor_run.log"),
    # CL-89 component 7 (addendum 536; rulings resolved 2026-10-03): the
    # estate's notifier. Reads the records the health estate already writes,
    # decides DELIVERY only, sends through Telegram, answers read-only
    # commands. Takes NO date — like the executor it reads its clock once per
    # poll at the edge. Unconfigured, it records and sends nothing.
    "alerts": (["scripts/loop_alerts.py", "--continuous",
                "--interval-seconds", "60"],
               "data/alerts/alerts_run.log"),
    # CL-123 (2026-10-07): the two regime loops. They were NEVER under this
    # manager — `git log -S "regime_loop" -- scripts/daemon_manager.py` over
    # the whole history returns no commit, and the same for cross_asset_loop
    # — so nothing started them after a reboot, nothing restarted them, and
    # no store they write sits inside any liveness census. Measured silence
    # before this entry: `artifacts/regime_loop_calls.jsonl` last row
    # 2026-09-01T11:57:23Z (36 days) and `artifacts/cross_asset_regime_
    # calls.jsonl` 2026-08-26T11:39:20Z (42 days), with no alarm of any kind.
    #
    # REGISTRATION IS THE MECHANISM, NOT A NEW MONITOR. `LOOPS` is the one
    # table `scripts/loop_alerts.py` `daemon_liveness` iterates, so a dead
    # loop becomes a P0 "DAEMON NOT RUNNING" candidate in
    # `adaptive_apex/alerts/rules.py` `daemons_down` within the alerts poll,
    # and `HC.daemon_code` gains its code-freshness question for each. R1
    # BASIS for restarting rather than only alarming: Gray 1985 (Tandem TR
    # 85.7, primary, grade A) measured *"one out of 132 software faults was
    # a Bohrbug, the remainder were Heisenbugs"* — retry cures the great
    # majority. Gray's own discriminator is also why the cross-asset loop
    # DECLARES its input rather than only being restarted: a fault that
    # survives retry is solid, and restart will not cure it.
    #
    # PROVISIONAL. The CL-123 row says *"whether it belongs under the daemon
    # manager is the runtime owner's"* call. Per CLAUDE.md's governance rule
    # the stated default is implemented, marked provisional and surfaced —
    # not resolved. Neither script takes arguments: each loops on its own.
    "regime": (["scripts/regime_loop.py"],
               "data/loop_state/regime_run.log"),
    "cross_asset": (["scripts/cross_asset_loop.py"],
                    "data/loop_state/cross_asset_run.log"),
}


def launch_argv(argv, today: str) -> list:
    """The argv with LAUNCH_DATE resolved to `today` (threaded in)."""
    return [today if a == LAUNCH_DATE else a for a in argv]


#: Shared code every loop's behaviour depends on — a change here restarts
#: all loops. Kept small and explicit so the fingerprint is cheap and a
#: reader sees exactly what is watched. The loop's OWN script is added
#: per-loop in _watched. Extend this list as the hot shared surface grows.
_SHARED_WATCH = (
    "adaptive_apex/reporting/l_emitter.py",
    "adaptive_apex/reporting/receipts.py",
    "adaptive_apex/testing/scheduler.py",
    "scripts/measure_strategy_metrics.py",
)


def _watched(name: str) -> list:
    """The loop's own script, the hand-listed shared floor, AND every
    first-party file the script reaches by import or subprocess - DERIVED,
    never hand-maintained (item 6, addendum 305). Measured before the
    change: 28 of 174 commits in 30 days changed code the tester ran and
    the hand list restarted it for none of them. The hand list stays as an
    explicit floor so nothing it watched is ever lost by derivation."""
    argv, _log = LOOPS[name]
    watched = [argv[0]] + list(_SHARED_WATCH)
    try:
        from adaptive_apex.governance.import_closure import closure_relpaths
        derived = closure_relpaths([argv[0]], ROOT)
    except Exception:            # never let the watch break a restart
        derived = []
    seen = set()
    out = []
    for rel in watched + derived:
        if rel not in seen:
            seen.add(rel)
            out.append(rel)
    return out


def _source_fingerprint(name: str) -> str:
    """A hash over the loop's own script + the shared hot code. Catches
    BOTH committed changes and uncommitted on-disk edits — so `ensure`
    restarts a loop within one cycle of ANY change to code it runs. A
    missing watched file hashes as its absence (also a change worth a
    restart). Deterministic; no clock."""
    import hashlib
    h = hashlib.sha256()
    for rel in _watched(name):
        p = os.path.join(ROOT, rel)
        h.update(rel.encode())
        try:
            with open(p, "rb") as fh:
                h.update(fh.read())
        except OSError:
            h.update(b"\x00MISSING")
    return h.hexdigest()[:16]


def _head_commit() -> str:
    try:
        out = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def _pid_path(name: str) -> str:
    return os.path.join(PID_DIR, f"{name}.pid.json")


def _read_pid(name: str):
    try:
        with open(_pid_path(name), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


def _proc_create_time(pid: int):
    """Process create-time (epoch) for PID, or None if it is not running.
    Used to defeat PID reuse: a recycled PID has a newer create-time than
    the record. Windows via CIM; POSIX via /proc."""
    if os.name == "nt":
        try:
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 f"$p=Get-CimInstance Win32_Process -Filter "
                 f"\"ProcessId={int(pid)}\"; if($p){{"
                 f"[int64]([datetime]$p.CreationDate - (Get-Date '1970-01-01'))"
                 f".TotalSeconds}}"],
                capture_output=True, text=True, timeout=10)
            s = out.stdout.strip()
            return int(s) if s else None
        except Exception:
            return None
    try:
        st = os.stat(f"/proc/{int(pid)}")
        return st.st_ctime
    except OSError:
        return None


def _alive(rec: dict) -> bool:
    """Live AND the same process we launched — not a reused PID. A record
    with no create-time recorded (older launch) falls back to existence."""
    pid = rec.get("pid")
    if not pid:
        return False
    ct = _proc_create_time(pid)
    if ct is None:
        return False
    rec_ct = rec.get("create_time")
    if rec_ct is None:
        return True                          # legacy record: existence only
    return abs(ct - rec_ct) <= 2             # same process (2s tolerance)


def _kill(pid: int) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                       capture_output=True)
    else:
        try:
            os.kill(pid, 9)
        except OSError:
            pass


def _store_guard(name: str, action: str):
    """F58 / CL-167: None when `name` may run, else the refusal line.

    Once the live stores leave git, `stash --all` and `clean -x` delete them
    and any checkout, reset, restore or revert onto a pre-untrack tree
    rewinds them silently (F58 break test; git-checkout documentation:
    ignored files are overwritten "silently ... This is the default
    behavior"). The same operations delete or rewind the pid files, so the
    next `ensure` kills the running loop as a ghost and starts it fresh —
    into the redo of everything its dedup memory forgot. The guard
    (`adaptive_apex/governance/store_floor.py` `restart_guard`) refuses a
    loop whose dedup store went backwards against its out-of-tree floor or
    the newest evidence snapshot. A refused loop is simply not running, so
    the P0 "DAEMON NOT RUNNING" alert already raised for any `LOOPS` member
    tells a person. FAIL-OPEN: a guard that cannot read its records lets the
    loop run and the line says so."""
    try:
        from adaptive_apex.governance import store_floor as _SF
        v = _SF.restart_guard(ROOT, name)
    except Exception as exc:                       # pragma: no cover - fail-open
        print(f"{name}: live-store guard not judged ({type(exc).__name__}: {exc}) — fail-open")
        return None
    if v.ok:
        return None
    import datetime as _dt
    try:
        _SF.record_refusal(ROOT, v, _dt.date.today().isoformat(), action)
    except Exception:                              # pragma: no cover
        pass
    return (f"{name}: REFUSED by the live-store guard ({action}) — {v.reason()}; "
            f"see `py -3.14 tools/evidence_snapshot.py status`")


def start(name: str, quiet: bool = False) -> str:
    if name not in LOOPS:
        return f"{name}: unknown loop"
    rec = _read_pid(name)
    if rec and _alive(rec):
        return f"{name}: already running (pid {rec['pid']}) — skipped"
    refused = _store_guard(name, "start")
    if refused:
        return refused
    argv, log = LOOPS[name]
    import datetime as _dt
    argv = launch_argv(argv, _dt.date.today().isoformat())
    os.makedirs(PID_DIR, exist_ok=True)
    logpath = os.path.join(ROOT, log)
    os.makedirs(os.path.dirname(logpath), exist_ok=True)
    # the child owns the log handle; we close our copy immediately.
    fh = open(logpath, "a", encoding="utf-8")
    try:
        proc = subprocess.Popen(
            [PY] + [os.path.join(ROOT, argv[0])] + argv[1:],
            cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            creationflags=(subprocess.CREATE_NO_WINDOW
                           if os.name == "nt" else 0))
    finally:
        fh.close()
    ct = _proc_create_time(proc.pid)
    record = {"pid": proc.pid, "script": argv[0], "log": log,
              "started_at": int(time.time()), "create_time": ct,
              "git_commit": _head_commit(),
              "source_fp": _source_fingerprint(name)}
    with open(_pid_path(name), "w", encoding="utf-8") as f:
        json.dump(record, f)
    return f"{name}: STARTED pid {proc.pid} on {record['git_commit'][:8]}"


def stop(name: str) -> str:
    rec = _read_pid(name)
    if not rec:
        return f"{name}: no pid file — nothing to stop"
    if _alive(rec):
        _kill(rec["pid"])
    try:
        os.remove(_pid_path(name))
    except OSError:
        pass
    return f"{name}: stopped (pid {rec.get('pid')})"


def restart(name: str) -> str:
    stop(name)
    time.sleep(1.5)                          # let the OS reap the tree
    return "restarted -> " + start(name)


def _unmanaged() -> list:
    """Live loop processes with no matching live PID file — the ghost the
    old setup let run invisibly. Best-effort (CommandLine may be null)."""
    if os.name != "nt":
        return []
    try:
        # 2026-09-19 (C2 live proof): the executor joined the pattern — a
        # stale loop_executor.py (pid 52192, 09:20, old code) polled the
        # same ledger beside the managed one and kept overwriting the
        # command map; a ghost this walker cannot see is never cleared.
        # Match only python.exe running a loop SCRIPT — never a shell whose
        # own command line happens to contain the pattern (that self-match
        # made this report its own query process as a ghost, 2026-09-16).
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" "
             "| Where-Object { $_.CommandLine -match "
             "'loop_tester\\.py|loop_background\\.py|loop_fabric\\.py|loop_executor\\.py|cost_sensitivity_weekly\\.py|venue_fee_measure\\.py|loop_alerts\\.py|regime_loop\\.py|cross_asset_loop\\.py' } "
             "| ForEach-Object { $_.ProcessId }"],
            capture_output=True, text=True, timeout=15)
        live = {int(x) for x in out.stdout.split() if x.strip().isdigit()}
    except Exception:
        return []
    managed = set()
    for nm in LOOPS:
        r = _read_pid(nm)
        if r and _alive(r):
            managed.add(r["pid"])
    return sorted(live - managed)


def clear_unmanaged() -> list:
    """Kill stray loop processes that no live PID file owns — the ghosts
    holding stale code and locked log handles. Returns the PIDs cleared.
    This is the recovery primitive: it makes a messy state clean so a
    fresh start cannot be blocked by a ghost's held handle."""
    strays = _unmanaged()
    for pid in strays:
        _kill(pid)
    if strays:
        time.sleep(1.5)                      # let the OS reap + release
    return strays


def status() -> int:
    head = _head_commit()
    print(f"HEAD: {head[:8]}")
    any_stale = False
    for name in LOOPS:
        rec = _read_pid(name)
        if rec and _alive(rec):
            src_changed = rec.get("source_fp") != _source_fingerprint(name)
            stale = rec.get("git_commit") != head or src_changed
            any_stale = any_stale or stale
            tag = ("  <-- SOURCE CHANGED: `ensure` auto-restarts it"
                   if src_changed else
                   "  <-- STALE COMMIT: restart to pick up HEAD"
                   if stale else "")
            print(f"  {name:9s} RUNNING  pid {rec['pid']:<7} "
                  f"on {str(rec.get('git_commit'))[:8]}{tag}")
        elif rec:
            print(f"  {name:9s} STOPPED  (pid file points at a dead "
                  "process — `ensure` will restart it)")
        else:
            print(f"  {name:9s} STOPPED  (no pid file)")
    strays = _unmanaged()
    if strays:
        print(f"  UNMANAGED loop processes (ghosts): {strays} "
              "-- `restart all` will clear them")
    return 1 if (any_stale or strays) else 0


def ensure() -> int:
    """Idempotent: start any loop not running, AND restart any running
    loop whose source changed since it launched — so a code change is
    picked up within one cycle of the 5-min scheduled `ensure`, with no
    long-running watcher daemon to itself go stale. Clears ghosts first so
    a stray holding a log handle can never block a fresh start."""
    cleared = clear_unmanaged()
    if cleared:
        print(f"cleared unmanaged ghosts: {cleared}")
    for n in LOOPS:
        rec = _read_pid(n)
        if rec and _alive(rec):
            # F58: a RUNNING loop whose dedup store went backwards is redoing
            # work right now — stop it; `start` will refuse it until a person
            # restores or accepts the store.
            refused = _store_guard(n, "stop-running")
            if refused:
                print(refused)
                print("  " + stop(n))
                continue
            if rec.get("source_fp") != _source_fingerprint(n):
                print(f"{n}: source changed since launch — auto-restart")
                print("  " + restart(n))
            else:
                print(f"{n}: running, source unchanged — skipped")
        else:
            print(start(n))
    return 0


def main(argv) -> int:
    cmd = argv[0] if argv else "status"
    target = argv[1] if len(argv) > 1 else "all"
    names = list(LOOPS) if target == "all" else [target]
    if cmd == "status":
        return status()
    if cmd == "ensure":
        return ensure()
    if cmd in ("start", "stop", "restart"):
        # restart/start clear ghosts first (a stray holds the log handle).
        if cmd in ("start", "restart"):
            cleared = clear_unmanaged()
            if cleared:
                print(f"cleared unmanaged ghosts: {cleared}")
        fn = {"start": start, "stop": stop, "restart": restart}[cmd]
        for n in names:
            print(fn(n))
        return 0
    print(f"unknown command {cmd!r}; use status|start|stop|restart|ensure")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
