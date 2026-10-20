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
