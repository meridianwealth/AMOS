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

F170 / CL-687 (2026-11-13, session A8): THE PROMOTION IS APPLIED
=================================================================
The gap: step 3 ledgered a SHADOW_PROMOTION and nothing applied it, so the
next tick's focus was top-k by the index again. Measured on the live fabric
ledger (2026-11-12, session A4): 0 of 23 promotions with a later tick
entered that tick's focus, and 17 still had the displaced patch there. A
challenge whose win changes nothing cannot correct the focus it challenges.

The spec's words (`amos_edge_prospecting_v4.yaml`, fabric.shadow_challenge):
*"A shadow patch whose measured yield beats the weakest focused patch by the
pre-registered margin is promoted at the next cadence tick."* So step 2 now
reads, from the ledger it is handed, the promotion of the last tick that
ALLOCATED (`pending_promotion`; a frozen tick writes no FOCUS_DECISION and
is not a cadence tick of the allocator) and applies it:
  * the promoted patch takes the displaced patch's slot; if the index has
    already left the displaced patch out, it takes the weakest index-focused
    slot, and its row names both patches;
  * it is authorised by the governor like every focused patch, and its
    FOCUS_DECISION carries its own index value and basis (P-R10, R1) with
    the reason naming the promotion's tick;
  * already focused by the index: nothing moves, the row says so;
  * absent from this tick's evidence: it LAPSES, on the record (the weakest
    focused row's reason), never silently.
The tenure is ONE tick: the spec says when a promotion applies and is
silent on how long it holds, and where the architecture is silent the
existing behaviour (top-k by index) stands from the tick after. That is
PROVISIONAL, and the alternatives are simulated in
`scripts/mc_f170_promotion_tenure.py` (research/R-F170-shadow-promotion-applied.md).
Nothing about the challenge itself changed: slice, margin, the one-per-tick
cap and the comparator (the lowest-ranked focused patch) are as
pre-registered.

F183 / CL-718 (2026-11-17, session A2): THE CHALLENGE DECIDES ON d
==================================================================
*Dated note: the F170 paragraph's "the comparator ... as pre-registered"
stood until this build; the QUANTITY compared has changed, by ruling. The
slice, the one-per-tick cap, the weakest-focused patch as the opponent and
F170's one-tick tenure are unchanged.*

The gap: the challenge compared RAW HIT YIELD, which the hunt's own judged
outcomes contradict across classes (crypto fires its screen readily and
converted 2 hits in 5,071 attempts; equity 28 in 10,074), so drained or
non-converting patches won promotions (A8, research/R-F183-shadow-comparator.md).
The ruling, ledger note 13089836 (Hussain, "yes"): the comparator is **d**,
the class-shrunk posterior pass rate, adopted now, and beside every
challenge the choice the pre-registered (a) would have made is RECORDED,
deciding nothing.
  * d: P(v_shadow > v_weakest) >= D_PROB, each side's Beta posterior on
    judged passes per recut attempt, centred on its class's pooled rate
    (`class_of`, the id's first segment) with strength D_PRIOR_ATTEMPTS;
    no margin (PROB replaces it, as ruled).
  * Either side UNMEASURED (no pass count reached the allocator, e.g. a
    presence store written before this build) promotes nothing, and the
    row says so; d never falls back to (a).
  * Each SHADOW_CHALLENGE row carries both verdicts and both sides' finds,
    passes and attempts, so a disagreement, and any move in how hits
    convert to passes, can be read later without re-scanning bg_progress.
    READING that record to re-rule the comparator is a NEW KC4 trial, its
    count fixed before the read (data/prospecting/shadow_preregistration.md,
    dated section 2026-11-17).
The build note is research/R-CL718-comparator-d-build.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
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
    LOOK_COST,
)
from adaptive_apex.prospecting.frontier import Frontier, FrontierEntry

#: Pre-registered shadow parameters — mirrors of
#: data/prospecting/shadow_preregistration.md (2026-09-02). Changing either
#: is a phase re-ruling, KC4-countable (R-CL-17).
SHADOW_SLICE = 0.10
SHADOW_MARGIN = 0.20

#: F330 / CL-1411, PROVISIONAL R-CL1411-1 (research/R-CL1411-1435-shadow-slice.md
#: section 3, S1): the pre-registration sizes the slice as SHADOW_SLICE "of
#: L0/L1 looks per tick", but no look is allocated by this module: L0 is
#: exhaustive (every cached node is looked at before the allocator runs) and
#: L1 is never called (CL-1407, the attention ladder). Comparator d was ruled
#: (13089836) for ONE challenger a tick; the gate's Arm N measures what more
#: would cost. So ONE challenger a tick, and every SHADOW_CHALLENGE row records
#: the challenger's share of the tick's L0 looks beside SHADOW_SLICE, so the
#: departure from the letter is on the record every tick. The size moves only
#: by a ruling (a phase re-ruling, KC4-countable).
SHADOW_CHALLENGERS = 1
SLICE_BASIS = ("slice: one challenger a tick (R-CL1411-1, PROVISIONAL), its "
               "share of the tick's L0 looks recorded against the "
               "pre-registered 10% of L0/L1 looks, because no look is "
               "allocated here (L0 exhaustive, L1 unwired, CL-1407)")


def tick_ordinal(ledger_path, tick_id: str) -> int:
    """The pre-registration's rotation seed, "seed = tick ordinal" (F330 /
    CL-1411): the number of DISTINCT allocating ticks before `tick_id` in the
    fabric ledger, an allocating tick being one with FOCUS_DECISION rows. A
    missed calendar day skips no residue; a re-run of a tick keeps its
    ordinal (its own rows are not counted). The shipped seed was the
    character sum of the tick string, whose residues left 10 of 25
    always-passive patches unchallenged in 86 ticks (measured, step 1)."""
    import json as _json
    from pathlib import Path as _Path
    p = _Path(ledger_path)
    seen: set = set()
    if p.exists():
        from adaptive_apex.governance import jsonl_rows as _jsonl_rows
        with open(p, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh, str(p)):  # CL-544 NUL tail
                if '"FOCUS_DECISION"' not in line:
                    continue
                try:
                    eid = _json.loads(line).get("entry_id", "")
                except ValueError:  # a torn row names no tick (CL-544)
                    continue
                if "-focus-" in eid:
                    seen.add(eid.split("-focus-")[0])
    seen.discard(tick_id)
    return len(seen)

#: R-CL-14's in-force opening split, KK/KU/UU. Read from the ruling, not
#: chosen here; re-ruled each phase from survival counts, never by this code.
TIER_SPLIT = {"KK": 0.50, "KU": 0.35, "UU": 0.15}

#: F183 / CL-718, comparator d's constants, RULED with d (ledger note
#: 13089836, "as presented" through research/R-F183-shadow-comparator.md
#: f98b5b4d). Each is CHOSEN A PRIORI in scripts/mc_f183_shadow_comparator.py
#: (N0, PROB and `_post`'s floor), and tests/test_cl718_comparator_d.py pins
#: these to that script's values and this arithmetic to its `_beats("d")`.
#:   * the class prior's strength, in attempts;
#:   * the posterior-probability bar P(shadow > weakest) must reach;
#:   * the class-rate floor (one pass per 10,000 attempts), so a class with
#:     no pass yet keeps a proper prior.
D_PRIOR_ATTEMPTS = 500.0
D_PROB = 0.80
D_CLASS_RATE_FLOOR = 1e-4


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
    #: F170: the patch a previous tick's promotion put into THIS focus.
    applied: Optional[str] = None
    #: F322 / CL-1403: every patch's attention index THIS tick, focused or
    #: not (the same value its INDEX_VALUE row carries). The table cut reads
    #: it through `cut_order`, so a patch outside the focus is placed by its
    #: own index and never by its instruments' raw volatility.
    index_values: Mapping[str, float] = field(default_factory=dict)

    def cut_order(self) -> Tuple[str, ...]:
        """The patch order the targeting table's cut obeys (F322 / CL-1403).

        The focus first, in focus order (a promotion the allocator applied
        can focus a lower index, and the focus decision stands); then every
        other indexed patch by its index, highest first, ties broken by
        patch id so the order never depends on dict order. Nothing here is
        a new number: the index is the allocator's own, written to the
        ledger the same tick. A patch with no index is absent, and the cut
        places it last (`emission.PatchOrder`).
        """
        focused = list(self.focus)
        seen = set(focused)
        rest = sorted((p for p in self.index_values if p not in seen),
                      key=lambda p: (-self.index_values[p], p))
        return tuple(focused + rest)


@dataclass(frozen=True)
class PendingPromotion:
    """The promotion the last allocating tick recorded (F170)."""
    from_tick: str
    promoted: str
    displaced: str


def _tick_of(entry_id: str, marker: str) -> Optional[str]:
    i = entry_id.find(marker)
    return entry_id[:i] if i > 0 else None


def pending_promotion(ledger_path) -> Optional[PendingPromotion]:
    """The SHADOW_PROMOTION of the last tick that wrote FOCUS_DECISION rows,
    read from the ledger itself (P-R10: the ledger, not a return value, is
    the record). None when that tick promoted nothing or there is no tick.

    Streams the file and parses only the two events it needs: the live
    ledger is tens of MB and is read once per allocation.

    Lines go through `jsonl_rows.lines` (F98 / CL-732, CL-544 / CL-672): a
    row a restarted writer appended onto a hard stop's NUL run is read, not
    skipped with the fragment. A line with no NUL is unchanged, so the stream
    costs nothing on an undamaged ledger."""
    import json
    from pathlib import Path

    from adaptive_apex.governance import jsonl_rows as _jsonl_rows

    p = Path(ledger_path)
    if not p.exists():
        return None
    last_tick: Optional[str] = None
    promo: Optional[PendingPromotion] = None
    with p.open(encoding="utf-8", errors="replace") as fh:
        for line in _jsonl_rows.lines(fh, str(p)):
            if "FOCUS_DECISION" in line:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("event") != "FOCUS_DECISION":
                    continue
                t = _tick_of(str(row.get("entry_id", "")), "-focus-")
                if t is not None and t != last_tick:
                    last_tick, promo = t, None
            elif "SHADOW_PROMOTION" in line:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("event") != "SHADOW_PROMOTION":
                    continue
                t = _tick_of(str(row.get("entry_id", "")), "-promote-")
                if t is not None and t == last_tick and row.get("patch_id") \
                        and row.get("displaced_patch_id"):
                    promo = PendingPromotion(
                        from_tick=t, promoted=row["patch_id"],
                        displaced=row["displaced_patch_id"])
    return promo


def _yield_of(ev: PatchEvidence) -> float:
    return ev.finds / ev.spend if ev.spend > 0 else 0.0


def class_of(patch_id: str) -> str:
    """A patch's asset class: its id's first segment, the convention
    cold_start.seeded already uses."""
    return patch_id.split("/", 1)[0]


def _measured(ev: PatchEvidence) -> bool:
    return ev.passes is not None and ev.pass_attempts is not None


def _slice_clause(patch_id: str, looks: Mapping[str, int], total: int,
                  seed: int, n_rest: int) -> str:
    """The challenge row's slice clause (F330 / CL-1411): the rotation seed
    and the challenger's measured share of the tick's L0 looks against the
    pre-registered SHADOW_SLICE; UNMEASURED when the caller gave no looks."""
    share = (f"{looks.get(patch_id, 0)} of the tick's {total} L0 looks "
             f"({looks.get(patch_id, 0) / total:.4f})" if total > 0 else
             "share of the tick's L0 looks UNMEASURED (no look counts given)")
    return (f"rotation seed {seed} (tick ordinal) over {n_rest} non-focus "
            f"patches; {share} against the pre-registered {SHADOW_SLICE:.0%}; "
            + SLICE_BASIS)


def class_pass_rates(evidence: Sequence[PatchEvidence]) -> dict:
    """F183 / CL-718: each class's pooled judged-pass rate per attempt, over
    the MEASURED evidence only (an unmeasured patch is left out, never
    counted as zero passes). A class with no attempts pools to 0.0, which
    d's floor then lifts to a proper prior."""
    num: dict = {}
    den: dict = {}
    for ev in evidence:
        if not _measured(ev):
            continue
        c = class_of(ev.patch_id)
        num[c] = num.get(c, 0) + ev.passes
        den[c] = den.get(c, 0) + ev.pass_attempts
    return {c: (num[c] / den[c] if den[c] else 0.0) for c in num}


def d_probability(s_passes: int, s_attempts: int, s_class_rate: float,
                  k_passes: int, k_attempts: int, k_class_rate: float) -> float:
    """Comparator d (ruled, ledger note 13089836): P(v_shadow > v_weakest)
    under each side's Beta posterior on its pass rate per attempt, prior
    centred on its class's pooled rate (floored) with strength
    D_PRIOR_ATTEMPTS; the normal approximation, deterministic. The same
    arithmetic as scripts/mc_f183_shadow_comparator.py `_beats("d")`."""
    def post(passes, attempts, rate):
        m = max(rate, D_CLASS_RATE_FLOOR)
        return (m * D_PRIOR_ATTEMPTS + passes,
                (1 - m) * D_PRIOR_ATTEMPTS + attempts - passes)
    a1, b1 = post(s_passes, s_attempts, s_class_rate)
    a2, b2 = post(k_passes, k_attempts, k_class_rate)
    m1, m2 = a1 / (a1 + b1), a2 / (a2 + b2)
    v1 = a1 * b1 / ((a1 + b1) ** 2 * (a1 + b1 + 1))
    v2 = a2 * b2 / ((a2 + b2) ** 2 * (a2 + b2 + 1))
    z = (m1 - m2) / math.sqrt(v1 + v2) if v1 + v2 > 0 else 0.0
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def _counts(side: str, ev: PatchEvidence) -> str:
    passes = "UNMEASURED passes" if ev.passes is None else f"{ev.passes} passes"
    attempts = ("?" if ev.pass_attempts is None else str(ev.pass_attempts))
    return f"{side} finds {ev.finds:g}, {passes} in {attempts} attempts"


def _d_verdict(shadow: PatchEvidence, weakest: PatchEvidence,
               rates: Mapping[str, float]) -> Tuple[bool, str]:
    """d's verdict on one challenge, and its clause for the row. Either side
    unmeasured, or a shadow with no counted attempt, promotes nothing and
    says why; it NEVER falls back to (a)."""
    missing = [side for side, ev in (("shadow", shadow), ("weakest", weakest))
               if not _measured(ev)]
    if missing:
        return False, ("comparator d: UNMEASURED (" + " and ".join(missing)
                       + " has no pass count): no promotion")
    if shadow.pass_attempts < 1:
        return False, ("comparator d: UNMEASURED (the shadow has no counted "
                       "attempt): no promotion")
    p = d_probability(
        shadow.passes, shadow.pass_attempts,
        rates.get(class_of(shadow.patch_id), 0.0),
        weakest.passes, weakest.pass_attempts,
        rates.get(class_of(weakest.patch_id), 0.0))
    beats = p >= D_PROB
    return beats, (f"comparator d: P(shadow > weakest) {p:.3f} vs bar "
                   f"{D_PROB:.2f}: {'BEATS' if beats else 'does not beat'}")


def allocate_attention(*, evidence: Sequence[PatchEvidence],
                       governor: BudgetGovernor,
                       spend_so_far: Mapping[str, float],
                       ledger: FabricLedger,
                       on: str, tick_id: str, top_k: int,
                       rotation_seed: int,
                       tick_looks: Optional[Mapping[str, int]] = None,
                       next_level_cost: Optional[Mapping[str, float]] = None,
                       depletion_scale: Optional[float] = None,
                       depletion_basis: Optional[str] = None
                       ) -> AllocationResult:
    """`depletion_scale` and `depletion_basis` (F208 / CL-729, PROVISIONAL)
    pass through to every `attention_index` call; None keeps the index's own
    a-priori scale, exactly as before."""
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
                             window_looks=window_looks,
                             depletion_scale=depletion_scale,
                             depletion_basis=depletion_basis)
        indexed.append((ev, iv))
        ledger.append(FabricEntry(
            entry_id=f"{tick_id}-idx-{ev.patch_id}",
            event=FabricEvent.INDEX_VALUE, recorded_on=on, occurred_at=on,
            patch_id=ev.patch_id, expected_value=iv.value,
            ev_basis=iv.basis, findings=f"index {iv.value:.4f}"))

    # F170: the last allocating tick's promotion, read BEFORE this tick
    # writes anything, so it can only be a previous tick's.
    pending = pending_promotion(ledger.path)
    if pending is not None and pending.from_tick == tick_id:
        pending = None

    indexed.sort(key=lambda t: -t[1].value)
    focus = indexed[:top_k]
    rest = indexed[top_k:]

    applied: Optional[str] = None
    why: dict = {}            # patch_id -> the promotion clause of its reason
    displaced_note: dict = {}  # patch_id -> frontier note when it gave way
    if pending is not None:
        by_id = {ev.patch_id: (ev, iv) for ev, iv in indexed}
        focus_ids = [ev.patch_id for ev, _ in focus]
        src = (f"shadow promotion from tick {pending.from_tick} "
               f"(over {pending.displaced})")
        if pending.promoted in focus_ids:
            why[pending.promoted] = f"; {src}: already focused by the index"
        elif pending.promoted not in by_id:
            why[focus_ids[-1]] = (
                f"; {src} lapsed: {pending.promoted} has no evidence this "
                "tick, so it cannot be focused")
        else:
            victim = (pending.displaced if pending.displaced in focus_ids
                      else focus_ids[-1])
            pos = focus_ids.index(victim)
            entrant = by_id[pending.promoted]
            gone = focus[pos]
            focus = focus[:pos] + [entrant] + focus[pos + 1:]
            rest = [t for t in rest if t[0].patch_id != pending.promoted]
            rest.append(gone)
            rest.sort(key=lambda t: -t[1].value)
            applied = pending.promoted
            why[applied] = (
                f"{src} applied at the next cadence tick (P-R5), in place of "
                f"{victim}")
            displaced_note[victim] = (
                f"; gave its slot to the {src} applied this tick")

    # F326 / CL-1406: a next-level look's compute is UNMETERED, never 0.0.
    cost = dict(next_level_cost or LOOK_COST)
    for ev, iv in focus:
        ok, reason = governor.authorise_look(
            cost_vector=cost, expected_gain=iv.value,
            spend_so_far=spend_so_far)
        if ev.patch_id == applied:
            decided = why[applied] if ok else \
                f"{why[applied]}; selected but banked: {reason}"
        else:
            decided = ("top-k by attention index" if ok else
                       f"selected but banked: {reason}") \
                + why.get(ev.patch_id, "")
        ledger.append(FabricEntry(
            entry_id=f"{tick_id}-focus-{ev.patch_id}",
            event=FabricEvent.FOCUS_DECISION, recorded_on=on,
            occurred_at=on, patch_id=ev.patch_id,
            expected_value=iv.value, ev_basis=iv.basis,
            findings=f"governor: {reason}",
            reason=decided))

    # -- shadow challenge (P-R5, pre-registered slice/margin) -------------
    shadow_ids: list = []
    promoted = displaced = None
    if rest:
        # F330 / CL-1411: ONE challenger (R-CL1411-1, PROVISIONAL); the
        # shipped `max(1, int(SHADOW_SLICE * len(focus)))` read the 10% as a
        # share of the focused PATCHES, which the pre-registration never said.
        n_shadow = SHADOW_CHALLENGERS
        _looks = dict(tick_looks or {})
        _total = sum(_looks.values())
        # Seeded deterministic rotation: stable order, offset by seed.
        rest_sorted = sorted(rest, key=lambda t: t[0].patch_id)
        offset = rotation_seed % len(rest_sorted)
        chosen = [rest_sorted[(offset + i) % len(rest_sorted)]
                  for i in range(min(n_shadow, len(rest_sorted)))]
        weakest_ev, weakest_iv = focus[-1]
        weakest_yield = _yield_of(weakest_ev)
        rates = class_pass_rates(evidence)
        for ev, iv in chosen:
            shadow_ids.append(ev.patch_id)
            # F183 / CL-718: d DECIDES; (a), the pre-registered raw-yield
            # comparator, is computed and RECORDED beside it, deciding
            # nothing (ledger note 13089836). (a)'s choice lives only in this
            # row's text, never as a SHADOW_PROMOTION, so the F170 applier,
            # H32 and the failure-learning line cannot read it as a win.
            a_beats = (_yield_of(ev) > weakest_yield * (1.0 + SHADOW_MARGIN)
                       and ev.spend > 0)
            beats, d_clause = _d_verdict(ev, weakest_ev, rates)
            ledger.append(FabricEntry(
                entry_id=f"{tick_id}-shadow-{ev.patch_id}",
                event=FabricEvent.SHADOW_CHALLENGE, recorded_on=on,
                occurred_at=on, patch_id=ev.patch_id,
                findings=(f"shadow yield {_yield_of(ev):.4f} vs weakest "
                          f"focused {weakest_yield:.4f}; {d_clause}; "
                          f"(a) raw yield, recorded, decides nothing: "
                          f"{'BEATS' if a_beats else 'does not beat'} at the "
                          f"pre-registered {SHADOW_MARGIN:.0%} margin; "
                          f"{_counts('shadow', ev)}; "
                          f"{_counts('weakest', weakest_ev)} "
                          f"({weakest_ev.patch_id}); "
                          + _slice_clause(ev.patch_id, _looks, _total,
                                          rotation_seed, len(rest_sorted)))))
            if beats and promoted is None:  # at most one per tick
                promoted, displaced = ev.patch_id, weakest_ev.patch_id
                ledger.append(FabricEntry(
                    entry_id=f"{tick_id}-promote-{ev.patch_id}",
                    event=FabricEvent.SHADOW_PROMOTION, recorded_on=on,
                    occurred_at=on, patch_id=ev.patch_id,
                    displaced_patch_id=weakest_ev.patch_id,
                    findings=(f"promoted over {weakest_ev.patch_id} by "
                              f"comparator d (P(shadow > weakest) at or "
                              f"above the ruled bar {D_PROB:.2f})")))

    frontier = Frontier(as_of=on, entries=tuple(
        FrontierEntry(patch_id=ev.patch_id, last_index=iv.value,
                      last_look_on=on,
                      ev_note=(f"index {iv.value:.4f} at {on}; not focused "
                               f"(rank past top-{top_k})"
                               + displaced_note.get(ev.patch_id, "")))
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
        frontier=frontier, tier_grid=tier_grid, applied=applied,
        index_values={ev.patch_id: iv.value for ev, iv in indexed})
