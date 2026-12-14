"""A standing red that no row owns, DRAFTED once for the door (F74 / CL-1457, R-CL1457-1 PROVISIONAL).

THE GAP (R3), named before the build. `red_routing` (CL-958) names a promotion red that no carried, accepted,
declaring or own OPEN row owns, and stops. The close's culprit finder (`red_cause`) drafts a fault row only for a
PEER red. A red already standing when a close starts reads UNKNOWN, and nothing drafts it. On the live record
(2026-12-14) there were 711 UNKNOWN readings over 258 distinct reds, none drafted, and 190 of them with no exact
OPEN row. R-F91-7 (RATIFIED) excuses a red only through an exact-node OPEN row logged and held by someone other
than the closer, so its route had no input: 0 of 28 closes CLOSED since the audit.
`research/R-CL1457-standing-reds-drafted.md`.

WHAT THIS DOES. PURE: no clock, no git, no store.
  `select`      a node is drafted iff it is UNOWNED in the newest failed promotion AND (a close read it UNKNOWN,
                or red_routing's AGE >= 2). Two independent readings: 121 of the 258 close-only reds failed in
                none of the last 8 nightlies.
  `candidates`  the OPEN rows whose declaring cells name the red's FILE. Offered as CANDIDATES for triage, never
                as the owner. **Never a session from file history:** on the record, the last or most frequent
                committer to a red file named the session that turned it red 0 times in 28.
  `door_draft`  the door's JSON in `red_cause.peer_draft`'s cell shape, every cell a session must decide left
                `<decide...>`.
  `advance`     the NEW events: DRAFTED for a newly drafted node, WITHDRAWN for a drafted node that nothing reads
                red any more (the caller's `seen`). Append-only: a draft is withdrawn, never deleted, and drafted
                again if the node reds again.

WHAT IT DOES NOT DO. It logs no row and excuses nothing. A draft is evidence for amos-assistant, which logs through
the door (`tools/log_fault.py`) with an owner of its choosing. `handoff_check.judge_excuse` still refuses a red that
only a draft names.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Sequence, Tuple

from adaptive_apex.governance import red_routing as RR

DRAFTED, WITHDRAWN = "DRAFTED", "WITHDRAWN"
#: red_routing's AGE at which an UNOWNED promotion red counts as standing without a close's reading (two nights).
STANDING_AGE = 2


@dataclass(frozen=True)
class Draft:
    node: str
    path: str
    kind: str
    age: int
    closes: int
    candidates: Tuple[str, ...] = ()


def norm(node: str) -> str:
    """A node as the close names it: the promotion's `gate:` prefix dropped."""
    return node[len(RR.GATE_PREFIX):] if node.startswith(RR.GATE_PREFIX) else node


def candidates(path: str, open_rows: Mapping[str, str]) -> Tuple[str, ...]:
    """The OPEN rows whose declaring cells name `path` exactly (`red_routing.declared_by`). Nothing from git."""
    return tuple(RR.declared_by(path, open_rows))


def select(routes: Iterable["RR.Route"], close_unknown: Mapping[str, int],
           open_rows: Mapping[str, str] = None) -> List[Draft]:
    """The standing UNOWNED reds to draft, in the routes' order."""
    cu: Dict[str, int] = {}
    for k, v in close_unknown.items():
        cu[norm(str(k))] = cu.get(norm(str(k)), 0) + int(v)
    out = []
    for r in routes:
        if r.key != RR.UNOWNED:
            continue
        closes = cu.get(norm(r.node), 0)
        if closes >= 1 or r.age >= STANDING_AGE:
            path = RR.node_path(r.node)
            out.append(Draft(node=r.node, path=path, kind=r.kind, age=r.age, closes=closes,
                             candidates=candidates(path, open_rows or {})))
    return out


def door_draft(d: Draft) -> dict:
    """The exact-node fault row this red owes, as the door's draft JSON. A session fills each `<decide...>`."""
    if d.candidates:
        cand = ("CANDIDATE rows for triage (their cells name this file; none is the owner by that alone): "
                + ", ".join(d.candidates))
    else:
        cand = "no OPEN row names this file"
    return {
        "fault": f"**[GOVERNANCE]** `{norm(d.node)}` stands red with no owning row: UNOWNED in the nightly "
                 f"promotion ({d.kind}, {d.age} night(s)) and read UNKNOWN by {d.closes} close(s)",
        "where": "`<decide: the module the fix changes>`",
        "today": f"Each close that selects it reads it red and cannot close; no row excuses it (R-F91-7). {cand}",
        "evidence": f"drafted by adaptive_apex/governance/standing_drafts.py (CL-1457) from red_routing's UNOWNED "
                    f"route of the newest failed promotion and the close record's UNKNOWN causes",
        "why": "<decide>", "owner": "eng", "needs_ruling": "no",
        "fault_class": "<decide>", "class_comment": "<decide>",
        "owner_module": "<decide>", "cluster": "<decide>",
    }


def current(events: Sequence[Mapping]) -> Dict[str, str]:
    """{node: its latest state}."""
    out: Dict[str, str] = {}
    for e in events:
        out[e["node"]] = e["state"]
    return out


def advance(events: Sequence[Mapping], drafted: Iterable[str], seen: Iterable[str], *, on) -> List[dict]:
    """The NEW events, never a rewrite of the old ones. `seen` is every node something still reads red: the newest
    failed promotion's failing set and each node a close finished since its DRAFTED event read red."""
    cur = current(events)
    seen = set(seen)
    drafted = set(drafted)
    new = [{"node": n, "state": DRAFTED, "on": on} for n in sorted(drafted) if cur.get(n) != DRAFTED]
    new += [{"node": n, "state": WITHDRAWN, "on": on} for n in sorted(cur)
            if cur[n] == DRAFTED and n not in seen and n not in drafted]
    return new
