"""F176 / CL-697 condition (b), QUARANTINE, and CL-759 (RATIFIED by Hussain,
"yes", ledger note 389323d5): a judgement dated into a closed week is never
evidence; the cell is judged once afresh as an ordinary on-time row in the
next live week. Evidence: research/R-CL697-sample-size-and-basket.md (the
four-step redo, pre-registration c7f369a6, results 6d27c76a, step 2 quoted at
bd2750b6).

RED plants (fail before the build):
  * a late PENDING row is resolved REFUSED_LATE at once, never promoted;
  * it joins no week's m (before: it joined the next closing week);
  * a late FAILED row is accounted for too (CL-759: before, it was counted in
    no m and named nowhere, so inclusion depended on whether it passed);
  * each quarantined row puts its cell on the re-judge list, linked by the
    late row's batch_id;
  * a row already quarantined is not quarantined twice.
GREEN twin (passes before and after): on-time rows close exactly as before.
"""
from __future__ import annotations

from adaptive_apex.research import batch_control as bc

# 2026-11-02 is a Monday (ISO week 2026-W45); 2026-11-09 is W46.
W45, W46, W47 = "2026-11-03", "2026-11-10", "2026-11-17"


def _row(bid, judged_on, p, **kw):
    r = {"batch_id": bid, "run_on": judged_on, "judged_on": judged_on,
         "door_p": p, "final_pass": True, "strategy_id": f"S-{bid}",
         "instrument": "AMD.US", "interval": "1d", "family": "breakout"}
    r.update(kw)
    return r


def _closed_w45():
    return [{"week": bc.week_of(W45), "closed_on": W46}]


def test_a_late_pending_row_is_refused_late_and_never_promoted():
    late = _row("L1", W45, 1e-9)                   # would be a sure discovery
    due = bc.close_due(run_on=W47, pending=[late, _row("T1", W46, 1e-9)],
                       passes=[], failures=[], controls=_closed_w45())
    q = [r for r in due.quarantined if r["batch_id"] == "L1"]
    assert q and q[0]["batch_control"]["decision"] == bc.REFUSED_LATE
    assert q[0]["final_pass"] is False
    assert all("L1" not in [r["batch_id"] for r in c.promoted] for c in due.closes)


def test_a_late_row_joins_no_weeks_m():
    late = _row("L1", W45, 0.5)
    on_time = [_row(f"T{i}", W46, 0.5) for i in range(3)]
    due = bc.close_due(run_on=W47, pending=[late] + on_time, passes=[], failures=[],
                       controls=_closed_w45())
    (c,) = due.closes
    assert c.control.m == 3


def test_a_late_failed_row_is_accounted_for_cl759():
    late_fail = _row("F1", W45, 0.9, final_pass=False)
    due = bc.close_due(run_on=W47, pending=[_row("T1", W46, 0.5)], passes=[],
                       failures=[late_fail], controls=_closed_w45())
    assert "F1" in due.quarantine_record["quarantined"]
    (c,) = due.closes
    assert c.control.m == 1


def test_each_quarantined_row_puts_its_cell_on_the_rejudge_list():
    late = _row("L1", W45, 0.01)
    late_fail = _row("F1", W45, 0.9, final_pass=False, instrument="LIN.US")
    due = bc.close_due(run_on=W47, pending=[late], passes=[], failures=[late_fail],
                       controls=_closed_w45())
    rj = {r["late_batch_id"]: r for r in due.rejudge}
    assert set(rj) == {"L1", "F1"}
    assert rj["F1"]["instrument"] == "LIN.US" and rj["L1"]["strategy_id"] == "S-L1"
    assert rj["L1"]["judged_week"] == bc.week_of(W45)


def test_a_row_already_quarantined_is_not_quarantined_twice():
    late = _row("L1", W45, 0.01)
    controls = _closed_w45() + [{"kind": "quarantine", "quarantined": ["L1"]}]
    passes_or_fail = [dict(late, batch_control={"decision": bc.REFUSED_LATE})]
    due = bc.close_due(run_on=W47, pending=[late], passes=[], failures=passes_or_fail,
                       controls=controls)
    assert due.quarantined == () and due.rejudge == ()
    assert due.quarantine_record is None


def test_on_time_rows_close_as_before():
    rows = [_row("A", W46, 1e-9), _row("B", W46, 0.9)]
    due = bc.close_due(run_on=W47, pending=rows, passes=[], failures=[],
                       controls=_closed_w45())
    (c,) = due.closes
    assert [r["batch_id"] for r in c.promoted] == ["A"]
    assert [r["batch_id"] for r in c.refused] == ["B"]
