"""Tester scoring — the merged calibration loop. Build step 10.

The loop name 'tester calibration' is retired; its mechanisms are not
(spec ``glossary_updates``). Preserved VERBATIM obligations:

* M-R1 — a verdict is scored only after
  max(triple-penance horizon, family MinTRL forward count) — NEVER early.
* Channel scoring on MATURED verdicts only; UNRESOLVABLE excluded AND
  counted (an exclusion that is not counted is a silent zero).
* M-R2/M-R3 — the authority ladder: floors precision >= 0.5 with matured
  N >= 20; one step per phase at boundaries. The SAME ladder H12 applies to
  harness suites — literally the same class here (authority.SuiteRecord's
  pattern), so a second ladder implementation cannot drift from the first.
* Synthetic-first: channels are vindicated immediately on planted and
  adversarial cases; real maturation confirms later; AUTHORITY still moves
  only on matured evidence.

Nothing in this module shortens maturation. There is deliberately no
parameter to do so.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

#: M-R2/M-R3 floors, verbatim.
PRECISION_FLOOR = 0.5
MATURED_N_FLOOR = 20


@dataclass(frozen=True)
class Verdict:
    """One promotion-judge verdict, as written at decision time."""
    verdict_id: str
    strategy_id: str
    channel: str            #: Which channel fired (or 'silent').
    decided_on_tick: int
    triple_penance_horizon: int    #: Ticks.
    family_mintrl_forward: int     #: Ticks.
    predicted: str          #: e.g. "decay" | "hold".
    realised: Optional[str] = None  #: None until observable.
    unresolvable: bool = False


def maturation_tick(v: Verdict) -> int:
    """M-R1: max of the two horizons, from decision. Never early."""
    return v.decided_on_tick + max(v.triple_penance_horizon,
                                   v.family_mintrl_forward)


def matured(verdicts: Sequence[Verdict], now_tick: int) -> List[Verdict]:
    """Only verdicts past their maturation tick. ``now_tick`` is threaded
    in — scoring never reads a clock."""
    return [v for v in verdicts if now_tick >= maturation_tick(v)]


@dataclass(frozen=True)
class ChannelScore:
    channel: str
    matured_n: int
    unresolvable_n: int     #: Excluded AND counted.
    precision: Optional[float]
    recall: Optional[float]


def score_channels(verdicts: Sequence[Verdict], now_tick: int,
                   ) -> Dict[str, ChannelScore]:
    """Precision/recall per channel on matured verdicts only.

    Precision: of matured fired-verdicts, how many were right.
    Recall: of matured verdicts whose realised outcome was the channel's
    target, how many the channel actually fired on.
    None (not 0.0) when the denominator is empty — an unmeasured rate is
    not a zero rate."""
    mat = matured(verdicts, now_tick)
    out: Dict[str, ChannelScore] = {}
    channels = sorted({v.channel for v in mat if v.channel != "silent"})
    for ch in channels:
        usable = [v for v in mat if not v.unresolvable]
        unres = [v for v in mat if v.unresolvable]
        fired = [v for v in usable if v.channel == ch]
        right = [v for v in fired if v.realised == v.predicted]
        should = [v for v in usable if v.realised == "decay"]
        caught = [v for v in should if v.channel == ch]
        out[ch] = ChannelScore(
            channel=ch, matured_n=len(fired), unresolvable_n=len(unres),
            precision=(len(right) / len(fired)) if fired else None,
            recall=(len(caught) / len(should)) if should else None)
    return out


def channel_authority(score: ChannelScore) -> Tuple[str, str]:
    """(rung, why): the M-R2/M-R3 gate. RED-trigger only at precision >=
    0.5 with matured N >= 20; otherwise amber-only with the reason."""
    if score.matured_n < MATURED_N_FLOOR:
        return "AMBER_ONLY", (f"matured N {score.matured_n} < "
                              f"{MATURED_N_FLOOR} (M-R3)")
    if score.precision is None or score.precision < PRECISION_FLOOR:
        return "AMBER_ONLY", (f"precision {score.precision} < "
                              f"{PRECISION_FLOOR} (M-R2)")
    return "RED_TRIGGER", "matured precision over floor"


# --------------------------------------------------------------------------
# Synthetic-first vindication (planted cases; authority unaffected).
# --------------------------------------------------------------------------

def synthetic_vindication(fire_fn, planted_cases: Sequence[Tuple[dict, bool]],
                          ) -> Dict[str, float]:
    """Run the channel on planted/adversarial cases where the truth is
    known. Returns recall/false-alarm on the synthetic set. This VINDICATES
    immediately; it never moves authority (matured evidence only)."""
    fired_on_true = sum(1 for case, truth in planted_cases
                        if truth and fire_fn(case))
    true_n = sum(1 for _, truth in planted_cases if truth)
    fired_on_false = sum(1 for case, truth in planted_cases
                         if not truth and fire_fn(case))
    false_n = sum(1 for _, truth in planted_cases if not truth)
    return {
        "synthetic_recall": fired_on_true / true_n if true_n else 0.0,
        "synthetic_false_alarm": fired_on_false / false_n if false_n else 0.0,
    }


# --------------------------------------------------------------------------
# Allocator scoring (M-R7): slot decisions vs the paper counterfactual.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class SlotDecision:
    decision_id: str
    chosen: str
    best_passed_over: str
    chosen_paper_return: Optional[float] = None
    passed_over_paper_return: Optional[float] = None


def score_allocator(decisions: Sequence[SlotDecision],
                    at_boundary: bool) -> Dict[str, object]:
    """Vindication = chosen beat the best passed-over candidate ON PAPER.
    Consequences at boundaries only — refuse mid-phase scoring."""
    if not at_boundary:
        raise ValueError(
            "allocator scoring has consequences at boundaries only (M-R7); "
            "mid-phase scoring is chasing")
    scored = [d for d in decisions
              if d.chosen_paper_return is not None
              and d.passed_over_paper_return is not None]
    wins = sum(1 for d in scored
               if d.chosen_paper_return >= d.passed_over_paper_return)
    return {"scored_n": len(scored),
            "unscored_n": len(decisions) - len(scored),
            "vindication_rate": (wins / len(scored)) if scored else None}
