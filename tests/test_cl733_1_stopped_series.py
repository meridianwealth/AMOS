"""F32 / R-CL733-1, RULED S4 by Hussain (ledger 0ba0a135; session A4, 2026-11-17).

A regime proposal past its horizon whose series never covers its window (the vendor stopped, or
the pair left `PAIRS`) is STOPPED once `run_on >= horizon_tick + horizon_bars`, the proposal's
own window length past its horizon. Rule A then reads, in order:
  * NOT_MET if the OBSERVED proposals alone fail (unchanged);
  * AWAITING_HORIZON while any due proposal is still inside its wait (unchanged);
  * MET only if Rule A still passes with every stopped proposal counted a LOSS in its own sweep
    date's occasion; the 5-occasion floor counts observed occasions only;
  * otherwise UNMEASURED `STOPPED_SERIES`, naming them.
Before S4, one stopped proposal held S1-7 at AWAITING_HORIZON for ever.

Research and simulation: research/R-CL733-1-defer-four-step.md (pre-registration 767b9a30, result
7d45fd94), scripts/mc_cl733_1_stopped_series.py.
"""
from __future__ import annotations

import datetime as dt

from adaptive_apex.health import milestone_score as M

H = 63
RUN_ON = "2026-12-31"


def tick(d: str) -> int:
    return dt.date.fromisoformat(str(d)[:10]).toordinal()


def claim(raised, res):
    out = res.get("out")
    return (out, "") if out else (None, "a head was not scored (INCONCLUSIVE)")


def _day(i: int) -> str:
    return (dt.date(2026, 6, 1) + dt.timedelta(days=i)).isoformat()


def _observed(i: int, out: str):
    """A proposal raised on day i, due long before RUN_ON, resolved with `out`."""
    d = _day(i)
    return [{"kind": "raised", "proposal_id": f"O{i}", "run_on": d,
             "horizon_tick": tick(d) + H, "horizon_bars": H},
            {"kind": "resolved", "proposal_id": f"O{i}", "run_on": _day(i + H), "out": out}]


def _open(pid: str, raised_on: str, *, horizon_tick: int, horizon_bars=H):
    row = {"kind": "raised", "proposal_id": pid, "run_on": raised_on,
           "horizon_tick": horizon_tick}
    if horizon_bars is not None:
        row["horizon_bars"] = horizon_bars
    return [row]


def _stopped(pid: str, i: int):
    """Raised on day i, due at +H, never resolved: stopped by RUN_ON (i + 2H <= RUN_ON)."""
    d = _day(i)
    return _open(pid, d, horizon_tick=tick(d) + H)


def _read(rows, run_on=RUN_ON):
    return M.rule_a_class(rows, run_on, claim=claim, tick_of=tick)


def _wins(n, start=0):
    return [r for i in range(start, start + n) for r in _observed(i, M.WIN)]


def test_plant_a_stopped_series_no_longer_blocks_met_for_ever():
    """RED on HEAD (AWAITING_HORIZON for ever): five observed wins and one proposal whose series
    stopped. Counted a loss, it cannot tip the sign test (1 loss of 6), so S4 reads MET."""
    rows = _wins(5) + _stopped("S1", 20)
    r = _read(rows)
    assert (r["state"], r["reason"]) == (M.MET, "MET"), r["detail"]
    assert "S1" in r["detail"] and "stopped" in r["detail"]


def test_plant_stopped_proposals_that_could_tip_the_verdict_read_stopped_series():
    """RED on HEAD (it reads AWAITING_HORIZON): observed 1 win, 4 losses over 5 occasions is not
    significantly worse (p 0.19), but with 3 stopped proposals counted losses it is (7 of 8, p
    0.035 < 0.05). S4 withholds MET and names them; it does NOT assert NOT_MET."""
    rows = (_observed(0, M.WIN) + [r for i in range(1, 5) for r in _observed(i, M.LOSS)]
            + _stopped("S1", 10) + _stopped("S2", 11) + _stopped("S3", 12))
    r = _read(rows)
    assert (r["state"], r["reason"]) == (M.UNMEASURED, "STOPPED_SERIES"), r["detail"]
    for pid in ("S1", "S2", "S3"):
        assert pid in r["detail"]


def test_twin_a_proposal_inside_its_wait_still_reads_awaiting_horizon():
    """Green on HEAD and after: past its horizon but not yet H past it, the window may still fill
    (a late sweep, a refresh outage). S4 changes nothing here.

    *Dated note, 2026-12-02 (F53 / CL-825, R-CL825-2 RULED by Hussain, "yes", ledger addendum
    1540; session A12):* an in-wait proposal now blocks MET only where, counted a LOSS, it could
    tip Rule A. The world is changed to one where it could, so this still pins what it was for:
    an in-wait proposal reads AWAITING_HORIZON, never STOPPED_SERIES."""
    d = _day(200)                         # 2026-12-18; horizon 2026-12-25; stopped from 2027-02-26
    rows = (_observed(0, M.WIN) + [r for i in range(1, 5) for r in _observed(i, M.LOSS)]
            + _open("W1", d, horizon_tick=tick("2026-12-25"))
            + _open("W2", _day(201), horizon_tick=tick("2026-12-25"))
            + _open("W3", _day(202), horizon_tick=tick("2026-12-25")))
    r = _read(rows)
    assert (r["state"], r["reason"]) == (M.UNMEASURED, "AWAITING_HORIZON"), r["detail"]
    assert "W1" in r["detail"]


def test_twin_observed_failure_reads_not_met_whatever_is_stopped():
    """NOT_MET is read on the observed proposals alone and comes first, as before."""
    rows = [r for i in range(6) for r in _observed(i, M.LOSS)] + _stopped("S1", 20)
    r = _read(rows)
    assert (r["state"], r["reason"]) == (M.NOT_MET, "FAILED"), r["detail"]


def test_a_stopped_proposal_does_not_count_towards_the_floor():
    """Four observed occasions plus a stopped one is still below the floor of 5."""
    rows = _wins(4) + _stopped("S1", 20)
    r = _read(rows)
    assert (r["state"], r["reason"]) == (M.UNMEASURED, "BELOW_FLOOR"), r["detail"]


def test_a_proposal_with_no_window_length_is_never_bounded():
    """Fail closed: without `horizon_bars` the bound cannot be computed, so the proposal waits
    (AWAITING_HORIZON), as it did before S4.

    *Dated note, 2026-12-02 (F53 / CL-825, R-CL825-2 RULED by Hussain, "yes", ledger addendum
    1540; session A12):* an in-wait proposal now blocks MET only where, counted a LOSS, it could
    tip Rule A. The world is changed to one where it could, so this still pins what it was for:
    an in-wait proposal reads AWAITING_HORIZON, never STOPPED_SERIES."""
    d = _day(20)
    rows = (_observed(0, M.WIN) + [r for i in range(1, 5) for r in _observed(i, M.LOSS)]
            + _open("N1", d, horizon_tick=tick(d) + H, horizon_bars=None)
            + _open("N2", _day(21), horizon_tick=tick(d) + H, horizon_bars=None)
            + _open("N3", _day(22), horizon_tick=tick(d) + H, horizon_bars=None))
    r = _read(rows)
    assert (r["state"], r["reason"]) == (M.UNMEASURED, "AWAITING_HORIZON"), r["detail"]


def test_a_revived_series_is_scored_on_its_real_outcome():
    """"Stopped" is a reading, never a written resolution: once the proposal resolves, its real
    outcome counts and nothing of the stop remains."""
    rows = _wins(5) + _stopped("S1", 20) + [
        {"kind": "resolved", "proposal_id": "S1", "run_on": "2026-12-30", "out": M.WIN}]
    r = _read(rows)
    assert (r["state"], r["reason"]) == (M.MET, "MET"), r["detail"]
    assert "6 won, 0 lost" in r["detail"] and "stopped" not in r["detail"]


def test_a_stopped_proposal_joins_its_own_sweep_dates_occasion():
    """One sweep date is one occasion (Rule A). A stopped proposal raised the same day as an
    observed win makes that occasion's worst-case mean 0, a tie, not a second occasion."""
    rows = _wins(5) + [{"kind": "raised", "proposal_id": "S1", "run_on": _day(0),
                        "horizon_tick": tick(_day(0)) + H, "horizon_bars": H}]
    r = _read(rows)
    assert (r["state"], r["reason"]) == (M.MET, "MET"), r["detail"]
    assert "worst case 4 won, 0 lost" in r["detail"], r["detail"]
