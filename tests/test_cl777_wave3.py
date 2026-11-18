"""F142 / CL-777 wave 3: the day-unit abnormal-fall candidates (research/R-CL777-rule-programme-wave3.md)."""
import math
import random

import pytest

from adaptive_apex.research import rule_bench as rb
from adaptive_apex.research import rule_library as rl
from adaptive_apex.research import rule_programme as rp


def _walk(n, seed, minutes):
    import datetime as dt
    rng, px, t0, out = random.Random(seed), 100.0, dt.datetime(2021, 1, 1), []
    for k in range(n):
        px *= math.exp(rng.gauss(0.0, 0.01))
        out.append(((t0 + dt.timedelta(minutes=minutes * k)).strftime("%Y-%m-%d %H:%M"), px))
    return out


@pytest.mark.parametrize("interval,per,minutes", [("4h", 6, 240), ("8h", 3, 480)])
def test_a_sub_day_cell_reads_its_window_and_hold_in_days_not_bars(interval, per, minutes):
    """The PLANT: a sub-day rule whose 63 and 1 were read as bars would watch 63 four-hour bars, ten days, and hold
    four hours. It must read 63 days and one day at every bar size."""
    s = _walk(2400, 11, minutes)
    warm = 252 + 63 * per
    have = rb.positions(rl.r_abnormal_fall_days, s, {"n_days": 63, "k": 2.0, "hold_days": 1, "interval": interval},
                        warmup=warm)
    in_days = rb.positions(rl.r_abnormal_drop, s, {"n": 63 * per, "k": 2.0, "hold": per}, warmup=warm)
    in_bars = rb.positions(rl.r_abnormal_drop, s, {"n": 63, "k": 2.0, "hold": 1}, warmup=warm)
    assert have == in_days
    assert have != in_bars


def test_on_daily_bars_the_day_unit_rule_is_the_abnormal_drop_it_wraps():
    """The GREEN TWIN: same path, healthy, where days and bars coincide."""
    s = _walk(1200, 5, 1440)
    have = rb.positions(rl.r_abnormal_fall_days, s, {"n_days": 63, "k": 1.5, "hold_days": 1, "interval": "1d"})
    assert have == rb.positions(rl.r_abnormal_drop, s, {"n": 63, "k": 1.5, "hold": 1})


def test_wave3_rules_are_causal():
    s = _walk(1400, 3, 240)
    got = rb.causal(rl.r_abnormal_fall_days, s, {"n_days": 63, "k": 2.0, "hold_days": 1, "interval": "4h"},
                    warmup=252, max_cuts=30)
    assert got["checked"] > 0 and got["moved"] == 0


def test_no_wave3_fx_rule_reads_the_range_that_is_refused_on_fx():
    """Addenda 1083 and 1085: FX range stays refused, so a wave-3 FX candidate is close-only."""
    r = rl.CANDIDATES["abnormal_fall_fx"]
    assert "fx" in r.markets and not r.needs_range


def test_no_wave3_cell_needs_more_bars_than_the_bench_reads():
    """A 63-day window is 6,048 15m bars, over the bench's 6,000-bar tail: FX 15m and 1h are not wave-3 cells."""
    for fam in ("abnormal_fall_fx", "abnormal_fall_subday"):
        r = rl.CANDIDATES[fam]
        assert not set(r.intervals) & {"15m", "1h"}, fam
        for g in r.grid:
            assert (g["n_days"] + g["hold_days"]) * rl._BARS_PER_DAY[max(r.intervals, key=rl._BARS_PER_DAY.get)] \
                + 253 < 6000


def test_each_wave3_grid_has_two_sourced_points():
    """CL-614: a one-point grid can never pass gate 1's plateau door."""
    for fam in ("abnormal_fall_fx", "abnormal_fall_subday"):
        ks = {g["k"] for g in rl.CANDIDATES[fam].grid}
        assert ks == {2.0, 1.5}, fam


def test_the_admitted_fx_rule_is_in_every_owner_and_reads_admitted():
    """The PLANT for the wiring: benched ADMIT on fx 1d and 8h (artifacts/rule_programme_wave3_2026-11-18/bench), the
    rule must sit in every table rule entry spans, and the register must read it ADMITTED, or the hunt never runs it."""
    assert "abnormal_fall_fx" in rl.ADMITTED
    assert rp.wiring_gaps("abnormal_fall_fx", ".") == []
    by_family = {c.family: c for c in rp.load(".").candidates if c.family}
    assert by_family["abnormal_fall_fx"].state == rp.ADMITTED


@pytest.mark.parametrize("sym,iv,allowed", [
    ("EURUSD.FOREX", "1d", True), ("USDJPY.FOREX", "8h", True),
    ("EURUSD.FOREX", "4h", False),          # refused by cost, RP-abnormal-fall-fx-4h
    ("BTC-USD.CC", "1d", False),            # crypto holds abnormal_drop, not this rule
])
def test_the_fx_rule_is_scoped_to_the_cells_it_was_admitted_on(sym, iv, allowed):
    """The GREEN TWIN, same scope path: only the admitted cells, nothing the bench refused."""
    market = "fx" if sym.endswith(".FOREX") else "crypto"
    assert (rl.scope_refusal("abnormal_fall_fx", market, sym, iv) is None) is allowed


def test_the_register_names_each_wave3_candidate_on_its_own_cells():
    prog = rp.load(".")
    by_family = {c.family: c for c in prog.candidates if c.family}
    assert set(by_family["abnormal_fall_fx"].intervals) == {"1d", "8h"}       # 4h refused by cost, its own entry
    refused_4h = {c.id: c for c in prog.candidates}["RP-abnormal-fall-fx-4h"]
    assert refused_4h.state == rp.REFUSED and refused_4h.intervals == ("4h",)
    assert set(by_family["abnormal_fall_subday"].intervals) == {"8h", "4h"}
    assert by_family["abnormal_fall_subday"].state == rp.REFUSED
    assert by_family["seasonality"].markets == ("crypto",) and by_family["seasonality"].intervals == ("1d",)
