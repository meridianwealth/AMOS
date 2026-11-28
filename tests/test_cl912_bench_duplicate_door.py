"""CL-912 (F216): the rule bench must READ its duplicate door for a rule that exists only on sub-day bars.

On HEAD before the fix the null overlap was computed on daily worlds alone; `abnormal_day_momentum` cannot hold on a
daily bar, every null phi was undefined, `max_excess_phi` was None and the verdict read ADMIT past a door that never
opened. Seeded walks only: no store and no return of a rule on a real series is read here.
"""
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import rule_bench as rb  # noqa: E402
from adaptive_apex.research import rule_library as rl  # noqa: E402
import scripts.run_rule_bench as bench  # noqa: E402

FAMILY = "abnormal_day_momentum"
BOOK = ["breakout", "ts_momentum"]


@pytest.fixture
def registered(monkeypatch):
    """The bench's own registration of its candidates, undone after the test: a refused rule left in the engine's
    tables would break `test_only_admitted_rules_reach_the_engine` for whoever runs next."""
    import scripts.run_specifications as rs
    for fam, rule in rl.CANDIDATES.items():
        if fam not in rs.SINGLE:
            monkeypatch.setitem(rs.SINGLE, fam, rule.fn)
        if fam not in rs.GRIDS:
            monkeypatch.setitem(rs.GRIDS, fam, ([dict(g) for g in rule.grid], dict(rule.candidate)))
    return rs


def _record(**over):
    rec = {"family": FAMILY, "market": "fx", "interval": "8h", "book": list(BOOK),
           "causal": {"checked": 40, "moved": 0}, "median_trades_per_year": 4.1, "max_excess_phi": None,
           "nearest": None, "median_cost_sharpe": 0.61, "median_phi_with_its_own_daily_form": None,
           "breadth": {"state": "MEASURED", "median_delta": 0.756}}
    rec.update(over)
    return rec


def test_plant_an_unread_duplicate_door_is_refused_not_read_as_cleared():
    """THE PLANT: the 8h record as the bench wrote it on 2026-11-20. On HEAD this returned ADMIT."""
    with pytest.raises(rb.BenchMisuse, match="duplicate door was not read"):
        bench.read_verdict(_record())


def test_twin_the_same_record_with_its_door_read_is_admitted():
    state, _why = bench.read_verdict(_record(max_excess_phi=0.107, nearest="abnormal_rise_fx"))
    assert state == rb.ADMIT


def test_twin_a_read_door_at_the_bar_still_refuses_a_duplicate():
    state, why = bench.read_verdict(_record(max_excess_phi=0.41, nearest="breakout"))
    assert state == rb.REFUSE_DUPLICATE and "breakout" in why


def test_an_empty_book_leaves_nothing_to_overlap_and_is_not_a_misuse():
    state, _why = bench.read_verdict(_record(book=[]))
    assert state == rb.ADMIT


def test_plant_a_sub_day_only_rule_has_no_overlap_reading_on_daily_worlds(registered):
    """The defect's mechanism, held so the fallback below is seen to be needed: daily worlds give it nothing."""
    rule = rl.CANDIDATES[FAMILY]
    got = bench.null_phis(rule, {**rule.candidate, "symbol": "NULL", "interval": "1d"}, BOOK, 0.005, bench.SEEDS[0])
    assert got == {}


def test_the_same_rule_reads_an_overlap_on_worlds_stamped_at_its_own_interval(registered):
    rule = rl.CANDIDATES[FAMILY]
    got = bench.null_phis(rule, {**rule.candidate, "symbol": "NULL", "interval": "8h"}, BOOK, 0.005 / 3 ** 0.5,
                          bench.SEEDS[0], "8h")
    assert set(got) == set(BOOK)
    assert all(abs(v) < rb.DUPLICATE_PHI for v in got.values())


def test_a_restamped_world_keeps_its_walk_and_gains_a_clock():
    world = rb.null_worlds(12, worlds=1, seed=7, vol=0.01)[0]
    got = bench._stamped(world, "8h")
    assert [v for _d, v in got] == [v for _d, v in world]
    assert [d[11:] for d, _v in got[:4]] == ["00:00", "08:00", "16:00", "00:00"]
    assert got[3][0][:10] != got[2][0][:10]


def test_a_daily_rule_s_null_is_still_read_on_daily_worlds_unchanged(registered):
    """The fallback is taken only when the daily null read nothing: an older rule's reading must not move."""
    rule = rl.CANDIDATES["abnormal_rise_fx"]
    cand = {**rule.candidate, "symbol": "NULL", "interval": "1d"}
    assert bench.null_phis(rule, cand, BOOK, 0.005, bench.SEEDS[0]) == \
        bench.null_phis(rule, cand, BOOK, 0.005, bench.SEEDS[0], "1d")
    assert bench.null_phis(rule, cand, BOOK, 0.005, bench.SEEDS[0])
