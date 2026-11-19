"""H60 — temporal intelligence: the time-to-correctness ledger, prediction
calibration, foresight (v9 build step 28).

THE GAP, NAMED BEFORE THE BUILD (R3): the estate measured latency of
STAGES (the productive checker's control charts) but never of
CORRECTNESS — no record said how long a finding took from detection to
verified fix, so TIME-TO-CORRECTNESS (v9's adopted primary target) had no
instrument; and predictions made anywhere (foresights, expected
resolutions, counterfactual outcomes) evaporated unscored. What this
mechanism does that the planted checks do not require: the TTC ledger and
calibration ledger are append-only JSONL any surface can write through
one function each, and the percentile floors are enforced in the reader —
an under-floor percentile is UNREPORTABLE, not merely unreported.

FLOOR BASIS (R1, in the same breath): P50 at N>=10, P80 at N>=25, P95 at
N>=100 — order statistics: a q-quantile needs expected exceedances >= ~5
for stability, N >= 5/(1-q) (a priori, grade E, re-rulable; H16: below
floor says UNMEASURED with its N, never a number). Prediction scoring is
the Brier score (Brier 1950; Murphy 1973 decomposition — grade A,
literature-settled). Calibration figures are REPORTING ONLY per Ruling 1;
no threshold anywhere here decides anything.

Determinism: ``run_on`` threaded; durations computed from ISO dates
recorded by callers; no clock reads.
"""

from __future__ import annotations

import datetime as _dt
import io
import json
import os
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from . import HEALTH_DATA_DIR
from .finding import FindingMalformed
from adaptive_apex.governance.locked_append import open_append

TTC_BASENAME = "ttc_ledger.jsonl"
CALIBRATION_BASENAME = "calibration_ledger.jsonl"

#: Percentile floors (a priori, grade E — basis in the module docstring).
PERCENTILE_FLOORS = {50: 10, 80: 25, 95: 100}


# --------------------------------------------------------------------------
# The TTC ledger.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class TTCRecord:
    """One finding's clock, as ISO dates recorded when each stage really
    happened (None = not yet). Durations are derived, never stored — a
    stored duration can contradict its own endpoints."""
    finding_id: str
    detected_on: str
    diagnosed_on: Optional[str] = None
    decided_on: Optional[str] = None
    remediated_on: Optional[str] = None
    verified_on: Optional[str] = None

    def _days(self, a: Optional[str], b: Optional[str]) -> Optional[int]:
        if a is None or b is None:
            return None
        da = _dt.date.fromisoformat(a)
        db = _dt.date.fromisoformat(b)
        if db < da:
            raise FindingMalformed(
                f"{self.finding_id}: stage dates run backwards "
                f"({a} -> {b}) — the record, not time, is wrong")
        return (db - da).days

    def durations(self) -> Dict[str, Optional[int]]:
        return {
            "detection_to_diagnosis":
                self._days(self.detected_on, self.diagnosed_on),
            "diagnosis_to_decision":
                self._days(self.diagnosed_on, self.decided_on),
            "decision_to_remediation":
                self._days(self.decided_on, self.remediated_on),
            "remediation_to_verification":
                self._days(self.remediated_on, self.verified_on),
            "detection_to_verification":
                self._days(self.detected_on, self.verified_on),
        }


class TTCLedger:
    """Append-only, like ATTESTED: one JSON line per record; report files
    are projections, the ledger is the record."""

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.path = os.path.join(root, TTC_BASENAME)

    def append(self, run_on: str, record: TTCRecord) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open_append(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"run_on": run_on, **asdict(record)},
                               sort_keys=True) + "\n")

    def records(self) -> List[TTCRecord]:
        if not os.path.exists(self.path):
            return []
        from adaptive_apex.governance import jsonl_rows as _jr
        out = []
        for raw in _jr.rows(self.path):
            raw.pop("run_on", None)
            out.append(TTCRecord(**raw))
        return out


def _percentile(sorted_vals: List[int], q: int) -> float:
    # classical nearest-rank: ceil(q/100 * N), 1-indexed. ceil, not
    # round — round() banker's-rounds the .5 boundary and wobbles the
    # rank (caught in this act's break-first pass).
    import math
    ix = max(1, math.ceil(q / 100 * len(sorted_vals))) - 1
    return float(sorted_vals[min(ix, len(sorted_vals) - 1)])


def ttc_report(records: Sequence[TTCRecord]) -> Dict[str, Dict[str, object]]:
    """Per duration: N, and each ruled percentile either as a number (floor
    met) or the honest string ``unmeasured (N=k, floor m)``. The floor is
    enforced HERE, in the reader — no caller can quote what this refuses
    to compute (H16 discipline)."""
    out: Dict[str, Dict[str, object]] = {}
    keys = ["detection_to_diagnosis", "diagnosis_to_decision",
            "decision_to_remediation", "remediation_to_verification",
            "detection_to_verification"]
    for key in keys:
        vals = sorted(r.durations()[key] for r in records
                      if r.durations()[key] is not None)
        entry: Dict[str, object] = {"n": len(vals)}
        for q, floor in sorted(PERCENTILE_FLOORS.items()):
            if len(vals) >= floor:
                entry[f"p{q}_days"] = _percentile(vals, q)
            else:
                entry[f"p{q}_days"] = (f"unmeasured (N={len(vals)}, "
                                       f"floor {floor})")
        out[key] = entry
    return out


# --------------------------------------------------------------------------
# Prediction calibration.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Prediction:
    prediction_id: str
    surface: str            #: which mechanism spoke (foresight, H56, ...)
    text: str
    confidence: float       #: P(it happens), 0..1
    expected_by: str        #: ISO date
    made_on: str

    def __post_init__(self):
        if not 0.0 <= self.confidence <= 1.0:
            raise FindingMalformed("confidence must be in [0,1]")
        _dt.date.fromisoformat(self.expected_by)
        _dt.date.fromisoformat(self.made_on)


class CalibrationLedger:
    """Every prediction any surface emits lands here at emit time and is
    scored at resolution time — two rows, so an unscored prediction is
    VISIBLE as an open row, never quietly forgotten."""

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.path = os.path.join(root, CALIBRATION_BASENAME)

    def _append(self, row: Dict[str, object]) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open_append(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")

    def register(self, p: Prediction) -> None:
        self._append({"kind": "prediction", **asdict(p)})

    def score(self, prediction: Prediction, *, run_on: str,
              happened: bool, actual_on: Optional[str] = None,
              cause_note: str = "") -> Dict[str, object]:
        brier = (prediction.confidence - (1.0 if happened else 0.0)) ** 2
        timing_error_days: Optional[int] = None
        if happened and actual_on is not None:
            timing_error_days = (
                _dt.date.fromisoformat(actual_on)
                - _dt.date.fromisoformat(prediction.expected_by)).days
        row = {"kind": "score", "run_on": run_on,
               "prediction_id": prediction.prediction_id,
               "surface": prediction.surface,
               "confidence": prediction.confidence,
               "happened": happened, "brier": round(brier, 4),
               "timing_error_days": timing_error_days,
               "cause_note": cause_note}
        self._append(row)
        return row

    def rows(self) -> List[Dict[str, object]]:
        if not os.path.exists(self.path):
            return []
        from adaptive_apex.governance import jsonl_rows as _jr
        return _jr.rows(self.path)

    def open_predictions(self) -> List[str]:
        """Registered but never scored — the honesty surface."""
        seen, scored = [], set()
        for row in self.rows():
            if row["kind"] == "score":
                scored.add(row["prediction_id"])
            elif row["kind"] == "prediction":
                seen.append(row["prediction_id"])
        return [p for p in seen if p not in scored]


def calibration_summary(rows: Sequence[Dict[str, object]],
                        ) -> Dict[str, object]:
    """REPORTING ONLY (Ruling 1): mean Brier and count per surface; no
    verdict, no threshold, no overall number across surfaces."""
    per: Dict[str, List[float]] = {}
    for row in rows:
        if row.get("kind") == "score":
            per.setdefault(str(row["surface"]), []).append(
                float(row["brier"]))
    return {surface: {"n": len(briers),
                      "mean_brier_reporting_only":
                          round(sum(briers) / len(briers), 4)}
            for surface, briers in per.items()}


# --------------------------------------------------------------------------
# Foresight.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class ForesightEntry:
    expected_event: str
    probability: float
    expected_by: str
    dependency: str
    consequence: str
    early_warning: str
    prevention: str
    contingency: str

    def __post_init__(self):
        if not 0.0 <= self.probability <= 1.0:
            raise FindingMalformed("probability must be in [0,1]")
        for name in ("expected_event", "dependency", "consequence",
                     "early_warning"):
            if not getattr(self, name).strip():
                raise FindingMalformed(
                    f"foresight field {name} may not be blank (H60): an "
                    "expectation nobody can watch for is not foresight")


def generate_foresight(run_on: str,
                       signal_lines: Sequence[Tuple[str, str, str]],
                       ledger: CalibrationLedger,
                       horizon_days: int = 28,
                       ) -> List[ForesightEntry]:
    """Foresight WHERE EVIDENCE PERMITS (H60's own qualifier): entries are
    derived from the predictive-signal boards' trending lines — a signal
    with no trend generates nothing, and an empty list with signals absent
    is the honest output, not a failure. Every entry is registered as a
    tracked prediction in the same act — an untracked foresight is a
    prophecy, and prophecies are exactly what H47 forbids.

    ``signal_lines``: (signal_name, trend_word, plain_words_basis) from
    the H42 board — only lines whose trend_word is "rising" or "falling"
    generate entries (measuring-mode signals with no trend stay silent).
    """
    entries: List[ForesightEntry] = []
    expected_by = (_dt.date.fromisoformat(run_on)
                   + _dt.timedelta(days=horizon_days)).isoformat()
    for i, (name, trend, basis) in enumerate(signal_lines):
        if trend not in ("rising", "falling"):
            continue
        entry = ForesightEntry(
            expected_event=(f"{name} continues {trend} past its XmR "
                            "limit if unaddressed"),
            probability=0.5,   # a priori, grade E: calibration will move it
            expected_by=expected_by,
            dependency=f"the {name} signal's measured basis: {basis}",
            consequence=("the signal's limit breach becomes a finding "
                         "at its lens"),
            early_warning=f"{name} XmR point beyond 2-sigma before limit",
            prevention="act on the signal's owner ask before breach",
            contingency="the finding route: work order at the lens")
        ledger.register(Prediction(
            prediction_id=f"FS-{run_on}-{i}-{name}",
            surface="foresight", text=entry.expected_event,
            confidence=entry.probability, expected_by=expected_by,
            made_on=run_on))
        entries.append(entry)
    return entries
