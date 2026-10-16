"""F10 LOOP-COST-INPUT's last four rows (fold of 2026-10-16).

CL-222 - an edge backtest prices what a trade COST: `price_window` takes the
run's own `known_by`, so a corrected figure prices its own past, and the
point-in-time reading COUNTS the bars it charged a refuted figure.
CL-223 - kappa (realised walk / visible walk) is measured from Kraken's public
tape joined to book snapshots, with its biases on every row.
CL-224 - an unregistered US equity is derived from its own data by the
registry's own rule, floored at its published commission plus one tick.
CL-229 - the ISUS v2 docstrings no longer state a reading the ruled CORRECTION
contradicts.

Every test plants its own world; none reads a live store. Research note
`research/R-F10-COST-KNOWLEDGE-AND-BOUNDS.md`; gate
`scripts/mc_f10_cost_knowledge_and_bounds.py`.
"""
import datetime as dt
import math
import os
import pathlib
import random
import re

import pytest

from adaptive_apex.execution import kappa_estimate as ke
from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.research import backtest_costs as bc
from adaptive_apex.research import cell_cost as cl

REPO = pathlib.Path(__file__).resolve().parents[1]
DAYS = [dt.date(2026, 9, 10) + dt.timedelta(days=i) for i in range(40)]


# ── CL-222 ───────────────────────────────────────────────────────────────────

def _isus(known_by=None):
    return bc.price_window(instrument_id="ISUS", venue_id="ibkr",
                           account_class="retail_spot", dates=DAYS,
                           size_usd=10_000.0, known_by=known_by)


def test_a_late_known_by_prices_every_restated_bar_at_the_corrected_figure():
    reg = build_default_registry()
    b = _isus(dt.date(2026, 10, 15))
    assert b.restated_bars > 0 and b.corrected_bars == b.restated_bars
    for d, v in b.per_side_bps_by_date.items():
        day = dt.date.fromisoformat(d)
        want = reg.resolve(instrument_id="ISUS", venue_id="ibkr",
                           account_class="retail_spot", side="BUY",
                           size_usd=10_000.0, as_of_timestamp=day,
                           known_by=dt.date(2026, 10, 15)).total_bps
        assert v == pytest.approx(want, abs=1e-12)


def test_point_in_time_is_unchanged_and_its_refuted_bars_are_COUNTED():
    """No `known_by` is the registry's own `known_by == as_of` lookup, byte for
    byte - and the basis now says how many bars carried a refuted figure."""
    reg = build_default_registry()
    b = _isus(None)
    for d, v in b.per_side_bps_by_date.items():
        day = dt.date.fromisoformat(d)
        assert v == reg.resolve(instrument_id="ISUS", venue_id="ibkr",
                                account_class="retail_spot", side="BUY",
                                size_usd=10_000.0, as_of_timestamp=day,
                                known_by=day).total_bps
    assert b.restated_bars > 0 and b.corrected_bars == 0
    s = b.summary()
    assert "POINT-IN-TIME" in s and "REFUTED" in s and "CL-222" in s


def test_a_known_by_before_the_restatement_still_reads_what_the_registry_said_then():
    """Bars up to the knowledge date: a lookup known by 2026-10-01 is the
    point-in-time belief there. (A bar AFTER its knowledge date legitimately
    differs - it cannot see a schedule recorded later - which is bitemporal
    resolution working, not this fold.)"""
    upto = [d for d in DAYS if d <= dt.date(2026, 10, 1)]
    kw = dict(instrument_id="ISUS", venue_id="ibkr", account_class="retail_spot",
              dates=upto, size_usd=10_000.0)
    b = bc.price_window(known_by="2026-10-01", **kw)
    pit = bc.price_window(known_by=None, **kw)
    assert b.known_by == "2026-10-01"
    assert b.corrected_bars == 0 and b.restated_bars > 0
    assert pit.per_side_bps_by_date == b.per_side_bps_by_date


def test_the_edge_reading_changes_the_cost_where_and_only_where_a_correction_applies():
    pit, edge = _isus(None), _isus(dt.date(2026, 10, 15))
    changed = {d for d in pit.per_side_bps_by_date
               if pit.per_side_bps_by_date[d] != edge.per_side_bps_by_date[d]}
    assert changed and len(changed) <= edge.restated_bars


def test_every_runner_passes_its_recorded_date_as_known_by():
    for name in ("library_backtest.py", "backtest_s023_breadth.py",
                 "backtest_s054_crisis.py", "backtest_s210_index_add.py",
                 "backtest_all_runnable.py", "run_specifications.py",
                 "record_kc4_decomposition.py", "loop_first_pass.py",
                 "loop_open_universe.py", "loop_extended_pilots.py"):
        src = (REPO / "scripts" / name).read_text(encoding="utf-8")
        assert "known_by" in src, f"{name} prices with no knowledge date"


# ── CL-229 ───────────────────────────────────────────────────────────────────

def test_the_isus_v2_contradiction_is_struck_and_not_restated():
    src = (REPO / "adaptive_apex" / "execution" / "cost_registry.py").read_text(
        encoding="utf-8")
    for m in re.finditer(r"true of its own period", src):
        assert src[:m.start()].count("~~") % 2 == 1, (
            "an unstruck 'true of its own period' at line "
            f"{src[:m.start()].count(chr(10)) + 1}")
    assert "Struck 2026-10-15 (CL-229)" in src


# ── CL-224 ───────────────────────────────────────────────────────────────────

def _write_15m(path, closes, start=dt.datetime(2026, 1, 5, 14, 30)):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("date,value\n")
        t = start
        for c in closes:
            fh.write(f"{t:%Y-%m-%d %H:%M},{c}\n")
            t += dt.timedelta(minutes=15)


def _write_ohlcv(path, adv, start=dt.date(2026, 1, 5), days=200):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("date,open,high,low,close,adjusted_close,volume\n")
        for i in range(days):
            fh.write(f"{start + dt.timedelta(days=i)},1,1,1,1,1,{adv}\n")


def _bounce(seed, s_bps, sigma, n, px):
    rng = random.Random(seed)
    mid, out = px, []
    for _ in range(n):
        mid *= math.exp(rng.gauss(0.0, sigma))
        out.append(mid * (1 + (s_bps / 2e4) * (1 if rng.random() < 0.5 else -1)))
    return out


AS_OF = dt.date(2026, 9, 1)
CONST = 2 * 5.51 / 1e4


def test_a_liquid_name_by_volume_is_charged_commission_plus_one_tick(tmp_path):
    _write_15m(tmp_path / "LIQ_US_15m.csv", _bounce(1, 0.0, 0.002, 3000, 200.0))
    _write_ohlcv(tmp_path / "LIQ_US_ohlcv.csv", 5_000_000)
    d = cl.derive_us_equity("LIQ.US", as_of=AS_OF, equity_rt=CONST,
                            cache_dir=str(tmp_path))
    assert d.case == "LIQUID_TICK" and d.round_trip == d.floor
    assert d.spread_bps == pytest.approx(0.01 / d.share_price * 1e4)


def test_a_thin_name_is_charged_the_UPPER_bound_of_an_identified_roll(tmp_path):
    _write_15m(tmp_path / "THN_US_15m.csv", _bounce(2, 60.0, 0.001, 3000, 30.0))
    d = cl.derive_us_equity("THN.US", as_of=AS_OF, equity_rt=CONST,
                            cache_dir=str(tmp_path))
    assert d.case == "THIN_ROLL"
    at_point = cl._us_tiered_round_trip_bps("THN.US", AS_OF, cl.CREATION_NOTIONAL_USD,
                                            d.share_price, d.spread_bps)
    assert d.round_trip * 1e4 > at_point + 1e-6                # point + z se, never the point
    assert "99% upper bound" in d.basis


def test_an_unidentified_name_pays_the_larger_of_floor_and_constant(tmp_path):
    _write_15m(tmp_path / "UNK_US_15m.csv", _bounce(3, 0.0, 0.004, 3000, 80.0))
    d = cl.derive_us_equity("UNK.US", as_of=AS_OF, equity_rt=CONST,
                            cache_dir=str(tmp_path))
    assert d.case == "FLOOR_OR_CONSTANT"
    assert d.round_trip == pytest.approx(max(d.floor, CONST))
    assert "UNMEASURED" in d.basis


def test_a_cheap_stock_whose_commission_exceeds_the_constant_is_charged_its_floor(tmp_path):
    """At USD 1.50 a share, 3,333 shares x USD 0.0035 is 23 bps a side - the
    11.02 bps constant was below the commission alone."""
    _write_15m(tmp_path / "PNY_US_15m.csv", _bounce(4, 0.0, 0.004, 3000, 1.5))
    d = cl.derive_us_equity("PNY.US", as_of=AS_OF, equity_rt=CONST,
                            cache_dir=str(tmp_path))
    assert d.floor > CONST and d.round_trip >= d.floor


def test_the_window_reads_nothing_on_or_after_the_cells_day(tmp_path):
    early = _bounce(5, 0.0, 0.004, 1500, 80.0)
    late = _bounce(6, 400.0, 0.0005, 1500, 80.0)          # a wide spread, AFTER as_of
    _write_15m(tmp_path / "CAU_US_15m.csv", early + late)
    cut = dt.datetime(2026, 1, 5, 14, 30) + dt.timedelta(minutes=15 * 1500)
    d = cl.derive_us_equity("CAU.US", as_of=cut.date(), equity_rt=CONST,
                            cache_dir=str(tmp_path))
    assert d.case == "FLOOR_OR_CONSTANT", "a spread from after the cell's day leaked in"


def test_a_routed_metal_is_priced_as_the_etf_the_account_holds(tmp_path):
    _write_15m(tmp_path / "GLD_US_15m.csv", _bounce(7, 0.0, 0.002, 3000, 376.0))
    d = cl.derive_us_equity("XAUUSD.FOREX", as_of=AS_OF, equity_rt=CONST,
                            trade_via="GLD.US / SGLN.L / PHYS.US",
                            share_price_usd=2600.0, cache_dir=str(tmp_path))
    assert d.held == "GLD.US"
    assert d.share_price == pytest.approx(_bounce(7, 0.0, 0.002, 3000, 376.0)[-1])


def test_a_non_us_equity_is_not_derived_and_keeps_the_declared_constant():
    assert cl.derive_us_equity("005930.KO", as_of=AS_OF, equity_rt=CONST) is None
    k = cl.kind_interim("equity", symbol="005930.KO", as_of=AS_OF,
                        crypto_rt=0.016, equity_rt=CONST, derive_us=True)
    assert k.round_trip == CONST and "NON-US" in k.basis


def test_kind_interim_derives_a_us_equity_instead_of_the_constant(tmp_path, monkeypatch):
    monkeypatch.setattr(cl, "CACHE_DIR", str(tmp_path))
    _write_15m(tmp_path / "THN_US_15m.csv", _bounce(2, 60.0, 0.001, 3000, 30.0))
    k = cl.kind_interim("equity", symbol="THN.US", as_of=AS_OF, crypto_rt=0.016,
                        equity_rt=CONST, derive_us=True)
    assert k.round_trip > CONST and "DERIVED interim" in k.basis
    # the default contract is unchanged: no opt-in, the declared constant
    assert cl.kind_interim("equity", symbol="THN.US", as_of=AS_OF, crypto_rt=0.016,
                           equity_rt=CONST).round_trip == CONST


def test_the_creation_loop_opts_in_to_the_derivation():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert src.count("derive_us=True") >= 2

# ── CL-223 ───────────────────────────────────────────────────────────────────

def _book(depth=1.0):
    return {"asks": [(100.0 + 0.01 * i, depth) for i in range(30)],
            "bids": [(99.99 - 0.01 * i, depth) for i in range(30)],
            "ts_venue": 1000.0}


def _sweep(levels_hidden, qty, side="b", ord_type="m", ts=1000.5, tid0=1):
    fills, left, tid = [], qty, tid0
    px0 = 100.0 if side == "b" else 99.99
    step = 0.01 if side == "b" else -0.01
    i = 0
    while left > 1e-12:
        take = min(1.0 * levels_hidden, left)
        fills.append(ke.Fill(round(px0 + step * i, 2), take, ts, side, ord_type, tid))
        left -= take
        tid += 1
        i += 1
    return fills


def test_a_sweep_with_no_hidden_size_reads_kappa_one():
    run = ke.group_runs(_sweep(1.0, 5.0))[0]
    rec = ke.kappa_for_run(run, _book())
    assert rec["informative"] and rec["kappa"] == pytest.approx(1.0, abs=1e-9)
    assert rec["hidden_evidence"] is False


def test_hidden_size_lowers_kappa_and_is_flagged():
    run = ke.group_runs(_sweep(2.0, 5.0))[0]                 # twice the displayed size per level
    rec = ke.kappa_for_run(run, _book())
    assert rec["informative"] and rec["kappa"] < 0.6 and rec["hidden_evidence"]


def test_a_sell_sweep_walks_the_bids():
    run = ke.group_runs(_sweep(1.0, 4.0, side="s"))[0]
    rec = ke.kappa_for_run(run, _book())
    assert rec["kappa"] == pytest.approx(1.0, abs=1e-9)


def test_runs_split_on_a_gap_in_ids_a_side_or_a_timestamp():
    f = _sweep(1.0, 3.0)
    f2 = _sweep(1.0, 2.0, tid0=10)                           # id gap
    f3 = _sweep(1.0, 2.0, side="s", tid0=20)
    assert len(ke.group_runs(f + f2 + f3)) == 3


def test_a_stale_snapshot_or_a_fit_at_the_touch_is_not_informative():
    run = ke.group_runs(_sweep(1.0, 5.0, ts=1100.0))[0]
    assert not ke.kappa_for_run(run, _book())["informative"]      # 100 s old
    small = ke.group_runs(_sweep(1.0, 0.5))[0]
    rec = ke.kappa_for_run(small, _book())
    assert not rec["informative"] and "touch" in rec["reason"]


def test_no_lower_bound_is_reported_below_the_minimum_sample():
    rows = [{"pair": "X", "informative": True, "kappa": 0.5, "ord_type": "m",
             "snapshot_age_s": 1.0, "notional_usd": 100.0}] * (ke.MIN_INFORMATIVE - 1)
    s = ke.summarise(rows, seed=1)
    assert s["X"]["kappa_lower95"] is None and "bound_reason" in s["X"]
    rows = rows + rows
    s = ke.summarise(rows, seed=1)
    assert s["X"]["kappa_lower95"] == pytest.approx(0.5)


def test_the_summary_is_deterministic_on_its_seed():
    rng = random.Random(3)
    rows = [{"pair": "X", "informative": True, "kappa": rng.random(), "ord_type": "l",
             "snapshot_age_s": 1.0, "notional_usd": 100.0} for _ in range(50)]
    assert ke.summarise(rows, seed=9) == ke.summarise(rows, seed=9)


def test_parse_tape_refuses_a_short_row():
    with pytest.raises(ke.KappaMisuse):
        ke.parse_tape([["1", "2", "3"]])
