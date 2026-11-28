"""ONE CLUSTER PER CONTEXT WINDOW — the rule, its route and its switch (F172 / CL-692).

RULED by Hussain, 2026-11-13: *"A10's recommendation is accepted"* (amos-assistant's ledger note dba4b93c under
addendum 1182), on the five decisions of `research/R-CLEAR-PER-CLUSTER.md` sections 10 and 11; his ask was *"we
have to enforce clear"*. The design, measurements and break test are that note; its section 12 is this build's
pre-registration.

THE FACT IT RESTS ON (measured, section 1): the Claude Code session id IS the context window. `/clear` gives a new
id and the process registry follows it; compaction and `--resume` keep it. A tool reads its caller's id from the
registry through `session_identity.live_reading`, with no hook.

THE RULE (`decide`): a context may make ONE build claim. A BUILD claim holds at least one unit outside the RECORD
set (`is_record_unit`); a record-only claim - a fault-door line, a fold, an addendum, a note - is never counted and
never refused, so a fault can always be logged. Exempt: a cluster whose current hand's newest close came back red,
an unobserved caller (his own terminal), and a session whose board role is `assistant`.

THE ROUTE: a refusal is one row of `REFUSALS_REL`, written BEFORE its words print; amos-assistant relays it and
acks it (`tools/clear_rule.py ack`); `alerts/rules.py` `clear_rule` pages P1 once it is unacked an hour.

THE SWITCH (`switch_state`): the fold of the append-only `SWITCH_REL`. No valid flip reads ON. A flip counts only
when `adopt_authority.resolve` authorises its token against the COMMITTED ledger, bound by the name
`CLEAR-SWITCH-<ON|OFF>` that the ruling's addendum must carry - re-checked on every read, so a hand-written row
is ignored, never obeyed. OFF records a second build and refuses nothing.

Determinism: no clock is read here; every time is a parameter.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

REFUSALS_REL = os.path.join("data", "governance", "clear_rule", "refusals.jsonl")
SWITCH_REL = os.path.join("data", "governance", "clear_rule", "switch.jsonl")
ON, OFF = "ON", "OFF"
STATES = (ON, OFF)
SWITCH_NAME = "CLEAR-SWITCH"
GRANT, REFUSE, RECORD = "GRANT", "REFUSE", "RECORD"
ASSISTANT_NAME = "amos-assistant"

#: The record set (section 9): a claim holding only these is a record act, never a build.
RECORD_BASENAMES = frozenset({"id_registry.py", "test_one_register.py", "fold_clusters.py",
                              "MILESTONE_LEDGER.md", "CLAUDE.md", "POINTERS.md", "FIX_DRILL.md"})
RECORD_UNITS = frozenset({"adaptive_apex/health/benchmark.py::module::FAULT_CLASS"})


def is_record_unit(unit: str) -> bool:
    u = str(unit).replace("\\", "/")
    path = u.split("::", 1)[0]
    if u in RECORD_UNITS:
        return True
    if path.startswith("research/") and path.endswith(".md"):
        return True
    return os.path.basename(path) in RECORD_BASENAMES


def is_build_claim(units: Iterable[str]) -> bool:
    return any(not is_record_unit(u) for u in units)


def context_builds(claim_rows: Iterable[dict]) -> Dict[str, List[str]]:
    """{context: the clusters it made a GRANTED build claim on, in ledger order}. Rows without a context (every
    row before this build) are not read."""
    out: Dict[str, List[str]] = {}
    for r in claim_rows:
        ctx = r.get("context")
        if not ctx or r.get("verb") != "claim" or not is_build_claim(r.get("units") or ()):
            continue
        lst = out.setdefault(ctx, [])
        if r.get("cluster") not in lst:
            lst.append(r.get("cluster"))
    return out


@dataclass(frozen=True)
class Verdict:
    kind: str                    # GRANT | REFUSE | RECORD
    why: str
    built: Tuple[str, ...] = ()  # the other clusters this context already built


def decide(*, session: str, context: Optional[str], cluster: str, units: Sequence[str],
           claim_rows: Iterable[dict], role: Optional[str], red_returned: bool, state: str) -> Verdict:
    """Pure. Whether this claim may be made in this context window."""
    if not is_build_claim(units):
        return Verdict(GRANT, "a record-only claim (door, fold, addendum or note) is never counted or refused")
    if context is None:
        return Verdict(GRANT, "no observed Claude Code session (his own terminal): not refused")
    if role == "assistant":
        return Verdict(GRANT, "the assistant's role holds clusters as a placeholder and builds none: not refused")
    prior = tuple(c for c in context_builds(claim_rows).get(context, []) if c != cluster)
    if not prior:
        return Verdict(GRANT, "the first build claim of this context window")
    if red_returned:
        return Verdict(GRANT, f"{cluster}'s close came back red to its owner: fixing it is not a new cluster",
                       prior)
    if state == OFF:
        return Verdict(RECORD, f"the switch is OFF: recorded, not refused ({session} already built "
                               f"{', '.join(prior)} in this context window)", prior)
    return Verdict(REFUSE, refusal_words(session, prior[0], cluster), prior)


def refusal_words(session: str, built: str, cluster: str) -> str:
    return (f"REFUSED (one cluster per context window, CL-692): {session} already built {built} in this "
            f"context window, so {cluster} waits for a clear. Report to amos-assistant so Hussain clears this "
            "session; do not ask for the clear at this terminal (addendum 1134)")


# ------------------------------------------------------------------ the records
def _read(path) -> Tuple[List[dict], List[int]]:
    """(rows, the 1-based numbers of lines that are not JSON objects).

    Each line goes through `jsonl_rows.lines` (CL-544 / CL-672): a hard stop's
    NUL run is split off, so a row the restarted writer appended straight onto
    the run is kept and the fragment the stop cut is dropped. A line with no
    NUL is unchanged, and a whole line of garbage is still named by number."""
    from adaptive_apex.governance import jsonl_rows as _jsonl_rows
    p = Path(path)
    if not p.exists():
        return [], []
    rows, torn = [], []
    with open(p, encoding="utf-8", errors="replace") as fh:
        for i, raw in enumerate(fh, 1):
            for line in _jsonl_rows.lines([raw], str(p)):
                s = line.strip()
                if not s:
                    continue
                try:
                    o = json.loads(s)
                except ValueError:
                    torn.append(i)
                    continue
                if isinstance(o, dict):
                    rows.append(o)
                else:
                    torn.append(i)
    return rows, torn


def _append(path, row: dict) -> dict:
    from adaptive_apex.governance.locked_append import append_line
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    append_line(str(p), json.dumps(row, sort_keys=True))
    return row


def write_refusal(path, *, kind: str, session: str, context: str, cluster: str, built: Sequence[str],
                  t: str) -> dict:
    """One row per refused (or, under OFF, recorded) build claim, written BEFORE the words print."""
    rows, _ = _read(path)
    rid = f"CR-{t.replace(':', '').replace('-', '')}-{len(rows) + 1}"
    return _append(path, {"event": "refused" if kind == REFUSE else "recorded", "id": rid, "session": session,
                          "context": context, "cluster": cluster, "built": list(built), "t": t})


def ack(path, rid: str, *, by: str, t: str) -> dict:
    if rid not in refusals(_read(path)[0]):
        raise KeyError(f"no refusal {rid}")
    return _append(path, {"event": "acked", "id": rid, "by": by, "t": t})


def refusals(rows: Iterable[dict]) -> Dict[str, dict]:
    """{id: the refusal or recorded row, with `acked` set from its ack row}."""
    out: Dict[str, dict] = {}
    for r in rows:
        if r.get("event") in ("refused", "recorded") and r.get("id"):
            out[r["id"]] = dict(r, acked=False)
        elif r.get("event") == "acked" and r.get("id") in out:
            out[r["id"]]["acked"] = True
    return out


def unacked_for(rows: Iterable[dict], session: str) -> List[dict]:
    return [r for r in refusals(rows).values() if r["session"] == session and not r["acked"]
            and r["event"] == "refused"]


# ------------------------------------------------------------------ the switch
def binding(state: str) -> str:
    return f"{SWITCH_NAME}-{state}"


def flip_authority(token: str, state: str, ledger_text: Optional[str]):
    """`adopt_authority.resolve` with the switch's binding name in place of a release id."""
    from adaptive_apex.governance import adopt_authority as AA
    return AA.resolve(token, ledger_text=ledger_text, release_id=binding(state), commit="")


@dataclass
class SwitchState:
    state: str = ON
    flips: List[dict] = field(default_factory=list)      # the valid flips, in order
    invalid: List[Tuple[int, str]] = field(default_factory=list)   # (row or line number, why)


def switch_state(path, ledger_text: Optional[str]) -> SwitchState:
    """The switch as its record says, every flip's authority re-read now."""
    rows, torn = _read(path)
    out = SwitchState()
    for i in torn:
        out.invalid.append((i, "a line that is not a JSON object (a torn or hand-made write): ignored"))
    for n, r in enumerate(rows, 1):
        to = r.get("to")
        if r.get("event") != "flip" or to not in STATES:
            out.invalid.append((n, f"not a flip to ON or OFF: {str(r)[:80]}"))
            continue
        a = flip_authority(str(r.get("by") or ""), to, ledger_text)
        if not a.ok:
            out.invalid.append((n, f"flip to {to} by {r.get('by')!r} is not authorised: {a.reason or a.status}; "
                                   f"a ruling must be committed and name {binding(to)}"))
            continue
        out.state = to
        out.flips.append(r)
    return out


def flip(path, *, to: str, token: str, ran_by: Optional[str], ledger_text: Optional[str], t: str) -> dict:
    """Append one flip, refused unless its token is authorised for exactly this state."""
    if to not in STATES:
        raise ValueError(f"the switch is {ON} or {OFF}, not {to!r}")
    if ran_by is not None and ran_by != ASSISTANT_NAME:
        raise PermissionError(f"the switch is flipped by {ASSISTANT_NAME} on Hussain's recorded ruling, or from his "
                              f"own terminal; this act runs in the session named {ran_by!r}")
    a = flip_authority(token, to, ledger_text)
    if not a.ok:
        raise PermissionError(f"{token!r} does not authorise {binding(to)}: {a.reason or a.status}")
    return _append(path, {"event": "flip", "to": to, "by": token, "ran_by": ran_by or "(no Claude Code session)",
                          "addendum": a.addendum, "quote": a.quote[:200], "t": t})


# ------------------------------------------------------------------ live readings for the tools
def red_returned(cluster: str, live, assign_root=None) -> bool:
    """Whether the cluster's CURRENT hand's newest close came back without closing."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.governance import dispatcher as DSP
    hist = AS.fold(AS._rows(AS.ledger_path(assign_root))).get(cluster) or []
    if not hist or hist[-1].state != "OPEN":
        return False
    jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    mine, _ = DSP.closes_of(hist[-1], jobs, hist)
    last = max(mine, key=lambda j: j.submitted or "", default=None)
    return bool(last is not None and last.state == CQ.DONE
                and last.outcome in (CQ.NOT_CLOSED, CQ.DIED, CQ.REFUSED))


def role_of(session: str, main_tree, assign_root=None) -> Optional[str]:
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import session_binding as SB
    b = SB.bindings(AS._rows(AS.ledger_path(assign_root)), main_tree).get(session)
    return b.role if b is not None else None


def observed_context(session: Optional[str]) -> Optional[str]:
    """The calling Claude Code session's id, from its process ancestry; None from his own terminal."""
    from adaptive_apex.governance import session_identity as SI
    try:
        r = SI.live_reading(session)
    except Exception:                                  # noqa: BLE001 - unobserved reads as not refused
        return None
    return r.observed.session_id if r.observed is not None else None
