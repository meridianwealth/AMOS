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
    *(Dated note, 2026-12-24, F01 / CL-1673: the plateaus now FORM where a citation carries its
    sample as read in full (Bianchi, Babiak & Dickerson 2022: crypto, 2017-03-01..2022-03-01),
    on a cell of the market it sampled; everywhere else they stay a stated absence naming the
    missing input. The durability check stays absent: no store of the panel's decay root exists.)*

  * `cpcv` (F300 / CL-1304, 2026-12-24) — the station re-fit on every split of a combinatorially
    purged cross-validation of the DEVELOPMENT span (`fold_refit.cpcv_reading`, `research/cpcv.py`),
    assembled into paths, each path's own Sharpe recorded beside the anchored walk-forward's one
    figure: the distribution a single out-of-sample path cannot give. Only where a fold selector and
    a station exist, as for `rolling`. The paths are not independent and the block says so.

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


def cpcv_reading(anchored, cpcv) -> dict:
    """F300 / CL-1304: the CPCV path distribution beside the door's anchored walk-forward.

    `cpcv` may be a no-argument callable returning a `fold_refit.CpcvReading`, so the re-fits run
    here, inside the guard, after the verdict (`judge_survivor` hands a thunk). Decides nothing:
    no pass or fail word, and the paths' spread carries no interval (`cpcv.NOT_INDEPENDENT`)."""
    if callable(cpcv):
        cpcv = cpcv() if anchored is not None else None
    if anchored is None or cpcv is None:
        return {"formed": False,
                "reason": ("no fold selector or no station build: nothing is re-fit here, so no "
                           "split can be read")}
    rec = cpcv.record()
    return {"formed": True, **rec, "anchored_walk_forward": anchored.walk_forward_only()}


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


def _market(inst_key) -> Optional[str]:
    """The market a paper's sample must match. R1 — chosen a priori: `.CC` is the estate's
    crypto vendor suffix (`compliance/crypto_screening.SECTION8_VENDOR_SUFFIXES`); every
    other spelling is read as NOT crypto, which forms nothing, never a wrong plateau."""
    from adaptive_apex.compliance.crypto_screening import SECTION8_VENDOR_SUFFIXES
    return "crypto" if str(inst_key or "").upper().endswith(SECTION8_VENDOR_SUFFIXES) else None


def plateau_reading(family, inst_key=None, dev_dated: Optional[Sequence] = None) -> dict:
    """McLean-Pontiff's three plateaus over the DEVELOPMENT returns, where a paper's sample is on
    record (F01 / CL-1673), else a stated absence naming what is missing.

    The boundaries are the paper's: in-sample = its own sample (`sample_start`..`sample_end`),
    out-of-sample = after its sample and up to publication, post-publication = after
    `published_on`. Bars before `sample_start` belong to no plateau and are counted apart.
    R1 — chosen a priori: a paper bounds only the market it sampled (`_market`), and where two
    papers apply the EARLIEST published is taken (McLean & Pontiff date a predictor by its
    original study). The reading is the strategy's OWN returns split on the paper's dates; it
    records counts and decides nothing.
    """
    from adaptive_apex.research import uu_finder as uu
    from adaptive_apex.research import edge_decay as ed
    dated = sorted({f for e in uu.PUBLISHED_EFFECTS.values() for f in e.known_families})
    base = {"formed": False, "family": str(family), "instrument": str(inst_key),
            "publication_dates_on_record_for": dated,
            "seam": ("research/uu_finder.PUBLISHED_EFFECTS (sample_start, sample_end, "
                     "sample_market per citation)")}
    cites = [c for e in uu.PUBLISHED_EFFECTS.values() if str(family) in e.known_families
             for c in e.citations]
    if not cites:
        return {**base, "reason": f"no published effect on record names the family {family!r}"}
    sampled = [c for c in cites if c.sample_end]
    if not sampled:
        return {**base, "reason": (
            "no citation for this family carries a SAMPLE END read in full ("
            + "; ".join(c.label() for c in cites) + "), which the out-of-sample plateau "
            "needs; feeding pre/post publication as in-sample/out-of-sample would mislabel the "
            "two causes the design separates")}
    market = _market(inst_key)
    fit = sorted((c for c in sampled if c.sample_market == market), key=lambda c: c.published_on)
    if not fit:
        return {**base, "reason": (
            "the papers with a sample on record sampled "
            + ", ".join(sorted({c.sample_market for c in sampled})) + "; this instrument's market "
            f"is {market or 'not one of them'}, and a paper's dates bound only the market it sampled")}
    c = fit[0]
    bnd = {"sample_start": c.sample_start, "sample_end": c.sample_end,
           "published_on": c.published_on}
    pre, ins, oos, post = [], [], [], []
    for d, r in (dev_dated or ()):
        day = str(d)[:10]
        (pre if c.sample_start and day < c.sample_start else
         ins if day <= c.sample_end else
         oos if day <= c.published_on else post).append(float(r))
    counts = {"pre_sample_excluded": len(pre), "in_sample": len(ins),
              "out_of_sample": len(oos), "post_publication": len(post)}
    out = {**base, "citation": c.label(), "boundaries": bnd, "counts": counts,
           "window": "development only (the holdout is the judge's, so post-publication excludes it)"}
    if not ins or not oos:
        return {**out, "reason": ("the development window does not reach both the paper's sample "
                                  "and the span after it; with one plateau there is no drop to "
                                  "attribute")}
    tp = ed.three_plateau(in_sample=ins, out_of_sample=oos, post_publication=post or None)
    return {**out, "formed": True, "in_sample_mean": tp.in_sample_mean,
            "out_of_sample_mean": tp.out_of_sample_mean,
            "post_publication_mean": tp.post_publication_mean,
            "fitting_illusion": tp.fitting_illusion, "competed_away": tp.competed_away,
            "summary": tp.summary()}


def durability_reading() -> dict:
    return {"formed": False,
            "reason": ("edge_decay.contradicts_durability_claim needs the scorecard's decay root "
                       "(dimension 4); no store of it exists"),
            "seam": "research/edge_decay.DecayTrend.contradicts_durability_claim"}


def block(*, family, inst_key, dev_returns: Sequence[float],
          anchored=None, rolling=None, dev_dated: Optional[Sequence] = None,
          cpcv=None) -> dict:
    """The judged row's `validation` block. Recorded; `gates` is False and no door reads it.
    `dev_dated` (F01 / CL-1673): the development returns WITH their dates, for the plateaus.
    `cpcv` (F300 / CL-1304): a `fold_refit.CpcvReading` or a thunk returning one."""
    return {
        "version": VERSION,
        "gates": False,
        "rolling": _guard(lambda: rolling_reading(anchored, rolling)),
        "decay": _guard(lambda: decay_reading(dev_returns)),
        "kc5": _guard(lambda: kc5_reading(inst_key)),
        "plateaus": _guard(lambda: plateau_reading(family, inst_key, dev_dated)),
        "durability": _guard(durability_reading),
        "cpcv": _guard(lambda: cpcv_reading(anchored, cpcv)),        # F300 / CL-1304
        "basis": "research/R-CL1294-testing-components-unreached.md",
    }


def judged_validation(row: Mapping) -> Optional[dict]:
    """THE DECLARED READER: a judged row's validation block, or None on a row written before it."""
    v = row.get(KEY)
    return dict(v) if isinstance(v, Mapping) else None
