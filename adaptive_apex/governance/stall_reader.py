r"""THE STALL READER — the coordinator's duty 2, CATCH STALLS FIRST, as code with no model (F149 / CL-616
role 2; research/R-CL616-role-2-coordinator.md sections 10.2 and 10.3; the duties ratified by Hussain, "yes",
ledger da39e9b5, and the role ruled whole at a8038cde).

THE GAP. A hand that has gone silent, or a close running past its usual time, was noticed by Hussain:
25 status chases in 24 days (section 10.5, S3). The nightly already reads STALL, but in RUN DAYS
(`adaptive_apex/health/assignment_health.py`, `STALL_DAYS = 3`, R-F91-1). A hand silent since this morning
is invisible to it until the third night. This reader answers the same question in HOURS, from the records
that carry a time, whenever the coordinator acts. It does not replace the nightly, and it writes nothing.

FOUR READINGS, one line per SESSION or per job
==============================================
  STOPPED_HOLDER a session holding OPEN hands that the session registry does not read as running: the work
                 is held by nobody. (Measured 2026-11-13: 21 hands under eleven prod-* names from before the
                 A1..A9 renaming, addendum 1004.) Only when the registry was read.
  SILENT_HAND    a RUNNING session holding OPEN hands that has left no activity for longer than the
                 history threshold. ACTIVITY is any timed record by that session: a commit carrying its
                 `Commit-Session` trailer, a row on the builder progress log (F148), or a close-queue event
                 it submitted. Board events carry only a date, so a hand's own time is its date's midnight
                 UTC. The newest progress line is attached: a hand waiting on a ruling reads as silent here,
                 and the coordinator (who carries the ruling) reads why.
  LATE_CLOSE     a close-queue job not yet finished, older than the history threshold of FINISHED jobs'
                 submit-to-finish times.
  BOUND_NO_HAND  a session whose newest board record is a binding to an engineering tree, which holds no
                 OPEN hand, and which the session registry reads LIVE (or UNREAD, said so).

THRESHOLDS FROM EACH RECORD'S OWN HISTORY (duty 2's words), never a guess: the `QUANTILE` of the record's
own past intervals, printed with its n. SILENT_HAND's history is the gaps between consecutive activity events
of the same session while it held an open hand; LATE_CLOSE's is finished jobs' durations. With no history,
the reading says so and flags nothing: an absent threshold is not a threshold of zero.

QUANTILE = 0.90, derived the same way as the nightly's N (R-F91-1: "p90 68.2 h" of the gaps between commits
naming the same cluster), so the two readers share one rule at two resolutions.

DETERMINISM: `now` is threaded in as epoch seconds; the core reads no clock and no file. `load` and the CLI
(`tools/stall_reader.py`) read the records once, at the edge.
"""
from __future__ import annotations

import datetime as _dt
import json
import math
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from adaptive_apex.governance import git_env

QUANTILE = 0.90          # R-F91-1's rule (see the docstring)
KINDS = ("SILENT_HAND", "STOPPED_HOLDER", "LATE_CLOSE", "BOUND_NO_HAND")
_SESSION_PREFIX = "adaptive-apex-oneclick-"


@dataclass(frozen=True)
class Activity:
    session: str
    t: float                 # epoch seconds, UTC
    source: str              # "commit" | "progress" | "close"
    ref: str = ""            # the sha, the hand row, or the close id


@dataclass(frozen=True)
class Hand:
    cluster: str
    session: str
    handed_on: str           # YYYY-MM-DD, the board's date
    closed_on: Optional[str] = None


@dataclass(frozen=True)
class CloseJob:
    id: str
    cluster: str
    session: str
    submitted: float
    finished: Optional[float]


@dataclass(frozen=True)
class Threshold:
    seconds: Optional[float]
    n: int
    q: float = QUANTILE

    def text(self) -> str:
        if self.seconds is None:
            return f"no threshold (no history, n={self.n})"
        return f"p{int(round(self.q * 100))} {self.seconds / 3600:.1f} h over n={self.n}"


@dataclass
class Stall:
    kind: str
    session: str
    cluster: str
    silent_s: float
    threshold: Threshold
    detail: str = ""
    extra: Dict[str, str] = field(default_factory=dict)

    def line(self) -> str:
        return (f"{self.kind} {self.session} {self.cluster or '-'}: {self.silent_s / 3600:.1f} h "
                f"({self.threshold.text()}){' - ' + self.detail if self.detail else ''}")


# ----------------------------------------------------------------------------------------------- the core
def norm_session(s: Optional[str]) -> str:
    s = (s or "").strip()
    return s[len(_SESSION_PREFIX):] if s.startswith(_SESSION_PREFIX) else s


def day_start(day: str) -> float:
    """A board date's midnight, UTC, as epoch seconds."""
    return _dt.datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=_dt.timezone.utc).timestamp()


def quantile(xs: Sequence[float], q: float = QUANTILE) -> Threshold:
    """The q-quantile by linear interpolation between order statistics (numpy's default rule)."""
    v = sorted(float(x) for x in xs if x is not None and x >= 0)
    if not v:
        return Threshold(None, 0, q)
    pos = (len(v) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return Threshold(v[lo] + (v[hi] - v[lo]) * (pos - lo), len(v), q)


def _held(h: Hand, t: float) -> bool:
    if t < day_start(h.handed_on):
        return False
    return h.closed_on is None or t < day_start(h.closed_on) + 86400


def activity_gaps(hands: Iterable[Hand], activity: Iterable[Activity]) -> List[float]:
    """Gaps between consecutive activity events of one session while it held at least one hand. Counted
    once per SESSION, never once per hand: a session holding six hands has one stream of work (measured
    2026-11-13: counting per hand gave n=10,340 and a p90 of 2.2 h, every gap repeated by its hands)."""
    hands = list(hands)
    by_s: Dict[str, List[float]] = {}
    for a in activity:
        by_s.setdefault(norm_session(a.session), []).append(a.t)
    gaps: List[float] = []
    for s, ts in by_s.items():
        mine = [h for h in hands if norm_session(h.session) == s]
        held = sorted(set(t for t in ts if any(_held(h, t) for h in mine)))
        gaps += [b - a for a, b in zip(held, held[1:])]
    return gaps


def _stamp(t: float) -> str:
    return _dt.datetime.fromtimestamp(t, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def silent_hands(open_hands: Iterable[Hand], activity: Iterable[Activity], now: float,
                 threshold: Threshold, latest_next: Optional[Dict[str, str]] = None,
                 registry: Optional[Dict[str, str]] = None) -> List[Stall]:
    """One reading per SESSION holding open hands. A session the registry reads as not running reads
    STOPPED_HOLDER (its hands are held by nobody at work), whatever its silence; a running one reads
    SILENT_HAND when its newest activity is older than the threshold."""
    acts = list(activity)
    by_s: Dict[str, List[Hand]] = {}
    for h in open_hands:
        by_s.setdefault(norm_session(h.session), []).append(h)
    out: List[Stall] = []
    for s, hs in sorted(by_s.items()):
        first = min(day_start(h.handed_on) for h in hs)
        mine = [a.t for a in acts if norm_session(a.session) == s and first <= a.t <= now]
        last = max(mine + [max(day_start(h.handed_on) for h in hs)])
        clusters = ", ".join(sorted(h.cluster for h in hs))
        nxt = next(((latest_next or {}).get(h.cluster) for h in hs if (latest_next or {}).get(h.cluster)), "")
        extra = {"next": nxt} if nxt else {}
        when = ("no activity since the newest hand's date" if not mine else f"last activity {_stamp(last)}")
        if registry is not None and s not in {norm_session(k) for k in registry}:
            out.append(Stall("STOPPED_HOLDER", s, clusters, now - last, threshold,
                             detail=f"{len(hs)} OPEN hand(s), session not running; {when}", extra=extra))
        elif threshold.seconds is not None and now - last > threshold.seconds:
            out.append(Stall("SILENT_HAND", s, clusters, now - last, threshold,
                             detail=f"{len(hs)} OPEN hand(s); {when}", extra=extra))
    return out


def late_closes(jobs: Iterable[CloseJob], now: float) -> Tuple[List[Stall], Threshold]:
    jobs = list(jobs)
    th = quantile([j.finished - j.submitted for j in jobs if j.finished is not None])
    out: List[Stall] = []
    if th.seconds is not None:
        for j in jobs:
            if j.finished is None and now - j.submitted > th.seconds:
                out.append(Stall("LATE_CLOSE", j.session, j.cluster, now - j.submitted, th, detail=j.id))
    return out, th


def bound_no_hand(bound: Dict[str, str], open_hands: Iterable[Hand],
                  registry: Optional[Dict[str, str]], now: float) -> List[Stall]:
    """`bound`: session -> its tree, for sessions whose newest board record binds them to engineering.
    `registry`: session -> LIVE | UNREAD (absent = not running); None means the registry was not read."""
    holding = {norm_session(h.session) for h in open_hands}
    out: List[Stall] = []
    for s, tree in sorted(bound.items()):
        if norm_session(s) in holding:
            continue
        state = None if registry is None else registry.get(s)
        if registry is not None and state is None:
            continue                                   # not running: a free tree, not an idle session
        out.append(Stall("BOUND_NO_HAND", s, "", 0.0, Threshold(None, 0),
                         detail=f"bound to {tree}, holds no OPEN hand"
                                + ("" if state == "LIVE" else " (liveness UNREAD)" if state else
                                   " (registry not read)")))
    return out


def read_all(*, hands: Sequence[Hand], activity: Sequence[Activity], jobs: Sequence[CloseJob],
             bound: Dict[str, str], registry: Optional[Dict[str, str]], now: float,
             latest_next: Optional[Dict[str, str]] = None) -> dict:
    """Every reading, with the thresholds and their n. Pure."""
    open_hands = [h for h in hands if h.closed_on is None]
    hand_th = quantile(activity_gaps(hands, activity))
    closes, close_th = late_closes(jobs, now)
    stalls = (silent_hands(open_hands, activity, now, hand_th, latest_next, registry) + closes
              + bound_no_hand(bound, open_hands, registry, now))
    return {"stalls": stalls, "hand_threshold": hand_th, "close_threshold": close_th,
            "open_hands": len(open_hands)}


# ----------------------------------------------------------------------------------------- the edge (I/O)
def _iso(t: str) -> Optional[float]:
    try:
        return _dt.datetime.fromisoformat(str(t).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def board_hands(events: Iterable[dict]) -> List[Hand]:
    from adaptive_apex.governance import assignments as AS
    out = []
    for cluster, hist in AS.fold(events).items():
        for a in hist:
            if a.state == "WITHDRAWN":
                continue
            out.append(Hand(cluster, a.session, a.handed_on,
                            a.closed_on if a.state == "CLOSED" else None))
    return out


def board_bound(events: Iterable[dict]) -> Dict[str, str]:
    """session -> tree, where the session's newest bound/unbound record is an engineering binding."""
    last: Dict[str, dict] = {}
    for e in events:
        if e.get("event") in ("bound", "unbound") and e.get("session"):
            last[e["session"]] = e
    return {s: e.get("tree", "") for s, e in last.items()
            if e.get("event") == "bound" and e.get("role", "engineering") == "engineering"}


_REC = "\x1e"
_FLD = "\x1f"


def commit_activity(repo: Path, since: str) -> List[Activity]:
    """Every commit since `since` (YYYY-MM-DD) that carries a Commit-Session trailer, on all refs."""
    r = subprocess.run(["git", "log", "--all", f"--since={since} 00:00",
                        f"--format=%H{_FLD}%aI{_FLD}%(trailers:key=Commit-Session,valueonly,separator=,){_REC}"],
                       cwd=str(repo), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=git_env.scrubbed())       # never an inherited GIT_DIR (CL-358)
    out, seen = [], set()
    for rec in r.stdout.split(_REC):
        parts = rec.strip().split(_FLD)
        if len(parts) != 3 or not parts[2].strip() or parts[0] in seen:
            continue
        seen.add(parts[0])
        t = _iso(parts[1])
        if t is not None:
            out.append(Activity(parts[2].strip().split(",")[0], t, "commit", parts[0][:8]))
    return out


def progress_activity(rows: Iterable[dict]) -> Tuple[List[Activity], Dict[str, str]]:
    """Builder-log hand rows (F148) with a time; and each hand's newest `next` line, by cluster."""
    acts, nxt = [], {}
    for r in rows:
        if not str(r.get("row", "")).startswith("H-") or not r.get("on"):
            continue
        t = _iso(f"{r['on']}T{r['at']}") if r.get("at") else None
        if t is not None:
            acts.append(Activity(str(r.get("session", "")), t, "progress", r["row"]))
        if r.get("verb") == "progressed" and r.get("next"):
            nxt[r["row"][2:]] = str(r["next"])
    return acts, nxt


def close_records(rows: Iterable[dict]) -> Tuple[List[CloseJob], List[Activity]]:
    from adaptive_apex.governance import close_queue as CQ
    jobs, acts = [], []
    for j in CQ.fold(rows).values():
        sub = _iso(j.submitted) if j.submitted else None
        if sub is None or j.state == CQ.CANCELED:
            continue
        fin = _iso(j.finished) if getattr(j, "finished", None) else None
        jobs.append(CloseJob(j.id, j.cluster, j.session, sub, fin))
        acts.append(Activity(j.session, sub, "close", j.id))
    return jobs, acts


def _jsonl(p: Path) -> List[dict]:
    out = []
    try:
        with open(p, encoding="utf-8") as fh:
            for ln in fh:
                ln = ln.strip().strip("\x00")
                if ln:
                    try:
                        out.append(json.loads(ln))
                    except ValueError:
                        continue
    except OSError:
        pass
    return out


def load(live: Path, repo: Path, *, since: str, registry: Optional[Dict[str, str]]) -> dict:
    """The inputs of `read_all`, read once from the live records."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.health import fix_loop as FL
    board = _jsonl(Path(live) / AS.STORE_REL / AS.LEDGER_NAME)     # `ledger_path(root)` takes the FOLDER
    prog, nxt = progress_activity(_jsonl(Path(FL.loop_paths(str(Path(live) / "data" / "health"))[1])))
    jobs, close_acts = close_records(_jsonl(Path(live) / CQ.RECORD_REL))
    return {"hands": board_hands(board), "activity": commit_activity(repo, since) + prog + close_acts,
            "jobs": jobs, "bound": board_bound(board), "registry": registry, "latest_next": nxt}
