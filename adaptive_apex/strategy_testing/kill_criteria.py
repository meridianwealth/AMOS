"""
adaptive_apex/strategy_testing/kill_criteria.py

Evaluates STRATEGY_HISTORY.md §6's pre-registered kill criteria (KC1-KC5)
against a trade-by-trade candidate.

WHY THIS EXISTS ALONGSIDE `equity_curve_tester.py`: that module evaluates
long/cash *allocation* models — it asks the model for a direction at every
bar and treats the answer as the position held over the next bar. Its own
docstring says it is "NOT the right tool for trade-by-trade entry/exit
strategies (use T1 for those)". S023 and every other library candidate with
an explicit entry trigger and stop/target/horizon exit is exactly that
second shape: a position opened on a signal persists for many bars
afterwards regardless of what the signal says on those bars.

So this module does NOT re-run or re-implement any strategy. It consumes the
closed-trade ledger `StrategyTester` already produced through the real
pipeline (compliance -> features -> alpha -> cost registry -> economics ->
kernel) and converts it into the daily equity curve KC1-KC3 are written
against. The strategy logic, the entry/exit decisions and the costs all
still come from the real pipeline run; this only computes metrics over its
output. That keeps §11's "no re-implementation in throwaway scripts" intact.

Cost handling: `StrategyTester` embeds execution cost in `entry_fill_price`
(reference * (1 + entry_cost)) and `exit_fill_price` (reference * (1 -
exit_cost)). Marking each trade from fill price to fill price therefore
produces a NET-of-cost curve, as KC1 requires, without applying cost twice.

Cash leg: 0% return while flat, per §2's stated convention ("quote currency,
0% return (no interest — Sharia, and conservative)").
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Sequence


@dataclass(frozen=True)
class CurveStats:
    total_return: float          # fractional, 0.25 = +25%
    max_drawdown: float          # fractional, always >= 0
    return_over_max_dd: float | None   # None when max_drawdown == 0
    n_bars: int
    n_bars_in_market: int

    @property
    def pct_time_in_market(self) -> float:
        return (self.n_bars_in_market / self.n_bars) if self.n_bars else 0.0


@dataclass
class KillCriteriaResult:
    """KC1-KC3 computed; KC4/KC5 reported as explicitly not-evaluated rather
    than silently omitted or assumed passed."""
    candidate: str
    validator_asset: str

    strategy: CurveStats
    buy_and_hold: CurveStats

    kc1_ratio: float | None          # strategy_rmd / bh_rmd
    kc1_pass: bool
    kc2_ratio: float | None          # strategy_total_return / bh_total_return
    kc2_pass: bool

    kc3_evaluated: bool
    kc3_pass: bool | None
    kc3_episode: dict[str, Any] | None
    kc3_stats: CurveStats | None

    kc4_evaluated: bool = False
    kc4_pass: bool | None = None
    kc4_note: str = ""

    kc5_evaluated: bool = False
    kc5_pass: bool | None = None
    kc5_note: str = ""

    strategy_curve: list[float] = field(default_factory=list)
    bh_curve: list[float] = field(default_factory=list)

    @property
    def phase1_verdict(self) -> str:
        """KC1-KC3 only. A single FAIL among the evaluated criteria kills the
        candidate — §6 wording is 'FAIL', not 'score'."""
        evaluated = [self.kc1_pass, self.kc2_pass]
        if self.kc3_evaluated:
            evaluated.append(bool(self.kc3_pass))
        return "PASS" if all(evaluated) else "FAIL"


KC1_MULTIPLE = 1.25      # §6 KC1: >= 1.25x the comparator's return-per-maxDD
KC2_FLOOR = 0.50         # §6 KC2: >= 50% of the comparator's net total return


def _max_drawdown(curve: Sequence[float]) -> float:
    peak = curve[0] if curve else 1.0
    max_dd = 0.0
    for value in curve:
        if value > peak:
            peak = value
        if peak > 0:
            dd = (peak - value) / peak
            if dd > max_dd:
                max_dd = dd
    return max_dd


def _curve_stats(curve: Sequence[float], n_bars_in_market: int) -> CurveStats:
    total_return = curve[-1] - 1.0 if curve else 0.0
    max_dd = _max_drawdown(curve)
    rmd = (total_return / max_dd) if max_dd > 0.0 else None
    return CurveStats(
        total_return=total_return,
        max_drawdown=max_dd,
        return_over_max_dd=rmd,
        n_bars=len(curve),
        n_bars_in_market=n_bars_in_market,
    )


def build_strategy_curve(
    trades: Sequence[dict],
    closes: Sequence[float],
    force_long_bars: set[int] | None = None,
) -> tuple[list[float], int]:
    """Daily equity curve from a closed-trade ledger.

    Flat bars return 0% (cash). In-trade bars mark to the asset's close; the
    trade's final bar marks to `exit_fill_price` so execution cost is carried
    exactly once, on the leg it belongs to.

    `force_long_bars` supports KC3: those bars are held long at the asset's
    own return even where the ledger has no trade covering them.
    """
    force_long_bars = force_long_bars or set()

    # bar_index -> the trade occupying it
    occupied: dict[int, dict] = {}
    for trade in trades:
        start = int(trade["entry_bar_index"])
        end = int(trade["exit_bar_index"])
        for bar in range(start, end + 1):
            occupied[bar] = trade

    equity = 1.0
    curve = [1.0]
    n_in_market = 0

    for bar in range(1, len(closes)):
        trade = occupied.get(bar)
        if trade is not None:
            entry_bar = int(trade["entry_bar_index"])
            exit_bar = int(trade["exit_bar_index"])
            entry_fill = float(trade["entry_fill_price"])
            if bar == entry_bar and bar == exit_bar:
                # Opened and closed on the same bar: fill to fill, so BOTH
                # legs' costs are carried. Checking entry first alone would
                # mark to the close and silently drop the exit cost.
                step = float(trade["exit_fill_price"]) / entry_fill if entry_fill else 1.0
            elif bar == entry_bar:
                # Enter at the (cost-inclusive) fill; the bar's own move from
                # the fill price is the first mark.
                step = closes[bar] / entry_fill if entry_fill else 1.0
            elif bar == exit_bar:
                step = float(trade["exit_fill_price"]) / closes[bar - 1] if closes[bar - 1] else 1.0
            else:
                step = closes[bar] / closes[bar - 1] if closes[bar - 1] else 1.0
            equity *= step
            n_in_market += 1
        elif bar in force_long_bars:
            step = closes[bar] / closes[bar - 1] if closes[bar - 1] else 1.0
            equity *= step
            n_in_market += 1
        # else: flat, 0% (cash leg) — equity unchanged
        curve.append(equity)

    return curve, n_in_market


def build_buy_and_hold_curve(closes: Sequence[float]) -> list[float]:
    curve = [1.0]
    for bar in range(1, len(closes)):
        prev = closes[bar - 1]
        step = (closes[bar] / prev) if prev else 1.0
        curve.append(curve[-1] * step)
    return curve


def _largest_drawdown_avoidance_episode(
    trades: Sequence[dict],
    closes: Sequence[float],
) -> dict[str, Any] | None:
    """The single contiguous FLAT stretch over which buy-and-hold fell most.

    KC3's 'drawdown-avoidance episode': the period the candidate sat out
    while the asset declined. Removing it means holding through it instead.
    """
    occupied: set[int] = set()
    for trade in trades:
        occupied.update(range(int(trade["entry_bar_index"]), int(trade["exit_bar_index"]) + 1))

    episodes: list[dict[str, Any]] = []
    bar = 1
    while bar < len(closes):
        if bar in occupied:
            bar += 1
            continue
        start = bar
        while bar < len(closes) and bar not in occupied:
            bar += 1
        end = bar - 1
        start_price = closes[start - 1]
        end_price = closes[end]
        if start_price:
            episodes.append({
                "start_bar": start,
                "end_bar": end,
                "n_bars": end - start + 1,
                "bh_return": (end_price / start_price) - 1.0,
            })

    if not episodes:
        return None
    worst = min(episodes, key=lambda e: e["bh_return"])
    # Only a genuine decline counts as drawdown *avoidance*.
    return worst if worst["bh_return"] < 0.0 else None


def evaluate_kill_criteria(
    *,
    candidate: str,
    validator_asset: str,
    trades: Sequence[dict],
    closes: Sequence[float],
    kc4_note: str = "",
    kc5_note: str = "",
) -> KillCriteriaResult:
    """KC1-KC3 against §6's ratified thresholds. KC4/KC5 are reported as
    not-evaluated unless a caller supplies their own determination — this
    function will not silently treat an unevaluated criterion as passed."""
    strategy_curve, n_in_market = build_strategy_curve(trades, closes)
    bh_curve = build_buy_and_hold_curve(closes)

    strategy = _curve_stats(strategy_curve, n_in_market)
    bh = _curve_stats(bh_curve, len(bh_curve) - 1)

    # KC1 — return-per-maxDD vs 1.25x comparator. A tie is a fail (§6).
    if strategy.return_over_max_dd is None or bh.return_over_max_dd is None:
        kc1_ratio = None
        # No drawdown at all on either leg makes the ratio undefined, not
        # passing. Reported, never defaulted to a pass.
        kc1_pass = False
    else:
        kc1_ratio = strategy.return_over_max_dd / bh.return_over_max_dd
        kc1_pass = kc1_ratio >= KC1_MULTIPLE

    # KC2 — net total return floor vs comparator.
    if bh.total_return == 0.0:
        kc2_ratio = None
        kc2_pass = False
    else:
        kc2_ratio = strategy.total_return / bh.total_return
        kc2_pass = (
            strategy.total_return >= KC2_FLOOR * bh.total_return
            if bh.total_return > 0
            else strategy.total_return >= 0.0
        )

    # KC3 — remove the single largest drawdown-avoidance episode.
    episode = _largest_drawdown_avoidance_episode(trades, closes)
    if episode is None:
        kc3_evaluated = False
        kc3_pass = None
        kc3_stats = None
    else:
        forced = set(range(episode["start_bar"], episode["end_bar"] + 1))
        kc3_curve, kc3_in_market = build_strategy_curve(trades, closes, force_long_bars=forced)
        kc3_stats = _curve_stats(kc3_curve, kc3_in_market)
        kc3_evaluated = True
        kc3_pass = (
            kc3_stats.return_over_max_dd is not None
            and bh.return_over_max_dd is not None
            and kc3_stats.return_over_max_dd >= bh.return_over_max_dd
        )

    return KillCriteriaResult(
        candidate=candidate,
        validator_asset=validator_asset,
        strategy=strategy,
        buy_and_hold=bh,
        kc1_ratio=kc1_ratio,
        kc1_pass=kc1_pass,
        kc2_ratio=kc2_ratio,
        kc2_pass=kc2_pass,
        kc3_evaluated=kc3_evaluated,
        kc3_pass=kc3_pass,
        kc3_episode=episode,
        kc3_stats=kc3_stats,
        kc4_note=kc4_note,
        kc5_note=kc5_note,
        strategy_curve=strategy_curve,
        bh_curve=bh_curve,
    )


def format_report(result: KillCriteriaResult) -> str:
    lines = []
    a = lines.append
    a("=" * 68)
    a(f"KILL CRITERIA (STRATEGY_HISTORY.md §6)  --  {result.candidate}")
    a("=" * 68)
    a(f"Validator asset:   {result.validator_asset}")
    a(f"Eval bars:         {result.strategy.n_bars}")
    a(f"Time in market:    {result.strategy.pct_time_in_market:.1%} "
      f"({result.strategy.n_bars_in_market} bars)")
    a("")
    a("-- CANDIDATE (net of cost) -----------------------------------------")
    a(f"  Total return:    {result.strategy.total_return:+.2%}")
    a(f"  Max drawdown:    {result.strategy.max_drawdown:.2%}")
    rmd = result.strategy.return_over_max_dd
    a(f"  Return/MaxDD:    {rmd:.4f}" if rmd is not None else "  Return/MaxDD:    n/a (no drawdown)")
    a("")
    a("-- BUY-AND-HOLD COMPARATOR -----------------------------------------")
    a(f"  Total return:    {result.buy_and_hold.total_return:+.2%}")
    a(f"  Max drawdown:    {result.buy_and_hold.max_drawdown:.2%}")
    bh_rmd = result.buy_and_hold.return_over_max_dd
    a(f"  Return/MaxDD:    {bh_rmd:.4f}" if bh_rmd is not None else "  Return/MaxDD:    n/a")
    a("")
    a("-- VERDICTS --------------------------------------------------------")
    ratio = f"{result.kc1_ratio:.3f}x" if result.kc1_ratio is not None else "n/a"
    a(f"  KC1 (>= {KC1_MULTIPLE}x comparator Return/MaxDD): {ratio}  "
      f"-> {'PASS' if result.kc1_pass else 'FAIL'}")
    kc2r = f"{result.kc2_ratio:.3f}x" if result.kc2_ratio is not None else "n/a"
    a(f"  KC2 (>= {KC2_FLOOR:.0%} of comparator total return): {kc2r}  "
      f"-> {'PASS' if result.kc2_pass else 'FAIL'}")
    if result.kc3_evaluated and result.kc3_episode:
        ep = result.kc3_episode
        a(f"  KC3 (episode removed: bars {ep['start_bar']}-{ep['end_bar']}, "
          f"{ep['n_bars']} bars, B&H {ep['bh_return']:+.1%}):")
        k3 = result.kc3_stats.return_over_max_dd if result.kc3_stats else None
        a(f"        Return/MaxDD after removal: "
          + (f"{k3:.4f}" if k3 is not None else "n/a")
          + f"  -> {'PASS' if result.kc3_pass else 'FAIL'}")
    else:
        a("  KC3: NOT EVALUATED — no drawdown-avoidance episode found")
    a(f"  KC4: {'evaluated' if result.kc4_evaluated else 'NOT EVALUATED'}"
      + (f" — {result.kc4_note}" if result.kc4_note else ""))
    a(f"  KC5: {'evaluated' if result.kc5_evaluated else 'NOT EVALUATED'}"
      + (f" — {result.kc5_note}" if result.kc5_note else ""))
    a("")
    a(f"PHASE 1 VERDICT (KC1-KC3 only): {result.phase1_verdict}")
    a("=" * 68)
    return "\n".join(lines)
