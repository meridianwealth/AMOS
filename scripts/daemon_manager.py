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

CL-244's RELEASE MODEL (ledger addenda 717 and 783, 2026-10-17). This file
runs from one of two roots. In the WORKING TREE it behaves as before, under
the deploy gate (R-CL244-1). In a RELEASE — a frozen, non-git export of one
commit beside the repo, `adaptive_apex/governance/release.py`, whose `data/`
is a junction onto the live tree's — it launches every loop from the release
folder with the release id on the pid record, replaces a running loop only
when that loop runs OTHER code than this release (the tree before cutover,
the previous release after an adopt or rollback), and refuses to restart onto
a release whose files changed on disk. Once the live tree names a CURRENT
release (`tools/release.py adopt`), every other root STANDS DOWN: start,
restart and ensure are refused there, so a session's `ensure` from the tree
can never put the loops back onto it. `status` and `stop` work from any root.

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

#: CL-244's release model (addendum 717/783): `realpath`, so a manager started
#: through the `releases/current` junction launches every loop from the REAL
#: release folder — re-pointing `current` at the next release can never
#: change a running process's paths or let a lazy import load the new code
#: into the old process. In the working tree realpath is the identity.
ROOT = os.path.realpath(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
    # 85.7, primary, ~~grade A~~) measured *"one out of 132 software faults was
    # a Bohrbug, the remainder were Heisenbugs"* — ~~retry cures the great
    # majority~~. Gray's own discriminator is also why the cross-asset loop
    # DECLARES its input rather than only being restarted: a fault that
    # survives retry is solid, and restart will not cure it.
    # (Dated correction, 2026-12-03, F211 / CL-780, session A6, from
    # research/R-CL780-regime-stall-ungraded.md section 9: by addendum 411's
    # scale Gray is grade B, not A — Tandem sold the process-pair (NonStop)
    # systems the figure was measured on, and Gray calls it "The one
    # experiment I did", unreplicated. It is contradicted by grade A Chandra
    # & Chen, DSN 2000: "72-87% of the faults are independent of the
    # operating environment and are hence deterministic". So restart is NOT
    # shown to cure most faults. Registration here does not rest on that: it
    # rests on CL-123's measured 36-42 days of silence above, on the P0
    # alarm `daemons_down` reads from this table, and on RESTART_RELEASE
    # bringing in only adopted code.)
    #
    # PROVISIONAL. The CL-123 row says *"whether it belongs under the daemon
    # manager is the runtime owner's"* call. Per CLAUDE.md's governance rule
    # the stated default is implemented, marked provisional and surfaced —
    # not resolved. Neither script takes arguments: each loops on its own.
    # (Dated note, 2026-12-03, F211 / CL-780, session A6: the default is
    # option D1 of R-CL780-1, the step-3 recommendation of the note above
    # (D2 on-demand breaks on CL-123's measured silence; D3 cron re-opens
    # R-F72-1, addendum 752). Kept PROVISIONAL under Hussain's standing rule
    # of ledger 0766b79b; his confirm or reversal is asked through
    # amos-assistant. Nothing here changes behaviour.)
    # (Dated note, 2026-12-04, F211 / CL-780, session A6: RULED. Hussain
    # ruled R-CL780-1 (d) D1, verbatim "yes.", ledger addendum 1609 item 2
    # (b08508b1). D1 stands; the PROVISIONAL above is lifted, D2 and D3 are
    # not taken. Comment only, nothing here changes behaviour.)
    "regime": (["scripts/regime_loop.py"],
               "data/loop_state/regime_run.log"),
    "cross_asset": (["scripts/cross_asset_loop.py"],
                    "data/loop_state/cross_asset_run.log"),
    # F153 / CL-629 (2026-11-11): the LIVE BAR LOOP, in SHADOW. R-CL629-1
    # (addendum 1129) rules that a live decision reads its executing broker's
    # own bars, due at bar close plus that feed's MEASURED publication lag, and
    # R-CL521-1 (i) (addendum 1063) that the live path is one scheduler in one
    # process, registered here. It reads Kraken's and IBKR's bars for every
    # SUB-DAY holder, decides with the registered family rule and records each
    # tick under data/loop_state/. Registered WITHOUT --live, so its order
    # module (CL-521's IOC, ruled under addendum 1065) records every intent
    # HELD and sends nothing; sending is the operator's act (addendum 1155).
    # With no sub-day holder it writes an hourly heartbeat, so a silent store
    # is a dead loop.
    "bar_loop": (["scripts/loop_bars.py", "--continuous"],
                 "data/loop_state/bar_loop_run.log"),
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
    # F10 / CL-442 (2026-10-28): the traded majors' own book read. CL-439
    # (RULED, ledger addendum 970) charges ETH-USD and SOL-USD their own touch
    # only once a read on a LATER day agrees with the last, so one read a day
    # is the cadence the rule consumes (86400 s, a day being the finest unit
    # the store's `run_on` carries). Read-only: Kraken's public book and the
    # read-only TradeVolume fee tier; a cycle that cannot reach either is a
    # log line, never a retry storm.
    # F10 / CL-845 (2026-11-18): `--majors-only` is dropped. With it, every
    # minor stayed on its 2026-10-01/03 read, so no fee or book change ever
    # reached a minor's charge. The cycle reads the majors FIRST, then every
    # crypto target: ~115 pairs x 3 Depth reads at 1.2 s (~7 min), inside
    # Kraken's 1/s public guidance, and still ONE private TradeVolume call.
    # The name `major_cost` is kept (the ghost pattern and health rules key on it).
    "major_cost": (["scripts/measure_per_instrument_cost.py", "--on", LAUNCH_DATE,
                    "--continuous", "--interval-seconds", "86400"],
                   "data/health/major_cost_run.log"),
    # CL-244 / addendum 717 ruling 4 (2026-10-17): the weekly GBP 10 probe.
    # Every cycle runs the ratified probe sequence's preflight and a
    # validate-only order and records a row with the release id; a LIVE round
    # trip goes out ONLY when `data/governance/probe_authorisation.json` is
    # armed by a person on Hussain's word (a venue order is a HALT class; no
    # session writes that file on its own). 604800 s is the ruled cadence.
    "probe_weekly": (["scripts/weekly_probe.py", "--on", LAUNCH_DATE,
                      "--continuous", "--interval-seconds", "604800"],
                     "data/tester/probe_weekly_run.log"),
    # F150 / CL-621 (2026-11-10): the shared-file watcher. A copy of the
    # ledger and every vault register on each change, and a loss event when
    # one empties or loses lines (paged P1 by `alerts/rules.py`
    # `shared_file_loss`). Registered here because registration IS the alarm:
    # if it stops, `daemons_down` pages P0. Takes no date: it reads its clock
    # once per poll at the edge. 1 s is `shared_watch.POLL_S` (its R1 note).
    "shared_watch": (["scripts/loop_shared_watch.py", "--continuous",
                      "--interval-seconds", "1"],
                     "data/governance/shared_watch/run.log"),
    # F08 / CL-1555 (2026-12-23, session A9): the phase ledger's job (R-CL77-2 W1b,
    # PROVISIONAL; research/R-CL1555-phase-ledger-scheduled.md). The creation sweep
    # indexes every registered look and snapshots each capped stream; this job
    # continues the snapshots and, the first cycle after a phase ends, writes
    # the phase-end BHY record. RECORD-ONLY: no spawn or promotion reads it.
    # The PHASE is `prospecting/phase_calendar` (calendar quarter today), NOT
    # set here and PROVISIONAL: Hussain on R-CL77-2, "three months is too much
    # time", period not yet given. This loop runs whatever phase that sets.
    # 86400 s is W1b's asked "nightly"; a missed day is closed by the next cycle
    # (open_phases). A second job beside this one is refused, never run (the
    # close is append-only). Registered per R-CL780-1 D1 (addendum 1609 item 2):
    # registration IS the alarm (daemons_down), not a scheduled task.
    "phase_ledger": (["scripts/run_phase_ledger.py", "--run-on", LAUNCH_DATE,
                      "--continuous", "--interval-seconds", "86400"],
                     "data/loop_state/phase_ledger_run.log"),
    # F01 / CL-1294 (2026-12-24, session A12): the nightly replay of judged rows
    # (research/R-CL1294-testing-components-unreached.md s12, PROVISIONAL, no
    # ruling: recorded only). Each cycle replays `replay_record.NIGHTLY_ROWS`
    # manifest rows not yet replayed on today's release, through
    # replay_judged_row's three fenced arms, and records the ladder's cause and
    # the verdict agreement. RECORD-ONLY: no door, promotion or verdict reads it.
    # 86400 s is the note's "nightly"; a second job is refused (pair_lock).
    # Registered per R-CL780-1 D1: registration IS the alarm (daemons_down).
    "replay_nightly": (["scripts/replay_nightly.py", "--run-on", LAUNCH_DATE,
                        "--continuous", "--interval-seconds", "86400"],
                       "data/loop_state/replay_nightly_run.log"),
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


#: F22 / CL-1336: a fingerprint taken over a watch set the import resolver
#: could NOT derive carries this mark, so no reader can take it for the
#: loop's identity. Before it, a failed derivation fell back to the five-file
#: floor in silence and the bare hash differed from the full one: a false
#: REFUSE_TAMPERED on 2026-11-11 (cost_sensitivity, r20261028-c10a975), and
#: while it lasts an edit outside the floor changes nothing.
PARTIAL_MARK = "partial:"

#: (name, root) -> why the import resolver failed on the last watch read, so
#: the decision a partial fingerprint takes can say why. Cleared on success.
_WATCH_FAILURE: dict = {}


def fingerprint_is_partial(fp) -> bool:
    """True for a fingerprint over an underived watch set (CL-1336)."""
    return isinstance(fp, str) and fp.startswith(PARTIAL_MARK)


def watch_failure(name: str, root: str = None):
    """Why the resolver failed on the last watch read of `name` under
    `root` (ROOT by default), or None when it derived the set."""
    return _WATCH_FAILURE.get((name, os.path.normcase(root or ROOT)))


def _watched(name: str, root: str = None) -> list:
    """The loop's own script, the hand-listed shared floor, AND every
    first-party file the script reaches by import or subprocess - DERIVED,
    never hand-maintained (item 6, addendum 305). Measured before the
    change: 28 of 174 commits in 30 days changed code the tester ran and
    the hand list restarted it for none of them. The hand list stays as an
    explicit floor so nothing it watched is ever lost by derivation.

    F22 / CL-1336: a resolver failure still never breaks a restart (the
    floor is returned), but it is no longer silent: its reason is kept in
    `_WATCH_FAILURE`, and `_source_fingerprint` marks the hash PARTIAL.
    `root` (ROOT by default) is the tree whose files are read (CL-1297)."""
    root = ROOT if root is None else root
    argv, _log = LOOPS[name]
    watched = [argv[0]] + list(_SHARED_WATCH)
    key = (name, os.path.normcase(root))
    try:
        from adaptive_apex.governance.import_closure import closure_relpaths
        derived = closure_relpaths([argv[0]], root)
        _WATCH_FAILURE.pop(key, None)
    except Exception as exc:     # never let the watch break a restart
        derived = []
        _WATCH_FAILURE[key] = f"{type(exc).__name__}: {exc}"[:400]
    seen = set()
    out = []
    for rel in watched + derived:
        if rel not in seen:
            seen.add(rel)
            out.append(rel)
    return out


def _source_fingerprint(name: str, root: str = None) -> str:
    """A hash over the loop's own script + the shared hot code. Catches
    BOTH committed changes and uncommitted on-disk edits — so `ensure`
    restarts a loop within one cycle of ANY change to code it runs. A
    missing watched file hashes as its absence (also a change worth a
    restart). Deterministic; no clock.

    F22 / CL-1336: when the resolver could not derive the watch set the
    hash is returned as `PARTIAL_MARK` + hex: an incomplete identity, which
    `release_action` and `ensure` refuse to read as a change of code.
    CL-1297: `root` reads another tree (a loop's own release folder) with
    this same implementation; ROOT by default."""
    import hashlib
    rels = _watched(name) if root is None else _watched(name, root)
    base = ROOT if root is None else root
    h = hashlib.sha256()
    for rel in rels:
        p = os.path.join(base, rel)
        h.update(rel.encode())
        try:
            with open(p, "rb") as fh:
                h.update(fh.read())
        except OSError:
            h.update(b"\x00MISSING")
    hx = h.hexdigest()[:16]
    return PARTIAL_MARK + hx if watch_failure(name, base) else hx


def _identity() -> dict:
    """CL-244 (addendum 717): what code this manager IS — a release's stamp
    (`RELEASE.json`: release id and the commit it was exported from, no git
    run) or the working tree's HEAD. `adaptive_apex/governance/live_root.py`."""
    try:
        from adaptive_apex.governance import live_root as _LR
        return _LR.code_identity(ROOT)
    except Exception:
        return {"kind": "tree", "release_id": None, "commit": None, "root": ROOT}


def _release_id():
    return _identity().get("release_id")


def _head_commit() -> str:
    """The commit the code at ROOT came from: HEAD in a tree, the stamp's
    commit in a release; "unknown" where neither can be read."""
    try:
        return _identity().get("commit") or "unknown"
    except Exception:
        return "unknown"


def _current_release():
    """The release the LIVE tree names CURRENT (real path), or None before the
    first adoption — the loops then run from the tree, as they always did."""
    try:
        from adaptive_apex.governance import live_root as _LR
        cur = _LR.current_release(_LR.live_root(ROOT))
        return os.path.realpath(str(cur)) if cur else None
    except Exception:
        return None


def _launch(shared: str = None):
    """F112 / CL-385 (R-CL385-1 part B): the interpreter the loops are
    launched on. Inside a release whose stamp names a release environment,
    that environment's interpreter, or a refusal when it is absent: never
    the shared interpreter in its place. A stamp naming none, and the
    working tree, launch on `PY` as before.
    `adaptive_apex/governance/release_env.py` `launch_python`."""
    if not _release_id():
        return None
    from adaptive_apex.governance import release_env as _RE
    return _RE.launch_python(ROOT, shared or PY)


def _launch_python():
    ln = _launch()
    return PY if ln is None else ln.python


def _launch_refusal() -> str:
    ln = _launch()
    return "" if ln is None else ln.reason


def _stand_down(action: str):
    """CL-244 (addendum 717, ruling 1): once the live tree names a CURRENT
    release, only the manager INSIDE that release may start, restart or
    ensure the loops. Every other root — the working tree above all — STANDS
    DOWN, so a session's `ensure` from the tree can never put the loops back
    onto the tree (pre-mortem item 3 of research note R-CL244 §4). None when
    this root may act, else the refusal line. `status` and `stop` are never
    refused: reading is harmless and a person must always be able to stop."""
    cur = _current_release()
    if cur is None or os.path.normcase(cur) == os.path.normcase(ROOT):
        return None
    return (f"{action}: STAND DOWN — this root is not the current release.\n"
            f"  this root:       {ROOT}\n  current release: {cur}\n"
            f"  run that release's scripts/daemon_manager.py, or change the release "
            f"with tools/release.py (adopt / rollback)")


def _pid_path(name: str) -> str:
    return os.path.join(PID_DIR, f"{name}.pid.json")


def _read_pid(name: str):
    try:
        with open(_pid_path(name), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


#: F129 / CL-540: "the read failed", which is not "the process is gone". Before this,
#: a 10 s PowerShell timeout returned None and read as a dead loop: a healthy process
#: then fell out of the managed set and could be killed as a ghost and paged as down.
UNREAD = object()


def _proc_create_time(pid: int):
    """Process create-time (epoch) for PID, None if it is not running, UNREAD if
    the read itself failed. Used to defeat PID reuse: a recycled PID has a newer
    create-time than the record. psutil first (no child process, no timeout, and
    the UTC clock); else Windows via CIM; POSIX via /proc."""
    try:
        import psutil
    except Exception:
        psutil = None
    if psutil is not None:
        try:
            return psutil.Process(int(pid)).create_time()
        except psutil.NoSuchProcess:
            return None
        except Exception:
            return UNREAD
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
            return UNREAD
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
    if ct is UNREAD:                         # never restart or kill on a failed read
        return True
    rec_ct = rec.get("create_time")
    if rec_ct is None:
        return True                          # legacy record: existence only
    return abs(ct - rec_ct) <= 2             # same process (2s tolerance)


def _kill(pid: int) -> dict:
    """Ask the OS to end `pid` (its tree on Windows). Returns what the OS SAID,
    for the record: F346 / CL-1462, the return code used to be discarded, and a
    kill row read "killed" whatever taskkill did. What the OS said is not proof
    the process went; `_gone_after_kill` reads that back."""
    if os.name == "nt":
        try:
            r = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                               capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
        except OSError as exc:
            return {"rc": None, "said": f"taskkill not run: {type(exc).__name__}: {exc}"}
        return {"rc": r.returncode,
                "said": " ".join(((r.stdout or "") + " " + (r.stderr or "")).split())[:300]}
    try:
        os.kill(pid, 9)
        return {"rc": 0, "said": "SIGKILL sent"}
    except OSError as exc:
        return {"rc": None, "said": f"{type(exc).__name__}: {exc}"}


#: The wait `clear_unmanaged` and `restart` already gave the OS to reap a
#: killed tree (1.5 s, in this file since before F69). F346 / CL-1462 reads the
#: kill back inside that same wait rather than adding a number: a process still
#: there after it is recorded "kill_unconfirmed", never "killed".
REAP_WAIT_S = 1.5


def _gone_after_kill(pr):
    """(gone, why): has the process listed as `pr` ended? Read back after the
    kill, through the same reader that listed it. An unreadable answer is NOT
    gone: the record then says the kill is unconfirmed."""
    if getattr(pr, "source", "psutil") == "cim":
        time.sleep(REAP_WAIT_S)
        now = _cim_python_read()
        if now is None:
            return False, "read-back unread: the CIM process list could not be read"
        return (not any(p.pid == pr.pid for p in now),
                "read-back: gone from the CIM process list" if not any(p.pid == pr.pid for p in now)
                else "read-back: still in the CIM process list after the reap wait")
    try:
        import psutil
        p = psutil.Process(int(pr.pid))
        if pr.create_time is not None and abs(p.create_time() - pr.create_time) > 1e-3:
            return True, "read-back: gone (the pid now names a newer process)"
        p.wait(timeout=REAP_WAIT_S)
        return True, "read-back: exited"
    except psutil.NoSuchProcess:
        return True, "read-back: gone"
    except psutil.TimeoutExpired:
        return False, "read-back: still running after the reap wait"
    except Exception as exc:
        return False, f"read-back unread: {type(exc).__name__}: {exc}"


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


RESTART_RELEASE, REFUSE_TAMPERED, KEEP = "RESTART_RELEASE", "REFUSE_TAMPERED", "KEEP"
#: F22 / CL-1336: the running loop's identity cannot be compared because one
#: side's fingerprint is PARTIAL (the resolver failed). The process is kept,
#: the reason recorded; it is neither a tamper nor a change of code.
IDENTITY_INCOMPLETE = "IDENTITY_INCOMPLETE"


def release_action(mine: str, running_release, fp_running, fp_disk) -> str:
    """CL-244 release mode (addendum 717, ruling 1) — the ONE rule, pure so
    the gate can plant against it: a running loop is REPLACED when it runs
    OTHER code than this release (the working tree before cutover, the
    previous release after an adopt or a rollback); the same release id with
    a different fingerprint is the frozen folder edited on disk — REFUSED,
    never run, the running process kept; otherwise KEEP.

    F22 / CL-1336: within one release, a PARTIAL fingerprint on either side
    is IDENTITY_INCOMPLETE, never REFUSE_TAMPERED: a hash over five files
    differs from one over the closure although no file changed (the false
    refusal of 2026-11-11), and it cannot show a change that did happen."""
    if running_release != mine:
        return RESTART_RELEASE
    if fingerprint_is_partial(fp_running) or fingerprint_is_partial(fp_disk):
        return IDENTITY_INCOMPLETE
    if fp_running != fp_disk:
        return REFUSE_TAMPERED
    return KEEP


def _identity_incomplete_note(name: str, rec: dict, fp_disk: str) -> str:
    """The reason an IDENTITY_INCOMPLETE decision records (CL-1336): which
    side is partial, and the resolver's own error where this process read it."""
    sides = []
    if fingerprint_is_partial((rec or {}).get("source_fp")):
        sides.append("the running process was started on a partial fingerprint"
                     + (f" ({rec['watch_failure']})" if rec.get("watch_failure") else ""))
    if fingerprint_is_partial(fp_disk):
        sides.append("the code on disk reads a partial fingerprint"
                     + (f" ({watch_failure(name)})" if watch_failure(name) else ""))
    return ("identity INCOMPLETE, the import resolver could not derive the watch set: "
            + "; ".join(sides or ["a partial fingerprint"])
            + "; the running process is kept, neither restarted nor refused as tampered")


def _record_release_decision(name: str, action: str, rec: dict, fp_disk: str, note: str) -> None:
    """One row in the deploy decisions record for a release-mode decision,
    through the gate's own recorder (one row per changed decision)."""
    try:
        from adaptive_apex.governance import deploy_gate as _DG
        d = _DG.Decision(action, name, note=note)
        _record_decision(d, rec.get("source_fp"), fp_disk,
                         {"release": _release_id(), "root": ROOT,
                          "was_release": rec.get("release"), "was_root": rec.get("root")})
    except Exception as exc:                       # pragma: no cover
        print(f"  (release decision not recorded: {type(exc).__name__}: {exc})")


def _record_decision(d, fp_running, fp_disk, extra=None) -> None:
    try:
        from adaptive_apex.governance import deploy_gate as _DG
        _DG.record(ROOT, d, head=_head_commit(), fp_running=fp_running,
                   fp_disk=fp_disk, extra=extra)
    except Exception as exc:                       # pragma: no cover
        print(f"  (deploy decision not recorded: {type(exc).__name__}: {exc})")


def _record_launch_refusal(name: str, reason: str) -> None:
    """F120 / CL-1263 (R-CL1263-1, PROVISIONAL): a refused launch is a row in
    the deploy decisions record, LAUNCH_REFUSED with its reason, deduplicated
    like a deferral (one row while it holds). Before this it was printed to
    the scheduled task's console, which nobody keeps, and the down page could
    not say why. A record that fails is printed, never raised."""
    try:
        from adaptive_apex.governance import deploy_gate as _DG
        d = _DG.Decision(_DG.LAUNCH_REFUSED, name, note=reason)
        _record_decision(d, None, _source_fingerprint(name),
                         {"release": _release_id(), "root": ROOT})
    except Exception as exc:                       # pragma: no cover - fail-open
        print(f"  (launch refusal not recorded: {type(exc).__name__}: {exc})")


def start(name: str, quiet: bool = False) -> str:
    if name not in LOOPS:
        return f"{name}: unknown loop"
    rec = _read_pid(name)
    if rec and _alive(rec):
        return f"{name}: already running (pid {rec['pid']}) — skipped"
    down = _stand_down("start")
    if down:
        return f"{name}: {down}"
    refused = _store_guard(name, "start")
    if refused:
        return refused
    argv, log = LOOPS[name]
    import datetime as _dt
    argv = launch_argv(argv, _dt.date.today().isoformat())
    os.makedirs(PID_DIR, exist_ok=True)
    logpath = os.path.join(ROOT, log)
    os.makedirs(os.path.dirname(logpath), exist_ok=True)
    release = _release_id()
    py = _launch_python()
    if py is None:
        reason = _launch_refusal()
        _record_launch_refusal(name, reason)
        return f"{name}: REFUSED — {reason}"
    env = dict(os.environ)
    if release:
        # a release is FROZEN: the interpreter must not write `__pycache__`
        # into it (the manifest `tools/release.py verify` re-hashes has no
        # room for files the commit does not hold)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
    # the child owns the log handle; we close our copy immediately.
    fh = open(logpath, "a", encoding="utf-8")
    try:
        proc = subprocess.Popen(
            [py] + [os.path.join(ROOT, argv[0])] + argv[1:],
            cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, env=env,
            creationflags=(subprocess.CREATE_NO_WINDOW
                           if os.name == "nt" else 0))
    finally:
        fh.close()
    ct = _proc_create_time(proc.pid)
    ct = None if ct is UNREAD else ct        # a legacy-shaped record: existence only
    record = {"pid": proc.pid, "script": argv[0], "log": log,
              "started_at": int(time.time()), "create_time": ct,
              "git_commit": _head_commit(),
              "source_fp": _source_fingerprint(name),
              # CL-244 (addendum 717): the release this process runs, and the
              # root it was launched from — None / the tree before cutover
              "release": release, "root": ROOT}
    if fingerprint_is_partial(record["source_fp"]):
        # CL-1336: the start record says WHY its identity is incomplete
        record["watch_failure"] = watch_failure(name) or "the import resolver failed"
    try:
        from adaptive_apex.governance import deploy_gate as _DG
        if release:
            # a release carries no git and needs no patch: the code that ran
            # IS the stamp's commit, proven at export (`release.tree_check`)
            sd = _DG.Decision(_DG.START, name, note=f"release {release}")
        else:
            # a start is never refused, but one onto uncommitted code is
            # recorded with the patch that ran, so a crash on it can be read later.
            sd = _DG.start_decision(ROOT, name, _watched(name))
        if sd.uncommitted:
            record["uncommitted"] = sd.uncommitted
            record["launch_patch"] = _DG.save_launch_patch(
                ROOT, name, record["source_fp"], sd.uncommitted)
        _record_decision(sd, None, record["source_fp"],
                         {"pid": proc.pid, "launch_patch": record.get("launch_patch"),
                          "release": release, "root": ROOT})
    except Exception as exc:                       # pragma: no cover - fail-open
        print(f"{name}: start not judged by the deploy gate — {type(exc).__name__}: {exc}")
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(_pid_path(name), json.dumps(record), encoding="utf-8")
    return f"{name}: STARTED pid {proc.pid} on {record['git_commit'][:8]}"


#: F107 / CL-1238, CL-1354: a stop whose kill did not take. The pid record is
#: KEPT (the process it names still runs), nothing is started beside it, and
#: the decision is a row in the deploy decisions record.
STOP_UNCONFIRMED = "STOP_UNCONFIRMED"


def _store() -> str:
    """The real directory this root's `data/` is (a release's junction resolved)."""
    from adaptive_apex.runtime import loop_lock as _LL
    return _LL.store_dir(ROOT)


def _stopped_after_kill(name: str, rec: dict):
    """(stopped, why) after `_kill(rec['pid'])`: the recorded process is gone
    AND no process holds the loop's lock under the recorded pid's tree, read
    back inside the reap wait the manager already gave (REAP_WAIT_S). A read
    that failed is NOT stopped (`_alive` reads UNREAD as alive)."""
    from adaptive_apex.runtime import loop_lock as _LL
    deadline = time.monotonic() + REAP_WAIT_S
    while True:
        alive = _alive(rec)
        state, holder = (None, None)
        if not alive:
            try:
                state, holder = _LL.probe(name, _store())
            except Exception:
                state, holder = _LL.UNREAD, None
            hpid = (holder or {}).get("pid")
            if state != _LL.HELD or (hpid and _proc_create_time(hpid) is None):
                return True, "read-back: the recorded process is gone and the loop's lock is not held"
        if time.monotonic() >= deadline:
            if alive:
                return False, "read-back: the recorded process is still running after the reap wait"
            return False, (f"read-back: the recorded process is gone but pid {(holder or {}).get('pid')} "
                           f"(release {(holder or {}).get('release')}) still holds the loop's lock")
        time.sleep(0.1)


def _record_stop_unconfirmed(name: str, rec: dict, said: dict, back: str) -> None:
    try:
        from adaptive_apex.governance import deploy_gate as _DG
        d = _DG.Decision(STOP_UNCONFIRMED, name,
                         note=f"kill rc {said.get('rc')} ({said.get('said')}); {back}; "
                              f"pid {rec.get('pid')} of {rec.get('release') or 'the working tree'} kept")
        _record_decision(d, rec.get("source_fp"), None,
                         {"release": _release_id(), "root": ROOT, "pid": rec.get("pid"),
                          "was_release": rec.get("release"), "was_root": rec.get("root")})
    except Exception as exc:                       # pragma: no cover
        print(f"  (stop decision not recorded: {type(exc).__name__}: {exc})")


def _stop(name: str):
    """(stopped, line). F107 / CL-1238: before this, `stop` removed the pid file
    and said 'stopped' whatever the kill did, so a process the OS did not end
    ran on unrecorded beside its replacement (2026-11-19, three loops)."""
    rec = _read_pid(name)
    if not rec:
        return True, f"{name}: no pid file — nothing to stop"
    if _alive(rec):
        said = _kill(rec["pid"]) or {"rc": None, "said": "the kill returned nothing"}
        ok, back = _stopped_after_kill(name, rec)
        if not ok:
            _record_stop_unconfirmed(name, rec, said, back)
            return False, (f"{name}: NOT STOPPED (pid {rec.get('pid')}) — kill rc {said.get('rc')}; {back}; "
                           f"the pid record is kept and nothing is started beside it")
    try:
        os.remove(_pid_path(name))
    except OSError:
        pass
    return True, f"{name}: stopped (pid {rec.get('pid')})"


def stop(name: str) -> str:
    return _stop(name)[1]


def restart(name: str) -> str:
    ok, line = _stop(name)
    if not ok:
        return "restart REFUSED -> " + line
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
    return _cim_python_read() or []


def _cim_python_read():
    """`_cim_python`'s read, with a failed read kept apart from an empty one:
    None when CIM could not be read (F346 / CL-1462: a kill's read-back must not
    take "no list" for "the process is gone")."""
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
             "'loop_tester\\.py|loop_background\\.py|loop_fabric\\.py|loop_executor\\.py|cost_sensitivity_weekly\\.py|venue_fee_measure\\.py|loop_alerts\\.py|regime_loop\\.py|cross_asset_loop\\.py|capture_venue_telemetry\\.py|measure_kraken_kappa\\.py|measure_per_instrument_cost\\.py|weekly_probe\\.py|loop_shared_watch\\.py|loop_bars\\.py|run_phase_ledger\\.py|replay_nightly\\.py' } "
             "| ForEach-Object { \"$($_.ProcessId)`t$($_.CommandLine)\" }"],
            capture_output=True, text=True, timeout=15)
    except Exception:
        return None
    if out.returncode != 0:
        return None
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
    siblings = None
    for pr in procs:
        if pr.pid == me:
            continue
        ident = rule(pr.argv, pr.cwd, ROOT, loops)
        if ident.verdict == PI.NOT_LOOP and pr.argv:
            # F107 / CL-1354: a loop of a SUPERSEDED release writes this root's
            # store through its junction, yet its script sits under the other
            # release folder, so the anchored rule calls it NOT_LOOP. Read it
            # against each sibling release whose store is this one's.
            if siblings is None:
                siblings = _sibling_release_roots()
            for other in siblings:
                o = rule(pr.argv, pr.cwd, other, loops)
                if o.verdict == PI.LOOP:
                    ident = PI.Identity(PI.LOOP, o.loop,
                                        f"runs the loop's script under the superseded release root "
                                        f"{other}, whose store is this root's (F107 / CL-1354)")
                    break
        if ident.verdict == PI.LOOP or (ident.verdict == PI.UNRESOLVED and ident.loop):
            out.append((pr, ident))
    return out


def _sibling_release_roots() -> list:
    """F107 / CL-1354: every release folder other than ROOT whose `data/` is
    this root's store. A release that is not current never legitimately runs a
    loop (the manager stands down there), so a loop process under one is a
    survivor. The live working tree is NOT a sibling: a person may run a loop
    script there by hand, and only its lock (`runtime/loop_lock.py`) speaks
    for it. Empty when the releases cannot be read."""
    try:
        from adaptive_apex.governance import live_root as _LR
        from adaptive_apex.runtime import loop_lock as _LL
        rd = str(_LR.releases_dir(_LR.live_root(ROOT)))
        mine = os.path.normcase(_store())
        here = os.path.normcase(ROOT)
        out, seen = [], set()
        for d in sorted(os.listdir(rd)):
            p = os.path.realpath(os.path.join(rd, d))
            k = os.path.normcase(p)
            if k == here or k in seen or not os.path.isfile(os.path.join(p, "RELEASE.json")):
                continue
            seen.add(k)
            if os.path.normcase(_LL.store_dir(p)) == mine:
                out.append(p)
        return out
    except Exception:
        return []


def _managed_pids() -> set:
    managed = set()
    for nm in LOOPS:
        r = _read_pid(nm)
        if r and _alive(r):
            managed.add(r["pid"])
    return managed | _descendants(managed)


def _descendants(pids: set) -> set:
    """F112 / CL-385: every process below a managed pid. A loop launched on a
    release environment's interpreter is TWO processes on Windows: the venv's
    redirector (the recorded pid) and the base interpreter it starts, with
    the same command line, ended with it by a job object (measured,
    research/R-CL385-release-interpreter-isolation.md section 14). Without
    this the child reads as a LOOP no PID file owns, a ghost, and `ensure`
    would kill every loop it had just started."""
    if not pids:
        return set()
    try:
        import psutil
    except ImportError:
        return _descendants_cim(pids)
    out = set()
    for pid in pids:
        try:
            out |= {c.pid for c in psutil.Process(pid).children(recursive=True)}
        except Exception as exc:
            # F346 / CL-1462: a failed read here no longer decides a kill (the
            # sweep reads each candidate's own ancestry, `_ownership`); it is
            # kept so the kill record can say the tree read failed, and why.
            _TREE_READ_FAILURES.append(f"pid {pid}: {type(exc).__name__}: {exc}"[:200])
            continue
    return out


#: F346 / CL-1462: what `_descendants` could not read in this process, for the
#: kill record. On 2026-12-14 the sweep kept no exception, so WHY the read
#: failed is not measured; every row written after a failed read now carries it.
_TREE_READ_FAILURES: list = []


def _parent_map_cim():
    """{child pid: parent pid} read through CIM, or None when the read failed."""
    if os.name != "nt":
        return None
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_Process | ForEach-Object { \"$($_.ProcessId)`t$($_.ParentProcessId)\" }"],
            capture_output=True, text=True, timeout=15)
    except Exception:
        return None
    if out.returncode != 0:
        return None
    parent = {}
    for line in out.stdout.splitlines():
        a, _, b2 = line.partition("\t")
        if a.strip().isdigit() and b2.strip().isdigit():
            parent[int(a)] = int(b2)
    return parent or None


def _descendants_cim(pids: set) -> set:
    """The psutil-less fallback: the parent map read through CIM."""
    parent = _parent_map_cim()
    if parent is None:
        if os.name == "nt":
            _TREE_READ_FAILURES.append("CIM parent map unread")
        return set()
    kids = {}
    for a, b2 in parent.items():
        kids.setdefault(b2, set()).add(a)
    seen, todo = set(), list(pids)
    while todo:
        for k in kids.get(todo.pop(), ()):
            if k not in seen and k not in pids:
                seen.add(k)
                todo.append(k)
    return seen


OWNED, UNOWNED, OWNERSHIP_UNREAD = "owned", "unowned", "ownership unread"
#: The process listed is no longer there to own: nothing to protect, and the
#: re-read before the kill (`same_process`, F69 / CL-211) skips it as gone.
GONE = "gone"
#: F107 / CL-1354: a loop's lock is held by an unrecorded process whose own
#: holder record names a root that is not a superseded release (a person's run
#: under the live tree): shown by `status`, never cleared.
HOLDER_NOT_A_RELEASE = "holder outside a superseded release"


def _pid_records() -> dict:
    """{pid: (loop, create_time)} for every pid file of this root, whatever the
    liveness read says of it: a record is what the manager LAUNCHED."""
    out = {}
    for nm in LOOPS:
        r = _read_pid(nm)
        if r and r.get("pid"):
            out[int(r["pid"])] = (nm, r.get("create_time"))
    return out


def _ownership(pr, records: dict):
    """(OWNED | UNOWNED | OWNERSHIP_UNREAD, why) for a loop process the managed
    set does not hold, read from the process's OWN ancestry.

    F346 / CL-1462: the managed set reaches a launcher's child only through a
    read DOWN the tree from the recorded pid, and when that read failed the
    child was killed as a ghost (14 standing loops on 2026-12-14). This reads UP
    from the candidate instead. A process is OWNED when it, or an ancestor
    that is the same process the record names (create time within `_alive`'s
    2 s), is a pid this root launched. It is UNOWNED only when the whole
    ancestry was read and none is. A read that failed is OWNERSHIP_UNREAD and
    is never a ghost: UNRESOLVED is never a ghost, process_identity's own rule."""
    if pr.pid in records:
        return OWNED, f"the pid record of {records[pr.pid][0]} names this process"
    try:
        import psutil
    except ImportError:
        psutil = None
    if psutil is None:
        parent = _parent_map_cim()
        if parent is None:
            return OWNERSHIP_UNREAD, "ownership unread: the CIM parent map could not be read"
        seen, at = set(), pr.pid
        while at in parent and at not in seen:
            seen.add(at)
            at = parent[at]
            if at in records:
                return OWNED, f"a descendant of {records[at][0]}'s recorded pid {at}"
        return UNOWNED, "no ancestor is a recorded pid (CIM parent map)"
    try:
        p = psutil.Process(int(pr.pid))
        ct = p.create_time()
    except psutil.NoSuchProcess:
        return GONE, "gone at the ownership read; the recheck decides"
    except Exception as exc:
        return OWNERSHIP_UNREAD, f"ownership unread: {type(exc).__name__}: {exc}"[:200]
    if pr.create_time is not None and abs(ct - pr.create_time) > 1e-3:
        return GONE, "gone at the ownership read (the pid names another process); the recheck decides"
    try:
        # psutil 7.2.2 on Windows: parents() -> ppid() reads the same system-wide
        # ppid_map that children() reads, so a failure of the tree read is a
        # failure here too, and ANY exception, NoSuchProcess included, is unread
        for a in p.parents():
            rec = records.get(a.pid)
            if rec is None:
                continue
            rec_ct = rec[1]
            if rec_ct is None or abs(a.create_time() - rec_ct) <= 2:
                return OWNED, f"a descendant of {rec[0]}'s recorded pid {a.pid}"
        return UNOWNED, "no ancestor is a recorded pid"
    except Exception as exc:
        return OWNERSHIP_UNREAD, f"ownership unread: {type(exc).__name__}: {exc}"[:200]


def _sweep() -> list:
    """(Proc, Identity, ownership, why) for each positively identified loop
    process the managed set does not hold."""
    from adaptive_apex.runtime import process_identity as PI
    managed = _managed_pids()
    records = _pid_records()
    out = []
    for pr, i in _candidates():
        if i.verdict != PI.LOOP or pr.pid in managed:
            continue
        own, why = _ownership(pr, records)
        out.append((pr, i, own, why))
    return out


def _lock_survivors() -> list:
    """F107 / CL-1354: (loop, holder record, ownership, why) for each loop
    whose lock (`adaptive_apex/runtime/loop_lock.py`) is HELD by a process the
    manager did not record and no recorded pid owns. The holder names ITSELF
    (pid and create time, written once it holds the lock), so this sees a
    survivor whose command line this process cannot read, which the sweep by
    command line never can. A holder whose create time no longer matches its
    record is a stale record, not a survivor; one whose ancestry or create time
    could not be read is OWNERSHIP_UNREAD (shown, never killed: CL-1462)."""
    from adaptive_apex.runtime import loop_lock as _LL
    from adaptive_apex.runtime import process_identity as PI
    try:
        store = _store()
    except Exception:
        return []
    records = _pid_records()
    out, siblings = [], None
    for nm in LOOPS:
        try:
            state, h = _LL.probe(nm, store)
        except Exception:
            continue
        if state != _LL.HELD or not h or not h.get("pid"):
            continue
        pid = int(h["pid"])
        if pid == os.getpid():
            continue
        ct = _proc_create_time(pid)
        if ct is None:
            continue                         # the record outlived its writer; the lock is another's
        if ct is UNREAD:
            out.append((nm, h, OWNERSHIP_UNREAD, "the holder's create time could not be read"))
            continue
        hct = h.get("create_time")
        if hct is None:
            out.append((nm, h, OWNERSHIP_UNREAD, "the holder record carries no create time: "
                                                 "the pid cannot be told from a reused one"))
            continue
        if abs(ct - hct) > 1e-3:
            continue                         # the pid now names another process: a stale record
        own, why = _ownership(PI.Proc(pid=pid, name="", argv=None, cwd=None, create_time=ct), records)
        if own in (OWNED, GONE):
            continue
        if own == UNOWNED:
            # only a holder that names a SUPERSEDED release root is cleared, the
            # rule `_sibling_release_roots` states; a person's run under the live
            # tree, or anywhere else, holds the lock legitimately and is shown only
            if siblings is None:
                siblings = {os.path.normcase(p) for p in _sibling_release_roots()}
            hroot = os.path.normcase(os.path.realpath(str(h.get("root") or "")))
            if hroot not in siblings:
                own, why = HOLDER_NOT_A_RELEASE, (f"{why}; the holder runs under {h.get('root')}, "
                                                  "not a superseded release: never cleared")
        out.append((nm, h, own, why))
    return out


def _clear_lock_survivors(done: set) -> list:
    """Kill each UNOWNED lock-holder survivor not already handled by the
    command-line sweep, after re-reading the lock, its holder and the create
    time; read back and record every decision, as `clear_unmanaged` does."""
    from adaptive_apex.runtime import loop_lock as _LL
    from adaptive_apex.runtime import process_identity as PI
    cleared = []
    try:
        survivors = _lock_survivors()
    except Exception:
        return []
    for nm, h, own, why in survivors:
        pid = int(h["pid"])
        if pid in done:
            continue
        rec = _read_pid(nm) or {}
        row = {"pid": pid, "loop": nm, "argv": list(h.get("argv") or ()), "cwd": None,
               "identity": "the loop lock's own holder record names this process and the lock is held "
                           "(F107 / CL-1354)",
               "holder": {k: h.get(k) for k in ("pid", "create_time", "release", "root", "script", "started")},
               "pid_record": {"pid": rec.get("pid"), "create_time": rec.get("create_time")},
               "proc_create_time": h.get("create_time"), "ownership": why}
        if own != UNOWNED:
            _record_kill(dict(row, action="skipped", recheck=why))
            continue
        try:
            state2, h2 = _LL.probe(nm, _store())
        except Exception:
            state2, h2 = _LL.UNREAD, None
        ct2 = _proc_create_time(pid)
        if (state2 != _LL.HELD or (h2 or {}).get("pid") != pid or ct2 is None or ct2 is UNREAD
                or abs(ct2 - h["create_time"]) > 1e-3):
            _record_kill(dict(row, action="skipped",
                              recheck="recheck: the lock, its holder or the create time changed"))
            continue
        row["recheck"] = "same holder, same create time, lock still held"
        said = _kill(pid) or {"rc": None, "said": "the kill returned nothing"}
        gone, back = _gone_after_kill(PI.Proc(pid=pid, name="", argv=None, cwd=None,
                                              create_time=h["create_time"]))
        row.update(kill_rc=said.get("rc"), kill_said=said.get("said"), readback=back)
        if gone:
            cleared.append(pid)
            _record_kill(dict(row, action="killed"))
        else:
            _record_kill(dict(row, action="kill_unconfirmed"))
    return cleared


def _ghosts() -> list:
    """(Proc, Identity) for each positively identified loop process that no
    live PID file owns, its ancestry READ and no ancestor a recorded pid
    (F346 / CL-1462). UNRESOLVED processes, and processes whose ownership
    could not be read, are never ghosts."""
    return [(pr, i) for pr, i, own, _why in _sweep() if own == UNOWNED]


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
        from adaptive_apex.governance.locked_append import open_append
        with open_append(os.path.join(PID_DIR, GHOST_RECORD), "a", encoding="utf-8") as f:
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
    del _TREE_READ_FAILURES[:]
    try:
        swept = _sweep()
    except Exception:
        return []
    cleared = []
    for pr, ident, own, own_why in swept:
        rec = _read_pid(ident.loop) or {}
        row = {"pid": pr.pid, "loop": ident.loop, "argv": list(pr.argv or ()),
               "cwd": pr.cwd, "identity": ident.reason,
               # F129 / CL-540: why this process read as unowned, which the record
               # did not keep when the first 38 kills were written
               "pid_record": {"pid": rec.get("pid"), "create_time": rec.get("create_time")},
               "proc_create_time": pr.create_time,
               # F346 / CL-1462: the ownership read that decided, and any failure
               # of the tree read the managed set rests on
               "ownership": own_why}
        if _TREE_READ_FAILURES:
            row["tree_read_failed"] = list(_TREE_READ_FAILURES)
        if rec.get("pid") == pr.pid:
            # the record names this very process, and it runs this loop's script
            # under this root: it is the loop, whatever the create-time read said
            _record_kill(dict(row, action="skipped", recheck="the pid record names this process"))
            continue
        if own not in (UNOWNED, GONE):
            # F346 / CL-1462: owned by ancestry (the tree read missed it), or its
            # ownership could not be read: never killed, and the row says which
            _record_kill(dict(row, action="skipped", recheck=own_why))
            continue
        ok, why = PI.same_process(pr, _recheck(pr))
        row["recheck"] = why
        if not ok:
            _record_kill(dict(row, action="skipped"))
            continue
        said = _kill(pr.pid) or {"rc": None, "said": "the kill returned nothing"}
        gone, back = _gone_after_kill(pr)
        row.update(kill_rc=said.get("rc"), kill_said=said.get("said"), readback=back)
        if gone:
            cleared.append(pr.pid)
            _record_kill(dict(row, action="killed"))
        else:
            # F346 / CL-1462: the OS was asked and the process is still there; the
            # record must not say the estate was cleaned when it was not
            _record_kill(dict(row, action="kill_unconfirmed"))
    # F107 / CL-1354: a survivor whose command line is unreadable is named by
    # the lock it holds; the processes the sweep above already decided are skipped
    cleared += _clear_lock_survivors({pr.pid for pr, _i, _o, _w in swept})
    if cleared:
        time.sleep(REAP_WAIT_S)              # let the OS reap + release
    return sorted(cleared)


def status() -> int:
    head = _head_commit()
    mine = _release_id()
    cur = _current_release()
    if mine:
        print(f"RELEASE: {mine} (commit {head[:8]}) at {ROOT}")
    else:
        print(f"HEAD: {head[:8]}  (working tree {ROOT})")
    if cur:
        print(f"CURRENT RELEASE: {cur}" + ("" if os.path.normcase(cur) == os.path.normcase(ROOT)
                                           else "  <-- this root STANDS DOWN: start/restart/ensure refused here"))
    any_stale = False
    for name in LOOPS:
        rec = _read_pid(name)
        if rec and _alive(rec):
            fp_now = _source_fingerprint(name)
            src_changed = rec.get("source_fp") != fp_now
            if fingerprint_is_partial(fp_now) or fingerprint_is_partial(rec.get("source_fp")):
                # CL-1336: an incomplete identity is said, never read as a change
                any_stale = True
                print(f"  {name:9s} RUNNING  pid {rec['pid']:<7} "
                      f"on {str(rec.get('git_commit'))[:8]}  <-- IDENTITY INCOMPLETE: "
                      f"{_identity_incomplete_note(name, rec, fp_now)}")
                continue
            if mine:
                # CL-244 release mode: stale means "not this release"; a changed
                # fingerprint inside one release means the frozen folder was edited
                other = rec.get("release") != mine
                stale = other or src_changed
                tag = (f"  <-- OTHER CODE ({rec.get('release') or 'working tree'}): `ensure` replaces it"
                       if other else
                       "  <-- RELEASE FILES CHANGED ON DISK: refused, run tools/release.py verify"
                       if src_changed else "")
            else:
                stale = rec.get("git_commit") != head or src_changed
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
                if rec.get("release"):
                    tag = f"  (release {rec['release']})" + tag
            any_stale = any_stale or stale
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
    # F107 / CL-1354: before this, status read the pid records only, so the
    # 2026-11-19 survivors were invisible and '15 loops on the new code' was said
    survivors = []
    try:
        survivors = _lock_survivors()
    except Exception as exc:
        print(f"  (loop locks not read: {type(exc).__name__}: {exc})")
    for loop, h, own, why in survivors:
        print(f"  SURVIVOR {loop}: pid {h.get('pid')} holds the loop's lock "
              f"(release {h.get('release') or 'working tree'}, root {h.get('root')}, "
              f"started {h.get('started')}) and is NOT the recorded process -- {own}: {why}"
              + (" -- `ensure` clears it" if own == UNOWNED else " -- never cleared; read it by hand"))
    return 1 if (any_stale or strays or survivors) else 0


def ensure() -> int:
    """Idempotent: start any loop not running, AND restart any running
    loop whose source changed since it launched — so a code change is
    picked up within one cycle of the 5-min scheduled `ensure`, with no
    long-running watcher daemon to itself go stale. Clears ghosts first so
    a stray holding a log handle can never block a fresh start."""
    down = _stand_down("ensure")
    if down:
        # CL-244: nothing is cleared, started or stopped from a root that is
        # not the current release — not even a ghost, whose identity is read
        # against THIS root's loop files and would be the release's processes.
        print(down)
        return 0
    cleared = clear_unmanaged()
    if cleared:
        print(f"cleared unmanaged ghosts: {cleared}")
    mine = _release_id()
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
            if mine:
                act = release_action(mine, rec.get("release"), rec.get("source_fp"), fp_disk)
                if act == RESTART_RELEASE:
                    _record_release_decision(n, act, rec, fp_disk,
                                             f"running {rec.get('release') or 'the working tree'}; "
                                             f"replacing with release {mine}")
                    print(f"{n}: running {rec.get('release') or 'the working tree'} — replacing with {mine}")
                    print("  " + restart(n))
                elif act == REFUSE_TAMPERED:
                    _record_release_decision(n, act, rec, fp_disk,
                                             f"release {mine}'s files changed on disk; the running "
                                             f"process is kept — run tools/release.py verify")
                    print(f"{n}: release {mine}'s files CHANGED ON DISK — refused; the running process is kept")
                elif act == IDENTITY_INCOMPLETE:
                    why = _identity_incomplete_note(n, rec, fp_disk)
                    _record_release_decision(n, act, rec, fp_disk, why)
                    print(f"{n}: {why}")
                else:
                    print(f"{n}: running release {mine}, unchanged — skipped")
                continue
            if fingerprint_is_partial(fp_disk):
                # F22 / CL-1336: the watch set on disk could not be derived, so
                # neither "unchanged" nor "changed" can be said, and the deploy
                # gate's uncommitted check would read the same five files. The
                # running process keeps the code it loaded; the reason is a row.
                why = _identity_incomplete_note(n, rec, fp_disk)
                try:
                    from adaptive_apex.governance import deploy_gate as _DG
                    _record_decision(_DG.Decision(IDENTITY_INCOMPLETE, n, note=why),
                                     rec.get("source_fp"), fp_disk)
                except Exception as exc:           # pragma: no cover - fail-open
                    print(f"  (decision not recorded: {type(exc).__name__}: {exc})")
                print(f"{n}: {why}")
                continue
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
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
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
            down = _stand_down(cmd)
            if down:
                print(down)
                return 1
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
