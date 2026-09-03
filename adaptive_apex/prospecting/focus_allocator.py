"""The focus allocator — top-k by index within the governor's budget, with
the standing shadow challenge. The fabric's decision-maker.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The index scores patches
(attention_index), the governor authorises spend (budget_governor), the
frontier remembers the passed-over (frontier) — and nothing DECIDES. What
the system does in its absence: the table ranks by raw sentinel statistics
and every rank_basis admits it.

WHAT ONE ALLOCATION DOES
=========================
1. Computes every patch's index and writes an INDEX_VALUE row per patch —
   the ledger, not this module's return value, is the record (P-R10).
2. Selects top-k as FOCUS; each selection is a FOCUS_DECISION row carrying
   the index as its decision-time expected value and the index's own basis
   string (R1) — which is what the return router will score it against.
3. Runs the SHADOW CHALLENGE (P-R5): a seeded deterministic rotation over
   non-focus patches (slice and margin pre-registered in
   data/prospecting/shadow_preregistration.md, 2026-09-02); at most ONE
   promotion per tick, and a promotion names the patch it displaced.
4. Builds the frontier from every non-focus patch — nothing drops silently.
5. Reports the R-CL-14 tier grid: the 50/35/15 KK/KU/UU split decides what
   KIND of hypothesis; the fabric decides WHERE; the grid is their product,
   reported each phase (spec `grid_with_tier_budget`). Reporting only —
   the split itself is R-CL-14's, re-ruled from survival counts, never here.

The governor gates the whole act: each focused patch's next-level look is
authorised against the envelope BEFORE the focus decision is written; an
EnvelopeBreach propagates (fail-closed halts new looks, P-R4).

DETERMINISM: the rotation seed is supplied (tick ordinal per the
pre-registration); no clock; ids derive from the supplied tick id.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple

from adaptive_apex.prospecting.attention_index import (
    PatchEvidence,
    attention_index,
)
from adaptive_apex.prospecting.budget_governor import BudgetGovernor
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEntry,
    FabricEvent,
    FabricLedger,
)
from adaptive_apex.prospecting.frontier import Frontier, FrontierEntry

#: Pre-registered shadow parameters — mirrors of
#: data/prospecting/shadow_preregistration.md (2026-09-02). Changing either
#: is a phase re-ruling, KC4-countable (R-CL-17).
SHADOW_SLICE = 0.10
SHADOW_MARGIN = 0.20

#: R-CL-14's in-force opening split, KK/KU/UU. Read from the ruling, not
#: chosen here; re-ruled each phase from survival counts, never by this code.
TIER_SPLIT = {"KK": 0.50, "KU": 0.35, "UU": 0.15}


class AllocatorMisuse(Exception):
    pass


@dataclass(frozen=True)
class AllocationResult:
    focus: Tuple[str, ...]
    shadow: Tuple[str, ...]
    promoted: Optional[str]
    displaced: Optional[str]
    frontier: Frontier
    tier_grid: Mapping[str, Mapping[str, float]]


def _yield_of(ev: PatchEvidence) -> float:
    return ev.finds / ev.spend if ev.spend > 0 else 0.0


def allocate_attention(*, evidence: Sequence[PatchEvidence],
                       governor: BudgetGovernor,
                       spend_so_far: Mapping[str, float],
                       ledger: FabricLedger,
                       on: str, tick_id: str, top_k: int,
                       rotation_seed: int,
                       next_level_cost: Optional[Mapping[str, float]] = None
                       ) -> AllocationResult:
    if top_k < 1:
        raise AllocatorMisuse(f"top_k {top_k} must be at least 1")
    if not evidence:
        raise AllocatorMisuse("no patch evidence — run the sentinel first")

    total_finds = sum(e.finds for e in evidence)
    total_spend = sum(e.spend for e in evidence)
    pool = total_finds / total_spend if total_spend > 0 else 0.0
    window_looks = max(2, sum(e.looks for e in evidence))

    indexed = []
    for ev in evidence:
        iv = attention_index(ev, pool_yield_per_cost=pool,
                             window_looks=window_looks)
        indexed.append((ev, iv))
        ledger.append(FabricEntry(
            entry_id=f"{tick_id}-idx-{ev.patch_id}",
            event=FabricEvent.INDEX_VALUE, recorded_on=on, occurred_at=on,
            patch_id=ev.patch_id, expected_value=iv.value,
            ev_basis=iv.basis, findings=f"index {iv.value:.4f}"))

    indexed.sort(key=lambda t: -t[1].value)
    focus = indexed[:top_k]
    rest = indexed[top_k:]

    cost = dict(next_level_cost or {k: 0.0 for k in BUDGET_TYPES})
    for ev, iv in focus:
        ok, reason = governor.authorise_look(
            cost_vector=cost, expected_gain=iv.value,
            spend_so_far=spend_so_far)
        ledger.append(FabricEntry(
            entry_id=f"{tick_id}-focus-{ev.patch_id}",
            event=FabricEvent.FOCUS_DECISION, recorded_on=on,
            occurred_at=on, patch_id=ev.patch_id,
            expected_value=iv.value, ev_basis=iv.basis,
            findings=f"governor: {reason}",
            reason="top-k by attention index" if ok else
                   f"selected but banked: {reason}"))

    # -- shadow challenge (P-R5, pre-registered slice/margin) -------------
    shadow_ids: list = []
    promoted = displaced = None
    if rest:
        n_shadow = max(1, int(SHADOW_SLICE * len(focus)))
        # Seeded deterministic rotation: stable order, offset by seed.
        rest_sorted = sorted(rest, key=lambda t: t[0].patch_id)
        offset = rotation_seed % len(rest_sorted)
        chosen = [rest_sorted[(offset + i) % len(rest_sorted)]
                  for i in range(min(n_shadow, len(rest_sorted)))]
        weakest_ev, weakest_iv = focus[-1]
        weakest_yield = _yield_of(weakest_ev)
        for ev, iv in chosen:
            shadow_ids.append(ev.patch_id)
            beats = (_yield_of(ev) > weakest_yield * (1.0 + SHADOW_MARGIN)
                     and ev.spend > 0)
            ledger.append(FabricEntry(
                entry_id=f"{tick_id}-shadow-{ev.patch_id}",
                event=FabricEvent.SHADOW_CHALLENGE, recorded_on=on,
                occurred_at=on, patch_id=ev.patch_id,
                findings=(f"shadow yield {_yield_of(ev):.4f} vs weakest "
                          f"focused {weakest_yield:.4f}, margin "
                          f"{SHADOW_MARGIN:.0%} pre-registered: "
                          f"{'BEATS' if beats else 'does not beat'}")))
            if beats and promoted is None:  # at most one per tick
                promoted, displaced = ev.patch_id, weakest_ev.patch_id
                ledger.append(FabricEntry(
                    entry_id=f"{tick_id}-promote-{ev.patch_id}",
                    event=FabricEvent.SHADOW_PROMOTION, recorded_on=on,
                    occurred_at=on, patch_id=ev.patch_id,
                    displaced_patch_id=weakest_ev.patch_id,
                    findings=(f"promoted over {weakest_ev.patch_id} by the "
                              f"pre-registered {SHADOW_MARGIN:.0%} margin")))

    frontier = Frontier(as_of=on, entries=tuple(
        FrontierEntry(patch_id=ev.patch_id, last_index=iv.value,
                      last_look_on=on,
                      ev_note=f"index {iv.value:.4f} at {on}; not focused "
                              f"(rank past top-{top_k})")
        for ev, iv in rest))

    total_index = sum(iv.value for _, iv in focus) or 1.0
    tier_grid = {
        tier: {ev.patch_id: round(share * iv.value / total_index, 6)
               for ev, iv in focus}
        for tier, share in TIER_SPLIT.items()
    }

    return AllocationResult(
        focus=tuple(ev.patch_id for ev, _ in focus),
        shadow=tuple(shadow_ids), promoted=promoted, displaced=displaced,
        frontier=frontier, tier_grid=tier_grid)
