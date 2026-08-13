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

#: PROPOSED 2026-08-13, awaiting ratification. See the module docstring for the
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
        }


def detect(prior: Optional[RegimeCall], new: RegimeCall, *,
           threshold: float = TOTAL_VARIATION_THRESHOLD
           ) -> Optional[RegimeStateChanged]:
    """The event, or `None` where the distribution has not changed enough.

    `prior=None` returns `None`: the first call of a run is not a transition,
    and firing there would report a change from nothing.
    """
    if prior is None:
        return None
    tv = total_variation(prior.distribution, new.distribution)
    support_changed = set(prior.distribution) != set(new.distribution)
    if not support_changed and tv < threshold:
        return None
    return RegimeStateChanged(prior=prior, new=new, total_variation=tv,
                              support_changed=support_changed)
