"""F81 / CL-281 (2026-10-16): the registry's liquid US-equity spread point.

Three things are pinned: (1) `CostSchedule.spread_floor_tick_usd` — a LIVE
one-tick floor priced at lookup, inert at its default; (2) the v2 CORRECTION
rows for AMD.US and CHRW.US — a quote-measured point restated over v1's range
for a lookup that KNOWS it, v1 untouched point-in-time; (3)
`spread_estimate.quote_rth_summary` — the session-only reader of the sampler's
record, which reproduces the registered figures from a COMMITTED fixture and
never from `data/health` (the 2026-09-23 time-bomb lesson, ruling R4).

Research note `research/R-F81-us-equity-spread-point.md`; gate
`scripts/mc_f81_us_equity_spread_point.py`.
"""
from __future__ import annotations

import dataclasses
import pathlib
from datetime import date

import pytest

from adaptive_apex.execution import cost_registry as cr
from adaptive_apex.execution import spread_estimate as se
from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial

REPO = pathlib.Path(__file__).resolve().parents[1]
FIXTURE = REPO / "tests" / "fixtures" / "ibkr_quote_spreads_us_2026-09-30.jsonl"
REG_DAY = cr.US_EQUITY_TIERED_RECORDED          # 2026-09-22
CORR_DAY = cr.US_EQUITY_QUOTE_RECORDED           # 2026-10-16
AMD_PX_THEN, AMD_PX_NOW = 615.52, 562.23


def _amd(reg, *, as_of, known_by=None, px, side="BUY", size=10_000.0):
    return reg.resolve(instrument_id="AMD.US", venue_id="ibkr", account_class="retail_spot",
                       side=side, size_usd=size, as_of_timestamp=as_of, known_by=known_by,
                       share_price_usd=px)


# ------------------------------------------------------------------ the floor

def test_the_floor_is_priced_at_the_lookup_price_and_moves_with_it():
    low = cr.us_equity_ibkr_tiered_v2("LOW.US", 1.0, 0.5, "test")
    assert low.spread_point_bps(5.0) == pytest.approx(20.0)      # one tick binds
    assert low.spread_point_bps(2.5) == pytest.approx(40.0)      # and doubles
    assert low.spread_point_bps(500.0) == pytest.approx(1.0)     # registered point wins
    half = low.price("BUY", 1_000.0, share_price_usd=5.0)["spread_cost"]
    assert half.bps == pytest.approx(10.0) and half.spread_bps == pytest.approx(0.25)


def test_the_default_is_inert_on_every_schedule_that_sets_no_floor():
    reg = cr.build_default_registry()
    seen = 0
    for s in reg.schedules + reg.corrections:
        if s.spread_floor_tick_usd:
            continue
        seen += 1
        px = 100.0 if s.needs_share_price else None
        a = s.price("BUY", 10_000.0, share_price_usd=px)
        b = dataclasses.replace(s, spread_floor_tick_usd=0.0).price("BUY", 10_000.0, share_price_usd=px)
        assert {k: (v.bps, v.spread_bps) for k, v in a.items()} == \
               {k: (v.bps, v.spread_bps) for k, v in b.items()}
    assert seen >= 20
    assert all(s.spread_point_bps() == s.spread_bps for s in reg.schedules if not s.spread_floor_tick_usd)


def test_a_floored_row_without_a_price_is_refused_never_zero():
    reg = cr.build_default_registry()
    with pytest.raises(cr.CostRegistryMisuse, match="share price"):
        _amd(reg, as_of=CORR_DAY, px=None)
    v2 = cr.us_equity_ibkr_tiered_v2("X.US", 5.0, 1.0, "test")
    with pytest.raises(cr.CostRegistryMisuse, match="one tick"):
        v2.spread_point_bps(None)
    assert v2.needs_share_price


def test_the_floor_is_the_rule_612_increment_and_is_a_schedule_field_not_a_global():
    """17 CFR 242.612(b)(2)(i): USD 0.01 at or above USD 1.00 where the
    time-weighted average quoted spread exceeds USD 0.015. The half-penny tier
    (deferred to November 2026, SEC 2025-130) is a per-instrument dated act."""
    assert cr.US_TICK_USD == 0.01
    reg = cr.build_default_registry()
    floored = [s for s in reg.schedules if s.spread_floor_tick_usd]
    # F12 (2026-10-16): SPY.US v1 carries the same live floor from its first
    # version — the registry's path as addendum 765 has it (no quote record:
    # the thin rule's bound, the tick floor beneath). Still a schedule field.
    # F128 / CL-504 (2026-11-04): MCK.US and PSO.US v1 likewise, the same path.
    # F128 / CL-694 (2026-11-16): the 22 US-listed rows of R-CL694-1 likewise.
    cl694_us = [f"{s}.US" for s in (('AAPL', 'ADI', 'AVGO', 'AZO', 'CAH', 'CAT', 'COR', 'COST', 'CTAS', 'DE', 'EXPD', 'FAST', 'GWW', 'LIN', 'LRCX', 'MSFT', 'ORLY', 'RSG', 'SCCO', 'TJX', 'TT', 'WM'))]
    assert sorted(s.instrument_id for s in floored) == sorted(
        ["AMD.US", "CHRW.US", "MCK.US", "PSO.US", "SPY.US"] + cl694_us)
    assert all(s.spread_floor_tick_usd == cr.US_TICK_USD for s in floored)
    assert {(s.instrument_id, s.version) for s in floored} == {
        ("AMD.US", "2"), ("CHRW.US", "2"), ("MCK.US", "1"), ("PSO.US", "1"),
        ("SPY.US", "1")} | {(i, "1") for i in cl694_us}


# ------------------------------------------------------------- the correction

def test_point_in_time_reads_v1_and_a_lookup_that_knows_the_correction_reads_v2():
    reg = cr.build_default_registry()
    then = _amd(reg, as_of=REG_DAY, known_by=REG_DAY, px=AMD_PX_THEN)
    assert reg.row_for(then).version == "1" and then.spread_cost.bps == pytest.approx(0.08)
    knows = _amd(reg, as_of=REG_DAY, known_by=CORR_DAY, px=AMD_PX_THEN)
    assert reg.row_for(knows).version == "1c"
    assert knows.spread_cost.bps == pytest.approx(9.14 / 2.0)
    today = _amd(reg, as_of=CORR_DAY, px=AMD_PX_NOW)
    assert reg.row_for(today).version == "2"
    assert today.spread_cost.bps == pytest.approx(9.14 / 2.0)
    # the day before the restatement, known then: v1 still answers
    eve = _amd(reg, as_of=date(2026, 10, 15), px=AMD_PX_NOW)
    assert reg.row_for(eve).version == "1" and eve.spread_cost.bps == pytest.approx(0.08)


def test_both_steps_are_classified_corrections_and_restated_on_the_day_the_registry_carried_them():
    steps = {(v.instrument_id, v.from_version, v.to_version): v for v in cr.VERSION_STEPS}
    for inst in ("AMD.US", "CHRW.US"):
        v = steps[(inst, "1", "2")]
        assert v.kind == cr.CORRECTION and v.restated_on == CORR_DAY
        assert "floor" in v.provenance.lower() or "tick" in v.provenance.lower()
    reg = cr.build_default_registry()
    # 18 -> 21 on 2026-10-16 (F12: SPY.US, EURUSD.FOREX, XAUUSD.FOREX v1, three
    # first versions); the corrections set is unchanged at six.
    # 21 -> 24 and 6 -> 9 on 2026-10-19 (F82 / CL-300 (2026-10-19, ledger addendum of this date)): the three fx crosses' v3,
    # each a CORRECTION restated over v2's range; the two US restatements below
    # are unchanged.
    # 24 -> 29 on 2026-11-04 (F128 / CL-504): five FIRST versions, so the
    # corrections set is unchanged at nine.
    # 29 -> 61 on 2026-11-16 (F128 / CL-694): 32 FIRST versions, no correction.
    assert len(reg.schedules) == 61 and len(reg.corrections) == 9
    restated = [s for s in reg.corrections if s.instrument_id in ("AMD.US", "CHRW.US")]
    assert len(restated) == 2
    for s in restated:
        assert s.effective_from == REG_DAY and s.effective_to == cr.US_EQUITY_QUOTE_EFFECTIVE
        assert s.recorded_at == CORR_DAY and s.spread_floor_tick_usd == cr.US_TICK_USD
        assert any("RESTATED PAST" in g for g in s.stated_gaps)


def test_v1_is_closed_where_v2_opens_and_the_v1_tuple_is_the_record_untouched():
    reg = cr.build_default_registry()
    v1 = {s.instrument_id: s for s in reg.schedules
          if s.schedule_id.startswith("USEQ_") and s.version == "1"}
    assert v1["AMD.US"].effective_to == cr.US_EQUITY_QUOTE_EFFECTIVE
    assert v1["CHRW.US"].effective_to == cr.US_EQUITY_QUOTE_EFFECTIVE
    assert v1["AIQUY.US"].effective_to is None and v1["ATEYY.US"].effective_to is None
    assert cr.US_EQUITY_TIERED_SPREADS[0][:2] == ("AMD.US", 0.16)
    assert cr.US_EQUITY_TIERED_SPREADS[1][:2] == ("CHRW.US", 0.65)
    assert v1["AMD.US"].spread_bps == 0.16 and v1["AMD.US"].spread_floor_tick_usd == 0.0


def test_the_v2_rows_say_what_they_are_not():
    reg = cr.build_default_registry()
    v2 = next(s for s in reg.schedules if s.instrument_id == "AMD.US" and s.version == "2")
    gaps = " ".join(v2.stated_gaps)
    for phrase in ("DELAYED", "ONE DAY", "0.624", "INTERIM, UNMEASURED by realtime"):
        assert phrase in gaps, phrase
    assert v2.unmeasured_uncertainty == ("slippage", "market_impact")
    assert v2.spread_spread_bps == pytest.approx(5.49)


def test_the_dial_today_reads_v2_and_the_fee_leg_is_unchanged():
    d = resolve_cost_dial(instrument="AMD.US", on=CORR_DAY, notional_usd=25.0,
                          share_price_usd=AMD_PX_NOW)
    assert isinstance(d, CostDial) and d.schedule_version == "2"
    # the spread leg both ways (9.14) plus the per-share rates the v1 row carried
    reg = cr.build_default_registry()
    v1 = next(s for s in reg.schedules if s.instrument_id == "AMD.US" and s.version == "1")
    fee = v1.per_share_rate_bps("BUY", AMD_PX_NOW) + v1.per_share_rate_bps("SELL_TO_CLOSE", AMD_PX_NOW)
    assert d.dial_bps == pytest.approx(9.14 + fee, abs=1e-6)
    assert d.dial_bps > 8.0


# ------------------------------------------------------------------ the reader

def test_the_reader_reproduces_the_registered_figures_from_the_committed_fixture():
    assert FIXTURE.exists()
    for inst, spread, band, basis in cr.US_EQUITY_QUOTE_SPREADS_V2:
        s = se.quote_rth_summary_from_jsonl(str(FIXTURE), symbol=inst, run_on="2026-09-30")
        assert s.grade == "delayed" and s.delay_minutes == 15
        assert s.statistic(cr.US_EQUITY_QUOTE_STATISTIC) == pytest.approx(spread, abs=0.005)
        assert s.band_bps == pytest.approx(band, abs=0.005)
        assert f"n={s.n}" in basis
    amd = se.quote_rth_summary_from_jsonl(str(FIXTURE), symbol="AMD.US", run_on="2026-09-30")
    assert (amd.n, amd.min_bps, amd.median_bps, amd.p75_bps, amd.p90_bps, amd.max_bps) == \
           (17, 3.65, 7.31, 8.95, 9.14, 9.61)
    assert amd.windows == ("10:20", "11:00", "11:10")


def test_the_pre_open_run_is_excluded_by_rule_not_by_eye():
    """13:31 UTC on 2026-09-30 is 09:31 ET; delayed 15 minutes it is 09:16 ET,
    pre-open, where CHRW's locked 146.67 / 152.72 read 404 bps."""
    chrw = se.quote_rth_summary_from_jsonl(str(FIXTURE), symbol="CHRW.US", run_on="2026-09-30")
    assert chrw.n == 5 and chrw.excluded_outside_session == 15
    assert chrw.max_bps < 20.0 and chrw.windows == ("10:20",)
    assert chrw.p90_bps == chrw.max_bps                       # p90 of five IS the maximum
    # a reader that keeps every session lets the 404 in
    allday = se.quote_rth_summary_from_jsonl(str(FIXTURE), symbol="CHRW.US", run_on="2026-09-30",
                                             session=((0, 0), (24, 0)))
    assert allday.n == 20 and allday.median_bps > 100.0


def test_no_sample_is_never_zero_and_one_sided_samples_are_counted_as_excluded():
    aiq = se.quote_rth_summary_from_jsonl(str(FIXTURE), symbol="AIQUY.US", run_on="2026-09-30")
    assert aiq.n == 0 and aiq.median_bps is None and aiq.band_bps is None
    atey = se.quote_rth_summary_from_jsonl(str(FIXTURE), symbol="ATEYY.US", run_on="2026-09-30")
    assert atey.n == 0 and atey.excluded_one_sided == 15
    with pytest.raises(se.QuoteRecordMisuse):
        aiq.statistic("mean")
    with pytest.raises(se.QuoteRecordMisuse):
        se.quote_rth_summary([], symbol="X", run_on="2026-09-30", grade="Z")


def test_a_realtime_sample_is_not_shifted_and_a_delayed_one_is():
    rows = [{"symbol": "T.US", "run_on": "2026-09-30", "series": [
        # 13:40 UTC = 09:40 ET: inside the session as realtime, 09:25 ET as delayed
        {"stamp": "2026-09-30 13:40:00", "md_grade": "R", "two_sided": True, "spread_bps": 2.0},
        {"stamp": "2026-09-30 13:40:00", "md_grade": "D", "two_sided": True, "spread_bps": 400.0},
    ]}]
    rt = se.quote_rth_summary(rows, symbol="T.US", run_on="2026-09-30", grade="R")
    dl = se.quote_rth_summary(rows, symbol="T.US", run_on="2026-09-30", grade="D")
    assert rt.n == 1 and rt.delay_minutes == 0 and rt.median_bps == 2.0
    assert dl.n == 0 and dl.excluded_outside_session == 1


def test_the_fixture_is_not_the_live_ledger():
    """The reader is pinned to a committed copy, never `data/health` (a live
    E-class store that leaves git and is refreshed by the sampler)."""
    import json
    rows = [json.loads(l) for l in FIXTURE.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert {r["run_on"] for r in rows} == {"2026-09-30"}
    assert all(r["symbol"].endswith(".US") for r in rows) and len(rows) == 9
    assert all(r["counted"] == 0 for r in rows), "no US sample was ever counted realtime"


# --------------------------------------------------------- the gate's record

def test_the_gate_declares_r24_and_its_criterion_is_the_one_on_the_record():
    import ast
    import hashlib
    import json
    src = (REPO / "scripts" / "mc_f81_us_equity_spread_point.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    lits = {n.targets[0].id: n.value for n in tree.body
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    r24 = ast.literal_eval(lits["R24"])
    assert set(r24) >= {"red", "green", "same_path", "seeds"} and len(r24["red"]) == 4
    assert r24["seeds"]["fixed"] == [20261016, 7, 11]
    crit = ast.literal_eval(lits["CRITERION"])
    rec = REPO / "artifacts" / "f81_us_equity_spread_point_2026-10-16" / "result.json"
    if rec.exists():
        d = json.loads(rec.read_text(encoding="utf-8"))
        assert d["criterion"] == crit
        assert d["mc"]["criterion_sha1"] == hashlib.sha1(crit.encode()).hexdigest()[:12]
        assert d["mc"]["choice"] == cr.US_EQUITY_QUOTE_STATISTIC == "p90"
        assert d["mc"]["breach"] is not None, "the fallback was taken; the record says so"
        assert all(v for v in d["plants"].values()) and len(d["plants"]) == 4
