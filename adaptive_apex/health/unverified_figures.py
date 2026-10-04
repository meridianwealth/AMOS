"""I38d HC-UNVERIFIED-FIGURES, the nightly half — the UNVERIFIED set
printed every night as the design-gap list, from the same two records the
page reads.

`reporting/falsifier_gate.py` is the rule and the page's gate; this module
asks it, once a night, over every strategy the metrics store publishes, and
files one receipt: `HC.unverified.figures`. AMBER when any published block
is UNFALSIFIABLE — a strategy on the page with no mechanism that could
prove its figures wrong is a design gap by name, and the detail names it.
UNCOUNTED (a T2 row refused before the forward record was counted — on
2026-10-04 five rows, all "cost dial ABSENT", each already a cost.drift /
T2 condition on the ledger), UNVERIFIED (the mechanism exists, nothing has
run) and THIN are COUNTED and listed, never alarmed: they are the paper
book being young or the cost registry being short, which other receipts
already carry, and an alarm here would be a second alarm on one condition. GREEN when every block has a
falsifier. SKIPPED when either store is absent.

Reads `data/tester/strategy_metrics.json` and `data/tester/t2_status.json`;
writes `data/health/unverified_figures.json`. No clock.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

from ..reporting.falsifier_gate import STATES, classify, evidence_for, t2_row_for
from .ledger import CheckReceipt

QUESTION = "HC.unverified.figures"
METRICS = os.path.join("data", "tester", "strategy_metrics.json")
T2 = os.path.join("data", "tester", "t2_status.json")
REPORT = os.path.join("data", "health", "unverified_figures.json")
COMPONENT = (32, "Scorecard & forward lanes")


def _load(path: str) -> Optional[dict]:
    try:
        with open(path, encoding="utf-8") as fh:
            got = json.load(fh)
    except (OSError, ValueError):
        return None
    return got if isinstance(got, dict) else None


def survey(root: str = ".") -> Optional[Dict[str, object]]:
    metrics = _load(os.path.join(root, METRICS))
    if metrics is None or not isinstance(metrics.get("metrics"), dict):
        return None
    t2 = _load(os.path.join(root, T2))
    by_state: Dict[str, List[str]] = {s: [] for s in STATES}
    reasons: Dict[str, str] = {}
    for sid in sorted(metrics["metrics"]):
        state, reason = classify(evidence_for(t2, sid), t2_row_for(t2, sid))
        by_state[state].append(sid)
        reasons[sid] = f"{state}: {reason}"
    return {"published": len(metrics["metrics"]), "by_state": by_state, "reasons": reasons,
            "t2_present": t2 is not None, "metrics_measured_on": str(metrics.get("measured_on"))}


def unverified_receipt(run_on: str, root: str = ".", write_report: bool = True) -> CheckReceipt:
    got = survey(root)
    note = f"{METRICS}; {T2}"
    if got is None:
        return CheckReceipt(run_on=run_on, checker="CORRECT", component_no=COMPONENT[0],
                            component_label=COMPONENT[1], question_id=QUESTION, outcome="SKIPPED",
                            seed=None, inputs_note=note,
                            detail=f"UNMEASURED — {METRICS} is absent or carries no metrics")
    by = got["by_state"]
    counts = ", ".join(f"{s} {len(v)}" for s, v in by.items())
    if by["UNFALSIFIABLE"]:
        outcome = "AMBER"
        detail = (f"{len(by['UNFALSIFIABLE'])} of {got['published']} published metric blocks have NO "
                  f"falsifier — no forward-evidence record could prove them wrong: "
                  f"{', '.join(by['UNFALSIFIABLE'])}"
                  + ("" if got["t2_present"] else f" ({T2} is absent, so none has one)")
                  + f" || {counts}")
    else:
        outcome = "GREEN"
        detail = (f"every one of {got['published']} published metric blocks has a falsifier; "
                  f"{counts}"
                  + (f"; UNVERIFIED (mechanism exists, nothing has run): {', '.join(by['UNVERIFIED'])}"
                     if by["UNVERIFIED"] else "")
                  + (f"; UNCOUNTED (T2 refused before counting): {', '.join(by['UNCOUNTED'])}"
                     if by["UNCOUNTED"] else "")
                  + (f"; THIN: {', '.join(by['THIN'])}" if by["THIN"] else ""))
    if write_report:
        path = os.path.join(root, REPORT)
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(dict(got, run_on=run_on, outcome=outcome), fh, indent=1, sort_keys=True)
            os.replace(tmp, path)
        except OSError:
            pass
    return CheckReceipt(run_on=run_on, checker="CORRECT", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def report_line(root: str = ".", path: Optional[str] = None, run_on: Optional[str] = None) -> str:
    rec = _load(path or os.path.join(root, REPORT))
    if rec is None:
        return "UNVERIFIED FIGURES (I38d): not graded — no record"
    if run_on and rec.get("run_on") != run_on:
        return f"UNVERIFIED FIGURES (I38d): not graded tonight — newest record is {rec.get('run_on')}"
    by = rec.get("by_state", {})
    return ("UNVERIFIED FIGURES (I38d): " + ", ".join(f"{s} {len(by.get(s, []))}" for s in STATES)
            + (f"; unfalsifiable: {', '.join(by['UNFALSIFIABLE'])}" if by.get("UNFALSIFIABLE") else "")
            + (f"; uncounted: {', '.join(by['UNCOUNTED'])}" if by.get("UNCOUNTED") else "")
            + (f"; unverified: {', '.join(by['UNVERIFIED'])}" if by.get("UNVERIFIED") else ""))
