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


def test_the_liquid_tick_case_is_retired_a_liquid_name_without_a_quote_takes_the_thin_rule(tmp_path):
    """RETIRES `test_a_liquid_name_by_volume_is_charged_commission_plus_one_tick`
    (2026-10-17, CL-284, ruled in ledger addendum 765, option a-prime). That
    test pinned the LIQUID_TICK case: a name with known ADV >= 1M charged
    commission plus ONE TICK, the registry's own rule for AMD and CHRW. The
    registry refuted that rule on 2026-10-16 from the account's own delayed
    regular-hours quotes (AMD 3.65-9.61 bps against a 0.18 bps tick) and a
    floor published as the point is the permissive direction for every liquid
    cell the hunt judges. The case is removed, deliberately: a liquid name
    with a quote record is charged the registry's quote statistic (the next
    test); one WITHOUT a quote takes the thin rule REGARDLESS of its volume
    (this test); and nothing reads LIQUID_TICK any more."""
    _write_ohlcv(tmp_path / "LIQ_US_ohlcv.csv", 5_000_000)
    # an identified bounce on a liquid name: THIN_ROLL, volume notwithstanding
    _write_15m(tmp_path / "LIQ_US_15m.csv", _bounce(2, 60.0, 0.001, 3000, 30.0))
    d = cl.derive_us_equity("LIQ.US", as_of=AS_OF, equity_rt=CONST,
                            cache_dir=str(tmp_path), quote_ledger=os.devnull)
    assert d.case == "THIN_ROLL" and d.adv_shares >= cl.LIQUID_ADV_SHARES
    assert d.round_trip > d.floor and "regardless of volume" in d.basis
    # no identified bounce on a liquid name: the fallback, never the tick
    _write_15m(tmp_path / "LIQ_US_15m.csv", _bounce(1, 0.0, 0.002, 3000, 200.0))
    d = cl.derive_us_equity("LIQ.US", as_of=AS_OF, equity_rt=CONST,
                            cache_dir=str(tmp_path), quote_ledger=os.devnull)
    assert d.case == "FLOOR_OR_CONSTANT" and d.round_trip == pytest.approx(max(d.floor, CONST))
    assert "LIQUID_TICK" not in d.case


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


# ── CL-284 (ruled, addendum 765): the quote case ─────────────────────────────

import json as _json

FIXTURE = REPO / "tests" / "fixtures" / "ibkr_quote_spreads_us_2026-09-30.jsonl"


def _quote_ledger(path, symbol, run_on, *, source="AMD.US", spread_bps=None,
                  keep_series=None):
    """The committed 2026-09-30 record's rows for `source`, re-labelled as a
    planted name on a planted day; `spread_bps` overwrites every two-sided
    sample's width (the stamps, grades and sidedness are the record's own)."""
    rows = [_json.loads(l) for l in FIXTURE.read_text(encoding="utf-8").splitlines() if l.strip()]
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            if r.get("symbol") != source:
                continue
            r2 = dict(r, symbol=symbol, run_on=run_on)
            series = [dict(x) for x in r2.get("series", [])]
            if spread_bps is not None:
                for x in series:
                    if x.get("two_sided") and x.get("spread_bps") is not None:
                        x["spread_bps"] = spread_bps
            if keep_series is not None:
                series = series[:keep_series]
            r2["series"] = series
            fh.write(_json.dumps(r2) + "\n")
    return str(path)


def test_a_name_with_a_quote_record_is_charged_the_registry_statistic_with_the_tick_floor(tmp_path):
    """Rule (i) of addendum 765: commission + the registry's quote statistic
    (p90, R-F81-2's method) with the live tick floor beneath it. The planted
    record is AMD's own 2026-09-30 rows, so the statistic must come back as
    the registry's v2 figure, 9.14 bps on n = 17, and the round trip must be
    the registry's own builder at that point."""
    from adaptive_apex.execution.cost_registry import US_EQUITY_QUOTE_STATISTIC
    _write_15m(tmp_path / "QTD_US_15m.csv", _bounce(1, 0.0, 0.002, 3000, 200.0))
    _write_ohlcv(tmp_path / "QTD_US_ohlcv.csv", 5_000_000)
    led = _quote_ledger(tmp_path / "quotes.jsonl", "QTD.US", "2026-08-28")
    d = cl.derive_us_equity("QTD.US", as_of=AS_OF, equity_rt=CONST,
                            cache_dir=str(tmp_path), quote_ledger=led)
    assert d.case == f"QUOTE_{US_EQUITY_QUOTE_STATISTIC.upper()}" == "QUOTE_P90"
    assert d.spread_bps == pytest.approx(9.14) and d.quote_n == 17
    want = cl._us_tiered_round_trip_bps("QTD.US", AS_OF, cl.CREATION_NOTIONAL_USD,
                                        d.share_price, 9.14, cl.us_tick_usd(d.share_price))
    assert d.round_trip * 1e4 == pytest.approx(want) and d.round_trip >= d.floor
    assert "R-F81-2" in d.basis and "R-F81-1" in d.basis and "pooled over" in d.basis


def test_the_live_tick_floor_binds_under_a_quote_narrower_than_one_tick(tmp_path):
    """R-F81-1 beneath the quote: at USD 10 a share one tick is 10 bps, so a
    record whose quotes read 0.5 bps is charged the tick — by the registry's
    own `spread_floor_tick_usd`, not by a second max() here."""
    _write_15m(tmp_path / "CHP_US_15m.csv", _bounce(1, 0.0, 0.002, 3000, 10.0))
    led = _quote_ledger(tmp_path / "quotes.jsonl", "CHP.US", "2026-08-28", spread_bps=0.5)
    d = cl.derive_us_equity("CHP.US", as_of=AS_OF, equity_rt=CONST,
                            cache_dir=str(tmp_path), quote_ledger=led)
    assert d.case == "QUOTE_P90" and d.spread_bps == pytest.approx(0.5)
    tick_bps = cl.us_tick_usd(d.share_price) / d.share_price * 1e4
    at_tick = cl._us_tiered_round_trip_bps("CHP.US", AS_OF, cl.CREATION_NOTIONAL_USD,
                                           d.share_price, tick_bps)
    assert d.round_trip * 1e4 == pytest.approx(at_tick) and tick_bps > 0.5


def test_a_quote_run_dated_on_or_after_the_cells_day_is_not_read(tmp_path):
    """Causal, the derivation's own window form `[as_of - 365 d, as_of)`."""
    _write_15m(tmp_path / "FUT_US_15m.csv", _bounce(1, 0.0, 0.002, 3000, 200.0))
    led = _quote_ledger(tmp_path / "quotes.jsonl", "FUT.US", AS_OF.isoformat())
    d = cl.derive_us_equity("FUT.US", as_of=AS_OF, equity_rt=CONST,
                            cache_dir=str(tmp_path), quote_ledger=led)
    assert d.case == "FLOOR_OR_CONSTANT" and d.quote_n is None
    assert cl.quote_record("FUT.US", AS_OF, led) is None
    led2 = _quote_ledger(tmp_path / "quotes2.jsonl", "FUT.US",
                         (AS_OF - dt.timedelta(days=1)).isoformat())
    assert cl.quote_record("FUT.US", AS_OF, led2).n == 17


def test_fewer_than_the_minimum_counted_samples_reads_no_record(tmp_path):
    """MIN_QUOTE_SAMPLES is the smallest sample the registry registered on
    (CHRW v2, n = 5); below it the record is ABSENT and the thin rule applies
    - never a statistic of four points."""
    _write_15m(tmp_path / "FEW_US_15m.csv", _bounce(2, 60.0, 0.001, 3000, 30.0))
    led = _quote_ledger(tmp_path / "quotes.jsonl", "FEW.US", "2026-08-28",
                        source="CHRW.US", keep_series=4)
    assert cl.MIN_QUOTE_SAMPLES == 5
    assert cl.quote_record("FEW.US", AS_OF, led) is None
    d = cl.derive_us_equity("FEW.US", as_of=AS_OF, equity_rt=CONST,
                            cache_dir=str(tmp_path), quote_ledger=led)
    assert d.case == "THIN_ROLL"
    full = _quote_ledger(tmp_path / "quotes5.jsonl", "FEW.US", "2026-08-28", source="CHRW.US")
    assert cl.quote_record("FEW.US", AS_OF, full).n == 5


def test_delayed_and_realtime_grades_pool_by_the_conservative_order_statistic(tmp_path):
    """No realtime US sample lands on this account today (CL-286); the
    branch is exercised here so the day it does, the pooled p90 can only
    rise, never fall, against either grade alone."""
    led = _quote_ledger(tmp_path / "quotes.jsonl", "MIX.US", "2026-08-28")
    rows = [_json.loads(l) for l in open(led, encoding="utf-8") if l.strip()]
    wide = []
    for r in rows:
        # a REALTIME stamp is not shifted, so the 13:31 UTC pre-open run would
        # read 09:31 ET and count; the planted realtime copy keeps only the
        # samples of the three regular-hours windows (14:26-15:14 UTC)
        r2 = dict(r, series=[dict(x, md_grade="R", spread_bps=(x["spread_bps"] * 3 if x.get("spread_bps") else None))
                             for x in r["series"] if str(x.get("stamp", ""))[11:13] >= "14"])
        wide.append(r2)
    with open(led, "a", encoding="utf-8") as fh:
        for r in wide:
            fh.write(_json.dumps(r) + "\n")
    q = cl.quote_record("MIX.US", AS_OF, led)
    assert q.grade == "mixed" and q.n == 34
    # the reader rounds each statistic to 2 dp AFTER folding (9.1366 x 3 = 27.41)
    assert q.p90_bps == pytest.approx(9.14 * 3, abs=0.02) and q.min_bps == pytest.approx(3.65)
    assert "conservative order statistic" in q.basis


def test_the_f10_gate_runs_the_two_cl284_plants_and_records_the_before_after():
    src = (REPO / "scripts" / "mc_f10_cost_knowledge_and_bounds.py").read_text(encoding="utf-8")
    for needle in ('"quote-ignored"', '"future-quote"', "I10_liquid_tick_retired",
                   "liquid_before_after", "REGISTERED_US_V2"):
        assert needle in src, needle
    live = [l for l in src.splitlines() if '"LIQUID_TICK"' in l and not l.lstrip().startswith("#")]
    # the case LITERAL survives only in the invariant that asserts its ABSENCE
    assert live and all('d.case == "LIQUID_TICK"' in l for l in live), live
    assert 'REGISTERED_US = (("AMD.US", "FLOOR_OR_CONSTANT", None)' in src


# ── CL-306: one owner for the clean kappa subset; no vacuous pass ────────────

def _krow(touch, age, kappa=0.5, informative=True):
    return {"informative": informative, "kappa": kappa,
            "first_fill_vs_touch_bps": touch, "snapshot_age_s": age, "pair": "X"}


def test_the_clean_subset_keeps_an_exact_touch_row_and_drops_an_absent_field():
    """CL-306's defect in one line: `r.get(k) or 9` read 0.0 as 9 bps. The
    owner keeps 0.0 (the cleanest run there is), drops None (unknowable),
    and refuses a row a hair outside either bound."""
    rows = [_krow(0.0, 0.1), _krow(-0.0, 1.999), _krow(0.049, 0.5), _krow(0.05, 0.5),
            _krow(0.0, 2.0), _krow(None, 0.5), _krow(0.0, None), _krow(0.0, 0.5, informative=False),
            _krow(0.0, 0.5, kappa=None), _krow(-0.03, 0.0)]
    kept = ke.clean_subset(rows)
    assert len(kept) == 4 and all(abs(r["first_fill_vs_touch_bps"]) < 0.05 for r in kept)
    assert ke.CLEAN_TOUCH_TOL_BPS == 0.05 and ke.CLEAN_MAX_AGE_S == 2.0
    # the bug, replanted on the same rows, loses the exact-touch rows
    buggy = [r for r in rows if r.get("informative")
             and abs(float(r.get("first_fill_vs_touch_bps") or 9)) < 0.05
             and float(r.get("snapshot_age_s") or 99) < 2.0]
    assert len(buggy) < len(kept)


def _gate():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "mc_f10_gate", REPO / "scripts" / "mc_f10_cost_knowledge_and_bounds.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


#: CL-433's three ruled pairs with a bound each (synthetic; addendum 965).
_PAIRS = {"BTC-USD": {"n": 290, "median": 1.09, "lower95": 1.01},
          "ETH-USD": {"n": 272, "median": 0.78, "lower95": 0.66},
          "SOL-USD": {"n": 147, "median": 0.32, "lower95": 0.0}}


def test_i9_fails_rather_than_passes_when_the_clean_subset_cannot_bound():
    g = _gate()
    unbounded = {"store_rows": 100, "hidden_evidence_runs": 3, "pooled": {"informative": 90},
                 "clean": {"informative": 4, "kappa_median": 0.2, "kappa_lower95": None}}
    ok, why = g.inv_kappa_decision(unbounded)
    assert ok is False and "UNMEASURED" in why and "vacuous" not in why
    # RE-POINTED 2026-10-28 with the gate's I9 (R-F118-2's route, addendum
    # 936) to ledger addendum 965 and its dated note of 2026-10-28: the walk
    # is decided PER INSTRUMENT, so I9 needs every ruled pair's own bound and
    # the code's charge of each; the old "the touch STANDS below 0.5" and its
    # P2-at-0.6 failure were the pooled reading that ruling retired.
    bounded = dict(unbounded, clean={"informative": 110, "kappa_median": 0.74, "kappa_lower95": 0.35},
                   pairs=_PAIRS)
    ok, why = g.inv_kappa_decision(bounded)
    assert ok is True and "per pair (addendum 965)" in why and "charged P3 (ruled P3)" in why
    one_unbounded = dict(bounded, pairs=dict(_PAIRS, **{"SOL-USD": {"n": 4, "median": 0.3, "lower95": None}}))
    ok, why = g.inv_kappa_decision(one_unbounded)
    assert ok is False and "NO BOUND for ['SOL-USD']" in why


def test_the_gate_reads_the_estimators_clean_subset_and_plants_the_bug():
    src = (REPO / "scripts" / "mc_f10_cost_knowledge_and_bounds.py").read_text(encoding="utf-8")
    assert "ke.clean_subset(rows)" in src and '"clean-emptied"' in src
    live = [l for l in src.splitlines()
            if 'r.get("first_fill_vs_touch_bps") or 9' in l and not l.lstrip().startswith("#")]
    # the falsy restatement, in its CODE form, survives only inside the plant
    assert len(live) == 1
    assert src.index('if name == "clean-emptied"') < src.index('float(r.get("first_fill_vs_touch_bps") or 9)')


# ── CL-311: the kappa collector is a standing loop ───────────────────────────

def test_the_kappa_collector_is_a_registered_standing_loop_in_the_ghost_pattern():
    """Registration IS the alarm (CL-123): `LOOPS` is the one table the
    daemon liveness alert iterates. The loop must carry the standing flag,
    write its store under data/, and its script must be in the ghost
    pattern so a stale copy is cleared by the next ensure."""
    import re
    import scripts.daemon_manager as dm
    from adaptive_apex.runtime.process_identity import STANDING_FLAG
    argv, log = dm.LOOPS["kappa_collector"]
    assert argv[0] == "scripts/measure_kraken_kappa.py" and STANDING_FLAG in argv
    assert "--interval-seconds" in argv and int(argv[argv.index("--interval-seconds") + 1]) == 86400
    assert "--pairs" in argv and "BTC-USD=XXBTZUSD" in argv
    assert log.startswith("data/")
    src = open(dm.__file__, encoding="utf-8").read()
    m = re.search(r"-match \"\s*\n?\s*\"'([^']+)' \}", src)
    assert m and "measure_kraken_kappa\\\\.py" in m.group(1)


def test_the_collector_reads_the_run_day_once_per_cycle_at_the_boundary(monkeypatch, capsys):
    """Under --continuous the run day comes from the clock at the I/O
    boundary, once per cycle, and a failed cycle is logged, not raised."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "measure_kraken_kappa", REPO / "scripts" / "measure_kraken_kappa.py")
    mk = importlib.util.module_from_spec(spec); spec.loader.exec_module(mk)
    seen = []
    def fake_collect(**kw):
        seen.append(kw["run_on"])
        if len(seen) == 2:
            raise RuntimeError("venue down")
        return {"__pooled__": {"runs": 1, "informative": 0, "kappa_median": None,
                               "kappa_lower95": None, "limit_censored_share": None}}
    monkeypatch.setattr(mk, "collect", fake_collect)
    monkeypatch.setattr(mk, "today_utc", lambda: "2026-10-17")
    monkeypatch.setattr(mk.time, "sleep", lambda s: None)
    rc = mk.main(["--continuous", "--interval-seconds", "1", "--max-cycles", "3",
                  "--pairs", "BTC-USD=XXBTZUSD", "--out", os.devnull])
    assert rc == 0 and seen == ["2026-10-17"] * 3
    assert "cycle on 2026-10-17 failed" in capsys.readouterr().out
    # a one-off still needs its date: no clock is read for it
    with pytest.raises(SystemExit):
        mk.main(["--pairs", "BTC-USD=XXBTZUSD"])


def test_newest_run_on_dates_the_pooled_figure():
    rows = [{"run_on": "2026-10-15"}, {"run_on": "2026-10-16"}, {"run_on": None}]
    assert ke.newest_run_on(rows) == "2026-10-16" and ke.newest_run_on([]) is None
    g = _gate()
    live = {"store_rows": 1, "hidden_evidence_runs": 0, "pooled": {"informative": 1},
            "newest_run_on": "2026-10-16", "pairs": _PAIRS,
            "clean": {"informative": 110, "kappa_median": 0.74, "kappa_lower95": 0.35}}
    ok, why = g.inv_kappa_decision(live)
    assert ok and "AS OF run day 2026-10-16" in why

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
