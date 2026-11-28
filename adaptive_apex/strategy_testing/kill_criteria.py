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

# The record's own grammar: the one definition of applying a declared
# comparison, so the verdict below and the record it produces read the same
# operator table. `research` imports nothing from `strategy_testing`, and
# `strategy_testing` already imports `research.bar_data` and
# `research.detectability`, so this is the established direction and no cycle.
from adaptive_apex.research.robustness_gate import apply_comparison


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

    #: WHAT EACH KC DOOR ACTUALLY COMPARED (L05, 2026-10-05). The pair, the
    #: comparison, the arm and the scale, for the door record the creation
    #: loop persists. Optional with a None default so a caller constructing
    #: this result by hand (the scenario harnesses do) is not broken; the
    #: recorder marks an absent one `branch="undeclared"` rather than reading
    #: it as verified.
    kc1_door: "DoorComparison | None" = None
    kc2_door: "DoorComparison | None" = None
    kc3_door: "DoorComparison | None" = None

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


# ------------------------------------------- the door record's own branch owner
#
# L05 `CR-DOOR-SELF-STATING` (2026-10-05; faults CL-36 and CL-79). KC1 and KC2
# each have THREE arms and KC3 has three, and until now the arm that ran was
# recorded NOWHERE: the judged row stored the ratio against its nominal
# threshold whichever arm decided, so 354 KC1 and 342 KC2 of the 2,192 records
# carrying `g1_door_values` stored a pair their verdict was not judged by
# (`scripts/measure_door_record.py`, 2026-10-05).
#
# THE ROUTE IS RULED, not chosen here. Addendum 238 (2026-09-09) closed the
# verdict question — *"REJECTED_AS_INVALID, no defect"*, with the branch proof
# — and set the route for the record: *"if it recurs, the fix is a branch note
# on the EMITTER's row (creation loop, its own act), never on the gate."* So
# NO VERDICT MOVES HERE. Each arm's `passed` is computed by applying the arm's
# own declared comparison to the arm's own pair, which is the identical
# expression the three `if` blocks below used before — the ONE definition now
# serving both the decision and the record, so a record that disagrees with
# its verdict is not expressible.

BRANCH_RATIO = "ratio"
#: The arm addendum 130 added, repairing 128: a comparator with non-positive
#: return-per-maxDD is compared by DIFFERENCE, because dividing by a negative
#: inverts the comparison. The ratio is still RECORDED (`kc1_ratio`) and is not
#: what was judged.
BRANCH_SIGN_CROSSED = "sign_crossed"
#: No drawdown on one leg: the ratio is undefined. Reported as a FAIL by rule,
#: never smuggled through CANNOT_EVALUATE, and not expressible as a comparison.
BRANCH_UNDEFINED = "undefined"
#: KC2 only: a comparator whose total return is exactly zero.
BRANCH_COMPARATOR_FLAT = "comparator_flat"
#: KC3 only: no drawdown-avoidance episode to remove.
BRANCH_NO_EPISODE = "no_episode"
#: KC2's positive-comparator arm, where the ratio reading and the exact
#: comparison disagree at the last bit. Measured: never seen. See
#: `kc2_comparison`.
BRANCH_RETURN_FLOOR = "return_floor"
#: KC3 only: the largest avoided drawdown restored, compared against the
#: comparator's own return-per-maxDD. Not a ratio — the two figures are
#: compared directly.
BRANCH_RESTORED = "restored"

#: THE BRANCHES OF EACH KC DOOR THAT DO NOT READ THAT DOOR'S RULED GATE
#: (F02 / CL-79, ruling R-CL79-1 = L05.a, RULED B-s by Hussain, "yes for
#: cl79-1", ledger note 5a50f593). Primary source: addendum 130 (2026-08-28),
#: *"a losing comparator is compared by difference"* — KC1's sign-crossed arm
#: is `strategy > comparator` and KC2's is `strategy >= 0`; neither expression
#: below contains `KC1_GATE` or `KC2_FLOOR`. So a +-1 step of the gate moves
#: NO verdict on these branches, and `l_emitter.door_replay` reports their
#: records as a declared STRUCTURAL count rather than as an absence.
#:
#: The claim is true only while the expressions say so: a ruling that gives a
#: difference arm a gate-tied margin makes it false, and
#: `tests/test_cl79_door_step_structural.py` re-runs the shipped comparisons
#: with the gate moved to catch that. `BRANCH_RETURN_FLOOR` is NOT here: its
#: threshold is `KC2_FLOOR * comparator`, so it reads the floor, and its record
#: does not carry the floor it was written under, so it stays ABSENT.
#: Evidence: research/R-CL79-L05a-step-basis-four-step.md.
GATE_FREE_BRANCHES = {
    "kc1_risk_gate": frozenset({BRANCH_SIGN_CROSSED}),
    "kc2_return_floor": frozenset({BRANCH_SIGN_CROSSED}),
}


@dataclass(frozen=True)
class DoorComparison:
    """WHAT A KC DOOR ACTUALLY COMPARED, and under which arm of §6's rule.

    `passed` is derived by applying `comparison` to (`value`, `threshold`)
    wherever a comparison exists, so the record and the verdict cannot drift:
    there is one expression, not two. Where no comparison expresses the arm
    (`BRANCH_UNDEFINED`, `BRANCH_COMPARATOR_FLAT`, `BRANCH_NO_EPISODE`),
    `comparison` is None and `passed` is the arm's stated rule — and the record
    SAYS it cannot be replayed rather than looking as though it can.
    """

    branch: str
    value: float | None
    threshold: float | None
    comparison: str | None
    #: what the pair is measured in, so a consumer with a step measured on one
    #: scale does not take that step on another.
    scale: str
    passed: bool | None
    reason: str

    def as_record(self) -> dict:
        """The plain mapping `robustness_gate.assemble` records."""
        return {"branch": self.branch, "value": self.value,
                "threshold": self.threshold, "comparison": self.comparison,
                "scale": self.scale, "reason": self.reason}


def _decided(branch: str, value, threshold, comparison: str, scale: str,
             reason: str) -> DoorComparison:
    """An arm whose verdict IS its comparison. One expression, two readers."""
    return DoorComparison(
        branch=branch, value=value, threshold=threshold,
        comparison=comparison, scale=scale,
        passed=apply_comparison(comparison, float(value), float(threshold)),
        reason=reason)


def kc1_comparison(strategy_rmdd: float | None,
                   bh_rmdd: float | None) -> DoorComparison:
    """KC1's three arms — return-per-maxDD against the comparator's.

    Reproduces `evaluate_kill_criteria`'s own branching exactly; it IS that
    branching now, called from there.
    """
    if strategy_rmdd is None or bh_rmdd is None:
        return DoorComparison(
            branch=BRANCH_UNDEFINED, value=None, threshold=None,
            comparison=None, scale="return_over_maxdd", passed=False,
            reason="no drawdown on one leg: the ratio is undefined, reported "
                   "as a FAIL and never defaulted to a pass")
    if bh_rmdd <= 0:
        return _decided(
            BRANCH_SIGN_CROSSED, strategy_rmdd, bh_rmdd, ">",
            "return_over_maxdd",
            f"comparator return-per-maxDD {bh_rmdd:.4f} is non-positive, so "
            f"§6 compares by DIFFERENCE (addendum 130): strategy "
            f"{strategy_rmdd:.4f} vs comparator {bh_rmdd:.4f}. The ratio "
            f"{strategy_rmdd / bh_rmdd:.4f} is recorded and is NOT the "
            f"comparison; the 1.25x multiple is meaningless across signs")
    return _decided(
        BRANCH_RATIO, strategy_rmdd / bh_rmdd, KC1_GATE, ">", "ratio",
        f"return-per-maxDD ratio {strategy_rmdd / bh_rmdd:.4f} against the "
        f"amended gate {KC1_GATE} (any better than buy-and-hold, strictly)")


def kc2_comparison(strategy_total: float | None,
                   bh_total: float | None) -> DoorComparison:
    """KC2's three arms — net total return against the comparator's floor.

    THE RATIO ARM KEEPS THE RATIO PAIR, and that is a measured decision rather
    than a convenience. `strategy >= KC2_FLOOR * bh` and
    `strategy / bh >= KC2_FLOOR` are the same inequality for `bh > 0` in exact
    arithmetic and can differ at the last bit in floating point. Keeping the
    ratio pair preserves the RATIO SCALE the published +-1-step sensitivity was
    measured on; recording the exact pair instead would put every KC2 record on
    a return scale and withdraw a published figure for 1,838 rows. So the arm
    computes BOTH readings and falls back to the exact pair only on the rows
    where they disagree — which `scripts/mc_door_record.py` has yet to produce
    in any world, and which, if one ever appears, is recorded as
    `BRANCH_RETURN_FLOOR` with the scale declared rather than rounded away.
    """
    if strategy_total is None or bh_total is None:
        return DoorComparison(
            branch=BRANCH_UNDEFINED, value=None, threshold=None,
            comparison=None, scale="return", passed=False,
            reason="strategy or comparator total return unavailable")
    if bh_total == 0.0:
        return DoorComparison(
            branch=BRANCH_COMPARATOR_FLAT, value=None, threshold=None,
            comparison=None, scale="return", passed=False,
            reason="the comparator's total return is exactly zero: the ratio "
                   "is undefined, reported as a FAIL")
    if bh_total < 0:
        return _decided(
            BRANCH_SIGN_CROSSED, strategy_total, 0.0, ">=", "return",
            f"comparator total return {bh_total:+.4f} is negative, so §6's "
            f"ratified negative arm asks only that the strategy not lose "
            f"money: {strategy_total:+.4f} >= 0. The ratio "
            f"{strategy_total / bh_total:.4f} is recorded and is NOT the "
            f"comparison")
    exact = strategy_total >= KC2_FLOOR * bh_total
    on_ratio = _decided(
        BRANCH_RATIO, strategy_total / bh_total, KC2_FLOOR, ">=", "ratio",
        f"total return {strategy_total:+.4f} against {KC2_FLOOR:.0%} of the "
        f"comparator's {bh_total:+.4f}, read as a ratio "
        f"{strategy_total / bh_total:.4f} >= {KC2_FLOOR}")
    if on_ratio.passed is exact:
        return on_ratio
    return _decided(
        BRANCH_RETURN_FLOOR, strategy_total, KC2_FLOOR * bh_total, ">=",
        "return",
        f"total return {strategy_total:+.6g} against {KC2_FLOOR:.0%} of the "
        f"comparator's {bh_total:+.6g}. THE RATIO READING DISAGREES at this "
        f"precision, so the EXACT pair is recorded and the scale is declared "
        f"`return`: a +-1 step measured on the ratio scale may not be taken "
        f"on it")


def kc3_comparison(evaluated: bool, kc3_rmdd: float | None,
                   bh_rmdd: float | None) -> DoorComparison:
    """KC3's three arms — return-per-maxDD with the largest avoided drawdown
    put back, against the comparator's.

    HEAD recorded `value=None, threshold=None` for this door on every row,
    which made 2,169 of 2,192 records uncomputable BY CONSTRUCTION while the
    pair sat on `KillCriteriaResult` unused. The pair is now recorded.
    """
    if not evaluated:
        return DoorComparison(
            branch=BRANCH_NO_EPISODE, value=None, threshold=None,
            comparison=None, scale="return_over_maxdd", passed=None,
            reason="no drawdown-avoidance episode to remove: KC3 cannot be "
                   "evaluated, which is not a pass and not a fail")
    if kc3_rmdd is None or bh_rmdd is None:
        return DoorComparison(
            branch=BRANCH_UNDEFINED, value=None, threshold=None,
            comparison=None, scale="return_over_maxdd", passed=False,
            reason="no drawdown on one leg with the episode restored: "
                   "undefined, reported as a FAIL")
    return _decided(
        BRANCH_RESTORED, kc3_rmdd, bh_rmdd, ">=", "return_over_maxdd",
        f"with the largest avoided drawdown restored, return-per-maxDD "
        f"{kc3_rmdd:.4f} against the comparator's {bh_rmdd:.4f}")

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
    return _largest_flat_episode(occupied, closes)


def _largest_flat_episode(occupied: set, closes: Sequence[float]) -> dict[str, Any] | None:
    """The largest-decline contiguous stretch of bars NOT in `occupied` — the
    one rule both the ledger path and the exposure path read (extracted
    2026-10-20, F12, unchanged in behaviour; pinned by the twin test)."""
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
    episode = _largest_drawdown_avoidance_episode(trades, closes)
    return _result_from_curves(
        candidate=candidate, validator_asset=validator_asset,
        strategy_curve=strategy_curve, n_in_market=n_in_market,
        closes=closes, episode=episode,
        kc3_curve=lambda forced: build_strategy_curve(
            trades, closes, force_long_bars=forced),
        kc4_note=kc4_note, kc5_note=kc5_note)


def _result_from_curves(*, candidate, validator_asset, strategy_curve,
                        n_in_market, closes, episode, kc3_curve,
                        kc4_note, kc5_note) -> KillCriteriaResult:
    """KC1-KC3 from a strategy curve, whichever path built it — the ledger
    (`evaluate_kill_criteria`) or the averaged position
    (`evaluate_kill_criteria_exposure`). ONE composition of the ratified
    comparisons; extracted 2026-10-20 (F12) unchanged in behaviour."""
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
    # L05 (2026-10-05): the three arms live in `kc1_comparison`, which is the
    # ONE definition of this branching — the verdict below and the door record
    # the creation loop persists now come from the same expression, so a
    # record that contradicts its own verdict is not expressible. The three
    # derivations kept here (`kc1_ratio`, `kc1_benchmark_met`) are the same
    # values as before, keyed on the arm the owner reports.
    kc1_door = kc1_comparison(strategy.return_over_max_dd,
                              bh.return_over_max_dd)
    kc1_pass = bool(kc1_door.passed)
    if kc1_door.branch == BRANCH_UNDEFINED:
        # No drawdown at all on either leg makes the ratio undefined, not
        # passing. Reported, never defaulted to a pass.
        kc1_ratio = None
        kc1_benchmark_met = None
    else:
        kc1_ratio = strategy.return_over_max_dd / bh.return_over_max_dd
        # Sign-crossed: the ratio is recorded for the ledger but cannot
        # gate (dividing by a negative inverts the comparison), and the
        # 1.25x multiple is meaningless across signs.
        kc1_benchmark_met = (None if kc1_door.branch == BRANCH_SIGN_CROSSED
                             else kc1_ratio >= KC1_MULTIPLE)

    # KC2 — net total return floor vs comparator.
    kc2_door = kc2_comparison(strategy.total_return, bh.total_return)
    kc2_pass = bool(kc2_door.passed)
    kc2_ratio = (None if kc2_door.branch in (BRANCH_COMPARATOR_FLAT,
                                             BRANCH_UNDEFINED)
                 else strategy.total_return / bh.total_return)

    # KC3 — remove the single largest drawdown-avoidance episode.
    if episode is None:
        kc3_evaluated = False
        kc3_pass = None
        kc3_stats = None
    else:
        forced = set(range(episode["start_bar"], episode["end_bar"] + 1))
        kc3_curve_, kc3_in_market = kc3_curve(forced)
        kc3_stats = _curve_stats(kc3_curve_, kc3_in_market)
        kc3_evaluated = True
    # The pair KC3 compares has always existed on this result and was recorded
    # as None/None, which left 2,169 of 2,192 door records uncomputable by
    # construction. One owner, one expression, and the pair is now recordable.
    kc3_door = kc3_comparison(
        kc3_evaluated,
        kc3_stats.return_over_max_dd if kc3_stats is not None else None,
        bh.return_over_max_dd)
    kc3_pass = kc3_door.passed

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
        kc1_door=kc1_door,
        kc2_door=kc2_door,
        kc3_door=kc3_door,
        kc4_note=kc4_note or KC4_MISSING,
        kc4_readiness=kc4_readiness(kc1_ratio),
        kc5_note=kc5_note or KC5_MISSING,
        kc5_readiness=kc5_readiness(validator_asset),
        strategy_curve=strategy_curve,
        bh_curve=bh_curve,
    )


def build_exposure_curve(
    exposure: Sequence[float],
    closes: Sequence[float],
    cost: float,
    force_long_bars: set[int] | None = None,
) -> tuple[list[float], int]:
    """Daily equity curve of an AVERAGED position (F12, CL-326 ruled in
    addendum 814): `exposure[b]` is the fraction long DECIDED at bar b's
    close, in [0, 1].

    Marked in the ledger's own form, so a 0/1 path gives the ledger's curve
    exactly (the twin test): bar b earns `exposure[b-1]` of the asset's move;
    an increase of d at bar b pays the entry leg as the ledger's fill does,
    a factor 1 / (1 + d·c/2); a decrease pays the exit leg, (1 − d·c/2); and,
    as `trades_for` closes an open trade at the last bar, whatever is held at
    the last bar pays its exit leg there. A bar counts as in the market where
    the position held into it or decided on it is non-zero — the ledger's
    entry-bar-to-exit-bar occupancy.
    """
    if len(exposure) != len(closes):
        raise ValueError("one exposure per close")
    for x in exposure:
        if not 0.0 <= float(x) <= 1.0:
            raise ValueError(f"exposure {x} is outside [0, 1]; the families are long/flat")
    force_long_bars = force_long_bars or set()
    half = cost / 2.0
    equity, curve, n_in_market = 1.0, [1.0], 0
    last = len(closes) - 1
    for bar in range(1, len(closes)):
        held, new = float(exposure[bar - 1]), float(exposure[bar])
        prev = closes[bar - 1]
        move = (closes[bar] / prev - 1.0) if prev else 0.0
        if bar in force_long_bars and held == 0.0 and new == 0.0:
            equity *= 1.0 + move
            n_in_market += 1
            curve.append(equity)
            continue
        equity *= 1.0 + held * move
        if new > held:
            equity /= 1.0 + half * (new - held)
        elif new < held:
            equity *= 1.0 - half * (held - new)
        if bar == last and new > 0.0:
            equity *= 1.0 - half * new
        if held > 0.0 or new > 0.0:
            n_in_market += 1
        curve.append(equity)
    return curve, n_in_market


def evaluate_kill_criteria_exposure(
    *,
    candidate: str,
    validator_asset: str,
    exposure: Sequence[float],
    closes: Sequence[float],
    cost: float,
    kc4_note: str = "",
    kc5_note: str = "",
) -> KillCriteriaResult:
    """KC1-KC3 for an averaged position, through the SAME comparisons as the
    ledger path (`_result_from_curves`). KC3's drawdown-avoidance episode is
    the largest-decline stretch with no exposure at all — the stretch the
    station sat wholly out — held at full exposure."""
    strategy_curve, n_in_market = build_exposure_curve(exposure, closes, cost)
    occupied = {b for b in range(1, len(closes))
                if float(exposure[b - 1]) > 0.0 or float(exposure[b]) > 0.0}
    episode = _largest_flat_episode(occupied, closes)
    return _result_from_curves(
        candidate=candidate, validator_asset=validator_asset,
        strategy_curve=strategy_curve, n_in_market=n_in_market,
        closes=closes, episode=episode,
        kc3_curve=lambda forced: build_exposure_curve(
            exposure, closes, cost, force_long_bars=forced),
        kc4_note=kc4_note, kc5_note=kc5_note)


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
