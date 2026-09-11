"""H70 — problem migration and bounded residual search (v10 step 33;
extends H39/H59, wire-do-not-duplicate: the chain and certificates are
untouched).

THE GAP, NAMED BEFORE THE BUILD (R3): the false-closure check (H39)
proves the ORIGINAL symptom is gone on a fresh seed — it cannot see a
fault that MOVED: a fix that pushes the failure one component
downstream closes clean, and the relocated fault returns later as an
"unrelated" finding with its history amputated (the sim's B2 class:
23.4 vs 3.5 damage-days). What this mechanism does that the planted
check does not require: the residual search is BOUNDED BY MEASUREMENT
(unbounded per-closure search costs ~5x for marginal recall — the v10
break-test arithmetic), with the full adversarial sweep explicitly
scheduled at the weekly heavy tier rather than silently dropped — a
bounded search that doesn't name what it deferred is a coverage claim
it didn't earn.

Determinism: probes are caller-supplied callables; seeds explicit.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .finding import FindingMalformed

#: The bounded per-closure residual set (H70's ruled composition).
BOUNDED_SET = ("original_fresh_seed", "adjacent_same_class",
               "named_non_events")


@dataclass(frozen=True)
class ResidualResult:
    """One closure's migration re-search. ``migrated_to`` non-None means
    the closure is NOT a success — the fault found a new home and the
    finding reopens at the new locus with its history intact."""
    closed_ok: bool
    migrated_to: Optional[str]
    probes_run: Tuple[str, ...]
    deferred_to_weekly: str
    detail: str


def residual_search(*, closure_id: str,
                    original_reprobe: Callable[[int], bool],
                    fresh_seed: int,
                    adjacent_probes: Dict[str, Callable[[], bool]],
                    non_event_probes: Dict[str, Callable[[], bool]],
                    downstream_path: Sequence[str],
                    path_probe: Callable[[str], bool],
                    ) -> ResidualResult:
    """H70's bounded close-time search.

    Three legs per closure (BOUNDED_SET): the original on a fresh seed
    (H39, unchanged in meaning), the adjacent cases of the same class,
    and a NAMED small set of non-events (a residual search with no
    quiet-world control can't tell migration from noise). Plus the
    migration walk: ``path_probe`` answers "is this component healthy"
    for each downstream component IN ORDER, and the first unhealthy one
    is the fault's candidate new home — the walk runs the WHOLE path
    (H74's never-stop-at-first-healthy applies to unhealthy too: the
    EARLIEST divergence is the answer, so we walk in causal order and
    stop at the first failure, which is earliest by construction).

    The full adversarial and boundary sweep is NOT run here and is not
    pretended: it is returned as the named weekly deferral.
    """
    if not adjacent_probes:
        raise FindingMalformed(
            "H70: the adjacent-same-class leg may not be empty — a "
            "closure with no adjacency check cannot claim its class")
    if not non_event_probes:
        raise FindingMalformed(
            "H70: the named non-event leg may not be empty — without a "
            "quiet-world control, migration is indistinguishable from "
            "noise")
    probes: List[str] = []
    if not original_reprobe(fresh_seed):
        return ResidualResult(
            closed_ok=False, migrated_to=None,
            probes_run=("original_fresh_seed",),
            deferred_to_weekly="n/a — close refused before the sweep",
            detail=f"{closure_id}: original re-fails on fresh seed "
                   f"{fresh_seed} — the H39 route (reopen), not "
                   "migration")
    probes.append("original_fresh_seed")
    for name, probe in adjacent_probes.items():
        probes.append(f"adjacent:{name}")
        if not probe():
            return ResidualResult(
                closed_ok=False, migrated_to=name, probes_run=tuple(probes),
                deferred_to_weekly="weekly heavy tier: full adversarial "
                                   "+ boundary sweep",
                detail=f"{closure_id}: adjacent case {name} now fails — "
                       "the fault's class survived the fix (H70)")
    for name, probe in non_event_probes.items():
        probes.append(f"non_event:{name}")
        if not probe():
            return ResidualResult(
                closed_ok=False, migrated_to=name, probes_run=tuple(probes),
                deferred_to_weekly="weekly heavy tier: full adversarial "
                                   "+ boundary sweep",
                detail=f"{closure_id}: non-event {name} now FIRES — the "
                       "fix moved the failure into previously quiet "
                       "territory (H70 migration)")
    for component in downstream_path:
        probes.append(f"path:{component}")
        if not path_probe(component):
            return ResidualResult(
                closed_ok=False, migrated_to=component,
                probes_run=tuple(probes),
                deferred_to_weekly="weekly heavy tier: full adversarial "
                                   "+ boundary sweep",
                detail=f"{closure_id}: causal-path walk finds "
                       f"{component} unhealthy — the fault's new home; "
                       "a remediation that moves the failure downstream "
                       "is not a success (H70); reopen AT THE NEW LOCUS "
                       "with history intact")
    return ResidualResult(
        closed_ok=True, migrated_to=None, probes_run=tuple(probes),
        deferred_to_weekly="weekly heavy tier: full adversarial + "
                           "boundary sweep (named, scheduled, not "
                           "pretended)",
        detail=f"{closure_id}: bounded residual clean — original, "
               f"{len(adjacent_probes)} adjacent, "
               f"{len(non_event_probes)} non-events, "
               f"{len(downstream_path)}-hop path walk")
