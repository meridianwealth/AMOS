"""The batched close, in SHADOW (F257 / CL-946, PROVISIONAL R-CL946-5): what one nightly batch WOULD close.

THE GAP (R3). A close today re-runs its cluster's whole gate selection at its fold head and base and attributes each
red by linear pairs (rulings 937, 990), two close slots around the clock, and 3 of 41 finished closes CLOSED from
11-24 to 12-04 (`research/R-CL946-close-queue-backlog.md` section 30, M1). Nothing reads the ONE full run the
nightly promotion already makes (1079) as a verdict on every queued cluster at once, and nothing names which
commit, and so which cluster, turned a night's NEW red. Without it every close pays for its own full run and its own
attribution, and the queue grows (146 deep on 12-04).

WHAT THIS IS. The pure half of section 35's shadow batch, for one promotion night P_n against P_(n-1):
  1. `new_failures`: gates non-GREEN at P_n and GREEN at P_(n-1). A gate red at both is BASELINE, not new.
  2. `solo_reading`: each new failure re-run ALONE at P_n (R-CL990-1's solo method). GREEN alone is LOAD, TIMEOUT
     alone is GROWTH (CL-990's route), RED alone is bisected; anything else is NO_RUN. None is attributed but RED.
  3. `bisect`: `red_cause.find_turn` over the window's first-parent commits (state 0 = P_(n-1), state i = the
     window's i-th commit), the one gate only, at twice its cap (the caller's probe). Red at the window's start, or
     red at the located commit's parent on the confirming re-run, is ENV: red at both ends of a change.
  4. `impact`: the culprit's changed paths must meet the gate's closure (`release_gates.gate_index`), or the gate
     itself, else UNATTRIBUTED.
  5. `cluster_of`: the culprit's `Commit-Session` trailer and the claim ledger (`fold_claims`): the session's newest
     claim on or before the commit's day. No session, or no claim, is NAMED, and blames no cluster.
  6. The masked-second check: the gate's reading at the culprit's next first-parent commit, RECORDED only.
  7. `verdicts`: for each QUEUED close whose pinned head is in P_n, CLOSABLE or BLOCKED (its culprit, an owned
     baseline red, or a failing cheap check R/B/A/L/H).

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. It names the commit, the session and the cluster of every reproducing
new red, with its probe log, and says of every baseline red whose row owns it; a check would need only CLOSABLE or
not. A live-state gate (1113) is never bisected, because its reading moves with the stores, not the commit.

WHAT IT NEVER DOES. It closes nothing, edits no close record, writes no gate verdict, and reads no clock (S8): the
night's date and every run come in from the caller (`tools/batch_close.py`), which writes one record per night to
`data/governance/batch_close.jsonl`.

LIMITS, STATED. Bisection finds the FIRST bad commit (its premise): a second culprit in the window is masked while
the first stands and surfaces in the next batch at worst. A window over `red_cause.MAX_PROBES`' reach (about 1,000
commits) reads UNKNOWN. The masked-second check reads RED whenever the culprit is not reverted in the window, so a
RED there is not evidence against the culprit; it is recorded as section 35 asks and flagged INCONCLUSIVE (see the
addendum: H1's clause that counts it as a refutation needs its own repair before the trial scores).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Set

from adaptive_apex.governance import red_cause as RC

GREEN, RED, TIMEOUT = "GREEN", "RED", "TIMEOUT"
LOAD, GROWTH, BISECT, NO_RUN = "LOAD", "GROWTH", "BISECT", "NO_RUN"
CULPRIT, ENV, UNKNOWN, UNATTRIBUTED, NAMED, LIVE_STATE = (
    "CULPRIT", "ENV", "UNKNOWN", "UNATTRIBUTED", "NAMED", "LIVE_STATE")
CLOSABLE, BLOCKED = "CLOSABLE", "BLOCKED"
CHEAP = ("R", "B", "A", "L", "H")
#: Section 35 step 4: the bisection runs each probe at twice the gate's cap.
BISECT_CAP_MULTIPLE = 2
#: Section 35's HARM STOP, read 2026-12-07 (session A9): the nightly batch ran inside the promotion's window on 12-05
#: (that attempt LOST) and 12-07. ~~Set at 3c372d81~~; CLEARED by the windowed batch (section 41, R-CL946-6): the
#: nightly launch is removed and the batch runs only in the promotion's free window, under `window_stop`.
HARM_STOP = ""
#: Section 41: the window's deadline and its quiet hours, UTC. No probe starts from 02:30Z (20 minutes before the earliest
#: attempt start measured, 02:50Z, section 38) to 06:00Z (the latest measured start). A time of day, never an estimate of
#: the batch (section 39, rows 5 and 6). Outside these hours an attempt that is running stops the batch.
QUIET_FROM, QUIET_TO = "02:30", "06:00"
#: Section 41: a probe takes a slot only while at most this many of the 4 are HELD, so one stays free beside the two
#: close slots (`close_queue.CLOSE_SLOTS = 2`). A priori, section 40.
MAX_HELD_TO_PROBE = 2


@dataclass(frozen=True)
class Commit:
    sha: str
    t: int                       # committer time, epoch seconds
    session: Optional[str]       # its Commit-Session trailer
    day: str                     # its UTC date, YYYY-MM-DD


@dataclass
class Finding:
    gate: str
    solo: str                    # LOAD, GROWTH, BISECT or NO_RUN
    outcome: str                 # CULPRIT, ENV, UNKNOWN, UNATTRIBUTED, NAMED, LIVE_STATE, or the solo label
    why: str = ""
    commit: Optional[str] = None
    session: Optional[str] = None
    cluster: Optional[str] = None
    probes: List[str] = field(default_factory=list)
    masked_next: Optional[str] = None      # the gate's reading at the culprit's next commit, recorded only


def new_failures(prev: Mapping[str, str], cur: Mapping[str, str]) -> List[str]:
    """Gates non-GREEN at this night and GREEN at the last. A gate absent last night is not new: no reading."""
    return sorted(g for g, v in cur.items() if v != GREEN and prev.get(g) == GREEN)


def baseline(prev: Mapping[str, str], cur: Mapping[str, str]) -> List[str]:
    """Gates non-GREEN on both nights: they block no one but their owner (ruling 937 at batch width)."""
    return sorted(g for g, v in cur.items() if v != GREEN and g in prev and prev[g] != GREEN)


def solo_reading(verdict: Optional[str]) -> str:
    if verdict == GREEN:
        return LOAD
    if verdict == TIMEOUT:
        return GROWTH
    if verdict == RED:
        return BISECT
    return NO_RUN


def bisect(window: Sequence[Commit], red_at: Callable[[int], Optional[bool]],
           max_probes: int = RC.MAX_PROBES) -> dict:
    """`red_cause.find_turn` over states 0..len(window). Returns {"turn": i (1-based, window[i-1] is the culprit),
    "probes"} or {"label": ENV|UNKNOWN, "why", "probes"}. ENV: red at the window's start (the previous night read it
    GREEN), or red at the located commit's parent on the confirming re-run."""
    r = RC.find_turn(len(window), red_at, max_probes=max_probes)
    if "turn" in r:
        return r
    why, probes = r.get("why", ""), r.get("probes", [])
    if r.get("label") == RC.UNKNOWN and why.startswith("already red at the window's start"):
        return {"label": ENV, "why": "red at the previous night's tip, which the night read GREEN: a re-run "
                                     "disagreeing with the window's ends", "probes": probes}
    if r.get("label") == RC.UNKNOWN and "did not reproduce" in why and probes and probes[-1].endswith(":red"):
        return {"label": ENV, "why": "red at the located commit AND its parent on the confirming re-run",
                "probes": probes}
    label = ENV if r.get("label") == RC.ENV else UNKNOWN
    return {"label": label, "why": why, "probes": probes}


def impact(changed: Iterable[str], gate: str, closure: Optional[Set[str]]) -> bool:
    ch = set(changed)
    return gate in ch or bool(ch & set(closure or ()))


def cluster_of(session: Optional[str], day: str, claims: Iterable[Mapping]) -> Optional[str]:
    """The cluster of `session`'s newest claim made on or before `day` (the claim ledger, verb "claim")."""
    if not session:
        return None
    best = None
    for c in claims:
        if c.get("verb") == "claim" and c.get("session") == session and str(c.get("on") or "") <= day:
            if best is None or str(c.get("on") or "") >= best[0]:
                best = (str(c.get("on") or ""), c.get("cluster"))
    return best[1] if best else None


def attribute(gate: str, solo_verdict: Optional[str], window: Sequence[Commit], *,
              red_at: Callable[[int], Optional[bool]], changed_of: Callable[[str], Iterable[str]],
              closure: Optional[Set[str]], claims: Sequence[Mapping], live_state: bool = False,
              max_probes: int = RC.MAX_PROBES) -> Finding:
    """One new failure, read end to end (section 35 steps 3 to 7)."""
    solo = solo_reading(solo_verdict)
    if solo != BISECT:
        return Finding(gate, solo, solo, why=f"alone at the tip: {solo_verdict or 'no run'}")
    if live_state:
        return Finding(gate, solo, LIVE_STATE, why="declares live state (1113): never bisected")
    b = bisect(window, red_at, max_probes=max_probes)
    if "turn" not in b:
        return Finding(gate, solo, b["label"], why=b["why"], probes=list(b["probes"]))
    i = b["turn"]
    c = window[i - 1]
    f = Finding(gate, solo, CULPRIT, commit=c.sha, session=c.session, probes=list(b["probes"]))
    if i < len(window):
        nxt = red_at(i + 1)
        f.masked_next = "RED (inconclusive)" if nxt else GREEN if nxt is False else "NO_RUN"
    if not impact(changed_of(c.sha), gate, closure):
        f.outcome, f.why = UNATTRIBUTED, "the culprit changes no path in the gate's closure"
        return f
    f.cluster = cluster_of(c.session, c.day, claims)
    if f.cluster is None:
        f.outcome = NAMED
        f.why = ("no Commit-Session trailer" if not c.session
                 else f"session {c.session} held no claim on or before {c.day}")
    return f


def verdicts(queued: Sequence[Mapping], findings: Sequence[Finding], *, owned_baseline: Mapping[str, List[str]],
             cheap: Mapping[str, Mapping[str, bool]]) -> List[dict]:
    """CLOSABLE or BLOCKED per QUEUED close in the batch. `queued` rows carry "id" and "cluster";
    `owned_baseline` is {cluster: baseline reds its rows own}; `cheap` is {cluster: {"R": ok, ...}} (a cluster
    missing from it, or a check missing, reads as NOT run and blocks)."""
    out = []
    for q in queued:
        cl = q["cluster"]
        why = [f"culprit {f.gate} at {f.commit[:10]}" for f in findings
               if f.outcome == CULPRIT and f.cluster == cl and f.commit]
        why += [f"owned baseline red {g}" for g in owned_baseline.get(cl, [])]
        checks = cheap.get(cl) or {}
        why += [f"cheap check {k} {'failed' if k in checks else 'not run'}" for k in CHEAP if not checks.get(k)]
        out.append({"id": q["id"], "cluster": cl, "verdict": BLOCKED if why else CLOSABLE, "why": why})
    return out


def window_stop(now_hm: str, running_attempt: Optional[Mapping]) -> Optional[str]:
    """Why no probe may START now, or None (section 41). `now_hm` is "HH:MM" UTC, read by the caller (S8)."""
    if HARM_STOP:
        return f"HARM STOP: {HARM_STOP}"
    if running_attempt:
        return (f"a promotion attempt is running (pid {running_attempt.get('pid')}, "
                f"{str(running_attempt.get('commit'))[:12]}): the batch never runs inside its window")
    if QUIET_FROM <= now_hm < QUIET_TO:
        return f"inside the quiet hours {QUIET_FROM}-{QUIET_TO}Z, when the nightly's attempt starts"
    return None


def may_take_slot(held: Optional[int]) -> bool:
    """A probe takes a gate slot only while at most `MAX_HELD_TO_PROBE` are HELD; an unreadable count waits."""
    return held is not None and held <= MAX_HELD_TO_PROBE


def night_done(records: Iterable[Mapping], night_on: str, night_commit: str) -> bool:
    return any(r.get("event") == "batch" and r.get("on") == night_on and r.get("commit") == night_commit
               for r in records)


def found_so_far(records: Iterable[Mapping], night_on: str, night_commit: str) -> Dict[str, dict]:
    """{gate: its finding} already appended for this night by earlier windows (section 41's resume); a gate is never
    probed twice for one night."""
    out: Dict[str, dict] = {}
    for r in records:
        if r.get("event") == "finding" and r.get("on") == night_on and r.get("commit") == night_commit:
            f = r.get("finding") or {}
            if f.get("gate"):
                out[f["gate"]] = f
    return out


class Paused(Exception):
    """A probe may not start now (section 41): the walk stops, keeping every finding it appended."""


def walk(new: Sequence[str], done: Mapping[str, dict], *, gate_now: Callable[[], None],
         attribute_one: Callable[[str], "Finding"], on_finding: Callable[["Finding"], None]) -> List["Finding"]:
    """Section 41's walk over a night's new failures: skip the gates an earlier window found, call `gate_now()` (which
    raises Paused, or waits for a slot) before each gate's first probe, and hand each finding to `on_finding` as it
    completes. `attribute_one(gate)` runs the gate's solo reading and bisection; its probes call `gate_now()` too.
    Returns every finding of the night, earlier windows' first. Raises Paused with the work so far kept."""
    out = [Finding(**f) for f in done.values()]
    for g in new:
        if g in done:
            continue
        gate_now()
        f = attribute_one(g)
        on_finding(f)
        out.append(f)
    return out


def running_batch(records: Sequence[Mapping], alive: Callable[[int], Optional[bool]]) -> Optional[int]:
    """The pid of a batch still running: its newest "started" row has no later "paused" or "batch" row from the same pid,
    and `alive(pid)` does not read False. None when none runs (section 41: the watcher never launches a second)."""
    seen_end = set()
    for r in reversed(list(records)):
        pid = r.get("pid")
        if r.get("event") in ("paused", "batch") and pid is not None:
            seen_end.add(pid)
        elif r.get("event") == "started" and pid is not None:
            if pid in seen_end:
                return None
            return pid if alive(pid) is not False else None
    return None


def night_record(*, on: str, prev_commit: str, commit: str, window: Sequence[Commit], new: Sequence[str],
                 base: Sequence[str], findings: Sequence[Finding], closes: Sequence[dict],
                 cost_s: float) -> dict:
    """One line of `data/governance/batch_close.jsonl`. `cost_s` is the solo and bisection run time the CLI
    measured at its edge (H3)."""
    return {"event": "batch", "shadow": True, "on": on, "prev_commit": prev_commit, "commit": commit,
            "window": len(window), "new_failures": list(new), "baseline": len(base),
            "findings": [asdict(f) for f in findings], "closes": list(closes),
            "closable": sum(1 for c in closes if c["verdict"] == CLOSABLE), "enrolled": len(closes),
            "cost_s": round(cost_s, 1)}
