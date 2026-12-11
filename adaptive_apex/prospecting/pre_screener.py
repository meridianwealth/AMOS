"""P-R36 background compliance pre-screener — verdicts cached before
attention arrives, on budget nothing else wanted.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Screen-on-touch pays its
screening cost at the worst moment — inside the attention path, when a
level of the ladder is about to spend. P-R36 (ratified 2026-09-02) rules a
standing pre-screener so the buckets grow continuously and touch almost
never has to screen. What the system does in its absence: every first
touch of an instrument stalls on its screen, and untouched instruments
carry no verdict at all.

THE THREE RULES, FROM THE NODE (as amended by the ratified F4 resolution)
==========================================================================
* **Lowest-priority budget consumer.** It spends only budget the reserve
  price already declared not worth a look: before each screen it asks the
  governor to authorise a zero-expected-gain look — the moment ANY dual
  price is positive (budget binding), that authorisation is banked and the
  pre-screener STOPS for the tick. It can never outbid a look, by
  construction. A per-tick screen cap bounds the tick's wall time
  (a priori below, declared provisional).
* **PATCH-index order** (per P-R8, indices exist at every resolution);
  catalogue order within a patch — the F4 resolution ratified 2026-09-02,
  now the spec's own wording.
* **Scope-limited by data:** it screens only instruments whose screener
  can actually rule today — the gate's own screeners decide, and a PENDING
  verdict (no ratio source, §8 uncovered) is still a cached verdict, so
  the queue drains either way. Global equities enter the ratio queue only
  when the fundamentals feed lands; until then their PENDING is fail-closed
  exactly as on touch.

Verdicts land in the SAME bucket store touch uses — one cache, no second
copy (the anti-refetch rule needs one shelf, not two).

DETERMINISM: no clock; `on`/`tick_id` supplied; order is a pure function
of the supplied patch ranks and the snapshot's catalogue order.
"""

from __future__ import annotations

from typing import Mapping, Optional, Sequence, Tuple

from adaptive_apex.prospecting.budget_governor import BudgetGovernor
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEntry,
    FabricEvent,
    FabricLedger,
)
from adaptive_apex.prospecting.screening_gate import ScreenOnTouchGate
from adaptive_apex.prospecting.universe_graph import UniverseSnapshot

#: Screens per tick — a priori bound on tick wall time, grade E; the
#: right number is a measured question for the phase boundary.
MAX_SCREENS_PER_TICK = 25

_ZERO_COST = {k: 0.0 for k in BUDGET_TYPES}


def untouched_queue(snapshot: UniverseSnapshot, gate: ScreenOnTouchGate, *,
                    patch_rank: Mapping[str, int]
                    ) -> Tuple:
    """Not-yet-verdicted instruments in PATCH-index order, catalogue order
    within a patch (the ratified F4 resolution). Patches without a rank
    sort after ranked ones, in patch-id order — deterministic either way."""
    untouched = [n for n in snapshot.all_nodes
                 if gate.buckets.get(n.instrument, n.venue) is None]
    return tuple(sorted(
        untouched,
        key=lambda n: (patch_rank.get(n.patch_id, 10 ** 6), n.patch_id)))
    # catalogue order within a patch = snapshot order, which sorted() keeps
    # stable for equal keys.


def pre_screen_tick(*, snapshot: UniverseSnapshot, gate: ScreenOnTouchGate,
                    governor: BudgetGovernor,
                    spend_so_far: Mapping[str, float],
                    ledger: FabricLedger, on: str, tick_id: str,
                    patch_rank: Optional[Mapping[str, int]] = None,
                    max_screens: int = MAX_SCREENS_PER_TICK) -> dict:
    """One pre-screening pass. Returns what it screened and why it stopped."""
    queue = untouched_queue(snapshot, gate, patch_rank=patch_rank or {})
    screened: list = []
    stopped = "queue drained" if len(queue) <= max_screens else "per-tick cap"
    if not queue and snapshot.all_nodes:
        # F327 / CL-1409: an empty queue is not "nothing to screen". When
        # the tick has already routed every snapshot node through the gate
        # (screen-on-touch, emission.run_tick), this pass CANNOT screen;
        # say so, so a record of 0 verdicts is not read as a drained queue.
        stopped = (f"cannot screen: all {len(snapshot.all_nodes)} snapshot "
                   "nodes already carry a cached verdict (the tick's "
                   "screen-on-touch routes every snapshot node before this "
                   "pass) — P-R36's queue is "
                   "empty by construction, not drained")
    for node in queue[:max_screens]:
        # The sub-reserve test cannot ride authorise_look: a screen's cost
        # vector is honestly zero, and a zero cost clears any reserve. The
        # signal is the dual prices themselves — a positive price on ANY
        # budget type means budget binds somewhere, there IS no banked
        # surplus, and the lowest-priority consumer yields immediately
        # (P-R36: it is free ONLY while nothing else wants the budget).
        binding = {k: p for k, p in governor.dual_prices.items() if p > 0}
        if binding:
            stopped = (f"reserve binding on {sorted(binding)} — "
                       "sub-reserve pool is empty, pre-screener yields")
            break
        verdict = gate.route(node.instrument, node.venue, node.asset_class,
                             on=on)
        screened.append((node.node_id, verdict.bucket))
        ledger.append(FabricEntry(
            entry_id=f"{tick_id}-prescreen-{node.instrument}@{node.venue}",
            event=FabricEvent.SCREEN_VERDICT, recorded_on=on, occurred_at=on,
            patch_id=node.patch_id,
            findings=(f"P-R36 pre-screen: {verdict.bucket} — {verdict.basis}"),
            reason="background pre-screener, sub-reserve budget only"))
    return {
        "queued": len(queue),
        "screened": len(screened),
        "by_bucket": _tally(screened),
        "stopped_because": stopped,
    }


def _tally(screened: Sequence) -> Mapping[str, int]:
    out: dict = {}
    for _, bucket in screened:
        out[bucket] = out.get(bucket, 0) + 1
    return dict(sorted(out.items()))
