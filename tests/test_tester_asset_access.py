"""The tester's all-timeframes / all-classes / multi-asset pipeline
(operator directive 2026-09-03, addendum 181).

Pins: class resolution never guesses (unknown suffix is BLOCKED), absent
cost schedules block rather than default (the registry's no-silent-zero
rule reaching paper), non-crypto intraday classifies as vendor-BLOCKED,
unruled intervals are refused, leg keys keep single-leg identities stable
while multi-leg strategies key per instrument (R-CL-26), and the intake
threads interval and instruments with backward-safe defaults.
"""

from __future__ import annotations

import pytest

from adaptive_apex.testing.asset_access import (
    Blocked,
    SIDE_COST_BY_CLASS,
    asset_class_of,
    leg_key,
    legs_of,
    resolve_access,
)
from adaptive_apex.testing.intake import VerifiedStrategy


def test_class_resolution_never_guesses():
    assert asset_class_of("BTC-USD.CC") == "crypto"
    assert asset_class_of("EURUSD.FOREX") == "fx"
    assert asset_class_of("XAU.COMM") == "commodity"
    assert asset_class_of("AAPL.US") == "equity"
    assert asset_class_of("NOSUFFIX") is None


def test_absent_cost_schedule_blocks_not_defaults():
    """Re-pointed 2026-09-11 (was test_fx_blocks_on_absent_cost_schedule_
    not_a_default): fx gained registered interim schedules that day
    (addendum 266, test_cost_registry_fx_conformance.py), so fx no longer
    demonstrates absence. The MECHANISM this pins is unchanged — a class
    with no registered schedule blocks, never defaults — demonstrated by
    commodity, which still has none."""
    assert "fx" in SIDE_COST_BY_CLASS       # registered 2026-09-11
    assert "commodity" not in SIDE_COST_BY_CLASS  # still no schedule
    access = resolve_access("GC.COMM", "1d", fetched_on="2026-09-11")
    assert isinstance(access, Blocked)
    assert "cost schedule absent" in access.reason
    assert "no-default" in access.reason  # the registry's rule, named


def test_non_crypto_intraday_is_vendor_blocked_not_an_error(monkeypatch):
    """Retired to its new truth on 2026-09-17 (ALL-IN-ONE purchased,
    ledger addendum 292): non-crypto intraday now RESOLVES through the
    data layer; a vendor refusal (a lapsed plan's 403) is still reported
    as a Blocked("vendor: ...") — an access decision, never an error."""
    from adaptive_apex.testing import asset_access as aa
    from adaptive_apex.data_vendors.market_data import IntradayUnavailable
    canned = [("2026-09-03 09:00", 100.0), ("2026-09-03 10:00", 101.0)]
    monkeypatch.setattr(aa, "get_bars", lambda spec, **kw: canned)
    access = resolve_access("AMD.US", "1h", fetched_on="2026-09-03")
    assert not isinstance(access, Blocked)
    cls, cost, series = access
    assert cls == "equity" and series == canned

    def refuse(spec, **kw):
        raise IntradayUnavailable("AMD.US: EODHD intraday 1h refused with HTTP 403")
    monkeypatch.setattr(aa, "get_bars", refuse)
    blocked = resolve_access("AMD.US", "1h", fetched_on="2026-09-03")
    assert isinstance(blocked, Blocked) and blocked.reason.startswith("vendor:")


def test_an_unruled_interval_is_refused():
    access = resolve_access("BTC-USD.CC", "3m", fetched_on="2026-09-03")
    assert isinstance(access, Blocked)
    assert "not in" in access.reason


def test_an_unresolvable_class_is_blocked_because_fee_would_be_guessed():
    access = resolve_access("MYSTERY", "1d", fetched_on="2026-09-03")
    assert isinstance(access, Blocked)
    assert "guessed fee" in access.reason


def test_leg_keys_keep_single_leg_identity_and_split_multi_leg():
    assert legs_of({"instrument": "AMD.US"}) == ("AMD.US",)
    assert legs_of({"instrument": "AMD.US",
                    "instruments": ["AMD.US", "NVDA.US"]}) == (
        "AMD.US", "NVDA.US")
    # Single-leg: the bare id — the running book's rows stay valid.
    assert leg_key("S-1", "AMD.US", ("AMD.US",)) == "S-1"
    # Multi-leg: per-instrument keys, R-CL-26's per-member scoring.
    assert leg_key("S-1", "NVDA.US", ("AMD.US", "NVDA.US")) == "S-1::NVDA.US"


def test_end_to_end_intraday_crypto_through_t0_and_t1(tmp_path):
    """The full station chain on real Binance-cached bars at 4h (the
    resample-from-1h path). Skips honestly when the cache is absent —
    the suite never fetches. Live verification of all three grains
    (1h/4h/15m) is ledgered in addendum 182."""
    from pathlib import Path
    if not (Path("data/cache/BTC-USD_CC_1h.csv").exists()):
        pytest.skip("no Binance 1h cache on this machine — e2e path "
                    "verified live per addendum 182")
    import scripts.run_specifications as rs
    from adaptive_apex.testing.t0_parity import run_parity
    from adaptive_apex.testing.t1_paper import step_paper

    access = resolve_access("BTC-USD.CC", "4h", fetched_on="2026-09-03")
    assert not isinstance(access, Blocked)
    cls, cost, series = access
    assert cls == "crypto" and cost == pytest.approx(80.0 / 1e4)
    assert len(series) > 10000  # full-history resample, not a stub
    params = rs.GRIDS["ma_cross"][1]
    r0 = run_parity(tmp_path / "p.jsonl", tmp_path / "f.jsonl",
                    strategy_id="E2E-4h", family="ma_cross",
                    instrument="BTC-USD.CC", params=params,
                    spec_hash="e2e", series=series)
    assert r0["verdict"] == "PARITY_OK"
    r1 = step_paper(tmp_path / "s.jsonl", tmp_path / "t.jsonl",
                    strategy_id="E2E-4h", family="ma_cross",
                    instrument="BTC-USD.CC", params=params, series=series,
                    cost_side=cost,
                    start_after=str(series[-50][0]))
    assert r1["last_date"] == str(series[-1][0])  # stepped to the newest bar


def test_intake_threads_interval_and_instruments_with_safe_defaults():
    fields = VerifiedStrategy.__dataclass_fields__
    assert fields["interval"].default == "1d"     # older rows stay honest
    assert fields["instruments"].default == ()    # single-leg default
    s = VerifiedStrategy(
        strategy_id="S-X", family="ma_cross", instrument="AMD.US",
        spec_hash="abc", scorecard_status="passed",
        verified_on="2026-09-03", source_batch="B",
        interval="1h", instruments=("AMD.US", "NVDA.US"))
    assert s.interval == "1h" and len(s.instruments) == 2
