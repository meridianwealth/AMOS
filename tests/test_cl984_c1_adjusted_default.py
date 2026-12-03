"""F14 / CL-984, R-CL984-1 option (c1), BUILT PROVISIONAL (session A9, 2026-12-02).

(c1): a non-US EQUITY's daily file means `adjusted_close` for every reader, the
field creation judged it on; FX, crypto and the other non-equity suffixes keep
`close` (their two fields are one series, research/R-CL984-daily-field-alternation.md
section 4). The live act is HELD: `market_data.NON_US_ADJUSTED_DEFAULT` stays False
until Hussain's yes on R-CL984-1, so the 14 non-US forward legs keep stepping on
`close` until then. On his yes: flip the constant and retire
`test_the_live_act_is_held_until_the_ruling`.

PLANT (RED on HEAD): with the declaration on, a no-field read of DPLM.LSE resolves
`close` -- the alternation's cause. TWIN: `.US`, `.FOREX`, `.CC` and `.INDX` resolve
as before, declaration on or off.
"""

import json

import pytest

from adaptive_apex.data_vendors import market_data as md


class Bar:
    def __init__(self, d, close, adj):
        self.date, self.close, self.adjusted_close = d, close, adj


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(md, "_api_key", lambda: "k")
    monkeypatch.setattr(md, "_split_adjusted", lambda s, series: series)
    calls = []

    class Fake:
        def __init__(self, **k):
            pass

        def fetch_ohlcv(self, *a, **k):
            calls.append(a[0])
            return [Bar("2026-11-18", 100.0, 90.0), Bar("2026-11-19", 101.0, 91.0)]
    import adaptive_apex.data_vendors.eodhd_adapter as E
    monkeypatch.setattr(E, "EodhdAdapter", Fake)
    return tmp_path, calls


def _held(tmp_path, stem, symbol, field):
    p = tmp_path / f"{stem}_daily.csv"
    md._publish(p, "date,value\n2026-11-18,100.0\n2026-11-19,101.0\n",
                {"symbol": symbol, "vendor": "EODHD", "field": field})
    return p


def test_plant_a_non_us_equity_resolves_adjusted_close_when_declared(monkeypatch):
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", True, raising=False)
    for sym in ("DPLM.LSE", "ABBN.SW", "009150.KO", "AI.PA"):
        assert md.default_field(sym) == "adjusted_close", sym


def test_twin_non_equities_and_us_resolve_as_before(monkeypatch):
    for on in (False, True):
        monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", on, raising=False)
        assert md.default_field("AAPL.US") == "adjusted_close"
        for sym in ("CHFZAR.FOREX", "BTC-USD.CC", "GSPC.INDX", "XAUUSD.COMM", ""):
            assert md.default_field(sym) == "close", (on, sym)


def test_the_ruled_declaration_is_on():
    """RULED 2026-12-02, ledger addendum 1542 item 19: (c1) turns on and the held
    test `test_the_live_act_is_held_until_the_ruling` retires (session A9). With
    nothing patched, a no-field read of a non-US equity resolves adjusted_close."""
    assert md.NON_US_ADJUSTED_DEFAULT is True
    for sym in ("DPLM.LSE", "ABBN.SW", "009150.KO"):
        assert md.default_field(sym) == "adjusted_close", sym
    assert md.default_field("CHFZAR.FOREX") == "close"


def test_field_of_is_the_one_resolution(monkeypatch):
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", True, raising=False)
    assert md.field_of({"symbol": "DPLM.LSE"}) == ("adjusted_close", "default")
    assert md.field_of({"symbol": "DPLM.LSE", "field": "close"}) == ("close", "named")
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", False)
    assert md.field_of({"symbol": "DPLM.LSE"}) == ("close", "default")


def test_plant_declared_default_is_protected_like_a_named_field(world, monkeypatch):
    """Beyond the check: once the default is a declaration, a no-field reader of a
    file the OTHER field left behind gets a miss, so no reader keeps the
    alternation alive from the stale side."""
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", True, raising=False)
    tmp_path, calls = world
    p = _held(tmp_path, "DPLM_LSE", "DPLM.LSE", "close")
    got = md.get_daily({"symbol": "DPLM.LSE"}, fetched_on="2026-11-19")
    assert calls == ["DPLM.LSE"]
    assert got == [("2026-11-18", 90.0), ("2026-11-19", 91.0)]
    side = json.loads(p.with_suffix(".provenance.json").read_text(encoding="utf-8"))
    assert side["field"] == "adjusted_close"


def test_twin_held_declaration_leaves_the_no_field_reader_unchanged(world, monkeypatch):
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", False)   # the off path, kept as the revert
    tmp_path, calls = world
    _held(tmp_path, "DPLM_LSE", "DPLM.LSE", "close")
    got = md.get_daily({"symbol": "DPLM.LSE"}, fetched_on="2026-11-19")
    assert calls == [] and got[0] == ("2026-11-18", 100.0)


def test_twin_fx_no_field_reader_is_never_refetched_for_its_field(world, monkeypatch):
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", True, raising=False)
    tmp_path, calls = world
    _held(tmp_path, "CHFZAR_FOREX", "CHFZAR.FOREX", "adjusted_close")
    got = md.get_daily({"symbol": "CHFZAR.FOREX"}, fetched_on="2026-11-19")
    assert calls == [] and got[0] == ("2026-11-18", 100.0)


def test_declared_adjusted_daily_series_is_never_split_adjusted_again(monkeypatch):
    """The vendor's adjusted close is adjusted by definition (seed 739539's false
    jump): under the declaration a non-US daily series is left as served."""
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", True, raising=False)
    assert md.split_adjustment("DPLM.LSE", [("2026-11-18", 1.0)]) is None


# ------------------------------------------------------------- (r1): the runner's dated seam

def _t1_world(tmp_path, monkeypatch, inst, spec):
    import sys
    from datetime import date, timedelta
    import scripts.t1_paper_run as t1r
    from tests.test_cl482_forward_trusted_prefix import _plant, _registry
    from adaptive_apex.testing import forward_series as fsx
    s = [((date(2020, 1, 1) + timedelta(days=i)).isoformat(), 100.0 + i) for i in range(300)]
    cache = tmp_path / "cache"
    _plant(cache, 300, 300, symbol=inst)
    monkeypatch.setattr(t1r, "REPO", tmp_path)
    monkeypatch.setattr(t1r, "REG", _registry(tmp_path, inst, s[280][0]))
    for name, rel in (("STATE", "state.jsonl"), ("TELEMETRY", "tel.jsonl"),
                      ("PASSES", "passes.jsonl"), ("T2_STATUS", "t2.json"),
                      ("LOOP_PROGRESS", "progress.jsonl")):
        monkeypatch.setattr(t1r, name, tmp_path / rel)
    monkeypatch.setattr(t1r, "_CONSUMED_INDEX", None)
    monkeypatch.setattr(t1r, "series_spec", lambda i: dict(spec))
    monkeypatch.setattr(t1r, "asset_class_of", lambda i: "equity")
    import adaptive_apex.testing.forward_holds as fh
    monkeypatch.setattr(fh, "screening_held", lambda strategies, root=None: {})
    monkeypatch.setattr(t1r, "get_daily", lambda sp, fetched_on: list(s))
    real = fsx.consumable
    monkeypatch.setattr(t1r, "consumable",
                        lambda ser, sym, iv="1d", **kw: real(ser, sym, iv, cache_dir=cache))
    monkeypatch.setattr(sys, "argv", ["t1", "--fetched-on", "2026-11-03"])
    t1r.main()
    periods = [json.loads(l) for l in (tmp_path / "tel.jsonl").read_text(
        encoding="utf-8").splitlines() if '"period_end"' in l]
    return periods[-1]["running_score_basis"]["tail_exclusion"]["S-PLANT"]


def test_r1_the_leg_record_names_the_field_it_stepped_on(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", True, raising=False)
    rec = _t1_world(tmp_path, monkeypatch, "DPLM.LSE", {"symbol": "DPLM.LSE"})
    assert (rec["field"], rec["field_from"]) == ("adjusted_close", "default")


def test_r1_twin_held_and_named(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "NON_US_ADJUSTED_DEFAULT", False)   # the off path, kept as the revert
    rec = _t1_world(tmp_path, monkeypatch, "DPLM.LSE", {"symbol": "DPLM.LSE"})
    assert (rec["field"], rec["field_from"]) == ("close", "default")
