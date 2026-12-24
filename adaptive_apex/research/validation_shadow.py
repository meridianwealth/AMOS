"""F01 / CL-1294 — the testing components a judged verdict never saw, recorded BESIDE it.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Six testing components are built and tested and reached
by no standing loop (`research/R-CL1294-testing-components-unreached.md` §2): the rolling
walk-forward, the sub-period edge decay, KC5's cross-asset vote and McLean-Pontiff's plateaus run
only from offline scripts, so a judged row answers none of their questions. What the system did in
their absence: `scripts/loop_background.judge_survivor` stored the verdict with the anchored
walk-forward, the holdout and the CL-827 inputs manifest, and the other questions were answered
only when a human ran `run_specifications.py` or a `backtest_*.py`.

**WHAT THIS RECORDS, ON EVERY JUDGED ROW, UNDER `validation`:**

  * `rolling` — the ROLLING walk-forward (`fold_refit.refit_reading(anchored=False)`) against the
    door's anchored one, each fold RE-FIT on its own training span, compared by the folds' own
    out-of-sample Sharpe (`RefitReading.walk_forward_only`) and read with `walk_forward`'s own
    diagnostic words. Only where a fold selector and a station exist, which is where the comparison
    means anything: `run_specifications.walk_forward_score` records that with fixed parameters the
    two *"score identically by construction. Measured: 0 of 24 tests showed any difference."*
  * `decay` — `edge_decay.trend` over the DEVELOPMENT returns only, so the holdout is read by the
    judge alone (CL-140's re-read finding).
  * `kc5`, `plateaus`, `durability` — each a STATED ABSENCE with its reason, never a missing key
    that reads as "not wired": KC5's ruled electorate (R-KILL-6, §8 Phase 2) is crypto top-10 and
    its series are not the judge's inputs; McLean-Pontiff's middle plateau needs a paper's SAMPLE
    END, which no store carries (`uu_finder.PUBLISHED_EFFECTS` carries publication dates for two
    clusters, the seam); `contradicts_durability_claim` needs a decay root that has no store.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** The row asks only that the components be reached.
This also (a) says on the row WHY a component did not run; (b) cannot move a door: `gates` is the
literal False, the block is built after the verdict is formed from values the verdict already has,
and a reading that raises is recorded as its error, never propagated into the judge; (c) has a
declared reader — `judged_validation(row)` below — so the record is not the undeclared-consumer
output Sculley et al. (2015) §2 warn of (the note §7a).

**STOP LINES (the note §5).** KC5 as a door, a decay figure as a retirement trigger, a rolling
advantage as a verdict change: each is a new number in a decision path and parks at the sitting.

DETERMINISM: no clock, no randomness; the same inputs give the same block.
"""
from __future__ import annotations

from typing import Callable, Mapping, Optional, Sequence

VERSION = "validation-shadow-1"

#: The words a judged row's block is keyed under, and the reader below reads.
KEY = "validation"


def _guard(fn: Callable[[], dict]) -> dict:
    """A shadow that raises is RECORDED as its error; the judge never sees the exception."""
    try:
        return fn()
    except Exception as exc:                                        # noqa: BLE001
        return {"formed": False, "reason": f"{type(exc).__name__}: {exc}"}


def rolling_reading(anchored, rolling) -> dict:
    """The rolling walk-forward beside the door's anchored one, both `fold_refit.RefitReading`.

    `rolling` may be a no-argument callable returning the reading, so the re-fit runs here, inside
    the guard, after the verdict (`judge_survivor` hands a thunk)."""
    if callable(rolling):
        rolling = rolling() if anchored is not None else None
    if anchored is None or rolling is None:
        return {"formed": False,
                "reason": ("no fold selector or no station build: the walk-forward is not re-fit "
                           "here, so rolling and anchored are identical by construction "
                           "(run_specifications.walk_forward_score, 0 of 24)")}
    from adaptive_apex.research import walk_forward as wf
    a = anchored.walk_forward_only()
    r = rolling.walk_forward_only()
    out = {"formed": True, "anchored": a, "rolling": r,
           "rolling_plan": rolling.plan_summary,
           "rolling_folds_selected": sum(1 for f in rolling.folds if f.selected),
           "anchored_folds_selected": sum(1 for f in anchored.folds if f.selected)}
    if a["sharpe_per_bar"] is None or r["sharpe_per_bar"] is None:
        out.update(formed=False, reason="fewer than two out-of-sample fold bars on one side")
        return out
    cmp_ = wf.WindowComparison(anchored_score=a["sharpe_per_bar"],
                               rolling_score=r["sharpe_per_bar"])
    out.update(rolling_advantage=cmp_.rolling_advantage, verdict=cmp_.verdict)
    return out


def decay_reading(dev_returns: Sequence[float]) -> dict:
    """`edge_decay.trend` over the development returns only."""
    from adaptive_apex.research import edge_decay as ed
    t = ed.trend(list(dev_returns))
    return {"formed": True, "window": "development only (the holdout is the judge's)",
            "periods": len(t.periods), "slope": t.slope,
            "decline_fraction": t.decline_fraction, "material": t.material,
            "material_bar": ed.MATERIAL_DECAY, "summary": t.summary()}


def kc5_reading(inst_key) -> dict:
    """KC5 is not formed in the loop, and why."""
    return {"formed": False, "instrument": str(inst_key),
            # F01 / CL-1681 (2026-12-24): this read "KC5's ruled electorate"; R-KILL-6
            # ruled the METHOD and left §8's universe qualifier open
            "reason": ("KC5's METHOD is ruled (R-KILL-6) but its electorate is not: §8's "
                       "qualifier (top-10 coins by history length) is left open by R-KILL-6 as "
                       "a §46.3 act, asked as R-CL1672-1; the judge is handed no other series, "
                       "and choosing an electorate for any class is that act"),
            "method": "research/cross_asset_validation.evaluate (offline: run_specifications.py)"}


def plateau_reading(family) -> dict:
    """McLean-Pontiff's three plateaus are not formed, and which seam would form them."""
    from adaptive_apex.research import uu_finder as uu
    dated = sorted({f for e in uu.PUBLISHED_EFFECTS.values() for f in e.known_families})
    return {"formed": False, "family": str(family),
            "reason": ("no store carries a paper's SAMPLE END, which the out-of-sample plateau "
                       "needs; feeding pre/post publication as in-sample/out-of-sample would "
                       "mislabel the two causes the design separates"),
            "publication_dates_on_record_for": dated,
            "seam": "research/uu_finder.PUBLISHED_EFFECTS (published_on per citation)"}


def durability_reading() -> dict:
    return {"formed": False,
            "reason": ("edge_decay.contradicts_durability_claim needs the scorecard's decay root "
                       "(dimension 4); no store of it exists"),
            "seam": "research/edge_decay.DecayTrend.contradicts_durability_claim"}


def block(*, family, inst_key, dev_returns: Sequence[float],
          anchored=None, rolling=None) -> dict:
    """The judged row's `validation` block. Recorded; `gates` is False and no door reads it."""
    return {
        "version": VERSION,
        "gates": False,
        "rolling": _guard(lambda: rolling_reading(anchored, rolling)),
        "decay": _guard(lambda: decay_reading(dev_returns)),
        "kc5": _guard(lambda: kc5_reading(inst_key)),
        "plateaus": _guard(lambda: plateau_reading(family)),
        "durability": _guard(durability_reading),
        "basis": "research/R-CL1294-testing-components-unreached.md",
    }


def judged_validation(row: Mapping) -> Optional[dict]:
    """THE DECLARED READER: a judged row's validation block, or None on a row written before it."""
    v = row.get(KEY)
    return dict(v) if isinstance(v, Mapping) else None
