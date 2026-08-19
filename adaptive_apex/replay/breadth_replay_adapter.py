"""
adaptive_apex/replay/breadth_replay_adapter.py

Replay plumbing for S023 (Zweig Breadth Thrust) — the first strategy in
this codebase whose signal is a cross-sectional statistic (advance/decline
breadth across the S&P 500) rather than something derived from the traded
instrument's own OHLC. `CSVReplayAdapter`/`ReplayMarketEvent`
(csv_replay_adapter.py) have no room for that extra channel, and
`StrategyTester._event_to_market_event()` is a fixed private method, so
this is a small, additive extension alongside them, not a modification —
existing strategies' replay path is untouched.
"""

from __future__ import annotations

import csv
from datetime import date, datetime, timezone
from dataclasses import dataclass
from pathlib import Path

from adaptive_apex.execution.cost_model import CostModel
from adaptive_apex.execution.cost_registry import (
    CostRegistry,
    CostSchedule,
    isus_ibkr_interim,
    kraken_btc_usd_spot_taker,
)
from adaptive_apex.series.provenance import ResolutionMismatch, load_and_verify
from adaptive_apex.strategy_testing.t1_strategy_tester import StrategyTester


class OHLCInvalid(ValueError):
    """A bar's close lies outside its own [low, high].

    Added 2026-08-18 with the one-basis repair. **No OHLC validity check
    existed anywhere in the estate**, which is why an adjusted close sitting
    ~13% below the day's raw low travelled all the way into ATR, the 20-bar
    breakout window and the exit logic without anything objecting.

    Raised rather than clamped or skipped: a bar that violates this is not a
    slightly-wrong bar, it is two price series merged into one row, and the
    only honest thing to do with it is refuse it.
    """


@dataclass
class BreadthMarketEvent:
    symbol: str
    venue: str
    ts: float
    open: float
    high: float
    low: float
    close: float
    volume: float
    price: float
    breadth_advance_pct: float


def _date_to_epoch(date_str: str) -> float:
    return datetime.strptime(date_str, "%Y-%m-%d").replace(
        tzinfo=timezone.utc
    ).timestamp()


class ISUSBreadthReplayAdapter:
    """Merges ISUS's own daily OHLCV with the precomputed S&P 500 breadth
    series by date, inner-joined (a date must have both an ISUS bar and a
    breadth reading to produce an event) — sorted ascending by date so
    StrategyTester's sequential, stateful processing (both its own
    position bookkeeping and BreadthThrustModel's rolling window) sees
    events in true chronological order.
    """

    def __init__(
        self,
        isus_csv_path: str,
        breadth_csv_path: str,
        symbol: str = "ISUS",
        venue: str = "ibkr",
    ):
        self.isus_csv_path = Path(isus_csv_path)
        self.breadth_csv_path = Path(breadth_csv_path)
        self.symbol = symbol
        self.venue = venue

        if not self.isus_csv_path.exists():
            raise FileNotFoundError(f"ISUS CSV not found: {self.isus_csv_path}")
        if not self.breadth_csv_path.exists():
            raise FileNotFoundError(f"Breadth CSV not found: {self.breadth_csv_path}")

        # R-TB-1: BOTH series declare and are checked. The breadth series is
        # not a second RESOLUTION — it is a second CHANNEL at the same one, so
        # it cannot go in a SeriesSet keyed by resolution alongside ISUS. It is
        # verified in its own right anyway, because `breadth_advance_pct_d`
        # asserts a daily suffix and that suffix must be backed by something.
        #
        # Both series carry weekends: their spacings are {1, 2, 3, 4, 5} days
        # and the modal-plus-whole-multiple rule passes them, where an
        # all-spacings-equal rule would refuse ~600 of 2911 bars — the
        # `_baseline_spacing` incident's exact shape.
        self.provenance, self.verification = load_and_verify(self.isus_csv_path)
        self.breadth_provenance, self.breadth_verification = load_and_verify(
            self.breadth_csv_path)

        if self.breadth_provenance.resolution != self.provenance.resolution:
            raise ResolutionMismatch(
                f"ISUS bars are {self.provenance.resolution} but the breadth "
                f"series is {self.breadth_provenance.resolution}. This adapter "
                "joins them bar-for-bar by date, which is only sound at one "
                "shared resolution; joining across resolutions is a "
                "cross-timeframe alignment question and has its own rule "
                "(series/alignment.py), not a silent merge.")

    @property
    def resolution(self) -> str:
        """The verified resolution of the traded series. What makes the `_d`
        suffix on this path a claim its source supports."""
        return self.provenance.resolution

    @property
    def field_suffix(self) -> str:
        return self.provenance.field_suffix

    def _load_breadth(self) -> dict[str, float]:
        breadth_by_date = {}
        with self.breadth_csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                breadth_by_date[row["date"]] = float(row["ratio_ema10"])
        return breadth_by_date

    def iter_market_events(self):
        breadth_by_date = self._load_breadth()

        with self.isus_csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))

        rows.sort(key=lambda r: r["date"])

        skipped_no_breadth = 0
        for row in rows:
            date_str = row["date"]
            breadth = breadth_by_date.get(date_str)
            if breadth is None:
                skipped_no_breadth += 1
                continue

            # GBX (pence) -> GBP: EODHD prices ISUS in pence (confirmed live,
            # STRATEGY_HISTORY.md SS23/24), not GBP despite the contract's
            # own currency field saying GBP.
            # ONE BASIS, APPLIED TO ALL FOUR FIELDS. Ruled 2026-08-18.
            #
            # ~~`close = float(row["adjusted_close"]) / 100.0`~~ — this took
            # OHL from RAW and close from ADJUSTED, and the two are different
            # series. Measured on this file: **2702 of 2928 bars (92.3%)
            # carried a close outside their own day's high-low range.** Raw
            # close violates it zero times.
            #
            # WHY RAW AND NOT ADJUSTED: §18 requires replay and paper to stand
            # as separate evidence and REQ-008 keeps the tiers distinct, so a
            # replay must price what a venue actually quoted. An adjusted
            # price is a reference series no venue ever quoted — and applying
            # costs to a number that never traded is the estate's own
            # recurring objection (`sizing.py:177`).
            #
            # WHAT IT COST: `ReplayFeatureEnricher` consumes `high`/`low` for
            # ATR and the 20-bar breakout, and nothing anywhere validated that
            # close lay inside [low, high]. With a close ~13% below the day's
            # low, several S023 entries tripped the +1200bps take-profit ON
            # THE ENTRY BAR, before the market moved. See the dated strike in
            # STRATEGY_HISTORY.md: 16 trades / 93.8% / 15,784.4 bps net on the
            # mixed basis against 8 / 62.5% / 425.4 bps on consistent raw —
            # an overstatement of roughly 37x.
            #
            # Entries are NOT affected: `breadth_thrust_v1.forecast()` reads
            # only the S&P breadth ratio, never ISUS's own price.
            open_ = float(row["open"]) / 100.0
            high = float(row["high"]) / 100.0
            low = float(row["low"]) / 100.0
            close = float(row["close"]) / 100.0

            # THE CHECK WHOSE ABSENCE LET THE DEFECT LIVE.
            # Cheap, and it fires on the bar rather than on a downstream
            # symptom: an out-of-range close reaches ATR, the breakout window
            # and the exit logic before anything looks wrong.
            if not (low <= close <= high):
                raise OHLCInvalid(
                    f"{date_str}: close {close} lies outside [low {low}, "
                    f"high {high}]. A bar whose close never traded inside its "
                    "own range is two price series merged, not one bar — "
                    "which is exactly how the adjusted/raw mix survived.")

            yield BreadthMarketEvent(
                symbol=self.symbol,
                venue=self.venue,
                ts=_date_to_epoch(date_str),
                open=open_,
                high=high,
                low=low,
                close=close,
                volume=float(row["volume"] or 0.0),
                price=close,
                breadth_advance_pct=breadth,
            )

        self.skipped_no_breadth = skipped_no_breadth


def build_backtest_cost_model(backtest_start: date) -> CostModel:
    """A cost registry scoped to this backtest only — NOT build_default_
    registry(). ISUS_IBKR_INTERIM_UNMEASURED (cost_registry.py) is
    correctly, deliberately effective only from 2026-07-31 onward (real
    governance-dated PIT integrity: a live decision on an earlier date
    must not resolve against a schedule not yet recorded). A historical
    backtest going back to `backtest_start` needs the SAME componentized
    figure (5bps commission + 20bps spread placeholder) modeled as having
    applied throughout the backtest window — a research/counterfactual
    assumption, not a claim this fee structure was actually in effect on
    any historical date. Same treatment config/system.yaml's
    round_trip_cost_bps gets ("Round-trip transaction cost ASSUMPTION for
    research/calibration"). Effective_to is capped at the real interim
    schedule's own effective_from (2026-07-31) so the two never overlap
    in the same registry — not that this registry ever holds both; this
    keeps the boundary correct if it ever did.
    """
    live_schedule = isus_ibkr_interim()
    backtest_schedule = CostSchedule(
        schedule_id="ISUS_IBKR_BACKTEST_ASSUMPTION",
        version="1",
        venue=live_schedule.venue,
        account_class=live_schedule.account_class,
        instrument_id=live_schedule.instrument_id,
        liquidity_role=live_schedule.liquidity_role,
        effective_from=backtest_start,
        effective_to=live_schedule.effective_from,
        recorded_at=backtest_start,
        commission_bps=live_schedule.commission_bps,
        commission_flat_usd=live_schedule.commission_flat_usd,
        spread_bps=live_schedule.spread_bps,
        spread_spread_bps=live_schedule.spread_spread_bps,
        slippage_bps=live_schedule.slippage_bps,
        slippage_spread_bps=live_schedule.slippage_spread_bps,
        impact_coefficient=live_schedule.impact_coefficient,
        transaction_tax_bps=live_schedule.transaction_tax_bps,
        fx_conversion_bps=live_schedule.fx_conversion_bps,
        custody_annual_bps=live_schedule.custody_annual_bps,
        typical_hold_days=live_schedule.typical_hold_days,
        stated_gaps=live_schedule.stated_gaps + (
            "BACKTEST-ONLY schedule: models the same 25bps/side assumption "
            "as ISUS_IBKR_INTERIM_UNMEASURED as having applied since "
            f"{backtest_start.isoformat()}, for backtest/research purposes "
            "only. Does NOT assert this fee structure was actually in "
            "effect at IBKR/CapTrader on any historical date before "
            "2026-07-31 — never registered in build_default_registry(), "
            "only in this backtest's own scoped CostRegistry.",
        ),
    )
    registry = CostRegistry()
    registry.register(kraken_btc_usd_spot_taker())
    registry.register(backtest_schedule)
    # The real, governance-dated interim schedule covers [2026-07-31, ...)
    # seamlessly where the backtest-only schedule above leaves off —
    # without this, any event dated on/after 2026-07-31 (i.e. the tail end
    # of a backtest running up to "today") would hit CostScheduleAbsent.
    registry.register(live_schedule)
    return CostModel(registry=registry)


ISUS_SPREAD_BPS = 20.0  # matches Decision 2's cost-schedule spread estimate


class BreadthAwareStrategyTester(StrategyTester):
    """StrategyTester, extended to carry breadth_advance_pct_d through to
    the FeatureBundle. Everything else (position/trade bookkeeping, cost
    registry consumption, kernel/economics gating) is the real, unmodified
    StrategyTester — this only adds two things:

    1. breadth_advance_pct_d's passthrough.
    2. Setting execution spread_bps to ISUS_SPREAD_BPS. ReplayFeatureEnricher
       defaults spread_bps to 5.0 (Kraken-like) when an event doesn't carry
       one — that default is a DIFFERENT, disconnected number from the cost
       registry's own spread assumption (execution/cost_registry.py's
       isus_ibkr_interim(), 20bps). Without this, the Kernel's EQS/
       tradeability gate would be evaluating ISUS's tradeability against a
       spread five times tighter than what its own cost schedule assumes —
       exactly the kind of disconnected-cost-source problem R-002 exists to
       prevent, just in the execution-feature layer instead of the cost
       layer. Setting both to the same 20bps keeps the backtest internally
       honest about what spread it's actually modeling.
    """

    def _event_to_market_event(self, event) -> dict:
        # R-BV-1 WARNING BLOCK RETIRED HERE 2026-08-14, both §35 conjuncts met.
        # `breadth_advance_pct_d`'s `_d` suffix was previously a claim nothing
        # backed. It is now backed: `sp500_breadth_daily.csv` carries its own
        # provenance sidecar declaring 86400s bars, cross-checked against its
        # own spacing at construction, and the adapter refuses if that
        # resolution differs from the traded series' (R-TB-1).
        # **The invalidity of runs already made is not retired.** S023 was
        # unaffected by R-BV-1 in the first place (D-1), so nothing changes
        # for it either way.
        market_event = super()._event_to_market_event(event)
        market_event["breadth_advance_pct_d"] = float(event.breadth_advance_pct)
        market_event["spread_bps"] = ISUS_SPREAD_BPS
        return market_event
