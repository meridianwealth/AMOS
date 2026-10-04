"""I38d HC-UNVERIFIED-FIGURES — a published figure with no falsifier is not
a measurement; it renders the estate's mark, and the reason.

THE GAP, NAMED BEFORE THE BUILD (R3). The ten metrics on a strategy's page
come out of one replay over the strategy's whole series — a backtest, with
the in-sample inside it. R-A1 (`metric_gate.py`) marks them when the SERIES
is distrusted. Nothing marked them when NOTHING COULD PROVE THEM WRONG: a
figure from a replay that no forward observation has yet tested published
as clean digits beside one that forty paper trades had tested, and the page
could not tell the reader which was which. The research note's break test
B4 (`research/R-I38-design-absence.md`): had this rule existed, every
strategy page before the paper book produced its first trade would have
read UNVERIFIED — which is what they were.

WHAT A FALSIFIER IS, HERE. The forward record: the paper book's
INFORMATIVE observations for the strategy, as `evidence_sizing.py` already
counts them into every T2 status row's `budget.evidence` block (a twin's
flat steps are not evidence; the ruled 30 floor counts trades — addendum
99). This module adds no estimator and no count; it READS that block, so
there is one record of forward evidence, not two.

THE RULE (chosen a priori, stated):

  UNFALSIFIABLE  no T2 row exists for the strategy — no mechanism in the
                 estate could prove the figure wrong. Marked. This is the
                 design-gap case the nightly lists by name.
  UNCOUNTED      a T2 row exists and carries no evidence block — the gate
                 REFUSED (on the live record of 2026-10-04: five rows, every
                 one "cost dial ABSENT") before the forward record was
                 counted. A paper record may exist; no READING of it does.
                 Marked, with the T2 row's own `why` as the reason. Found by
                 routing the first run's five "unfalsifiable" rows (R4): the
                 mechanism existed, its reading did not.
  UNVERIFIED     the mechanism exists and has produced NO informative
                 observation (n_informative == 0, or status NO_EVIDENCE).
                 Marked: nothing has tested the figure.
  THIN           fewer informative observations than the ruled floor. The
                 digits STAY — a falsifier has run — and the block carries
                 the count against the floor, so the reader knows how much
                 the figure has survived.
  TESTED         at or above the floor. Unchanged.

The mark goes on the DERIVED fields `metric_gate` already admits a string
for; `net` keeps its full sentence with the reason appended; `trades` and
`fit` stay digits for the same contract reason `metric_gate.PENDING_CONTRACT`
states (CR-046) — the gap is stated, not quietly closed. The numbers are not
destroyed: `data/tester/strategy_metrics.json` is the record; what this
governs is what the page may PUBLISH as a measurement.

Read side only; no clock, no store access.
"""
from __future__ import annotations

from typing import Dict, Mapping, Optional, Tuple

from .metric_gate import DERIVED

#: The ruled floor on informative forward observations (addendum 99), named
#: here and never re-derived; evidence_sizing.py is its owner.
RULED_FLOOR = 30
MARK_UNFALSIFIABLE = "— unfalsifiable"
MARK_UNVERIFIED = "— unverified"
MARK_UNCOUNTED = "— uncounted"
STATES = ("UNFALSIFIABLE", "UNCOUNTED", "UNVERIFIED", "THIN", "TESTED")
MARKED = ("UNFALSIFIABLE", "UNCOUNTED", "UNVERIFIED")


def classify(evidence: Optional[Mapping[str, object]],
             t2_row: Optional[Mapping[str, object]] = None) -> Tuple[str, str]:
    """(state, reason) for one strategy from its T2 `budget.evidence` block
    and, where the block is absent, the T2 row itself."""
    if not evidence or not isinstance(evidence, Mapping):
        if isinstance(t2_row, Mapping) and t2_row:
            why = str(t2_row.get("why") or t2_row.get("state") or "no reason recorded")
            return "UNCOUNTED", (f"a T2 row exists ({t2_row.get('state')}) and carries no "
                                 f"evidence block — the forward record was never counted: {why[:160]}")
        return "UNFALSIFIABLE", ("no T2 row exists for this strategy — no mechanism could "
                                 "prove these figures wrong")
    n = evidence.get("n_informative")
    status = str(evidence.get("status", ""))
    try:
        n_int = int(n) if n is not None else None
    except (TypeError, ValueError):
        n_int = None
    if n_int is None:
        return "UNFALSIFIABLE", ("the evidence block carries no informative-observation "
                                 "count — the falsifier has no reading")
    if n_int <= 0 or status == "NO_EVIDENCE":
        return "UNVERIFIED", ("0 informative forward observations: the replay figures have "
                              "been tested by nothing")
    if n_int < RULED_FLOOR:
        return "THIN", (f"{n_int} of the ruled {RULED_FLOOR} informative forward observations "
                        "— falsifiable, thinly tested")
    return "TESTED", f"{n_int} informative forward observations, at or above the ruled {RULED_FLOOR}"


def gate(metrics: Mapping[str, object], evidence: Optional[Mapping[str, object]],
         t2_row: Optional[Mapping[str, object]] = None) -> Tuple[Dict[str, object], str]:
    """The metrics block as the page may publish it, and the state.

    A TESTED or THIN block keeps every digit (THIN appends the count to
    `net`). UNVERIFIED and UNFALSIFIABLE replace every DERIVED figure with
    the mark and append the reason to `net`. A field R-A1 already marked is
    left as R-A1 left it — the series gate is senior.
    """
    state, reason = classify(evidence, t2_row)
    out = dict(metrics)
    if state in ("TESTED",):
        return out, state
    if state == "THIN":
        if isinstance(out.get("net"), str):
            out["net"] = f"{out['net']} · {reason}"
        return out, state
    mark = {"UNFALSIFIABLE": MARK_UNFALSIFIABLE, "UNCOUNTED": MARK_UNCOUNTED}.get(state, MARK_UNVERIFIED)
    for k in DERIVED:
        if k in out and not (isinstance(out[k], str) and str(out[k]).startswith("—")):
            out[k] = mark
    if isinstance(out.get("net"), str):
        out["net"] = f"{out['net']} · {state}: {reason}"
    return out, state


def t2_row_for(t2_status: Optional[Mapping[str, object]], strategy_id: str
               ) -> Optional[Mapping[str, object]]:
    """The strategy's T2 status row, or None where none exists."""
    if not t2_status:
        return None
    row = (t2_status.get("status") or {}).get(strategy_id)
    return row if isinstance(row, Mapping) else None


def evidence_for(t2_status: Optional[Mapping[str, object]], strategy_id: str
                 ) -> Optional[Mapping[str, object]]:
    """The strategy's `budget.evidence` block from a loaded t2_status.json,
    or None where no row or no block exists."""
    row = t2_row_for(t2_status, strategy_id)
    if row is None:
        return None
    budget = row.get("budget")
    if not isinstance(budget, Mapping):
        return None
    ev = budget.get("evidence")
    return ev if isinstance(ev, Mapping) else None
