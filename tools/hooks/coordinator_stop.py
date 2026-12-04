"""Stop and UserPromptSubmit hook for the COORDINATOR role only (F149 / CL-616 role 2). NOT WIRED:
wiring is a .claude settings write, which is Hussain's typed act.

TWO MODES, chosen by the command's own argument and never by editing this file:
  report (the DEFAULT; Hussain ruled "a", ledger c86eda07: report-only for one week, then blocking is
          presented to him with the week's rate). Each would-be block and each would-be grounding note is
          one row of the append-only record `data/governance/coordinator_checks.jsonl`, and the hook
          returns nothing of its own: no block, no added context. (Since R-CL989-1, RULED in addendum
          1542 item 6, the prompt hook adds the figure check's WRONG and STALE lines in either mode; that
          is the figure check's consumer, not this experiment's act.)
  block   (only with `--mode block` in the settings entry): the Stop hook blocks the end of a turn whose
          reply ends on two or more decision asks, once, and the prompt hook adds one grounding line
          beside a bare "yes" that follows two or more open asks. Each act is recorded the same way.
An unknown mode reads as report: a typo can never start blocking.

THE DEFERRED-ASK TRACKER (F149 / CL-616, R-CL616-7's fix, ledger 675ca109; PROVISIONAL on
research/R-CL616-7-deferred-ask-tracker.md), block mode only: a blocked turn's later asks are appended to
`data/governance/coordinator_deferred.jsonl` as keyed items (D1, D2, ...) and the block's reason names the key; at his
next message ONE line names the oldest waiting item; each later reply clears what it asks or names, and a reminded
item passed over once is recorded and not reminded again (`coordinator_checks.tracker_*`). The queue is read from the
record, keyed by the role, so a clear loses nothing. Its own record, beside the one-question record, so that
record's rows are unchanged.

The asks come from adaptive_apex/governance/coordinator_checks.py. Silent for every other session and on
every error: a hook that fails must never hold a turn. The clock is read once, in `main`.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

COORDINATOR = "amos-assistant"
REPORT, BLOCK = "report", "block"
MODES = (REPORT, BLOCK)
RECORD_REL = os.path.join("data", "governance", "coordinator_checks.jsonl")
DEFERRED_REL = os.path.join("data", "governance", "coordinator_deferred.jsonl")
#: How much of a flagged reply's decision end a row keeps, so the week can be labelled from the record
#: alone. The decision end is the coordinator's own words to Hussain, never a tool output.
TAIL_CHARS = 1500


def mode_of(argv) -> str:
    """`--mode block` blocks; anything else, including no argument or a typo, reports."""
    args = list(argv or [])
    if "--mode" in args:
        i = args.index("--mode")
        if i + 1 < len(args) and args[i + 1] == BLOCK:
            return BLOCK
    return REPORT


def record_path(live) -> Path:
    return Path(live) / RECORD_REL


def state_path(session_id: str, base=None) -> Path:
    base = Path(base) if base else Path(tempfile.gettempdir()) / "amos_coordinator"
    return base / (("".join(c for c in str(session_id) if c.isalnum() or c in "-_") or "none") + ".json")


def _load(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:                       # noqa: BLE001 - absent or torn reads as empty
        return {"asks": [], "turns": 0, "stops": 0}


def _save(p: Path, state: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(state), encoding="utf-8")
    os.replace(tmp, p)


def _append(live, row: dict, rel: str = RECORD_REL) -> None:
    from adaptive_apex.governance import locked_append
    p = Path(live) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    locked_append.append_line(p, json.dumps(row, sort_keys=True, ensure_ascii=False))


def _deferred_rows(live) -> list:
    """The tracker's record; absent or torn lines read as nothing (a hook that fails must never hold a turn)."""
    out = []
    try:
        for line in (Path(live) / DEFERRED_REL).read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    except OSError:
        pass
    return out


def _tracker_stop(live, st: dict, msg: str, at: str) -> None:
    """Rule 4 and 5 on one reply: clears and the pass-over, appended; the reminded item forgotten once settled."""
    from adaptive_apex.governance import coordinator_checks as CC
    rows = _deferred_rows(live)
    rem = st.get("reminded")
    new = CC.tracker_on_reply(rows, msg, reminded_key=rem, his_question=bool(st.get("his_q")),
                              fresh=st.get("fresh") or [], at=at)
    for r in new:
        _append(live, dict(r, kind="coordinator_check", check="deferred_ask", session=COORDINATOR), DEFERRED_REL)
    if rem and any(r["key"] == rem for r in new):
        st["reminded"] = None
    st["replied"] = True


def handle(event: dict, *, session: str, mode: str = REPORT, live=None, at: str = "",
           base=None) -> dict:
    """The hook's JSON output for one event ({} is silence). In report mode it never blocks and never
    returns the one-question note; since R-CL989-1 (addendum 1542 item 6) a UserPromptSubmit in EITHER mode
    may return the figure check's WRONG and STALE lines (`coordinator_figure_check.next_turn_lines`).
    `live` is where the record lives (None writes no record: the unit-test seam); `at` is the time."""
    from adaptive_apex.governance import coordinator_checks as CC
    if session != COORDINATOR:
        return {}
    mode = mode if mode in MODES else REPORT
    p = state_path(event.get("session_id", ""), base)
    name = event.get("hook_event_name")
    sid = event.get("session_id")
    if name == "Stop":
        msg = str(event.get("last_assistant_message") or "")
        st = _load(p)
        found = CC.asks(msg)
        st["asks"] = (st.get("asks") or []) + found
        st["turns"] = int(st.get("turns") or 0) + 1
        st["stops"] = int(st.get("stops") or 0) + 1
        _save(p, st)
        reason = CC.stop_reason(msg, stop_hook_active=bool(event.get("stop_hook_active")))
        if mode == BLOCK and live is not None:
            _tracker_stop(live, st, msg, at)
            if reason:
                new, keys = CC.tracker_defer(_deferred_rows(live), found[1:], at=at, session_id=str(sid or ""))
                for r in new:
                    _append(live, dict(r, kind="coordinator_check", check="deferred_ask", session=COORDINATOR),
                            DEFERRED_REL)
                st["fresh"] = list(st.get("fresh") or []) + [r["key"] for r in new]
                waits = ", ".join(dict.fromkeys(keys))
                reason += (f" The other ask waits as {waits} (CL-616 queue) and comes back NEXT, after his answer, "
                           "before any new ask of yours.")
            _save(p, st)
        if not reason:
            return {}
        if live is not None:
            _append(live, {"kind": "coordinator_check", "check": "one_question", "mode": mode,
                           "act": "blocked" if mode == BLOCK else "would_block",
                           "at": at, "on": at[:10], "session_id": sid, "session": session,
                           "n_asks": len(found), "asks": [q[-200:] for q in found],
                           "decision_end": CC.tail(msg)[-TAIL_CHARS:],
                           "stops_seen": st["stops"]})
        return {"decision": "block", "reason": reason} if mode == BLOCK else {}
    if name == "UserPromptSubmit":
        st = _load(p)
        prompt = str(event.get("prompt") or "")
        open_asks = st.get("asks") or []
        note = CC.prompt_note(prompt, open_asks, int(st.get("turns") or 0))
        figure, seen = _figure_lines(live, st.get("fc_seen"))
        reminder = _tracker_prompt(live, st, prompt, at, sid) if mode == BLOCK and live is not None else None
        _save(p, {"asks": [], "turns": 0, "stops": int(st.get("stops") or 0), "fc_seen": seen,
                  "reminded": st.get("reminded"), "his_q": st.get("his_q"), "fresh": [],
                  "replied": st.get("replied", True)})
        figure = list(figure) + ([reminder] if reminder else [])
        # R-CL989-1 repair (ii), RULED (addendum 1542 item 6): the figure check's WRONG and STALE lines reach
        # the coordinator's next turn in EITHER mode. The report mode governs the one-question experiment
        # (EX-COORD-STOP-REPORT) only, and its own note below is still never returned in report mode.
        context = list(figure) + ([note] if note and mode == BLOCK else [])
        if not note:
            return _context(context)
        if live is not None:
            _append(live, {"kind": "coordinator_check", "check": "bare_yes", "mode": mode,
                           "act": "noted" if mode == BLOCK else "would_note",
                           "at": at, "on": at[:10], "session_id": sid, "session": session,
                           "prompt": prompt.strip()[:40], "n_asks": len(open_asks),
                           "asks": [q[-200:] for q in open_asks][-6:],
                           "replies_since_his_last": int(st.get("turns") or 0)})
        return _context(context)
    return {}


def _tracker_prompt(live, st: dict, prompt: str, at: str, sid) -> Optional[str]:
    """Rule 3: one line naming the oldest waiting item, at his message; not again for the same item when no reply
    came between (two messages in a row). Updates `st` in place; returns the line or None."""
    from adaptive_apex.governance import coordinator_checks as CC
    waiting = CC.tracker_waiting(_deferred_rows(live))
    st["his_q"] = "?" in (prompt or "")
    if not waiting:
        st["reminded"] = None
        return None
    head = waiting[0]
    if st.get("reminded") == head["key"] and not st.get("replied", True):
        return None
    st["reminded"], st["replied"] = head["key"], False
    _append(live, {"kind": "coordinator_check", "check": "deferred_ask", "act": CC.REMINDED, "key": head["key"],
                   "at": at, "session_id": sid, "session": COORDINATOR, "his_question": st["his_q"]}, DEFERRED_REL)
    return CC.tracker_reminder(head)


def _figure_lines(live, seen):
    """(lines, seen run ids) from the figure-check store; nothing without a live root (the unit-test seam)."""
    if live is None:
        return [], seen
    try:
        from adaptive_apex.governance import coordinator_figure_check as FC
        return FC.next_turn_lines(FC.read_rows(live), seen if isinstance(seen, list) else None)
    except Exception:                       # noqa: BLE001 - a hook that fails must never hold a turn
        return [], seen


def _context(lines) -> dict:
    if not lines:
        return {}
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": "\n".join(lines)}}


def main(argv: Optional[list] = None) -> int:
    try:
        if os.environ.get("AMOS_COORDINATOR_HOOK_CHILD"):
            return 0                                 # the figure checker's own session
        event = json.loads(sys.stdin.read() or "{}")
        from adaptive_apex.governance import live_root, shell_law as SL
        session, _ = SL.declared_session(event, os.environ, SL.SESSIONS_DIR)
        if session != COORDINATOR:
            return 0
        import datetime as _dt                       # the clock is read HERE, once (Standing rules)
        at = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
        out = handle(event, session=session, mode=mode_of(sys.argv[1:] if argv is None else argv),
                     live=live_root.live_root(str(ROOT)), at=at)
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception:                       # noqa: BLE001 - silent by design, see the docstring
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
