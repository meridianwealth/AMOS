"""Authority: earned RED, the false-alarm ledger, quarantine, storm mode.
Build step 8 — until this module grants it, every checker is AMBER-only,
which is the ladder operating, not a gap.

H12: only suites with 100% mutation recall AND a false-alarm rate under the
ruled floor may raise RED. The ladder is the same one the testing loop
rules for channels (M-R2/M-R3): one step per phase, at boundaries, shrunk
toward initial.

THE RULED FLOOR — this was the one blank value in the spec, resolved by
research 2026-09-04 (operator instruction: resolve rulings by research):

  FALSE_ALARM_FLOOR = 1/370 runs (ARL0 >= 370).

* Basis, grade A: the Shewhart 3-sigma convention — an in-control process
  false-alarms once per 1/0.0027 ~ 370 points. H8 already adopts exactly
  this convention for the dashboard, so nothing new is chosen; the same
  95%-family logic as R-CL-16.
* Break-test, grade D (our arithmetic, stated): ~50 authorized nightly
  suites x 7 nights / 370 ~ 0.95 expected false alarms/week, inside H31's
  estate budget of 3/week. A floor of 1/100 would blow the budget at scale.
* Honesty about small N: 1/370 cannot be CERTIFIED from a short history.
  Authority therefore requires zero false alarms over >= MIN_RUNS_FOR_RED
  recorded runs (the observable), while the floor governs REVOCATION as
  history accumulates. Provisional under H16's pattern: re-ruled from
  measurement.

H10: two false alarms from one suite = QUARANTINED with a dated note until
repaired and its mutation recall re-measured.

H31 STORM MODE: an estate-wide false-alarm budget per week (initial 3 —
the spec's stated initial, re-ruled from measurement). Over budget, ALL
freeze authority is suspended (amber only) and any red requires
corroboration by a second checker or a repeat.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from . import HEALTH_DATA_DIR

#: See module docstring. Grade A basis (Shewhart ARL0), provisional.
FALSE_ALARM_FLOOR = 1.0 / 370.0

#: Minimum recorded runs (with zero false alarms) before RED can be earned.
#: Chosen a priori: three times the estate's matured-N floor of 20 — enough
#: history that "zero false alarms" is evidence rather than absence of
#: opportunity, small enough to be reachable in a phase of nightly runs.
MIN_RUNS_FOR_RED = 60

#: H31's stated initial estate budget, re-ruled from measurement.
STORM_BUDGET_PER_WEEK = 3

#: H10: two strikes and the suite is quarantined.
QUARANTINE_STRIKES = 2

#: R-CL914-1 (S7), built PROVISIONAL 2026-12-02 (F245 / CL-914, session A8;
#: research/R-CL914-authority-ladder-boundary-four-steps.md, results 44c45e08):
#: a QUARANTINED suite returns to AMBER_ONLY after this many clean runs since
#: its last false alarm, with recall 1.0. The window SHAPE is the one Hussain
#: ruled for the ask tier's stand-down (CL-270, ledger addendum 728: "lifts by
#: itself after a clean 28-day plant window, with no owner act"); the 28 is that
#: tier's ruled window REUSED, not ruled for this ladder. It is an EXPIRY, not
#: evidence of repair: the gate's I2 failed for checkers whose false alarms
#: cluster (a repaired and an unrepaired suite leave at the same rate).
QUARANTINE_EXPIRY_RUNS = 28
QUARANTINE_EXPIRY_BASIS = (
    "PROVISIONAL R-CL914-1 (S7): 28 clean runs since the last false alarm, "
    "CL-270's ruled window (addendum 728) reused; an expiry, not evidence of repair")

LADDER_BASENAME = "authority_ladder.json"

#: Ladder rungs, from the spec's authority_ladder (shared with channels).
RED_TRIGGER = "RED_TRIGGER"
AMBER_ONLY = "AMBER_ONLY"
QUARANTINED = "QUARANTINED"

#: R-CL114-1 option (E), RATIFIED by Hussain 2026-11-20 ("the ones which are
#: ready are ratified", ledger 6d451fde; F201 / CL-114, session A14). These
#: suites are enrolled for the COUNT and the DRILLS and are NOT ELIGIBLE FOR
#: RED, whatever their record, until the ruling named here is given: CL-914
#: (F245), how a rung ever moves. Without the bar, a DOUBLE_LOOP suite that
#: met H12 would freeze the creation loop's spawn_and_judge in about 64% of
#: simulated worlds once stepping exists, on a checker whose every RED on
#: record was a false alarm (research/R-CL114-freeze-board-unread.md, STEP 4
#: RESULTS, gate blob 570c8acd). Emptying this map is (A') with no ruling:
#: `tests/test_cl114_1_enrolment.py` pins it and says so. Suite -> ruling.
NOT_ELIGIBLE_FOR_RED: Dict[str, str] = {
    "architecture.append_only": "CL-914",
    "double_loop.reask": "CL-914",
}


def red_barred(suite: Optional[str]) -> Optional[str]:
    """The reason a suite may not raise RED by declaration, or None."""
    ruling = NOT_ELIGIBLE_FOR_RED.get(suite or "")
    if ruling is None:
        return None
    return (f"not eligible for RED until {ruling} is ruled "
            "(R-CL114-1 option E, ledger 6d451fde)")


@dataclass
class SuiteRecord:
    """One suite's earned standing. All counts are appended by runs; the
    rung moves only at boundaries (one step per phase)."""

    suite: str
    rung: str = AMBER_ONLY
    runs: int = 0
    false_alarms: int = 0
    consecutive_false_alarms: int = 0
    mutation_recall: Optional[float] = None   #: Last measured, 0..1.
    quarantine_note: Optional[str] = None
    #: R-CL114-1 (E): where a suite's record was carried in from, when it was
    #: (false_alarms.carried_record); None for a suite that counted from zero.
    carried_from: Optional[str] = None
    #: R-CL914-1 (S7): clean runs since the last false alarm. None means not
    #: yet derived: `false_alarms.seed_clean_runs` derives it from the two
    #: ledgers (never started at zero), and a None count never lifts.
    clean_runs: Optional[int] = None
    #: R-CL914-1 (S7): the run_on of the last `step_night`, so a night steps
    #: once and a phase boundary is read against the suite's own last step.
    stepped_on: Optional[str] = None

    def record_run(self, false_alarm: bool, run_on: str) -> None:
        self.runs += 1
        if false_alarm:
            self.record_false_alarm(run_on)
        else:
            self.consecutive_false_alarms = 0
            if self.clean_runs is not None:
                self.clean_runs += 1

    def record_false_alarm(self, run_on: str) -> None:
        """One strike (H10). Factored out of record_run on 2026-10-03
        (I10): a night that charges several false alarms to one suite is
        several alarms, and the spec counts alarms, not nights."""
        self.false_alarms += 1
        self.consecutive_false_alarms += 1
        if self.clean_runs is not None:
            self.clean_runs = 0
        if self.consecutive_false_alarms >= QUARANTINE_STRIKES:
            self.rung = QUARANTINED
            self.quarantine_note = (
                f"{run_on}: {QUARANTINE_STRIKES} consecutive false "
                "alarms (H10); repair and re-measure mutation recall "
                "before any rung above QUARANTINED")

    @property
    def false_alarm_rate(self) -> Optional[float]:
        return (self.false_alarms / self.runs) if self.runs else None

    def eligible_for_red(self) -> Tuple[bool, str]:
        """The H12 gate, both conditions, with the small-N honesty rule.
        A suite barred by NOT_ELIGIBLE_FOR_RED fails first, whatever else
        holds (R-CL114-1 option E, 2026-11-20)."""
        barred = red_barred(self.suite)
        if barred:
            return False, barred
        if self.rung == QUARANTINED:
            return False, "quarantined (H10)"
        if self.mutation_recall is None:
            return False, "mutation recall unmeasured"
        if self.mutation_recall < 1.0:
            return False, (f"mutation recall {self.mutation_recall:.2f} < "
                           "1.00 on planted breaks")
        if self.runs < MIN_RUNS_FOR_RED:
            return False, (f"history too short: {self.runs}/"
                           f"{MIN_RUNS_FOR_RED} runs")
        if self.false_alarms > 0 and self.false_alarm_rate > FALSE_ALARM_FLOOR:
            return False, (f"false-alarm rate {self.false_alarm_rate:.4f} "
                           f"over the ruled floor {FALSE_ALARM_FLOOR:.4f}")
        return True, "100% planted recall, rate under floor"

    def step_at_boundary(self) -> str:
        """One step per phase, at boundaries only (M-R2/M-R3 pattern).
        Demotion is immediate via quarantine; promotion is stepped."""
        if self.rung == QUARANTINED:
            # Repair path: recall re-measured at 1.0 lifts to AMBER_ONLY.
            if self.mutation_recall == 1.0 and self.consecutive_false_alarms == 0:
                self.rung = AMBER_ONLY
                self.quarantine_note = None
            return self.rung
        ok, _ = self.eligible_for_red()
        if self.rung == AMBER_ONLY and ok:
            self.rung = RED_TRIGGER
        elif self.rung == RED_TRIGGER and not ok:
            self.rung = AMBER_ONLY
        return self.rung

    def step_night(self, run_on: str) -> str:
        """R-CL914-1 (S7), PROVISIONAL: the nightly's one step (F245 / CL-914).
        Before this nothing called `step_at_boundary`, so no suite could earn
        RED or leave quarantine (R-7's "inert until" had no until).

        A boundary is two things. EVERY NIGHT, once, for demotion (a
        RED_TRIGGER suite no longer eligible falls to AMBER_ONLY) and for
        leaving quarantine (recall 1.0, no consecutive false alarm, and
        QUARANTINE_EXPIRY_RUNS clean runs). The FIRST NIGHT OF A NEW PHASE
        (`prospecting.phase_calendar`, read against this suite's own last
        step, so a missed night still finds it) for promotion, because a
        fixed criterion looked at every night inflates false promotions
        (research note, step 2.2; gate I1). One move a night; a second call
        on the same run_on does nothing. `step_at_boundary` is unchanged."""
        if self.stepped_on == run_on:
            return self.rung
        from adaptive_apex.prospecting.phase_calendar import is_boundary
        ok, _ = self.eligible_for_red()
        boundary = self.stepped_on is not None and is_boundary(run_on, self.stepped_on)
        if self.rung == RED_TRIGGER and not ok:
            self.rung = AMBER_ONLY
        elif self.rung == QUARANTINED:
            if (self.mutation_recall == 1.0 and self.consecutive_false_alarms == 0
                    and self.clean_runs is not None
                    and self.clean_runs >= QUARANTINE_EXPIRY_RUNS):
                self.rung = AMBER_ONLY
                self.quarantine_note = None
        elif self.rung == AMBER_ONLY and boundary and ok:
            self.rung = RED_TRIGGER
        self.stepped_on = run_on
        return self.rung

    def effective_outcome(self, raw_outcome: str) -> str:
        """What the estate sees: a RED from an unauthorized suite is AMBER.
        The raw verdict is still on the receipt — authority shapes action,
        never the record. A barred suite's RED is AMBER even at a
        RED_TRIGGER rung written by hand into the ladder file (R-CL114-1 E)."""
        if raw_outcome == "RED" and (self.rung != RED_TRIGGER or red_barred(self.suite)):
            return "AMBER"
        return raw_outcome


class AuthorityLadder:
    """All suites' standings, persisted. Storm mode lives here because it
    is an authority question, not a scheduling one."""

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.root = root
        self.path = os.path.join(root, LADDER_BASENAME)
        self.suites: Dict[str, SuiteRecord] = {}
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                for name, raw in json.load(fh).items():
                    self.suites[name] = SuiteRecord(**raw)
        self.week_false_alarms: int = 0

    def suite(self, name: str) -> SuiteRecord:
        return self.suites.setdefault(name, SuiteRecord(suite=name))

    def persist(self) -> None:
        os.makedirs(self.root, exist_ok=True)
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(self.path, json.dumps({k: vars(v) for k, v in self.suites.items()}, sort_keys=True, indent=1), encoding="utf-8")

    # ---- H31 storm mode --------------------------------------------------

    def record_week_false_alarm(self) -> None:
        self.week_false_alarms += 1

    def reset_week(self) -> None:
        self.week_false_alarms = 0

    @property
    def storm(self) -> bool:
        return self.week_false_alarms > STORM_BUDGET_PER_WEEK

    def estate_outcome(self, suite_name: str, raw_outcome: str,
                       corroborated: bool = False) -> str:
        """The final verdict the freeze board acts on. In storm mode every
        red needs corroboration by a second checker or a repeat; without
        it, amber."""
        eff = self.suite(suite_name).effective_outcome(raw_outcome)
        if eff == "RED" and self.storm and not corroborated:
            return "AMBER"
        return eff
