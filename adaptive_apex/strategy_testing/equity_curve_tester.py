"""
adaptive_apex/strategy_testing/equity_curve_tester.py

Equity-curve evaluator for long/cash allocation strategies (regime models).

NOT the right tool for trade-by-trade entry/exit strategies (use T1 for those).
This tool is for strategies where the signal is: "be LONG the asset" or "be FLAT
(cash)" — evaluated on the equity curve vs buy-and-hold.

Primary metric: return / max-drawdown ratio, net of measured transaction cost.
Secondary metric: total net return.

Beating zero is not the bar. Beating B&H on return-per-maxDD is.

Usage:
    from adaptive_apex.strategy_testing.equity_curve_tester import EquityCurveTester
    from adaptive_apex.research.bar_data import Bar

    tester = EquityCurveTester(model=EmaRegimeV3(), round_trip_cost_bps=80.0)
    result = tester.run(bars)
    print(result.format_report())
"""
from __future__ import annotations

from dataclasses import dataclass, field

from adaptive_apex.alpha.base import BaseAlphaModel
from adaptive_apex.features.combine import FeatureBundle
from adaptive_apex.features.daily import DailyFeatures
from adaptive_apex.features.h4 import H4Features
from adaptive_apex.features.execution import ExecutionFeatures
from adaptive_apex.research.bar_data import Bar


# ── EMA helper (local — avoids importing a private function from historical_features) ──

def _ema_series(values: list[float], period: int) -> list[float | None]:
    """
    True continuous EMA over the full series.

    Recursive (`EMA_t = close_t * k + EMA_{t-1} * (1 - k)`, k = 2/(period+1)),
    seeded once with the SMA of the first `period` closes. Defined (non-None)
    from index period-1 onward; earlier indices are None (insufficient history).

    This is a proper EMA: every prior bar contributes with exponentially
    decaying weight, and the average is never re-seeded mid-series. (An earlier
    implementation re-computed an EMA over only a trailing 200-bar window each
    step — neither a true EMA nor an SMA. Fixed.)
    """
    n = len(values)
    if n < period:
        raise ValueError(f"Need at least {period} values to seed EMA-{period}")
    k = 2.0 / (period + 1.0)
    series: list[float | None] = [None] * n
    seed = sum(values[:period]) / period
    series[period - 1] = seed
    ema = seed
    for i in range(period, n):
        ema = values[i] * k + ema * (1.0 - k)
        series[i] = ema
    return series


# ── Stub features for fields the regime model doesn't read ──────────────────

_H4_STUB = H4Features(
    close=0.0, highest_high_20=0.0, atr_20=0.0, true_range=0.0,
    volume=0.0, volume_sma_20=0.0, breakout_up=False, range_expansion=False,
    volume_confirmed=False, prev_high_available=False, breakout_distance_bps=0.0,
    zscore=0.0,
)

_EXEC_STUB = ExecutionFeatures(
    spread_bps=0.0, fees_bps=0.0, slippage_bps=0.0, eqs=100.0, tradeability_ok=True,
)


def _build_daily_features(close: float, ema_200: float) -> DailyFeatures:
    return DailyFeatures(
        close=close,
        ema_50=0.0,
        ema_200=ema_200,
        adx_14=0.0,
        atr_20=0.0,
        atr_pct=0.0,
        trend_up=close > ema_200,
        trend_strength=0.0,
    )


def _build_features(close: float, ema_200: float) -> FeatureBundle:
    return FeatureBundle(
        daily=_build_daily_features(close, ema_200),
        h4=_H4_STUB,
        execution=_EXEC_STUB,
    )


# ── Result dataclass ─────────────────────────────────────────────────────────

@dataclass
class EquityCurveResult:
    model_name: str
    symbol: str
    n_warmup_bars: int
    n_eval_bars: int
    n_switches: int
    one_way_cost_bps: float

    # Strategy stats (net of cost)
    strategy_total_return: float       # fractional, e.g. 0.25 = +25%
    strategy_max_dd: float             # fractional, always >= 0
    strategy_return_over_max_dd: float | None   # None if max_dd == 0

    # B&H stats (no cost)
    bh_total_return: float
    bh_max_dd: float
    bh_return_over_max_dd: float | None

    beats_bh_on_return: bool
    beats_bh_on_return_per_max_dd: bool

    # Time-in-market
    n_days_long: int = 0
    pct_time_long: float = 0.0

    # Trade prices (asset price at each entry / exit switch)
    avg_entry_price: float | None = None   # mean ETH price at FLAT->LONG transitions
    avg_exit_price: float | None = None    # mean ETH price at LONG->FLAT transitions

    equity_curve: list[float] = field(default_factory=list)
    bh_curve: list[float] = field(default_factory=list)

    def format_report(self, capital: float | None = None) -> str:
        lines = []
        a = lines.append
        a("=" * 60)
        a("EQUITY-CURVE BACKTEST  --  ALLOCATION STRATEGY")
        a("=" * 60)
        a(f"Model:          {self.model_name}")
        a(f"Symbol:         {self.symbol}")
        a(f"Warmup bars:    {self.n_warmup_bars}")
        a(f"Eval bars:      {self.n_eval_bars}")
        a(f"Cost (one-way): {self.one_way_cost_bps:.0f} bps")
        a(f"Switches:       {self.n_switches}  "
          f"({self.n_switches // 2} round-trips)")
        a(f"Time in market: {self.pct_time_long:.1%}  "
          f"({self.n_days_long} of {self.n_eval_bars} eval days LONG)")
        ep = f"${self.avg_entry_price:,.2f}" if self.avg_entry_price is not None else "n/a"
        xp = f"${self.avg_exit_price:,.2f}" if self.avg_exit_price is not None else "n/a"
        a(f"Avg entry price: {ep}  (avg ETH price at FLAT->LONG)")
        a(f"Avg exit price:  {xp}  (avg ETH price at LONG->FLAT)")
        a("")
        a("-- STRATEGY (net of cost) ---------------------------")
        a(f"  Total return:    {self.strategy_total_return:+.2%}")
        a(f"  Max drawdown:    {self.strategy_max_dd:.2%}")
        rmd = self.strategy_return_over_max_dd
        a(f"  Return/MaxDD:    {rmd:.3f}" if rmd is not None else "  Return/MaxDD:    n/a (no drawdown)")
        a("")
        a("-- BUY-AND-HOLD (no cost) ---------------------------")
        a(f"  Total return:    {self.bh_total_return:+.2%}")
        a(f"  Max drawdown:    {self.bh_max_dd:.2%}")
        bh_rmd = self.bh_return_over_max_dd
        a(f"  Return/MaxDD:    {bh_rmd:.3f}" if bh_rmd is not None else "  Return/MaxDD:    n/a (no drawdown)")

        if capital is not None and capital > 0:
            a("")
            a("-- DOLLAR FIGURES -----------------------------------")
            n_entries = self.n_switches // 2 or 1
            dollar_profit = capital * self.strategy_total_return
            bh_dollar_profit = capital * self.bh_total_return
            peak_exposure = capital          # always 100% in when LONG
            avg_daily_exposure = capital * self.pct_time_long
            worst_case_drawdown_dollars = capital * self.strategy_max_dd
            cost_per_switch = capital * (self.one_way_cost_bps / 10_000)
            a(f"  Starting capital:      ${capital:>12,.2f}")
            a(f"  Ending capital:        ${capital * (1 + self.strategy_total_return):>12,.2f}")
            a(f"  Strategy profit:       ${dollar_profit:>+12,.2f}")
            a(f"  B&H profit (same $):   ${bh_dollar_profit:>+12,.2f}")
            a(f"  Capital per entry:     ${peak_exposure:>12,.2f}  (100% deployed when LONG)")
            a(f"  Avg daily exposure:    ${avg_daily_exposure:>12,.2f}  ({self.pct_time_long:.1%} of capital)")
            a(f"  Worst drawdown:        ${worst_case_drawdown_dollars:>12,.2f}  ({self.strategy_max_dd:.1%} of capital)")
            a(f"  Cost per switch:       ${cost_per_switch:>12,.2f}  ({self.one_way_cost_bps:.0f} bps x capital)")
            a(f"  Total switches:        {self.n_switches}  (~${cost_per_switch * self.n_switches:,.2f} total friction)")

        a("")
        a("-- VERDICT ------------------------------------------")
        if self.beats_bh_on_return_per_max_dd:
            a("  BEATS B&H on return-per-max-drawdown")
        else:
            a("  LAGS B&H on return-per-max-drawdown  <-- FAIL")
        ret_label = "ahead" if self.beats_bh_on_return else "behind"
        a(f"  Total return:    {ret_label} B&H")
        if self.n_eval_bars < 252:
            a("  WARNING: fewer than 252 eval bars -- results unreliable")
        # BESIDE the verdict, never instead of it — §46.9: "reported adjacent
        # to the evaluation count and never in place of it".
        #
        # ~~The 252-bar line above was the nearest thing to a power statement
        # anywhere in the estate~~ — a bare literal with no effect size and no
        # alpha, so it could say "unreliable" but never "unreliable for
        # detecting WHAT". It is left standing; the block below is what
        # answers that question.
        a("")
        for line in self.detectability().lines():
            a(f"  {line}")
        a("=" * 60)
        return "\n".join(lines)

    def detectability(self, hypotheses: int = 1):
        """What a run of this length could have detected. **Not a verdict.**

        **DENOMINATED IN SWITCHES, NOT EVAL BARS**, and the distinction is the
        2026-08-19 ruling: observations are the occasions on which the model
        actually took a position, not the calendar it sat through. An
        allocation model has no closed trades, so `n_switches` is its nearest
        honest analogue — every switch is one decision the record can score.
        Using `n_eval_bars` would credit the model for every day it held a
        position it had already decided on.
        """
        from adaptive_apex.research.detectability import detectability

        return detectability(self.n_switches, hypotheses=hypotheses,
                             span_units="allocation switches")


# ── KC3 path-luck result ──────────────────────────────────────────────────────

@dataclass
class Kc3Result:
    """
    Result of the KC3 leave-one-crash-out path-luck check.

    The single contiguous FLAT episode during which B&H fell the most is
    removed by forcing LONG throughout it.  If Return/MaxDD drops below B&H
    after the removal, the edge depends on that one lucky miss: path-luck.
    """
    base_result: EquityCurveResult
    kc3_result: EquityCurveResult
    episode_start_date: str   # date of first FLAT bar in removed episode
    episode_end_date: str     # date of last FLAT bar in removed episode
    episode_n_days: int       # number of signal bars in the removed episode
    episode_crash_pct: float  # B&H return during episode (negative = crash avoided)
    passes_kc3: bool          # kc3_result Return/MaxDD still beats B&H

    def format_report(self) -> str:
        lines = []
        a = lines.append
        a("=" * 60)
        a("KC3 PATH-LUCK CHECK  --  leave-one-crash-out")
        a("=" * 60)
        a(f"Removed episode:  {self.episode_start_date} to {self.episode_end_date}")
        a(f"  Length:         {self.episode_n_days} days FLAT")
        a(f"  B&H during ep:  {self.episode_crash_pct:+.1%}  "
          "(negative = crash avoided)")
        a("")
        a("-- BASE (unmodified) --------------------------------")
        base_rmd = self.base_result.strategy_return_over_max_dd
        bh_rmd = self.base_result.bh_return_over_max_dd
        a(f"  Strategy Return/MaxDD: {base_rmd:.3f}"
          if base_rmd is not None else "  Strategy Return/MaxDD: n/a")
        a(f"  B&H Return/MaxDD:      {bh_rmd:.3f}"
          if bh_rmd is not None else "  B&H Return/MaxDD:      n/a")
        base_label = "BEATS B&H" if self.base_result.beats_bh_on_return_per_max_dd else "LAGS B&H"
        a(f"  Verdict:               {base_label}")
        a("")
        a("-- KC3 (forced LONG during removed episode) ---------")
        kc3_rmd = self.kc3_result.strategy_return_over_max_dd
        a(f"  Strategy Return/MaxDD: {kc3_rmd:.3f}"
          if kc3_rmd is not None else "  Strategy Return/MaxDD: n/a")
        a(f"  B&H Return/MaxDD:      {bh_rmd:.3f}"
          if bh_rmd is not None else "  B&H Return/MaxDD:      n/a")
        kc3_label = "BEATS B&H" if self.kc3_result.beats_bh_on_return_per_max_dd else "LAGS B&H"
        a(f"  Verdict:               {kc3_label}")
        a("")
        a("-- KC3 VERDICT --------------------------------------")
        if self.passes_kc3:
            a("  PASS -- edge survives removal of best crash-avoidance")
        else:
            a("  FAIL -- edge collapses when best episode removed")
            a("          PATH-LUCK: do NOT proceed with v3")
        a("=" * 60)
        return "\n".join(lines)


# ── Main evaluator ───────────────────────────────────────────────────────────

class EquityCurveTester:
    """
    Walk through daily bars and evaluate a long/cash allocation model.

    The model is called via forecast(FeatureBundle) at each bar.
    Only daily.close and daily.ema_200 are populated; all other features
    are stubbed to zero. The model must only read daily.close and daily.ema_200.

    Cost model: one-way cost = round_trip_cost_bps / 2. Applied to portfolio
    value on every state transition (FLAT->LONG or LONG->FLAT).

    Signal timing: decision at close of bar t determines position held during
    bar t+1. Return from bar t+1 = close[t+1] / close[t] - 1.
    """

    WARMUP_BARS = 200   # EMA-200 stabilization window

    def __init__(
        self,
        model: BaseAlphaModel,
        round_trip_cost_bps: float = 80.0,
        symbol: str = "UNKNOWN",
    ):
        self.model = model
        self.round_trip_cost_bps = round_trip_cost_bps
        self.one_way_cost = round_trip_cost_bps / 2.0 / 10000.0
        self.symbol = symbol

    def run(self, bars: list[Bar], _forced_long: set[int] | None = None) -> EquityCurveResult:
        if len(bars) < self.WARMUP_BARS + 2:
            raise ValueError(
                f"Need at least {self.WARMUP_BARS + 2} daily bars; got {len(bars)}."
            )

        closes = [b.close for b in bars]

        # Precompute the true continuous EMA-200 once over the full series.
        ema_200_series = _ema_series(closes, 200)

        strategy_equity = 1.0
        bh_equity = 1.0
        equity_curve: list[float] = [1.0]
        bh_curve: list[float] = [1.0]

        strategy_peak = 1.0
        strategy_max_dd = 0.0
        bh_peak = 1.0
        bh_max_dd = 0.0

        n_switches = 0
        n_days_long = 0
        entry_prices: list[float] = []
        exit_prices: list[float] = []
        prev_direction = "flat"

        for i in range(self.WARMUP_BARS, len(bars) - 1):
            # Signal from data known at end of bar i (close[i]).
            # True continuous EMA-200 through close[i] (precomputed above).
            ema_200 = ema_200_series[i]
            features = _build_features(closes[i], ema_200)
            direction = self.model.forecast(features).direction
            if _forced_long and i in _forced_long:
                direction = "long"

            # Return realized during bar i+1
            bar_return = closes[i + 1] / closes[i] - 1.0

            # Cost on transition; record asset price at each switch
            if direction != prev_direction:
                strategy_equity *= (1.0 - self.one_way_cost)
                n_switches += 1
                if direction == "long":
                    entry_prices.append(closes[i])
                else:
                    exit_prices.append(closes[i])
            prev_direction = direction

            # Strategy return
            if direction == "long":
                strategy_equity *= (1.0 + bar_return)
                n_days_long += 1

            # B&H return (always long, no cost)
            bh_equity *= (1.0 + bar_return)

            equity_curve.append(round(strategy_equity, 8))
            bh_curve.append(round(bh_equity, 8))

            # Track max drawdown
            if strategy_equity > strategy_peak:
                strategy_peak = strategy_equity
            dd = (strategy_peak - strategy_equity) / strategy_peak
            if dd > strategy_max_dd:
                strategy_max_dd = dd

            if bh_equity > bh_peak:
                bh_peak = bh_equity
            bh_dd = (bh_peak - bh_equity) / bh_peak
            if bh_dd > bh_max_dd:
                bh_max_dd = bh_dd

        strategy_total_return = strategy_equity - 1.0
        bh_total_return = bh_equity - 1.0

        s_rmd = (strategy_total_return / strategy_max_dd) if strategy_max_dd > 0.0 else None
        bh_rmd = (bh_total_return / bh_max_dd) if bh_max_dd > 0.0 else None
        n_eval = len(bars) - self.WARMUP_BARS - 1

        return EquityCurveResult(
            model_name=getattr(self.model, "MODEL_NAME", type(self.model).__name__),
            symbol=self.symbol,
            n_warmup_bars=self.WARMUP_BARS,
            n_eval_bars=n_eval,
            n_switches=n_switches,
            one_way_cost_bps=self.round_trip_cost_bps / 2.0,
            strategy_total_return=round(strategy_total_return, 6),
            strategy_max_dd=round(strategy_max_dd, 6),
            strategy_return_over_max_dd=round(s_rmd, 4) if s_rmd is not None else None,
            bh_total_return=round(bh_total_return, 6),
            bh_max_dd=round(bh_max_dd, 6),
            bh_return_over_max_dd=round(bh_rmd, 4) if bh_rmd is not None else None,
            beats_bh_on_return=strategy_total_return > bh_total_return,
            beats_bh_on_return_per_max_dd=(
                s_rmd is not None and bh_rmd is not None and s_rmd > bh_rmd
            ),
            n_days_long=n_days_long,
            pct_time_long=round(n_days_long / n_eval, 4) if n_eval > 0 else 0.0,
            avg_entry_price=round(sum(entry_prices) / len(entry_prices), 2) if entry_prices else None,
            avg_exit_price=round(sum(exit_prices) / len(exit_prices), 2) if exit_prices else None,
            equity_curve=equity_curve,
            bh_curve=bh_curve,
        )

    def kc3_check(self, bars: list[Bar]) -> Kc3Result:
        """
        KC3 path-luck check: leave-one-crash-out.

        Finds the single contiguous FLAT episode during which B&H fell the
        most (most negative compounded return).  Forces LONG during that
        episode and re-runs the full backtest.  If Return/MaxDD drops below
        B&H -> the strategy's edge depends on that one lucky miss -> kill it.
        """
        if len(bars) < self.WARMUP_BARS + 2:
            raise ValueError(
                f"Need at least {self.WARMUP_BARS + 2} daily bars; got {len(bars)}."
            )

        closes = [b.close for b in bars]
        ema_200_series = _ema_series(closes, 200)

        # Collect signal at each eval bar
        eval_signals: list[tuple[int, str]] = []
        for i in range(self.WARMUP_BARS, len(bars) - 1):
            ema = ema_200_series[i]
            features = _build_features(closes[i], ema)
            direction = self.model.forecast(features).direction
            eval_signals.append((i, direction))

        # Find contiguous FLAT episodes (bar_start, bar_end, crash_pct)
        flat_episodes: list[tuple[int, int, float]] = []
        k = 0
        while k < len(eval_signals):
            bar_idx, direction = eval_signals[k]
            if direction == "flat":
                start_k = k
                while k < len(eval_signals) and eval_signals[k][1] == "flat":
                    k += 1
                end_k = k - 1
                bar_start = eval_signals[start_k][0]
                bar_end = eval_signals[end_k][0]
                # Compounded B&H return while strategy is flat
                # (close[bar_start] = entry reference; close[bar_end+1] = exit reference)
                crash_pct = closes[bar_end + 1] / closes[bar_start] - 1.0
                flat_episodes.append((bar_start, bar_end, crash_pct))
            else:
                k += 1

        base_result = self.run(bars)

        if not flat_episodes:
            return Kc3Result(
                base_result=base_result,
                kc3_result=base_result,
                episode_start_date="n/a  (model never flat)",
                episode_end_date="n/a",
                episode_n_days=0,
                episode_crash_pct=0.0,
                passes_kc3=base_result.beats_bh_on_return_per_max_dd,
            )

        # Worst crash = most negative crash_pct
        bar_start, bar_end, crash_pct = min(flat_episodes, key=lambda e: e[2])

        forced_long = set(range(bar_start, bar_end + 1))
        kc3_result = self.run(bars, _forced_long=forced_long)

        passes = (
            kc3_result.strategy_return_over_max_dd is not None
            and kc3_result.bh_return_over_max_dd is not None
            and kc3_result.strategy_return_over_max_dd > kc3_result.bh_return_over_max_dd
        )

        return Kc3Result(
            base_result=base_result,
            kc3_result=kc3_result,
            episode_start_date=bars[bar_start].ts.strftime("%Y-%m-%d"),
            episode_end_date=bars[bar_end].ts.strftime("%Y-%m-%d"),
            episode_n_days=bar_end - bar_start + 1,
            episode_crash_pct=crash_pct,
            passes_kc3=passes,
        )
