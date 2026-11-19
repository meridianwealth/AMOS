"""The ops executor — MX-04, charter build order C1 (2026-09-19).

THE GAP, NAMED (R3): the run room staged an envelope and, on the second
click, said "executor unbuilt" and reset to idle. No envelope reached the
inputs ledger; nothing read the ledger for `object:"command"`; no run
store existed; no `runs` key was emitted; E1's sound intent — a command
reaches VERIFIED and files a receipt — was registered BLOCKED on exactly
this. What the estate did in the gap's absence: the six operational runs
were done by hand in PowerShell (the charter's own words for MX-04:
"replaces manual PowerShell runs") — no envelope, no signature, no nonce,
no expiry, no run record, no receipt. Research: charter
research/R-C1-executor.md.

WHAT THIS DOES BEYOND WHAT ANY CHECK REQUIRES:
  * an envelope past its validity fails closed whether or not anyone is
    watching; a nonce seen before is refused; a [SIM] envelope never runs;
  * VERIFIED is minted only when the runner's own artefact is witnessed
    (exists, written after the run started) AND a `kind:"run"` receipt is
    on the MX-07 chain — exit 0 with no artefact is EXECUTED, labelled
    unverified, and stays so;
  * an executor that dies mid-run leaves a run in EXECUTING; on restart it
    is closed FAILED with "outcome unknown" — never left looking alive;
  * the run store is append-only EVENT rows (one per state), so the whole
    walk is on the record, not the latest word;
  * the payload never names a script: "content is not command" (hard gate
    2) — the runner table below is the only map from a command to argv.

STATES are the design's own lifecycle (#apex-spec.command_schema):
requested and authorised belong to the page and the bridge; queued,
executing, executed, verified, failed, expired are this module's — server
owned, rendered by the page, never asserted by it. A refusal is a `failed`
row whose detail begins "REFUSED — <reason>" (the enum is the allowed set;
E5's lesson: a word outside it would be absorbed or hidden).

DETERMINISM: `now` (epoch seconds) is threaded in by the loop, read once at
its edge; `clock` is threaded for duration RECORDING only — no decision
reads it. No credential is ever written: a child's stderr tail is redacted
of token-like query parameters before it reaches the store.
"""

from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Callable, Optional

from adaptive_apex.reporting import receipts
# F52 / CL-153: a replace that survives a concurrent reader, and the record
# kept OUTSIDE git (the write-ahead nonce journal, the fault log).
from adaptive_apex.runtime import durable_replace as dr
from adaptive_apex.runtime import executor_record as xr
# The READ side lives under reporting/ (an observer prefix to the loop-stage
# derivation) so the emitter never imports THIS module — its runner table
# names scripts, which the closure walker follows as subprocess reach.
from adaptive_apex.reporting.runs_projection import (      # noqa: F401
    HEARTBEAT_BASENAME, HEARTBEAT_STALE_MULT, LIFECYCLE, MAP_BASENAME,
    POLL_INTERVAL_S, RUNS_BASENAME, RUNS_DIRNAME, TERMINAL, fold,
    heartbeat_path, map_path, project, read_heartbeat, read_map, read_rows,
    runs_dir, runs_path)
from adaptive_apex.governance.locked_append import open_append

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

#: A priori, UNRULED (R-C1 §rulings): the validity the page stamps on an
#: envelope (the page's own "validity 24h").
VALIDITY_S = 24 * 3600

_TOKEN_RE = re.compile(r"(?i)((?:api_?token|api_?key|token|key|secret|password)"
                       r"\s*[=:]\s*)([^&\s'\"]+)")


@dataclass(frozen=True)
class Runner:
    """One row of the command map. `argv` is a LIST of arguments after the
    interpreter — never a shell string. `artefact` is what VERIFIED
    witnesses: a path relative to the repo, `<charter>/...` for the
    charter's state, `<today>` substituted; a glob is allowed (newest
    match). `argv is None` means the command is REFUSED with `reason`."""
    cmd: str
    topic: str
    title: str
    argv: Optional[tuple]
    artefact: Optional[str]
    timeout_s: int
    note: str
    reason: Optional[str] = None
    module: bool = False        # argv is a `-m module` invocation
    #: C2 (2026-09-19): BOUNDED envelope arguments. {name: fullmatch regex}.
    #: A runner with rules substitutes `<arg:name>` in argv and artefact
    #: from the envelope's `args`; a missing, undeclared or non-matching
    #: value is REFUSED before anything runs. argv stays a list, so a
    #: value is one argument — never a shell string.
    arg_rules: Optional[dict] = None


#: THE map. One place; a reader sees exactly what each command runs, what
#: it witnesses, and why. Bases are in research/R-C1-executor.md.
COMMAND_MAP = {
    "CMD-001": Runner(
        "CMD-001", "run.screen", "Run the daily screen",
        ("scripts/run_prospecting.py", "--as-of", "<today>"),
        "data/prospecting/screen_buckets.json", 600,
        "one prospecting measurement-lane tick, cache-only: every universe "
        "node through the screen-on-touch gate; read-only on capital, no "
        "network. The fabric daemon runs the same tick hourly — a manual "
        "tick beside it files its own looks to the fabric ledger."),
    "CMD-002": Runner(
        "CMD-002", "run.datapull", "Pull market data",
        ("scripts/fetch_crypto_universe.py", "--fetched-on", "<today>"),
        "data/crypto_extended/*_usd_eod.provenance.json", 900,
        "§8 Group A daily closes from EODHD (the vendor call happens here "
        "in OneClick; law 7 binds the bridge and the page). Needs "
        "EODHD_API_KEY in .env — absent, the run FAILS with the script's "
        "own words."),
    "CMD-003": Runner(
        "CMD-003", "run.backtest", "Backtest sweep",
        ("scripts/run_specifications.py", "--recorded-on", "<today>"),
        "data/backtests/*/post_test.jsonl", 3600,
        "the Section E specifications, each on its own terms; specs already "
        "recorded are skipped (never --rerun from here), so no counted "
        "trial is consumed twice."),
    "CMD-004": Runner(
        "CMD-004", "run.grade", "Grade matured verdicts",
        ("scripts/run_full_assurance.py", "--run-on", "<today>"),
        "data/health/full_assurance_report.json", 1800,
        "channel scoring on matured verdicts runs ONLY inside the nightly "
        "one-touch (tester_scoring is imported by full_assurance and by "
        "nothing else) — no standalone grader exists; this runs the whole "
        "nightly and says so."),
    "CMD-005": Runner(
        "CMD-005", "run.reconcile", "Reconcile the ledgers",
        None, None, 0,
        "refused, stated",
        reason="no reconciliation runner exists: the per-identity engine "
               "(runtime/reconciler.py, G-11) has no CLI and its venue "
               "legs are unexercised — no live session (Stage 1); the "
               "remediation engine (runtime/reconcile.py) is unwired "
               "(#12/#14)"),
    "CMD-006": Runner(
        "CMD-006", "run.export", "Export the pack",
        ("adaptive_apex.reporting.l_emitter",),
        "<charter>/state/L.json", 120,
        "a fresh emit of the pack the page reads (JSON now; the PDF "
        "investor pack is a disclosed gap). Witnessed by L.json's own "
        "seq advancing under the child.", module=True),
    # C2 (2026-09-19, charter build order; B-029 / B-050): the checks the
    # crew page and the component lab BUTTONED without running anything.
    "CMD-007": Runner(
        "CMD-007", "run.check", "Check a component",
        ("scripts/run_component_check.py", "--component", "<arg:component>",
         "--run-on", "<today>"),
        "data/health/component_checks/c<arg:component>_<today>.json", 300,
        "the health checker's OWN monitors for one spec component (its "
        "question-bank lenses), each result a receipt on the harness "
        "ledger marked as a manual check; the summary file is the "
        "witness. Nothing else runs; nothing is fixed.",
        arg_rules={"component": r"(?:[1-9]|[1-4][0-9]|50)"}),
    "CMD-008": Runner(
        "CMD-008", "run.selftest", "Self-test a module",
        ("scripts/run_module_selftest.py", "--module", "<arg:module>",
         "--run-on", "<today>"),
        "data/runs/selftests/*_<today>.json", 900,
        "pytest over the test files that IMPORT the module (the C9 "
        "test-import index); a module no test imports is reported "
        "untested, never passed. The summary file is the witness.",
        arg_rules={"module": r"[a-z][a-z0-9_]*(?:/[a-z][a-z0-9_]*)*\.py"}),
    # F7 (2026-09-20, charter build order addendum 21; CR-045 proposed): the
    # learner measurement from the run room. The runner (C3) files the four
    # H32 analyzers' receipts marked manual on the harness ledger and writes
    # the summary file the cards fold from at the next emit. No argument:
    # the day is the executor's own <today>.
    "CMD-009": Runner(
        "CMD-009", "run.learners", "Measure one learner, or all",
        ("scripts/run_learner_measurement.py", "--run-on", "<today>",
         "--loop", "<arg:loop>"),
        "data/health/learner_measurements/learners_<today>_<arg:loop>.json", 600,
        "the H32 analyzers for today, for the named loop or `all`; receipts "
        "land on the harness ledger marked manual and the learner cards fold "
        "them at the next emit by ledger order. The summary file is the "
        "witness and it NAMES THE LOOP, so a one-loop run cannot witness as "
        "though every learner had been measured (F19). An on-demand "
        "measurement is usually about the loop whose behaviour just changed; "
        "re-running all four re-files the others' answers and supersedes them "
        "by ledger order for no reason.",
        arg_rules={"loop": r"creation|fabric|tester|allocator|all"}),
}


# ----------------------------------------------------------------- paths
def inputs_ledger_path(charter_root: str) -> str:
    return os.path.join(charter_root, "state", "inputs.jsonl")


# ----------------------------------------------------------------- store
def append_row(path: str, row: dict) -> dict:
    """Append one EVENT row. `seq` is the store's own row count — the
    fold orders by it, never by a clock."""
    rows, _ = read_rows(path)
    from adaptive_apex.governance.live_root import stamp_row
    row = stamp_row(row)  # CL-244, addendum 717 ruling 1: every record row carries the release id
    row["seq"] = len(rows)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open_append(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
        fh.flush()
        try:
            os.fsync(fh.fileno())
        except OSError:
            pass
    return row


def seen_nonces(rows: list) -> set:
    return {r.get("nonce") for r in rows
            if isinstance(r, dict) and r.get("nonce")}


def write_heartbeat(root: str, *, now: float, pid: int, state: str,
                    run_id: Optional[str], interval_s: int) -> int:
    """Whole-file write through `durable_replace` (F52): a concurrent
    reader costs a retry, not the poll. Returns the retries it took."""
    return dr.write_json(heartbeat_path(root), {
        "pid": pid, "t": _iso(now), "epoch": now, "state": state,
        "run_id": run_id, "interval_s": interval_s})


def write_command_map(root: str, runner_map: Optional[dict] = None) -> int:
    """The declared map, WRITTEN as a store the emitter reads (never
    imported): per command, what would run, what it witnesses, its
    budget, or why it is refused. Atomic; checked at every poll and
    REWRITTEN ONLY WHEN IT CHANGED (F52: the map is fixed per code version,
    so rewriting it every 5 s only doubled the replaces a reader can
    collide with). Returns the retries it took (0 when unchanged)."""
    path = map_path(root)
    rows = map_rows(runner_map)
    try:
        with open(path, encoding="utf-8") as fh:
            if json.load(fh) == rows:
                return 0
    except (OSError, ValueError):
        pass
    return dr.write_json(path, rows, ensure_ascii=False, indent=1)


# -------------------------------------------------------------- envelope
def parse_envelope(inp: dict, now: float):
    """The signed input -> (envelope, None) or (None, refusal reason).
    Every refusal is a sentence a reader can act on."""
    if not isinstance(inp, dict) or inp.get("object") != "command":
        return None, "not a command input"
    if inp.get("sim") is True:
        return None, ("REFUSED — a [SIM] envelope is an unwitnessed "
                      "signature; nothing runs on it")
    raw = inp.get("payload")
    try:
        env = json.loads(raw) if isinstance(raw, str) else None
    except json.JSONDecodeError:
        env = None
    if not isinstance(env, dict):
        return None, "REFUSED — payload is not a JSON envelope"
    cmd = str(env.get("cmd") or "")
    if not cmd:
        return None, "REFUSED — envelope names no cmd"
    nonce = str(env.get("nonce") or "")
    if not nonce:
        return None, "REFUSED — envelope carries no nonce"
    vu = env.get("valid_until")
    exp = _parse_iso(vu)
    if exp is None:
        return None, "REFUSED — envelope carries no parseable valid_until"
    args = env.get("args")
    return {"cmd": cmd, "nonce": nonce, "valid_until": vu, "expires": exp,
            "risk": env.get("risk"), "rev": env.get("rev"),
            "context": env.get("context"), "topic": env.get("topic"),
            "input_id": str(inp.get("id")), "requester": inp.get("requester"),
            "args": args if isinstance(args, dict) else {},
            "sim": bool(inp.get("sim"))}, None


_ARG_TOKEN_RE = re.compile(r"<arg:([a-z_]+)>")


def resolve_args(runner: Runner, args: Optional[dict]) -> tuple:
    """(values, None) or (None, reason). Every declared arg must be present
    and fullmatch its rule; an undeclared arg is refused (nothing rides
    along); a runner with no rules accepts only an empty args dict."""
    args = args or {}
    rules = runner.arg_rules or {}
    extra = sorted(set(args) - set(rules))
    if extra:
        return None, (f"arg {extra[0]!r} is not declared for {runner.cmd} "
                      "(nothing rides along an envelope)")
    out = {}
    for name, rule in rules.items():
        if name not in args:
            return None, f"arg {name!r} missing — {runner.cmd} needs it"
        v = args[name]
        if isinstance(v, bool) or not isinstance(v, (str, int)):
            return None, f"arg {name!r} is not a string or integer"
        v = str(v)
        if re.fullmatch(rule, v) is None:
            return None, (f"arg {name!r} does not match its rule "
                          f"{rule!r} (value {v[:40]!r})")
        out[name] = v
    return out, None


def _sub_args(text: str, args: Optional[dict]) -> str:
    """Substitute `<arg:name>` from VALIDATED values; a token with no value
    is left as is (and the witness will name it, never invent)."""
    args = args or {}
    return _ARG_TOKEN_RE.sub(lambda m: args.get(m.group(1), m.group(0)), text)


def ledger_signature(charter_root: str) -> tuple:
    """(rows, size) of the inputs ledger — what the loop compares between
    polls to notice ANY signed input (a plan, a ruling, a preference), not
    only a command. B-036 (2026-09-19): the design's `receipt.filed` bus
    event, honestly approximated by the 5 s poll — a signed plan reaches
    L within seconds instead of at the next hourly tester pass."""
    path = inputs_ledger_path(charter_root)
    try:
        size = os.path.getsize(path)
    except OSError:
        return (0, 0)
    rows, _ = read_rows(path)
    return (len(rows), size)


def pending_inputs(charter_root: str, run_rows: list) -> tuple:
    """Command inputs on the ledger with no run row yet, oldest first,
    plus the ledger's torn flag."""
    rows, torn = read_rows(inputs_ledger_path(charter_root))
    have = {r.get("input_id") for r in run_rows if isinstance(r, dict)}
    out = [r for r in rows if isinstance(r, dict)
           and r.get("object") == "command" and str(r.get("id")) not in have]
    return out, torn


# --------------------------------------------------------------- witness
def _resolve(pattern: str, root: str, charter_root: str, today: str,
             args: Optional[dict] = None) -> str:
    p = pattern.replace("<charter>", charter_root).replace("<today>", today)
    p = _sub_args(p, args)
    if not os.path.isabs(p):
        p = os.path.join(root, p)
    return p


def witness(artefact: Optional[str], *, root: str, charter_root: str,
            today: str, started_at: float,
            args: Optional[dict] = None) -> tuple:
    """(witnessed: bool, detail: str). The artefact must exist and have
    been written at or after the run's start — a stale file is not a
    witness."""
    if not artefact:
        return False, "no artefact declared for this command"
    artefact = _sub_args(artefact, args)
    target = _resolve(artefact, root, charter_root, today, args)
    cands = glob.glob(target) if any(ch in target for ch in "*?[") \
        else [target]
    newest, newest_m = None, None
    for c in cands:
        try:
            m = os.path.getmtime(c)
        except OSError:
            continue
        if newest_m is None or m > newest_m:
            newest, newest_m = c, m
    if newest is None:
        return False, f"artefact absent: {artefact}"
    # named as DECLARED (the map's own words, `<charter>` kept) — a resolved
    # absolute path is a machine's detail, not the row's (live proof finding)
    name = (os.path.relpath(newest, root).replace(os.sep, "/")
            if newest.startswith(root) else artefact)
    if newest_m + 1.0 < started_at:
        return False, (f"artefact {name} predates the run "
                       f"({_iso(newest_m)} < {_iso(started_at)})")
    return True, f"artefact witnessed: {name} @ {_iso(newest_m)}"


# --------------------------------------------------------------- execute
def _redact(text: str) -> str:
    return _TOKEN_RE.sub(lambda m: m.group(1) + "[redacted]", text or "")


def _child_argv(runner: Runner, today: str,
                values: Optional[dict] = None) -> list:
    args = [_sub_args(a.replace("<today>", today), values)
            for a in runner.argv]
    if runner.module:
        return [sys.executable, "-m"] + args
    return [sys.executable] + args


def run_child(argv: list, *, cwd: str, env: dict, timeout_s: int,
              clock: Callable[[], float],
              on_tick: Optional[Callable[[float], None]] = None,
              tick_s: float = 1.0) -> dict:
    """Run one child with a wall-time budget, calling on_tick(now) about
    once a second so a heartbeat can be kept while a long run proceeds.
    Returns {rc, timed_out, stdout_tail, stderr_tail}."""
    started = clock()
    try:
        proc = subprocess.Popen(argv, cwd=cwd, env=env,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE)
    except OSError as exc:
        return {"rc": None, "timed_out": False, "stdout_tail": "",
                "stderr_tail": _redact(repr(exc)), "spawn_failed": True}
    import threading
    bufs = {"out": b"", "err": b""}

    def _drain(stream, key):
        try:
            bufs[key] = stream.read() or b""
        except Exception:
            pass
    t_out = threading.Thread(target=_drain, args=(proc.stdout, "out"),
                             daemon=True)
    t_err = threading.Thread(target=_drain, args=(proc.stderr, "err"),
                             daemon=True)
    t_out.start()
    t_err.start()
    timed_out = False
    while proc.poll() is None:
        now = clock()
        if on_tick:
            try:
                on_tick(now)
            except Exception:
                pass
        if now - started > timeout_s:
            timed_out = True
            try:
                proc.kill()
            except OSError:
                pass
            break
        time.sleep(min(tick_s, 0.2) if timeout_s < 5 else tick_s)
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass
    t_out.join(timeout=5)
    t_err.join(timeout=5)
    return {"rc": proc.returncode, "timed_out": timed_out,
            "stdout_tail": _redact(bufs["out"].decode("utf-8", "replace")[-600:]),
            "stderr_tail": _redact(bufs["err"].decode("utf-8", "replace")[-600:]),
            "spawn_failed": False}


def _receipt(root: str, *, t: str, event: dict) -> tuple:
    """(receipt_id or None, note). The chain refusing is a stated
    outcome, never a silent one."""
    try:
        row = receipts.append(receipts.chain_path(root), t=t, kind="run",
                              event=event)
        return receipts.receipt_id(row), "receipt filed on the chain"
    except Exception as exc:              # ValueError on a broken chain
        return None, f"receipt refused: {_redact(str(exc))[:200]}"


def execute(root: str, charter_root: str, env: dict, *, now: float,
            clock: Callable[[], float], pid: int,
            runner_map: Optional[dict] = None,
            emit: Optional[Callable[[], None]] = None,
            interval_s: int = POLL_INTERVAL_S,
            child_env: Optional[dict] = None) -> dict:
    """Walk ONE parsed envelope from queued to a terminal state, writing
    an event row per state and emitting after each. Returns the folded
    terminal row. `now` decides expiry; `clock` records durations."""
    runner_map = COMMAND_MAP if runner_map is None else runner_map
    path = runs_path(root)
    rid = "run-" + env["input_id"]
    today = time.strftime("%Y-%m-%d", time.localtime(now))
    base = {"id": rid, "cmd": env["cmd"], "input_id": env["input_id"],
            "nonce": env["nonce"], "sim": env["sim"], "pid": pid,
            "requester": env.get("requester")}

    def _row(state, **kw):
        r = dict(base)
        r.update({"state": state, "t": _iso(clock())})
        r.update(kw)
        append_row(path, r)
        if state in TERMINAL:
            # the heartbeat goes idle BEFORE the terminal emit, so the page
            # never shows "executing" beside a finished run (live proof)
            heartbeat_best_effort(root, now=clock(), pid=pid, state="idle",
                                  run_id=None, interval_s=interval_s)
        if emit:
            try:
                emit()
            except Exception:
                pass
        return r

    runner = runner_map.get(env["cmd"])
    if runner is None:
        return _row("failed", detail=f"REFUSED — no runner mapped for "
                                     f"{env['cmd']} (MX-04 map)")
    base["topic"] = runner.topic
    base["title"] = runner.title
    # expiry decides on the threaded `now`, never on a fresh clock read
    if env["expires"] < now:
        return _row("expired", detail=f"expired at {env['valid_until']} "
                                      f"— fail closed (design: validity)")
    rows, _ = read_rows(path)
    # F52: the journal's rows go THROUGH seen_nonces, so a nonce the runs
    # store lost to a git rewind is still known (and the trust plant, which
    # blanks seen_nonces, still blanks every memory and still goes RED).
    if env["nonce"] in seen_nonces(rows + list(xr.journalled(root).values())):
        return _row("failed", detail=f"REFUSED — duplicate nonce "
                                     f"{env['nonce'][:12]}… (idempotency)")
    if runner.argv is None:
        return _row("failed", detail=f"REFUSED — {runner.reason}")
    values, why = resolve_args(runner, env.get("args"))
    if why:
        return _row("failed", detail=f"REFUSED — {why}")
    if values:
        base["args"] = values
    script = runner.argv[0]
    if (not runner.module and script.endswith(".py")
            and not os.path.exists(os.path.join(root, script))):
        return _row("failed", detail=f"REFUSED — runner script absent on "
                                     f"disk: {script}")
    # F52: WRITE-AHEAD — the nonce is remembered OUTSIDE git before anything
    # can run (at-most-once; executor_record's docstring). No journal, no run.
    try:
        xr.journal_nonce(root, input_id=env["input_id"], nonce=env["nonce"],
                         cmd=env["cmd"], t=_iso(clock()), pid=pid)
    except Exception as exc:
        why = dr.describe(exc)
        xr.record_fault(root, kind="journal_unwritable", t=_iso(clock()),
                        detail=why, path=xr.journal_path(root), run_id=rid,
                        pid=pid)
        return _row("failed", detail=f"REFUSED — the nonce journal could not "
                                     f"be written ({why[:160]}); a command is "
                                     f"never run unjournalled (at-most-once)")
    spawned = [False]
    try:
        return _execute_journalled(root, charter_root, env, runner, values,
                                   today, rid, base, _row, spawned,
                                   clock=clock, pid=pid,
                                   interval_s=interval_s, child_env=child_env)
    except Exception as exc:
        # F52: a store write that failed AFTER the run was queued used to
        # escape to poll_once and strand the run QUEUED (never re-polled:
        # it has a row) or EXECUTING under the live pid (reconcile reads
        # other pids only). Close it here, saying which side of the spawn
        # the failure fell on; if even that row cannot be written, the
        # next poll's sweep closes it.
        why = dr.describe(exc)
        phase = ("after the runner started — outcome unknown"
                 if spawned[0] else
                 "before the runner started — it never ran")
        xr.record_fault(root, kind="stranded_run", t=_iso(clock()),
                        detail=f"{phase}: {why}",
                        path=getattr(exc, "filename", None), run_id=rid,
                        pid=pid)
        return _row("failed", detail=f"executor fault {phase}: {why[:200]}")


def heartbeat_best_effort(root: str, **kw) -> int:
    """The heartbeat is a PROJECTION of the run store, never the record, so
    a refused heartbeat write must not abort a run (F52: it used to, and
    left the run stranded). An exhausted budget is a fault row; returns
    retries, or -1 when the write was refused."""
    try:
        return write_heartbeat(root, **kw)
    except Exception as exc:
        xr.record_fault(root, kind="write_refused", t=_iso(kw.get("now") or 0),
                        detail=dr.describe(exc),
                        path=heartbeat_path(root), run_id=kw.get("run_id"),
                        pid=kw.get("pid"))
        return -1


def _execute_journalled(root, charter_root, env, runner, values, today, rid,
                        base, _row, spawned, *, clock, pid, interval_s,
                        child_env):
    """The journalled half of `execute`: queued -> executing -> terminal.
    Split out (F52) so ONE handler can close the run on any failure."""
    _row("queued", detail=f"accepted: {runner.title} · {runner.note[:120]}")
    argv = _child_argv(runner, today, values)
    started_at = clock()
    _row("executing", detail=f"argv: {' '.join(os.path.basename(a) if i == 0 else a for i, a in enumerate(argv))}",
         started_at=started_at, timeout_s=runner.timeout_s)
    heartbeat_best_effort(root, now=started_at, pid=pid, state="executing",
                          run_id=rid, interval_s=interval_s)
    cenv = dict(os.environ)
    cenv["APEX_CHARTER_ROOT"] = charter_root
    cenv.setdefault("PYTHONIOENCODING", "utf-8")
    # a `-m` runner imports this repo's own package whatever cwd the
    # store lives under (tests redirect `root`; production root == REPO)
    cenv["PYTHONPATH"] = REPO + (os.pathsep + cenv["PYTHONPATH"]
                                 if cenv.get("PYTHONPATH") else "")
    if child_env:
        cenv.update(child_env)
    spawned[0] = True                    # from here the effect may exist
    res = run_child(argv, cwd=root, env=cenv, timeout_s=runner.timeout_s,
                    clock=clock,
                    on_tick=lambda t: write_heartbeat(
                        root, now=t, pid=pid, state="executing", run_id=rid,
                        interval_s=interval_s))
    ended_at = clock()
    dur = round(ended_at - started_at, 3)
    day = time.strftime("%Y-%m-%d", time.localtime(ended_at))
    common = {"rc": res["rc"], "dur_s": dur, "ended_at": ended_at}
    if res.get("spawn_failed"):
        return _row("failed", detail=f"could not start the runner: "
                                     f"{res['stderr_tail'][:200]}", **common)
    if res["timed_out"]:
        rcp, note = _receipt(root, t=day, event={
            "run_id": rid, "cmd": env["cmd"], "input_id": env["input_id"],
            "nonce": env["nonce"], "outcome": "failed", "why": "timeout",
            "timeout_s": runner.timeout_s})
        return _row("failed", detail=f"timed out after {runner.timeout_s}s "
                                     f"— killed; {note}",
                    receipt=rcp, **common)
    if res["rc"] != 0:
        tail = (res["stderr_tail"] or res["stdout_tail"]).strip()[-240:]
        rcp, note = _receipt(root, t=day, event={
            "run_id": rid, "cmd": env["cmd"], "input_id": env["input_id"],
            "nonce": env["nonce"], "outcome": "failed", "rc": res["rc"]})
        return _row("failed", detail=f"exit {res['rc']} — filed openly; "
                                     f"{note}; stderr: {tail or '(empty)'}",
                    receipt=rcp, **common)
    ok, wdetail = witness(runner.artefact, root=root,
                          charter_root=charter_root, today=today,
                          started_at=started_at, args=values)
    if not ok:
        rcp, note = _receipt(root, t=day, event={
            "run_id": rid, "cmd": env["cmd"], "input_id": env["input_id"],
            "nonce": env["nonce"], "outcome": "executed", "verified": False,
            "why": wdetail})
        return _row("executed", detail=f"exit 0 but UNVERIFIED — {wdetail}; "
                                       f"{note}",
                    receipt=rcp, artefact=runner.artefact, **common)
    # VERIFIED needs the receipt: receipts precede consequences
    rcp, note = _receipt(root, t=day, event={
        "run_id": rid, "cmd": env["cmd"], "input_id": env["input_id"],
        "nonce": env["nonce"], "outcome": "verified", "rc": 0,
        "artefact": runner.artefact, "started_at": _iso(started_at),
        "ended_at": _iso(ended_at)})
    if rcp is None:
        return _row("executed", detail=f"exit 0, {wdetail}, but UNVERIFIED "
                                       f"— {note}",
                    artefact=runner.artefact, **common)
    return _row("verified", detail=f"{wdetail} · {note}", receipt=rcp,
                artefact=runner.artefact, **common)


def reconcile_after_restart(root: str, *, pid: int, now: float,
                            clock: Callable[[], float],
                            charter_root: Optional[str] = None,
                            emit: Optional[Callable[[], None]] = None) -> list:
    """Close every run left EXECUTING by a pid that is not this one. The
    outcome is UNKNOWN by construction — said so, never guessed. The
    artefact is checked and reported, but cannot promote: a witness after
    the executor died is a witness nobody was there to see."""
    path = runs_path(root)
    rows, _ = read_rows(path)
    closed = []
    for rid, r in fold(rows).items():
        if r.get("pid") == pid:
            continue
        if r.get("state") == "queued":
            # F52: QUEUED is written before the spawn, so a run a dead
            # executor left queued never ran — said so, not "unknown".
            row = {"id": rid, "cmd": r.get("cmd"),
                   "input_id": r.get("input_id"), "nonce": r.get("nonce"),
                   "sim": r.get("sim"), "pid": pid, "state": "failed",
                   "t": _iso(clock()),
                   "detail": f"executor restarted with the run still queued "
                             f"(pid {r.get('pid')} gone) — the runner never "
                             f"started"}
            append_row(path, row)
            closed.append(row)
            continue
        if r.get("state") != "executing":
            continue
        wd = "artefact not checked"
        if charter_root:
            _, wd = witness(r.get("artefact") or
                            (COMMAND_MAP.get(r.get("cmd")).artefact
                             if COMMAND_MAP.get(r.get("cmd")) else None),
                            root=root, charter_root=charter_root,
                            today=time.strftime("%Y-%m-%d",
                                                time.localtime(now)),
                            started_at=float(r.get("started_at") or 0))
        row = {"id": rid, "cmd": r.get("cmd"), "input_id": r.get("input_id"),
               "nonce": r.get("nonce"), "sim": r.get("sim"), "pid": pid,
               "state": "failed", "t": _iso(clock()),
               "detail": f"executor restarted mid-run (pid {r.get('pid')} "
                         f"gone) — outcome unknown; {wd}"}
        append_row(path, row)
        closed.append(row)
    if closed and emit:
        try:
            emit()
        except Exception:
            pass
    return closed


def poll_once(root: str, charter_root: str, *, now: float,
              clock: Callable[[], float], pid: int,
              runner_map: Optional[dict] = None,
              emit: Optional[Callable[[], None]] = None,
              interval_s: int = POLL_INTERVAL_S,
              child_env: Optional[dict] = None) -> dict:
    """One poll: heartbeat, then every pending command input in ledger
    order, serially. Never raises into the loop (MC invariant 7): a
    failure to read the ledger is reported in the summary and the
    heartbeat, not thrown."""
    summary = {"pending": 0, "executed": [], "torn_ledger": False,
               "error": None, "retries": 0}
    try:
        # F52: the map and the heartbeat are PROJECTIONS — a refused write
        # is a fault row and a counted retry, never a lost poll
        try:
            summary["retries"] += write_command_map(root, runner_map)
        except Exception as exc:
            xr.record_fault(root, kind="write_refused", t=_iso(now),
                            detail=dr.describe(exc), path=map_path(root),
                            pid=pid)
        hb = heartbeat_best_effort(root, now=now, pid=pid, state="idle",
                                   run_id=None, interval_s=interval_s)
        summary["retries"] += max(hb, 0)
        summary["executed"].extend(
            sweep_stranded(root, pid=pid, clock=clock))
        rows, _ = read_rows(runs_path(root))
        pend, torn = pending_inputs(charter_root, rows)
        summary["torn_ledger"] = torn
        summary["pending"] = len(pend)
        journal = xr.journalled(root)
        for inp in pend:
            iid = str(inp.get("id"))
            if iid in journal:
                # F52: journalled BEFORE it ran, yet the runs store holds no
                # row for it — the store was rewound (a git stash / checkout
                # of the tracked file) or a row was lost. NEVER re-run it:
                # close it in the store, name the journal, file the fault.
                j = journal[iid]
                why = (f"REFUSED — the nonce journal (outside git) recorded "
                       f"this input at {j.get('t')} (pid {j.get('pid')}), "
                       f"but the runs store holds no row for it: the store "
                       f"was rewound or a row was lost; not re-run "
                       f"(at-most-once)")
                r = {"id": "run-" + iid, "cmd": _cmd_of(inp),
                     "input_id": iid, "nonce": j.get("nonce"),
                     "sim": bool(inp.get("sim")), "pid": pid,
                     "state": "failed", "t": _iso(clock()), "detail": why}
                append_row(runs_path(root), r)
                xr.record_fault(root, kind="store_rewound", t=_iso(clock()),
                                detail=why, path=runs_path(root),
                                run_id=r["id"], pid=pid)
                if emit:
                    try:
                        emit()
                    except Exception:
                        pass
                summary["executed"].append(r)
                continue
            env, why = parse_envelope(inp, now)
            if env is None:
                r = {"id": "run-" + str(inp.get("id")),
                     "cmd": _cmd_of(inp), "input_id": str(inp.get("id")),
                     "nonce": None, "sim": bool(inp.get("sim")), "pid": pid,
                     "state": "failed", "t": _iso(clock()), "detail": why}
                append_row(runs_path(root), r)
                if emit:
                    try:
                        emit()
                    except Exception:
                        pass
                summary["executed"].append(r)
                continue
            r = execute(root, charter_root, env, now=now, clock=clock,
                        pid=pid, runner_map=runner_map, emit=emit,
                        interval_s=interval_s, child_env=child_env)
            summary["executed"].append(r)
        if summary["executed"]:
            hb = heartbeat_best_effort(root, now=clock(), pid=pid,
                                       state="idle", run_id=None,
                                       interval_s=interval_s)
            summary["retries"] += max(hb, 0)
    except Exception as exc:          # never into the loop
        # F52: describe(), not repr() — repr dropped the path and the
        # WinError, so the log could never say WHICH file was refused
        summary["error"] = _redact(dr.describe(exc))[:300]
        xr.record_fault(root, kind="poll_error", t=_iso(now),
                        detail=summary["error"],
                        path=getattr(exc, "filename", None), pid=pid)
    return summary


def sweep_stranded(root: str, *, pid: int,
                   clock: Callable[[], float]) -> list:
    """F52: close every run THIS pid left QUEUED or EXECUTING. Execution is
    serial and `execute` returns before the next poll, so at a poll's start
    no run of this pid can be in flight: one that reads non-terminal was
    stranded by a store write that failed mid-walk (the case
    `reconcile_after_restart`, which reads OTHER pids, never reached).
    QUEUED precedes the spawn, so it never ran; EXECUTING's outcome is
    unknown. Each closure is a fault row."""
    path = runs_path(root)
    rows, _ = read_rows(path)
    closed = []
    for rid, r in fold(rows).items():
        if r.get("pid") != pid or r.get("state") not in ("queued", "executing"):
            continue
        phase = ("the runner never started" if r.get("state") == "queued"
                 else "outcome unknown")
        row = {"id": rid, "cmd": r.get("cmd"), "input_id": r.get("input_id"),
               "nonce": r.get("nonce"), "sim": r.get("sim"), "pid": pid,
               "state": "failed", "t": _iso(clock()),
               "detail": f"stranded {r.get('state')} under the live executor "
                         f"(a store write failed mid-run) — {phase}"}
        append_row(path, row)
        xr.record_fault(root, kind="stranded_run", t=row["t"],
                        detail=row["detail"], path=path, run_id=rid, pid=pid)
        closed.append(row)
    return closed


# ------------------------------------------------------------ projection
def map_rows(runner_map: Optional[dict] = None) -> dict:
    """The declared map, as words the context packet can show BEFORE a
    signature: what would run, what it witnesses, its budget, or why it
    is refused. The page never computes this; it reads it (law 1)."""
    runner_map = COMMAND_MAP if runner_map is None else runner_map
    out = {}
    for cmd, r in sorted(runner_map.items()):
        out[cmd] = {"title": r.title, "topic": r.topic,
                    "runs": (("python -m " if r.module else "python ")
                             + " ".join(r.argv)) if r.argv else None,
                    "artefact": r.artefact, "timeout_s": r.timeout_s,
                    "refused": r.reason, "note": r.note,
                    "args": dict(r.arg_rules) if r.arg_rules else None}
    return out


# --------------------------------------------------------------- helpers
def _cmd_of(inp: dict) -> Optional[str]:
    try:
        env = json.loads(inp.get("payload") or "null")
        return str(env.get("cmd")) if isinstance(env, dict) and env.get("cmd") else None
    except (json.JSONDecodeError, TypeError, AttributeError):
        return None


def _iso(epoch: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(epoch))


def _parse_iso(s) -> Optional[float]:
    """ISO 8601 -> epoch seconds. Accepts a trailing Z or an offset; a
    naive stamp is read as UTC (the page stamps with toISOString, which
    is always Z)."""
    if not isinstance(s, str) or not s:
        return None
    import datetime as _dt
    txt = s.strip()
    if txt.endswith("Z"):
        txt = txt[:-1] + "+00:00"
    try:
        d = _dt.datetime.fromisoformat(txt)
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=_dt.timezone.utc)
    return d.timestamp()
