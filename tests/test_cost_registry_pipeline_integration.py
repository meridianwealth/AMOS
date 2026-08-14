"""End-to-end: 80.0 bps round trip out of the real RuntimePipeline.

This is Milestone 4's working criterion and, as far as the suite goes, a
first: before this file, no test exercised Apex's real cost path at all —
every pipeline test used a FakePipeline or a stub, which is how R-002 went
uncovered for as long as it did.

R-002 was two disconnected cost sources: `config/system.yaml`'s measured
`round_trip_cost_bps: 80.0`, consumed only by research/backtest, and
`CostModel`/`FeeEngine`'s `maker_like` default resolving Kraken to 50bps
round trip on the live path. The assertion these tests share is that both
paths now read the same number, and that the number is the measured one.
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.config import get_cost_config, load_yaml
from adaptive_apex.alpha.ema_regime_v3 import EmaRegimeV3
from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from tests.series_fixtures import write_provenance
from adaptive_apex.replay.replay_runner import ReplayRunner
from adaptive_apex.runtime.pipeline import RuntimePipeline

# The round trip that applied 2026-05-31 .. 2026-07-31 (40 bps/side).
MEASURED_ROUND_TRIP_BPS = 80.0
# The round trip that applies from 2026-07-31 onward (80 bps/side). Kraken's
# taker fee doubled; both figures are correct for their own period, and the
# registry carries both — see cost_registry.py and STRATEGY_HISTORY.md §29.
CURRENT_ROUND_TRIP_BPS = 160.0
# A date inside the current (v2) schedule.
_CURRENT_TS = "2026-08-05T08:00:00Z"

# 2026-06-01T00:00:00Z — inside the Kraken schedule's effective window.
_EPOCH_AFTER_SCHEDULE = 1_780_272_000.0


def _instrument() -> InstrumentSpec:
    return InstrumentSpec(
        symbol="BTC-USD",
        asset_class="crypto",
        instrument_type="spot",
        venue="kraken",
        sharia_approved=True,
    )


def _market_event(ts: str = "2026-06-15T08:00:00Z") -> dict:
    return {
        "ts": ts,
        "symbol": "BTC-USD",
        "venue": "kraken",
        "liquidity_role": "taker",
        "close_d": 105.0,
        "ema_50_d": 100.0,
        "ema_200_d": 92.0,
        "adx_14_d": 38.0,
        "atr_20_d": 2.5,
        "close_4h": 111.0,
        "highest_high_20_4h": 100.0,
        "atr_20_4h": 1.2,
        "true_range_4h": 1.8,
        "volume_4h": 1800.0,
        "volume_sma_20_4h": 900.0,
        "spread_bps": 6.0,
        "slippage_bps": 3.0,
    }


def test_real_pipeline_resolves_exactly_the_measured_round_trip():
    result = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=_market_event()
    )

    assert result.cost.round_trip_cost_bps == MEASURED_ROUND_TRIP_BPS
    assert result.cost.entry_cost_bps == 40.0
    assert result.cost.exit_cost_bps == 40.0
    assert result.cost.fees_bps == 40.0
    assert result.cost.liquidity_role == "taker"


def test_the_live_path_and_the_research_path_now_read_the_same_number():
    """The whole of R-002 in one assertion.

    Evaluated on a CURRENT-dated event. R-002 was two sources disagreeing
    about the same cost at the same time; the invariant that matters is that
    a decision made today prices identically on both paths.

    KNOWN STRUCTURAL LIMITATION, made explicit rather than left implicit:
    `config/system.yaml`'s `round_trip_cost_bps` is a single UNDATED scalar,
    while the registry is bitemporal. Now that Kraken's fee has actually
    changed once, the scalar can only ever match the CURRENT schedule — it
    structurally cannot express "80 before 2026-07-31, 160 after". The
    following test pins that mismatch so it stays visible.
    """
    canonical = get_cost_config(load_yaml("config/system.yaml"))["round_trip_cost_bps"]

    resolved = (
        RuntimePipeline()
        .process_market_event(
            instrument=_instrument(), market_event=_market_event(ts=_CURRENT_TS)
        )
        .cost.round_trip_cost_bps
    )

    assert canonical == CURRENT_ROUND_TRIP_BPS
    assert resolved == canonical


def test_the_undated_config_scalar_cannot_match_a_superseded_schedule():
    """Guard on the limitation named above, not an endorsement of it.

    A June-dated decision correctly resolves to the 80bps round trip that
    actually applied then, which no longer equals the undated config scalar
    (160). That divergence is the registry being RIGHT and the scalar being
    date-blind — not a resurgence of R-002. If the config scalar is ever made
    date-aware, this test should start failing and be retired deliberately.
    """
    canonical = get_cost_config(load_yaml("config/system.yaml"))["round_trip_cost_bps"]

    historical = (
        RuntimePipeline()
        .process_market_event(
            instrument=_instrument(), market_event=_market_event(ts="2026-06-15T08:00:00Z")
        )
        .cost.round_trip_cost_bps
    )

    assert historical == MEASURED_ROUND_TRIP_BPS
    assert canonical != historical


def test_kraken_cost_resolves_by_date_across_the_fee_change():
    """Kraken's taker fee genuinely doubled on 2026-07-31. A dated lookup
    must return the fee that applied THEN — rule 2 of the registry's own
    contract — not the newest figure applied retroactively."""
    pipeline = RuntimePipeline()

    before = pipeline.process_market_event(
        instrument=_instrument(), market_event=_market_event(ts="2026-07-30T08:00:00Z")
    ).cost
    on_change = pipeline.process_market_event(
        instrument=_instrument(), market_event=_market_event(ts="2026-07-31T08:00:00Z")
    ).cost
    after = pipeline.process_market_event(
        instrument=_instrument(), market_event=_market_event(ts=_CURRENT_TS)
    ).cost

    assert before.round_trip_cost_bps == MEASURED_ROUND_TRIP_BPS   # 40/side
    assert before.schedule_version == "1"
    # The change date itself belongs to the NEW schedule (effective_to is
    # exclusive, effective_from inclusive) — no gap, no overlap.
    assert on_change.round_trip_cost_bps == CURRENT_ROUND_TRIP_BPS  # 80/side
    assert on_change.schedule_version == "2"
    assert after.round_trip_cost_bps == CURRENT_ROUND_TRIP_BPS
    assert after.entry_cost_bps == 80.0
    assert after.exit_cost_bps == 80.0
    assert after.liquidity_role == "taker"


def test_a_market_event_claiming_maker_cannot_lower_the_resolved_cost():
    """The specific mechanism R-002 travelled by: a caller-supplied
    `liquidity_role` of `maker_like` resolved Kraken to 25bps/side. The field
    still exists on the event — other consumers read it — but the cost path
    no longer looks at it."""
    event = _market_event()
    event["liquidity_role"] = "maker_like"

    result = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=event
    )

    assert result.cost.round_trip_cost_bps == MEASURED_ROUND_TRIP_BPS
    assert result.cost.liquidity_role == "taker"


def test_a_wider_spread_on_the_event_does_not_change_the_resolved_cost():
    """Cost now comes from the schedule, not from the market event. The
    schedule prices commission only and says so in its stated gaps — that is
    a disclosed limitation, and it is why this assertion is worth pinning."""
    narrow = _market_event()
    narrow["spread_bps"] = 1.0
    wide = _market_event()
    wide["spread_bps"] = 60.0

    # SEPARATE PIPELINES, added 2026-08-06 (open item #47). The ingest gate
    # holds per-symbol feed history, and these two events deliberately carry
    # the SAME timestamp — feeding both to one pipeline is a repeated bar,
    # which the gate now correctly refuses as a frozen feed. Two observers
    # each seeing one event is what this test actually means; one observer
    # seeing the same bar twice was an artefact of it never being checked.
    a = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=narrow)
    b = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=wide)

    assert a.cost.round_trip_cost_bps == b.cost.round_trip_cost_bps == 80.0
    assert any("not separately measured" in e for e in a.cost.exclusions)


def test_the_run_record_carries_the_schedule_that_produced_the_figure():
    result = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=_market_event()
    )

    assert result.cost_resolved_bps == MEASURED_ROUND_TRIP_BPS
    assert result.schedule_effective_from == "2026-05-31"
    assert result.schedule_recorded_at == "2026-05-31"
    assert result.cost_components["BUY"]["commission"]["bps"] == 40.0
    assert result.cost_components["SELL_TO_CLOSE"]["commission"]["bps"] == 40.0


def test_replay_end_to_end_prices_every_bar_at_the_measured_cost(tmp_path):
    """CSVReplayAdapter -> ReplayRunner -> RuntimePipeline, no stubs.

    Before this milestone the replay path priced at venue "replay", which was
    not a venue, fell through to FeeEngine's paper_default and produced a
    20bps round trip — R-002 living in the backtest path.
    """
    csv_path = tmp_path / "bars.csv"
    lines = ["ts,open,high,low,close,volume"]
    for i in range(60):
        price = 30_000.0 + 200.0 * math.sin(i / 9.0) + i * 12.0
        lines.append(
            f"{_EPOCH_AFTER_SCHEDULE + i * 86_400},{price * 0.995:.2f},"
            f"{price * 1.01:.2f},{price * 0.99:.2f},{price:.2f},{1000.0 + i:.2f}"
        )
    csv_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Daily bars — the loop above spaces them 86_400s apart — so the sidecar
    # declares 86_400 and R-TB-1's cross-check confirms it against the file
    # this test just wrote.
    write_provenance(csv_path, bar_interval_seconds=86_400)

    # A DAILY series feeds a DAILY model. The pipeline's default,
    # trend_breakout_v1, reads `features.h4`, which this single daily series
    # cannot honestly supply — before 2026-08-14 it appeared to, because the
    # replay path wrote the `_4h` family from these same daily bars. With that
    # fabrication removed, asking for h4 here raises ResolutionAbsent naming
    # the resolution. What this test asserts — that every bar reaching the
    # cost stage is priced at the measured schedule — is unchanged by the
    # model; it only needs one this data can feed.
    results = ReplayRunner(
        replay_adapter=CSVReplayAdapter(str(csv_path)),
        pipeline=RuntimePipeline(alpha_model=EmaRegimeV3()),
    ).run()

    assert len(results) == 60

    costs = [
        r["decision"]["cost"]["round_trip_cost_bps"]
        for r in results
        if r["decision"].get("cost")
    ]
    assert costs, "no bar reached the cost stage"
    assert set(costs) == {MEASURED_ROUND_TRIP_BPS}


def test_economics_gates_against_the_resolved_cost_not_a_default():
    result = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=_market_event()
    )

    assert result.economics is not None
    assert result.economics.expected_net_edge_bps == pytest.approx(
        result.alpha.gross_edge_bps - MEASURED_ROUND_TRIP_BPS
    )
