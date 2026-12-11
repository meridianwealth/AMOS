"""F57 / CL-1343, CL-1250, CL-1361 — the series the account HOLDS, read by T2
and the capital framework, and the series T1 STEPS on, kept current and watched.

THE GAP (R3, research/R-CL1343-held-series.md): every reader that priced,
sized or timed BH-ISUS-001 built a cache stem from the registry name, so ISUS
read `ISUS_daily.csv`, a file no writer has ever made, and T2 held the leg at
T1 on a missing file; the tester's refresh and the watcher keyed the leg on
the research symbol (SPY.US), so T1's own file (ISUS.LSE) froze at its first
fetch and read as healthy.

WHAT THE MECHANISM DOES THAT THE CHECK DOES NOT REQUIRE: one accessor
(`t0_parity.held_series`) carries the unit too, so the share price and ADV
are in the account's unit (an LSE close is pence) and the decision bar is
timed on the held series' own clock (16:30Z LSE, not midnight); the cost dial
keeps the registry key.

Each RED plant fails on the code before the build; each GREEN twin passes on
both, so the twin proves the plant's path is healthy for an undeclared leg.
"""
from __future__ import annotations

import json
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))


def _daily(dirpath, symbol, rows):
    safe = symbol.replace("/", "-").replace(".", "_")
    p = os.path.join(str(dirpath), f"{safe}_daily.csv")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("date,value\n")
        for d, v in rows:
            fh.write(f"{d},{v}\n")


def _ohlcv(dirpath, symbol, rows):
    safe = symbol.replace("/", "-").replace(".", "_")
    p = os.path.join(str(dirpath), f"{safe}_ohlcv.csv")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("date,open,high,low,close,adjusted_close,volume\n")
        for d, c, v in rows:
            fh.write(f"{d},{c},{c},{c},{c},{c},{v}\n")


# ------------------------------------------------------------- the accessor

def test_plant_held_series_resolves_isus_to_its_trade_route_in_pence():
    from adaptive_apex.testing.t0_parity import held_series, trade_route
    sym, to_account = held_series("ISUS")
    assert sym == trade_route("ISUS")["symbol"] == "ISUS.LSE"
    assert to_account == pytest.approx(0.01)


def test_held_series_leaves_an_undeclared_leg_alone():
    from adaptive_apex.testing.t0_parity import held_series
    assert held_series("AMD.US") == ("AMD.US", 1.0)
    assert held_series("BTC-USD") == ("BTC-USD", 1.0)


# ---------------------------------------- the capital framework (CL-1361)

def test_plant_capital_framework_reads_isus_on_the_held_route():
    from adaptive_apex.testing import capital_framework as CF
    assert CF._cache_path("ISUS").name == "ISUS_LSE_daily.csv"
    assert CF.clock_symbol("ISUS") == "ISUS.LSE"


def test_twin_capital_framework_keeps_every_undeclared_stem():
    from adaptive_apex.testing import capital_framework as CF
    assert CF._cache_path("AMD.US").name == "AMD_US_daily.csv"
    assert CF._cache_path("BTC-USD").name == "BTC-USD_CC_daily.csv"
    assert CF._cache_path("CHFZAR.FOREX").name == "CHFZAR_FOREX_daily.csv"


def _walk(n, start="2025-01-01", base=7000.0):
    import datetime as dt
    d0 = dt.date.fromisoformat(start)
    out, px, i, k = [], base, 0, 0
    while len(out) < n:
        d = d0 + dt.timedelta(days=i)
        i += 1
        if d.weekday() >= 5:
            continue
        k += 1
        px *= 1.0 + (0.01 if k % 3 == 0 else -0.004)
        out.append((d.isoformat(), round(px, 4)))
    return out


def test_plant_instrument_risk_measures_isus_where_its_route_is_cached(tmp_path, monkeypatch):
    from adaptive_apex.testing import capital_framework as CF
    monkeypatch.setattr(CF, "CACHE", tmp_path)
    rows = _walk(120)
    _daily(tmp_path, "ISUS.LSE", rows)
    r = CF.instrument_risk(["ISUS"], rows[-1][0])
    assert "ISUS" not in r["absent"]
    assert r["vol_annual"]["ISUS"] > 0


def test_twin_instrument_risk_measures_an_undeclared_leg(tmp_path, monkeypatch):
    from adaptive_apex.testing import capital_framework as CF
    monkeypatch.setattr(CF, "CACHE", tmp_path)
    rows = _walk(120, base=400.0)
    _daily(tmp_path, "AMD.US", rows)
    r = CF.instrument_risk(["AMD.US"], rows[-1][0])
    assert "AMD.US" not in r["absent"] and r["vol_annual"]["AMD.US"] > 0


# ------------------------------------------------------- T2's readers (CL-1343)

@pytest.fixture
def t2(tmp_path, monkeypatch):
    import t2_live_run as T2
    monkeypatch.setattr(T2, "REPO", tmp_path)
    cache = tmp_path / "data" / "cache"
    cache.mkdir(parents=True)
    _daily(cache, "ISUS.LSE", [("2026-12-04", 7581.0), ("2026-12-07", 7369.0)])
    _daily(cache, "AMD.US", [("2026-12-04", 410.0), ("2026-12-08", 418.96)])
    _ohlcv(cache, "ISUS.LSE", [("2026-12-04", 7500.0, 1000.0), ("2026-12-07", 7400.0, 1200.0),
                               ("2026-12-08", 7300.0, 1100.0)])
    _ohlcv(cache, "AMD.US", [("2026-12-04", 400.0, 10.0), ("2026-12-07", 410.0, 20.0),
                             ("2026-12-08", 420.0, 30.0)])
    return T2


def _epoch(s):
    import datetime as dt
    return dt.datetime.fromisoformat(s).timestamp()


def test_plant_t2_decision_bar_reads_the_held_route_on_its_own_close(t2):
    day, px, close = t2._decision_bar("ISUS", "2026-12-09", at_epoch=_epoch("2026-12-09T18:00:00+00:00"))
    assert (day, px) == ("2026-12-07", 7369.0)        # pence: the unit the venue fills in
    # the held series' own ruled close, not midnight. F43 / CL-1115 (2026-12-11) moved the LSE
    # daily close from 16:30 (end of continuous trading) to the closing auction's bound; read it
    # from the calendar rather than restating the literal.
    import datetime as dt
    from adaptive_apex.runtime.session_calendar import build_default_session_calendar
    own = build_default_session_calendar().for_venue("lse").bar_close_utc(dt.date(2026, 12, 7))
    assert close == own.timestamp()
    assert own.date() == dt.date(2026, 12, 7) and own.hour >= 16   # the day's close, not midnight


def test_twin_t2_decision_bar_of_an_undeclared_leg_is_unchanged(t2):
    day, px, _ = t2._decision_bar("AMD.US", "2026-12-09", at_epoch=_epoch("2026-12-09T18:00:00+00:00"))
    assert (day, px) == ("2026-12-08", 418.96)


def test_plant_t2_share_price_is_the_held_route_in_the_account_unit(t2):
    assert t2._price_of("ISUS", "2026-12-09") == pytest.approx(73.69)


def test_twin_t2_share_price_of_an_undeclared_leg_is_unchanged(t2):
    assert t2._price_of("AMD.US", "2026-12-09") == pytest.approx(418.96)


def test_plant_t2_adv_is_the_held_route_in_the_account_unit(t2):
    # median of 7500x1000, 7400x1200, 7300x1100 pence = 8,030,000 pence = GBP 80,300
    assert t2._median_dollar_volume("ISUS") == pytest.approx(80300.0)


def test_t2_adv_of_an_undeclared_leg_keeps_its_unit(t2):
    assert t2._median_dollar_volume("AMD.US") == pytest.approx(8200.0)


# --------------------------------------- the refresh and the watch (CL-1250)

def test_plant_bar_refresh_targets_the_series_t1_scores_on():
    from adaptive_apex.testing import bar_refresh as br
    from adaptive_apex.testing.t0_parity import scoring_spec
    scored, tag = scoring_spec("ISUS")
    ts = br.targets([{"strategy_id": "BH-ISUS-001", "instrument": "ISUS", "interval": "1d"}])
    by = {(t.symbol, t.interval): t.spec_dict() for t in ts}
    assert by[(tag, "1d")] == {k: str(v) for k, v in dict(scored, source="eodhd").items()}
    assert ("SPY.US", "1d") in by                     # the research object stays current too


def test_twin_bar_refresh_targets_an_undeclared_leg_once():
    from adaptive_apex.testing import bar_refresh as br
    ts = br.targets([{"strategy_id": "A", "instrument": "AMD.US", "interval": "1d"}])
    assert [(t.symbol, t.interval) for t in ts] == [("AMD.US", "1d")]


def _registry(root, instruments):
    p = os.path.join(str(root), "data", "tester", "registry.jsonl")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for i, inst in enumerate(instruments):
            fh.write(json.dumps({"strategy_id": f"S{i}", "instrument": inst}) + "\n")


def test_plant_watcher_sees_the_scored_route_stall_while_spy_is_fresh(tmp_path):
    from adaptive_apex.health.watcher import data_freshness
    _registry(tmp_path, ["ISUS"])
    cache = tmp_path / "data" / "cache"
    _daily(cache, "SPY.US", [("2026-12-09", 724.75)])
    _daily(cache, "ISUS.LSE", [("2026-12-01", 7369.0)])
    row = data_freshness(str(tmp_path), "2026-12-10")[0]
    assert row["series_symbol"] == "ISUS.LSE"
    assert row["breach"] is True


def test_twin_watcher_reads_an_undeclared_leg_on_itself(tmp_path):
    from adaptive_apex.health.watcher import data_freshness
    _registry(tmp_path, ["AMD.US"])
    _daily(tmp_path / "data" / "cache", "AMD.US", [("2026-12-09", 418.96)])
    row = data_freshness(str(tmp_path), "2026-12-10")[0]
    assert row["series_symbol"] == "AMD.US" and row["breach"] is False
