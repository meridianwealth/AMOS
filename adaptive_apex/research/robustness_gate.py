"""Gate 1 — eight doors, one verdict, and a third state no door may hide in.

**THE GAP, NAMED BEFORE THE BUILD (R3).** R-CL-15 (five doors) plus R-CL-23
(KC1, KC2, KC3 join) define gate 1 as EIGHT pass/fail doors with values
written to F28. The doors now exist as modules —

  * MinTRL             `research/deflated_sharpe.minimum_track_record_length`
  * parameter plateau  `research/parameter_plateau.evaluate`
  * regime lag         `research/regime_lag.measure_lag`
  * drawdown envelope  `research/drawdown_limit.calculate` + `monte_carlo.path_risk`
  * cost speed limit   `execution/cost_registry` (the schedule side)
  * KC1, KC2, KC3      `strategy_testing/kill_criteria.evaluate_kill_criteria`

— and nothing assembled them. A judge that imports eight modules and combines
their verdicts inline re-decides, at every call site, questions this module
answers once: what happens when a door CANNOT be evaluated, and whether a gate
with an unevaluable door may pass.

THE THIRD STATE, AND WHY IT IS THE WHOLE MODULE
================================================
Addendum 94 recorded the obligation in terms: KC2 and KC3 *"cannot be taken on
every strategy shape ... those doors need a stated disposition when
unevaluable, on the pattern the data gate already uses for a regime cell it
cannot test. Recorded so the Phase 3 build cannot mistake silence for a
pass."* This is that build.

Every door reports PASSED, FAILED or **CANNOT_EVALUATE with a stated reason**.
The dispositions the estate already forced:

* **KC2/KC3 on a basket or portfolio shape** — the ratified evaluator scores a
  trade ledger against ONE close series, and a basket has several
  (`run_specifications` already reports "KC3 not evaluated: no closed-trade
  ledger" for these shapes). Fabricating a composite series would evaluate a
  criterion against an instrument that does not exist.
* **The cost door against today's registry** — three schedules exist
  (BTC-USD/kraken twice, ISUS/ibkr interim) and every instrument in the
  working universe raises `CostScheduleAbsent`; the family cost ceilings are
  unmeasured (Phase 1, blocked on open item #36). Carver's 0.13 SR/yr speed
  limit is **grade B** — his own book, his own data — and under the protocol a
  grade-B figure may shape a design but not stand in for a schedule this
  estate has not taken. So the door reports CANNOT_EVALUATE, and no ceiling is
  invented to let it pass. **Addendum 99 already ruled this disposition:**
  "it does not pass, and no ceiling is invented to let it."

**THE GATE'S VERDICT: any FAILED door fails the gate; otherwise any
CANNOT_EVALUATE leaves the gate CANNOT_EVALUATE; only eight evaluated passes
pass it.** An unevaluable door must not fail the gate — that would kill every
basket strategy for its shape, punishing form rather than evidence — and it
must not pass it, which is the silence-as-pass addendum 94 forbids. The
honest aggregate of "seven passes and one unknown" is "unknown", exactly as
the data gate reports a cell it cannot test.

WHAT THIS MODULE DOES AND DOES NOT DO
======================================
It ASSEMBLES. Every threshold lives in the door module that owns it; every
computation arrives as an input. It runs no backtest, resamples nothing, and
owns no seed — which is what keeps it deterministic and keeps the trial
accounting where it belongs, with the callers that produce the inputs.

`None` for an input means THE CALLER COULD NOT SUPPLY IT, and the door
reports CANNOT_EVALUATE with the reason threaded through. It never means "skip
this door silently".

DETERMINISM
===========
Pure assembly over supplied values. No clock, no randomness, no I/O.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class DoorState(str, Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    #: Evaluated-and-unknowable, with the reason stated. **Not a pass and not
    #: a fail** — the third state addendum 94 requires.
    CANNOT_EVALUATE = "CANNOT_EVALUATE"


@dataclass(frozen=True)
class Door:
    """One of the eight, with its value for F28 and its reason where unmet."""

    name: str
    state: DoorState
    #: The measured value the verdict rests on, for F28. None where the door
    #: could not be evaluated.
    value: Optional[float]
    #: The threshold applied, where one exists.
    threshold: Optional[float]
    reason: str = ""


@dataclass(frozen=True)
class GateVerdict:
    """Gate 1's answer: one of three states, never a bare boolean.

    `passed` is deliberately NOT a field: a caller writing `if gate.passed`
    would collapse CANNOT_EVALUATE into one of the other two by accident.
    `state` must be inspected, and the tests pin that the class exposes no
    boolean shortcut.
    """

    state: DoorState
    doors: tuple
    reason: str

    @property
    def failed_doors(self) -> tuple:
        return tuple(d for d in self.doors if d.state is DoorState.FAILED)

    @property
    def unevaluable_doors(self) -> tuple:
        return tuple(d for d in self.doors if d.state is DoorState.CANNOT_EVALUATE)


def _door(name, *, passed: Optional[bool], value, threshold, reason="") -> Door:
    if passed is None:
        return Door(name=name, state=DoorState.CANNOT_EVALUATE, value=value,
                    threshold=threshold, reason=reason or "not evaluable")
    return Door(name=name,
                state=DoorState.PASSED if passed else DoorState.FAILED,
                value=value, threshold=threshold,
                reason="" if passed else reason)


def door_records(doors) -> dict:
    """C8b (charter build order, 2026-09-19): every door's value, threshold
    and reason as a plain record, so a judged row persists what each trial
    FACED and not only the verdict word — the ±1-step replay the C8 ruling
    asked for is computable from the record alone. None stays None (a door
    that could not be evaluated persists that fact, never a number)."""
    import math

    def _num(x):
        # FOUND on the first live rows (2026-09-19): a MinTRL of "never" is
        # an infinite threshold, and json writes it as the non-standard
        # token Infinity. A non-finite figure persists as None; the reason
        # ("... MinTRL of inf") keeps the fact.
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            return None
        return float(x) if math.isfinite(x) else None
    out = {}
    for d in doors:
        out[d.name] = {"state": d.state.value, "value": _num(d.value),
                       "threshold": _num(d.threshold),
                       "reason": str(d.reason or "")[:200]}
    return out


def assemble(*,
             observations: Optional[int],
             min_track_record: Optional[float],
             mintrl_reason: str = "",
             plateau_passed: Optional[bool],
             plateau_reason: str = "",
             median_lag_bars: Optional[float],
             median_hold_bars: Optional[float],
             lag_door_passed: Optional[bool] = None,
             lag_reason: str = "",
             resampled_p95_drawdown: Optional[float],
             drawdown_limit: Optional[float],
             drawdown_reason: str = "",
             cost_sr_per_year: Optional[float],
             family_cost_ceiling: Optional[float],
             cost_reason: str = "",
             kc1_pass: Optional[bool], kc1_ratio: Optional[float],
             kc2_pass: Optional[bool], kc2_ratio: Optional[float],
             kc3_pass: Optional[bool],
             kc_reason: str = "") -> GateVerdict:
    """The eight doors from values their owner modules produced.

    Every `Optional` is a CANNOT_EVALUATE channel: `None` means the caller
    could not produce the number, and the paired `*_reason` says why. The
    refusal to treat that as either verdict is the module's contract.
    """
    doors = []

    # 1 — sample sufficiency. MinTRL comes from its own module, which REFUSES
    # a Sharpe at or below the threshold ("never"); the caller converts that
    # refusal into None + reason, and the door reports it as unevaluable
    # rather than deciding that "never" means "failed" here. The distinction
    # matters: "never significant against this threshold" is a property of
    # the EDGE, and g2 is where the edge is judged.
    if observations is None or min_track_record is None:
        doors.append(_door("sample_sufficiency", passed=None, value=None,
                           threshold=min_track_record,
                           reason=mintrl_reason or "MinTRL or observation count unavailable"))
    else:
        doors.append(_door(
            "sample_sufficiency", passed=observations >= min_track_record,
            value=float(observations), threshold=min_track_record,
            reason=f"{observations} observations against a MinTRL of "
                   f"{min_track_record:.0f}"))

    # 2 — parameter plateau, from parameter_plateau.evaluate's verdict.
    doors.append(_door("parameter_plateau", passed=plateau_passed,
                       value=None, threshold=None, reason=plateau_reason))

    # 3 — regime lag. The comparison itself lives in LagMeasurement; the
    # caller passes its outcome so this module does not re-decide the
    # more-misses-than-catches rule.
    if lag_door_passed is None and (median_lag_bars is None
                                    or median_hold_bars is None):
        doors.append(_door("regime_lag", passed=None, value=median_lag_bars,
                           threshold=median_hold_bars,
                           reason=lag_reason or "lag or holding period unmeasured"))
    else:
        outcome = (lag_door_passed if lag_door_passed is not None
                   else median_lag_bars < median_hold_bars)
        doors.append(_door("regime_lag", passed=outcome,
                           value=median_lag_bars, threshold=median_hold_bars,
                           reason=lag_reason or
                           f"median lag {median_lag_bars} vs hold {median_hold_bars}"))

    # 4 — drawdown envelope, against R-CL-16's calculated limit.
    if resampled_p95_drawdown is None or drawdown_limit is None:
        doors.append(_door("drawdown_envelope", passed=None,
                           value=resampled_p95_drawdown, threshold=drawdown_limit,
                           reason=drawdown_reason or "resampled p95 or limit unavailable"))
    else:
        doors.append(_door(
            "drawdown_envelope",
            passed=resampled_p95_drawdown <= drawdown_limit,
            value=resampled_p95_drawdown, threshold=drawdown_limit,
            reason=f"p95 drawdown {resampled_p95_drawdown:.3f} vs limit "
                   f"{drawdown_limit:.3f}"))

    # 5 — cost speed limit. Today this is CANNOT_EVALUATE for every instrument
    # in the working universe: the registry holds three schedules, the family
    # ceilings are unmeasured (open item #36), and a grade-B literature figure
    # may not stand in for a schedule this estate has not taken.
    if cost_sr_per_year is None or family_cost_ceiling is None:
        doors.append(_door(
            "cost_speed_limit", passed=None, value=cost_sr_per_year,
            threshold=family_cost_ceiling,
            reason=cost_reason or
            "no cost schedule for this instrument (CostScheduleAbsent) or no "
            "measured family ceiling; a ceiling is not invented to let the "
            "door pass"))
    else:
        doors.append(_door(
            "cost_speed_limit", passed=cost_sr_per_year <= family_cost_ceiling,
            value=cost_sr_per_year, threshold=family_cost_ceiling,
            reason=f"cost {cost_sr_per_year:.3f} SR/yr vs ceiling "
                   f"{family_cost_ceiling:.3f}"))

    # 6/7/8 — the KC doors, from the ratified evaluator. None is the basket
    # disposition: no closed-trade ledger against one close series.
    # AMENDED 2026-08-28 (operator ruling, addendum 130): the gate is "any
    # better than buy-and-hold" (>1.0); §6's 1.25x survives as a recorded
    # benchmark on the KC row, not as this door's bar.
    doors.append(_door("kc1_risk_gate", passed=kc1_pass, value=kc1_ratio,
                       threshold=1.0,
                       reason=kc_reason or "KC1 not evaluated"))
    doors.append(_door("kc2_return_floor", passed=kc2_pass, value=kc2_ratio,
                       threshold=0.50,
                       reason=kc_reason or "KC2 not evaluated: no closed-trade ledger"))
    doors.append(_door("kc3_fragility", passed=kc3_pass, value=None,
                       threshold=None,
                       reason=kc_reason or "KC3 not evaluated: no closed-trade ledger"))

    failed = [d for d in doors if d.state is DoorState.FAILED]
    unknown = [d for d in doors if d.state is DoorState.CANNOT_EVALUATE]
    if failed:
        state = DoorState.FAILED
        reason = "failed: " + "; ".join(f"{d.name} ({d.reason})" for d in failed)
    elif unknown:
        # **Seven passes and one unknown is UNKNOWN.** Not a pass — that is
        # the silence-as-pass addendum 94 forbids — and not a fail, which
        # would punish a basket strategy for its shape rather than its
        # evidence.
        state = DoorState.CANNOT_EVALUATE
        reason = ("cannot evaluate: "
                  + "; ".join(f"{d.name} ({d.reason})" for d in unknown))
    else:
        state = DoorState.PASSED
        reason = "all eight doors evaluated and passed"
    return GateVerdict(state=state, doors=tuple(doors), reason=reason)
