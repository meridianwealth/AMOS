"""When did each claim holder and waiter last ACT? The claims board's liveness reader (F247 / CL-1521).

THE GAP (R3). A claims ledger row carried only a date (`on`), and nothing read when the session behind a hold
or a wait last did anything. A session that stopped while holding or waiting kept its units, and its place in
the queue, until somebody noticed it on the board and released it by hand; since CL-1466 a stale WAITING claim
delays extending claimants as well as new ones. The ledger could say neither how long a holder had been silent
within a day nor whether the session behind it still ran.

WHAT WAS ALREADY RECORDED, AND UNREAD HERE (S3). Two stores record that a session acted, neither written for
claims:

  * the PreToolUse hook's heartbeat, `hook_liveness.RECORD_REL`: one row per (Claude Code window, UTC hour,
    tool class), written on the first tool call of each hour, so a window that calls any tool in an hour has a
    row in that hour;
  * the turn-end declarations, `session_state.STATES_REL`: one row per turn a NAMED session ends, with the
    window's id and the declared state (RUNNABLE, WAITING-HUSSAIN, WAITING-EVENT, WAITING-CLEAR, DONE).

A claim row has carried the window it was made in (`context`, F172 / CL-692) since 2026-11. A session that
clears starts a new window under the same name, so the reader joins by NAME as well: every window the claims
ledger or the declarations tie to the session counts as that session acting.

WHAT THIS DOES. For each held or waiting key of a folded `fold_claims.State`, the newest of three times:

    "row"     the key's own newest ledger row, when it carries `at` (CL-1521; a date alone says no time)
    "beat"    the newest heartbeat of any window of the session (the first call of that hour: the session
              acted at or after it)
    "turn"    the newest turn-end declaration of the session

and reads it against `now`, which is an argument (S8):

    ACTING      the newest evidence falls in `now`'s UTC hour or the hour before. That is the heartbeat's own
                resolution, not a chosen bound: a window calling tools every hour beats every hour, and
                `hook_liveness.judge_session` counts a call as covered by a beat in its hour or the next
    SILENT      older than that; `silent_h` says how many hours since the newest evidence (an upper bound
                when that evidence is a beat, which marks the FIRST call of its hour)
    UNMEASURED  no evidence at all: no heartbeat, no turn end and no timed row. Never read as live or dead.

With it, the newest window's declared state, so a reader sees a holder whose session ended its turn
WAITING-CLEAR or DONE while it still holds. A declaration made in an EARLIER window than the session's newest
heartbeat is not shown as its state: the session cleared since, and its new window has ended no turn yet
(`declared` None, the words say so).

WHAT THE CHECK DOES NOT REQUIRE, AND THIS DOES. The row asked for a recorded last-acted time. This reads the
two liveness records the estate already keeps, by name across clears, so a holder that never touches the
claims ledger while it builds (the normal case) still reads ACTING, which a claim-row time alone could never
say; and it says UNMEASURED rather than guessing when nothing is recorded.

WHAT IT DOES NOT DO. It releases nothing and decides nothing: `fold_claims.decide` does not read it. A
stale-claim rule that acts on silence would need a bound, a NEW NUMBER in a decision path, which is a ruling
(FIX_DRILL step 6); this is what such a rule would read. A session that runs without the hook wired and ends
no named turn reads UNMEASURED, not dead.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set, Tuple

from adaptive_apex.governance import hook_liveness as HL
from adaptive_apex.governance import session_state as SS

ACTING, SILENT, UNMEASURED = "ACTING", "SILENT", "UNMEASURED"


@dataclass(frozen=True)
class Reading:
    session: str
    cluster: str
    role: str                     # HELD | WAITING
    verdict: str                  # ACTING | SILENT | UNMEASURED
    last_seen: Optional[str]      # ISO UTC, "...Z"
    source: Optional[str]         # row | beat | turn
    silent_h: Optional[float]
    declared: Optional[str]       # the newest window's declared state, when one is recorded


def _parse(stamp: str) -> Optional[_dt.datetime]:
    if not stamp or len(stamp) < 16:
        return None
    s = stamp.strip().replace("Z", "+00:00")
    try:
        t = _dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=_dt.timezone.utc)
    return t.astimezone(_dt.timezone.utc)


def _iso(t: _dt.datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _rows(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue              # a torn last line is skipped; the reader is advisory
    return out


def windows_of(claim_rows: Iterable[dict], states: Iterable[dict]) -> Dict[str, Set[str]]:
    """Session name -> every Claude Code window id the record ties to it (claim rows' `context`, declarations'
    `session_id`)."""
    out: Dict[str, Set[str]] = {}
    for r in claim_rows:
        if r.get("context") and r.get("session"):
            out.setdefault(r["session"], set()).add(r["context"])
    for r in states:
        if r.get("session_id") and r.get("session"):
            out.setdefault(r["session"], set()).add(r["session_id"])
    return out


def read(st, *, now: str, beats: Iterable[dict], states: Iterable[dict],
         claim_rows: Iterable[dict] = ()) -> List[Reading]:
    """Pure: one Reading per held then waiting key of `st` (a folded `fold_claims.State`)."""
    t_now = _parse(now)
    if t_now is None:
        raise ValueError(f"now must be an ISO UTC time, got {now!r}")
    states = list(states)
    wins = windows_of(claim_rows, states)
    acted = getattr(st, "acted", {}) or {}
    for k, a in acted.items():
        if a.get("context"):
            wins.setdefault(k[0], set()).add(a["context"])
    last_beat: Dict[str, _dt.datetime] = {}
    for b in beats:
        t = _parse(b.get("at", ""))
        sid = b.get("session_id")
        if t and sid and (sid not in last_beat or t > last_beat[sid]):
            last_beat[sid] = t
    last_turn: Dict[str, Tuple[_dt.datetime, Optional[str], Optional[str]]] = {}
    for r in states:
        t = _parse(r.get("at", ""))
        name = r.get("session")
        if t and name and (name not in last_turn or t >= last_turn[name][0]):
            last_turn[name] = (t, r.get("state"), r.get("session_id"))
    hour_floor = t_now.replace(minute=0, second=0, microsecond=0) - _dt.timedelta(hours=1)

    out: List[Reading] = []
    keys = [(k, "HELD") for k in sorted(st.active, key=lambda k: st.active[k].seq)]
    keys += [(k, "WAITING") for k in st.waiting]
    for (session, cluster), role in keys:
        cands: List[Tuple[_dt.datetime, str]] = []
        row_t = _parse((acted.get((session, cluster)) or {}).get("at", ""))
        if row_t:
            cands.append((row_t, "row"))
        bs = [(last_beat[w], w) for w in wins.get(session, ()) if w in last_beat]
        newest_beat = max(bs) if bs else None
        if newest_beat:
            cands.append((newest_beat[0], "beat"))
        declared = None
        if session in last_turn:
            t_turn, state, sid = last_turn[session]
            cands.append((t_turn, "turn"))
            # a newer window has beaten since that declaration: the session cleared, the new window is undeclared
            stale = newest_beat is not None and newest_beat[0] > t_turn and newest_beat[1] != sid
            declared = None if stale else state
        if not cands:
            out.append(Reading(session, cluster, role, UNMEASURED, None, None, None, declared))
            continue
        t, src = max(cands, key=lambda c: c[0])
        verdict = ACTING if t >= hour_floor else SILENT
        hours = round(max(0.0, (t_now - t).total_seconds()) / 3600.0, 1)
        out.append(Reading(session, cluster, role, verdict, _iso(t), src, hours, declared))
    return out


def read_live(live: str, st, *, now: str, claim_rows: Optional[Iterable[dict]] = None) -> List[Reading]:
    """`read` over the live root's own stores: the heartbeat, the declarations and the claims ledger."""
    from adaptive_apex.governance import fold_claims as FCL
    live = str(live)
    if claim_rows is None:
        claim_rows = FCL.load(os.path.join(live, FCL.LEDGER_REL))
    return read(st, now=now, beats=_rows(os.path.join(live, HL.RECORD_REL)),
                states=_rows(os.path.join(live, SS.STATES_REL)), claim_rows=claim_rows)


_SOURCE_WORDS = {"row": "claims row", "beat": "heartbeat", "turn": "turn end"}


def words(r: Reading) -> str:
    """One line for `tools/fold_claim.py status`."""
    if r.verdict == UNMEASURED:
        return ("UNMEASURED: no heartbeat, turn end or timed row records this session acting"
                + (f"; declared {r.declared}" if r.declared else ""))
    return (f"{r.verdict}: last acted {r.last_seen} ({_SOURCE_WORDS[r.source]}), silent {r.silent_h}h"
            + (f", declared {r.declared}" if r.declared else ""))
