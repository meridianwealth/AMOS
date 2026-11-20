"""Where a close's hours went: its phase stamps, read back (F237 / CL-891).

A close (`tools/handoff_check.py --close`) prints one UTC stamp when a phase
starts and one when it ends:

      phase: verify started 2026-11-20T02:37:18Z
      phase: T started 2026-11-20T02:37:21Z
      phase: T finished 2026-11-20T02:44:50Z
      phase: G started 2026-11-20T02:44:50Z
      phase: G head started ...

CL-878 stamped `verify` (checks T and G together) and `red cause`. CL-891 adds
T and G apart, and inside them the parts that can each run for hours: T's
re-run of its reds at HEAD, and G's head side, base side and attribution.
This module is the READER. It is pure: text in, phases out, no clock, no file.
`tools/close_phases.py` applies it to the close queue's record.

A stamp is a wall-clock reading, so a phase's seconds are elapsed time, which
is what a close's slot is held for. They are not CPU time, and the seconds on
a `gate ...: GREEN rc 0 in N s` line are not comparable: gates run several at
once, and their sum was 1.55 times the close's whole wall time at the median
(measured, `research/R-CL891-close-phase-split.md`).

THREE READINGS ARE KEPT APART, because each was a way to read a wrong number:

  * a phase with both stamps has `seconds`;
  * a phase STARTED and never finished (the close was killed inside it) has
    `seconds` None and `open` True. Given the time the run ended, `split`
    reports the time it ran AT LEAST, marked as a floor;
  * a phase with NO stamp at all is absent from the result. A close written
    before CL-891 has no T and no G stamp, and that reads `None` (not read),
    never 0.

LIMITS. A phase name is whatever the close printed; a name this module does
not know is carried through, never dropped. Two closes writing one file would
interleave (the queue gives each run its own file). A stamp has one-second
resolution.
"""
from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass
from typing import Dict, List, Optional

#: The stamp line `tools/handoff_check.py` `phase` prints. The name may hold spaces ("red cause", "G head").
STAMP = re.compile(r"^\s*phase: (?P<name>.+?) (?P<edge>started|finished) "
                   r"(?P<t>\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)\s*$", re.M)
STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

#: The phases a close's wall time divides into, in the order they run. `verify` holds T and G and the five cheap
#: checks; `red cause` follows it on a failing close.
TOP = ("verify", "red cause")
#: Inside `verify`.
T, G = "T", "G"
#: Inside T and inside G: the parts that each run long. A part is named "<check> <part>".
T_PARTS = ("T rerun at head",)
G_PARTS = ("G head", "G base", "G attribution")


@dataclass(frozen=True)
class Phase:
    name: str
    started: Optional[str]
    finished: Optional[str]

    @property
    def open(self) -> bool:
        """Started and never finished: the close ended inside it."""
        return self.started is not None and self.finished is None

    @property
    def seconds(self) -> Optional[float]:
        if self.started is None or self.finished is None:
            return None
        return (_ts(self.finished) - _ts(self.started)).total_seconds()


def _ts(s: str) -> _dt.datetime:
    return _dt.datetime.strptime(s, STAMP_FORMAT)


def stamp_line(name: str, edge: str, when: _dt.datetime) -> str:
    """The one line a close prints for a phase edge. The writer (`tools/handoff_check.py`) and this reader share
    it, so the two cannot drift apart."""
    if edge not in ("started", "finished"):
        raise ValueError(f"a phase edge is 'started' or 'finished', not {edge!r}")
    if " started" in name or " finished" in name or "\n" in name:
        raise ValueError(f"a phase name may not hold an edge word or a newline: {name!r}")
    return f"  phase: {name} {edge} {when.strftime(STAMP_FORMAT)}"


def read(text: str) -> List[Phase]:
    """Every phase the output stamps, in the order each first appears. A phase stamped twice (T's re-run can
    happen once only, but a reader must not assume it) is kept as two phases; a `finished` with no `started`
    before it is kept with `started` None, never paired with a later start."""
    out: List[dict] = []
    waiting: Dict[str, dict] = {}
    for m in STAMP.finditer(text or ""):
        name, edge, t = m.group("name"), m.group("edge"), m.group("t")
        if edge == "started":
            row = {"name": name, "started": t, "finished": None}
            out.append(row)
            waiting[name] = row
        elif name in waiting:
            waiting.pop(name)["finished"] = t
        else:
            out.append({"name": name, "started": None, "finished": t})
    return [Phase(**r) for r in out]


def split(text: str, ended: Optional[str] = None) -> dict:
    """One close's time by phase.

    Returns {"seconds": {name: s}, "at_least": {name: s}, "open": {name: started}, "unread": [names],
    "other": {...}}:

      seconds    phases with both stamps (a name stamped twice is summed);
      at_least   phases the close ended inside, when `ended` (the run's end, the queue's `finished` row) is
                 given: a FLOOR, kept out of `seconds`;
      open       every phase started and not finished, with its start: a close still running, or one that
                 ended inside the phase. Named whether or not `ended` is known, so it is never left out;
      unread     of verify, T, G and red cause, those with no stamp at all. A close that never ran G (T failed
                 first) has G unread, and so has every close written before CL-891;
      other      what the stamps leave unexplained, each None unless every term is read:
                   "verify"  verify - T - G   (the five cheap checks, the selection, and anything unstamped)
                   "T"       T - its parts    (the static half and the live run)
                   "G"       G - its parts    (the range, the selection and the reading)
    """
    seconds: Dict[str, float] = {}
    at_least: Dict[str, float] = {}
    still: Dict[str, str] = {}
    phases = read(text)
    for p in phases:
        if p.seconds is not None:
            seconds[p.name] = seconds.get(p.name, 0.0) + p.seconds
        elif p.open:
            still[p.name] = p.started
            if ended is not None:
                at_least[p.name] = (at_least.get(p.name, 0.0)
                                    + max(0.0, (_ts(ended) - _ts(p.started)).total_seconds()))
    stamped = {p.name for p in phases}
    unread = [n for n in TOP[:1] + (T, G) + TOP[1:] if n not in stamped]

    def rest(whole: str, parts) -> Optional[float]:
        if whole not in seconds or whole in still or any(p in still for p in parts):
            return None
        return seconds[whole] - sum(seconds.get(p, 0.0) for p in parts)

    other = {"verify": None if (T not in seconds and G not in seconds) else rest("verify", (T, G)),
             "T": rest(T, T_PARTS), "G": rest(G, G_PARTS)}
    return {"seconds": seconds, "at_least": at_least, "open": still, "unread": unread, "other": other}


def total(splits) -> dict:
    """Many closes added up, WITHOUT mixing closes that can say and closes that cannot: T and G are summed over
    the closes that stamped both (or stamped T and never ran G), and the count of each kind is returned beside
    the sums, so a total over three closes is never read as a total over a hundred."""
    out = {"runs": 0, "split_runs": 0, "unsplit_runs": 0, "killed_inside": {},
           "seconds": {}, "at_least": {}}
    for s in splits:
        out["runs"] += 1
        if T in s["seconds"] or T in s["at_least"]:
            out["split_runs"] += 1
        else:
            out["unsplit_runs"] += 1
        for k, v in s["seconds"].items():
            out["seconds"][k] = out["seconds"].get(k, 0.0) + v
        for k, v in s["at_least"].items():
            out["at_least"][k] = out["at_least"].get(k, 0.0) + v
            out["killed_inside"][k] = out["killed_inside"].get(k, 0) + 1
    return out


def runs(rows) -> List[dict]:
    """The close queue's record (`close_queue.read`), one entry per RUN: {id, cluster, attempt, started, ended,
    outcome, output}. `close_queue.fold` keeps a job's LAST run only; a job that died and ran again has two
    outputs, and each is a close whose hours went somewhere. A run still going has `ended` None."""
    out: List[dict] = []
    cluster: Dict[str, str] = {}
    going: Dict[str, dict] = {}
    count: Dict[str, int] = {}
    for r in rows:
        ev, jid = r.get("event"), r.get("id")
        if ev == "submitted":
            cluster[jid] = r.get("cluster", "")
        elif ev == "started":
            count[jid] = count.get(jid, 0) + 1
            run = {"id": jid, "cluster": cluster.get(jid, ""), "attempt": count[jid], "started": r.get("t"),
                   "ended": None, "outcome": None, "output": r.get("output")}
            out.append(run)
            going[jid] = run
        elif ev == "finished" and jid in going:
            run = going.pop(jid)
            run["ended"], run["outcome"] = r.get("t"), r.get("outcome")
    return out
