"""The 18 runbooks — symptom -> checks -> likely cause -> fix class, with
vindication rates. Build step 9 (H15).

Entries are VERBATIM from the spec's ``runbooks.entries``. Vindication
rates start UNMEASURED (H15: hand-written diagnoses can be wrong; measure
them like everything else) and are updated from work-order closures: did
the suggested fix class resolve the symptom? A low-vindication entry
demotes to 'possible cause' on the page.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from . import HEALTH_DATA_DIR

VINDICATION_BASENAME = "runbook_vindication.json"

#: Demotion line: below this measured vindication the entry reads
#: 'possible cause'. Chosen a priori: the same 0.5 precision floor the
#: estate rules for channel authority (M-R2) — a diagnosis wrong more often
#: than right is a coin, not a cause.
DEMOTION_FLOOR = 0.5


@dataclass(frozen=True)
class RunbookEntry:
    entry_id: int
    symptom: str
    checks: str
    likely_cause: str
    fix_class: str


RUNBOOK: tuple = (
    RunbookEntry(1, "No new spawns this batch",
                 "Q13 quota, Q15 governor halt, Q17 backlog, Q26 queue",
                 "Envelope blank or exhausted; targeting table empty; data gate backlog",
                 "I / D / R"),
    RunbookEntry(2, "Pass rate collapsed",
                 "Q30 α check, Q23 effective N, Q20 screen→exam agreement, Q19 regime lag",
                 "Deflation hurdle rose (many trials in one cluster); screens pointing at noise; regime shift",
                 "R (rebalance quota) / G"),
    RunbookEntry(3, "Everything passing (too good)",
                 "Q30 false-pass interval, Q48 held-out access, Q23 counting",
                 "Held-out leakage; uncounted trials",
                 "**C** (stop, investigate)"),
    RunbookEntry(4, "Strategies demoted en masse",
                 "Q40 CUSUM ARL, Q37 shortfall, Q35 paper engine",
                 "Cost model wrong for a venue; CUSUM h miscalibrated",
                 "D / R / C"),
    RunbookEntry(5, "Nothing moves up from paper",
                 "Q39 precision, Q47 gate, Q44 pilot count",
                 "n ≥ 30 not reached (slow families); sign-off missing; pilots full",
                 "R (pool) / I"),
    RunbookEntry(6, "Wallet drifting down on paper",
                 "Q37 shortfall vs dial, Q42 dead members, Q46 stop-outs",
                 "Costs above dial on a family; dead member inside a multi",
                 "R / G"),
    RunbookEntry(7, "Fabric stuck on one corner",
                 "Q8 forgetting, Q7 ladder leave rule, Q16 credits",
                 "Forgetting rate stale; depletion curve not firing",
                 "R (re-rule at boundary) / G"),
    RunbookEntry(8, "Fabric roaming aimlessly",
                 "Q13 quota too large, Q15 reserve price 0, Q5 features",
                 "Reserve price collapsed; quota crowding out index",
                 "I (envelope) / R"),
    RunbookEntry(9, "Screen pending pile growing",
                 "Q2 queue age, Q3 pre-screener spend, B1 status",
                 "No fundamentals feed; pre-screener starved of banked budget",
                 "I (buy feed) / D"),
    RunbookEntry(10, "Output cites a record that doesn't exist",
                 "Q50 groundedness, lineage traversal",
                 "Fabricated or stale projection",
                 "**C** (defect) — halt the emitter"),
    RunbookEntry(11, "Harness red overnight",
                 "station attribution, Q50 false-alarm ledger",
                 "Real break or flaky suite",
                 "R (quarantine) / C"),
    RunbookEntry(12, "Same action repeating every tick",
                 "system-level loop check, Q7, Q43",
                 "Two rules oscillating (e.g. promote/demote around a line)",
                 "G (hysteresis) / C"),
    RunbookEntry(13, "Verdict ledger empty at boundary",
                 "Q41, Q38, Q49",
                 "Judge not running; boundary event missed",
                 "R / C"),
    RunbookEntry(14, "Live orders refused",
                 "Q47 gate, Q45 netting, Q2 screen",
                 "No signed go; netting breach; instrument failed screen",
                 "I"),
    RunbookEntry(15, "Numbers on a page look stale",
                 "N2 stale banner, Q48 replica lag",
                 "Projection not regenerated",
                 "R"),
    RunbookEntry(16, "A family never tried",
                 "Q13 coverage matrix",
                 "Quota disabled or floor binding",
                 "I (raise floor) / R"),
    RunbookEntry(17, "Multi strategies all rejected",
                 "Q31 gate worlds, Q11 buckets",
                 "No cross-sectional edge (correct!) or bucket mis-built",
                 "none / R"),
    RunbookEntry(18, "Crowding meter reads high everywhere",
                 "Q10 worlds A/C/F",
                 "Residualisation broken (raw returns)",
                 "C"),
    # v8 additions (2026-09-09, spec runbook_additions — H37/H39/H40):
    RunbookEntry(19, "Known-opportunity replay names first-lost stage X",
                 "per-stage checks for stage X; quantified state per "
                 "transition",
                 "Cause classes G1-G10 by stage; classify per H35 before "
                 "cutting the work order",
                 "by gap class (G1 R / G2 D / G3-G4 C / G5-G12 G or I)"),
    RunbookEntry(20, "Closed order's probe re-fails on fresh seed",
                 "H39 false-closure check; the closure record's "
                 "recurrence-risk line",
                 "Plausible-but-wrong fix (APR majority class) — symptom "
                 "silenced, fault alive",
                 "**C** (stop and investigate — joins runbooks 3 and 10 "
                 "as the third hard stop)"),
    RunbookEntry(21, "Undeclared read detected in lineage",
                 "H40 boundary questions over the lineage records; "
                 "declared-need register for the reading component",
                 "Knowledge boundary violation (G3)",
                 "C or G by whether the read is code or ruling"),
)


class VindicationLedger:
    """entry_id -> [resolved_count, applied_count]. Updated on work-order
    closure; the rate is measured, never asserted."""

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.root = root
        self.path = os.path.join(root, VINDICATION_BASENAME)
        self.counts: Dict[str, List[int]] = {}
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                self.counts = json.load(fh)

    def record(self, entry_id: int, resolved: bool) -> None:
        c = self.counts.setdefault(str(entry_id), [0, 0])
        c[1] += 1
        if resolved:
            c[0] += 1
        os.makedirs(self.root, exist_ok=True)
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(self.path, json.dumps(self.counts, sort_keys=True), encoding="utf-8")

    def rate(self, entry_id: int) -> Optional[float]:
        c = self.counts.get(str(entry_id))
        if not c or c[1] == 0:
            return None    # UNMEASURED — never a default number.
        return c[0] / c[1]

    def label(self, entry_id: int) -> str:
        r = self.rate(entry_id)
        if r is None:
            return "likely cause (vindication unmeasured)"
        if r < DEMOTION_FLOOR:
            return f"possible cause (vindication {r:.0%})"
        return f"likely cause (vindication {r:.0%})"
