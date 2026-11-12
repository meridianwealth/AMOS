"""CL-69 and CL-87 — the creation loop's record says WHEN, WHICH and WHY.

THE GAP, NAMED BEFORE THE BUILD (R3). Measured 2026-10-13 on the live stores:
277,963 progress rows carry `{cell, outcome}` and no time, no process and no
key that joins a judged cell to its strategy; the loop's log is untimed prose;
and 37 held-out batches sit registered and never resolved in the trial pool.
Why those 37 are open could only be reconstructed by reading the prose log by
ADJACENCY — for 35 of them the "judging" line is followed directly by a new
process's startup lines, so the loop was killed mid-judge; one is followed by
another cell's judging line and one predates the log's first line — and the
record itself said nothing. What the system does today in this mechanism's absence:
a killed or raising judge leaves a registered batch and silence.

WHAT THIS IS
============
* ONE time field, `t`: ISO-8601 UTC with milliseconds and an explicit `Z`.
  It is the event's Timestamp in the OpenTelemetry Logs Data Model's sense
  (standard, "Status: Stable"): the time the event occurred at its source,
  and the source here is this process. The data's own time is a different
  thing and travels as `data_as_of` (the newest bar the decision read) —
  CL-72's distinction between a stamp WE minted and the data's time.
* `run_id`: one per process, and `seq`: one counter per run across EVERY
  record the run writes (progress rows and journal events alike). Lamport
  1978 (A), IR1: "Each process Pi increments Ci between any two successive
  events" — order within a run is `seq`, never wall time. Across runs the
  order is explicit: `run_start` names the run before it.
* A small append-only JOURNAL (`bg_events.jsonl`): `run_start`, `judge_start`
  (the intent, flushed and fsynced BEFORE the judge runs — write-ahead, ARIES,
  Mohan et al. 1992, A), `judge_end`, `judge_raised` (with the OpenTelemetry
  exception attributes and the inputs as IDENTIFIERS, size-capped per Dapper's
  and Log2's measured logging costs), `run_end`.
* RECOVERY at `run_start`: ARIES's analysis pass — a `judge_start` from a run
  that is no longer alive, with no `judge_end` or `judge_raised`, is recorded
  as `judge_abandoned`, its unknown time BOUNDED between that run's last
  journal row and this run's start (Dapper bounds an unknown timestamp the
  same way). Keyed on the abandoned intent's (run_id, seq), so a crash during
  recovery cannot write it twice.

THE DELIBERATE DIVERGENCE FROM ARIES. ARIES rolls a loser back. This never
resolves the trial pool's batch: `trial_registry.unresolved` says of itself
"Kept answerable rather than swept up: a growing unresolved list is evidence
of abandoned searches", and `count` counts registrations, so resolving would
hide the evidence and change no count. The journal says WHY a batch is open;
the pool keeps it open.

WHAT IS NOT CLAIMED. Chen & Jiang 2017 (A) failed to replicate the general
claim that logs speed diagnosis; this build rests on our own measurement (35
of 37 open batches explainable only by log adjacency), not on that claim.

ARMING. Nothing is written to the journal until the loop's own `main()` arms
the run. A script that imports the loop and calls the judge directly — a
re-judge tool, a planted harness under the CL-85 write fence — gets the judge
unchanged and writes nothing new. Progress rows are stamped either way.

THE CLOCK. `clock` is a module attribute, read only to STAMP a record and
never to decide anything; a harness pins it exactly as it pins
`effective_run_on` (the estate's determinism rule: never read the wall clock
on a decision path — thread it).
"""
from __future__ import annotations

import atexit
import datetime as _dt
import functools
import json
import os
import re
import traceback
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Mapping, Optional
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

EVENTS_BASENAME = "bg_events.jsonl"

#: OpenTelemetry SeverityNumber ranges: INFO 9, WARN 13, ERROR 17.
SEVERITY = {"INFO": 9, "WARN": 13, "ERROR": 17}

#: Caps, chosen a priori from the record's purpose and stated (R1): a message
#: long enough to carry an HTTP body or a numpy shape error whole (4,000
#: characters; the widest judged row on disk is 9,293 bytes, F58), and a
#: traceback tail of 12 frames, which reaches from the judge's call into any
#: library the doors call. Dapper and Log2 measured that unbounded annotation
#: is what makes logging expensive; these bound it.
MESSAGE_CAP = 4000
STACK_FRAMES = 12
STACK_CAP = 6000

_SECRET = re.compile(
    r"(?i)\b(api[_-]?token|api[_-]?key|apikey|token|secret|password|key)"
    r"(\s*[=:]\s*)([^&\s'\"]+)")


def utc_now() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


#: The one wall-clock read in this record, pinnable by a harness.
clock: Callable[[], _dt.datetime] = utc_now


def iso(moment: _dt.datetime) -> str:
    moment = moment.astimezone(_dt.timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + \
        f"{moment.microsecond // 1000:03d}Z"


def parse_t(text: str) -> _dt.datetime:
    return _dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%S.%fZ").replace(
        tzinfo=_dt.timezone.utc)


_PROCESS: Dict[str, str] = {}


def process_run_id() -> str:
    """One id per PROCESS, minted on first use from `clock` and the pid."""
    if "run_id" not in _PROCESS:
        _PROCESS["run_id"] = (f"bg-{clock().strftime('%Y%m%dT%H%M%SZ')}"
                              f"-{os.getpid()}")
    return _PROCESS["run_id"]


def redact(text: str) -> str:
    """Never log credentials: a `key=value` whose key names a secret keeps
    its key and loses its value."""
    return _SECRET.sub(lambda m: m.group(1) + m.group(2) + "<redacted>", text)


def cause_record(exc: BaseException,
                 inputs: Optional[Mapping] = None) -> Dict[str, object]:
    """WHY, as the OpenTelemetry exception attributes plus the INPUTS that
    produced it — as identifiers, never payloads (LogEnhancer's cheap option:
    the values live at the point of failure)."""
    tail = traceback.format_exception(type(exc), exc, exc.__traceback__)
    stack = "".join(tail[-STACK_FRAMES:]) if tail else ""
    chain = []
    seen = exc
    while seen is not None and len(chain) < 5:
        nxt = seen.__cause__ or seen.__context__
        if nxt is None:
            break
        chain.append(type(nxt).__qualname__)
        seen = nxt
    return {"exception.type": type(exc).__qualname__,
            "exception.message": redact(str(exc))[:MESSAGE_CAP],
            "exception.stacktrace": redact(stack)[-STACK_CAP:],
            "exception.chain": chain,
            "inputs": dict(inputs or {})}


class AlreadyArmed(Exception):
    """Raised by the caller's own guard when a run is armed a second time;
    a control-flow marker, never an error."""


class RunRecord:
    """The stamp source and the journal writer for ONE run of the loop."""

    def __init__(self, events_path: Callable[[], Path], *,
                 loop: str = "creation", run_id: Optional[str] = None):
        self._events_path = events_path
        self.loop = loop
        self.run_id = run_id or process_run_id()
        self.seq = 0
        self.armed = False
        self.context: Dict[str, object] = {}
        self._last_t: Optional[str] = None

    # -- stamps ----------------------------------------------------------
    def stamp(self) -> Dict[str, object]:
        self.seq += 1
        t = iso(clock())
        self._last_t = t
        return {"t": t, "run_id": self.run_id, "seq": self.seq}

    def set_context(self, **values) -> None:
        """Record context every later progress row of this run inherits
        (`data_as_of` once an instrument's series is read). None clears."""
        for k, v in values.items():
            if v is None:
                self.context.pop(k, None)
            else:
                self.context[k] = v

    # -- the journal -----------------------------------------------------
    def event(self, name: str, *, severity: str = "INFO",
              durable: bool = False, **attrs) -> Optional[dict]:
        """Append one journal row; a no-op until the run is armed. Never
        raises: recording is evidence, and losing a cell to bookkeeping
        costs more than the row is worth (the loop's own rule)."""
        if not self.armed:
            return None
        row = {"event": name, "loop": self.loop, **self.stamp(),
               "severity": severity,
               "severity_number": SEVERITY.get(severity, 9), **attrs}
        try:
            path = Path(self._events_path())
            path.parent.mkdir(parents=True, exist_ok=True)
            # THROUGH THE ESTATE'S LOCK (CL-100 / I53): the loop and the one
            # retrospective writer (`tools/judgement_record.py`) both append
            # here, and unlocked appends from two processes were MEASURED to
            # lose rows on this machine. `append_line` does not fsync (its own
            # docstring), so a durable row — an intent, a raise, a recovery —
            # is flushed to disk after it, ARIES's write-ahead rule.
            from adaptive_apex.governance.locked_append import append_line
            append_line(str(path), json.dumps(row, ensure_ascii=False,
                                              default=str))
            if durable:
                with path.open("ab") as fh:
                    os.fsync(fh.fileno())
        except Exception:                                  # noqa: BLE001
            return None
        return row

    def arm(self, *, argv: Iterable[str] = (), code: str = "",
            alive: Optional[Callable[[Mapping], Optional[bool]]] = None,
            pid: Optional[int] = None,
            create_time: Optional[float] = None) -> Dict[str, object]:
        """Start the run: recover what earlier runs left open, then write
        `run_start` naming the run before it. Returns the recovery summary."""
        self.armed = True
        rows = read_events(self._events_path())
        start_t = iso(clock())
        abandoned = recover(rows, current_run_id=self.run_id,
                            now_t=start_t, alive=alive or process_alive)
        prior = [r["run_id"] for r in rows if r.get("event") == "run_start"
                 and r.get("run_id") != self.run_id]
        for a in abandoned:
            self.event("judge_abandoned", severity="WARN", durable=True, **a)
        self.event("run_start", durable=True,
                   pid=pid if pid is not None else os.getpid(),
                   create_time=create_time, argv=list(argv), code=code,
                   prior_run_id=prior[-1] if prior else None,
                   recovered_abandoned=len(abandoned))
        return {"abandoned": len(abandoned),
                "prior_run_id": prior[-1] if prior else None}

    def install_run_end(self) -> None:
        atexit.register(lambda: self.event("run_end", durable=True,
                                           reason="process exit"))


def read_events(path) -> List[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    with p.open(encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            if not line.strip():
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue                 # a torn final row of a killed run
    return out


def process_alive(run_start: Mapping) -> Optional[bool]:
    """Is the process that wrote this `run_start` still running? None when
    it cannot be told — and recovery then claims NOTHING, fail-closed on the
    claim rather than on the run."""
    pid = run_start.get("pid")
    if pid is None:
        return None
    try:
        import psutil
    except ImportError:
        return None
    try:
        if not psutil.pid_exists(int(pid)):
            return False
        ct = run_start.get("create_time")
        if ct is None:
            return None
        return abs(psutil.Process(int(pid)).create_time() - float(ct)) < 2.0
    except psutil.NoSuchProcess:
        return False
    except Exception:                                      # noqa: BLE001
        return None


ENDS = ("judge_end", "judge_raised")


def recover(rows: List[dict], *, current_run_id: str, now_t: str,
            alive: Callable[[Mapping], Optional[bool]]) -> List[dict]:
    """ARIES's analysis pass over the journal: every judge intent of a dead
    run with no end becomes one `judge_abandoned` record, keyed on the
    intent's (run_id, seq) so it is written once however often this runs."""
    starts: Dict[str, dict] = {}
    last_t: Dict[str, str] = {}
    ended = set()
    for r in rows:
        rid = r.get("run_id")
        if rid is None:
            continue
        if r.get("t"):
            last_t[rid] = max(last_t.get(rid, ""), r["t"])
        ev = r.get("event")
        if ev == "run_start":
            starts[rid] = r
        elif ev in ENDS:
            ended.add((rid, r.get("ref_seq")))
        elif ev == "judge_abandoned":
            ended.add((r.get("ref_run_id"), r.get("ref_seq")))
    out = []
    for r in rows:
        if r.get("event") != "judge_start":
            continue
        rid, seq = r.get("run_id"), r.get("seq")
        if rid == current_run_id or (rid, seq) in ended:
            continue
        state = alive(starts.get(rid, {}))
        if state is not False:
            continue                     # alive, or cannot be told: no claim
        out.append({
            "ref_run_id": rid, "ref_seq": seq,
            "batch_id": r.get("batch_id"), "strategy_id": r.get("strategy_id"),
            "cell": r.get("cell"), "instrument": r.get("instrument"),
            "family": r.get("family"), "interval": r.get("interval"),
            "bounded_between": [last_t.get(rid, r.get("t")), now_t],
            "basis": ("the run that wrote this judge intent is no longer "
                      "running and wrote neither judge_end nor judge_raised; "
                      "the process ended mid-judge. Its time is unknown and "
                      "bounded by that run's last journal row and this run's "
                      "start. The trial pool's batch stays unresolved, by "
                      "the registry's own rule")})
    return out


class Judgement:
    """ONE judgement's journal: the intent before, the end or the raise
    after, and the judged row's `record` block from the record's own stamps.

    CL-502 (F09's second judge): the timing judge's decorator below and the
    premium stage's hold judge (`premium_stage._nominate_and_judge`) both
    write through this, so the creation loop's two judges cannot journal in
    two shapes. `rec` None or unarmed writes nothing and `record()` returns
    None — the ARMING rule of this module, unchanged."""

    def __init__(self, rec: Optional["RunRecord"], ids: Mapping):
        self.rec = rec if rec is not None and rec.armed else None
        self.ids = dict(ids)
        self.start: Dict[str, object] = {}
        self.end: Dict[str, object] = {}
        if self.rec is not None:
            self.start = self.rec.event("judge_start", durable=True,
                                        **self.ids) or {}

    @property
    def ref(self):
        return self.start.get("seq")

    def raised(self, exc: BaseException) -> None:
        if self.rec is not None:
            self.rec.event("judge_raised", severity="ERROR", durable=True,
                           ref_seq=self.ref, batch_id=self.ids.get("batch_id"),
                           strategy_id=self.ids.get("strategy_id"),
                           **cause_record(exc, self.ids))

    def ended(self, *, final_pass, judgement, **attrs) -> None:
        """`final_pass` None is a judgement that returned no verdict (the
        hold route's duplicate registration), never a guessed False."""
        if self.rec is not None:
            self.end = self.rec.event(
                "judge_end", ref_seq=self.ref,
                batch_id=self.ids.get("batch_id"),
                strategy_id=self.ids.get("strategy_id"),
                final_pass=None if final_pass is None else bool(final_pass),
                judgement=judgement, **attrs) or {}

    def record(self) -> Optional[Dict[str, object]]:
        """WHEN and WHICH for the judged row: the run, the intent's seq it
        joins to, and the duration from the record's own stamps — no second
        clock read. None while unarmed."""
        if self.rec is None:
            return None
        t0, t1 = self.start.get("t"), self.end.get("t")
        dur = None
        if t0 and t1:
            try:
                dur = (parse_t(t1) - parse_t(t0)).total_seconds()
            except ValueError:
                dur = None
        return {"run_id": self.rec.run_id, "judge_start_seq": self.ref,
                "t_start": t0, "t_end": t1, "duration_s": dur,
                "data_as_of": self.ids.get("data_as_of")}


def journaled_judge(record: Callable[[], Optional["RunRecord"]]):
    """Decorate the judge: intent before, end or raise after. The judge's own
    body, signature and return are untouched, and an exception still
    propagates exactly as before — the record says WHY, it does not catch."""

    def wrap(fn):
        @functools.wraps(fn)
        def judged(sid, family, inst_key, series, *args, **kwargs):
            rec = record()
            if rec is None or not rec.armed:
                return fn(sid, family, inst_key, series, *args, **kwargs)
            j = Judgement(rec, {
                "batch_id": f"BG-{sid}", "strategy_id": sid,
                "family": family, "instrument": inst_key,
                "interval": kwargs.get("interval", "1d"),
                "data_as_of": series[-1][0] if series else None,
                "bars": len(series)})
            try:
                final, row = fn(sid, family, inst_key, series, *args,
                                **kwargs)
            except BaseException as exc:
                j.raised(exc)
                raise
            j.ended(final_pass=bool(final),
                    judgement=(row or {}).get("judgement"))
            if isinstance(row, dict):
                row["record"] = j.record()
            return final, row
        return judged
    return wrap
