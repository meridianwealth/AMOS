"""I15 HC-SIGNALS-AND-PAGE — the binding constraint from the creation
funnel, in the unit the funnel measures (ruling R-14).

THE GAP, NAMED BEFORE THE BUILD (R3). The PRODUCTIVE constraint receipt
(`SYS.P7`, "the phase's constraint with days lost") was handed an empty
list by the nightly and read *"constraint UNMEASURED: no waiting
attributed yet"* every night — while `creation_funnel` measured, on the
same night, 442 of 481 judged cells dying at one door. There is no
latency ledger, so days lost cannot be measured and R-14 rules it stays
UNMEASURED; what CAN be measured is which gate kills the most cells, and
that is the constraint in the funnel's own unit.

WHAT THIS DOES. One receipt, `SYS.P7`: the door that killed the most
cells in the funnel's window, with its count against the cells judged,
and the tail's top outcome where the gate kills before judgement (the
data gate's bar floor, the vendor's refusal). Unit stated on the receipt;
days lost printed as UNMEASURED, never as zero. UNMEASURED when the
funnel cannot be read.

New rule: none. R-14's wording is implemented; the funnel's figures are
reused, not re-derived.
"""

from __future__ import annotations

from typing import Optional

from .creation_funnel import measure_creation_funnel
from .ledger import CheckReceipt

QUESTION_ID = "SYS.P7"


def funnel_constraint_receipt(run_on: str, root: str = ".",
                              funnel: Optional[dict] = None) -> CheckReceipt:
    f = funnel if funnel is not None else measure_creation_funnel(root, run_on)
    base = dict(run_on=run_on, checker="PRODUCTIVE", component_no=49,
                component_label="Two-lane cadence", question_id=QUESTION_ID, seed=None)
    if f is None:
        return CheckReceipt(**base, outcome="SKIPPED",
                            inputs_note="creation funnel unreadable (a judgement ledger absent)",
                            detail="constraint UNMEASURED: the funnel could not be read; "
                                   "days lost UNMEASURED (no latency ledger)")
    doors = list(f.get("failing_doors") or [])
    judged = int(f.get("judged_in_window") or 0)
    tops = list(f.get("top_outcomes") or [])
    tail = f.get("cells_tail")
    window = f.get("window_days")
    if not doors and not tops:
        return CheckReceipt(**base, outcome="SKIPPED",
                            inputs_note=f"funnel window {window} d: judged={judged}, no door "
                                        "failures and no tail outcomes",
                            detail="constraint UNMEASURED: nothing was killed in the window; "
                                   "days lost UNMEASURED (no latency ledger)")
    parts = []
    if doors:
        door, n = doors[0]
        parts.append(f"binding constraint by cells killed: door {door} — {n} of "
                     f"{judged} judged cells in the {window}-day window"
                     + (f"; next {doors[1][0]} {doors[1][1]}" if len(doors) > 1 else ""))
    if tops:
        out, n = tops[0]
        parts.append(f"before judgement: '{out}' ended {n} of the last {tail} cells")
    parts.append("unit: cells (the funnel's own); days lost UNMEASURED (no latency ledger, R-14)")
    return CheckReceipt(**base, outcome="GREEN",
                        inputs_note=(f"creation_funnel: judged={judged} in {window} d, "
                                     f"failing doors={len(doors)}, tail={tail} cells, "
                                     f"state={f.get('state')}"),
                        detail=" || ".join(parts))
