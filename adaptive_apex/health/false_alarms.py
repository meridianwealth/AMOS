"""I10 HC-OUTCOME (the false-alarm half) — an alarm can be found FALSE, the
finding is recorded, and the authority ladder moves on it.

THE GAP, NAMED BEFORE THE BUILD (R3). `authority.py` carries the whole
false-alarm machinery — the per-suite count, the two-strike quarantine
(H10), the 1/370 floor (H12), the weekly storm budget (H31) — and nothing
ever reached it. The nightly recorded every run as ``false_alarm=False``
because "real false alarms are recorded where they are adjudicated" and no
adjudication existed; `week_false_alarms` is reset to zero at every load,
so storm mode could never trigger across nights. Twenty-four runs, zero
false alarms, on every suite: an unmeasured zero read as a clean record.

WHAT A FALSE ALARM IS — two rules, each from the record it already lives in:

  DISPOSITIONED  the operator or a session filed a DO_NOTHING act on the
                 order with the reason "insufficient evidence" or
                 "preferable current state" (H59's reasons, reused). The
                 other three reasons — risk over benefit, unsafe timing,
                 undemonstrated benefit — concede the defect and decline
                 the fix: a real alarm, not a false one.
  CLEARED        H10's own definition, "red-without-code-change": an order
                 that never reached REMEDIATION_APPLIED whose every question
                 has read GREEN on RESOLVED_GREEN_DAYS distinct run days
                 since it was filed. The condition went away with nothing
                 changed. A transient real fault lands here too, and that
                 is H10's choice, not this module's: a check that fires on
                 what clears by itself is paying the false-alarm cost
                 either way.

Each is recorded ONCE on `false_alarms.jsonl` (append-only, keyed by order
id) with the suite it is charged to. The suite is the drill suite of the
checker that asked the order's questions — the ladder's own namespace — and
a checker with no drill suite is recorded with ``suite: null``: it has no
authority to lose, and the row says so rather than inventing a suite.

THE LADDER MOVES ON IT. The nightly's step 1 records each suite's run with
``false_alarm`` = whether a false alarm was charged to it tonight (the
quarantine counts consecutive NIGHTS, as the ladder always did), and the
storm counter is the ledger's rows in the trailing seven days — derived,
never reset.

New rule: none. H10, H12, H31 and H59 are the spec's; the two rules above
name which existing records answer them.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from . import HEALTH_DATA_DIR
from .authority import STORM_BUDGET_PER_WEEK, AuthorityLadder, SuiteRecord
from .closure_chain import (RESOLVED_GREEN_DAYS, all_green, latest_orders, load_acts,
                            load_chain, question_days)
from .ledger import CheckReceipt

FALSE_ALARMS_BASENAME = "false_alarms.jsonl"
QUESTION_ID = "HC.false_alarms"

#: H59 reasons that say the ALARM was wrong, not that the fix is declined.
FALSE_ALARM_REASONS = ("insufficient evidence", "preferable current state")

#: Checker -> the drill suite the ladder grades it under (self_test.py's
#: names). Checkers absent here have no suite and no RED to lose.
SUITE_OF_CHECKER = {
    "ALIVE": "alive.deadlines",
    "CORRECT": "correct.mutation_drill",
    "GROUNDED": "grounded.deterministic",
    "PRODUCTIVE": "productive.charts",
    # R-CL114-1 option E, RATIFIED 2026-11-20 (ledger 6d451fde): enrolled for
    # the count and the drills, record carried in (CARRIED_SUITES), and
    # barred from RED by authority.NOT_ELIGIBLE_FOR_RED until CL-914 is ruled.
    "ARCHITECTURE": "architecture.append_only",
    "DOUBLE_LOOP": "double_loop.reask",
}

#: I59 P1 (F201 / CL-114, 2026-11-19): the suites the two RED-filing checkers
#: without one WOULD be graded under (drills `self_test.drill_architecture`
#: and `drill_double_loop`). ~~NOT CONSULTED by anything until R-CL114-1 is
#: ruled: mapping DOUBLE_LOOP opens a path for its RED to freeze the creation
#: loop after MIN_RUNS_FOR_RED clean runs. Today their false alarms are charged
#: to suite null (3 and 2 on the record, 2026-11-19).~~
#: *(Struck 2026-11-20, session A14: R-CL114-1 was ruled (E). Both are now in
#: SUITE_OF_CHECKER, and the path to a freeze is closed by the RED bar, not
#: by leaving them unmapped. The name is kept because the pinned gate
#: scripts/mc_cl114_1_enrolment.py imports it; it is no longer "pending".
#: The record on 2026-11-20 is 2 false alarms for ARCHITECTURE and 3 for
#: DOUBLE_LOOP; the struck "3 and 2", read in the order the drills are named,
#: had them the wrong way round.)*
SUITES_PENDING_RULING = {
    "ARCHITECTURE": "architecture.append_only",
    "DOUBLE_LOOP": "double_loop.reask",
}

#: R-CL114-1 option E: the checkers whose suites are seeded from their OWN
#: record, not started at zero (research note, breaks K2-K4): runs are the
#: checker's own run days on the harness ledger, false alarms are the
#: false-alarm ledger's rows BY CHECKER (its older rows say suite null).
CARRIED_SUITES = {c: SUITE_OF_CHECKER[c] for c in ("ARCHITECTURE", "DOUBLE_LOOP")}

STORM_WINDOW_DAYS = 7


def _rows(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    from adaptive_apex.governance import jsonl_rows as _jr
    return _jr.rows(path)


def _append(path: str, row: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")


def checker_of_questions(ledger_rows: Iterable, qids: Sequence[str]) -> Optional[str]:
    """The checker that asked these questions, from the harness ledger.
    Questions asked by more than one checker charge the first seen."""
    want = set(qids)
    for r in ledger_rows:
        q = r.question_id if hasattr(r, "question_id") else r.get("question_id")
        if q in want:
            return r.checker if hasattr(r, "checker") else r.get("checker")
    return None


def _history_states(order: dict) -> List[str]:
    out = []
    for h in order.get("history") or []:
        out.append(h.get("to") if isinstance(h, dict) else str(h))
    return out


def dispositioned(acts_by_order: Dict[str, List[dict]]) -> Dict[str, dict]:
    """order_id -> the DO_NOTHING act whose reason says the alarm was false."""
    out: Dict[str, dict] = {}
    for oid, acts in acts_by_order.items():
        for a in acts:
            if a.get("kind") == "DO_NOTHING" and a.get("reason") in FALSE_ALARM_REASONS:
                out[oid] = a
                break
    return out


def cleared_without_change(chain: Dict[str, dict], ledger_rows: Sequence,
                           run_on: str, superseded: Optional[set] = None,
                           ) -> Dict[str, dict]:
    """order_id -> {green_days, since} for orders never remediated whose
    questions have all read GREEN on RESOLVED_GREEN_DAYS distinct run days
    after they were filed (H10: red-without-code-change)."""
    out: Dict[str, dict] = {}
    for oid, order in chain.items():
        if order.get("state") == "CLOSED":
            continue
        if superseded is not None and oid in superseded:
            continue        # a duplicate of a condition another order carries
        if "REMEDIATION_APPLIED" in _history_states(order):
            continue
        qids = list(order.get("question_ids") or [])
        if not qids:
            continue
        filed = str(order.get("recorded_on") or "")[:10]
        days = question_days(ledger_rows, qids)
        green = sorted(d for d, day in days.items()
                       if d > filed and d <= run_on and all_green(day, qids))
        if len(green) >= RESOLVED_GREEN_DAYS:
            out[oid] = {"green_days": green[:RESOLVED_GREEN_DAYS], "since": filed,
                        "question_ids": qids}
    return out


def record_false_alarms(run_on: str, ledger_rows: Sequence,
                        health_root: str = HEALTH_DATA_DIR) -> List[dict]:
    """Append the false alarms not yet on the ledger; return the new rows."""
    path = os.path.join(health_root, FALSE_ALARMS_BASENAME)
    known = {r["order_id"] for r in _rows(path)}
    chain = load_chain(health_root)
    new: List[dict] = []

    def charge(oid: str, basis: str, detail: dict) -> None:
        if oid in known:
            return
        qids = list((chain.get(oid) or {}).get("question_ids") or detail.get("question_ids") or [])
        checker = checker_of_questions(ledger_rows, qids)
        row = {"order_id": oid, "recorded_on": run_on, "basis": basis,
               "checker": checker, "suite": SUITE_OF_CHECKER.get(checker or ""),
               "question_ids": qids, **detail}
        _append(path, row)
        known.add(oid)
        new.append(row)

    for oid, act in dispositioned(load_acts(health_root)).items():
        charge(oid, "DISPOSITIONED (H59 DO_NOTHING: %s)" % act.get("reason"),
               {"act_by": act.get("by"), "act_on": act.get("run_on"),
                "act_detail": act.get("detail")})
    superseded = {oid for oid, o in latest_orders(health_root).items()
                  if o.get("status") == "SUPERSEDED"}
    for oid, d in cleared_without_change(chain, ledger_rows, run_on, superseded).items():
        charge(oid, "CLEARED (H10 red-without-code-change: %d GREEN run days, "
                    "no remediation applied)" % RESOLVED_GREEN_DAYS, d)
    return new


def charged_tonight(new_rows: Sequence[dict]) -> Dict[str, int]:
    """suite -> false alarms charged in this run (unsuited rows excluded)."""
    out: Dict[str, int] = {}
    for r in new_rows:
        if r.get("suite"):
            out[r["suite"]] = out.get(r["suite"], 0) + 1
    return out


def week_count(run_on: str, health_root: str = HEALTH_DATA_DIR) -> int:
    """H31's storm counter: ledger rows in the trailing seven days."""
    end = _dt.date.fromisoformat(run_on[:10])
    start = end - _dt.timedelta(days=STORM_WINDOW_DAYS - 1)
    n = 0
    for r in _rows(os.path.join(health_root, FALSE_ALARMS_BASENAME)):
        try:
            d = _dt.date.fromisoformat(str(r.get("recorded_on"))[:10])
        except ValueError:
            continue
        if start <= d <= end:
            n += 1
    return n


def carried_record(checker: str, suite: str, ledger_rows: Iterable,
                   false_alarm_rows: Iterable[dict], before: str) -> SuiteRecord:
    """R-CL114-1 option E: a suite's standing re-derived from its checker's
    OWN record before `before` (exclusive, an ISO date), replayed day by day
    through the shipped `record_run` / `record_false_alarm`, so the
    quarantine falls out as H10 would have set it (break K1).

    Runs are the checker's distinct run days on the harness ledger, not the
    estate's (K2). False alarms are the false-alarm ledger's rows whose
    `checker` is this checker, whatever their `suite` says (K3). It is a pure
    function of the two stores, so a lost or rebuilt ladder file re-derives
    the same record (K4). No wall clock is read: `before` is the caller's."""
    days = set()
    for r in ledger_rows:
        c = r.checker if hasattr(r, "checker") else r.get("checker")
        d = str(r.run_on if hasattr(r, "run_on") else r.get("run_on"))[:10]
        if c == checker and d < before:
            days.add(d)
    fa: Dict[str, int] = {}
    for r in false_alarm_rows:
        d = str(r.get("recorded_on"))[:10]
        if r.get("checker") == checker and d < before:
            fa[d] = fa.get(d, 0) + 1
    rec = SuiteRecord(suite=suite, clean_runs=0)   # R-CL914-1: the count falls out of the replay
    for d in sorted(days | set(fa)):
        k = fa.get(d, 0)
        if d in days:
            rec.record_run(false_alarm=k > 0, run_on=d)
            k -= 1
        for _ in range(max(k, 0)):
            rec.record_false_alarm(d)
    first = min(days | set(fa)) if (days or fa) else None
    rec.carried_from = (f"{checker}'s own record before {before}: "
                        f"{rec.runs} run days from {first}, {rec.false_alarms} "
                        "false alarms by checker (R-CL114-1 option E)"
                        if first else
                        f"{checker} had no record before {before} (R-CL114-1 option E)")
    return rec


def seed_carried(ladder: AuthorityLadder, run_on: str, drilled: Iterable[str],
                 health_root: str = HEALTH_DATA_DIR) -> List[str]:
    """Seed each CARRIED suite drilled tonight whose record was never carried
    and has counted nothing (first enrolment, or a ladder file lost). Its
    tonight's recall is kept. Returns the suites seeded."""
    from .ledger import LEDGER_BASENAME
    drilled = set(drilled)
    todo = [(c, s) for c, s in CARRIED_SUITES.items() if s in drilled
            and (s not in ladder.suites
                 or (ladder.suites[s].carried_from is None and ladder.suites[s].runs == 0))]
    if not todo:
        return []
    ledger = _rows(os.path.join(health_root, LEDGER_BASENAME))
    fa_rows = _rows(os.path.join(health_root, FALSE_ALARMS_BASENAME))
    out = []
    for checker, suite in todo:
        rec = carried_record(checker, suite, ledger, fa_rows, before=run_on[:10])
        old = ladder.suites.get(suite)
        if old is not None:
            rec.mutation_recall = old.mutation_recall
        ladder.suites[suite] = rec
        out.append(suite)
    return out


def apply_to_ladder(ladder: AuthorityLadder, run_on: str,
                    new_rows: Sequence[dict], recalls: Dict[str, float],
                    health_root: str = HEALTH_DATA_DIR) -> Dict[str, int]:
    """The nightly's step 1, with the measured value: one run per drilled
    suite, false_alarm = charged tonight; the storm counter derived.
    A CARRIED suite is seeded from its own record first (R-CL114-1 E).
    R-CL914-1 (S7), PROVISIONAL: a suite whose clean-run count is unknown is
    seeded from the ledgers before tonight's run, and after tonight's runs
    are charged every drilled suite is stepped once (`step_ladder`), before
    the authority gate reads the ladder."""
    seed_carried(ladder, run_on, recalls, health_root)
    seed_clean_runs(ladder, run_on, recalls, health_root)
    charged = charged_tonight(new_rows)
    for suite, recall in recalls.items():
        rec = ladder.suite(suite)
        rec.mutation_recall = recall
        rec.record_run(false_alarm=suite in charged, run_on=run_on)
        for _ in range(charged.get(suite, 0) - 1):     # H10 counts alarms
            rec.record_false_alarm(run_on)
    step_ladder(ladder, run_on, recalls)
    ladder.week_false_alarms = week_count(run_on, health_root)
    return charged


def _checker_of_suite(suite: str) -> Optional[str]:
    for checker, s in SUITE_OF_CHECKER.items():
        if s == suite:
            return checker
    return None


def seed_clean_runs(ladder: AuthorityLadder, run_on: str, drilled: Iterable[str],
                    health_root: str = HEALTH_DATA_DIR) -> List[str]:
    """R-CL914-1 (S7): derive each drilled suite's clean-run count, where the
    ladder does not carry one (the night this shipped, or a lost ladder file),
    from the two ledgers `carried_record` replays (the checker's own run days
    before `run_on`, its false alarms by checker). Never started at zero: that
    would discard every clean night already on record (gate I4). Returns the
    suites seeded."""
    todo = [s for s in drilled
            if _checker_of_suite(s) is not None
            and ladder.suite(s).clean_runs is None]
    if not todo:
        return []
    from .ledger import LEDGER_BASENAME
    ledger = _rows(os.path.join(health_root, LEDGER_BASENAME))
    fa_rows = _rows(os.path.join(health_root, FALSE_ALARMS_BASENAME))
    for suite in todo:
        rec = carried_record(_checker_of_suite(suite), suite, ledger, fa_rows,
                             before=run_on[:10])
        ladder.suites[suite].clean_runs = rec.clean_runs
    return todo


def step_ladder(ladder: AuthorityLadder, run_on: str,
                drilled: Iterable[str]) -> Dict[str, Tuple[str, str]]:
    """R-CL914-1 (S7): step every drilled suite once tonight
    (`SuiteRecord.step_night`). Returns {suite: (rung before, rung after)}
    for the suites whose rung moved."""
    moved: Dict[str, Tuple[str, str]] = {}
    for suite in drilled:
        rec = ladder.suites.get(suite)
        if rec is None:
            continue
        before = rec.rung
        after = rec.step_night(run_on[:10])
        if after != before:
            moved[suite] = (before, after)
    return moved


def false_alarm_receipt(run_on: str, new_rows: Sequence[dict],
                        ladder: AuthorityLadder,
                        health_root: str = HEALTH_DATA_DIR) -> CheckReceipt:
    """AMBER when a false alarm was charged tonight (the suite named, and
    whether it is now quarantined or the estate in storm); GREEN otherwise
    with the ledger's standing figures — a measured zero of a ledger with a
    live write path, not a vacuous tick."""
    total = len(_rows(os.path.join(health_root, FALSE_ALARMS_BASENAME)))
    week = ladder.week_false_alarms
    standing = "; ".join(
        f"{name} {rec.false_alarms}/{rec.runs} runs ({rec.rung})"
        for name, rec in sorted(ladder.suites.items()))
    if new_rows:
        parts = []
        for r in new_rows:
            suite = r.get("suite") or f"{r.get('checker')} (no drill suite — no authority to lose)"
            parts.append(f"{r['order_id']} charged to {suite}: {r['basis']}")
        quarantined = sorted(n for n, rec in ladder.suites.items() if rec.rung == "QUARANTINED")
        outcome, detail = "AMBER", (
            f"{len(new_rows)} false alarm(s) recorded tonight — " + "; ".join(parts)
            + f" || week {week}/{STORM_BUDGET_PER_WEEK}"
            + (" STORM" if ladder.storm else "")
            + (f" || quarantined: {quarantined}" if quarantined else "")
            + f" || ladder: {standing}")
    else:
        outcome, detail = "GREEN", (
            f"no false alarm charged tonight; ledger {total} row(s), week {week}"
            + (" STORM" if ladder.storm else "") + f" || ladder: {standing}")
    return CheckReceipt(
        run_on=run_on, checker="CORRECT", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note="closure_acts.jsonl DO_NOTHING reasons; closure_chain.jsonl "
                    "orders never remediated against the harness ledger's GREEN days",
        detail=detail)
