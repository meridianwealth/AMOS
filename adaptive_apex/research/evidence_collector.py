"""The seam between running a strategy and measuring it.

**THE GAP, NAMED BEFORE THE BUILD (R3).** S023 measured 3 of 13. Seven of the
ten absences were MISSING INPUTS, and three of those seven are pure
bookkeeping: the run COMPUTED an equity curve to reach KC1-KC3 and then kept
only the ratios. The per-period series, the losing configurations and the
regime labels all existed at some point inside `s023_backtest.py` and none
survived the function.

**So the fix is not more research — it is not throwing evidence away.**

WHY THIS IS A SEAM AND NOT A UTILITY
=====================================
Any strategy that speaks to a collector becomes measurable, whatever it does
internally. That is the property that makes this a loop primitive rather than
one script's helper: a sweep over configurations feeds `record_trial` once per
configuration and PBO becomes available; a run that stamps its declared regime
gets regime-conditional performance for free.

**The intended cycle**: propose → sweep → collect → measure → record → judge
against the panel's prediction → propose again. This module is the third step,
and it is the one that was missing, so the cycle could not close.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT ENFORCES THE HOLDOUT ORDERING STRUCTURALLY.** §46.9 requires the holdout
be *"untouched until the gate is run"*, and `holdout.py` adds that any fold
structure must live inside `development`. A collector that handed out
development rows before a reservation was made would let a caller walk forward
across the whole span and call it validated. So `development_rows` raises
until `reserve_holdout()` has been called — the discipline becomes an ordering
constraint rather than a rule someone remembers.

**AND IT REFUSES TO GUESS A REGIME.** `observe()` takes an explicit
`regime=None` and the collector reports how many observations carried one. A
run that stamped some and not others produces a partial split, and partial is
reported rather than filled in.

DETERMINISM
===========
No clock. Periods are identified by an index the caller supplies. Observations
are held in insertion order, so two identical runs collect identical evidence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional, Sequence

from adaptive_apex.research.measurement_runner import BacktestOutput


class EvidenceMisuse(Exception):
    """Evidence was collected or read in an order that breaks a guarantee."""


@dataclass(frozen=True)
class Observation:
    """One period of a run."""

    index: int
    ret: float
    regime: Optional[str] = None


@dataclass(frozen=True)
class Trial:
    """One configuration that was tried. **Including the ones that lost.**"""

    config_id: str
    returns: tuple


class EvidenceCollector:
    """Accumulates what the measurements need, as a run produces it."""

    def __init__(self, *, strategy_id: str, run_id: str):
        if not str(strategy_id or "").strip() or not str(run_id or "").strip():
            raise EvidenceMisuse(
                "a collector needs a strategy id and a run id — evidence that "
                "cannot be joined to its run is evidence nobody can replay.")
        self.strategy_id = strategy_id
        self.run_id = run_id
        self._observations: list = []
        self._trials: list = []
        self._holdout = None
        self._seen_indices: set = set()
        self._assets: dict = {}

    # ── collecting ──────────────────────────────────────────────────

    def observe(self, *, index: int, ret: float,
                regime: Optional[str] = None) -> None:
        """Record one period. `regime` is explicit and never inferred."""
        if index in self._seen_indices:
            raise EvidenceMisuse(
                f"period {index} was already observed. A duplicated period "
                "double-counts a return and silently improves every measure "
                "computed from the series.")
        self._seen_indices.add(index)
        self._observations.append(
            Observation(index=index, ret=float(ret), regime=regime))

    def record_trial(self, *, config_id: str, returns: Sequence[float]) -> None:
        """Record one configuration's series — **including a losing one.**

        PBO measures whether the SELECTION was overfit, so a sweep that kept
        only its winner cannot be checked for overfitting at all. This is the
        one input whose absence is caused entirely by discarding evidence.
        """
        if not str(config_id or "").strip():
            raise EvidenceMisuse(
                "a trial needs a config id, or two configurations cannot be "
                "told apart in the record")
        if any(t.config_id == config_id for t in self._trials):
            raise EvidenceMisuse(
                f"config {config_id!r} was already recorded; a repeated "
                "configuration would be counted twice in the trial count "
                "that KC4 deflates for")
        self._trials.append(
            Trial(config_id=config_id, returns=tuple(map(float, returns))))

    def reserve_holdout(self, rows: Sequence, *, fraction: float = 0.25):
        """Reserve the most-recent span BEFORE anything looks at it.

        Delegates to `research/holdout.partition` rather than splitting here:
        one implementation of §46.9's boundary, and the thin-holdout reporting
        comes with it.
        """
        from adaptive_apex.research.holdout import partition

        if self._holdout is not None:
            raise EvidenceMisuse(
                "the holdout was already reserved. Re-partitioning after the "
                "development span has been used is how a boundary gets moved "
                "to suit a result.")
        self._holdout = partition(rows, fraction=fraction)
        return self._holdout

    def record_asset(self, *, asset: str, cleared_kc1: bool,
                     returns: dict, history_length: Optional[int] = None
                     ) -> None:
        """Record one asset's KC1 verdict and its DATED return series.

        **The cross-asset loop's collection point.** KC5 asks for a majority
        across a universe; a run that covered one asset cannot answer it, and
        the fix is to run the strategy per-asset and record each here rather
        than to weaken the criterion.

        `returns` must be DATE-KEYED. The shortlist primitive refuses a bare
        sequence, because a positional alignment pairs different calendar
        days across venues — measured 2026-08-20 as rho-bar 0.449 where the
        truth was 0.619, an error in the direction that flatters breadth.

        `history_length` is optional and feeds the length-comparability
        warning: §8 qualifies assets BY history length while maxDD grows with
        span, so the qualifier penalises the assets it selects for.
        """
        if not str(asset or "").strip():
            raise EvidenceMisuse("an asset needs a name to vote under")
        if asset in self._assets:
            raise EvidenceMisuse(
                f"{asset!r} was already recorded; a repeated asset would cast "
                "its vote twice in the KC5 electorate")
        if not hasattr(returns, "keys"):
            raise EvidenceMisuse(
                f"{asset}: returns must be date-keyed, not a bare sequence. "
                "A positional alignment pairs different calendar days across "
                "venues and flatters the correlation.")
        self._assets[asset] = {
            "cleared_kc1": bool(cleared_kc1), "returns": dict(returns),
            "history_length": history_length}

    # ── reading ─────────────────────────────────────────────────────

    @property
    def returns(self) -> tuple:
        return tuple(o.ret for o in self._observations)

    @property
    def trials(self) -> tuple:
        return tuple(t.returns for t in self._trials)

    @property
    def regime_coverage(self) -> float:
        """Fraction of observations carrying a declared regime."""
        if not self._observations:
            return 0.0
        stamped = sum(1 for o in self._observations if o.regime)
        return stamped / len(self._observations)

    def returns_by_regime(self) -> Optional[dict]:
        """None where nothing was stamped — not an empty dict.

        An empty split reads as "works everywhere"; None reads as "nobody
        looked", and `regime_performance` refuses the first for that reason.
        """
        if self.regime_coverage == 0.0:
            return None
        out: dict = {}
        for o in self._observations:
            if o.regime:
                out.setdefault(o.regime, []).append(o.ret)
        return out

    @property
    def development_rows(self) -> tuple:
        """**Raises until a holdout has been reserved.**

        This is the ordering constraint the module exists for: without it a
        caller can walk forward across the whole span, including the reserved
        window, and report the result as validated.
        """
        if self._holdout is None:
            raise EvidenceMisuse(
                "no holdout has been reserved, so there is no development "
                "span to read. §46.9 requires the reservation to happen "
                "FIRST and untouched — call `reserve_holdout()` before "
                "anything looks at the data.")
        return tuple(self._holdout.development)

    @property
    def holdout_reserved(self) -> bool:
        return self._holdout is not None

    # ── handing over ────────────────────────────────────────────────

    @property
    def asset_count(self) -> int:
        return len(self._assets)

    def to_output(self, **extra) -> BacktestOutput:
        """Build the runner's input from what was actually collected.

        Anything absent stays None so the runner reports it as a missing
        input with its own reason. **Nothing is defaulted or filled.**
        """
        return BacktestOutput(
            strategy_id=self.strategy_id, run_id=self.run_id,
            returns=self.returns or None,
            trial_returns=self.trials or None,
            development_rows=(tuple(self._holdout.development)
                              if self._holdout is not None else None),
            returns_by_regime=self.returns_by_regime(),
            regimes_declared_in_real_time=(
                True if self.regime_coverage > 0 else None),
            kc1_by_asset=({a: v["cleared_kc1"]
                           for a, v in self._assets.items()} or None),
            asset_returns=({a: v["returns"]
                            for a, v in self._assets.items()} or None),
            asset_history_lengths=(
                {a: v["history_length"] for a, v in self._assets.items()
                 if v["history_length"] is not None} or None),
            **extra)

    def coverage_note(self) -> str:
        """What this run captured, for a reader deciding whether to trust it."""
        parts = [f"{len(self._observations)} periods",
                 f"{len(self._trials)} trials",
                 f"{len(self._assets)} assets"]
        parts.append("holdout RESERVED" if self.holdout_reserved
                     else "NO HOLDOUT RESERVED")
        if self.regime_coverage == 0.0:
            parts.append("no regime labels")
        elif self.regime_coverage < 1.0:
            parts.append(f"regime labels on {self.regime_coverage:.0%} only")
        else:
            parts.append("regime labels complete")
        return " · ".join(parts)


def sweep(*, strategy_id: str, run_id: str, configurations: dict,
          evaluate: Callable) -> EvidenceCollector:
    """Run every configuration and keep them all. **The calibration loop's
    first half.**

    `configurations` maps config_id -> whatever `evaluate` needs;
    `evaluate(config)` returns that configuration's per-period return series.

    **Every configuration is recorded, winners and losers alike.** A sweep
    that returned only its best result would produce exactly the evidence gap
    S023 has — and would do it while looking like a thorough search.
    """
    if len(configurations) < 2:
        raise EvidenceMisuse(
            f"a sweep over {len(configurations)} configuration(s) is not a "
            "sweep. One configuration cannot be overfit by selection, and "
            "recording it as a sweep would claim a search that did not run.")
    collector = EvidenceCollector(strategy_id=strategy_id, run_id=run_id)
    for config_id in sorted(configurations):
        collector.record_trial(config_id=config_id,
                               returns=evaluate(configurations[config_id]))
    return collector
