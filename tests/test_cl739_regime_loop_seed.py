"""F32 / CL-739: the live regime loop seeds through the ruled data layer.

PLANT: the seed read `run_specifications.load_prices()` (artifacts files that
end 2026-08-25), so a restart labelled over an 80+ day hole. TWIN: the same
seed path, fed by the loader the regime-proposal sweep uses (CL-733).
Offline: every loader here is injected.
"""
from __future__ import annotations

import pathlib

import scripts.regime_loop as RL

REPO = pathlib.Path(__file__).resolve().parents[1]


def _loader(last: str, calls=None):
    def load(instruments, *, fetched_on, refresh=False):
        if calls is not None:
            calls.append((tuple(instruments), fetched_on, refresh))
        days = ["2026-11-01", "2026-11-02", "2026-11-03", last]
        series = {i: [{"ts": d, "close": 10.0 + k} for k, d in enumerate(days)]
                  for i in instruments}
        return {"series": series, "missing": [], "readings": {}}
    return load


def test_plant_the_seed_no_longer_opens_the_retired_price_files():
    """RED on HEAD: `seed_history` called `run_specifications.load_prices()`."""
    src = (REPO / "scripts" / "regime_loop.py").read_text(encoding="utf-8")
    code = [l for l in src.splitlines() if "load_prices()" in l and "~~" not in l]
    assert code == []


def test_twin_the_seed_reaches_the_newest_bar_the_data_layer_holds():
    calls = []
    hist = RL.seed_history("2026-11-16", loader=_loader("2026-11-15", calls))
    assert calls and calls[0][1] == "2026-11-16" and calls[0][2] is False
    asked = set(calls[0][0])
    assert set(RL.PAIRS.values()) <= asked and RL.DEFLATOR_SYMBOL in asked
    assert hist["BTC-USD"][-1]["ts"] == "2026-11-15"
    assert hist["BTC-USD"][-1]["source"] == "eodhd-eod"
    assert hist["BTC-USD/USD-DEFLATED"][-1]["deflator_bar"] == "2026-11-15"
    assert RL.seed_gap_days(hist["BTC-USD"][-1]["ts"],
                            __import__("datetime").date(2026, 11, 16)) == 1


def test_the_deflator_leg_is_read_by_its_vendor_code():
    got = RL.deflator_series("2026-11-16", loader=_loader("2026-11-13"))
    assert max(got) == "2026-11-13"


def test_a_failed_deflator_read_is_empty_and_the_twins_are_refused():
    def fail(instruments, *, fetched_on, refresh=False):
        return {"series": {}, "missing": list(instruments), "readings": {}}
    usd = RL.deflator_series("2026-11-16", loader=fail)
    assert usd == {} and RL.deflator_reading(usd, "2026-11-16") == (None, None, False)


def test_the_deflator_is_refetched_only_when_older_than_yesterday():
    assert RL.deflator_due({}, "2026-11-16") is True
    assert RL.deflator_due({"2026-11-15": 1.0}, "2026-11-16") is False
    assert RL.deflator_due({"2026-11-13": 1.0}, "2026-11-16") is True


def test_the_loop_and_the_sweep_read_one_series():
    """CL-733/CL-739: both go through regime_proposals.load_series."""
    from adaptive_apex.research import regime_proposals as RP
    seen = []

    def spy(instruments, *, fetched_on, refresh=False):
        seen.append(fetched_on)
        return {"series": {}, "missing": [], "readings": {}}
    RL.read_daily(["BTC-USD"], "2026-11-16", loader=spy)
    assert seen == ["2026-11-16"]
    import inspect
    assert "load_series" in inspect.getsource(RL.read_daily)
    assert RP.vendor_symbol(RL.DEFLATOR_SYMBOL) == "UUP.US"
