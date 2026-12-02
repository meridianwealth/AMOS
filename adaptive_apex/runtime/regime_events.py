"""EVT-013 RegimeStateChanged — fires on a change in the DISTRIBUTION.

§21, ruled: *"A transition is a change in the distribution, not a switch
between labels."* This module is that sentence made executable.

THE CRITERION — PROPOSED 2026-08-13, AWAITING RATIFICATION
-----------------------------------------------------------
The event fires where EITHER holds:

  (a) THE SUPPORT SET CHANGED — a state entered or left the distribution.
  (b) TOTAL VARIATION DISTANCE >= 0.10 between the prior and new
      distributions, TV = 1/2 * sum |p_new(s) - p_prior(s)| over the union
      of their supports.

*Provenance (R1): CHOSEN A PRIORI from the failure mode §21 names. Not derived
from data; no external source is cited and none is claimed.*

**Why total variation.** It is the standard distance between two probability
distributions, bounded in [0, 1], and it has a reading in the terms this
system already uses: it is the largest difference in probability the two
distributions assign to any event. A distance that was unbounded, or that
needed a scale nobody had set, would put a figure in the record that no reader
could check.

**Why 0.10, and why the floor is the point.** §21's prohibition is that the
event must not fire on a label switch the distribution does not substantiate.
A dominant-state switch happens when the top two cross, and **two states can
cross on an arbitrarily small movement** — a distribution at {0.501, 0.499}
becoming {0.499, 0.501} has flipped its declared regime while moving 0.002.
Any TV threshold strictly above zero makes that class of event impossible to
fire, which is the guarantee wanted; 0.10 is set high enough that estimator
jitter and float noise cannot reach it, and low enough that a distribution can
move materially without a label change and still be reported. **The converse
case §21 also names is covered by construction**: a distribution that moves
past the threshold without changing its dominant state fires, because the
criterion never consults the label at all.

**Why the support set is an independent trigger.** A state entering or leaving
is a change in KIND rather than degree — the system has begun, or stopped,
considering a possibility. TV can be small when the entering state carries
little mass, so a distance test alone would miss it.

WHAT THIS MODULE DOES NOT DO
-----------------------------
No consumer is required and none is wired. Existing and firing correctly is
the deliverable; connecting regime to scoring or to the kernel is explicitly
DEFERRED and, when it comes, connects from outside the byte-pin.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional

from adaptive_apex.runtime.regime_assess import RegimeCall


EVENT_REGIME_STATE_CHANGED = "REGIME_STATE_CHANGED"

#: PROPOSED 2026-08-13, awaiting ratification. *(Dated note, 2026-12-02, F25 / CL-918: R-CL918-1
#: option (a), RULED by Hussain, ledger note 6d451fde: it stays PROPOSED until a production consumer
#: is first wired to EVT-013 with a measured rate of fires under an unchanged regime. Ruling R-COV-12
#: MENTIONS this 0.10 and does not set it; its "ratified" was the ledger's word, corrected in the
#: register. research/R-CL918-evt013-criterion-proposed-or-ratified.md.)* See the module docstring for the
#: derivation; the floor's job is to make an unsubstantiated label switch
#: impossible to fire, and any value strictly above zero achieves that.
TOTAL_VARIATION_THRESHOLD = 0.10


def total_variation(prior: Mapping[str, float],
                    new: Mapping[str, float]) -> float:
    """`1/2 * sum |p_new(s) - p_prior(s)|` over the union of the supports.

    Absent states count as zero, which is what makes the union the right
    domain: a state present in one distribution and absent from the other has
    moved by its full mass, and treating it as unchanged would hide exactly
    the case the support-set trigger exists for.
    """
    states = set(prior) | set(new)
    return 0.5 * math.fsum(
        abs(float(new.get(s, 0.0)) - float(prior.get(s, 0.0))) for s in states)


@dataclass(frozen=True)
class RegimeStateChanged:
    """EVT-013. Carries BOTH calls — a change is a relation between two.

    An event carrying only the new call states that something changed without
    stating from what, which is not a transition record.
    """

    prior: RegimeCall
    new: RegimeCall
    total_variation: float
    support_changed: bool
    #: How many trailing observations agreed with the new regime when this
    #: transition fired. **`None` means NOT COUNTED, never zero** — a caller
    #: that supplied no observation window has not observed one supporting
    #: observation, and reporting 0 or 1 there would be a measurement nobody
    #: took. See `detect()`.
    supporting_observations: Optional[int] = None

    @property
    def kind(self) -> str:
        return EVENT_REGIME_STATE_CHANGED

    @property
    def label_changed(self) -> bool:
        """Whether the declared-regime projection moved. REPORTED, NEVER THE
        TRIGGER — it is recorded so a reader can see that a fired event
        sometimes involves no label change and a label change sometimes fires
        no event."""
        return self.prior.declared_regime != self.new.declared_regime

    def detail(self) -> dict:
        return {
            "total_variation": self.total_variation,
            "support_changed": self.support_changed,
            "label_changed": self.label_changed,
            "prior": dict(self.prior.distribution),
            "new": dict(self.new.distribution),
            "prior_conviction": self.prior.conviction,
            "new_conviction": self.new.conviction,
            "effective_at": self.new.effective_at,
            "computed_at": self.new.computed_at,
            "supporting_observations": self.supporting_observations,
        }


#: Trailing observations that must agree with the new regime before a
#: transition may fire, when an observation window is supplied.
#:
#: R1 — BASIS: **chosen a priori**, and the reasoning is stated because no
#: measurement informed it. One observation cannot distinguish a regime change
#: from a single noisy bar: the smallest window in which "it persisted" is a
#: claim at all is two. This figure is derived independently of
#: `rg2_1_oracle`'s own "more than one", which reaches the same number from
#: the stressor rather than from the mechanism — **a build scoped to the
#: check would have imported the oracle's figure instead of deriving one.**
MIN_SUPPORTING_OBSERVATIONS = 2


def _supporting(observations, declared: str) -> int:
    """Trailing observations agreeing with `declared`, counted from the end.

    Trailing rather than total: a regime supported by five of the last twenty
    observations, none of them recent, has not persisted — it recurred. The
    count stops at the first disagreement, which is what makes it a
    persistence measure rather than a frequency one.
    """
    count = 0
    for observed in reversed(list(observations)):
        label = getattr(observed, "declared_regime", observed)
        if label != declared:
            break
        count += 1
    return count


def _confirmed_before(observations, run: int, min_supporting: int):
    """The last call of the most recent CONFIRMED regime before the trailing
    run, or `None` where the window does not show one (F248 / CL-924).

    `run` is the length of the trailing run (`_supporting`'s count). Walking
    back from the call before it, runs of one label are measured; the first
    run of at least `min_supporting` is the regime the window last confirmed,
    and its LAST call is what the confirmed change is measured from. A run
    shorter than `min_supporting` was never confirmed (a refused spike), so
    it is stepped over: a reversion from a refused spike is not a change.

    `None` where no run before the trailing one reaches `min_supporting`
    inside the window, or where that call is a bare label with no
    distribution to measure a distance from. The detector then says nothing
    new, as before this function existed: a window too short to show the
    regime it left cannot state what the change was FROM.
    """
    seq = list(observations)
    i = len(seq) - run - 1
    while i >= 0:
        label = getattr(seq[i], "declared_regime", seq[i])
        j = i
        while j >= 0 and getattr(seq[j], "declared_regime", seq[j]) == label:
            j -= 1
        if i - j >= min_supporting:
            anchor = seq[i]
            return anchor if hasattr(anchor, "distribution") else None
        i = j
    return None


def _criterion(prior: RegimeCall, new: RegimeCall, threshold: float):
    """(fires, total variation, support changed) for one pair: the module's
    criterion, decided on the distributions and never on the label."""
    tv = total_variation(prior.distribution, new.distribution)
    support_changed = set(prior.distribution) != set(new.distribution)
    return (support_changed or tv >= threshold), tv, support_changed


def detect(prior: Optional[RegimeCall], new: RegimeCall, *,
           threshold: float = TOTAL_VARIATION_THRESHOLD,
           observations=None,
           min_supporting: int = MIN_SUPPORTING_OBSERVATIONS
           ) -> Optional[RegimeStateChanged]:
    """The event, or `None` where the distribution has not changed enough.

    `prior=None` returns `None`: the first call of a run is not a transition,
    and firing there would report a change from nothing.

    **PERSISTENCE, WHEN A WINDOW IS SUPPLIED (2026-08-21).** `observations` is
    the trailing sequence of calls — or bare regime labels — leading up to and
    including `new`. Given one, the detector counts how many agree with the
    new regime and **REFUSES TO FIRE below `min_supporting`.**

    **REFUSING IS THE MECHANISM; REPORTING IS NOT.** `rg2_1_oracle` asks only
    that the number be present and at least two, which a detector could
    satisfy by firing on one observation and honestly reporting `1`. That
    detector would have recorded its own defect rather than prevented it. The
    surplus here is the refusal: a transition resting on a single observation
    does not become an event at all.

    **`observations=None` KEEPS EVERY EXISTING CALLER UNCHANGED**, and reports
    `supporting_observations=None` — not counted, which is a different fact
    from counted-and-found-one and is recorded as such.

    **A REFUSED CHANGE IS DELAYED, NOT DELETED (F248 / CL-924, 2026-11-20).**
    The refusal above, applied to two successive calls alone, lost every
    change that completes in one bar: refused on its first bar for one
    supporting observation, and on the next the prior call is already in the
    new regime, so nothing moved between the pair. The window is the memory
    that was missing. On the bar the new regime's trailing run first reaches
    `min_supporting`, the new call is also measured against the last call of
    the regime the window last CONFIRMED (`_confirmed_before`), and where the
    criterion holds there, the event fires with THAT call as its prior: the
    change is reported `min_supporting - 1` bars late, against the regime it
    left. A spike that reverts is never confirmed, so it never fires, and its
    reversion is not a change either. Where the confirmed measure does not
    fire, the successive pair is decided exactly as before, so every bar that
    fired before the fix still fires (on a confirming bar its prior may now
    be the regime left rather than the previous call). Where the window does not
    reach back to a confirmed regime, nothing new fires, and that limit is
    the caller's to size.
    """
    if prior is None:
        return None
    fires, tv, support_changed = _criterion(prior, new, threshold)

    supporting = None
    if observations is not None:
        supporting = _supporting(observations, new.declared_regime)
        if supporting < min_supporting:
            return None
        if supporting == min_supporting:
            left = _confirmed_before(observations, supporting, min_supporting)
            if (left is not None
                    and left.declared_regime != new.declared_regime):
                c_fires, c_tv, c_support = _criterion(left, new, threshold)
                if c_fires:
                    return RegimeStateChanged(
                        prior=left, new=new, total_variation=c_tv,
                        support_changed=c_support,
                        supporting_observations=supporting)

    if not fires:
        return None
    return RegimeStateChanged(prior=prior, new=new, total_variation=tv,
                              support_changed=support_changed,
                              supporting_observations=supporting)
