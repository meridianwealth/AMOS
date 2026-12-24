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


# ------------------------------------------------------------------ one PROBE's phases (F345 / CL-1540 O4)
# R-CL1540 (RULED, ledger addendum 2047): before any per-probe bound is proposed, a week of closes says where an
# hour-long red-cause probe's time goes. Each probe `red_cause_probe.default_probe` runs, when the close threads a
# clock, prints ONE line of its phases, in seconds, made by `probe_line` and read by `read_probes`:
#
#     probe phases: at 1a2b3c4d5e absent=0.1 worktree=10.0 vault=3.0 pytest=45.0 node=2.0 vault_release=0.5
#     removal=4.0 total=64.6 result=red node=tests/test_x.py::test_y
#
# (one line in the file). The phases, in the order a probe runs them:
#   absent         the commit's own blob read for the node (CL-1348), before any worktree
#   worktree       `HeadWorktree` made: git worktree add, checkout-index, the junctions
#   vault          the saved vault copy made (`vault_path.gate_environment`)
#   pytest         the pytest subprocess, launch to exit, as the probe waited on it
#   node           the node's OWN setup, call and teardown, as pytest reported them (`--durations=0`)
#   vault_release  the vault copy removed
#   removal        the worktree removed (junctions first)
#   total          the probe, first phase to last, as one reading of the clock
# The reader derives `start` = pytest - node: the interpreter, the imports, the conftest and collection, which is
# what "pytest start" names in the ruling. A phase the probe never reached (the worktree could not be made; the run
# raised) is ABSENT from the line and reads as not read, never 0. The line is a report: no verdict reads it.
PROBE_KEYS = ("absent", "worktree", "vault", "pytest", "node", "vault_release", "removal", "total")
#: The phases `probe_total` reports, in run order, `start` derived; `total` is reported apart.
PROBE_PHASES = ("absent", "worktree", "vault", "start", "node", "vault_release", "removal")
#: Their plain names, for the tool.
PROBE_NAMES = {"absent": "absence check", "worktree": "worktree made", "vault": "vault copy",
               "start": "pytest start", "node": "the node", "vault_release": "vault release",
               "removal": "worktree removal", "pytest": "pytest", "total": "total"}
PROBE = re.compile(r"^\s*probe phases: at (?P<code>\S+)(?P<kv>(?: [a-z_]+=\d+(?:\.\d+)?)*) "
                   r"result=(?P<result>.+?) node=(?P<node>.+?)\s*$", re.M)


def probe_line(code: str, seconds: Dict[str, float], result: str, node: str) -> str:
    """The one line a timed probe prints. Its writer (`red_cause_probe.default_probe`) and `read_probes` share
    it, so the two cannot drift apart. Refuses a phase its reader does not know, and a newline anywhere."""
    bad = [k for k in seconds if k not in PROBE_KEYS]
    if bad:
        raise ValueError(f"a probe phase is one of {PROBE_KEYS}, not {bad}")
    if "\n" in node or "\n" in result or " node=" in result:
        raise ValueError(f"a probe line's result and node may not hold a newline or ' node=': {result!r} {node!r}")
    kv = "".join(f" {k}={seconds[k]:.1f}" for k in PROBE_KEYS if seconds.get(k) is not None)
    return f"  probe phases: at {str(code)[:10]}{kv} result={result} node={node}"


def read_probes(text: str) -> List[dict]:
    """Every probe line in a close's output, in order: {code, result, node, seconds: {phase: s}}, with `start`
    (pytest less the node) added when both are read."""
    out: List[dict] = []
    for m in PROBE.finditer(text or ""):
        sec: Dict[str, float] = {}
        for tok in m.group("kv").split():
            k, _, v = tok.partition("=")
            sec[k] = float(v)
        if "pytest" in sec and "node" in sec:
            sec["start"] = round(max(0.0, sec["pytest"] - sec["node"]), 1)
        out.append({"code": m.group("code"), "result": m.group("result"), "node": m.group("node"), "seconds": sec})
    return out


def _median(xs: List[float]) -> float:
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def probe_total(probes) -> dict:
    """Many probes added up, each phase over the probes that READ it, never filled with 0.

    {"probes": n, "by_result": {result: n}, "total_seconds": sum of the probes' totals,
     "phases": {phase: {"read": n, "seconds": sum or None, "median": m or None, "max": x or None,
                        "share": seconds / the totals OF THE PROBES THAT READ IT, or None}}}

    The share is over the same probes as its numerator, so a phase read on a few probes is never divided by the
    time of probes that could not say."""
    probes = list(probes)
    by_result: Dict[str, int] = {}
    for p in probes:
        by_result[p["result"]] = by_result.get(p["result"], 0) + 1
    phases = {}
    for k in PROBE_PHASES:
        have = [p["seconds"] for p in probes if k in p["seconds"]]
        vals = [s[k] for s in have]
        denom = sum(s.get("total", 0.0) for s in have)
        phases[k] = {"read": len(vals), "seconds": sum(vals) if vals else None,
                     "median": _median(vals) if vals else None, "max": max(vals) if vals else None,
                     "share": (sum(vals) / denom) if vals and denom > 0 else None}
    return {"probes": len(probes), "by_result": by_result, "phases": phases,
            "total_seconds": sum(p["seconds"].get("total", 0.0) for p in probes)}
