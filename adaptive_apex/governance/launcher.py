r"""THE HANDS-OFF LAUNCHER (F252 / CL-935): a background session that has declared it waits to be cleared, and has
sat idle an hour, is stopped and started fresh on its next hand, without Hussain.

THE RULING BUILT (R-CL935-1, ledger dated note "R-CL935-1 RULED (CL-935)", ee2fc766, 2026-11-20, verbatim):
*"the launcher of (GA), at all hours: a session that has DECLARED it waits to be cleared and has been idle 60 minutes
is stopped with claude stop and started fresh on the next cluster of his approved batch; at most 2 launches per
session in the night window 21:00Z-10:00Z; a failed start is held for his morning; CL-692's switch stays as the
fail-safe; never --worktree, never claude rm; built only after R-CL926's declared states have run a week. His
one-time move of the sessions to background sessions stays his act."* No daily dollar cap (ledger 0766b79b, "no
cap"). Research, cost and the pre-registered gate: `research/R-F252-handsoff-launcher-cost.md` (prereg 8cc0ce64,
gate `scripts/mc_f252_launcher.py` 698ea1c3, results 59c48aa9); the build's FIX_DRILL note:
`research/R-CL935-launcher-build.md`.

THE GAP (R3). Nothing in the estate may end a context and start a fresh one. The dispatcher hands the next cluster
(at the owner's close submit, CL-667), the start hook prints it, and the session then sits until Hussain types
`/clear` and `/build-method`: 2 clears against 28 hour-long WAITING-CLEAR idles, 2026-11-20 to 11-29 (the build note,
"Measured on this tree").

WHAT THIS DOES. `plan` (pure) reads, for each estate session: the live agents (`claude agents --json`), the
declared-states record (`session_state.STATES_REL`), this module's own launch record (`LAUNCHES_REL`), the session's
undelivered notices, its bound tree and its hand, and returns per session a LAUNCH or a SKIP with its reason. A
session is launched only when ALL hold, each a plant of `tests/test_cl935_launcher.py`:
  * its newest row on the states record is a `declared` WAITING-CLEAR, at least `IDLE_S` old (P1, P2);
  * exactly one live agent bears its name, and that agent is a BACKGROUND session reading `idle` (P5 namesake, P6
    interactive; `amos-assistant` and a session with no bound tree are never touched);
  * no launch of it was made after that declaration (it would be the fresh context, not yet declared);
  * it is not HELD: a failed launch holds the session until a later declaration of its own shows somebody restarted
    it (P4; "a failed start is held for his morning");
  * inside the night window, fewer than `NIGHT_CAP` launches of it this night (P3); by day, fewer than `DAY_CAP`
    launches of it this day (P9; R-CL935-1's day window RULED "keep it same as night", addendum 1609);
  * no undelivered notice waits for it (P8: a relayed red or a ruling would land in a context about to be ended);
  * it HAS a hand: the dispatcher's start text names YOUR NEXT CLUSTER for it, or the dispatcher reads it free with
    a pick, and the hand is then made through `dispatcher.dispatch` before the launch (P7: never into nothing).
The act (`tools/launcher.py --run`, the edge): the hand if owed, then `claude stop <id>`, then
`claude --bg -n <name> "/build-method"` in the session's own bound tree; each outcome is a row of `LAUNCHES_REL`
carrying the OLD session id, so the stopped conversation can be resumed with `claude attach <id>`.

WHAT THE CHECK DOES NOT REQUIRE, and this does. The ruling asks for the stop-and-start on a declared idle; this
also refuses a namesake, refuses while a notice is undelivered (19 of 21 followed WAITING-CLEAR idles were prompted
again in the same context: the build note's measurement), records the old id of every stopped session so a launch
is reversible, and never launches twice into one declaration.

NOT DONE HERE, stated: nothing schedules it (the tick that runs `tools/launcher.py --run` is Hussain's typed act, as
is his one-time move of the sessions to background sessions; until then every live agent reads `interactive` and
nothing is launched). It never calls `claude rm` and never passes `--worktree` (`argv_stop`/`argv_start` assert it).
CL-692's switch is not read or changed: it stays the fail-safe, so a launch that fails leaves the session waiting
for his clear, as before.

*Dated addition, 2026-12-23 (F252, session A15; CL-1572 recast, CL-1573, and a failed launch's hand):* three things
the first launches on the live record showed (`data/governance/launches.jsonl`, 2026-12-23).
  * CL-1573: `claude stop` takes the agent's short job `id`, never its `sessionId` (every launch failed "No session
    matching '<uuid>'"). The decision carries both: `agent_id` (the job id, what stop and attach take) and
    `session_id`; the record keeps both (`old_id`, `old_session_id`).
  * CL-1572, RECAST: a skip that read BUSY was right (the sessions were working). The defect was upstream of it: a
    WAITING-CLEAR declared in an EARLIER context of the same job (a `/clear` keeps the job id and changes the
    sessionId) was read as the live context's own. A launch now needs the newest declaration's `session_id` to be
    the live agent's `sessionId` (`EARLIER_CONTEXT` otherwise; a row with no `session_id` proves nothing and is
    read the same way). No number is added.
  * A failed launch gives back a hand it made itself (`tools/launcher.py` `act`): the hand of a `pick` is released
    through `assignments.release`, so the session is not left holding a cluster it never started (F330 with A11).
    A `handed` hand was the dispatcher's before the launch and is kept.

DETERMINISM (S8): no clock is read here; `now` (epoch seconds, UTC) is a parameter, read once at the tool's edge.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.governance import session_state as SS

LAUNCHES_REL = os.path.join("data", "governance", "launches.jsonl")

#: R-CL935-1 (ruled, ee2fc766): ~~"idle 60 minutes"~~ (IDLE_S = 60 * 60). *Dated note, 2026-12-22 (F252 / CL-1553,
#: session A15): RULED by Hussain, ledger addendum 1870, "10 minutes".*
IDLE_S = 10 * 60
#: R-CL935-1 (ruled, ee2fc766): ~~"at most 2 launches per session in the night window 21:00Z-10:00Z"~~ (NIGHT_CAP = 2).
#: *Dated note, 2026-12-22: RULED by Hussain, ledger addendum 1881, "lets jump restarts to 5 per session".*
NIGHT_CAP = 5
NIGHT_START_H, NIGHT_END_H = 21, 10
#: R-CL935-1's day window, RULED (ledger addendum 1609, b08508b1): "keep it same as night", at most 2 launches
#: per session in the day window 10:00Z-21:00Z. Overturns the PROVISIONAL None of addendum 1582.
#: *Dated note, 2026-12-22: addendum 1881 raises it with the night cap (1609 keeps the two the same): 5.*
DAY_CAP: Optional[int] = 5

STARTED, FAILED, SKIPPED = "started", "failed", "skipped"
LAUNCHER = "launcher"
START_PROMPT = "/build-method"

# skip reasons, each the words a plant reads
NOT_WAITING = "newest record is not a declared WAITING-CLEAR"
NOT_IDLE_LONG = f"declared WAITING-CLEAR under {IDLE_S // 60} minutes ago"
NO_AGENT = "no live agent bears the name"
NAMESAKE = "more than one live agent bears the name (namesake)"
INTERACTIVE = "the live agent is not a background session"
BUSY = "the live agent is not idle"
EARLIER_CONTEXT = "declared in an earlier context: the newest declaration's session_id is not the live agent's"
EXCLUDED = "never launched: the assistant, or no bound tree"
LAUNCHED_ALREADY = "already launched after its newest declaration"
HELD = "HELD: a failed launch, until a later declaration of its own"
NIGHT_BOUND = f"night bound reached ({NIGHT_CAP} launches this night)"
DAY_BOUND = f"day bound reached ({DAY_CAP} launches this day)"
NOTICE_PENDING = "an undelivered notice waits for it"
NO_HAND = "no hand: no YOUR NEXT CLUSTER and not free with a pick"


@dataclass(frozen=True)
class Hand:
    """What the dispatcher says of a session: `handed` (start text names YOUR NEXT CLUSTER), `pick` (free, with a
    pick the launcher must hand first), or `none`."""
    kind: str
    cluster: str = ""
    why: str = ""


@dataclass
class Decision:
    session: str
    launch: bool
    reason: str
    agent_id: str = ""
    tree: str = ""
    hand: Optional[Hand] = None
    detail: Dict[str, object] = field(default_factory=dict)
    #: F252 / CL-1573: the live agent's `sessionId`, recorded beside `agent_id` (its job id, what `claude stop` takes)
    session_id: str = ""

    def stop_argv(self) -> List[str]:
        return argv_stop(self.agent_id)

    def start_argv(self) -> List[str]:
        return argv_start(self.session)


def argv_stop(agent_id: str) -> List[str]:
    out = ["claude", "stop", agent_id]
    assert "rm" not in out[1:2] and "--worktree" not in out
    return out


def argv_start(session: str) -> List[str]:
    out = ["claude", "--bg", "-n", session, START_PROMPT]
    assert "--worktree" not in out and "rm" not in out[1:2]
    return out


def epoch(iso: str) -> float:
    return _dt.datetime.strptime(iso[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=_dt.timezone.utc).timestamp()


def iso(ts: float) -> str:
    return _dt.datetime.fromtimestamp(ts, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def night_of(ts: float) -> Optional[str]:
    """The night a moment falls in, named by the date it began on (21:00Z), or None by day."""
    t = _dt.datetime.fromtimestamp(ts, _dt.timezone.utc)
    if t.hour >= NIGHT_START_H:
        return t.date().isoformat()
    if t.hour < NIGHT_END_H:
        return (t.date() - _dt.timedelta(days=1)).isoformat()
    return None


def day_of(ts: float) -> Optional[str]:
    t = _dt.datetime.fromtimestamp(ts, _dt.timezone.utc)
    return None if night_of(ts) is not None else t.date().isoformat()


def launches_path(live) -> Path:
    return Path(live) / LAUNCHES_REL


def read_launches(live) -> List[dict]:
    return SS._rows(launches_path(live))


def record(live, row: dict) -> None:
    SS._append(launches_path(live), row)


def _attempts(launches: Iterable[dict], session: str) -> List[dict]:
    return [r for r in launches if r.get("session") == session and r.get("verb") in (STARTED, FAILED)]


def decide(session: str, *, now: float, agents: Sequence[Mapping], states: Sequence[Mapping],
           launches: Sequence[Mapping], pending: int, tree: str, hand: Hand) -> Decision:
    """One session's LAUNCH or SKIP, with its reason. Pure: every input is given."""
    if session == SS.ASSISTANT or not tree:
        return Decision(session, False, EXCLUDED)
    mine = [r for r in states if r.get("session") == session]
    newest = mine[-1] if mine else None
    if newest is None or newest.get("act") != SS.DECLARED or newest.get("state") != SS.WAITING_CLEAR:
        return Decision(session, False, NOT_WAITING)
    since = now - epoch(str(newest.get("at")))
    if since < IDLE_S:
        return Decision(session, False, NOT_IDLE_LONG, detail={"idle_s": since})
    named = [a for a in agents if a.get("name") == session]
    if not named:
        return Decision(session, False, NO_AGENT)
    if len(named) > 1:
        return Decision(session, False, NAMESAKE)
    agent = named[0]
    # ~~aid = str(agent.get("sessionId") or agent.get("id") or "")~~ (F252 / CL-1573, 2026-12-23: `claude stop` takes
    # the short job `id`; the uuid failed every launch)
    sid = str(agent.get("sessionId") or "")
    aid = str(agent.get("id") or sid)
    if agent.get("kind") != "background":
        return Decision(session, False, INTERACTIVE, aid, session_id=sid)
    if not sid or str(newest.get("session_id") or "") != sid:      # CL-1572 recast: not this context's declaration
        return Decision(session, False, EARLIER_CONTEXT, aid, session_id=sid)
    if agent.get("status") != "idle":
        return Decision(session, False, BUSY, aid, session_id=sid)
    declared_at = epoch(str(newest.get("at")))
    tries = _attempts(launches, session)
    if any(epoch(str(r.get("at"))) >= declared_at for r in tries if r.get("verb") == STARTED):
        return Decision(session, False, LAUNCHED_ALREADY, aid, session_id=sid)
    fails = [r for r in tries if r.get("verb") == FAILED]
    if fails:
        last_fail = epoch(str(fails[-1].get("at")))
        if not any(r.get("act") == SS.DECLARED and epoch(str(r.get("at"))) > last_fail for r in mine):
            return Decision(session, False, HELD, aid, session_id=sid)
    night = night_of(now)
    if night is not None:
        if sum(1 for r in tries if night_of(epoch(str(r.get("at")))) == night) >= NIGHT_CAP:
            return Decision(session, False, NIGHT_BOUND, aid, session_id=sid)
    elif DAY_CAP is not None:
        day = day_of(now)
        if sum(1 for r in tries if day_of(epoch(str(r.get("at")))) == day) >= DAY_CAP:
            return Decision(session, False, DAY_BOUND, aid, session_id=sid)
    if pending:
        return Decision(session, False, NOTICE_PENDING, aid, session_id=sid)
    if hand.kind not in ("handed", "pick") or not hand.cluster:
        return Decision(session, False, NO_HAND, aid, session_id=sid)
    return Decision(session, True, f"LAUNCH onto {hand.cluster} ({hand.kind})", aid, tree, hand,
                    detail={"idle_s": since, "night": night}, session_id=sid)


def plan(sessions: Iterable[str], *, now: float, agents: Sequence[Mapping], states: Sequence[Mapping],
         launches: Sequence[Mapping], pending: Mapping[str, int], trees: Mapping[str, str],
         hands: Mapping[str, Hand]) -> List[Decision]:
    return [decide(s, now=now, agents=agents, states=states, launches=launches, pending=int(pending.get(s, 0)),
                   tree=trees.get(s, ""), hand=hands.get(s, Hand("none"))) for s in sessions]


def row_for(d: Decision, *, verb: str, now: float, new_id: str = "", words: str = "") -> dict:
    return {"at": iso(now), "on": iso(now)[:10], "session": d.session, "verb": verb, "old_id": d.agent_id,
            "old_session_id": d.session_id, "new_id": new_id, "tree": d.tree, "cluster": d.hand.cluster if d.hand else "",
            "hand": d.hand.kind if d.hand else "", "reason": d.reason, "words": words[-400:],
            "by": LAUNCHER}


def skip_worth_recording(d: Decision, launches: Sequence[Mapping]) -> bool:
    """A skip of a session past the hour is recorded once per reason, so every hour-long WAITING-CLEAR ends in a
    launch or a recorded reason without one row per tick."""
    if d.launch or d.reason in (NOT_WAITING, NOT_IDLE_LONG, EXCLUDED):
        return False
    mine = [r for r in launches if r.get("session") == d.session]
    return not mine or mine[-1].get("reason") != d.reason or mine[-1].get("verb") != SKIPPED


#: F252, 2026-12-23 (session A15; amos-assistant's finding: at 17:55Z `claude stop cb940102` printed "stopped
#: cb940102" and the job was still alive and idle at 18:40Z, so two A12s ran in wt-A12 and CL-1553 refused A12's
#: claims). After the stop the edge reads the live agents up to STOP_POLLS times, STOP_POLL_S apart, and starts
#: nothing while the stopped job, or any live agent bearing the session's name, is still listed. CHOSEN A PRIORI
#: (R1): 20 polls 3 s apart (a minute) covers a session finishing its last tool call; NOT a decision-path number in
#: the sense of FIX_DRILL step 6: on running out, nothing is started, the launch is recorded FAILED (held, and its
#: hand given back), so the number moves only how long a tick waits, never what is decided.
STOP_POLLS, STOP_POLL_S = 20, 3.0


def still_listed(agents: Sequence[Mapping], d: "Decision") -> List[str]:
    """The live agents that keep a launch from starting: the stopped job itself (its job `id` or its `sessionId`),
    or ANY live agent bearing the session's name. `claude agents --json` without `--all` lists live jobs only."""
    out = []
    for a in agents:
        if (d.agent_id and a.get("id") == d.agent_id) or (d.session_id and a.get("sessionId") == d.session_id) \
                or a.get("name") == d.session:
            out.append(str(a.get("id") or a.get("sessionId") or a.get("pid")))
    return out


# ------------------------------------------------------------------------------------------------------ the nudge
# Hussain, 2026-12-23, relayed verbatim by amos-assistant: *"along with the dispatcher can we have a nudge setup
# created as well so whichever agent shows state as waiting on somthing the dispatcher gives them a nudge and th ones
# waiting for a clear get swapped"*, then narrowed: *"let's keep it lean by design the dispatcher should be doing it
# when it checks for sessions ready to clear. 10 mins per nudge is okay"*. So: no new loop. The launcher's own pass
# (every 10 minutes) posts one `nudge` notice, through the notices record every session's `notice_wait` hook already
# delivers, to a session whose newest declaration is a WAITING-EVENT or WAITING-HUSSAIN of its LIVE context.

#: Hussain's figure (above): "10 mins per nudge is okay". A declaration this old is nudged, and no session is
#: nudged twice inside it.
NUDGE_S = 10 * 60
NUDGE_STATES = (SS.WAITING_EVENT, SS.WAITING_HUSSAIN)
NUDGE_KIND = "nudge"


def nudge_due(session: str, *, now: float, agents: Sequence[Mapping], states: Sequence[Mapping],
              notices: Sequence[Mapping], tree: str) -> Optional[Tuple[str, str]]:
    """(the notice's text, its ref) when `session` is owed a nudge now, else None. Pure: every input is given.

    Owed only when ALL hold: a builder with a bound tree (never amos-assistant, which has its own ruled timer); its
    newest states row is a `declared` WAITING-EVENT or WAITING-HUSSAIN at least `NUDGE_S` old; exactly one live
    agent bears the name, it reads `idle` (a busy one is already awake) and its `sessionId` is that declaration's
    `session_id` (an earlier context's wait is not the live one's, as for the swap, CL-1572); no nudge to it was
    posted in the last `NUDGE_S`; and no nudge to it is still undelivered (they never stack: a session that does not
    wake is nudged once, not six times an hour). WAITING-CLEAR is the swap's (`decide`), not the nudge's."""
    if session == SS.ASSISTANT or not tree:
        return None
    mine = [r for r in states if r.get("session") == session]
    newest = mine[-1] if mine else None
    if newest is None or newest.get("act") != SS.DECLARED or newest.get("state") not in NUDGE_STATES:
        return None
    at = str(newest.get("at") or "")
    if not at or now - epoch(at) < NUDGE_S:
        return None
    named = [a for a in agents if a.get("name") == session]
    if len(named) != 1 or named[0].get("status") != "idle":
        return None
    sid = str(named[0].get("sessionId") or "")
    if not sid or str(newest.get("session_id") or "") != sid:
        return None
    delivered = {r.get("id") for r in notices if r.get("verb") == "delivered"}
    for r in notices:
        if r.get("verb") != "notice" or r.get("to") != session or r.get("kind") != NUDGE_KIND:
            continue
        if r.get("id") not in delivered:
            return None
        if r.get("at") and now - epoch(str(r["at"])) < NUDGE_S:
            return None
    detail = str(newest.get("detail") or "").strip()
    text = (f"NUDGE from the launcher (every {NUDGE_S // 60} minutes, Hussain 2026-12-23): you declared "
            f"{newest.get('state')}{' ' + detail if detail else ''} at {at}; re-check now whether it has happened "
            f"(a background task finished, a ruling on the ledger, a claim released, a reply in). If it has, "
            f"continue; if not, end the turn declaring your state again.")
    return text, f"{sid}@{at}"


# --------------------------------------------------------------- a held hand, and a hand with no live agent (A11)
# F252, 2026-12-23 (session A15; Hussain: "A11 is dead for two hours?", relayed by amos-assistant). A11 declared
# WAITING-CLEAR at 18:27Z holding F04-SHAPE-MAP-COVERAGE#7 OPEN, handed by amos-assistant: `dispatcher.start_lines`
# names only hands the DISPATCHER wrote (`dispatched_hands`), so the pass read "no hand" (18:45Z); its agent then
# vanished, and every tick read NO_AGENT and told nobody until the assistant restarted it by hand at 20:28Z.

MISSING_KIND = "agent_missing"


def held_hand(busy: Sequence[Tuple[str, str]]) -> Hand:
    """The hand a session HOLDS when the dispatcher's start text names none: the first of `busy`
    (`assignments.busy_hands`, the hands still its work, a hand that only awaits its queued close left out), or
    `none`. A hand amos-assistant made by `tools/assignments.py hand` is a hand like any other."""
    for key, why in busy:
        return Hand("handed", str(key).split("#", 1)[0], f"held, not dispatched: {why}")
    return Hand("none", "", "holds no hand that is still its work")


def missing_agent_due(session: str, *, now: float, agents: Sequence[Mapping], states: Sequence[Mapping],
                      busy: Sequence[Tuple[str, str]], notices: Sequence[Mapping], tree: str,
                      revived: Optional[Mapping] = None) -> Optional[Tuple[str, str]]:
    """(the notice's text, its ref) for amos-assistant when `session`, a builder with a bound tree, holds a hand
    still its work, NO live agent bears its name, and its newest states row is at least `IDLE_S` old; once per
    newest row (the ref), never every tick. Pure; it starts nothing itself.

    F252 / CL-1679 (2026-12-24, A15; reported by amos-assistant): as built at bd52486d this said "It FLAGS and
    starts nothing" and the notice said "Nothing restarts it", which addendum 1975's revive (cbc4e4f8) made false:
    the same pass then revived the session, and the assistant, acting on the notice, started a duplicate A9. The
    pass now decides the revive FIRST and passes what happened as `revived` ({"verb": STARTED | FAILED | None,
    "reason", "new_id", "at"}), so the one notice says the session was REVIVED (with its job id: do not start it
    again) or NOT revived and why (a cap, HELD, already launched, a failed start, a read-only pass), with the start
    command only then. `revived` None reads as "no revive was decided" and keeps the start command."""
    if session == SS.ASSISTANT or not tree or not busy:
        return None
    if any(a.get("name") == session for a in agents):
        return None
    mine = [r for r in states if r.get("session") == session]
    newest = mine[-1] if mine else None
    at = str((newest or {}).get("at") or "")
    if not at or now - epoch(at) < IDLE_S:
        return None
    ref = f"{session}@{at}"
    if any(r.get("verb") == "notice" and r.get("kind") == MISSING_KIND and r.get("ref") == ref for r in notices):
        return None
    hands = ", ".join(str(k).split("#", 1)[0] for k, _ in busy)
    head = (f"{session} holds {hands} and no live agent bore its name; its newest state row is "
            f"{(newest or {}).get('state') or (newest or {}).get('act')} at {at}. ")
    rv = dict(revived or {})
    start = f"start it in {tree} (claude --bg -n {session} /build-method) or release the hand"
    if rv.get("verb") == STARTED:
        body = (f"The launcher REVIVED it at {rv.get('at') or iso(now)} (job {rv.get('new_id') or 'id not printed'}) "
                f"in {tree} (addendum 1975): do NOT start it again; a further vanish is told again.")
    elif rv.get("verb") == FAILED:
        body = f"The launcher's revive FAILED: {rv.get('reason') or 'no reason printed'}. Nothing else restarts it: {start}."
    else:
        body = f"NOT revived: {rv.get('reason') or 'no revive was decided'}. Nothing else restarts it: {start}."
    return head + body + " F252, the launcher's pass.", ref


#: Addendum 1975, RULED by Hussain 2026-12-23, "yes": *"a bound builder session that holds an open hand and has no
#: live agent is started by the launcher with `claude --bg -n <name> /build-method` in its bound tree, counted
#: against the same day and night caps as any launch, with the agent_missing notice still sent"*.
REVIVE = "REVIVE: no live agent and a held hand"


def revive(session: str, *, now: float, agents: Sequence[Mapping], states: Sequence[Mapping],
           launches: Sequence[Mapping], busy: Sequence[Tuple[str, str]], tree: str) -> Decision:
    """The START (no stop: there is no agent to stop) of a vanished builder holding a hand, or a SKIP with its
    reason. Pure. Owed only when ALL hold: a builder with a bound tree (never amos-assistant); NO live agent bears
    its name; it holds a hand still its work (`held_hand(busy)`); its newest states row is at least `IDLE_S` old; no
    launch of it was STARTED after that row (never twice on one row); not HELD by a failed launch since that row;
    and inside the same night or day cap as every launch (`NIGHT_CAP`, `DAY_CAP`)."""
    if session == SS.ASSISTANT or not tree:
        return Decision(session, False, EXCLUDED)
    if any(a.get("name") == session for a in agents):
        return Decision(session, False, "a live agent bears the name: decide's, not revive's")
    hand = held_hand(busy)
    if hand.kind != "handed":
        return Decision(session, False, NO_HAND)
    mine = [r for r in states if r.get("session") == session]
    at = str((mine[-1] if mine else {}).get("at") or "")
    if not at or now - epoch(at) < IDLE_S:
        return Decision(session, False, NOT_IDLE_LONG)
    since = epoch(at)
    tries = _attempts(launches, session)
    if any(epoch(str(r.get("at"))) >= since for r in tries if r.get("verb") == STARTED):
        return Decision(session, False, LAUNCHED_ALREADY)
    if any(epoch(str(r.get("at"))) >= since for r in tries if r.get("verb") == FAILED):
        return Decision(session, False, HELD)
    night = night_of(now)
    if night is not None:
        if sum(1 for r in tries if night_of(epoch(str(r.get("at")))) == night) >= NIGHT_CAP:
            return Decision(session, False, NIGHT_BOUND)
    elif DAY_CAP is not None:
        day = day_of(now)
        if sum(1 for r in tries if day_of(epoch(str(r.get("at")))) == day) >= DAY_CAP:
            return Decision(session, False, DAY_BOUND)
    return Decision(session, True, f"{REVIVE} onto {hand.cluster}", "", tree, hand,
                    detail={"idle_s": now - since, "night": night})


_BACKGROUNDED = re.compile(r"^\s*backgrounded\s*·\s*([0-9a-f]{6,})\b", re.M)


def new_job_id(words: str) -> str:
    """F252, 2026-12-23 (session A15; reported by amos-assistant from the first live launches at 17:55Z): the new
    session's job id, read from the start's own line *"backgrounded · <id> · <name>"*; "" when no such line was
    printed. The launch record's `new_id` had held the last line of the CLI's usage block (*"claude stop 58455ce6
    stop this session"*), which no reader can take for an id."""
    m = _BACKGROUNDED.search(words or "")
    return m.group(1) if m else ""


def json_agents(text: str) -> List[dict]:
    got = json.loads(text or "[]")
    return [a for a in got if isinstance(a, dict)]
