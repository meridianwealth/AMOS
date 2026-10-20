"""Predictive signals — measuring mode. Build step 20 (H42).

THE SIGNAL SET (H42's ruled text): recurring failures and remediation
load already exist (H33 charts); bottleneck concentration exists (the
constraint finder). The FOUR NEW signals land here, in MEASURING MODE per
H16: recorded nightly from the two graphs and the inventory,
control-charted on the estate's own XmR convention (n>=20 firm / n>=6
provisional — checkers/productive.py, wired not duplicated), and
``unmeasured`` until each holds its floor.

THE HARD CAP, IN CODE: no prediction is emitted, and NOTHING here can
raise anything above AMBER, until measured — and even measured, a signal
crossing its limit is an AMBER investigation prompt, never a freeze
(prediction is not detection; a predicted fault has no station to freeze).
Forward failure prediction beyond these four signals is OUT OF SCOPE for
v8 by ruling.

THE FOUR SIGNALS AND THEIR SOURCES (each a count, not a judgment):
* dependency_growth        — edge count of the measured dependency graph;
* interface_complexity     — material joints (producer-consumer-fact
                             triples) over the same graph;
* unverified_components    — components of the 50 with no receipt in the
                             window's ledger slice;
* knowledge_gaps           — inventory rows with status ``missing`` plus
                             boundary findings open (G3s), from the
                             capability surfaces.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

from . import HEALTH_DATA_DIR
from .checkers.productive import ControlChart, PROVISIONAL_FLOOR
from .graphs import MeasuredDependencyGraph
from .ledger import CheckReceipt

SIGNALS_BASENAME = "predictive_signals.json"

#: The four ruled signals. Adding a fifth is a spec change, not an edit.
SIGNALS = ("dependency_growth", "interface_complexity",
           "unverified_components", "knowledge_gaps")


def compute_signals(graph: MeasuredDependencyGraph,
                    components_with_receipts: Sequence[int],
                    inventory_missing: int,
                    open_boundary_findings: int,
                    total_components: int = 50) -> Dict[str, float]:
    """Tonight's four values, each a plain count from the named source."""
    joints = sum(len(ws) * len(graph.readers.get(f, ()))
                 for f, ws in graph.writers.items())
    return {
        "dependency_growth": float(len(graph.edges)),
        "interface_complexity": float(joints),
        "unverified_components": float(
            total_components - len(set(components_with_receipts))),
        "knowledge_gaps": float(inventory_missing + open_boundary_findings),
    }


class SignalBoard:
    """Nightly recorder + XmR judge for the four signals. Persisted as one
    JSON of baselines; the receipts are the surface."""

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.root = root
        self.path = os.path.join(root, SIGNALS_BASENAME)
        self.baselines: Dict[str, List[float]] = {s: [] for s in SIGNALS}
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                stored = json.load(fh)
            for s in SIGNALS:
                self.baselines[s] = list(stored.get(s, []))

    def record(self, run_on: str,
               values: Dict[str, float]) -> List[CheckReceipt]:
        """One point per signal per night. Below the floor: SKIPPED with
        the honest unmeasured label. At or above: judged against the
        limits that existed BEFORE tonight's point (the chart's own
        hygiene), capped at AMBER — measuring mode's ceiling is ruled."""
        receipts: List[CheckReceipt] = []
        for s in SIGNALS:
            if s not in values:
                raise ValueError(f"signal {s!r} missing from tonight's "
                                 "values — the four are recorded together "
                                 "or the gap is visible")
            chart = ControlChart(station="predictive", metric=s,
                                 baseline=self.baselines[s])
            r = chart.point(run_on, values[s], component_no=50,
                            component_label="Harness itself")
            # Measuring-mode cap: the chart may say RED on a wild point;
            # H42 rules nothing above AMBER from this surface.
            outcome = "AMBER" if r.outcome == "RED" else r.outcome
            receipts.append(CheckReceipt(
                run_on=run_on, checker="CAPABILITY", component_no=50,
                component_label="Harness itself",
                question_id=f"H42.{s}", outcome=outcome, seed=None,
                inputs_note=(f"n={len(self.baselines[s])} "
                             f"tier={chart.tier} value={values[s]}"),
                detail=(r.detail if outcome != "SKIPPED" else
                        f"{s}: unmeasured — "
                        f"{len(self.baselines[s])}/{PROVISIONAL_FLOOR} "
                        "baseline points (measuring mode, H16; no "
                        "prediction until the floor holds)")))
            self.baselines[s] = chart.baseline
        os.makedirs(self.root, exist_ok=True)
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(self.path, json.dumps(self.baselines, sort_keys=True), encoding="utf-8")
        return receipts
