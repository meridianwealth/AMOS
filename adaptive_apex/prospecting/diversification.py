"""A patch's marginal diversification against the held book (F321 / CL-1433,
contract clause C-O10, PROVISIONAL R-CL1433-1).

**THE GAP, NAMED BEFORE THE BUILD (R3).** The attention index multiplies by a
diversification factor (P-R26 -> C-O10, ruled: *"multiply by 1 minus downside
correlation to the live/passed book (the slot score's D)"*) and nothing
produced one: every patch entered at a 1.0 neutral prior, so a patch whose
drawdowns co-move with the book drew attention as if it diversified it fully.
Measured 2026-12-11 on the live stores (research/R-CL1433-1-life-and-
diversification-four-steps.md section 1): by the estimator below, 44 of 48
patches measure, mean D 0.656, minimum 0.498.

WHAT THIS DOES, AND WHAT IT REUSES. Nothing here estimates anything new:

* the BOOK is `research.held_book.load_held_book` — every tester-ADMITTED
  strategy's replayed daily net returns, running-score weighted: g4's object;
* the CORRELATION is `research.judge.g4_correlation_to_book` — the weighted
  mean LOWER-TAIL correlation R-CL-17/R-CL-18 rule, with R-CL-25's unmeasured
  pairs excluded and counted;
* the FORM is the slot score's: ``d = 1 - max(0, min(1, rho))``
  (`testing/scheduler.Candidate.score`), pinned equal by the gate's identity.

The only new choice is the BASKET: a patch has one index value, so it gets one
return per date, the equal-weight mean of its members' daily log returns on
that date (chosen a priori; the gate's arm M reports how a single member's D
compares). A basket shares its members' common factor and averages their own
noise away, so its tail correlation to a book is, if anything, HIGHER than a
typical member's — the conservative direction for a penalty.

UNMEASURED IS NOT 1.0 AND NOT 0.0 (R4 clause (c)). Where g4 reads no measured
pair (thin joint tails: the crypto patches today) or the book is empty (cold
start), the result is None with g4's own reason, and the index keeps its prior
and says C-O10 is unenforced for that patch.

DISCLOSED with the PROVISIONAL: under a bivariate normal, conditioning BOTH
series into their tails pulls the correlation toward zero (Malevergne &
Sornette, section 1.6.2), so the ruled estimator may understate dependence and
D over-credit diversification. Changing the estimator would re-open R-CL-17/18
and is not done here.

DETERMINISM: pure functions of the series and book supplied; no clock, no
randomness.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple


class DiversificationMisuse(Exception):
    pass


@dataclass(frozen=True)
class PatchDiversification:
    patch_id: str
    #: 1 - clip(rho, 0, 1) in [0, 1]; None = UNMEASURED (prior kept).
    value: Optional[float]
    #: g4's weighted mean lower-tail rho, None where unmeasured.
    rho: Optional[float]
    measured_pairs: int
    book_size: int
    unmeasured_weight_share: Optional[float]
    basis: str


def d_of(rho: float) -> float:
    """The slot score's D (T-R16, `scheduler.Candidate.score`), one copy."""
    return 1.0 - max(0.0, min(1.0, rho))


def basket_returns(members: Mapping[str, Sequence[Tuple[str, float]]]
                   ) -> dict:
    """Equal-weight mean of members' daily LOG returns per date. Each member is
    a date-sorted ``[(date, close), ...]``; a non-positive close breaks the
    pair it is in and is skipped, never read as a return."""
    sums: dict = {}
    for _name, rows in sorted(members.items()):
        for (_d0, p0), (d1, p1) in zip(rows, rows[1:]):
            if p0 > 0 and p1 > 0:
                s = sums.setdefault(d1, [0.0, 0])
                s[0] += math.log(p1 / p0)
                s[1] += 1
    return {d: s[0] / s[1] for d, s in sorted(sums.items())}


def patch_diversification(patch_id: str, basket: Mapping[str, float], *,
                          held_book: Sequence[tuple]) -> PatchDiversification:
    """C-O10 for one patch. `held_book` is `load_held_book`'s book, as g4
    takes it: ``(name, returns_by_date, running_score)`` per member."""
    from adaptive_apex.research.judge import g4_correlation_to_book
    if not basket:
        return PatchDiversification(
            patch_id, None, None, 0, len(held_book), None,
            "C-O10 unenforced: the patch has no member series in the cache")
    g4 = g4_correlation_to_book(dict(basket), held_book=held_book)
    if g4.trivially_passed or g4.correlation_to_book is None:
        why = ("the held book is empty (cold start)" if g4.trivially_passed
               else (g4.reason or "g4 measured no pair"))
        return PatchDiversification(
            patch_id, None, None, g4.measured_pairs, g4.book_size,
            g4.unmeasured_weight_share,
            f"C-O10 unenforced: downside correlation UNMEASURED — {why}")
    rho = g4.correlation_to_book
    value = d_of(rho)
    share = g4.unmeasured_weight_share
    basis = (f"diversification {value:.3f} = 1 - clip(lower-tail rho "
             f"{rho:.3f}) to the held book (C-O10, the slot score's D; g4's "
             f"estimator, q=0.10), {g4.measured_pairs}/{g4.book_size} member(s) "
             "measured"
             + (f", {share:.0%} of the book's weight unmeasured"
                if share else "")
             + "; equal-weight basket of the patch's members (a priori, "
               "PROVISIONAL R-CL1433-1)")
    return PatchDiversification(patch_id, value, rho, g4.measured_pairs,
                                g4.book_size, share, basis)
