"""Clustering review — §46.2's effective N, and when to stop trusting it.

Built 2026-08-07 on a ruling by Hussain, open item #58: *"we can have an ICC
value set when everything is coherent and working fine but then set a threshold
on when things need to be put on performance review which is where we go in and
fix issues"*, with the review effect ruled as *"it should flag but also monitor
if this will cause problems in an upcoming milestone or work order step which is
then it should block"*.

WHAT THIS SEPARATES, AND WHY
-----------------------------
§46.2 currently makes one number do two jobs. It is read as *"how much
independent evidence does the suite carry"* — a coverage measure — while being
computed from an ICC measured on the run's own verdicts, which makes it a
measure of something else entirely.

`scripts/icc_sensitivity.py` shows how far apart those two things are. Holding
coverage fixed at 76 scenarios and changing only WHICH verdicts fail, effective
N ranges **23.00 to 76.00**. Four failures spread one-per-family report a
HIGHER effective N (76.00) than two failures concentrated in one family
(44.36) — more failures, more effective evidence. Closing #56 or #57, either
alone, would move it 44.36 -> 76.00 without a scenario being added.

So the two jobs are split:

  * **The criterion** uses a FIXED planning ICC and is therefore a pure function
    of coverage. It cannot be moved by fixing an oracle.
  * **The review** watches for the condition that would void the planning
    assumption, and says so, without silently changing the criterion.

WHY THE MEASURED ICC IS NOT USED FOR EITHER
--------------------------------------------
It cannot serve as the trigger either, which is worth stating because it is the
obvious candidate. `estimate_icc` is a one-way ANOVA clipped at zero, and on
binary verdicts at one run per scenario it is effectively a two-valued function:

    8 failures across 8 families -> ICC 0.0000
    2 failures inside one family -> ICC 0.3096
    4 failures inside one family -> ICC 1.0000
    8 failures across 2 whole families -> ICC 1.0000

It reads 0 whenever failures are spread and 1 whenever whole families fail. That
is a whole-family-failure detector, not a clustering measurement — which is
**open item #50's defect** (rate-based ICC is unsatisfiable on deterministic
single-run oracles) showing up as a number rather than as an argument.

`concentration` below measures the same thing directly and monotonically, with
no ANOVA and no distributional assumption.
"""

from __future__ import annotations

import collections
from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence

#: The ICC the suite was SIZED on. **Primary source cited:** ARCH-06 §46.2 v1.3
#: — *"The provisional registration target is 176 nominal scenarios in 44
#: families of 4, sized to hold 80 effective at ICC 0.40"*, and its sizing table
#: (0.15->116/29, 0.25->140/35, 0.30->152/38, 0.40->176/44, 0.50->200/50).
#: Not chosen here and not measured here: it is the published basis of the
#: register's own size, which is what makes it the right constant to price the
#: register against.
PLANNING_ICC = 0.40

#: §46.2's floor. Same source.
MIN_EFFECTIVE_N = 80

REVIEW_NOT_TRIGGERED = "REVIEW_NOT_TRIGGERED"
REVIEW_FLAGGED = "REVIEW_FLAGGED"
REVIEW_BLOCKING = "REVIEW_BLOCKING"


def concentration(verdicts_by_family: Mapping[str, Sequence[bool]]) -> float:
    """Failures per family that has one. 1.0 is spread, `m` is fully clustered.

    The statistic the measured ICC is reaching for and cannot express. At a
    family size of 4: **1.0** means every failure sits in a different family and
    each cost the suite one scenario's worth of evidence; **4.0** means whole
    families failed together, and each of those cost four scenarios' worth while
    telling you what one scenario would have.

    Returns 0.0 when nothing failed — no failures is not concentration 1.0, and
    reporting it as such would put a clean run on the same scale as a spread
    one.
    """
    failures, affected = 0, 0
    for verdicts in verdicts_by_family.values():
        n_fail = sum(1 for passed in verdicts if not passed)
        if n_fail:
            failures += n_fail
            affected += 1
    return failures / affected if affected else 0.0


def whole_family_failures(
        verdicts_by_family: Mapping[str, Sequence[bool]]) -> tuple:
    """Families in which EVERY scenario failed, sorted.

    **This is the trigger, and it is structural rather than chosen.** A family
    that fails in its entirety has delivered one piece of evidence and not four
    — which is precisely the quantity the design effect exists to model — so the
    sizing that assumed four is void for that family by definition. No threshold
    is picked, and R1 needs no provenance line for a number that was never
    selected.
    """
    return tuple(sorted(f for f, v in verdicts_by_family.items()
                        if v and not any(v)))


def effective_n_on_planning_basis(nominal: int, m: float = 4.0) -> tuple:
    """§46.2's DEFF at the PLANNING ICC. Returns (effective_n, deff).

    At m=4 the design effect is a constant 2.20, so effective N is `nominal /
    2.2` and nothing else. 176 nominal resolves to exactly 80.00, which is the
    sizing §46.2 states — the criterion and the register's size agree by
    construction rather than by measurement.
    """
    deff = 1.0 + (m - 1.0) * PLANNING_ICC
    return nominal / deff, deff


@dataclass(frozen=True)
class ClusteringReview:
    """Whether the sizing assumption still holds, and what follows if not."""
    triggered: bool
    concentration: float
    affected_families: tuple = ()
    #: Families the review touches that an OPEN milestone declares it needs.
    blocking_families: tuple = ()
    #: True only when a dependency declaration was actually supplied. Without
    #: one, "not blocking" means "not known to block", and the two must not
    #: read the same.
    dependencies_known: bool = False
    notes: tuple = ()

    @property
    def blocking(self) -> bool:
        return bool(self.triggered and self.blocking_families)

    @property
    def status(self) -> str:
        if not self.triggered:
            return REVIEW_NOT_TRIGGERED
        return REVIEW_BLOCKING if self.blocking else REVIEW_FLAGGED

    def summary(self) -> str:
        if not self.triggered:
            return (f"no clustering review — no family failed entirely "
                    f"(concentration {self.concentration:.2f})")
        head = (f"{self.status}: {', '.join(self.affected_families)} failed "
                f"entirely, concentration {self.concentration:.2f}")
        if self.blocking:
            return (head + f" — BLOCKS, declared as needed by an open "
                    f"milestone: {', '.join(self.blocking_families)}")
        if not self.dependencies_known:
            return (head + " — FLAGS only. No dependency declaration was "
                    "supplied, so whether this blocks an upcoming milestone is "
                    "NOT KNOWN rather than answered no")
        return head + " — FLAGS only; no open milestone declares these families"


def review_clustering(verdicts_by_family: Mapping[str, Sequence[bool]], *,
                      dependencies: Optional[Mapping[str, Sequence[str]]] = None,
                      open_milestones: Sequence[str] = ()) -> ClusteringReview:
    """Run the review.

    `dependencies` maps a milestone to the scenario families it declares it
    needs; `open_milestones` names those not yet complete. **Both default to
    absent, and the review then FLAGS rather than blocks** — Hussain's ruling is
    that a review blocks when it would cause problems in an upcoming milestone,
    and with no declaration supplied that question has not been answered. The
    review says so in its own summary rather than reporting a quiet pass.

    Neither is hardcoded here on purpose. The milestone plan is vault
    reference and this repo is code; copying its dependency map into a module
    would be a second copy of a source of truth, which is R-002's own shape.
    `scripts/extract_milestone_dependencies.py` derives it into `artifacts/`
    instead, where evidence belongs.
    """
    affected = whole_family_failures(verdicts_by_family)
    conc = concentration(verdicts_by_family)
    if not affected:
        return ClusteringReview(triggered=False, concentration=conc,
                                dependencies_known=dependencies is not None)

    blocking: list = []
    notes: list = []
    if dependencies is not None:
        needed = set()
        for milestone in open_milestones:
            needed.update(dependencies.get(milestone, ()))
        blocking = sorted(set(affected) & needed)
        if not open_milestones:
            notes.append("a dependency map was supplied but no milestone was "
                         "declared open, so nothing could block")
    else:
        notes.append("no dependency map supplied — blocking is UNDETERMINED")

    return ClusteringReview(
        triggered=True, concentration=conc, affected_families=affected,
        blocking_families=tuple(blocking),
        dependencies_known=dependencies is not None, notes=tuple(notes))


def verdicts_by_family(scenario_results) -> dict:
    """Group scored results into {family: [passed, ...]}."""
    out = collections.defaultdict(list)
    for r in scenario_results:
        out[r.family_id].append(r.verdict == "PASS")
    return dict(out)
