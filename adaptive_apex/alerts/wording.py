"""What an alert says to the person reading it on a phone (F129 / CL-539).

Hussain, 2026-11-04, verbatim: *"alerts on telegram are gibberish. it shouldve said clearly it
needs ibkr login"*. Every rule's body was written for an engineering session. A page owes its
reader three things: what happened, what it means, and the one act that is his, if any.

This module is the phone copy and nothing else. It decides no tier and no condition, and it reads
only the candidate `rules.py` built. The rule's own lines stay as they were: gates and tests read
them, and they remain the engineering record. The key and the source are dropped from the phone
copy and stay on the outbox row (R-CL539-1, the row's one stated preference: provisional).

The "yours" line says plainly when nothing is his. A rule with no entry here renders its own lines
under a mark saying so, and `tests/test_cl539_alert_wording.py` fails on any rule with no entry.
"""
from __future__ import annotations

from typing import Callable, Dict, Tuple

NOTHING = "Nothing is needed from you."
ASK_SESSION = "Yours: ask a session to look at it. There is nothing to do from your phone."

#: What stops when each standing loop stops, in words. A loop not listed reads the default.
LOOP_MEANS: Dict[str, str] = {
    "creation": "No new strategies are being tried until it is back.",
    "tester": "The paper book is not being stepped or judged until it is back.",
    "fabric": "The list of instruments to look at is not being refreshed.",
    "alerts": "Telegram alerts are not being sent.",
    "executor": "Commands signed in the run room are not being run.",
    "fill_capture": "Fills at the venues are not being recorded.",
    "venue_fees": "What the venues charge is not being measured.",
    "regime": "The market regime reading is not being updated.",
    "cross_asset": "The cross-asset regime reading is not being updated.",
}
LOOP_MEANS_DEFAULT = "Its measurements are not being updated."


def _line(c, i: int) -> str:
    return str(c.lines[i]) if len(c.lines) > i else ""


def _kill_unreadable(c):
    return ("Trading is stopped: the kill switch file is missing or cannot be read.",
            "The live bot halts and cancels its orders while this stands.",
            "Yours: ask a session to check the file. Writing it back on is a person's act.")


def _kill(c):
    return (f"Trading is stopped: the kill switch tripped ({c.source_id}).",
            "All new live orders are halted.",
            "Yours: re-arming is your signed act in the run room, once you know why it tripped.")


def _stuck(c):
    return ("A live order has been waiting too long with no fill: " + _line(c, 0).split(" (timeout")[0] + ".",
            "It may still be open at the venue, and the system reads it as a quiet strategy.",
            "Yours: check the order at the venue, or ask a session to.")


def _live_halt(c):
    lead = ("The live trading engine has stopped itself: " if c.key.startswith("live_halt:lifecycle:")
            else "The live engine has stopped sending orders after the venue refused them repeatedly: ")
    return (lead + _line(c, 0) + ".",
            "Nothing new is traded until it is re-enabled. Until then it reads as a quiet strategy.",
            "Yours: an authorised person re-enables it after checking the account at the venue, or ask a session to look first.")


def _daemon(c):
    n = str(c.source_id)
    return (f"The {n} loop has stopped, and the manager has not brought it back after more than ten minutes.",
            LOOP_MEANS.get(n, LOOP_MEANS_DEFAULT), ASK_SESSION)


def _order(c):
    return ("A health check on the path to real orders is failing.",
            "No order has been placed because of this alert. The fault is open until a session closes it.",
            NOTHING + " A session works it from the run room's list.")


def _station(c):
    return (f"Paper testing keeps failing at one step: {c.source_id}.",
            "The strategies behind that step are not moving forward until it passes.",
            ASK_SESSION)


def _loop_error(c):
    """F211 / CL-1248: a standing loop is writing its own failure onto every cycle."""
    return (f"The {c.source_id} loop has recorded its own failure on every cycle for a while now. "
            + _line(c, 0),
            "It is still running, so nothing looks down, but the part of its work that fails is not "
            "happening: what it learns or records there is standing still.",
            ASK_SESSION)


def _input(c):
    return ("A decision is waiting for your input: " + _line(c, 0), "Only your answer closes this.",
            "Yours: answer it with /rulings, or in session.")


def _t2(c):
    state = str(c.title).replace("T2 VERDICT: ", "")
    why = _line(c, 1)
    return (f"Paper testing reached a verdict on {c.source_id}: {state}."
            + (f" Reason on the record: {why}" if why else ""),
            "It only says what the paper test decided. No live order follows from this message.",
            NOTHING)


def _cost(c):
    return (f"What {c.source_id} really costs no longer matches what the system charges for it.",
            "Results for that instrument are being judged on the wrong cost until the record changes.",
            "Yours: a new cost figure needs your ruling, and it will be brought to you with the numbers.")


def _register(c):
    return (f"A strategy passed on {c.source_id}, but there is no cost record for it, so it cannot go further.",
            "It waits at the final paper test until the instrument has a cost.",
            "Yours: registering a cost needs your ruling, and it will be brought to you with the numbers.")


def _fidelity(c):
    return (f"Real fills on {c.source_id} disagree with the cost the system charges.",
            "That strategy's cost figure looks wrong, measured on the venue's own fills.",
            "Yours: changing the figure needs your ruling, and it will be brought to you.")


def _stale(c):
    return (f"Prices for {c.source_id}, which the system trades, have stopped updating. " + _line(c, 0),
            "Decisions on that instrument are working from old prices.",
            ASK_SESSION)


def _ruling(c):
    text = _line(c, 0).split(": ", 1)[-1]
    return ("A decision has been raised for you: " + text,
            "The work behind it waits for your answer.",
            "Yours: the assistant session brings it to you one at a time.")


def _executor(c):
    return (f"A command signed in the run room failed to run ({c.source_id}).",
            "That command did not do its work.",
            ASK_SESSION)


def _register_shape(c):
    return (f"An editor changed the shape of the work register ({c.source_id}).",
            "Sessions cannot read their list of open work until it is repaired. Keep that file closed in Obsidian.",
            ASK_SESSION)


def _governing_copies(c):
    return (f"The architecture or decision records read differently in the vault you open and in its "
            f"saved history ({c.source_id}).",
            "A session and a check can each be reading different governing text. The ledger says which "
            "is ratified.",
            ASK_SESSION)


def _shared_file(c):
    return (f"A shared record lost content: {c.source_id} ({c.title.split()[-1].lower().replace('_', ' ')}).",
            "Any session's unsaved additions to it since the last copy may be gone. A copy from before the "
            "loss is kept.",
            ASK_SESSION)


def _chain(c):
    return ("The record of fills and lessons is refusing new entries.",
            "Nothing new is recorded in it until it is repaired, and the learned page reads empty.",
            ASK_SESSION)


def _assignment(c):
    return (f"A build handed to a session is not finishing: {c.source_id}.",
            "That work is not moving.",
            "Yours: the assistant session raises it with you if it needs a decision.")


def _close_result(c):
    return (f"A finished close did not close and no one has passed it on: {c.source_id}.",
            "That build stays open until its owner sees why. Whether the cause is the owner's own work, "
            "another session's or the machine is in the result.",
            "Yours: ask the assistant session to pass it on. There is nothing to do from your phone.")


def _ibkr(c):
    since = str(c.lines[0]).split(" since ", 1)[-1] if c.lines else ""
    if c.source_id == "GATEWAY_DOWN":
        what = f"The IBKR gateway on this machine is not running (since {since})."
        act = "Yours: start the IBKR gateway on this machine, then log in at its page, https://localhost:5000."
    elif c.source_id == "NOT_AUTHENTICATED":
        what = f"IBKR needs a login (logged out since {since})."
        act = ("Yours: log in at the gateway's page, https://localhost:5000. The estate keeps it alive after "
               "that; if IBKR ends the session, this page comes back.")
    elif c.source_id == "READS_FAILING":
        since = str(c.lines[0]).split(" since ", 1)[-1].split(" (", 1)[0] if c.lines else ""
        what = f"The IBKR gateway says it is logged in, but reading the account fails (since {since})."
        act = "Yours: log out and in again at https://localhost:5000; if it still fails, ask a session to look."
    else:
        what = f"The IBKR gateway is answering with errors (since {since})."
        act = "Yours: log in again at https://localhost:5000; if it still errors, ask a session to look."
    return (what,
            "Nothing at IBKR is being read: fills, positions and orders there are not recorded, and those "
            "hours cannot be counted as checked.",
            act)


#: The start of a candidate's key -> how it reads. Longest match wins.
def _convention(c):
    return (f"The yearly check on a rule family's default setting found a better one: {c.lines[0]}",
            "Nothing has changed. The next attempt in that family keeps today's setting, and re-fitting "
            "on recent results has measured worse than the book, so a mark here is a question, not a fix.",
            "Yours: rule on this one setting, adopt or decline. It keeps paging until you answer.")


def _clear_submit(c):
    return (f"{c.source_id} has finished its cluster and submitted it for its close: {c.lines[0]}.",
            "That session holds its whole last build in its context. One cluster per context window is your "
            "rule, so it waits for a clear before it starts the next.",
            "Yours: /clear that session, then type /build-method. This goes away once it is cleared.")


def _clear_refused(c):
    return (f"A session was stopped from starting a second build without a clear, and no one has passed it on: "
            f"{c.lines[0]}.",
            "That session is waiting. Nothing it built is lost.",
            "Yours: /clear that session, then type /build-method. The assistant session passes these on; this "
            "page means it has not.")


def _clear_switch(c):
    return (f"A change to the clear switch was found that no ruling of yours authorises: {c.lines[0]}.",
            f"It was ignored. {c.lines[1] if len(c.lines) > 1 else ''}".strip(),
            "Yours: nothing, unless you meant to change the switch; then rule it to the assistant session.")


def _clear_recorded(c):
    return (f"With the clear switch OFF, a session started a second build in one context window: {c.lines[0]}.",
            "Nothing was stopped, as you set it.",
            "Yours: nothing. This is the list you asked for while the switch is OFF.")


def _nightly(c):
    """F120 / CL-726: the health nightly's scheduled task keeps ending without completing."""
    missing = "missing-after:" in c.key
    return (("The nightly health check did not run last night, or its end was not seen."
             if missing else "The nightly health check did not complete last night."),
            "No health readings are being made, so a fault elsewhere would go unseen until it runs again.",
            ASK_SESSION)


def _zero_tolerance(c):
    """F201 / I59 P3 (R-CL114-2 provisional)."""
    return (f"A rule that must never break did break last night: {c.source_id}.",
            "It is one of the few checks with no tolerated rate (a gate applying a change by itself, "
            "the counted-trials pool touched, a bet sized past the 2x-Kelly bound, or history lost "
            "from a record that is only ever added to). Nothing is frozen by this message.",
            ASK_SESSION)


def _frozen(c):
    """F201 / CL-114."""
    return ("Part of the system has been frozen by the health checker: " + _line(c, 0) + ".",
            "That loop skips this one act until the finding behind it clears; the rest keeps running.",
            ASK_SESSION)


def _learning(c):
    """F283 / CL-1691 (addendum 2048): R's HARMS or below-expectation read on creation's learning."""
    harms = c.source_id == "HARMS"
    return (("Creation's learning is finding strategies LESS often than the no-learning control."
             if harms else
             "Creation's learning is shown to find strategies less than 1.25 times as often as "
             "the no-learning control, the expectation you set."),
            "The evidence is always-valid at every weekly read. The control share does not move on "
            "this; the learner keeps running.",
            "Yours: whether the learner is switched off or the expectation changed is your ruling.")



def _host_clock(c):
    """F298 / CL-1288: the host clock is further from real time than the live path trusts."""
    return ("This computer's clock is more than 1 second away from real time: " + _line(c, 0) + ".",
            "Every time-stamped decision the loops make assumes this clock; the live order path stops trusting "
            "its own deadlines beyond it. Windows Time on this machine syncs only now and then.",
            "Yours, if you want it fixed now: run `w32tm /resync` in an administrator terminal, "
            "or ask a session to set up a scheduled sync.")


WORDED: Dict[str, Callable] = {
    "learning_control:": _learning,
    "zero_tolerance:": _zero_tolerance, "freeze:": _frozen,
    "clear_submit:": _clear_submit, "clear_refused:": _clear_refused, "clear_switch:": _clear_switch,
    "clear_recorded:": _clear_recorded,
    "kill_switch_unreadable:": _kill_unreadable, "kill_switch:": _kill, "stuck_entry:": _stuck,
    "live_halt:": _live_halt,
    "daemon:": _daemon, "WO-": _order, "tester_station:": _station, "loop_error:": _loop_error, "input:": _input, "t2:": _t2,
    "cost:REGISTER:": _register, "cost:": _cost, "fidelity:": _fidelity, "stale:": _stale,
    "addendum:": _ruling, "executor_fault:": _executor, "register_shape:": _register_shape,
    "shared_file:": _shared_file, "governing_copies:": _governing_copies,
    "receipt_chain:": _chain, "assignment:": _assignment,
    "convention_proposal:": _convention, "close_result:": _close_result,
    "ibkr:": _ibkr, "nightly_task:": _nightly, "host_clock:": _host_clock,
}


def plain(c) -> Tuple[str, ...]:
    """(what happened, what it means, what is yours), or the rule's own lines under a mark."""
    for prefix in sorted(WORDED, key=len, reverse=True):
        if c.key.startswith(prefix):
            return tuple(WORDED[prefix](c))
    return ("(not yet put in plain words)",) + tuple(str(x) for x in c.lines)
