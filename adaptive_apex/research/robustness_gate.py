"""Gate 1 — eight doors, one verdict, and a third state no door may hide in.

**THIS MODULE IS THE WRITER OF THE DOOR RECORD** (`door_records`), and it owns
the record's grammar — which comparisons a record may declare and the one
definition of applying one (`COMPARISONS`, `apply_comparison`). It is NOT the
detector: `health/door_records.py` is. Said here because a session asking
`tools/capability_inventory.py --check "door record"` on 2026-10-05 was shown
the detector and not the owner, which is the inventory's own failure mode and
the reason the check for this fault had been built four times and the writer
never (L05 `CR-DOOR-SELF-STATING`, ledger addendum 589).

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

AMENDED 2026-10-08 — GATE 1 HAS SEVEN DOORS (F02, fault CL-02, addendum 622)
=============================================================================
Hussain, in session 2026-10-07, a §51 amendment to R-CL-15: *"remove it as a
check but make sure it gets bought up when we set the real limit"*.
`drawdown_envelope` tested `resampled_p95 <= max(closed_form, resampled_p95)`
— `x <= max(a, x)`, true by construction — and on the record it FAILED 0 of
5,462 judged rows (2,362 PASSED, 3,100 CANNOT_EVALUATE, measured 2026-10-08).
It is therefore no longer a door: it cannot move `state`. **It is not
deleted.** It is still computed and returned in `GateVerdict.retired_doors`,
because R-CL-11's *"used again at sizing"* half and R-CL-12's F28 bad-luck
dial both read its value, and because the re-raise the ruling requires needs
the evidence this door would have read against a real limit. The re-raise is
`R-CL-31` in `governance/ruling_register.py` (PENDING_TRIGGER), evaluated by
that module's `drawdown_reraise_due` — there and not here, because this
module imports nothing from the estate.

~~THE GATE'S VERDICT ... only eight evaluated passes pass it~~ — read "seven"
from 2026-10-08; the three-state rule itself is unchanged.

AMENDED 2026-10-08 — DOOR 1's "NEVER" BRANCH (F02, fault CL-128)
================================================================
Door 1's comment said a MinTRL of "never" is converted by the caller into
None and reported CANNOT_EVALUATE, *"the EDGE, and g2 is where the edge is
judged"*. The loop did the opposite (it passes `inf`, and the door FAILED),
which is CL-128's contradiction between two owners. **The code is right and
the comment is the stale owner**: since addendum 621 (CL-01) g2 RANKS and
gates nothing, so this door's FAILED is the only place gate 1 refuses a
holdout whose Sharpe is at or below zero. Bailey & López de Prado (2012)
define MinTRL only for an observed Sharpe ABOVE the threshold; below it no
length of record rejects the null, so "fail" is the true verdict and "not
evaluable" would have waved a negative holdout through gate 1. What was wrong
was the RECORD: it read as a length shortfall ("MinTRL of inf") and CL-15
counted it as one. The branch is now `never` and the reason names the edge.
The persisted pair (observations, threshold None) is deliberately UNCHANGED:
`holdout_discipline._required_from` reads the threshold to size a retry, and
a numeric threshold here (the obvious "Sharpe > 0" pair) would have handed it
a requirement of ZERO and opened an immediate retry for every such failed
cell — refuted before it was written.

DETERMINISM
===========
Pure assembly over supplied values. No clock, no randomness, no I/O.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Mapping, Optional

#: THE RECORD'S GRAMMAR (L05 `CR-DOOR-SELF-STATING`, 2026-10-05). The only
#: comparisons a door record may declare, and the one definition of applying
#: one. A door record that cannot name its comparison cannot be replayed, and
#: a consumer that has to GUESS the comparison guesses it wrong: on the 2,192
#: judged rows carrying `g1_door_values`, the guess in
#: `reporting/l_emitter.DOOR_STEP` disagrees with the stored state on 354 KC1
#: and 342 KC2 records (`scripts/measure_door_record.py`, 2026-10-05).
#:
#: This lives HERE, in the recorder, rather than in the gate: it is the
#: record's own grammar, and `strategy_testing/kill_criteria` imports it so
#: there is ONE definition of "passes" shared by the verdict and the record.
#: That direction already exists in the estate (`strategy_testing` imports
#: `research.bar_data` and `research.detectability`); nothing in `research`
#: imports `strategy_testing`, so the recorder stays free of the gate.
COMPARISONS: tuple = (">", ">=", "<", "<=")

#: THE SEVEN DOORS, in record order (R-CL-15 as amended by addendum 622).
#: Named once so a consumer asking "is every door PASSED?" can ask it of the
#: doors that exist rather than of a list it wrote down when there were eight.
GATE_ONE_DOORS: tuple = (
    "sample_sufficiency", "parameter_plateau", "regime_lag",
    "cost_speed_limit", "kc1_risk_gate", "kc2_return_floor", "kc3_fragility")

#: CL-719 (F01; the CL-03 re-open with CL-715 folded in, ruled option (A) by
#: Hussain, "recommendation taken", ledger 37c72257). The regime_lag door is
#: scoped to strategies that CONSUME a regime label. For one that consumes none,
#: a late label cannot reach its position, so the door is recorded PASSED with
#: no value and no threshold, on this branch, with the caller's reason, exactly
#: as the hold route already recorded it. Research: research/R-CL719-regime-lag-door.md
#: (no series-only statistic reached R-I50's bar; no judged strategy reads a label).
NO_REGIME_CONSUMER = "no_regime_consumer"


class _ConsumerUnstated:
    """`assemble`'s default for `regime_consumer`: the caller did not state it,
    so the door reads exactly as it did before CL-719 (median lag vs hold)."""

    def __repr__(self) -> str:                      # pragma: no cover
        return "CONSUMER_UNSTATED"


CONSUMER_UNSTATED = _ConsumerUnstated()

#: Doors retired by ruling: still COMPUTED and recorded, never gating. The
#: value is the ruling that retired it and the register entry that re-raises
#: it, so a reader of a retired record can follow it to both.
RETIRED_DOORS: Mapping = {
    "drawdown_envelope": ("retired by addendum 622 (CL-02, a §51 amendment "
                          "to R-CL-15); re-raised by R-CL-31 when a real loss "
                          "limit for this book is ruled"),
}


def apply_comparison(comparison: str, value: float, threshold: float) -> bool:
    """Apply a declared comparison. The ONE place the operators are read.

    Raising on an undeclared operator is deliberate: a silent default would
    reintroduce the guess this grammar exists to remove.
    """
    if comparison == ">":
        return value > threshold
    if comparison == ">=":
        return value >= threshold
    if comparison == "<":
        return value < threshold
    if comparison == "<=":
        return value <= threshold
    raise ValueError(f"undeclared comparison {comparison!r}; "
                     f"a door record may declare one of {COMPARISONS}")


class DoorState(str, Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    #: Evaluated-and-unknowable, with the reason stated. **Not a pass and not
    #: a fail** — the third state addendum 94 requires.
    CANNOT_EVALUATE = "CANNOT_EVALUATE"


@dataclass(frozen=True)
class Door:
    """One of the eight, with the comparison that produced its state.

    ~~`reason` where unmet~~ *(2026-10-05, L05 `CR-DOOR-SELF-STATING`: the
    reason is now carried on a PASS too. It read blank on all 8,127 PASSED
    records, so the one field where the comparison could have been said was
    empty exactly where the door had something to say.)*
    """

    name: str
    state: DoorState
    #: The measured value the verdict rests on, for F28. None where the door
    #: could not be evaluated.
    value: Optional[float]
    #: The threshold applied, where one exists.
    threshold: Optional[float]
    reason: str = ""
    #: THE COMPARISON ACTUALLY APPLIED, from `COMPARISONS`. `None` means this
    #: door's verdict is not one comparison of `value` against `threshold` —
    #: either it has no pair (`parameter_plateau`), or its rule is not
    #: expressible as one (KC1 with an undefined ratio). A record with a
    #: numeric pair and no declared comparison is the defect CL-79 logged.
    comparison: Optional[str] = None
    #: WHICH BRANCH of the owner's rule ran. KC1 and KC2 each have three
    #: (addendum 130, repairing 128), and two records of the same door are
    #: otherwise indistinguishable: `kc1_benchmark_met` separates KC1's
    #: perfectly and KC2's on 342 of 354 rows, so for KC2 the branch is not
    #: recoverable from the record at all without this field.
    branch: str = ""
    #: What the pair is MEASURED IN, so a consumer with a step measured on one
    #: scale does not take it on another. Free text, declared by the owner.
    scale: str = ""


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
    #: Doors RETIRED by ruling (`RETIRED_DOORS`), computed exactly as before
    #: and recorded here — never in `doors`, never read by `state`. Their
    #: own `state` is what the door WOULD have read; it decides nothing.
    #: F28's bad-luck dial and the R-CL-31 re-raise both read them.
    retired_doors: tuple = ()

    @property
    def failed_doors(self) -> tuple:
        return tuple(d for d in self.doors if d.state is DoorState.FAILED)

    @property
    def unevaluable_doors(self) -> tuple:
        return tuple(d for d in self.doors if d.state is DoorState.CANNOT_EVALUATE)


def _door(name, *, passed: Optional[bool], value, threshold, reason="",
          comparison: Optional[str] = None, branch: str = "",
          scale: str = "") -> Door:
    """One door's record.

    AMENDED 2026-10-05 (L05 `CR-DOOR-SELF-STATING`, faults CL-36 and CL-79):

    * the reason is carried on a PASS as well as a FAIL. ~~`"" if passed`~~ —
      struck. It blanked the reason on 8,127 of the 2,192 rows' records, and
      the reason is the only prose field a consumer could have read the
      comparison out of. A blank reason also made the CL-36 fallback text
      ("KC1 not evaluated") the ONLY reason ever persisted for a KC door,
      on 4,298 records whose state contradicts it.
    * `comparison`, `branch` and `scale` are carried through, so the record
      states what was compared and under which arm of its owner's rule.

    `reason` is defaulted rather than required, because a caller that has
    nothing to say must not be able to say it silently: the fallback text
    names the comparison, which is always available here.
    """
    if not str(reason or "").strip():
        if comparison is not None:
            reason = f"{value} {comparison} {threshold}"
            if scale:
                reason += f" ({scale})"
        else:
            reason = "no comparison declared by the door's owner"
    if passed is None:
        return Door(name=name, state=DoorState.CANNOT_EVALUATE, value=value,
                    threshold=threshold, reason=reason or "not evaluable",
                    comparison=comparison, branch=branch, scale=scale)
    return Door(name=name,
                state=DoorState.PASSED if passed else DoorState.FAILED,
                value=value, threshold=threshold, reason=reason,
                comparison=comparison, branch=branch, scale=scale)


def _kc_door(name, record: Optional[Mapping], *, passed: Optional[bool],
             value, threshold, reason: str) -> Door:
    """One KC door, from the record its OWNER built where there is one.

    The VERDICT is always the caller's (`passed`): this module decides nothing,
    and a supplied record never overrides it. What the record supplies is the
    pair, the comparison, the branch and the scale — what the verdict was made
    ON. Where the two disagree, `door_records` writes `replays: false` and the
    nightly detector keeps the alarm; nothing raises, because a validator that
    refuses the row loses a judged cell for a bookkeeping fault and, on the
    only A-grade evidence there is, gets switched off (Polyzotis et al.,
    *Data Validation for Machine Learning*, MLSys 2019 — see
    `research/R-CL36-79-door-record.md` section 4.1).
    """
    if not record:
        return _door(name, passed=passed, value=value, threshold=threshold,
                     reason=reason, comparison=None, branch="undeclared",
                     scale="")
    return _door(name, passed=passed,
                 value=record.get("value"), threshold=record.get("threshold"),
                 reason=str(record.get("reason") or "") or reason,
                 comparison=record.get("comparison"),
                 branch=str(record.get("branch") or "undeclared"),
                 scale=str(record.get("scale") or ""))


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
        value, threshold = _num(d.value), _num(d.threshold)
        # L05 (2026-10-05): the record SAYS whether it replays, and says it by
        # COMPUTING it from its own three fields — never as a label a writer
        # asserts. None where there is no pair and no comparison to apply, so
        # "cannot be replayed by construction" is distinguishable from
        # "replayed and disagreed", which is the distinction the nightly
        # detector (`health/door_records.py`, I17) had to infer.
        replays: Optional[bool]
        if (d.comparison is None or value is None or threshold is None
                or d.state is DoorState.CANNOT_EVALUATE):
            replays = None
        else:
            replayed = (DoorState.PASSED
                        if apply_comparison(d.comparison, value, threshold)
                        else DoorState.FAILED)
            replays = replayed is d.state
        out[d.name] = {"state": d.state.value, "value": value,
                       "threshold": threshold,
                       "reason": str(d.reason or "")[:200],
                       "comparison": d.comparison,
                       "branch": str(d.branch or ""),
                       "scale": str(d.scale or ""),
                       "replays": replays}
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
             #: CL-719 (ruled option (A), ledger 37c72257): WHICH decision of
             #: this strategy consumes a regime label. None = none does, so
             #: the door is recorded VACUOUS (`NO_REGIME_CONSUMER`) with
             #: `lag_reason`, which is then required. A name = the door is
             #: judged as before, for that consumer. Left unstated, the door
             #: reads exactly as before CL-719, so no caller changes silently.
             regime_consumer=CONSUMER_UNSTATED,
             resampled_p95_drawdown: Optional[float],
             drawdown_limit: Optional[float],
             drawdown_reason: str = "",
             cost_sr_per_year: Optional[float],
             family_cost_ceiling: Optional[float],
             cost_reason: str = "",
             kc1_pass: Optional[bool], kc1_ratio: Optional[float],
             kc2_pass: Optional[bool], kc2_ratio: Optional[float],
             kc3_pass: Optional[bool],
             kc_reason: str = "",
             #: L05 (2026-10-05): the door record the KC owner built — a plain
             #: mapping with `value` / `threshold` / `comparison` / `branch` /
             #: `scale` / `reason`, as `kill_criteria.DoorComparison.as_record`
             #: returns. A MAPPING and not the dataclass, deliberately: this
             #: module imports nothing from the estate and must not start with
             #: the gate it records. Omitted, the door keeps its old pair and
             #: is marked `branch="undeclared"`.
             kc1_record: Optional[Mapping] = None,
             kc2_record: Optional[Mapping] = None,
             kc3_record: Optional[Mapping] = None) -> GateVerdict:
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
    #
    # ~~"the caller converts that refusal into None + reason, and the door
    # reports it as unevaluable"~~ — struck 2026-10-08 (CL-128, see the
    # module docstring): no caller ever did, and since addendum 621 g2 gates
    # nothing, so the door's FAILED is correct. The "never" case is now its
    # OWN BRANCH, so no reader counts it as a sample-length shortfall.
    if observations is None or min_track_record is None:
        doors.append(_door("sample_sufficiency", passed=None, value=None,
                           threshold=min_track_record,
                           reason=mintrl_reason or "MinTRL or observation count unavailable",
                           branch="unavailable", scale="observations"))
    elif math.isinf(min_track_record) and min_track_record > 0:
        # The pair stays (observations, inf) — persisted as (n, None) — and
        # "MinTRL of inf" stays in the reason, because two decision-path
        # readers parse exactly that (`holdout_discipline._required_from`,
        # and the loop's own prior-read slimmer). What changes is the branch
        # and the words: this is the EDGE failing, not the sample's length.
        why = f" ({mintrl_reason})" if mintrl_reason else ""
        doors.append(_door(
            "sample_sufficiency", passed=False,
            value=float(observations), threshold=min_track_record,
            reason=(f"{observations} observations against a MinTRL of inf: "
                    f"NEVER — no record length establishes an edge whose "
                    f"holdout Sharpe is at or below zero{why}; an edge "
                    f"failure, not a sample-length one (CL-128)"),
            comparison=">=", branch="never", scale="observations"))
    else:
        doors.append(_door(
            "sample_sufficiency", passed=observations >= min_track_record,
            value=float(observations), threshold=min_track_record,
            reason=f"{observations} observations against a MinTRL of "
                   f"{min_track_record:.0f}",
            comparison=">=", branch="mintrl", scale="observations"))

    # 2 — parameter plateau, from parameter_plateau.evaluate's verdict.
    # NO PAIR BY CONSTRUCTION: the plateau verdict is a shape read over a grid,
    # not one number against one threshold, and `comparison=None` says so
    # rather than leaving a consumer to find two Nones and guess.
    doors.append(_door("parameter_plateau", passed=plateau_passed,
                       value=None, threshold=None,
                       reason=plateau_reason or
                       "the plateau verdict is a grid shape, not one comparison",
                       branch="grid_shape", scale=""))

    # 3 — regime lag. The comparison itself lives in LagMeasurement; the
    # caller passes its outcome so this module does not re-decide the
    # more-misses-than-catches rule.
    # CL-719: a strategy that consumes no regime label is recorded vacuous.
    _consumer = (None if regime_consumer is CONSUMER_UNSTATED
                 else regime_consumer)
    if regime_consumer is None:
        if not (lag_reason or "").strip():
            raise ValueError(
                "regime_consumer=None records the regime_lag door VACUOUS, and a "
                "vacuous door needs its reason (lag_reason): a pass with nothing "
                "said is the silence addendum 94 forbids")
        doors.append(_door("regime_lag", passed=True, value=None,
                           threshold=None, reason=lag_reason,
                           branch=NO_REGIME_CONSUMER, scale="bars"))
    elif lag_door_passed is None and (median_lag_bars is None
                                    or median_hold_bars is None):
        doors.append(_door("regime_lag", passed=None, value=median_lag_bars,
                           threshold=median_hold_bars,
                           reason=lag_reason or "lag or holding period unmeasured",
                           branch="unmeasured", scale="bars"))
    else:
        # TWO BRANCHES, and only one of them is the recorded pair's. Where the
        # caller supplies `lag_door_passed` the verdict is the caller's
        # more-misses-than-catches rule, which the (lag, hold) pair does NOT
        # express — so no comparison is declared and the branch says whose
        # verdict it is. No production caller supplies it today (grep,
        # 2026-10-05: only `tests/test_robustness_gate.py`), which is exactly
        # why this arm could have gone on being recorded as if it replayed.
        supplied = lag_door_passed is not None
        outcome = (lag_door_passed if supplied
                   else median_lag_bars < median_hold_bars)
        _why = (lag_reason or
                f"median lag {median_lag_bars} vs hold {median_hold_bars}")
        if _consumer:
            _why = f"{_why} (regime consumer: {_consumer})"
        doors.append(_door("regime_lag", passed=outcome,
                           value=median_lag_bars, threshold=median_hold_bars,
                           reason=_why,
                           comparison=None if supplied else "<",
                           branch="caller_outcome" if supplied else "median_lag",
                           scale="bars"))

    # 4 — drawdown envelope, against R-CL-16's calculated limit.
    # RETIRED 2026-10-08 (addendum 622, CL-02): computed exactly as before and
    # recorded in `retired`, NEVER appended to `doors` — so it cannot reach
    # `state`. ~~`doors.append(_door("drawdown_envelope", ...))`~~ struck.
    retired = []
    _retired_note = RETIRED_DOORS["drawdown_envelope"]
    if resampled_p95_drawdown is None or drawdown_limit is None:
        retired.append(_door("drawdown_envelope", passed=None,
                             value=resampled_p95_drawdown,
                             threshold=drawdown_limit,
                             reason=(drawdown_reason or
                                     "resampled p95 or limit unavailable")
                             + f" [{_retired_note}]",
                             branch="retired_unavailable",
                             scale="fraction of equity"))
    else:
        retired.append(_door(
            "drawdown_envelope",
            passed=resampled_p95_drawdown <= drawdown_limit,
            value=resampled_p95_drawdown, threshold=drawdown_limit,
            reason=f"p95 drawdown {resampled_p95_drawdown:.3f} vs limit "
                   f"{drawdown_limit:.3f} [{_retired_note}]",
            comparison="<=", branch="retired_p95_vs_limit",
            scale="fraction of equity"))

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
            "door pass",
            branch="unavailable", scale="SR/yr"))
    else:
        doors.append(_door(
            "cost_speed_limit", passed=cost_sr_per_year <= family_cost_ceiling,
            value=cost_sr_per_year, threshold=family_cost_ceiling,
            reason=f"cost {cost_sr_per_year:.3f} SR/yr vs ceiling "
                   f"{family_cost_ceiling:.3f}",
            comparison="<=", branch="cost_vs_ceiling", scale="SR/yr"))

    # 6/7/8 — the KC doors, from the ratified evaluator. None is the basket
    # disposition: no closed-trade ledger against one close series.
    # AMENDED 2026-08-28 (operator ruling, addendum 130): the gate is "any
    # better than buy-and-hold" (>1.0); §6's 1.25x survives as a recorded
    # benchmark on the KC row, not as this door's bar.
    #
    # AMENDED 2026-10-05 (L05 `CR-DOOR-SELF-STATING`, faults CL-36 and CL-79;
    # the route is addendum 238's own: *"the fix is a branch note on the
    # EMITTER's row ... never on the gate"*). Each KC door now takes the
    # record its OWNER built — `kill_criteria.kc1_comparison` and its two
    # siblings — which carries the pair the verdict was actually made on, the
    # comparison applied, the branch and the scale.
    #
    # ~~`value=kc1_ratio, threshold=1.0`~~ unconditionally, and
    # ~~`reason=kc_reason or "KC1 not evaluated"`~~: struck. KC1 and KC2 each
    # have THREE arms (addendum 130, repairing 128) and the ratio-against-1.0
    # pair belongs to one of them, so 354 KC1 and 342 KC2 of 2,192 records
    # stored a pair their verdict was not judged by; and the fallback text
    # fired on 4,298 FAILED records that WERE evaluated, because
    # `loop_background` passes `kc_reason=""` exactly when KC3 was.
    #
    # A caller that supplies no record keeps the old pair and is MARKED
    # `branch="undeclared"` with no comparison — visible, never read as
    # verified.
    # ~~`kc_reason or "KC1 not evaluated"`~~ and its two siblings: STRUCK
    # 2026-10-05. The fallback said "not evaluated" of a door that had been,
    # on 4,298 FAILED records — because `loop_background` passes
    # `kc_reason=""` EXACTLY WHEN KC3 was evaluated, so the text fired on the
    # rows where it is false. The replacement is true on any state: it says
    # what is actually missing, which is the owner's declaration, and
    # "not evaluated" is now reserved for CANNOT_EVALUATE.
    #
    # FOUND BY THIS BUILD'S OWN TEST, not by reading: with a record supplied
    # the record's reason wins and the fallback is unreachable, so the first
    # version of this fix left the contradicting text alive for every
    # undeclared caller and looked finished.
    doors.append(_kc_door("kc1_risk_gate", kc1_record, passed=kc1_pass,
                          value=kc1_ratio, threshold=1.0,
                          reason=kc_reason or
                          "KC1: the caller declared no comparison for this "
                          "door, so the pair above is its nominal one and not "
                          "provably the pair judged"))
    doors.append(_kc_door("kc2_return_floor", kc2_record, passed=kc2_pass,
                          value=kc2_ratio, threshold=0.50,
                          reason=kc_reason or
                          "KC2: the caller declared no comparison for this "
                          "door, so the pair above is its nominal one and not "
                          "provably the pair judged"))
    doors.append(_kc_door("kc3_fragility", kc3_record, passed=kc3_pass,
                          value=None, threshold=None,
                          reason=kc_reason or
                          "KC3: the caller declared no comparison for this "
                          "door and persisted no pair"))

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
        # ~~"all eight doors evaluated and passed"~~ — seven since addendum 622
        reason = "all seven doors evaluated and passed"
    assert tuple(d.name for d in doors) == GATE_ONE_DOORS, (
        "the door list drifted from GATE_ONE_DOORS")
    return GateVerdict(state=state, doors=tuple(doors), reason=reason,
                       retired_doors=tuple(retired))
