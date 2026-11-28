"""F199 / CL-59, R1 (RULED by Hussain, "yes", ledger note 7b8a7f23, addendum 1316):
a point-in-time replay counts as ADMISSIBLE only the window bars after the family's LAST fix,
on one clock, with the seen and unseen bars counted and the reservation kept as the boundary only.

PLANTS (RED on the code before this build, which compared a wall-dated reservation with a
data-dated first look and never read the family's fix):
  * a window reserved BEFORE the family's first look, but wholly on or before the family's last
    fix: the two-clock rule reads ADMISSIBLE, and R1 must read WINDOW-CONTAMINATED;
  * a bar dated on the fix day is SEEN (the grain is stated, never tuned);
  * a family the register does not carry reads FIX_UNKNOWN, never admissible;
  * a stale register (git moved, the register did not) is named by `tools/family_fixes.check`.
GREEN TWINS: bars after the fix read ADMISSIBLE with exactly those bars counted unseen, and the
committed register is current.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from adaptive_apex.research import family_fixes as ff
from adaptive_apex.research import pit_replay as pr
from adaptive_apex.research.holdout_reservation import Reservation

REPO = Path(__file__).resolve().parents[1]

REG = {"families": {"ts_momentum": {"fixed_on": "2026-08-25T13:19:30Z", "commit": "f530a04f"}},
       "map_version": {"value": "shape-family-map-2", "fixed_on": "2026-10-13T01:39:02Z"}}


def _res(on):
    return Reservation(instrument="SPY", bar_size="1d", series_end="2026-11-01", total_bars=1000,
                       boundary_index=750, boundary_date="2026-07-01", reserved_on=on, basis="test")


def _days(start, n):
    d0 = dt.date.fromisoformat(start)
    return [(d0 + dt.timedelta(days=k)).isoformat() for k in range(n)]


def test_plant_window_before_fix_reads_contaminated_though_reserved_before_first_look():
    dates = _days("2026-07-01", 40)                       # all before 2026-08-25
    fix = ff.last_fix("ts_momentum", register=REG)
    a = pr.admissibility_r1(_res("2026-06-01"), last_fix=fix, window_dates=dates,
                            first_look_on="2026-09-01", first_look_id="T1")
    # the two-clock rule this replaces would have said ADMISSIBLE here
    assert pr.admissibility(_res("2026-06-01"), first_look_on="2026-09-01").admissible
    assert a.state == pr.CONTAMINATED and not a.admissible
    assert (a.seen_bars, a.unseen_bars) == (40, 0)
    assert a.family_fixed_on == "2026-08-25" and a.fix_basis == "grid"


def test_twin_bars_after_fix_are_admissible_and_counted():
    dates = _days("2026-08-20", 20)                       # 08-20..09-08: 6 seen, 14 unseen
    fix = ff.last_fix("ts_momentum", register=REG)
    a = pr.admissibility_r1(_res("2026-06-01"), last_fix=fix, window_dates=dates,
                            first_look_on=None)
    assert a.state == pr.ADMISSIBLE and a.admissible
    assert (a.seen_bars, a.unseen_bars) == (6, 14)
    assert a.first_unseen_on == "2026-08-26"
    assert "14 unseen" in a.reason and "boundary" in a.reason


def test_plant_fix_day_bar_is_seen():
    s, u, first = ff.split_seen(["2026-08-25", "2026-08-25T16:00:00", "2026-08-26"], "2026-08-25")
    assert (s, u, first) == (2, 1, "2026-08-26")


def test_plant_unknown_family_is_fix_unknown_never_admissible():
    a = pr.admissibility_r1(_res("2026-06-01"), last_fix=ff.last_fix("no_such", register=REG),
                            window_dates=_days("2026-10-01", 5), first_look_on=None)
    assert a.state == pr.FIX_UNKNOWN and not a.admissible


def test_unreserved_stays_unreserved():
    fix = ff.last_fix("ts_momentum", register=REG)
    a = pr.admissibility_r1(None, last_fix=fix, window_dates=_days("2026-10-01", 5), first_look_on=None)
    assert a.state == pr.UNRESERVED and (a.seen_bars, a.unseen_bars) == (0, 5)


def test_convention_and_map_versions_move_the_fix():
    conv = {"ts_momentum": [{"version": 2, "effective": "2026-09-30"}]}
    f = ff.last_fix("ts_momentum", register=REG, conventions=conv)
    assert (f.fixed_on, f.basis) == ("2026-09-30", "convention")
    g = ff.last_fix("ts_momentum", register=REG, conventions=conv, uses_map=True)
    assert (g.fixed_on, g.basis) == ("2026-10-13", "map_version")


def test_plant_stale_register_is_named(monkeypatch):
    import tools.family_fixes as tf
    real = tf.derive()
    stale = json.loads(json.dumps(real))
    stale["families"]["ts_momentum"]["fixed_on"] = "2099-01-01T00:00:00Z"
    monkeypatch.setattr(tf, "derive", lambda repo=None: stale)
    assert any(x.startswith("ts_momentum") for x in tf.check())


@pytest.mark.skipif(not (REPO / ".git").exists(), reason="a release export has no git to derive from")
def test_twin_committed_register_is_current():
    import tools.family_fixes as tf
    assert tf.check() == []


def test_register_carries_every_judged_family():
    import scripts.run_specifications as rs
    reg = ff.load(REPO)
    missing = sorted(f for f in rs.SINGLE if f in rs.GRIDS and f not in reg.get("families", {}))
    assert missing == []


def _judged_kw(tmp_path, **over):
    from tests.test_cl721_replay_wiring import _kw, _series
    return _kw(tmp_path, _series(), **over)


def _reserve(kw):
    import scripts.run_specifications as rs
    from adaptive_apex.research.holdout_reservation import reserve
    s = kw["series"]
    reserve(kw["reservation_path"], instrument="X.US", bar_size="1d", series_end=s[-1][0],
            total_bars=len(s) - rs.WARMUP, boundary_index=kw["dev_end_i"] - rs.WARMUP,
            boundary_date=s[kw["dev_end_i"]][0], reserved_on="2026-01-01")


def test_plant_judged_replay_on_a_window_before_the_real_fix_is_contaminated(tmp_path):
    """On the shipped path with the COMMITTED register: a 2020-2022 window predates every family's
    fix, so R1 reads it seen, whatever the reservation's date says."""
    kw = _judged_kw(tmp_path)
    _reserve(kw)
    b = pr.replay_judged(**kw)
    assert b["state"] == "replayed", b
    assert b["admissibility"] == pr.CONTAMINATED
    assert b["unseen_bars"] == 0 and b["seen_bars"] == b["window_bars"]
    assert b["unseen_paper_sharpe"] is None and b["family_fixed_on"] and b["fix_basis"] == "grid"


def test_twin_judged_replay_splits_the_window_at_the_fix(tmp_path):
    kw = _judged_kw(tmp_path)
    _reserve(kw)
    s = kw["series"]
    mid = s[kw["dev_end_i"] + 60][0]                     # fix 60 bars into the window
    b = pr.replay_judged(**dict(kw, fix_register={"families": {kw["family"]: {"fixed_on": mid + "T12:00:00Z"}}}))
    assert b["admissibility"] == pr.ADMISSIBLE
    assert b["seen_bars"] == 61 and b["unseen_bars"] == b["window_bars"] - 61
    assert b["first_unseen_on"] > mid and b["unseen_paper_net_return"] is not None
