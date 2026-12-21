"""HC.creation.f08_2_reopen — R-F08-2's re-open condition, read every night (F193 / CL-1139).

THE GAP, NAMED BEFORE THE BUILD (R3; research/R-F193-CL1139-CL1210-trigger-and-h71.md). R-F08-2
(ratified, ledger addendum 708) keeps the cross-rule door a GATE and says *"It re-opens if the own-grid
KC4 pass rate rises above 0.22."* The reading was coded (`cross_rule_door.own_grid_pass_rate`) and
called by nothing, so the condition could be met with nobody told; on the rows the GATE decided it
has been met since late November.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. It reads the population R-CL1139-1 fixes (rows whose own
record says the GATE decided them) and prints beside the deciding figure the three readings that can
disagree with it: the cumulative rate over every row, a cell-clustered lower bound, and the rate at the
pre-GATE family mix, saying in words which agree. A rise carried by new families is visible as one.

WHAT IT DOES NOT DO. It never changes `CROSS_RULE_POLICY` or the threshold, and an AMBER is a report
that the ruled condition is met: whether R-F08-2 is re-opened is Hussain's (a kept kind). Born in
SHADOW (H68): until adopted, AMBER is written as SKIPPED with the reading it would have raised.

R-CL1139-1, BUILT PROVISIONAL (session A9, 2026-12-21; research/R-CL1139-1-R-CL1210-1-four-steps.md).
DETERMINISM: `run_on` is a parameter; no clock is read.
"""
from __future__ import annotations

import json
import os
from typing import List

from .ledger import CheckReceipt

QUESTION = "HC.creation.f08_2_reopen"
COMPONENT = (30, "Judge gates 1–5")
STORES = (os.path.join("data", "loop_state", "bg_failures.jsonl"),
          os.path.join("data", "loop_state", "bg_passes.jsonl"))


def judged_rows(repo_root: str = ".") -> List[dict]:
    rows: List[dict] = []
    for rel in STORES:
        p = os.path.join(repo_root, rel)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict):
                    rows.append(r)
    return rows


def _r(x, k=4):
    return None if x is None else round(x, k)


def reading_line(read: dict) -> str:
    d = read["deciding"]
    return (f"R-F08-2 re-open condition {'MET' if d['met'] else 'not met'}: own-grid KC4 pass rate on "
            f"{d['population']} {_r(d['rate'])} ({d['passed']} of {d['rows']}) against {d['threshold']}; "
            f"beside it, deciding nothing: cumulative over every row {_r(read['cumulative']['rate'])} "
            f"({read['cumulative']['rows']} rows), one-sided 95% lower bound {_r(read['bound'])} over "
            f"{read['clusters']} cells, at the pre-GATE family mix {_r(read['standardised'])}; "
            f"{read['agree']}; rows without kc4_pass {read['skipped']}")


def reopen_receipt(run_on: str, repo_root: str = ".", shadow: bool = False) -> CheckReceipt:
    def rc(outcome, detail):
        return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                            component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                            seed=None, inputs_note="the judged-row stores, read whole; "
                            "cross_rule_door.reopen_reading (R-CL1139-1, PROVISIONAL)", detail=detail)
    try:
        from adaptive_apex.research.cross_rule_door import reopen_reading
        rows = judged_rows(repo_root)
        if not rows:
            return rc("SKIPPED", "UNMEASURED - no judged rows in " + ", ".join(STORES))
        read = reopen_reading(rows)
        if not read["deciding"]["rows"]:
            return rc("SKIPPED", "UNMEASURED - no row the GATE decided; " + reading_line(read))
        line = reading_line(read)
        if not read["deciding"]["met"]:
            return rc("GREEN", line)
        line += ("; whether R-F08-2 is re-opened is Hussain's (a kept kind), asked through "
                 "amos-assistant; this receipt changes no policy")
        if shadow:
            return rc("SKIPPED", "SHADOW - not adopted by the detector gate, so not raised; it would "
                                 "read AMBER: " + line)
        return rc("AMBER", line)
    except Exception as exc:                          # a question never takes the nightly down
        return rc("ERROR", f"{type(exc).__name__}: {str(exc)[:200]}")
