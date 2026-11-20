r"""DECLARED SESSION STATES, the re-prompt of a RUNNABLE session, and NOTICES to a session (F250 / CL-926 parts 1, 2
and 4, RULED (R) by Hussain, ledger 199f1283; research `research/R-CL926-idle-session-wake.md`, A14, and
`research/R-CL926-3-midbuild-check.md` section 1.8, A15).

THE GAP (R3). A session that ended a turn with its next step known stayed ended until somebody messaged it: 184
idle hours in 6.69 days whose session had said what it would do next (A14, step 1.2). Nothing recorded WHICH kind of
idle a session was in, so no waker could tell a runnable session from one waiting on Hussain or on a clear, which
made every wake on "idle with a hand" wrong five times in six (A14, break a1). And a claim's release told nobody: a
waiting claim did not convert until its waiter happened to claim again (A14, step 1b.3).

WHAT THIS DOES.

  (1) DECLARE. Every turn of a named estate session ends with ONE declaration line, the last such line of its final
      message:
          STATE: RUNNABLE <the next step, in words>
          STATE: WAITING-HUSSAIN <the ask id, e.g. R-CL926-3>
          STATE: WAITING-EVENT <the event, e.g. claim-release A1/F242-...>
          STATE: WAITING-CLEAR
          STATE: DONE
      A state that names what it waits on or does next must carry it: a bare `STATE: RUNNABLE` is undeclared. Each
      turn's declaration, or its absence, is one row of the append-only record `data/governance/session_states.jsonl`.
      A turn that ends UNDECLARED is refused once (the Stop hook's block, whose reason says how to declare); if the
      re-prompted turn still ends undeclared it is let stop and recorded `undeclared_let_stop`, so a session can
      never be held in a loop by this rule.
  (2) RE-PROMPT A RUNNABLE SESSION. A turn that ends declared RUNNABLE is sent straight back to its own next step by
      the Stop hook, while its cache is warm, at most `REPROMPT_CAP` = 2 times in a row. "In a row" is one prompt:
      Claude Code keeps `prompt_id` the same across a chain of Stop-hook re-prompts (measured on 2.1.329,
      R-CL926-3 section 1.8), so the count is the record's re-prompt rows for this session id and prompt id. A third
      RUNNABLE end is let stop, and a LOOP notice names the session to amos-assistant.
  (4) A RELEASE TELLS ITS WAITERS. `fold_claims.release` posts a `claim_released` notice to every session the
      claims ledger records as WAITING on the released holding (`notify_release`). A notice is a row of
      `data/governance/session_notices.jsonl`; the session's own waiter (`tools/hooks/notice_wait.py`, an
      asyncRewake hook, which measured on 2.1.329 wakes an idle session) delivers it and records `delivered`.

WHAT THE CHECK DOES NOT REQUIRE, and this does. The ruling asks for declared states and a bounded re-prompt. This
also writes every declaration to a record a waker can read (part (3), not built here, reads it), refuses a malformed
declaration as undeclared rather than guessing, lets a session go after one refusal instead of holding it, and
counts re-prompts from the record rather than from a temp file, so a hook process that dies loses no count.

NOT BUILT HERE: part (3), the timer or code check that wakes amos-assistant (asked separately, R-CL926-3). The
settings wiring of the hooks (Hussain's typed act).

DETERMINISM (S8): no clock is read in this module; `at` and `on` are passed in from the hook or CLI edge.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

STATES_REL = os.path.join("data", "governance", "session_states.jsonl")
NOTICES_REL = os.path.join("data", "governance", "session_notices.jsonl")

RUNNABLE, WAITING_HUSSAIN, WAITING_EVENT, WAITING_CLEAR, DONE = (
    "RUNNABLE", "WAITING-HUSSAIN", "WAITING-EVENT", "WAITING-CLEAR", "DONE")
STATES = (RUNNABLE, WAITING_HUSSAIN, WAITING_EVENT, WAITING_CLEAR, DONE)
#: the states that must name what they do next or wait on
NEEDS_DETAIL = (RUNNABLE, WAITING_HUSSAIN, WAITING_EVENT)
#: R-CL926-1 (R), chosen a priori in A14's step 3b: one re-prompt forgives one stop made by mistake; a second stop
#: after it is a loop, named to the assistant and not paid for a third time
REPROMPT_CAP = 2
ASSISTANT = "amos-assistant"

#: acts on the states record
DECLARED, REFUSED_UNDECLARED, UNDECLARED_LET_STOP, REPROMPTED, CAP_REACHED = (
    "declared", "refused_undeclared", "undeclared_let_stop", "reprompted", "cap_reached")

_LINE = re.compile(r"^[ \t>*_`]*STATE:[ \t]*(" + "|".join(re.escape(s) for s in STATES) + r")\b[ \t:—–-]*(.*)$",
                   re.M)


def parse(message: str) -> Optional[Tuple[str, str]]:
    """(state, detail) from the LAST declaration line of `message`, or None when there is none or it is malformed
    (a state of NEEDS_DETAIL with no detail)."""
    found = _LINE.findall(message or "")
    if not found:
        return None
    state, detail = found[-1]
    detail = detail.strip().strip("*_`").strip()
    if state in NEEDS_DETAIL and not detail:
        return None
    return state, detail


HOW_TO_DECLARE = (
    "F250 / CL-926 (ruled R, ledger 199f1283): end every turn with ONE declaration line, the last of its kind in "
    "your final message: `STATE: RUNNABLE <your next step>`, `STATE: WAITING-HUSSAIN <the ask id>`, "
    "`STATE: WAITING-EVENT <the event you wait for>`, `STATE: WAITING-CLEAR` or `STATE: DONE`. "
    "RUNNABLE means you have a next step of your own that needs nobody: you will be sent straight back to it.")


def _rows(path: Path) -> List[dict]:
    if not path.exists():
        return []
    from adaptive_apex.governance import jsonl_rows as JR
    return JR.rows(str(path))


def _append(path: Path, row: dict) -> None:
    from adaptive_apex.governance import locked_append
    path.parent.mkdir(parents=True, exist_ok=True)
    locked_append.append_line(path, json.dumps(row, sort_keys=True, ensure_ascii=False))


def states_path(live) -> Path:
    return Path(live) / STATES_REL


def notices_path(live) -> Path:
    return Path(live) / NOTICES_REL


def reprompts_so_far(rows: Iterable[dict], session_id: str, prompt_id: str) -> int:
    return sum(1 for r in rows if r.get("act") == REPROMPTED and r.get("session_id") == session_id
               and r.get("prompt_id") == prompt_id)


def refused_already(rows: Iterable[dict], session_id: str, prompt_id: str) -> bool:
    return any(r.get("act") == REFUSED_UNDECLARED and r.get("session_id") == session_id
               and r.get("prompt_id") == prompt_id for r in rows)


def on_stop(event: dict, *, session: str, live, at: str) -> dict:
    """Parts (1) and (2): the Stop hook's JSON output for one turn's end ({} lets it stop), recording the act.
    `session` is the declared estate name; `at` the hook's one clock reading (ISO, UTC)."""
    sp = states_path(live)
    rows = _rows(sp)
    sid = str(event.get("session_id") or "")
    pid = str(event.get("prompt_id") or "")
    base = {"at": at, "on": at[:10], "session": session, "session_id": sid, "prompt_id": pid}
    got = parse(str(event.get("last_assistant_message") or ""))
    if got is None:
        if refused_already(rows, sid, pid):
            _append(sp, dict(base, act=UNDECLARED_LET_STOP))
            return {}
        _append(sp, dict(base, act=REFUSED_UNDECLARED))
        return {"decision": "block", "reason": "This turn ended without a state. " + HOW_TO_DECLARE}
    state, detail = got
    row = dict(base, act=DECLARED, state=state, detail=detail)
    if state != RUNNABLE:
        _append(sp, row)
        return {}
    n = reprompts_so_far(rows, sid, pid)
    if n < REPROMPT_CAP:
        _append(sp, dict(row, act=REPROMPTED, n=n + 1))
        return {"decision": "block",
                "reason": (f"F250 / CL-926 part (2): you declared RUNNABLE ({detail}). Do that step now; nobody else "
                           f"will prompt you. Re-prompt {n + 1} of at most {REPROMPT_CAP}. If you cannot act, "
                           "declare what you wait on instead.")}
    _append(sp, dict(row, act=CAP_REACHED, n=n))
    post_notice(live, to=ASSISTANT, frm=session, kind="loop", on=at[:10], at=at,
                text=(f"{session} declared RUNNABLE ({detail}) and stopped {n + 1} times in a row on one prompt; "
                      f"re-prompted {n} times, then let stop (F250 / CL-926 part 2). It needs a look."))
    return {}


# ------------------------------------------------------------------------------------------------ notices (part 4)

def post_notice(live, *, to: str, frm: str, kind: str, text: str, on: str, at: str = "", ref: str = "") -> dict:
    """Append one notice addressed to session `to`. Its id is the record's row count at the time of writing plus
    its addressee, so ids are unique within the record without a clock."""
    p = notices_path(live)
    from adaptive_apex.governance import locked_append
    with locked_append.pair_lock(p):
        n = len(_rows(p))
        row = {"verb": "notice", "id": f"N{n + 1}-{to}", "to": to, "from": frm, "kind": kind, "text": text,
               "on": on, "at": at, "ref": ref}
        _append(p, row)
    return row


def pending(live, to: str) -> List[dict]:
    """Notices addressed to `to` with no `delivered` row, in record order."""
    rows = _rows(notices_path(live))
    done = {r.get("id") for r in rows if r.get("verb") == "delivered"}
    return [r for r in rows if r.get("verb") == "notice" and r.get("to") == to and r.get("id") not in done]


def mark_delivered(live, ids: Iterable[str], *, by: str, on: str, at: str = "") -> None:
    for i in ids:
        _append(notices_path(live), {"verb": "delivered", "id": i, "by": by, "on": on, "at": at})


def waiters_on(state, session: str, cluster: str) -> List[Tuple[str, str]]:
    """The (session, cluster) keys the claims fold records as WAITING on the holding (session, cluster)."""
    out = []
    for k, w in sorted(state.waiting.items()):
        if [session, cluster] in [list(h) for h in w.get("holders", [])] and k[0] != session:
            out.append(k)
    return out


def notify_release(live, state, session: str, cluster: str, *, on: str) -> List[List[str]]:
    """Part (4): tell each waiter of a released holding to claim again. `state` is the claims fold BEFORE the
    release. A waiting claim does not convert by itself (A14 step 1b.3, measured), so the notice asks for the
    re-claim rather than reporting a grant."""
    told = []
    for ws, wc in waiters_on(state, session, cluster):
        post_notice(live, to=ws, frm=session, kind="claim_released", on=on, ref=f"{session}/{cluster}",
                    text=(f"{session} released its claim for {cluster}, which your claim for {wc} was WAITING on. "
                          f"Claim again now: py -3.14 tools/fold_claim.py claim {wc} --session {ws} "
                          "(with the same units). F250 / CL-926 part 4."))
        told.append([ws, wc])
    return told
