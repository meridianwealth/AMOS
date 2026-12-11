"""F20 / CL-1247, second reading, arm E (PROVISIONAL R-CL1247-2; research/R-CL1247-2-calendar-stores.md).

The liveness deadline keeps an OUTAGE's own closing spacing out of its limit, where an outage is a
spacing that closed more than ESCALATE (3) days past the limit in force: past its limit for more than
the three nightly ambers that make a RED. A business-day store's weekend (3 d) or holiday (4 d)
spacing is within that margin and keeps setting the limit, which is what the reverted A1 build
(66a92c57, addendum 1730) got wrong.

PLANT (red on HEAD 8f49324c): a daily store with one 21-day outage in its history keeps a deadline
above 3 days, so a store frozen for 2 days reads GREEN. TWINS (green on HEAD and on the build): the
CL-780 panel's own history keeps its 4-day holiday look under the limit, and a business-day store's
weekends stay in the limit.
"""
from __future__ import annotations

import importlib.util
import pathlib

from adaptive_apex.health.checkers import alive

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _pinned():
    spec = importlib.util.spec_from_file_location(
        "_mc_cl780_2", ROOT / "scripts" / "mc_cl780_2_panel_alarm.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return list(mod.PINNED)


def _deadline(xs, tmp_path):
    b = alive.AliveBaselines(root=str(tmp_path))
    b.samples["s"] = list(xs)
    return b.deadline("s")


def _daily_with_outage():
    # 57 near-daily spacings (a deterministic wobble of +-0.1 d), one 21.09 d outage after the 40th.
    xs = [1.0 + 0.1 * ((i * 7) % 3 - 1) for i in range(57)]
    xs.insert(40, 21.09)
    return xs


def test_plant_an_outage_does_not_widen_a_daily_stores_deadline(tmp_path):
    d = _deadline(_daily_with_outage(), tmp_path)
    assert d is not None and d < 2.0, d


def test_plant_a_daily_store_frozen_two_days_after_an_outage_is_past_its_deadline(tmp_path):
    d = _deadline(_daily_with_outage(), tmp_path)
    assert 2.0 > d


def test_twin_the_panel_history_keeps_its_four_day_holiday_look_green(tmp_path):
    d = _deadline(_pinned(), tmp_path)
    assert d is not None and d > 4.0, d


def test_twin_every_panel_look_is_below_the_limit_of_the_history_before_it(tmp_path):
    xs = _pinned()
    for i in range(20, len(xs)):
        d = _deadline(xs[:i], tmp_path)
        assert d is not None and xs[i] < d, (i, xs[i], d)


def test_twin_a_business_day_stores_weekends_stay_in_its_limit():
    xs = ([1.0] * 4 + [3.0]) * 8               # Monday-to-Friday writer, 8 weeks
    r = alive.EscalationReplay()
    for x in xs:
        r.feed(x)
    assert r.excluded == [] and r.run == [] and len(r.keep) == len(xs)


def test_three_outages_in_a_row_are_admitted_as_a_change_of_cadence():
    r = alive.EscalationReplay()
    for x in [1.0, 1.1, 0.9] * 4 + [30.0, 30.0, 30.0]:
        r.feed(x)
    assert r.keep[-3:] == [30.0, 30.0, 30.0] and r.run == []
