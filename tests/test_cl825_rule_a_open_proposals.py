"""F53 / CL-825, R built PROVISIONAL (session A12, 2026-12-02; R-CL825-2 RULED by Hussain, "yes",
ledger addendum 1540).

Rule A's reader held a class at AWAITING_HORIZON whenever ANY due proposal was open, including one
whose claim cannot count whatever its outcome and one that cannot change the verdict. R reads, in
order:
  1. NOT_MET on the observed occasions alone (unchanged);
  2. the waiting set EXCLUDES a due proposal whose claim cannot count, decided by the class's own
     rule from records fixed by its horizon (universe: no applied_by_hand decision dated on or
     before its horizon, the latest decision standing; the same helper the resolver uses), each
     exclusion named;
  3. BELOW_FLOOR on observed occasions only (now before the wait: no open outcome can lift the
     observed count past the floor);
  4. MET with open proposals only if Rule A still holds with every remaining due open proposal,
     in-wait AND stopped, counted a LOSS in its own sweep date's occasion; otherwise UNMEASURED,
     AWAITING_HORIZON while any in-wait one could tip it, else STOPPED_SERIES.

Research and gate: research/R-F53-CL825-CL828-rule-a-reader-and-gate.md sections 3, 7 and 8;
pre-registration bc67dec3, gate c91c08d2 (O0 frozen at bb8bafa2), results 8ba53c0d.
"""
from __future__ import annotations

import datetime as dt

from adaptive_apex.health import milestone_score as M
from adaptive_apex.research import shadow_proposals as SP

H = 7
RUN_ON = "2026-12-31"


def tick(d: str) -> int:
    return dt.date.fromisoformat(str(d)[:10]).toordinal()


def _day(i: int) -> str:
    return (dt.date(2026, 6, 1) + dt.timedelta(days=i)).isoformat()


def _raised(pid: str, d: str):
    return {"kind": "raised", "proposal_id": pid, "run_on": d, "horizon_tick": tick(d) + H,
            "horizon_bars": H, "forecasts": {"if_applied": {"passes_floor": 3}}}


def _applied(pid: str, on: str):
    return {"kind": "decided", "proposal_id": pid, "run_on": on, "on": on,
            "disposition": SP.APPLIED_BY_HAND}


def _resolved(pid: str, d: str, cls: str):
    return {"kind": "resolved", "proposal_id": pid, "run_on": d,
            "scores": {"if_applied": {"class": cls, "passes_floor": 3}}}


def _observed(i: int, win: bool):
    d, pid = _day(7 * i), f"U{i}"
    return [_raised(pid, d), _applied(pid, d),
            _resolved(pid, _day(7 * i + H), "AS_EXPECTED" if win else "WORSE")]


def _open(i: int, *, applied: bool):
    """Raised on week i, due at +H, unresolved; applied by hand in time or not at all."""
    d, pid = _day(7 * i), f"P{i}"
    return [_raised(pid, d)] + ([_applied(pid, d)] if applied else [])


_DEFAULT = object()


def _read(rows, run_on=RUN_ON, countable=_DEFAULT):
    if countable is _DEFAULT:
        countable = getattr(SP, "claim_can_count", None)
    kw = {"countable": countable} if countable is not None else {}
    return M.rule_a_class(rows, run_on, claim=M.universe_claim, tick_of=tick, **kw)


def _record(wins: int, losses: int = 0):
    rows = []
    for i in range(wins):
        rows += _observed(i, True)
    for i in range(wins, wins + losses):
        rows += _observed(i, False)
    return rows


# ---------------------------------------------------------------- the plants (RED on HEAD)

def test_plant_an_open_proposal_whose_claim_cannot_count_no_longer_blocks():
    """Five observed wins and one due universe proposal nobody applied by hand: its claim can
    only resolve UNRESOLVABLE, so no outcome of it changes Rule A. R excludes it, names it, and
    reads MET. HEAD read AWAITING_HORIZON."""
    rows = _record(5) + _open(20, applied=False)
    r = _read(rows, run_on=_day(7 * 20 + H + 1))
    assert (r["state"], r["reason"]) == (M.MET, "MET"), r["detail"]
    assert "P20" in r["detail"] and "cannot count" in r["detail"]


def test_plant_a_below_floor_class_reads_below_floor_not_awaiting():
    """Two observed occasions and one open, countable, in-wait proposal: no outcome lifts the
    observed count to the floor, so the true blocker is BELOW_FLOOR. HEAD read AWAITING_HORIZON."""
    rows = _record(2) + _open(10, applied=True)
    r = _read(rows, run_on=_day(7 * 10 + H + 1))
    assert (r["state"], r["reason"]) == (M.UNMEASURED, "BELOW_FLOOR"), r["detail"]


def test_plant_an_open_proposal_that_cannot_tip_rule_a_no_longer_blocks():
    """Six observed wins and one open, countable, in-wait proposal: counted a LOSS it still
    cannot make Rule A fail, so R reads MET and names it. HEAD read AWAITING_HORIZON."""
    rows = _record(6) + _open(20, applied=True)
    r = _read(rows, run_on=_day(7 * 20 + H + 1))
    assert (r["state"], r["reason"]) == (M.MET, "MET"), r["detail"]
    assert "P20" in r["detail"]


# ---------------------------------------------------------------- the healthy twins

def test_twin_an_open_proposal_that_could_tip_rule_a_still_holds_it():
    """The safety half: five observed occasions, four lost, one won (not yet significant), and
    open countable in-wait proposals that, counted LOSSES, make Rule A fail. R withholds MET and
    reads AWAITING_HORIZON, naming the blockers. Unchanged from HEAD."""
    rows = _record(1, 4) + _open(20, applied=True) + _open(21, applied=True) + _open(22, applied=True)
    r = _read(rows, run_on=_day(7 * 22 + H + 1))
    assert (r["state"], r["reason"]) == (M.UNMEASURED, "AWAITING_HORIZON"), r["detail"]
    assert "P22" in r["detail"]


def test_twin_not_met_on_the_observed_alone_is_unchanged():
    rows = _record(0, 6) + _open(20, applied=True)
    r = _read(rows, run_on=_day(7 * 20 + H + 1))
    assert (r["state"], r["reason"]) == (M.NOT_MET, "FAILED"), r["detail"]


def test_twin_no_open_proposal_reads_as_before():
    r = _read(_record(6))
    assert (r["state"], r["reason"]) == (M.MET, "MET"), r["detail"]


def test_twin_without_a_countable_rule_every_due_proposal_still_waits():
    """A caller that passes no `countable` (the regime class, whose heads are scored whatever a
    human does) excludes nothing: the unapplied proposal counts as possibly LOSING."""
    rows = _record(1, 4) + _open(20, applied=False) + _open(21, applied=False) + _open(22, applied=False)
    r = _read(rows, run_on=_day(7 * 22 + H + 1), countable=None)
    assert (r["state"], r["reason"]) == (M.UNMEASURED, "AWAITING_HORIZON"), r["detail"]


# ---------------------------------------------------------------- one helper, two callers

def test_the_resolver_and_the_reader_share_one_applied_in_time_rule():
    d = _day(0)
    raised = _raised("X", d)
    late = _applied("X", _day(H + 1))
    assert SP.applied_in_time(raised, _applied("X", d))
    assert SP.applied_in_time(raised, _applied("X", _day(H)))
    assert not SP.applied_in_time(raised, late)
    assert not SP.applied_in_time(raised, None)
    assert not SP.applied_in_time(raised, dict(_applied("X", d), disposition="refused_by_hand"))
    # the latest decision stands, as `ShadowProposals.decisions` reads it
    assert not SP.claim_can_count(raised, [_applied("X", d), late])
    assert SP.claim_can_count(raised, [late, _applied("X", d)])


def test_the_adaptation_reader_passes_the_universe_rule_and_none_for_regime():
    """`read_adaptation_record` reads the universe class with `claim_can_count` and the regime
    class with no exclusion rule (both its heads are scored whatever a human does)."""
    assert M.class_countable() == (None, SP.claim_can_count)
