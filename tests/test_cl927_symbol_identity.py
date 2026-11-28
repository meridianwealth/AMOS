"""F205 / CL-927 and CL-929: the SYMBOL half of the pipeline's identity
check, and the replay entry point that could not run.

CL-927. `RuntimePipeline.process_market_event` read two symbols and never
compared them. Cost and compliance resolved on `instrument.symbol`; source
health, the halt register, the sizing increments and every result read the
market event's. CL-800 closed the venue half at stage VENUE_IDENTITY; this is
the same guard on the symbol, at stage SYMBOL_IDENTITY, right after it.

CL-929. `adaptive_apex/run_replay.py` passed `venue="replay"` beside
`ReplayRunner`'s default kraken instrument: every bar raised at the session
gate before CL-800 and was refused at VENUE_IDENTITY after it.

Research: research/R-CL800-venue-identity.md (Differential G-c, and the
sections dated 2026-11-20).
"""
from __future__ import annotations

from datetime import date

import pytest

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.pipeline import RuntimePipeline
from tests.series_fixtures import write_provenance


def _spec(symbol="BTC-USD", venue="kraken") -> InstrumentSpec:
    return InstrumentSpec(symbol=symbol, asset_class="crypto",
                          instrument_type="spot", venue=venue,
                          sharia_approved=True)


def _event(symbol="BTC-USD", **overrides) -> dict:
    event = {
        "ts": "2026-06-15T08:00:00Z", "symbol": symbol, "venue": "kraken",
        "liquidity_role": "taker", "fees_bps": 10.0, "close_d": 105.0,
        "ema_50_d": 100.0, "ema_200_d": 92.0, "adx_14_d": 38.0,
        "atr_20_d": 2.5, "close_4h": 111.0, "highest_high_20_4h": 100.0,
        "atr_20_4h": 1.2, "true_range_4h": 1.8, "volume_4h": 1800.0,
        "volume_sma_20_4h": 900.0, "spread_bps": 6.0, "slippage_bps": 3.0,
    }
    event.update(overrides)
    return event


def _refused(result, spec_symbol, event_symbol):
    assert result.stage == "SYMBOL_IDENTITY"
    assert result.status == "SKIPPED"
    assert result.decision.action == "NO_TRADE"
    assert result.decision.reasons == (
        f"SYMBOL_IDENTITY:spec={spec_symbol}:event={event_symbol}",)
    assert result.compliance is None
    assert result.cost is None
    assert result.session_state is None
    assert result.intent is None


# ------------------------------------------------------------ CL-927 plants


def test_plant_a_disagreeing_symbol_pair_is_refused_naming_both():
    """Before the guard this pair ran: BTC-USD was judged and priced, and
    ETH-USD's source health and halt state were read and recorded."""
    result = RuntimePipeline().process_market_event(
        instrument=_spec("BTC-USD"), market_event=_event("ETH-USD"))
    _refused(result, "BTC-USD", "ETH-USD")


def test_plant_a_case_only_symbol_difference_is_refused_not_folded():
    result = RuntimePipeline().process_market_event(
        instrument=_spec("BTC-USD"), market_event=_event("btc-usd"))
    _refused(result, "BTC-USD", "btc-usd")


def test_plant_a_missing_event_symbol_is_refused():
    event = _event()
    del event["symbol"]
    result = RuntimePipeline().process_market_event(
        instrument=_spec("BTC-USD"), market_event=event)
    _refused(result, "BTC-USD", None)


@pytest.mark.parametrize("empty", ["", None])
def test_plant_an_empty_symbol_on_both_sides_is_not_agreement(empty):
    result = RuntimePipeline().process_market_event(
        instrument=_spec(empty), market_event=_event(empty))
    _refused(result, empty, empty)


def test_plant_the_refusal_records_the_event_it_was_handed():
    result = RuntimePipeline().process_market_event(
        instrument=_spec("BTC-USD"), market_event=_event("ETH-USD"))
    assert result.stage == "SYMBOL_IDENTITY"
    assert result.symbol == "ETH-USD" and result.venue == "kraken"


def test_plant_a_pair_wrong_on_both_halves_names_the_venue_first():
    """One refusal, at the first identity stage; the order is fixed so the
    same pair always records the same reason."""
    result = RuntimePipeline().process_market_event(
        instrument=_spec("BTC-USD", venue="ibkr"),
        market_event=_event("ETH-USD"))
    assert result.stage == "VENUE_IDENTITY"
    assert result.decision.reasons == (
        "VENUE_IDENTITY:spec=ibkr:event=kraken",)


# ------------------------------------------------------------- CL-927 twins


def test_twin_an_agreeing_pair_is_not_refused_at_either_identity_stage():
    result = RuntimePipeline().process_market_event(
        instrument=_spec(), market_event=_event())
    assert result.stage not in ("VENUE_IDENTITY", "SYMBOL_IDENTITY")
    assert result.symbol == "BTC-USD"
    assert result.compliance is not None


def test_twin_an_agreeing_pair_still_reaches_the_cost_registry():
    from adaptive_apex.execution.cost_registry import CostScheduleAbsent

    isus = InstrumentSpec(symbol="ISUS", asset_class="equity",
                          instrument_type="etf", venue="ibkr",
                          sharia_approved=True)
    june = _event("ISUS", venue="ibkr", ts="2026-06-15T14:00:00Z")
    with pytest.raises(CostScheduleAbsent):
        RuntimePipeline(screening_as_of=date(2026, 8, 6)).process_market_event(
            instrument=isus, market_event=june)


# ------------------------------------------------------------------- CL-929


def _bars(tmp_path, **provenance):
    csv_path = tmp_path / "bars.csv"
    csv_path.write_text(
        "ts,open,high,low,close,volume\n"
        # 2026-06-15T08:00Z onward, 4h apart: after BTC-USD's screening
        # date, so the replay is judged and not refused as not yet assessed.
        "1781510400,100,110,90,105,10\n"
        "1781524800,105,115,100,112,12\n"
        "1781539200,112,120,111,118,15\n",
        encoding="utf-8",
    )
    write_provenance(csv_path, **provenance)
    return csv_path


def test_plant_the_replay_entry_point_hands_the_pipeline_an_agreeing_pair(
        tmp_path, monkeypatch):
    """`run_replay.main` passed `venue="replay"`: no calendar registers it and
    no instrument sits at it, so every bar raised `SessionCalendarMisuse`
    before CL-800 and was refused at VENUE_IDENTITY after it.

    What is asserted is the pair the entry point hands over and that neither
    identity stage nor the session gate stops it. Where a one-series replay
    ends after that (the default alpha asks for a resolution a single series
    does not carry, and is refused by `contracts/resolution.py`) belongs to
    another owner and is not pinned here.
    """
    from adaptive_apex import run_replay
    from adaptive_apex.runtime.session_calendar import SessionCalendarMisuse

    seen, ends = [], []
    real = RuntimePipeline.process_market_event

    def recording(self, instrument, market_event):
        seen.append((instrument.venue, market_event.get("venue"),
                     instrument.symbol, market_event.get("symbol")))
        try:
            result = real(self, instrument, market_event)
        except Exception as exc:
            ends.append(type(exc))
            raise
        ends.append(result.stage)
        return result

    monkeypatch.setattr(RuntimePipeline, "process_market_event", recording)
    monkeypatch.setattr(
        "sys.argv", ["run_replay", "--csv", str(_bars(tmp_path))])
    try:
        run_replay.main()
    except Exception:
        pass

    assert seen, "the entry point never reached the pipeline"
    assert all(sv == ev == "kraken" and ss == es == "BTC-USD"
               for sv, ev, ss, es in seen)
    assert not {"VENUE_IDENTITY", "SYMBOL_IDENTITY", "SESSION",
                SessionCalendarMisuse} & set(ends)


def test_plant_the_runners_default_instrument_takes_the_adapters_venue(
        tmp_path):
    from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
    from adaptive_apex.replay.replay_runner import ReplayRunner

    adapter = CSVReplayAdapter(str(_bars(tmp_path, venue="ibkr")))
    runner = ReplayRunner(replay_adapter=adapter, pipeline=object())
    assert runner.instrument.venue == "ibkr"
    own = _spec(venue="kraken")
    assert ReplayRunner(replay_adapter=adapter, pipeline=object(),
                        instrument=own).instrument is own


def test_twin_a_replay_of_another_symbol_under_the_default_is_refused(
        tmp_path):
    """The default instrument is BTC-USD. A sidecar that declares another
    symbol is not silently replayed as BTC-USD: every bar is refused and the
    caller must pass the instrument it means."""
    from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
    from adaptive_apex.replay.replay_runner import ReplayRunner

    adapter = CSVReplayAdapter(str(_bars(tmp_path, symbol="ETH-USD")))
    results = ReplayRunner(replay_adapter=adapter).run()
    assert len(results) == 3
    assert {r["stage"] for r in results} == {"SYMBOL_IDENTITY"}
