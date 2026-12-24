"""The hand-off close queue: a session submits its close and is free (F140 / CL-572).

THE GAP (R3). A close is a long job that needs nothing from the session that starts it, yet the
session held it: it chose an output file, watched it, re-read a large context at every look, and lost
the run at a restart. Nothing recorded what was waiting, nothing told anyone a close had ended, and a
red had no route once the session had cleared. Hussain asked, 2026-11-06, for sessions to clear and take
other work while the close runs, and approved this form ("okay let's do it then"):

  * THE OWNER'S SUBMIT IS THE CLOSE (addendum 773 stands: the owning session closes its own assignment).
    `tools/close_queue.py submit` refuses anyone else, and refuses a close the cheap checks already
    fail while the session still has its context. The runner only carries the act out, through the same
    `tools/handoff_check.py --close`, so nothing about what a close proves or writes changes here.
  * A RED GOES THROUGH THE ASSISTANT BACK TO THE OWNER. The assignment stays OPEN and `report` names the
    failing checks; the addendum carries the context a cleared session needs.

WHAT THIS MODULE IS: one append-only record, `RECORD_REL`, and the fold over it. A job is QUEUED, RUNNING,
DONE or CANCELED. Pure but for `read` and `write`; the clock and the process table are passed in.

WHAT A KILL DOES. The verdict is read from the close's OUTPUT, never its exit code, so a runner that dies
and a new one that finds the close still going lose nothing. A close whose process is gone with no verdict
in its output DIED and goes back to the queue, at most `MAX_ATTEMPTS` runs in all, and then it is reported
as DIED rather than retried for ever. A run whose process predates the machine's last boot was ended by a machine
stop, not by the close: its row says `env: MACHINE_STOP` and it goes back to the queue without spending a run
(CL-861). Its finished gates are kept by `gate_verdicts`, so a retry on the same
pinned commit does not run them again.

WHAT A FINISH REACHES (F140 / CL-599). A `noticed` row is written by `tools/close_queue.py wait`, the finish
notice: a process, not a model, that blocks until a finished close no waiter was woken for exists, prints its
report and exits, so the assistant running it in the background is woken at no idle cost. `reported` is still the
relay. A finished close unrelayed for long enough pages through the alerts layer (`alerts/rules.py`
`close_results`), which is the backstop when no waiter is armed. Every red in a `finished` row carries its
`causes` (`red_cause.py`: OWN, PEER, ENV or UNKNOWN), read from the close's own RED CAUSE lines; a cause never
changes a verdict. A close runs in a clean worktree at its pinned commit, and the started row names it (`tree`)
so a runner that died can still remove it.

**LIMITS.** A close started by hand is not on this record and takes gate slots beside it. Nothing restarts the
runner after a machine stop until someone runs a command of the tool, and `wait` is one such command.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

RECORD_REL = "data/governance/close_queue.jsonl"
RUNS_REL = "data/governance/close_runs"
RUNNER_LOCK_REL = "data/governance/close_queue.runner.lock"

#: How many closes run at once. `scripts/mc_cl572_close_queue.py`'s pre-registered rule chose 2 at two gate slots and
#: reads 1 at four; this stays 2 as a stated override, research/R-F140-close-cost.md section 5.
CLOSE_SLOTS = 2

# ------------------------------------------------------------------ F257 / CL-946: trial E (PROVISIONAL)
#: THE GAP (R3). The queue's service rate is below its arrival rate (CL-946; 115 waiting on 2026-11-20), and the one
#: lever the research left is a third slot, whose cost on this machine nothing on the record can measure: 90 of 92
#: runs overlapped another, and no started row said how many ran beside it. Trial E runs TRIAL_SLOTS closes at once
#: for a bounded period and TAGS every start with `concurrent`, so the slowdown becomes a measurement.
#: WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE: the trial cannot overrun. The runner returns to CLOSE_SLOTS by
#: itself at TRIAL_RUNS three-wide starts or at TRIAL_ENDS, and at once on a recorded `trial_stopped` row (the
#: pre-registered stopping rule, read by `scripts/mc_cl946_slot_trial.py`), with no edit and no restart.
#: PROVISIONAL R-CL946-2, built under Hussain's direction of 2026-11-20 (ledger 0766b79b); he reviews it after.
#: Pre-registered in research/R-CL946-close-queue-backlog.md section 12 (6f9926cb): 40 runs or 4 days.
TRIAL_SLOTS = 3
#: Chosen a priori in the pre-registration: Kalibera and Jones's starting count of "say 30", plus 10 for deaths.
TRIAL_RUNS = 40
#: Four days from the build day (2026-11-20 ~16:00Z), the pre-registered cap; fixed as a literal so the end is
#: the same whenever the runner adopts the code (a later adoption shortens the trial and never lengthens it).
TRIAL_ENDS = "2026-11-24T16:00:00Z"
TRIAL_STOPPED = "trial_stopped"


def slots(rows: Iterable[dict], now_t: str) -> int:
    """How many closes may run now: TRIAL_SLOTS inside trial E, CLOSE_SLOTS otherwise. `now_t` is the record's
    time form, passed in (S8)."""
    rows = list(rows)
    if now_t >= TRIAL_ENDS or any(r.get("event") == TRIAL_STOPPED for r in rows):
        return CLOSE_SLOTS
    wide = sum(1 for r in rows if r.get("event") == "started" and r.get("concurrent") == TRIAL_SLOTS)
    return CLOSE_SLOTS if wide >= TRIAL_RUNS else TRIAL_SLOTS


def stop_trial(path, *, by: str, why: str, now: str) -> dict:
    """Record that trial E's stopping rule fired (or that it was ended by a person): the runner reads it at its next
    pass and takes CLOSE_SLOTS. Not a job: `fold` skips it."""
    return write(path, {"event": TRIAL_STOPPED, "by": by, "why": why, "t": now})
#: A close that dies with no verdict runs at most this many times. Chosen a priori: one restart and one
#: more covers a machine stop during a retry; a third death says the close itself is what is dying.
#: Since CL-861 a run a machine stop ended (`MACHINE_STOP`) is not counted here at all; the value is unchanged.
MAX_ATTEMPTS = 3

#: F140 / CL-861 (session A9, 2026-11-19; research/R-CL861-first-run-pin-and-machine-stop.md P3): the `env` a
#: `finished` DIED row carries when the close's own process was created BEFORE the machine's last boot, so a machine
#: stop ended it, not the close. Such a run is QUEUED again and never spends `MAX_ATTEMPTS`: one run can be ended by
#: at most one boot, so the retries are bounded by reboots and no new cap is needed. The outcome stays DIED.
MACHINE_STOP = "MACHINE_STOP"

QUEUED, RUNNING, DONE, CANCELED = "QUEUED", "RUNNING", "DONE", "CANCELED"
CLOSED, NOT_CLOSED, ALREADY, REFUSED, DIED = "CLOSED", "NOT_CLOSED", "ALREADY", "REFUSED", "DIED"
ACTIVE = (QUEUED, RUNNING)
#: ~~At most this many characters of one failing check are kept on the record; the output file has the rest.~~
#: ~~LINE_ROOM = 900~~
#: *(struck 2026-11-13, F140 / CL-689, session A9: at 900, 7 of the 7 cut G lines on the live record lost the
#: blocking gates, which G writes last; research/R-CL689-close-line-room.md.)* At most this many characters of one
#: failing check are kept on the record. Chosen a priori at about twice the longest line the record's 166 failing
#: lines MEASURED (3,762 characters, F102-20261106T192504Z-4), so no line seen so far is cut. A longer line keeps
#: its head and its last `LINE_TAIL` characters, where G's blocking clause sits, and says how much it dropped.
LINE_ROOM = 8000
#: The end of a cut line that is kept. Chosen a priori: room for about eight blocking gates with their run notes
#: (the replay's longest blocking clause is in the note).
LINE_TAIL = 2500
#: The one wording of how a cluster is closed: the session-start hook, the hand-out and a hand-run close all print
#: this, so a new session is told by default and no copy can drift (Hussain, 2026-11-06, "put the routing in now").
ROUTE_LINE = ("TO CLOSE A CLUSTER: last, after the addendum and the hand-off report, run "
              "`py -3.14 tools/close_queue.py submit <cluster> --session <name>`. It returns at once, and the session may clear.")
#: The runner sets this for its closes, so only a close started by hand is told about the queue.
RUNNER_ENV = "AMOS_CLOSE_QUEUE_JOB"
#: F140 / CL-599: the finish notice's lock; a `wait` holds it while it waits, so the hook can say whether one is armed.
WAITER_LOCK_REL = "data/governance/close_queue.waiter.lock"
#: The session that relays close results (CLAUDE.md, the 2026-10-15 correction: started as `claude -n amos-assistant`).
ASSISTANT_SESSION = "amos-assistant"
#: F140 / CL-599, Hussain 2026-11-09: "when i close all th tabs and launch nw sessions they should know about this".
#: The ONE wording of the route an engineering session follows, printed by the session-start hook and named by
#: FIX_DRILL.md, so a new session learns it from the system and no brief or copy can drift. Clauses, not commands.
#: Kept short on purpose: the hook's 10,000-character budget drops section 28 clauses first, and before these lines
#: every clause fit (measured 2026-11-10: 9,582 characters). Where a session works and lands is 28.F, printed there.
ENGINEERING_ROUTE = (
    ROUTE_LINE,
    "WHAT COMES BACK: the assistant is woken when your close finishes and relays it. Each red carries a cause: "
    "OWN is yours to fix; PEER (named, with a drafted fault row), ENV and UNKNOWN are not. No cause changes a verdict.",
    "CLAUDE IN TESTS: a real `claude -p` is refused in code under pytest or AMOS_NO_LIVE_CLAUDE (CL-593); no shim is needed.",
)


def waiter_alive(live) -> bool:
    """Whether a `tools/close_queue.py wait` holds the waiter lock right now. A lock this process can take is
    released at once, so reading it never arms or disarms anything."""
    from adaptive_apex.governance.locked_append import _lock
    p = Path(live) / WAITER_LOCK_REL
    if not p.exists():
        return False
    try:
        fh = open(p, "a+b")
    except OSError:
        return True
    try:
        _lock(fh)
    except OSError:
        return True
    finally:
        fh.close()
    return False


def route_lines(session: Optional[str], live) -> List[str]:
    """What the session-start hook prints about the close route for `session`."""
    if session == ASSISTANT_SESSION:
        armed = waiter_alive(live)
        return [("CLOSE RESULTS: a finish notice is ARMED (a `tools/close_queue.py wait` holds its lock); its exit "
                 "wakes the session that started it.") if armed else
                ("CLOSE RESULTS: NO finish notice is armed in this session. The notice is "
                 "`py -3.14 tools/close_queue.py wait --by amos-assistant`, run in the background: it costs nothing "
                 "while it waits and its exit is the notice. Until one runs, a finished close reaches no one but the "
                 "hourly backstop page.")]
    return list(ENGINEERING_ROUTE)


class QueueRefused(Exception):
    """Nothing was written; the message says why."""


@dataclass
class Job:
    id: str
    cluster: str
    session: str
    at_head: Optional[str]
    submitted: str
    state: str = QUEUED
    attempts: int = 0
    pid: Optional[int] = None
    create_time: Optional[float] = None
    output: Optional[str] = None
    started: Optional[str] = None
    outcome: Optional[str] = None
    lines: List[str] = field(default_factory=list)
    finished: Optional[str] = None
    reported: bool = False
    why: str = ""
    tree: Optional[str] = None
    rerun_of: Optional[str] = None
    noticed: bool = False
    causes: List[dict] = field(default_factory=list)
    #: CL-668: the board hand this close closes (`cluster#number`, the owner's current assignment at submit; a
    #: re-run carries its original's). None on a row written before CL-668: `dispatcher.closes_of` places those
    #: by date, and refuses the one case a date cannot settle.
    hand: Optional[str] = None
    #: CL-861: the submit named its commit with `--at`, so the runner never moves it to the tip
    explicit_at: bool = False
    #: CL-861: runs ended by a machine stop (`MACHINE_STOP`), which do not count toward `MAX_ATTEMPTS`
    env_deaths: int = 0
    #: F265 / CL-1001: the cluster's rows the runner last found OPEN while this close waited (its `staled` event),
    #: [] when none or after an `unstaled` event. A close with open rows is certain to fail R, so it is not started.
    stale: List[str] = field(default_factory=list)
    #: F347 / CL-1463 (W3): the reds the close NAMED, never blocking (`t_three_point.parse` of its output)
    named: List[dict] = field(default_factory=list)
    #: F265 / CL-1001 R3 (R-CL1001-1 option A, PROVISIONAL): the cancelled stale close whose queue place this close
    #: keeps (`submit`), None when it took its own. `tick` orders by `place_t`.
    place_of: Optional[str] = None


def record_path(root=None) -> Path:
    from adaptive_apex.governance import live_root as LR
    return Path(LR.live_root(root)) / RECORD_REL


def read(path) -> List[dict]:
    from adaptive_apex.runtime import durable_replace as DR
    p = Path(path)
    if not p.exists():
        return []
    out = []
    from adaptive_apex.governance import jsonl_rows as _jsonl_rows   # CL-672
    for line in _jsonl_rows.lines(
            DR.read_shared_bytes(str(p)).decode("utf-8", errors="replace").splitlines()):
        s = line.strip().strip("\x00")      # a hard stop may leave a NUL tail; a torn row is not a job
        if not s:
            continue
        try:
            out.append(json.loads(s))
        except ValueError:
            continue
    return out


def write(path, row: dict) -> dict:
    from adaptive_apex.governance.locked_append import append_line
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    append_line(str(p), json.dumps(row, sort_keys=True))
    return row


def fold(rows: Iterable[dict]) -> Dict[str, Job]:
    """The jobs, oldest first, from the record alone."""
    jobs: Dict[str, Job] = {}
    for r in rows:
        ev, jid = r.get("event"), r.get("id")
        if ev == "submitted":
            jobs[jid] = Job(id=jid, cluster=r["cluster"], session=r["session"],
                            at_head=r.get("at_head"), submitted=r.get("t", ""), rerun_of=r.get("rerun_of"),
                            hand=r.get("hand"), explicit_at=bool(r.get("explicit_at")),
                            place_of=r.get("place_of"))
            continue
        j = jobs.get(jid)
        if j is None:
            continue
        if ev == "started":
            j.state, j.attempts = RUNNING, j.attempts + 1
            j.pid, j.create_time = r.get("pid"), r.get("create_time")
            j.output, j.started = r.get("output"), r.get("t")
            j.tree = r.get("tree")
        elif ev == "finished":
            j.outcome, j.lines, j.finished = r.get("outcome"), r.get("lines") or [], r.get("t")
            j.causes = r.get("causes") or []
            j.named = r.get("named") or []
            env = j.outcome == DIED and r.get("env") == MACHINE_STOP
            j.env_deaths += int(env)
            j.state = QUEUED if j.outcome == DIED and (env or j.attempts - j.env_deaths < MAX_ATTEMPTS) else DONE
        elif ev == "canceled":
            j.state, j.why = CANCELED, r.get("why", "")
            if r.get("stale"):              # F265 R3: cancelled while stale, so its place passes on (`submit`)
                j.stale = [str(x) for x in r["stale"]]
        elif ev == "repinned" and r.get("at_head"):
            j.at_head = r["at_head"]        # CL-673, CL-861: a run starts at the tip as of its start
        elif ev == "staled":                # F265 / CL-1001
            j.stale = [str(x) for x in r.get("rows") or []]
        elif ev == "unstaled":
            j.stale = []

        elif ev == "reported":
            j.reported = True
        elif ev == "noticed":
            j.noticed = True
    return jobs


def active_for(jobs: Dict[str, Job], cluster: str) -> Optional[Job]:
    return next((j for j in jobs.values() if j.cluster == cluster and j.state in ACTIVE), None)


def preflight_failures(verdict: dict) -> List[str]:
    """The checks that already fail from a verify run without tests or gates. T reads
    NOT RUN there, by design, so it is left out unless nothing reaches the cluster's files."""
    out = []
    for k, (ok, why) in (verdict.get("checks") or {}).items():
        if ok or (k == "T" and "NOT RUN" in str(why)):
            continue
        out.append(f"{k}: {why}")
    return out or [m for m in verdict.get("missing") or [] if not verdict.get("checks")]


def submit(path, *, cluster: str, session: str, owner: Optional[str], state: Optional[str],
           at_head: str, t: str, preflight: Iterable[str], hand: Optional[str] = None,
           explicit_at: bool = False) -> dict:
    """Queue the owner's close, or refuse and write nothing. `hand` (CL-668) is the board hand it closes;
    `explicit_at` (CL-861) records that the owner named the commit, so the runner keeps it."""
    from adaptive_apex.governance.locked_append import pair_lock
    if owner != session:
        raise QueueRefused(f"{cluster} is owned by {owner or 'nobody'}, not {session}: "
                           "the owning session closes its own assignment")
    if state != "OPEN":
        raise QueueRefused(f"{cluster} has no OPEN assignment to close (it reads {state})")
    bad = list(preflight)
    if bad:
        raise QueueRefused(f"{cluster} would fail its close now, nothing queued, so fix these while "
                           "this session has its context:\n  " + "\n  ".join(bad))
    with pair_lock(str(path)):
        jobs = fold(read(path))
        cur = active_for(jobs, cluster)
        if cur is not None:
            raise QueueRefused(f"{cluster} is already {cur.state} as {cur.id}")
        jid = f"{cluster.split('-')[0]}-{t.replace(':', '').replace('-', '')}-{len(jobs) + 1}"
        row = {"event": "submitted", "id": jid, "cluster": cluster, "session": session, "at_head": at_head, "t": t}
        kept = kept_place(jobs, cluster)                # F265 / CL-1001 R3
        if kept:
            row["place_of"] = kept
        if hand:
            row["hand"] = hand
        if explicit_at:
            row["explicit_at"] = True
        return write(path, row)


def kept_place(jobs: Dict[str, Job], cluster: str) -> Optional[str]:
    """Pure (F265 / CL-1001 R3, R-CL1001-1 option A, PROVISIONAL). The id of the close whose queue place a new
    submit for `cluster` keeps, or None. Only the cluster's NEWEST close passes a place on, only when it was
    CANCELED while stale (its rows open, `cancel`), and only once: a cancel for any other reason, or a place
    already taken, gives none. Why: a stale close is cancelled because its rows joined after it was queued, not
    because its owner's work was late, so the hand's successor should not wait a fresh queue (step 1 measured a
    median of 84 h)."""
    mine = [j for j in jobs.values() if j.cluster == cluster]
    if not mine:
        return None
    newest = max(mine, key=lambda j: j.submitted or "")
    if newest.state != CANCELED or not newest.stale:
        return None
    if any(j.place_of == newest.id for j in jobs.values()):
        return None
    return newest.id


def place_t(jobs: Dict[str, Job], job: Job) -> str:
    """The submit time `job` is ordered by: its own, or, along `place_of`, the first close whose place it keeps."""
    seen, j = {job.id}, job
    while j.place_of and j.place_of in jobs and j.place_of not in seen:
        seen.add(j.place_of)
        j = jobs[j.place_of]
    return j.submitted or ""


def cancel_refusal(job: Optional[Job], open_now: Optional[Sequence[str]],
                   disputed: Optional[Sequence[str]]) -> Optional[str]:
    """Pure (F265 / CL-1001 R4, R-CL1001-1 option A, PROVISIONAL). Why `job` may not be cancelled, or None.
    `open_now` is the cluster's open rows read now in BOTH copies of the register (None: unread); `disputed` the
    lines naming its rows the two copies disagree on (None: unread). A close is a STALE cancel when the runner
    staled it or its rows read open now; that cancel is refused on an unread or disputed register (the
    dispatcher's DISPUTED rule, CL-890: a row that may really be folded is no reason to lose a place), and when its
    rows have since been folded (it starts in its turn). Any other cancel of a QUEUED close stands, as before."""
    if job is None or job.state != QUEUED:
        return f"{job.id if job else 'that close'} is {job.state if job else 'unknown'}; only a QUEUED close can be canceled"
    if not (job.stale or open_now):
        return None
    if open_now is None or disputed is None:
        return (f"{job.id} is stale ({', '.join('CL-' + r for r in job.stale)}) and the register's two copies could "
                "not be read: a stale close is never cancelled on one reading (R-CL1001-1 R4)")
    if disputed:
        return (f"{job.id}: the register's two copies disagree on its rows ({'; '.join(disputed)}): never cancelled "
                "while they disagree, settle the copies first (R-CL1001-1 R4, CL-890)")
    if not open_now:
        return (f"{job.id}: its rows are folded now, so it is no longer stale and starts in its turn "
                "(the runner writes `unstaled`)")
    return None


def cancel(path, *, job_id: str, by: str, why: str, t: str, open_now: Optional[Sequence[str]],
           disputed: Optional[Sequence[str]]) -> dict:
    """Cancel QUEUED close `job_id`, or refuse (`QueueRefused`, `cancel_refusal`) and write nothing. A stale
    cancel's row carries the rows read open now (`stale`), which is what lets its successor keep its place."""
    from adaptive_apex.governance.locked_append import pair_lock
    with pair_lock(str(path)):
        job = fold(read(path)).get(job_id)
        bad = cancel_refusal(job, open_now, disputed)
        if bad:
            raise QueueRefused(bad)
        row = {"event": "canceled", "id": job.id, "by": by, "why": why, "t": t}
        rows = open_now if open_now else (job.stale if open_now is None else [])
        if rows:
            row["stale"] = sorted({str(r).replace("CL-", "") for r in rows}, key=lambda s: (len(s), s))
        return write(path, row)


_VERDICTS: Tuple[Tuple[str, str], ...] =((r"^CLOSED ", CLOSED), (r"^NOT CLOSED", NOT_CLOSED),
                                          (r"^ALREADY ", ALREADY), (r"^REFUSED", REFUSED))


def fit_line(line: str, room: int = LINE_ROOM, tail: int = LINE_TAIL) -> str:
    """One failing check's line as the record keeps it (CL-689): whole when it fits `room`; otherwise its
    head, a marker naming how many characters the output file still holds, and its last `tail` characters.
    Never cut silently, and never cut away the end, where G names the gates that blocked the close."""
    if len(line) <= room:
        return line
    head = room - tail
    return f"{line[:head]} [... {len(line) - room} characters more in the output file ...] {line[-tail:]}"


def read_outcome(text: str) -> Tuple[str, List[str]]:
    """(outcome, the lines a reader acts on) from a close's own output. The header and every failing
    check; DIED when the close printed no verdict, whatever its exit code said."""
    keep = [fit_line(ln.strip()) for ln in text.splitlines()
            if ln.startswith("HANDOFF CHECK ") or ln.startswith("  BAD ") or re.match(r"^(NOT CLOSED|REFUSED)", ln)]
    for rx, word in _VERDICTS:
        if re.search(rx, text, re.M):
            return word, keep
    return DIED, keep


def read_named(text: str) -> List[dict]:
    """F347 / CL-1463: the NAMED RED lines a close printed (`t_three_point.parse`); [] when it printed none."""
    from adaptive_apex.governance import t_three_point as TP
    return TP.parse(text)


def submitted_point(rows: Iterable[dict], job_id: str) -> Optional[Tuple[str, str]]:
    """F347 / CL-1463 (R-CL1463-1 W3): (the commit, the instant) the SESSION submitted for `job_id`: the original
    `submitted` row's own `at_head` and `t`, never a `repinned` tip (CL-861), and for a ruled re-run (CL-611) the
    original close's, since the re-run's own row is the runner's act, not the session's. None when the record
    carries no such row."""
    subs = {r.get("id"): r for r in rows if r.get("event") == "submitted"}
    seen = set()
    r = subs.get(job_id)
    while r is not None and r.get("rerun_of"):
        if r.get("id") in seen:
            return None                     # a loop in the record is not a submit
        seen.add(r.get("id"))
        r = subs.get(r.get("rerun_of"))     # an original missing from the record: None, the close fails closed
    if r is None or not r.get("at_head"):
        return None
    return str(r["at_head"]), str(r.get("t") or "")


def read_causes(text: str) -> List[dict]:
    """The RED CAUSE lines a close printed (`red_cause.parse`); [] when it printed none."""
    from adaptive_apex.governance import red_cause as RC
    return RC.parse(text)


def _machine_stop(job: Job, boot_time: Optional[float]) -> Optional[str]:
    """CL-861: `MACHINE_STOP` when the run's own process was created before the machine's last boot, so it cannot
    have outlived that boot; else None. Proven from two recorded facts, never guessed from timing: a run with no
    `create_time` on its row, or no boot time read, is not labelled."""
    try:
        if boot_time is not None and job.create_time is not None and float(job.create_time) < float(boot_time):
            return MACHINE_STOP
    except (TypeError, ValueError):
        pass
    return None


#: F265 / CL-1001: how often the runner re-reads the register for a waiting close's open rows. The read costs
#: 6-12 s (measured 2026-11-30, `dispatcher.open_rows_now`, twice on the live vault), and a close waits hours to
#: days (the queue drains about 2 a day), so a row folded is noticed well inside one close's wait. Chosen a priori,
#: equal to `RERUN_CHECK_S`, the runner's other slow re-read.
STALE_CHECK_S = 1800


def stale_rows(job: Job, open_of: Callable[[str], Optional[Sequence[str]]]) -> Optional[List[str]]:
    """Pure (F265 / CL-1001). The cluster's rows OPEN now (`open_of(cluster)`), sorted, [] when none; None when
    the register could not be read. Unread is never read as stale: the close then runs as before, and its own R
    check decides. A close passes R only with every row folded, and `submit` refuses one whose cheap checks fail,
    so a row open here joined (or was reopened) after the submit, and this close is certain to fail R."""
    rows = open_of(job.cluster)
    if rows is None:
        return None
    return sorted({str(r).replace("CL-", "") for r in rows}, key=lambda s: (len(s), s))


def tick(path, *, alive: Callable[[Job], bool], start: Callable[[Job], dict],
         read_output: Callable[[Job], str], now: Callable[[], str], cap: Optional[int] = None,
         cleanup: Optional[Callable[[Job], None]] = None, boot_time: Optional[float] = None,
         open_of: Optional[Callable[[str], Optional[Sequence[str]]]] = None) -> List[Job]:
    """One pass of the runner: settle every RUNNING close whose process has gone, then start
    the oldest QUEUED ones up to `cap`. Returns the jobs still active. `cleanup` removes a settled
    close's clean tree (F140 / CL-599), after its row is written, so a failed removal loses no verdict.
    `boot_time` (CL-861) is the machine's last boot, read by the caller: a DIED run whose process predates it
    carries `env: MACHINE_STOP` and is queued again (`fold`). A verdict is never relabelled (R-F91-7).

    STALE (F265 / CL-1001): `open_of` (cluster -> its OPEN rows now, None unread) is asked for each QUEUED close
    as its turn comes. One with open rows is SKIPPED, not started and not canceled: it would spend a run slot on a
    certain R failure. The first time (or when its rows change) a `staled` row names them, so the record shows why
    it waits; when its rows are folded an `unstaled` row is written and it starts in its turn, at the tip (CL-673).
    A skipped close keeps no slot, so the closes behind it start. Returned active excludes a close skipped this
    pass, so a runner holding only stale closes stops, and the next submit, wait or start starts it again (the tool's
    docstring; `status` and `report` are reads and start none, F296 / CL-1286).
    Cancelling a stale close is NOT done here: under R-CL1001-1 option A (PROVISIONAL) it is a named operator's act
    by `cancel`, refused on a disputed register, and the successor keeps its place (`place_t`). None: no check."""
    jobs = fold(read(path))
    for j in jobs.values():
        if j.state == RUNNING and not alive(j):
            text = read_output(j)
            outcome, lines = read_outcome(text)
            row = {"event": "finished", "id": j.id, "outcome": outcome, "lines": lines,
                   "causes": read_causes(text), "attempt": j.attempts, "t": now()}
            named = read_named(text)
            if named:
                row["named"] = named
            env = _machine_stop(j, boot_time) if outcome == DIED else None
            if env:
                row["env"], row["boot_time"] = env, float(boot_time)
            write(path, row)
            if cleanup is not None and j.tree:
                cleanup(j)
    rows = read(path)
    jobs = fold(rows)
    if cap is None:
        cap = slots(rows, now())          # F257 / CL-946: trial E, bounded by itself
    running = sum(j.state == RUNNING for j in jobs.values())
    skipped = set()
    for j in sorted((x for x in jobs.values() if x.state == QUEUED),       # F265 R3: a kept place
                    key=lambda x: (place_t(jobs, x), x.submitted or "")):
        if running >= cap:
            break
        if open_of is not None:                     # F265 / CL-1001
            rows = stale_rows(j, open_of)
            if rows:
                if rows != j.stale:
                    write(path, {"event": "staled", "id": j.id, "rows": rows, "t": now()})
                skipped.add(j.id)
                continue
            if rows is not None and j.stale:
                write(path, {"event": "unstaled", "id": j.id, "t": now()})
        write(path, {"event": "started", "id": j.id, **start(j), "concurrent": running + 1, "t": now()})
        running += 1
    return [j for j in fold(read(path)).values() if j.state in ACTIVE and j.id not in skipped]


# ------------------------------------------------------------------ CL-611: the ruled re-run
#: RULED by Hussain 2026-11-10 at prod-6c's terminal ("yes", "for both"; ledger addendum 1110), from
#: research/R-CL599-close-results-reach.md section 6: a NOT CLOSED close whose every red is PEER or ENV is re-queued
#: ONCE, re-pinned to the current head, when each red's cause has cleared. It amends addendum 773's owner-only
#: submit for this case only. The labels which may re-run:
RERUN_LABELS = ("PEER", "ENV")
#: The checks whose reds carry causes. A close that failed any other check (rows, board, addendum, leftovers,
#: hand-off) is the owner's to finish and is never re-run.
RERUN_CHECKS = ("T", "G")
#: How long after a close finished the runner keeps looking for its causes to clear. A priori: three days covers a
#: peer's fix landing over a weekend; past it, the owner resubmits by hand as before (R-CL611-1).
RERUN_WINDOW_S = 72 * 3600
#: How often the runner re-reads one close's causes. A priori: a probe is about 20 s a red, and a peer's fix lands
#: on the scale of hours, so every half hour bounds the cost (R-CL611-2).
RERUN_CHECK_S = 1800


def _epoch(t: Optional[str]) -> Optional[float]:
    import datetime as _dt
    try:
        return _dt.datetime.strptime(str(t), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc).timestamp()
    except (TypeError, ValueError):
        return None


def rerun_eligible(job: Job, jobs: Dict[str, Job], now: float) -> Tuple[bool, str]:
    """Whether `job` may be re-run by the runner, by the ruled conditions; (False, why) otherwise. Pure: `now` is
    passed in. The causes clearing is the caller's to test (it runs probes)."""
    if job.state != DONE or job.outcome != NOT_CLOSED:
        return False, "only a NOT CLOSED close is re-run"
    if job.rerun_of:
        return False, "a re-run is never re-run"
    if any(j.rerun_of == job.id for j in jobs.values()):
        return False, "already re-run once"
    if any(j.cluster == job.cluster and j.submitted > job.submitted for j in jobs.values() if j.id != job.id):
        return False, "the cluster was submitted again since"
    t = _epoch(job.finished)
    if t is None or now - t > RERUN_WINDOW_S:
        return False, "outside the re-run window"
    bad = sorted({ln.split()[1] for ln in job.lines if ln.startswith("BAD ") and len(ln.split()) > 1})
    if not bad or any(b not in RERUN_CHECKS for b in bad):
        return False, f"failing checks {bad} are not only the tests and the gates"
    if not job.causes:
        return False, "no red carries a cause"
    other = sorted({str(c.get("label")) for c in job.causes} - set(RERUN_LABELS))
    if other:
        return False, f"a red reads {', '.join(other)}: the owner's to act on"
    return True, ""


def pending_reruns(jobs: Dict[str, Job], now: float) -> List[Job]:
    return [j for j in jobs.values() if rerun_eligible(j, jobs, now)[0]]


def rerun(path, job: Job, *, head: str, t: str) -> dict:
    """Queue the one re-run of `job`, pinned to `head`, as the runner's act under the CL-611 ruling."""
    from adaptive_apex.governance.locked_append import pair_lock
    with pair_lock(str(path)):
        jobs = fold(read(path))
        ok, why = rerun_eligible(job, jobs, _epoch(t) or 0.0)
        if not ok:
            raise QueueRefused(f"{job.id} is not re-run: {why}")
        jid = f"{job.cluster.split('-')[0]}-{t.replace(':', '').replace('-', '')}-{len(jobs) + 1}"
        row = {"event": "submitted", "id": jid, "cluster": job.cluster, "session": job.session,
               "at_head": head, "t": t, "rerun_of": job.id, "by": "runner (CL-611, addendum 1110)"}
        if job.hand:
            row["hand"] = job.hand          # CL-668: a re-run closes the hand its original closed
        return write(path, row)


def report_lines(job: Job) -> List[str]:
    """What the assistant relays for one finished close."""
    head = (f"{job.outcome} {job.cluster} (owner {job.session}, {job.id}, run {job.attempts}"
            + (f", the ruled re-run of {job.rerun_of}" if job.rerun_of else "") + ")")
    if job.outcome in (CLOSED, ALREADY):
        return [head]
    tail = {NOT_CLOSED: "the assignment stays OPEN: hand this back to the owner",
            REFUSED: "the close refused itself: read the line above",
            DIED: f"died with no verdict in {job.attempts} runs: read the output, then resubmit"}.get(job.outcome, "")
    causes = [f"  cause {_cause_summary(c)}" for c in job.causes]
    return [head, *[f"  {ln}" for ln in job.lines], *causes, f"  output: {job.output}", f"  {tail}"]


def _cause_summary(c: dict) -> str:
    from adaptive_apex.governance import red_cause as RC
    return RC.summary(c)


def unnoticed(jobs: Dict[str, Job]) -> List[Job]:
    """Finished closes no waiter has yet been woken for and no one has relayed (F140 / CL-599)."""
    return [j for j in jobs.values() if j.state == DONE and not j.reported and not j.noticed]


def session_lines(jobs: Dict[str, Job], session: Optional[str], limit: int = 6) -> List[str]:
    """One short line per close a session should know of at its start: running, or ended and not yet relayed."""
    out = []
    for j in jobs.values():
        if session and j.session != session:
            continue
        if j.state in ACTIVE:
            out.append(f"CLOSE QUEUE: {j.cluster} {j.state} ({j.id})")
        elif j.state == DONE and not j.reported:
            out.append(f"CLOSE QUEUE: {j.cluster} {j.outcome}; `tools/close_queue.py status` has the failing checks")
    return out[-limit:]


# ------------------------------------------------------------------ F257 / CL-946: the wait, measured and told (O6)
#: THE GAP (R3). The queue serves closes more slowly than they arrive (CL-946), and nothing in it measured the
#: lag or told a submitter how long the wait was: `submit` said QUEUED and `status` listed jobs, so a session
#: cleared expecting a verdict that came back days later (median 74 h on finish day 2026-11-20). Four research
#: cycles found no change to the queue that cuts the lag on this machine (research/R-CL946-close-queue-backlog.md
#: sections 7, 15, 24, 29); option O6, telling the wait, touches no ruling and moves no hour (section 1).
#: WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE: it reads the queue's OWN recent service rate from the record, so
#: the figure moves with the queue (a third slot, a cured timeout, a quiet week) with no number to re-tune, and it
#: says how the figure has erred on this record (research/R-CL946-O6-wait-figures.md), so it is read as a rate.
#: How far back the service and arrival rates are read. Chosen a priori: one week holds a weekday-and-weekend cycle,
#: and the queue's rate moved within a fortnight (trial E, section 15). Its error on the record is in the note.
WAIT_WINDOW_DAYS = 7


def _verdict_ends(rows: Iterable[dict]) -> List[Tuple[str, str]]:
    """(job id, time) for every `finished` row that ended a job: a verdict, or the last death `fold` allows. A run a
    machine stop ended, or a death with runs left, puts the job back in the queue and ends nothing."""
    attempts: Dict[str, int] = {}
    env: Dict[str, int] = {}
    out = []
    for r in rows:
        ev, jid = r.get("event"), r.get("id")
        if ev == "started":
            attempts[jid] = attempts.get(jid, 0) + 1
        elif ev == "finished":
            if r.get("outcome") == DIED:
                if r.get("env") == MACHINE_STOP:
                    env[jid] = env.get(jid, 0) + 1
                    continue
                if attempts.get(jid, 0) - env.get(jid, 0) < MAX_ATTEMPTS:
                    continue
            out.append((jid, r.get("t", "")))
    return out


def wait_figures(rows: Iterable[dict], *, now_t: str, job_id: Optional[str] = None,
                 window_days: int = WAIT_WINDOW_DAYS) -> dict:
    """Pure (S8: `now_t` is passed in). What the record says about the wait, for `job_id` or for a close submitted
    now. `ahead`: closes that start before it (QUEUED, in `tick`'s order, less those held as stale, which `tick`
    skips); `running`; `slots`; `ended_per_day` and `submitted_per_day` over the last `window_days`; `median_lag_h`,
    submit to end, of the closes that ended in the window; `oldest_h`, the longest a QUEUED close has waited;
    `estimate_days` = (running + ahead + 1) / ended_per_day, None when nothing ended in the window. The estimate
    is the queue's recent rate applied to its depth, not a promise: deaths, cancels and stale skips move it."""
    rows = list(rows)
    jobs = fold(rows)
    now = _epoch(now_t)
    since = now - window_days * 86400 if now is not None else None
    queued = sorted((j for j in jobs.values() if j.state == QUEUED),
                    key=lambda x: (place_t(jobs, x), x.submitted or ""))
    me = jobs.get(job_id) if job_id else None
    before = queued
    if me is not None and me.state == QUEUED:
        before = queued[:next(i for i, j in enumerate(queued) if j.id == me.id)]
    ahead = sum(1 for j in before if not j.stale)
    held = sum(1 for j in before if j.stale)
    running = sum(1 for j in jobs.values() if j.state == RUNNING)
    ends = [(jid, t) for jid, t in _verdict_ends(rows)
            if since is not None and (_epoch(t) or 0) >= since]
    lags = []
    for jid, t in ends:
        a, b = _epoch(jobs[jid].submitted) if jid in jobs else None, _epoch(t)
        if a is not None and b is not None:
            lags.append((b - a) / 3600)
    subs = sum(1 for r in rows if r.get("event") == "submitted" and since is not None
               and (_epoch(r.get("t")) or 0) >= since)
    rate = len(ends) / window_days
    ages = [(now - _epoch(j.submitted)) / 3600 for j in queued if now is not None and _epoch(j.submitted) is not None]
    lags.sort()
    med = None
    if lags:
        n = len(lags)
        med = lags[n // 2] if n % 2 else (lags[n // 2 - 1] + lags[n // 2]) / 2
    if me is not None and me.state == RUNNING:
        est = None
    else:
        est = (running + ahead + 1) / rate if rate > 0 else None
    return {"job": job_id, "state": me.state if me is not None else None, "ahead": ahead, "held_stale": held,
            "running": running, "slots": slots(rows, now_t), "window_days": window_days,
            "ended": len(ends), "ended_per_day": rate, "submitted_per_day": subs / window_days,
            "median_lag_h": med, "oldest_h": max(ages) if ages else None, "estimate_days": est}


def wait_lines(fig: dict) -> List[str]:
    """The wait, told: depth, the queue's own recent rates, and the estimate stated as a rate, never a promise."""
    w = fig["window_days"]
    out = [f"WAIT: {fig['ahead']} close(s) start before this one"
           + (f" ({fig['held_stale']} more held as stale are skipped)" if fig["held_stale"] else "")
           + f"; {fig['running']} running of {fig['slots']} slots."]
    rate = (f"over the last {w} days the queue ended {fig['ended_per_day']:.1f} closes a day and took "
            f"{fig['submitted_per_day']:.1f} a day")
    if fig["median_lag_h"] is not None:
        rate += f"; a close that ended waited {fig['median_lag_h']:.0f} h from submit, at the median"
    out.append("  " + rate + ".")
    if fig["oldest_h"] is not None:
        out.append(f"  the oldest close still waiting was submitted {fig['oldest_h'] / 24:.1f} days ago.")
    if fig["state"] == RUNNING:
        out.append("  this close is running now.")
    elif fig["estimate_days"] is None:
        out.append("  no close ended in the window, so no rate: the wait cannot be estimated from the record.")
    else:
        out.append(f"  at that rate its verdict is about {fig['estimate_days']:.1f} days away. That is the recent "
                   "rate applied to the depth, NOT a promise: deaths, cancels, stale skips and the rate's own drift "
                   "move it.")
    return out
