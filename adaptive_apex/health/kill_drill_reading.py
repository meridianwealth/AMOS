"""HC.drill.kill_quarterly — the health checker's grade of MX-08's quarterly
kill drill (F20 / CL-1653, session A11, 2026-12-24).

THE GAP, NAMED BEFORE THE BUILD (R3). `scheduled_drills.run_nightly_hooks`
(CL-1301) runs the drill when due and returns lines the nightly PRINTS; the L
report's calendar line shows the last drill and the next due date. Nothing
produced a CheckReceipt, so the freeze board, the alerts and the fix loop never
saw a drill that stopped firing (the 99 days of 2026-09-16 to 2026-12-24 that
CL-1301 closed) or one that FAILED a leg. The gap was a printed line nobody
reads standing where a graded receipt should be.

WHAT THIS DOES. It reads the DRILL STORE itself (`data/health/
adversarial_runs.jsonl`, through `scheduled_drills.last_drill`), never the
hook's printed lines, so a drill the one-touch script ran is graded the same as
one the nightly ran, and a hook that printed nothing (or was never called) is
seen by what is absent from the store. The due rule is `scheduled_drills.
drill_due`, the ONE rule (QUARTER_DAYS = 90, MX-08's "quarterly"): no second
copy and no new number.
  * RED: the newest drill's outcome is not PASS, or a leg is false — named.
  * AMBER: the drill is DUE after tonight's hook had its chance (the nightly
    appends this receipt after `run_nightly_hooks`), i.e. the store holds no
    drill or the newest one is at or past its 90th day; the days overdue are
    named. Also AMBER: the newest row's date cannot be read.
  * GREEN: the newest drill PASSED every leg and is not yet due; last and next
    dates named, with its mode (SHADOW is what automation runs).
The store absent is the same as no drill on record: owed, AMBER — a drill that
is owed and absent is the exact failure this exists to see, so it is never a
SKIPPED.

WHAT IT DOES NOT DO. It runs no drill and latches nothing. It reads no clock:
`run_on` is threaded (S8). Born in SHADOW (H68): until the detector gate adopts
it, an AMBER or RED is filed as SKIPPED carrying "it would read AMBER|RED: ...",
which `shadow_exit` counts as a would-be-alarm episode; the hook's own printed
FAIL line is unchanged meanwhile (stated, LIMIT). GATES is False: it files a
receipt and decides nothing.
"""
from __future__ import annotations

import datetime as _dt
import os
from typing import Optional, Tuple

from .ledger import CheckReceipt
from . import scheduled_drills as SD

GATES = False
QUESTION = "HC.drill.kill_quarterly"
#: Component 46, read from amos_health_checker_v10.yaml (and question_bank.py):
#: "Kill switches & stop-outs", whose alive lens asks "Kill path exercised in a
#: drill each phase?". Q46.C1 reads the sandbox record (sim_kill_switch.json)
#: and Q46.A1 the switch file; neither reads the MX-08 drill store.
COMPONENT: Tuple[int, str] = (46, "Kill switches & stop-outs")
LEGS_EXPECTED = ("fire", "latch", "refuse", "release_record")


def _receipt(run_on: str, outcome: str, detail: str, shadow: bool) -> CheckReceipt:
    if shadow and outcome in ("AMBER", "RED"):
        outcome, detail = "SKIPPED", ("SHADOW - not adopted by the detector gate, so not raised; "
                                      f"it would read {outcome}: " + detail)
    note = SD.DRILL_STORE.replace(os.sep, "/") + " kill_drill rows (written by scripts/run_kill_drill.py)"
    return CheckReceipt(run_on=run_on, checker="ALIVE", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note + ("; shadow" if shadow else ""),
                        detail=detail)


def grade(row: Optional[dict], run_on: str) -> Tuple[str, str]:
    """(outcome, detail) for the newest kill_drill row `row` as of `run_on`.
    Pure: the store read is the caller's."""
    if row is None:
        return "AMBER", ("no kill drill on record: MX-08's quarterly drill is owed and the nightly's "
                         "hook has not landed one")
    last = row.get("run_on")
    legs = row.get("legs") if isinstance(row.get("legs"), dict) else {}
    failed = sorted(k for k, v in legs.items() if v is not True)
    missing = [k for k in LEGS_EXPECTED if k not in legs]
    outcome = row.get("outcome")
    who = f"{row.get('run_id')} ({row.get('mode')}, {last})"
    if outcome != "PASS" or failed or missing:
        bits = [f"outcome {outcome}"]
        if failed:
            bits.append("failed legs: " + ", ".join(failed))
        if missing:
            bits.append("legs not recorded: " + ", ".join(missing))
        return "RED", f"the newest kill drill {who} did not pass: " + "; ".join(bits)
    due = SD.drill_due_from(last, run_on)
    if due["next_due"] is None:
        return "AMBER", f"the newest kill drill {who} carries no readable date, so it is read as due"
    if due["due"]:
        over = (_dt.date.fromisoformat(run_on) - _dt.date.fromisoformat(due["next_due"])).days
        return "AMBER", (f"the kill drill is overdue: last {who} PASS, due {due['next_due']}, "
                         f"{over} day(s) past it after tonight's hook")
    return "GREEN", (f"the newest kill drill {who} passed all {len(legs)} legs; "
                     f"next due {due['next_due']} (every {SD.QUARTER_DAYS} days, MX-08 quarterly)")


def kill_drill_receipt(run_on: str, root: str = ".", shadow: bool = False) -> CheckReceipt:
    """The nightly's receipt, appended after `run_nightly_hooks`. `run_on` only dates it (S8)."""
    outcome, detail = grade(SD.last_drill(root), run_on)
    return _receipt(run_on, outcome, detail, shadow)
