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
    #: Whether §6's ORIGINAL 1.25x multiple would have been met — recorded
    #: since the 2026-08-28 amendment so the benchmark survives the gate's
    #: change; None where the ratio cannot carry the multiple (undefined,
    #: or sign-crossed against a losing comparator).
    kc1_benchmark_met: bool | None
    kc2_ratio: float | None          # strategy_total_return / bh_total_return
    kc2_pass: bool

    kc3_evaluated: bool
    kc3_pass: bool | None
    kc3_episode: dict[str, Any] | None
    kc3_stats: CurveStats | None

    kc4_evaluated: bool = False
    kc4_pass: bool | None = None
    kc4_note: str = ""
    #: Inputs a ratified KC4 would consume, so ratification is a one-line change
    #: rather than a re-derivation. See `kc4_readiness`.
    kc4_readiness: dict[str, Any] = field(default_factory=dict)

    kc5_evaluated: bool = False
    kc5_pass: bool | None = None
    kc5_note: str = ""
    kc5_readiness: dict[str, Any] = field(default_factory=dict)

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


#: §6's original 1.25x multiple. **AMENDED 2026-08-28 (operator ruling,
#: ledger addendum 130): no longer the gate.** It stays as the RECORDED
#: BENCHMARK — every row still says whether the old bar would have been met
#: (`kc1_benchmark_met`), so the strategy is held accountable against it
#: without it deciding survival.
KC1_MULTIPLE = 1.25
#: The amended gate: ANY better than buy-and-hold, strictly. A tie fails.
#: R1 — primary source: the operator's ruling of 2026-08-28 ("if an idea
#: proves any better than buying and holding, we pursue that idea").
KC1_GATE = 1.0
KC2_FLOOR = 0.50         # §6 KC2: >= 50% of the comparator's net total return

# ---------------------------------------------------------------- KC4 and KC5
#
# Both are pre-registered as CRITERIA and neither is pre-registered as a
# COMPUTATION. That distinction is the whole of why they are still not
# evaluated, and it is recorded here rather than left as a bare "NOT EVALUATED".

#: §7's multiple-comparisons ledger, verbatim, minus the entry §15 ratified out.
#: **Primary source cited:** STRATEGY_HISTORY.md §7 (the four below) and §15
#: (*"Treatment chosen: v4 consumes no comparison"*, ratified by Hussain
#: 29/07/2026, on the ground that v4 was never run against validation data so no
#: result was observed and no selection occurred).
MULTIPLE_COMPARISONS_LEDGER = (
    "v1 — trend_breakout — killed",
    "v2 — mean_reversion — killed",
    "v3 — SMA-200 regime allocation — killed",
    "SMA-50 on BTC — diagnostic illustration, in-sample — counted",
)

#: What §6 KC4 requires and does not supply. It states the KC1 margin *"must
#: survive deflation for the number of ideas tried so far"* and names the count
#: — but **no deflation formula is pre-registered anywhere**. §7 adds only a
#: direction (*"read against this count, not against a single isolated test"*).
#:
#: Choosing a method now, with KC1-KC3 already known to PASS, is selection on an
#: observed result — the precise thing the pre-registration discipline exists to
#: prevent, and the reason §6's criteria are load-bearing at all (§16's
#: correction: *"a pre-registration that cannot be produced carries no more
#: weight than no pre-registration"*).
KC4_MISSING = (
    "no deflation method is pre-registered. §6 KC4 names the count but states "
    "no formula, and §7 states only a direction. Bonferroni, a deflated Sharpe "
    "ratio and a raised KC1 multiple all 'survive deflation' and give "
    "different verdicts on the same margin"
)

#: What §6 KC5 requires and does not supply, for THIS candidate.
#:
#: KC5 needs *"a majority of qualifying crash-inclusive assets"*. The only
#: registered Phase 2 universe is §8's — *"qualifying top-10 coins by history
#: length"* — written when the candidate was v4, a crypto rule. **S023 is an
#: equity ETF strategy driven by S&P 500 breadth** (§28: validator ISUS, signal
#: the Zweig Breadth Thrust on advance/decline data), so §8's universe is not
#: merely unavailable, it is inapplicable: the signal cannot be computed on a
#: coin at all.
#:
#: Naming a replacement universe now is the same post-hoc selection KC4 faces.
KC5_MISSING = (
    "the registered Phase 2 universe (§8: qualifying top-10 coins) was written "
    "for a crypto candidate and cannot carry an S&P-500-breadth signal at all; "
    "no universe is registered for an equity candidate, and the correlated-"
    "asset down-weighting has no stated formula beyond 'fewer than one "
    "independent vote each'"
)


def comparisons_count(including_candidate: bool = True) -> int:
    """§7's ledger count for KC4's deflation.

    `including_candidate` follows KC4's own wording — *"the number of ideas
    tried so far"* — read at the moment the candidate is judged, which includes
    it. Exposed as a parameter rather than assumed, because the two readings
    give a different bar and the difference is not Engineering's to settle.
    """
    return len(MULTIPLE_COMPARISONS_LEDGER) + (1 if including_candidate else 0)


def kc4_readiness(kc1_ratio: float | None) -> dict:
    """Everything a ratified KC4 would need, and the one thing missing.

    Reports rather than decides. The moment a deflation method is ratified this
    supplies its inputs unchanged; until then it refuses to invent one.
    """
    return {
        "evaluated": False,
        "missing": KC4_MISSING,
        "ledger": list(MULTIPLE_COMPARISONS_LEDGER),
        "k_including_candidate": comparisons_count(True),
        "k_excluding_candidate": comparisons_count(False),
        "kc1_margin_over_threshold": (None if kc1_ratio is None
                                      else kc1_ratio - KC1_MULTIPLE),
        "naive_bar": KC1_MULTIPLE,
    }


def kc5_readiness(validator_asset: str) -> dict:
    """Everything a ratified KC5 would need, and the two things missing."""
    return {
        "evaluated": False,
        "missing": KC5_MISSING,
        "validator_asset": validator_asset,
        "registered_universe": "§8 Phase 2 — qualifying top-10 coins by "
                               "history length",
        "assets_available": ["ISUS (validator)"],
    }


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

    # KC1 — return-per-maxDD vs the comparator. AMENDED 2026-08-28 (operator
    # ruling, addendum 130): the gate is "ANY better than buy-and-hold"
    # (strictly above KC1_GATE), while the original 1.25x multiple stays
    # RECORDED as `kc1_benchmark_met` so accountability against it survives
    # the amendment. Two repairs travel with the same ruling:
    # (a) the negative-comparator branch (addendum 128's measured finding:
    #     +0.619 / -0.716 read as a FAIL) — a comparator with non-positive
    #     return-per-maxDD is compared by DIFFERENCE, the identical posture
    #     KC2's ratified negative branch has always taken;
    # (b) a tie remains a fail — "any better" is strict.
    if strategy.return_over_max_dd is None or bh.return_over_max_dd is None:
        kc1_ratio = None
        # No drawdown at all on either leg makes the ratio undefined, not
        # passing. Reported, never defaulted to a pass.
        kc1_pass = False
        kc1_benchmark_met = None
    elif bh.return_over_max_dd <= 0:
        # Sign-crossed: the ratio is recorded for the ledger but cannot
        # gate (dividing by a negative inverts the comparison), and the
        # 1.25x multiple is meaningless across signs.
        kc1_ratio = strategy.return_over_max_dd / bh.return_over_max_dd
        kc1_pass = strategy.return_over_max_dd > bh.return_over_max_dd
        kc1_benchmark_met = None
    else:
        kc1_ratio = strategy.return_over_max_dd / bh.return_over_max_dd
        kc1_pass = kc1_ratio > KC1_GATE
        kc1_benchmark_met = kc1_ratio >= KC1_MULTIPLE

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
        kc1_benchmark_met=kc1_benchmark_met,
        kc2_ratio=kc2_ratio,
        kc2_pass=kc2_pass,
        kc3_evaluated=kc3_evaluated,
        kc3_pass=kc3_pass,
        kc3_episode=episode,
        kc3_stats=kc3_stats,
        kc4_note=kc4_note or KC4_MISSING,
        kc4_readiness=kc4_readiness(kc1_ratio),
        kc5_note=kc5_note or KC5_MISSING,
        kc5_readiness=kc5_readiness(validator_asset),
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
    # KC4/KC5 report WHY they are not evaluated, and what a ruling would need.
    # A bare "NOT EVALUATED" reads as work outstanding; these are blocked on a
    # pre-registration that was never written, which is a different thing.
    a(f"  KC4: {'evaluated' if result.kc4_evaluated else 'NOT EVALUATED'}"
      + (f" — {result.kc4_note}" if result.kc4_note else ""))
    if not result.kc4_evaluated and result.kc4_readiness:
        r4 = result.kc4_readiness
        a(f"        ledger count k = {r4['k_including_candidate']} including "
          f"this candidate ({r4['k_excluding_candidate']} excluding it)")
        if r4.get("kc1_margin_over_threshold") is not None:
            a(f"        KC1 margin over the naive {r4['naive_bar']}x bar: "
              f"{r4['kc1_margin_over_threshold']:+.4f}")
        a("        everything a ratified method would consume is above; the "
          "method itself is what is missing")
    a(f"  KC5: {'evaluated' if result.kc5_evaluated else 'NOT EVALUATED'}"
      + (f" — {result.kc5_note}" if result.kc5_note else ""))
    if not result.kc5_evaluated and result.kc5_readiness:
        r5 = result.kc5_readiness
        a(f"        registered universe: {r5['registered_universe']}")
        a(f"        validator: {r5['validator_asset']}; assets available: "
          f"{', '.join(r5['assets_available'])}")
    a("")
    a(f"PHASE 1 VERDICT (KC1-KC3 only): {result.phase1_verdict}")
    # BESIDE the verdict, never instead of it (§46.9). Printed AFTER the
    # verdict line deliberately: this says what the run could have detected,
    # not whether it passed, and a reader must not be able to mistake the
    # order for precedence.
    #
    # **THIS IS NOT KC4 AND DOES NOT SUPPLY IT.** `KC4_MISSING` above still
    # stands: no deflation method is pre-registered, Bonferroni and a deflated
    # Sharpe and a raised KC1 multiple give different verdicts on the same
    # margin, and choosing between them is an OPEN RULING. Applying a
    # Bonferroni quantile to a DETECTABILITY FLOOR is a different act from
    # deflating a TEST STATISTIC, and only the first happens here.
    #
    # **AND NO BRIDGE IS INVENTED.** FIX4 §3 deflates a t-statistic while KC1
    # is return-per-maxDD. No bridge exists in §6, in FIX4 or in the vault;
    # `scripts/s023_kill_criteria.py:59-65` says so and declines to invent
    # one. So does this: the block below is adjacent evidence about sample
    # size, and it cannot be read across to KC1's margin.
    a("")
    for line in detectability_block(result).lines():
        a(line)
    a("=" * 68)
    return "\n".join(lines)


def detectability_block(result: KillCriteriaResult, hypotheses: int = 1):
    """What this run could have detected. **Not a criterion, not a verdict.**

    **DENOMINATED IN BARS IN MARKET, not eval bars**, per the 2026-08-19
    ruling that a strategy in the market 10% of the time should not get credit
    for the 90% it sat out. `CurveStats` carries no trade count — it is built
    from an equity curve — so `n_bars_in_market` is the closest honest
    observation count available here, and it is named on the block rather than
    left for a reader to assume.
    """
    from adaptive_apex.research.detectability import detectability

    return detectability(result.strategy.n_bars_in_market,
                         hypotheses=hypotheses,
                         span_units="bars in market")
