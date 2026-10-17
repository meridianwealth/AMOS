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
    # F72 / CL-227 (2026-10-15): the venue fill capture. It ran in no loop,
    # so the HELD store stopped at 2026-08-28 while the venue held four later
    # fills, and the book ladder (CL-65 decision 1, L = 30%) read UNMEASURED
    # on both venues and sized nothing. Read-only by construction (Kraken
    # TradesHistory, IBKR /iserver/account/trades); credentials from .env,
    # never printed; a venue that cannot be reached is a run record saying
    # so, never a retry storm. 3600 s is the CONSUMER's cadence: the tester
    # loop reads the book hourly, and `scripts/mc_f72_fill_capture.py` J6
    # measured a daily capture against it (R-F72-1, provisional).
    "fill_capture": (["scripts/capture_venue_telemetry.py", "--captured-on",
                      LAUNCH_DATE, "--continuous", "--interval-seconds", "3600"],
                     "data/forward/fill_capture_run.log"),
    # F10 / CL-311 (2026-10-17): the kappa collector. R-CL223-1's touch-charge
    # decision stands on the pooled clean kappa bound of the store this writes
    # (`data/health/kraken_kappa_samples.jsonl`); it ran on demand (two run days)
    # and nothing refreshed the figure. PUBLIC endpoints only, no key. One
    # 30-minute collection on the three majors a day (a priori: the public
    # counter at ~1 call/s for half an hour; 45-60 clean runs a day, so each
    # day clears MIN_INFORMATIVE alone); 86400 s is the consumer's cadence -
    # the F10 gate and R-CL216-3's `--kappa-floor` read the pooled bound, and
    # a day is the finest unit the store's `run_on` carries.
    "kappa_collector": (["scripts/measure_kraken_kappa.py", "--on", LAUNCH_DATE,
                         "--continuous", "--interval-seconds", "86400",
                         "--minutes", "30", "--pairs", "BTC-USD=XXBTZUSD",
                         "ETH-USD=XETHZUSD", "SOL-USD=SOLUSD"],
                        "data/health/kraken_kappa_run.log"),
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
    loop run and the line says so.

    NOT JUDGED (R-CL240-1, ratified 2026-10-15, addendum 715): the break test
    wedged the floor lock and this function returned None after 30 s with
    nothing printed, so `start` launched every loop unchecked and silently.
    Now a verdict that could not judge is PRINTED and RECORDED
    (`store_floor.record_not_judged`) and still returns None: never a
    refusal, and never a stop of a running loop."""
    import datetime as _dt
    try:
        from adaptive_apex.governance import store_floor as _SF
        v = _SF.restart_guard(ROOT, name)
    except Exception as exc:                       # pragma: no cover - fail-open
        print(f"{name}: live-store guard NOT JUDGED ({action}) — {type(exc).__name__}: "
              f"{exc}; fail-open")
        try:
            from adaptive_apex.governance import store_floor as _SF2
            _SF2.record_not_judged(ROOT, _SF2.GuardVerdict(
                name, True, note=f"guard raised: {type(exc).__name__}: {exc}", judged=False),
                _dt.date.today().isoformat(), action)
        except Exception:
            pass
        return None
    if v.ok:
        if not v.judged:
            outcome = "starting it unchecked" if action == "start" else "left running"
            print(f"{name}: live-store guard NOT JUDGED ({action}) — {v.note}; {outcome}, "
                  f"never stopped on this (R-CL240-1)")
            try:
                _SF.record_not_judged(ROOT, v, _dt.date.today().isoformat(), action)
            except Exception as exc:               # pragma: no cover
                print(f"  (the not-judged row was not recorded: {type(exc).__name__}: {exc})")
        return None
    try:
        _SF.record_refusal(ROOT, v, _dt.date.today().isoformat(), action)
    except Exception:                              # pragma: no cover
        pass
    return (f"{name}: REFUSED by the live-store guard ({action}) — {v.reason()}; "
            f"see `py -3.14 tools/evidence_snapshot.py status`")


def _deploy_decision(name: str, rec: dict):
    """CL-244: the deploy gate's verdict on replacing a running loop, or None
    when the gate itself could not run (fail-open: restart as before)."""
    try:
        from adaptive_apex.governance import deploy_gate as _DG
        return _DG.restart_decision(ROOT, name, _watched(name), rec.get("git_commit"))
    except Exception as exc:                       # pragma: no cover - fail-open
        print(f"{name}: deploy gate NOT JUDGED — {type(exc).__name__}: {exc}")
        return None


def _record_decision(d, fp_running, fp_disk, extra=None) -> None:
    try:
        from adaptive_apex.governance import deploy_gate as _DG
        _DG.record(ROOT, d, head=_head_commit(), fp_running=fp_running,
                   fp_disk=fp_disk, extra=extra)
    except Exception as exc:                       # pragma: no cover
        print(f"  (deploy decision not recorded: {type(exc).__name__}: {exc})")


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
    # CL-244: a start is never refused, but one onto uncommitted code is
    # recorded with the patch that ran, so a crash on it can be read later.
    try:
        from adaptive_apex.governance import deploy_gate as _DG
        sd = _DG.start_decision(ROOT, name, _watched(name))
        if sd.uncommitted:
            record["uncommitted"] = sd.uncommitted
            record["launch_patch"] = _DG.save_launch_patch(
                ROOT, name, record["source_fp"], sd.uncommitted)
        _record_decision(sd, None, record["source_fp"],
                         {"pid": proc.pid, "launch_patch": record.get("launch_patch")})
    except Exception as exc:                       # pragma: no cover - fail-open
        print(f"{name}: start not judged by the deploy gate — {type(exc).__name__}: {exc}")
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


def _cim_python() -> list:
    """FALLBACK enumeration, used only when psutil cannot be imported: the
    interpreter processes whose command line names a loop file, read through
    CIM. The substring below is a PRE-FILTER here and never the identity —
    F69 / CL-211: it named a pytest run of `tests/test_venue_fee_measure.py`
    a ghost and the 5-minute ensure killed it. Every candidate still goes
    through `process_identity.loop_of`; CIM gives no working directory, so a
    relative script reads UNRESOLVED and is never killed on this path."""
    if os.name != "nt":
        return []
    from adaptive_apex.runtime import process_identity as PI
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
             "Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" "
             "| Where-Object { $_.CommandLine -match "
             "'loop_tester\\.py|loop_background\\.py|loop_fabric\\.py|loop_executor\\.py|cost_sensitivity_weekly\\.py|venue_fee_measure\\.py|loop_alerts\\.py|regime_loop\\.py|cross_asset_loop\\.py|capture_venue_telemetry\\.py|measure_kraken_kappa\\.py' } "
             "| ForEach-Object { \"$($_.ProcessId)`t$($_.CommandLine)\" }"],
            capture_output=True, text=True, timeout=15)
    except Exception:
        return []
    procs = []
    for line in out.stdout.splitlines():
        pid, _, cmd = line.partition("\t")
        if pid.strip().isdigit():
            procs.append(PI.Proc(int(pid), "python.exe",
                                 PI.split_windows_cmdline(cmd.strip()),
                                 None, None, source="cim"))
    return procs


#: F69 / CL-211: WHICH loop a process is — the anchored rule, a hook so the
#: gate (`scripts/mc_f69_ghost_identity.py`) can plant the old rules into the
#: same path. Called as (argv, cwd, root, loops) -> Identity.
_identity_rule = None


def _candidates() -> list:
    """(Proc, Identity) for every interpreter process that IS one of this
    ROOT's loops (LOOP) or names one without the evidence to decide
    (UNRESOLVED). Identity is the file the interpreter executes, read by its
    own grammar and anchored to ROOT (`adaptive_apex/runtime/
    process_identity.py`), never a substring of the command line."""
    from adaptive_apex.runtime import process_identity as PI
    rule = _identity_rule or PI.loop_of
    procs = PI.python_processes()
    if procs is None:
        procs = _cim_python()
    loops = {n: argv for n, (argv, _log) in LOOPS.items()}
    me = os.getpid()
    out = []
    for pr in procs:
        if pr.pid == me:
            continue
        ident = rule(pr.argv, pr.cwd, ROOT, loops)
        if ident.verdict == PI.LOOP or (ident.verdict == PI.UNRESOLVED and ident.loop):
            out.append((pr, ident))
    return out


def _managed_pids() -> set:
    managed = set()
    for nm in LOOPS:
        r = _read_pid(nm)
        if r and _alive(r):
            managed.add(r["pid"])
    return managed


def _ghosts() -> list:
    """(Proc, Identity) for each positively identified loop process that no
    live PID file owns. UNRESOLVED processes are never ghosts."""
    from adaptive_apex.runtime import process_identity as PI
    managed = _managed_pids()
    return [(pr, i) for pr, i in _candidates()
            if i.verdict == PI.LOOP and pr.pid not in managed]


def _unmanaged() -> list:
    """Live loop processes with no matching live PID file — the ghost the
    old setup let run invisibly. Best-effort (a command line or working
    directory this process may not read is UNRESOLVED, never a ghost)."""
    try:
        return sorted(pr.pid for pr, _i in _ghosts())
    except Exception:
        return []


def _unresolved() -> list:
    """Processes that NAME a loop script but whose identity cannot be read
    from here (a relative path with no readable working directory) — shown
    by `status`, never killed."""
    from adaptive_apex.runtime import process_identity as PI
    try:
        managed = _managed_pids()
        return [(pr.pid, i.loop, i.reason) for pr, i in _candidates()
                if i.verdict == PI.UNRESOLVED and pr.pid not in managed]
    except Exception:
        return []


GHOST_RECORD = "ghost_kills.jsonl"


def _record_kill(row: dict) -> None:
    """One append-only row per ghost decision under the PID directory — a
    kill is never without a record (CL-211: *"A process that is not a loop
    is killed without a record"*). The stamp is recorded, never compared."""
    try:
        os.makedirs(PID_DIR, exist_ok=True)
        row = dict(row, at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   root=ROOT)
        with open(os.path.join(PID_DIR, GHOST_RECORD), "a", encoding="utf-8") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
    except OSError:
        pass


def _recheck(pr):
    """The process now at `pr.pid`, re-read the same way it was listed."""
    from adaptive_apex.runtime import process_identity as PI
    if pr.source == "cim":
        return next((p for p in _cim_python() if p.pid == pr.pid), None)
    return PI.snapshot(pr.pid)


def clear_unmanaged() -> list:
    """Kill stray loop processes that no live PID file owns — the ghosts
    holding stale code and locked log handles. Returns the PIDs cleared.
    This is the recovery primitive: it makes a messy state clean so a
    fresh start cannot be blocked by a ghost's held handle.

    F69 / CL-211: each pid is RE-READ immediately before the kill and killed
    only if it is still the process identified (same command line, same
    create time) — a pid is a number the OS reuses — and every decision is
    recorded."""
    from adaptive_apex.runtime import process_identity as PI
    try:
        ghosts = _ghosts()
    except Exception:
        return []
    cleared = []
    for pr, ident in ghosts:
        ok, why = PI.same_process(pr, _recheck(pr))
        row = {"pid": pr.pid, "loop": ident.loop, "argv": list(pr.argv or ()),
               "cwd": pr.cwd, "identity": ident.reason, "recheck": why}
        if not ok:
            _record_kill(dict(row, action="skipped"))
            continue
        _kill(pr.pid)
        cleared.append(pr.pid)
        _record_kill(dict(row, action="killed"))
    if cleared:
        time.sleep(1.5)                      # let the OS reap + release
    return sorted(cleared)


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
            pending = None
            if src_changed:
                # CL-244: say what `ensure` will do, not what it used to do.
                try:
                    from adaptive_apex.governance import deploy_gate as _DG
                    pending = _DG.uncommitted(ROOT, _watched(name))
                except Exception:
                    pending = None
            tag = (f"  <-- SOURCE CHANGED, RESTART DEFERRED: {len(pending)} watched "
                   f"file(s) uncommitted, e.g. {pending[0]}"
                   if src_changed and pending else
                   "  <-- SOURCE CHANGED: `ensure` auto-restarts it"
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
    for pid, loop, why in _unresolved():
        print(f"  UNRESOLVED pid {pid} names {loop}'s script ({why}) "
              "-- never cleared; read it by hand")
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
            fp_disk = _source_fingerprint(n)
            if rec.get("source_fp") != fp_disk:
                # CL-244 (F22 third fold, 2026-10-16): replace a running loop
                # only onto COMMITTED code that passes the preflight; while
                # any watched file is uncommitted the running process keeps
                # the code it loaded. `adaptive_apex/governance/deploy_gate.py`.
                d = _deploy_decision(n, rec)
                if d is not None and d.action in ("DEFER_UNCOMMITTED", "REFUSE_PREFLIGHT"):
                    _record_decision(d, rec.get("source_fp"), fp_disk)
                    shown = d.uncommitted[:3] or [f["file"] for f in d.new_findings[:3]]
                    print(f"{n}: source changed since launch — {d.action}: {d.note} {shown}")
                    continue
                if d is not None:
                    _record_decision(d, rec.get("source_fp"), fp_disk)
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
