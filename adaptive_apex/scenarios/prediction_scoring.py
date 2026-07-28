# PORTED UNCHANGED from the Meridian pack's stage0/prediction_scoring.py.
# Everything below the sentinel is byte-identical to the reference: it is pure
# dataclasses and statistics with no Apex-specific logic and nothing to rewire.
# Proven mechanically, not asserted - see tests/test_scenario_oracle_fidelity.py.
#
# WHY IT IS NOT EDITED, even where it judges Apex harshly.
# is_falsifiable() refuses any prediction carrying no counterparty expectation
# ('their route is untested'). Apex cannot currently measure a counterparty
# response at all on the E/F path - no scenario produces a fill, a realised
# impact or a realised spread. The honest consequence is that Milestone 9's
# campaign scores INADMISSIBLE under the full contract, and that is recorded
# as the finding rather than engineered away by loosening this check. Relaxing
# is_falsifiable() to admit a half-prediction would convert the one tool built
# to catch self-congratulatory testing into an instrument of it.
# ----- BEGIN VERBATIM PORT -----
"""
Prediction-scored replay.

THE SHIFT

Replay on its own answers: did it do the same thing twice?
That is worth having, and it is not understanding. A system can be perfectly
reproducible and entirely opaque.

This asks a harder question: did it do what we said it would?

Before a run, two predictions are registered:

  OUR ROUTE          what we expect our own system to decide
  THEIR ROUTE        what we expect the market to do in response

Both are scored afterwards. The pair is more informative than either alone,
because where they disagree tells you where the uncertainty actually lives.

THE RULE THAT MAKES IT A TOOL RATHER THAN A RITUAL

A replay result is not admissible as evidence unless a prediction was registered
before the run. Otherwise the sequence becomes: run it, see a match, declare
success — which tests nothing, because no claim was at risk.

This is §25's predict-react-learn contract applied to the testing rather than
only to the trading.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Any
from enum import Enum
import statistics


class Admissibility(str, Enum):
    ADMISSIBLE = "ADMISSIBLE"
    NO_PREDICTION = "NO_PREDICTION"          # nothing was at risk
    PREDICTION_TOO_VAGUE = "PREDICTION_TOO_VAGUE"   # unfalsifiable
    PREDICTION_AFTER_RUN = "PREDICTION_AFTER_RUN"   # written knowing the answer


# ------------------------------------------------------------- the prediction

@dataclass
class Prediction:
    """Registered BEFORE the run. Specific enough to be wrong."""
    run_id: str
    fixture_id: str
    made_by: str
    made_at_seq: int = 0            # must be 0 — before any decision is seen

    # our route
    expected_decisions: list = field(default_factory=list)   # ordered
    expected_counts: dict = field(default_factory=dict)      # {"BUY": 3, ...}
    expected_first_action_tick: Optional[int] = None

    # their route
    expected_impact_bps: Optional[float] = None
    expected_fill_ratio: Optional[float] = None      # filled / requested
    expected_counterparty: Optional[str] = None
    expected_spread_bps: Optional[float] = None

    rationale: str = ""

    def is_falsifiable(self) -> tuple:
        """A prediction that cannot be wrong is not a prediction."""
        reasons = []
        if not self.expected_decisions and not self.expected_counts:
            reasons.append("no expected decisions or counts — nothing to be wrong about")
        if not self.rationale:
            reasons.append("no rationale — a right answer for the wrong reason "
                           "cannot be told from a right answer")
        if (self.expected_impact_bps is None and self.expected_fill_ratio is None
                and self.expected_counterparty is None):
            reasons.append("no counterparty expectation — their route is untested")
        return (not reasons), reasons


# ----------------------------------------------------------------- the actual

@dataclass
class Actual:
    run_id: str
    fixture_id: str
    decisions: list = field(default_factory=list)
    counts: dict = field(default_factory=dict)
    first_action_tick: Optional[int] = None
    realised_impact_bps: Optional[float] = None
    realised_fill_ratio: Optional[float] = None
    realised_spread_bps: Optional[float] = None


# ------------------------------------------------------------------- scoring

@dataclass
class Score:
    run_id: str
    admissibility: Admissibility

    # our route
    self_sequence_accuracy: Optional[float] = None    # decision by decision
    self_aggregate_accuracy: Optional[float] = None   # counts only
    self_timing_error: Optional[int] = None

    # their route
    counterparty_accuracy: Optional[float] = None
    impact_error_bps: Optional[float] = None
    fill_error: Optional[float] = None

    notes: list = field(default_factory=list)

    @property
    def quadrant(self) -> str:
        if self.self_sequence_accuracy is None or self.counterparty_accuracy is None:
            return "INCOMPLETE"
        s = self.self_sequence_accuracy >= 0.80
        c = self.counterparty_accuracy >= 0.80
        if s and c:
            return "BOTH_UNDERSTOOD"
        if s and not c:
            return "OURS_YES_THEIRS_NO"
        if not s and c:
            return "THEIRS_YES_OURS_NO"
        return "NEITHER"


QUADRANT_MEANING = {
    "BOTH_UNDERSTOOD": (
        "We predicted our own behaviour and the market's response. The rarest "
        "state and the only one where a result at size can be trusted. Check "
        "the prediction was not trivially easy before believing it."),
    "OURS_YES_THEIRS_NO": (
        "We understand our system; we do not understand the market's response. "
        "The normal healthy state early on. Model risk is EXTERNAL — it sits in "
        "the impact and fill assumptions, not in the logic. Fix by measuring "
        "realised fills, not by changing the strategy."),
    "THEIRS_YES_OURS_NO": (
        "We predicted the market but not our own system. Treat with suspicion: "
        "usually the market prediction was trivial rather than skilful. If it "
        "holds up, the system is doing something its own designer did not "
        "expect, which is the more urgent problem."),
    "NEITHER": (
        "We understand neither side. Nothing built on this run is trustworthy. "
        "The next step is not a better strategy, it is a simpler system that "
        "can be predicted at all."),
    "INCOMPLETE": (
        "One or both routes were not predicted. No diagnosis available."),
}


def _seq_accuracy(pred: list, act: list) -> float:
    if not pred and not act:
        return 1.0
    if not pred or not act:
        return 0.0
    n = max(len(pred), len(act))
    hits = sum(1 for i in range(min(len(pred), len(act))) if pred[i] == act[i])
    return hits / n


def _count_accuracy(pred: dict, act: dict) -> float:
    keys = set(pred) | set(act)
    if not keys:
        return 1.0
    errs = []
    for k in keys:
        p, a = pred.get(k, 0), act.get(k, 0)
        denom = max(p, a, 1)
        errs.append(1.0 - abs(p - a) / denom)
    return max(0.0, statistics.mean(errs))


def score(prediction: Optional[Prediction], actual: Actual) -> Score:
    if prediction is None:
        return Score(actual.run_id, Admissibility.NO_PREDICTION,
                     notes=["no prediction registered — this run tested nothing, "
                            "because nothing was at risk before it started"])

    if prediction.made_at_seq != 0:
        return Score(actual.run_id, Admissibility.PREDICTION_AFTER_RUN,
                     notes=[f"prediction registered at decision "
                            f"{prediction.made_at_seq}, not before the run"])

    ok, why = prediction.is_falsifiable()
    if not ok:
        return Score(actual.run_id, Admissibility.PREDICTION_TOO_VAGUE, notes=why)

    s = Score(actual.run_id, Admissibility.ADMISSIBLE)

    # our route
    s.self_sequence_accuracy = _seq_accuracy(prediction.expected_decisions,
                                             actual.decisions)
    s.self_aggregate_accuracy = _count_accuracy(prediction.expected_counts,
                                                actual.counts)
    if (prediction.expected_first_action_tick is not None
            and actual.first_action_tick is not None):
        s.self_timing_error = abs(prediction.expected_first_action_tick
                                  - actual.first_action_tick)

    # their route
    parts = []
    if (prediction.expected_impact_bps is not None
            and actual.realised_impact_bps is not None):
        s.impact_error_bps = actual.realised_impact_bps - prediction.expected_impact_bps
        denom = max(abs(prediction.expected_impact_bps), 1.0)
        parts.append(max(0.0, 1.0 - abs(s.impact_error_bps) / denom))
    if (prediction.expected_fill_ratio is not None
            and actual.realised_fill_ratio is not None):
        s.fill_error = actual.realised_fill_ratio - prediction.expected_fill_ratio
        parts.append(max(0.0, 1.0 - abs(s.fill_error)))
    if parts:
        s.counterparty_accuracy = statistics.mean(parts)

    # the trap worth naming
    if (s.self_aggregate_accuracy and s.self_sequence_accuracy is not None
            and s.self_aggregate_accuracy > 0.90 and s.self_sequence_accuracy < 0.50):
        s.notes.append(
            "aggregate right, sequence wrong — the totals matched while almost "
            "every individual decision did not. Aggregate agreement alone is "
            "weak evidence and is easy to reach by accident.")

    if s.impact_error_bps is not None and s.impact_error_bps > 0:
        s.notes.append(
            f"realised impact exceeded prediction by {s.impact_error_bps:.1f}bp — "
            "the counterparty model is optimistic, which is the direction that "
            "costs money")

    return s


# --------------------------------------------------------------- the campaign

def campaign(scores: list) -> str:
    admissible = [s for s in scores if s.admissibility == Admissibility.ADMISSIBLE]
    out = ["=" * 74, "PREDICTION SCORING", "=" * 74]
    out.append(f"  runs                : {len(scores)}")
    out.append(f"  admissible          : {len(admissible)}")
    for bad in (Admissibility.NO_PREDICTION, Admissibility.PREDICTION_TOO_VAGUE,
                Admissibility.PREDICTION_AFTER_RUN):
        n = sum(1 for s in scores if s.admissibility == bad)
        if n:
            out.append(f"  {bad.value:<20}: {n}")
    if not admissible:
        out.append("\n  No admissible runs. Nothing was learned.")
        return "\n".join(out)

    ours = statistics.mean(s.self_sequence_accuracy for s in admissible
                           if s.self_sequence_accuracy is not None)
    theirs = [s.counterparty_accuracy for s in admissible
              if s.counterparty_accuracy is not None]
    out.append("")
    out.append(f"  predicting OUR route   : {ours:.0%}")
    if theirs:
        out.append(f"  predicting THEIR route : {statistics.mean(theirs):.0%}")

    from collections import Counter
    q = Counter(s.quadrant for s in admissible)
    out.append("")
    for name, n in q.most_common():
        out.append(f"  {n:>3}  {name}")
        out.append(f"       {QUADRANT_MEANING[name]}")
    return "\n".join(out)


WORKFLOW = """
ORDER OF OPERATIONS — replay as a tool, not a ritual

  1. Write down what you expect. Our decisions, and their response. Specific
     enough to be wrong.
  2. Run it.
  3. Score the prediction FIRST. Where were we wrong, and on which side?
  4. Only then compare variants.

Step 3 is the one that gets skipped. Running a replay, seeing a match and
stopping tests nothing, because no claim was at risk before the run started.

A matching comparison is the beginning of the question, not the end of it.
"""
