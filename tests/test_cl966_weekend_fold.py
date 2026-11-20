"""F14 / CL-966: a weekend-stamped RETURN of a weekday instrument is folded into the
next weekday before a return join, never read as a shared trading day.

PLANT: two FX return series that both carry a Saturday-stamped return; before the
build the raw join counted the Saturday as a trading day. TWIN: series with no
weekend date come back equal to their input, and crypto is untouched.
"""

from adaptive_apex.compliance import shortlist as sl
from adaptive_apex.research import tail_correlation as tc
from adaptive_apex.stats import alignment as al

FX = {
    "EURUSD.FOREX": {"2026-01-02": 0.010, "2026-01-03": 0.002, "2026-01-05": -0.004,
                     "2026-01-06": 0.003},
    "GBPUSD.FOREX": {"2026-01-02": 0.008, "2026-01-03": 0.001, "2026-01-05": -0.003,
                     "2026-01-06": 0.002},
}


def test_plant_a_saturday_return_is_folded_into_monday():
    f = al.fold_weekday_returns(FX)
    assert "2026-01-03" not in f["EURUSD.FOREX"]                      # Saturday 2026-01-03
    assert abs(f["EURUSD.FOREX"]["2026-01-05"] - ((1.002) * (1 - 0.004) - 1)) < 1e-12
    pair = next(iter(al.aligned_observations(f, min_overlap=1)))
    assert "2026-01-03" not in pair[2] and len(pair[2]) == 3


def test_plant_both_return_joins_fold_before_joining(monkeypatch):
    seen = []
    real = al.aligned_observations

    def spy(series, *, min_overlap):
        seen.append({d for obs in series.values() for d in obs})
        return real(series, min_overlap=min_overlap)
    monkeypatch.setattr(tc, "aligned_observations", spy)
    monkeypatch.setattr(sl, "aligned_observations", spy)
    tc.tail_correlations(FX)
    list(sl._aligned_pairs(FX))
    assert len(seen) == 2 and all("2026-01-03" not in s for s in seen)


def test_twin_series_with_no_weekend_date_are_returned_equal():
    clean = {k: {d: v for d, v in obs.items() if d != "2026-01-03"} for k, obs in FX.items()}
    assert al.fold_weekday_returns(clean) == clean


def test_crypto_trades_every_day_and_is_untouched():
    btc = {"BTC-USD.CC": {"2026-01-03": 0.02, "2026-01-04": -0.01, "2026-01-05": 0.005}}
    assert al.fold_weekday_returns(btc) == btc


def test_a_trailing_weekend_return_with_no_weekday_after_it_is_left_out():
    tail = {"EURUSD.FOREX": {"2026-01-02": 0.01, "2026-01-03": 0.002}}
    assert al.fold_weekday_returns(tail) == {"EURUSD.FOREX": {"2026-01-02": 0.01}}


def test_a_series_keyed_by_index_is_returned_unchanged():
    by_index = {"EURUSD.FOREX": {"0": 0.01, "1": 0.02}, "GBPUSD.FOREX": {0: 0.01, 1: 0.03}}
    assert al.fold_weekday_returns(by_index) == by_index
