"""HC.data.trusted_prefix_reach: did R-TB-4 reach the cells the sweep fitted? (F43 / CL-873)

THE GAP (R3). `scripts/loop_background.py` writes `data/loop_state/bg_trusted_prefix.json` every
sweep: `series/trusted_series.py` `fold` of every cell's reading, which *"Says what the rule could not
reach as a COUNT PER STATE, never as a silence"*. Nothing read it. On 2026-11-19 it held
LENGTH_DISAGREES on 1,120 of 2,518 cells, every one a 4h or 8h series: the rule had stood down on 44%
of the sweep since CL-518 changed the resample on 2026-11-04 (CL-864). That was found 15 days later by
a session opening the file by hand.

WHAT THIS ASKS. One receipt a night, from the loop's own record:

* **AMBER on any cell in a DISAGREEMENT state**: LENGTH_DISAGREES, RECORD_PREDATES_SERIES,
  DECLARATION_EXCEEDS_DATA or BOUNDARY_UNSTATED. Each means the record and the series in hand do not
  describe one another, so the rule could not be applied.
  R1, chosen a priori from data: the healthy count is 0. L31 measured 0 of 3,215 length disagreements
  on 2026-10-08, and the stamp rule measured 0 of 1,890 on 2026-11-19
  (`research/R-F43-trusted-prefix-residue.md`). So one cell is a change in kind, not noise, and no
  threshold number is introduced.
* **AMBER on a record that is absent or unreadable.** The loop writes it every sweep, so its absence is
  the reader going dark. That is UNMEASURED, never a pass (R4 clause (c)).
* **Counted but not raised:** the states where the series' own sidecar cannot answer (RECORD_ABSENT,
  RECORD_MALFORMED, RECORD_AMBIGUOUS, FILE_ABSENT, INTERVAL_UNKNOWN). They are the declared limits of the
  legacy cache (addendum 648), and their counts are on every receipt so a rise is visible.

The record's own `run_on` is reported beside the checker's, never gated: no age threshold is invented.

Born in SHADOW (H68 detector gate) until the benchmark catches an unseen instance.
"""
from __future__ import annotations

import json
import pathlib
from typing import Optional

QUESTION_ID = "HC.data.trusted_prefix_reach"

#: The loop's record, relative to the repository root (`scripts/loop_background.py` STATE).
RECORD = ("data", "loop_state", "bg_trusted_prefix.json")

#: The record and the series in hand disagree, so the rule could not be applied. Healthy count: 0.
DISAGREEMENT_STATES = ("LENGTH_DISAGREES", "RECORD_PREDATES_SERIES",
                       "DECLARATION_EXCEEDS_DATA", "BOUNDARY_UNSTATED")


def read_record(repo: str = ".", path: Optional[str] = None):
    """(record dict or None, reason when None)."""
    p = pathlib.Path(path) if path else pathlib.Path(repo).joinpath(*RECORD)
    if not p.exists():
        return None, f"{p.name} is absent: the sweep has not written its trusted-prefix record"
    try:
        rec = json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return None, f"{p.name} is unreadable: {exc!r}"[:200]
    if not isinstance(rec, dict) or not isinstance(rec.get("fold"), dict):
        return None, f"{p.name} carries no fold"
    return rec, None


def reach_verdict(rec: Optional[dict], reason: Optional[str] = None) -> dict:
    """The verdict from one record: outcome, the counts, and one line."""
    if rec is None:
        return {"outcome": "AMBER", "line": f"UNMEASURED - {reason}",
                "disagreeing": None, "cells": None}
    fold = rec["fold"]
    states = dict(fold.get("by_state") or {})
    cells = int(fold.get("cells") or 0)
    bad = {s: states[s] for s in DISAGREEMENT_STATES if states.get(s)}
    n_bad = sum(bad.values())
    unanswerable = {s: n for s, n in states.items()
                    if s != "OK" and s not in DISAGREEMENT_STATES and n}
    examples = [k for k, r in sorted((rec.get("readings") or {}).items())
                if isinstance(r, dict) and r.get("state") in DISAGREEMENT_STATES][:5]
    counts = ", ".join(f"{k} {states[k]}" for k in sorted(states))
    if n_bad:
        line = (f"R-TB-4 could not be applied on {n_bad} of {cells} cell(s): the record and the "
                f"series disagree (" + ", ".join(f"{k} {v}" for k, v in bad.items()) + "); e.g. "
                + ", ".join(examples))
        outcome = "AMBER"
    else:
        line = (f"R-TB-4 reached {fold.get('rule_reached', 0)} of {cells} cell(s); no record and "
                "series disagreed")
        outcome = "GREEN"
    line += (f" || sweep run_on {rec.get('run_on')}; by state: {counts}; excluded a tail on "
             f"{fold.get('excluding', 0)}"
             + (f"; sidecar cannot answer (declared limit, not raised): "
                + ", ".join(f"{k} {v}" for k, v in sorted(unanswerable.items()))
                if unanswerable else ""))
    return {"outcome": outcome, "line": line, "disagreeing": n_bad, "cells": cells}


def trusted_prefix_reach_receipt(run_on: str, repo: str = ".", shadow: bool = False,
                                 path: Optional[str] = None):
    """The nightly receipt. Returns (CheckReceipt, verdict dict)."""
    from .ledger import CheckReceipt
    rec, reason = read_record(repo, path)
    v = reach_verdict(rec, reason)
    outcome, detail = v["outcome"], v["line"]
    if shadow and outcome == "AMBER":
        outcome = "SKIPPED"
        detail = ("SHADOW - not adopted by the detector gate, so not raised; it would read AMBER: "
                  + detail)
    return CheckReceipt(
        run_on=run_on, checker="CORRECT", component_no=17,
        component_label="Data gate", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=("data/loop_state/bg_trusted_prefix.json, the creation sweep's own fold of "
                     "`series/trusted_series.trusted_reading` over every cell it fitted"),
        detail=detail), v
