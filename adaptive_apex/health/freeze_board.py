"""I27 HC-FREEZE — the freeze board: the checker writes it, each loop
reads it at its gate (ruling R-7), scoped by `freeze_policy.scope`.

THE GAP, NAMED BEFORE THE BUILD (R3). A RED stopped nothing. No loop read
any health store: the creation loop judged, the tester promoted and the
fabric moved levels whatever the checker had found, and the v10 master's
`freeze_policy` — "red: spawn and judge frozen … RED in a fabric station
freezes fabric level-moves; RED in a creation station freezes spawn and
judge; RED in a testing station freezes promotions; cross-loop freeze only
when a shared fact type is affected" — was text.

WHAT THIS DOES.

  THE BOARD   `freeze_board.json`, rewritten by the nightly from the
              authority gate's pass (I26): every EFFECTIVE RED — a RED
              that stands on a RED_TRIGGER suite outside storm — becomes
              one freeze, scoped by the component's loop per
              `freeze_policy.scope`:
                 CREATION LOOP     -> spawn_and_judge
                 TESTING LOOP      -> promotions
                 PROSPECTING LOOP  -> level_moves
                 Harness / shared  -> none (the harness is not a station;
                                     a shared fact type is a ruling the
                                     policy names, not inferred here)
              A freeze carries its question, component, reason and the
              run day. A board with no effective RED is EMPTY, and an
              empty board freezes nothing: "inert until a suite earns RED
              under H12" — which is the live state tonight (I26: every RED
              downgraded, no suite at RED_TRIGGER). The history of every
              board is appended to `freeze_board_history.jsonl`.
  THE GATE    `frozen(act, health_root)` — the one call each loop makes
              before the act the policy names. FAIL-OPEN: an absent or
              unreadable board freezes nothing (a missing checker must not
              stop the estate — the checker's own liveness is ALIVE's
              question); a board older than FRESH_DAYS is stale and
              freezes nothing, with the age in the reason. The loop logs
              the refusal in its own words and skips THAT act only.
  THE RECORD  each refusal the loops make is appended by them to
              `freeze_refusals.jsonl` through `record_refusal`, so the
              estate can read what a freeze actually stopped.

New rule: none. The scope table is `freeze_policy.scope`'s, the authority
is H12's, the staleness window is the estate's persistence figure reused.

THE READER, ADDED 2026-11-19 (F201 / CL-114; research/R-CL114-freeze-board-unread.md).
The board was written and honoured and observed by nothing: its line went
to the nightly's stdout, the line before the report was built, and no
question asked whether a loop was frozen or whether a refusal was recorded.
Three readers now, each over the records above and nothing new:

  THE REPORT  `report_block` — the board's line, every freeze in force by
              loop and act, and the refusals the loops recorded since the
              previous board, for the top of the full-assurance page and a
              `freeze` block in its JSON.
  THE QUESTION `freeze_receipt`, HC.freeze — GREEN only when tonight's
              board is on disk, agrees with tonight's authority pass, and
              no loop recorded a refusal the board did not order. AMBER
              when a loop IS frozen (named), when the board was not
              written tonight, when it disagrees with the pass it was built
              from, or when a refusal stands on no freeze. A frozen loop
              is AMBER and never GREEN: on the ledger it is otherwise
              indistinguishable from a quiet one.
  THE PAGE    `adaptive_apex/alerts/rules.py` `frozen_loops` — one P1 per
              freeze in force on a fresh board, read from the board itself.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
from typing import Dict, List, Optional, Sequence, Tuple

from . import HEALTH_DATA_DIR
from .question_bank import COMPONENTS
from .receipt_findings import AMBER_PERSISTENCE_DAYS

BOARD_BASENAME = "freeze_board.json"
HISTORY_BASENAME = "freeze_board_history.jsonl"
REFUSALS_BASENAME = "freeze_refusals.jsonl"

#: freeze_policy.scope, by the component's loop.
SCOPE_OF_LOOP = {
    "CREATION LOOP": "spawn_and_judge",
    "TESTING LOOP": "promotions",
    "PROSPECTING LOOP": "level_moves",
}
ACTS = tuple(sorted(set(SCOPE_OF_LOOP.values())))

#: A board older than this many days is stale and freezes nothing.
FRESH_DAYS = AMBER_PERSISTENCE_DAYS


def loop_of(component_no: int) -> Optional[str]:
    entry = COMPONENTS.get(component_no)
    return entry[1] if entry else None


def build_board(run_on: str, effective: Dict[str, dict]) -> dict:
    """The board from the authority gate's pass: one freeze per effective RED
    whose component sits in a loop the policy scopes."""
    freezes: List[dict] = []
    unscoped: List[str] = []
    for qid, v in sorted(effective.items()):
        if v.get("effective") != "RED":
            continue
        loop = loop_of(int(v.get("component_no") or 0))
        act = SCOPE_OF_LOOP.get(loop or "")
        if act is None:
            unscoped.append(qid)
            continue
        freezes.append({"act": act, "loop": loop, "component_no": v.get("component_no"),
                        "question_id": qid, "reason": v.get("reason", ""),
                        "since": run_on})
    return {"run_on": run_on, "freezes": freezes, "unscoped_effective_red": unscoped,
            "basis": "freeze_policy.scope over the authority gate's effective REDs (H12, R-7)"}


def write_board(board: dict, health_root: str = HEALTH_DATA_DIR) -> str:
    os.makedirs(health_root, exist_ok=True)
    path = os.path.join(health_root, BOARD_BASENAME)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(path, json.dumps(board, indent=1, sort_keys=True), encoding="utf-8")
    with open(os.path.join(health_root, HISTORY_BASENAME), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(board, sort_keys=True) + "\n")
    return path


def read_board(health_root: str = HEALTH_DATA_DIR) -> Optional[dict]:
    path = os.path.join(health_root, BOARD_BASENAME)
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


def frozen(act: str, health_root: str = HEALTH_DATA_DIR,
           today: Optional[str] = None) -> Tuple[bool, str]:
    """(is_frozen, reason). FAIL-OPEN: no board, an unreadable board or a
    stale board freezes nothing, and the reason says which."""
    if act not in ACTS:
        raise ValueError(f"unknown act {act!r}; the policy scopes {ACTS}")
    board = read_board(health_root)
    if board is None:
        return False, "no freeze board on disk (fail-open)"
    if today:
        try:
            age = (_dt.date.fromisoformat(today[:10])
                   - _dt.date.fromisoformat(str(board.get("run_on"))[:10])).days
        except ValueError:
            age = None
        if age is not None and age > FRESH_DAYS:
            return False, (f"freeze board is {age} days old (> {FRESH_DAYS}); stale, "
                           "freezes nothing (fail-open)")
    hits = [f for f in board.get("freezes", []) if f.get("act") == act]
    if not hits:
        return False, f"board of {board.get('run_on')} has no freeze on {act}"
    names = ", ".join(f"{h['question_id']} ({h['loop']})" for h in hits[:4])
    return True, (f"FROZEN by the health checker's board of {board.get('run_on')}: "
                  f"{act} — {names}" + (f" +{len(hits) - 4}" if len(hits) > 4 else ""))


def record_refusal(act: str, loop: str, reason: str, on: str,
                   detail: str = "", health_root: str = HEALTH_DATA_DIR) -> None:
    """A loop's record that it skipped an act because of the board."""
    try:
        os.makedirs(health_root, exist_ok=True)
        with open(os.path.join(health_root, REFUSALS_BASENAME), "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"on": on, "loop": loop, "act": act, "reason": reason,
                                 "detail": detail}, sort_keys=True) + "\n")
    except OSError:
        pass        # the record must never stop the loop either


def board_line(board: Optional[dict]) -> str:
    if board is None:
        return "FREEZE BOARD: none written"
    n = len(board.get("freezes", []))
    if not n:
        return (f"FREEZE BOARD ({board.get('run_on')}): empty — no effective RED; "
                "nothing frozen (inert until a suite earns RED under H12)")
    acts: Dict[str, int] = {}
    for f in board["freezes"]:
        acts[f["act"]] = acts.get(f["act"], 0) + 1
    return (f"FREEZE BOARD ({board.get('run_on')}): {n} freeze(s) — "
            + ", ".join(f"{a} ×{c}" for a, c in sorted(acts.items()))
            + (f"; unscoped effective RED {len(board.get('unscoped_effective_red', []))}"
               if board.get("unscoped_effective_red") else ""))


#: The question this module asks on the ledger (F201 / CL-114).
QUESTION_ID = "HC.freeze"


def read_refusals(health_root: str = HEALTH_DATA_DIR) -> List[dict]:
    """Every refusal the loops recorded; an unreadable line is skipped."""
    from adaptive_apex.governance import jsonl_rows as _jr   # CL-544: crash residue named
    return _jr.rows(os.path.join(health_root, REFUSALS_BASENAME), strict=False)


def _previous_board(run_on: str, health_root: str) -> Optional[dict]:
    """The newest board in the history from a run day BEFORE run_on: the
    board the loops were reading since the last nightly."""
    from adaptive_apex.governance import jsonl_rows as _jr   # CL-544: crash residue named
    prev = None
    for b in _jr.rows(os.path.join(health_root, HISTORY_BASENAME), strict=False):
        if str(b.get("run_on", ""))[:10] < run_on[:10]:
            prev = b
    return prev


def refusals_since(run_on: str, health_root: str = HEALTH_DATA_DIR
                   ) -> Tuple[List[dict], List[dict]]:
    """(refusals recorded since the previous board's run day, those of them
    whose act had NO freeze on that board). A refusal with no freeze behind
    it is a loop stopping itself in the board's name."""
    prev = _previous_board(run_on, health_root)
    since = str(prev.get("run_on", ""))[:10] if prev else ""
    ordered = {f.get("act") for f in (prev or {}).get("freezes", [])}
    rows = [r for r in read_refusals(health_root) if str(r.get("on", ""))[:10] >= since]
    unordered = [r for r in rows if r.get("act") not in ordered]
    return rows, unordered


def report_block(board: Optional[dict], run_on: str,
                 health_root: str = HEALTH_DATA_DIR) -> dict:
    """What the report carries: the line, each freeze by loop and act, and
    the refusals recorded since the previous board."""
    refusals, unordered = refusals_since(run_on, health_root)
    freezes = list((board or {}).get("freezes", []))
    lines = [board_line(board)]
    for f in freezes:
        lines.append(f"  FROZEN: {f.get('loop')} {f.get('act')} — by {f.get('question_id')}"
                     f" since {f.get('since')}: {str(f.get('reason', ''))[:160]}")
    if refusals:
        by: Dict[str, int] = {}
        for r in refusals:
            k = f"{r.get('loop')} {r.get('act')}"
            by[k] = by.get(k, 0) + 1
        lines.append("  refusals recorded since the previous board: "
                     + ", ".join(f"{k} ×{c}" for k, c in sorted(by.items())))
    if unordered:
        lines.append(f"  {len(unordered)} refusal(s) stand on NO freeze of the previous board")
    return {"line": lines[0], "lines": lines, "run_on": (board or {}).get("run_on"),
            "frozen": [{"loop": f.get("loop"), "act": f.get("act"),
                        "question_id": f.get("question_id"), "since": f.get("since")}
                       for f in freezes],
            "unscoped_effective_red": list((board or {}).get("unscoped_effective_red", [])),
            "refusals_since_previous_board": len(refusals),
            "refusals_on_no_freeze": len(unordered)}


def freeze_receipt(run_on: str, effective: Dict[str, dict],
                   health_root: str = HEALTH_DATA_DIR):
    """HC.freeze: is a loop frozen, and is the freeze path whole tonight.
    Reads the board ON DISK (what the loops read), never the one in memory."""
    from .ledger import CheckReceipt
    board = read_board(health_root)
    problems: List[str] = []
    if board is None:
        problems.append("no readable freeze board on disk: every loop gate is open by fail-open")
    elif str(board.get("run_on", ""))[:10] != run_on[:10]:
        problems.append(f"the board on disk is of {board.get('run_on')}, not tonight's {run_on}")
    else:
        want = build_board(run_on, effective)

        def key(b: dict) -> list:
            return sorted((f.get("act"), f.get("question_id")) for f in b.get("freezes", []))
        if key(want) != key(board) or sorted(want["unscoped_effective_red"]) != sorted(
                board.get("unscoped_effective_red", [])):
            problems.append("the board on disk disagrees with tonight's authority pass")
    _, unordered = refusals_since(run_on, health_root)
    if unordered:
        acts = sorted({f"{r.get('loop')} {r.get('act')}" for r in unordered})
        problems.append(f"{len(unordered)} refusal(s) recorded with no freeze ordering them: "
                        + ", ".join(acts))
    frozen_now = list((board or {}).get("freezes", []))
    if frozen_now:
        problems.insert(0, "FROZEN: " + "; ".join(
            f"{f.get('loop')} {f.get('act')} by {f.get('question_id')}" for f in frozen_now))
    detail = ("; ".join(problems) if problems else
              f"{board_line(board)}; no refusal recorded without a freeze")
    return CheckReceipt(
        run_on=run_on, checker="CORRECT", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome="AMBER" if problems else "GREEN", seed=None,
        inputs_note=(f"{os.path.join(health_root, BOARD_BASENAME)}; "
                     f"{os.path.join(health_root, REFUSALS_BASENAME)}; "
                     f"{len(effective)} effective outcome(s)"),
        detail=detail)
