"""L04 `CR-BARCLOSE-OWNER` (CL-62, CL-83) — the ingest-path owner of R-TB-4.

The gap these pin: R-TB-3 and R-TB-4 were ratified on 2026-08-14 and no
sidecar `market_data.py` wrote ever carried the fields they read, so both
rules were INAPPLICABLE to the cache rather than merely unenforced —
measured 2026-10-05 at 0 of 3,087 sidecars by
`scripts/measure_barclose.py`.

Each test names the behaviour it locks, and the ones that lock a REFUSAL
say what the permissive alternative would have been.
"""

from __future__ import annotations

import ast
import datetime as dt
import inspect
import json
import sys
import textwrap
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors import bar_completeness as bc  # noqa: E402
from adaptive_apex.data_vendors import market_data as md  # noqa: E402
from adaptive_apex.runtime.session_calendar import (  # noqa: E402
    build_default_session_calendar,
)
from adaptive_apex.series.provenance import (  # noqa: E402
    _REQUIRED, SeriesProvenance, trusted_prefix,
)

CAL = build_default_session_calendar()


def _daily(symbol_days, end):
    return [((end - dt.timedelta(days=symbol_days - 1 - i)).isoformat(),
             100.0 + i) for i in range(symbol_days)]


# ───────────────────────────────────────────── the declaration, and its basis

def test_a_fully_closed_series_is_trusted_whole():
    """The known-good world. If this ever fails the owner is truncating
    complete data, which is a worse defect than the one it closes."""
    bars = _daily(30, dt.date(2026, 9, 30))
    r = bc.completeness(bars, observed_at="2026-10-05T12:00:00+00:00",
                        symbol="BTC-USD.CC", interval="1d", calendar=CAL)
    assert r.trusted_bars == 30
    assert r.bars_excluded == 0
    assert r.basis == "UTC_GRID"


def test_the_vendors_stated_close_decides_over_the_grid():
    """Binance documents index 6 as "Close time". Where the vendor states
    it, the stated value wins and the basis says so — the grid is an
    inference and an inference never overrides a statement."""
    start = dt.datetime(2026, 9, 20, tzinfo=dt.timezone.utc)
    bars = [((start + dt.timedelta(hours=i)).strftime("%Y-%m-%d %H:%M"),
             100.0 + i) for i in range(10)]
    # The vendor says each bar closes 30 minutes later than the naive grid.
    closes = [(start + dt.timedelta(hours=i + 1, minutes=30)).timestamp()
              for i in range(10)]
    observed = start + dt.timedelta(hours=9, minutes=10)
    grid = bc.completeness(bars, observed_at=observed, symbol="BTC-USD.CC",
                           interval="1h")
    stated = bc.completeness(bars, observed_at=observed, symbol="BTC-USD.CC",
                             interval="1h", vendor_close_times=closes)
    assert grid.trusted_bars == 9 and grid.basis == "UTC_GRID"
    assert stated.trusted_bars == 8 and stated.basis == "VENDOR_CLOSE_TIME"


def test_the_session_calendar_opens_and_closes_the_equity_day():
    end = dt.date(2026, 9, 16)
    bars = _daily(10, end)
    close = bc.session_close_utc("ibkr", end, CAL)
    before = bc.completeness(bars, observed_at=close - dt.timedelta(hours=1),
                             symbol="AMD.US", interval="1d", calendar=CAL)
    after = bc.completeness(bars, observed_at=close + dt.timedelta(hours=1),
                            symbol="AMD.US", interval="1d", calendar=CAL)
    assert before.trusted_bars == 9
    assert after.trusted_bars == 10
    assert after.basis == "SESSION_CALENDAR"


def test_a_bar_closing_exactly_at_the_moment_is_admissible():
    """R-TB-3 clause 2, ratified: *"A bar closing exactly at the decision
    moment was complete when the decision was taken."* The permissive-
    looking alternative here is actually the STRICT one, and it would
    withhold a complete bar on every series that lands on the boundary."""
    end = dt.date(2026, 9, 16)
    bars = _daily(10, end)
    close = bc.session_close_utc("ibkr", end, CAL)
    r = bc.completeness(bars, observed_at=close, symbol="AMD.US",
                        interval="1d", calendar=CAL)
    assert r.trusted_bars == 10


@pytest.mark.parametrize("symbol", ["ASML.AS", "ABBN.SW", "7203.TSE",
                                    "D05.SG"])
def test_an_unregistered_venue_withholds_the_final_bar_however_old(symbol):
    """THE CONSERVATIVE READING, quoted rather than re-decided (the R-TB-4
    implementation session, 2026-08-14): *"declining to consume a bar whose
    completeness cannot be established is R-TB-1's posture expressed as the
    only value this field can carry."*

    *Dated note 2026-10-19 (F14 / CL-72, prod-49):* the examples were
    `.FOREX`, `.HK`, `.AU` and `.KO`. Hussain ruled on 2026-10-16 (ledger
    addendum 768) that the first three, with `.TO`, be REGISTERED, so they no
    longer exemplify an unregistered venue; the examples are now venues that
    remain unregistered. The assertion and its principle are unchanged.

    *Dated note 2026-11-19 (F43 / CL-62, session A1):* `.KO` is now
    REGISTERED to `krx` (Hussain ruled (a), ledger note fe8a297e), so
    `000270.KO` is replaced by `ASML.AS`, a venue the same ruling keeps on the
    withhold. The assertion and its principle are unchanged.

    The permissive alternative is to trust the whole series because the
    series is old. Time cannot cure an absence of EVIDENCE, and 151 of the
    234 daily series ending on their own fetch day land here — the cost of
    this default is real and is stated, not hidden.
    """
    bars = _daily(20, dt.date(2019, 1, 20))
    r = bc.completeness(bars, observed_at="2026-10-05T00:00:00+00:00",
                        symbol=symbol, interval="1d", calendar=CAL)
    assert r.trusted_bars == 19
    assert r.basis == "UNDETERMINED"
    assert r.origin_close is None


def test_bounds_hold_for_empty_one_bar_and_all_open_series():
    empty = bc.completeness([], observed_at="2026-10-05T00:00:00+00:00",
                            symbol="BTC-USD.CC", interval="1d")
    assert empty.bars_present == 0 and empty.trusted_bars == 0
    start = dt.datetime(2026, 9, 20, tzinfo=dt.timezone.utc)
    bars = [((start + dt.timedelta(hours=i)).strftime("%Y-%m-%d %H:%M"),
             1.0) for i in range(5)]
    allopen = bc.completeness(bars, observed_at=start, symbol="BTC-USD.CC",
                              interval="1h")
    assert allopen.trusted_bars == 0
    assert 0 <= allopen.trusted_bars <= allopen.bars_present


def test_several_open_bars_at_once_are_all_withheld():
    """A 15-minute series fetched an hour after its last complete bar
    carries four open bars, not one. A rule that only ever withheld the
    last would leave three."""
    start = dt.datetime(2026, 9, 20, tzinfo=dt.timezone.utc)
    bars = [((start + dt.timedelta(minutes=15 * i)).strftime(
        "%Y-%m-%d %H:%M"), 1.0) for i in range(12)]
    observed = start + dt.timedelta(minutes=15 * 8 + 1)
    r = bc.completeness(bars, observed_at=observed, symbol="BTC-USD.CC",
                        interval="15m")
    assert r.trusted_bars == 8
    assert r.bars_excluded == 4


# ─────────────────────────────────────────────────── refusals and the legacy

def test_an_unreadable_observation_moment_is_refused_not_defaulted_to_now():
    with pytest.raises(bc.BarCompletenessMisuse):
        bc.completeness([("2026-10-01", 1.0)], observed_at="whenever",
                        symbol="BTC-USD.CC", interval="1d")


def test_an_undeclared_interval_or_convention_is_refused():
    with pytest.raises(bc.BarCompletenessMisuse):
        bc.completeness([("2026-10-01", 1.0)], observed_at="2026-10-05",
                        symbol="BTC-USD.CC", interval="3h")
    with pytest.raises(bc.BarCompletenessMisuse):
        bc.completeness([("2026-10-01", 1.0)], observed_at="2026-10-05",
                        symbol="BTC-USD.CC", interval="1d",
                        timestamp_convention="middle")


def test_a_legacy_sidecar_reads_undeclared_never_trusted_all():
    """3,087 sidecars on disk predate the declaration. Reading them as
    all-trusted would bless every one in silence, which is exactly what
    R-TB-4 names the defect: *"A consumer that ignores the marker is the
    defect."*"""
    legacy = {"symbol": "BTC-USD.CC", "vendor": "EODHD", "bars": 900,
              "fetched_on": "2026-10-05", "last": "2026-10-05"}
    r = bc.read_sidecar(legacy)
    assert r.trusted_bars is None
    assert r.basis == "UNDECLARED"
    assert r.declared is False
    assert r.bars_present == 900


def test_an_undeclared_reading_cannot_be_written_as_a_declaration():
    r = bc.read_sidecar({"bars": 10})
    with pytest.raises(bc.BarCompletenessMisuse):
        bc.sidecar_fields(r, symbol="X.CC", venue="kraken", source="s",
                          series_id="X")


def test_venue_for_returns_none_rather_than_guessing():
    assert bc.venue_for("BTC-USD.CC") == "kraken"
    assert bc.venue_for("AMD.US") == "ibkr"
    assert bc.venue_for("ISUS.LSE") == "lse"
    # Dated note 2026-10-19 (F14 / CL-72): registered on Hussain's ruling of
    # 2026-10-16 (addendum 768); the unknowns below were .FOREX/.HK/.AU/.KO.
    assert bc.venue_for("EURUSD.FOREX") == "fx"
    assert bc.venue_for("0700.HK") == "hkex"
    assert bc.venue_for("BHP.AU") == "asx"
    assert bc.venue_for("AEM.TO") == "tsx"
    # Dated note 2026-11-19 (F43 / CL-62): .KO registered to krx on Hussain's
    # ruling (ledger note fe8a297e); ASML.AS replaces it as an unknown.
    assert bc.venue_for("000270.KO") == "krx"
    for unknown in ("ASML.AS", "ABBN.SW", "7203.TSE", "D05.SG"):
        assert bc.venue_for(unknown) is None, (
            f"{unknown} resolved to a venue; defaulting an unregistered "
            "venue to a registered one is the inference this module "
            "exists to refuse")


# ───────────────────────────────────────────── the round trip, and the wiring

def test_the_declaration_round_trips_to_a_visible_exclusion():
    """R-TB-4 requires the exclusion be visible rather than silent. A
    sidecar this module writes must be loadable by the schema that rule
    defined, and `trusted_prefix` must hand back the record with the data."""
    start = dt.datetime(2026, 9, 20, tzinfo=dt.timezone.utc)
    bars = [((start + dt.timedelta(hours=i)).strftime("%Y-%m-%d %H:%M"),
             1.0) for i in range(20)]
    r = bc.completeness(bars, observed_at=start + dt.timedelta(hours=19,
                                                               minutes=10),
                        symbol="BTC-USD.CC", interval="1h")
    fields = bc.sidecar_fields(r, symbol="BTC-USD.CC", venue="kraken",
                               source="binance-public-klines",
                               series_id="BTC-USD.CC@1h")
    assert set(_REQUIRED) <= set(fields)
    prov = SeriesProvenance(
        series_id=fields["series_id"],
        bar_interval_seconds=fields["bar_interval_seconds"],
        timestamp_unit=fields["timestamp_unit"],
        timestamp_convention=fields["timestamp_convention"],
        interval_declared_by=fields["interval_declared_by"],
        symbol=fields["symbol"], venue=fields["venue"],
        source=fields["source"], trusted_bars=fields["trusted_bars"])
    kept, exclusion = trusted_prefix(bars, prov, reason="test")
    assert len(kept) == r.trusted_bars == 19
    assert exclusion.bars_excluded == 1
    assert exclusion.any_excluded is True


def test_every_write_site_emits_the_whole_required_schema():
    """The four sites CL-62 and CL-83 name between them, plus the one
    neither names (`get_daily_ohlcv`). A site that emits a partial schema
    leaves `load_provenance` raising, which is the state before L04."""
    cases = [
        ("BTC-USD.CC", "1d", "eodhd", [("2026-10-01", 1.0)]),
        ("AMD.US", "1d", "eodhd",
         [("2026-10-01", 1.0, 2.0, 0.5, 1.5, 1.5, 10.0)]),
        ("EURUSD.FOREX", "1h", "eodhd-intraday",
         [("2026-10-01 10:00", 1.0)]),
        ("BTC-USD.CC", "15m", "binance-public-klines",
         [("2026-10-01 10:00", 1.0)]),
    ]
    for symbol, interval, source, series in cases:
        fields = md._completeness_sidecar(
            series, symbol=symbol, interval=interval,
            observed_at="2026-10-05T00:00:00+00:00", source=source)
        assert set(_REQUIRED) <= set(fields), (symbol, interval,
                                               sorted(set(_REQUIRED)
                                                      - set(fields)))
        assert fields["completeness_basis"] in bc.BASES


def test_the_sidecar_helper_degrades_to_undeclared_rather_than_raising():
    """A fetch must not fail because the declaration could not be computed
    — that turns a reporting gap into an outage. The degraded answer is
    UNDECLARED, never a silent all-trusted."""
    fields = md._completeness_sidecar(
        [("not-a-date", 1.0)], symbol="BTC-USD.CC", interval="7y",
        observed_at="2026-10-05T00:00:00+00:00", source="eodhd")
    assert fields["completeness_basis"] == "UNDECLARED"
    assert "trusted_bars" not in fields


# ───────────────────────────────────────────────────────── the weekly resample

def test_to_weekly_keeps_the_partial_week_by_default_and_says_so():
    """CL-62's mechanism at a third grain. The default is UNCHANGED on
    purpose: the function has no caller outside its own module, so the
    defect is latent, and changing a default to fix a latent defect moves a
    verdict nobody asked to move."""
    series = [("2026-09-28", 1.0), ("2026-09-30", 2.0)]
    assert md.partial_final_week(series) is True
    assert md.to_weekly(series) == [("2026-09-30", 2.0)]
    assert md.to_weekly(series, drop_partial_week=True) == []


def test_to_weekly_keeps_a_completed_week_even_when_asked_to_drop():
    series = [("2026-09-28", 1.0), ("2026-10-04", 2.0)]
    assert md.partial_final_week(series) is False
    assert md.to_weekly(series, drop_partial_week=True) == [("2026-10-04",
                                                             2.0)]


# ───────────────────────────────────────────────────────────────── determinism

def test_the_decision_path_reads_no_wall_clock():
    """CLAUDE.md's determinism rule. `completeness` must answer from its
    arguments alone; the only clock read in this module's wiring is the
    OBSERVER's, at the I/O boundary, in `_observed_now`."""
    # Read as a SYNTAX TREE, not as text. A substring check fires on the
    # docstring that explains the rule and misses `getattr(date, "today")()`
    # entirely — a false invariant hides defects rather than finding them.
    tree = ast.parse(textwrap.dedent(inspect.getsource(bc.completeness)))
    clocks = {"today", "now", "utcnow", "time", "monotonic"}
    called = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            name = (fn.attr if isinstance(fn, ast.Attribute)
                    else fn.id if isinstance(fn, ast.Name) else "")
            if name in clocks:
                called.add(name)
            if name == "getattr" and len(node.args) > 1 and isinstance(
                    node.args[1], ast.Constant) and                     node.args[1].value in clocks:
                called.add(str(node.args[1].value))
    assert not called, (
        f"the decision path calls {sorted(called)}; the same inputs would "
        "give different answers at different times")
    bars = _daily(10, dt.date(2026, 9, 16))
    a = bc.completeness(bars, observed_at="2026-09-16T18:00:00+00:00",
                        symbol="AMD.US", interval="1d", calendar=CAL)
    b = bc.completeness(bars, observed_at="2026-09-16T18:00:00+00:00",
                        symbol="AMD.US", interval="1d", calendar=CAL)
    assert a == b


def test_the_measurement_and_the_break_test_artifacts_are_on_disk():
    """Station 1 and station 6 leave artifacts, and the row cites them."""
    for name in ("measure_barclose.json", "mc_barclose.json"):
        path = REPO / "artifacts" / name
        assert path.exists(), f"{name} is cited by the L04 row and absent"
        json.loads(path.read_text(encoding="utf-8"))


def test_the_break_test_went_green_with_every_plant_red():
    data = json.loads((REPO / "artifacts" / "mc_barclose.json").read_text(
        encoding="utf-8"))
    assert data["verdict"] == "GREEN"
    assert all(v["pass"] for v in data["invariants"].values())
    assert all(v["RED"] for v in data["plants"].values()), (
        "a plant that stays green is a plant no invariant can see")
