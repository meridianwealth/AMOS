"""F85 / CL-711: the cost drift reader compared the quote sampler's MEDIAN with
every registered spread, but the registered US equity points are the p90 of the
sample (`cost_registry.US_EQUITY_QUOTE_STATISTIC`). A schedule now DECLARES its
spread statistic (`CostSchedule.spread_statistic`); the reader compares like
with like, refuses as NOT_COMPARABLE where the row lacks the declared
statistic, and labels an undeclared schedule's verdict rather than guessing.
Research: `research/R-F85-drift-statistic.md`."""
import dataclasses
import json

import pytest

from adaptive_apex.execution import cost_registry as cr
from adaptive_apex.execution import venue_fee_measure as vf

ON = "2026-11-13"

#: The registered AMD.US v2 basis, as one day's realtime sample would read it
#: (cost_registry.US_EQUITY_QUOTE_SPREADS_V2: median 7.31, p90 9.14).
US_ROW = {"run_on": ON, "venue": "ibkr", "instrument": "AMD.US",
          "source": "quote sample", "measured": True,
          "median_spread_bps": 7.31, "p90_spread_bps": 9.14,
          "two_sided": 17, "samples": 17}

#: CHFZAR's realtime sample (F10's bare-symbol row), against an undeclared point.
FX_ROW = {"run_on": ON, "venue": "ibkr", "instrument": "CHFZAR",
          "source": "quote sample", "measured": True,
          "median_spread_bps": 1.226, "two_sided": 12, "samples": 12}


def test_plant_red_a_p90_point_is_read_against_the_samples_p90_not_its_median():
    """RED on HEAD before CL-711: a day whose p90 IS the registered 9.14 but
    whose median is 6.00 (median/p90 0.66, below the 25% tolerance's 0.75)
    read DRIFT, and the prescribed act would have registered a median over a
    p90. The 2026-09-30 basis itself (median/p90 0.80) sits inside tolerance,
    which is why no false verdict has been seen."""
    row = dict(US_ROW, median_spread_bps=6.00)
    got = vf.drift_vs_registry([row], on=ON)[0]
    assert got["status"] == "EQUAL", got
    assert got["statistic"] == "p90"
    assert got["measured_bps"] == pytest.approx(9.14)
    assert "p90" in got["detail"]
    assert vf.drift_vs_registry([US_ROW], on=ON)[0]["status"] == "EQUAL"


def test_twin_green_an_undeclared_point_keeps_the_median_read_and_says_so():
    """Changed 2026-11-29 (F85 / CL-741, R-CL741-1 option (c') RULED, ledger
    note d374390f): an undeclared point is no longer read as the median alone.
    It is read against both the median and the p90 and the verdict says so;
    a row with the median only is NOT_COMPARABLE. The function keeps its name
    so the change is visible by identity (S2); `tests/test_cl741_both_
    statistics.py` holds the new behaviour's plants."""
    got = vf.drift_vs_registry([dict(FX_ROW, p90_spread_bps=1.425)], on=ON)[0]
    assert got["status"] == "EQUAL", got
    assert got["registry_instrument"] == "CHFZAR.FOREX"
    assert got["statistic"] == "UNDECLARED"
    assert "UNDECLARED" in got["detail"] and "median" in got["detail"]
    assert "p90" in got["detail"]
    assert vf.drift_vs_registry([FX_ROW], on=ON)[0]["status"] == "NOT_COMPARABLE"


def test_a_declared_statistic_the_row_does_not_carry_is_NOT_COMPARABLE():
    row = {k: v for k, v in US_ROW.items() if k != "p90_spread_bps"}
    got = vf.drift_vs_registry([row], on=ON)[0]
    assert got["status"] == "NOT_COMPARABLE", got
    assert "p90" in got["detail"]
    assert "NOT_COMPARABLE=1" in vf.one_line([got])


def test_plant_red_a_p90_that_moved_is_DRIFT_though_the_median_did_not():
    """RED on HEAD before CL-711, the MISSED direction: the median 7.31 is
    unchanged, so the median read said EQUAL while the charged statistic had
    more than doubled."""
    row = dict(US_ROW, p90_spread_bps=20.0)
    got = vf.drift_vs_registry([row], on=ON)[0]
    assert got["status"] == "DRIFT" and got["measured_bps"] == pytest.approx(20.0)


def test_the_us_quote_points_declare_the_statistic_their_constant_names():
    reg = cr.build_default_registry()
    us = {inst for inst, *_ in cr.US_EQUITY_QUOTE_SPREADS_V2}
    v2 = [s for s in reg.schedules if s.instrument_id in us and s.version == "2"]
    assert len(v2) == len(us)
    assert all(s.spread_statistic == cr.US_EQUITY_QUOTE_STATISTIC for s in v2)


def test_every_other_schedule_is_undeclared_rather_than_assumed():
    """Declaring "median" where a schedule's own basis does not say so would be
    a claim (CHFZAR's 1.309 is a mean of window means, Roll points are bounds)."""
    reg = cr.build_default_registry()
    us = {inst for inst, *_ in cr.US_EQUITY_QUOTE_SPREADS_V2}
    rest = [s for s in reg.schedules if not (s.instrument_id in us and s.version == "2")]
    assert rest and all(s.spread_statistic == "" for s in rest)


def test_an_unknown_statistic_is_refused_at_construction():
    base = cr.build_default_registry().schedules[0]
    with pytest.raises(cr.CostRegistryMisuse):
        dataclasses.replace(base, spread_statistic="p95")
    with pytest.raises(cr.CostRegistryMisuse):
        dataclasses.replace(base, spread_statistic="P90")


def test_latest_measurements_carries_the_samplers_p90(tmp_path):
    (tmp_path / vf.IBKR_SPREADS_BASENAME).write_text(json.dumps({
        "run_on": ON, "symbol": "AMD.US", "median_spread_bps": 7.31,
        "p90_spread_bps": 9.14, "two_sided": 17, "samples": 17}) + "\n", encoding="utf-8")
    rows = vf.latest_measurements(str(tmp_path))
    assert rows[0]["p90_spread_bps"] == 9.14
    assert vf.drift_vs_registry(rows, on=ON)[0]["status"] == "EQUAL"


# ------------------------------------------- the samplers' p90 is the registry's

def _seventeen_spreads_bps():
    """17 distinct two-sided quotes, ~1..17 bps: here sorted(sp)[int(0.9*16)]
    (the 15th) and nearest-rank (the 16th) are DIFFERENT order statistics."""
    return [(100.0, 100.0 + 0.01 * (i + 1)) for i in range(17)]


def test_the_kraken_sampler_p90_is_nearest_rank():
    quotes = iter(_seventeen_spreads_bps())

    def get(url, params):
        bid, ask = next(quotes)
        return {"result": {params["pair"]: {"b": [str(bid)], "a": [str(ask)]}}}

    row = vf.kraken_public_spread(instruments=["BTC-USD"], run_on=ON, samples=17,
                                  interval_s=0.0, get=get, sleep=lambda _x: None,
                                  clock=lambda: 0.0)[0]
    sp = sorted(x["spread_bps"] for x in row["series"])
    from adaptive_apex.execution.spread_estimate import _nearest_rank
    assert sp[15] != sp[14]
    assert row["p90_spread_bps"] == pytest.approx(round(_nearest_rank(sp, 0.9), 3))
    assert row["p90_spread_bps"] == pytest.approx(round(sp[15], 3))


def test_the_ibkr_sampler_realtime_p90_is_nearest_rank(tmp_path, monkeypatch):
    import calendar
    import importlib.util
    import pathlib
    import sys
    import time as _time
    repo = pathlib.Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("scripts.ibkr_quote_spread",
                                                  repo / "scripts" / "ibkr_quote_spread.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["scripts.ibkr_quote_spread"] = mod
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "resolve_conid", lambda *a, **k: ("1", "stub"))
    quotes = iter(_seventeen_spreads_bps())

    class _Resp:
        def __init__(self, p):
            self._p, self.status_code = p, 200

        def json(self):
            return self._p

        def raise_for_status(self):
            pass

    class _Gw:
        def post(self, url, json=None, timeout=None):
            return _Resp({"authenticated": True})

        def get(self, url, params=None, timeout=None):
            if url.endswith("/marketdata/snapshot"):
                bid, ask = next(quotes)
                return _Resp([{"84": bid, "86": ask, "31": bid, "6509": "RB"}])
            return _Resp({})

    t0 = float(calendar.timegm(_time.strptime("2026-09-30 14:42:00", "%Y-%m-%d %H:%M:%S")))
    row = mod.run(on="2026-09-30", symbols=["CHFZAR.FOREX"], samples=17, interval_s=0.0,
                  session=_Gw(), base="https://gw", timeout=5, configured={},
                  out_path=str(tmp_path / "q.jsonl"), sleep=lambda _x: None,
                  clock=lambda: t0)[0]
    sp = sorted(x["spread_bps"] for x in row["series"] if x.get("counted"))
    assert len(sp) == 17 and sp[15] != sp[14]
    assert row["p90_spread_bps"] == pytest.approx(round(sp[15], 3))
