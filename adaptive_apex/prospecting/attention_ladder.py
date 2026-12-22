"""The attention ladder above L0 (P-R24, C-D3, C-D4, C-D5): one level a tick,
L0 and L1 only, every L2 climb held on the record.

F327 / CL-1407 and CL-1494, PROVISIONAL on R-CL1407-1 (option O2c refined,
research/R-CL1407-1-attention-ladder.md section 8; gate
scripts/mc_r_cl1407_1_ladder.py GREEN against pre-registration 5045af81).
Built while the ruling is asked of Hussain.

THE GAP, NAMED (R3). `attention_index.level_move` and `light_scan` were built
and never called. The tick read every node at L0 and took the top 8 by
index, so no patch climbed, no L1 look was made, and no level cost ratio
could be measured. P-R40's `drop_attention_level` (CL-1494) was written per
stamp class and read by nothing, because no per-patch level existed to drop.

WHAT IT DOES, EACH ALLOCATING TICK, AFTER THE ALLOCATION
=========================================================
1. A patch's level is read from the ledger, not a second store (R-002's
   shape): L1 if it had an L1 LOOK on the last allocating tick before this
   one, else L0.
2. It moves with `level_move` against the STEP = this tick's fabric mean
   index (derived each tick from the allocator's own INDEX_VALUE figures:
   the index is per unit cost, so the mean is the rate the fabric earns
   elsewhere, never a chosen ratio). Hysteresis is `HYSTERESIS` as it stands
   (CL-1392's figure). Descent is judged against the step that admitted the
   level, which with one step a tick is the same step. At most one level.
3. Never above L1. A patch that clears the step AT L1 is recorded "L2
   eligible, held": no availability probe exists (C-D5) and no L2 machinery.
4. CL-1494: a patch whose every stamped table row sits in a stamp class P-R40
   flagged `drop_attention_level` may not climb and descends one level. The
   share is recorded on the patch's row whenever any member is flagged.
   Unanimity is the rule because any smaller share would be a new number
   with no basis.
5. Each patch at L1 after the move gets ONE light scan of its equal-weight
   basket (the basket C-O10 already builds), read as an index level, seeded
   by the tick ordinal, authorised by the governor. A LOOK row at stage L1
   carries the findings, the work count and the move. A patch that cannot be
   scanned (short basket, no basket, refused look) is an L1 LOOK row saying
   so, never a silent skip. Only an AUTHORISED scan writes `-l1-` (what step
   1 reads as "at L1"); an unscanned one writes `-l1x-`, and the patch reads
   L0 on the next tick.
6. The L1/L0 work ratio per asset class is reported each tick in a
   deterministic unit (C-D4), beside the design's a-priori 10x. Wall time
   would be a clock in a decision path (S8).

WHAT IT DOES NOT DO. The L1 finding feeds nothing: neither the index nor the
focus cut reads it (that is a change to a ruled formula, his). Focus, the
shadow challenge and the table are unchanged. C-D5 is met only vacuously.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Mapping, Optional, Sequence, Tuple

from adaptive_apex.prospecting.attention_index import HYSTERESIS, level_move
from adaptive_apex.prospecting.fabric_ledger import (LOOK_COST, FabricEntry,
                                                     FabricEvent, FabricLedger)
from adaptive_apex.prospecting.light_scan import (FEATURES, N_PERMUTATIONS,
                                                  LightScanMisuse, light_scan)

#: Never above L1 this phase: no availability probe (C-D5), no L2 machinery.
LADDER_CAP = 1
#: The design's a-priori L1/L0 cost ratio, reported beside the measured one
#: (P-R31, grade E); nothing decides on it.
DESIGN_RATIO = 10.0
L1_MARK = "-l1-"
L1_UNSCANNED_MARK = "-l1x-"


class LadderMisuse(Exception):
    pass


@dataclass(frozen=True)
class Move:
    patch_id: str
    index_value: float
    before: int
    after: int
    l2_held: bool
    dropped: bool
    flagged: Tuple[int, int]   # (flagged stamped rows, stamped rows)


@dataclass(frozen=True)
class LadderReport:
    step: float
    moves: Tuple[Move, ...]
    scanned: Tuple[str, ...]
    unscanned: Mapping[str, str]
    #: asset class -> (L0 work, L1 work, ratio or None)
    work: Mapping[str, Tuple[int, int, Optional[float]]] = field(
        default_factory=dict)

    def summary(self) -> str:
        at1 = sum(1 for m in self.moves if m.after == 1)
        ups = sum(1 for m in self.moves if m.after > m.before)
        downs = sum(1 for m in self.moves if m.after < m.before)
        held = sum(1 for m in self.moves if m.l2_held)
        drop = sum(1 for m in self.moves if m.dropped)
        ratios = ", ".join(
            f"{c} {('%.1fx' % r) if r is not None else 'unmeasured'}"
            for c, (_a, _b, r) in sorted(self.work.items()))
        return (f"ladder: step {self.step:.4f} (fabric mean index); "
                f"{at1} patch(es) at L1 ({ups} up, {downs} down, {held} L2 "
                f"eligible held, {drop} dropped by P-R40); {len(self.scanned)}"
                f" scanned, {len(self.unscanned)} unscanned; L1/L0 work "
                f"{ratios or 'none'} (design a priori {DESIGN_RATIO:.0f}x)")


def _rows(ledger_path):
    p = Path(ledger_path)
    if not p.exists():
        return
    from adaptive_apex.governance import jsonl_rows as _jsonl_rows
    with open(p, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh, str(p)):  # CL-544 NUL tail
            if '"FOCUS_DECISION"' not in line and L1_MARK not in line:
                continue
            try:
                yield json.loads(line)
            except ValueError:  # a torn row names nothing (CL-544)
                continue


def levels_from_ledger(ledger_path, tick_id: str) -> Dict[str, int]:
    """Each patch's level entering `tick_id`: 1 if it had an L1 LOOK on the
    LAST allocating tick before this one (the newest tick, in ledger order,
    with FOCUS_DECISION rows), else absent (L0). A re-run of a tick reads the
    tick before it, never its own rows."""
    order: list = []
    l1: Dict[str, set] = {}
    for r in _rows(ledger_path):
        eid = r.get("entry_id", "")
        if r.get("event") == "FOCUS_DECISION" and "-focus-" in eid:
            t = eid.split("-focus-")[0]
            if t != tick_id:
                if t in order:
                    order.remove(t)
                order.append(t)
        elif (r.get("event") == "LOOK" and r.get("stage") == "L1"
              and L1_MARK in eid):
            l1.setdefault(eid.split(L1_MARK)[0], set()).add(r.get("patch_id"))
    if not order:
        return {}
    return {p: 1 for p in l1.get(order[-1], set()) if p}


def drop_flags(table_rows: Sequence[Mapping], weights: Mapping[str, Mapping]
               ) -> Dict[str, Tuple[int, int]]:
    """CL-1494: per patch, (stamped rows in a class flagged
    `drop_attention_level`, stamped rows). `table_rows` are the targeting
    table's rows; `weights` is stamp_weights.json's `weights`. The class key
    is P-R40's own (`vindication_arms.stamp_class`)."""
    from adaptive_apex.prospecting.vindication_arms import stamp_class
    flagged = {k for k, w in (weights or {}).items()
               if isinstance(w, Mapping) and w.get("drop_attention_level")}
    out: Dict[str, list] = {}
    for row in table_rows or ():
        pid, stamps = row.get("patch_id"), row.get("stamps")
        if not pid or not stamps:
            continue
        c = out.setdefault(pid, [0, 0])
        c[1] += 1
        if stamp_class(stamps) in flagged:
            c[0] += 1
    return {p: (a, b) for p, (a, b) in out.items()}


def read_drop_flags(table_path, weights_path) -> Tuple[Dict[str, Tuple[int, int]], str]:
    """`drop_flags` over the stores, with the reason when either is absent or
    unreadable (then no patch is dropped, said)."""
    try:
        table = json.loads(Path(table_path).read_text(encoding="utf-8"))
        weights = json.loads(Path(weights_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {}, f"P-R40 drop not read ({type(exc).__name__}); no patch dropped"
    flags = drop_flags(table.get("rows", ()), weights.get("weights", {}))
    n = sum(1 for a, b in flags.values() if a)
    return flags, (f"P-R40 drop read: {n} patch(es) with a flagged member, "
                   f"table {table.get('generated_on', '?')}")


def ladder_moves(*, index_values: Mapping[str, float],
                 levels: Mapping[str, int],
                 flags: Optional[Mapping[str, Tuple[int, int]]] = None
                 ) -> Tuple[float, Tuple[Move, ...]]:
    """Steps 2-4 of the module docstring, pure. Returns (step, moves)."""
    if not index_values:
        raise LadderMisuse("no index values: the ladder runs after the allocation")
    step = sum(index_values.values()) / len(index_values)
    moves = []
    for pid in sorted(index_values):
        iv = index_values[pid]
        before = min(max(int(levels.get(pid, 0)), 0), LADDER_CAP)
        fl = tuple((flags or {}).get(pid, (0, 0)))
        dropped = fl[1] > 0 and fl[0] == fl[1]
        if step <= 0:
            after = before  # an all-zero fabric clears no step; hold
        else:
            after = level_move(index_value=iv, cost_step=step,
                               current_level=before, step_into=step)
        l2_held = after > LADDER_CAP
        after = min(after, LADDER_CAP)
        if dropped:
            after = max(before - 1, 0)
            l2_held = False
        moves.append(Move(pid, iv, before, after, l2_held, dropped,
                          (int(fl[0]), int(fl[1]))))
    return step, tuple(moves)


def basket_as_series(basket: Mapping[str, float]) -> list:
    """An equal-weight basket's daily log returns read as an index level
    starting at 1.0: the [(date, close)] shape `light_scan` takes."""
    out, level = [], 1.0
    dates = sorted(basket)
    if dates:
        out.append(("start", level))
    for d in dates:
        level *= math.exp(basket[d])
        out.append((d, level))
    return out


def l1_work(n_observations: int) -> int:
    """The L1 scan's deterministic work: observations x (permutations + 1) x
    features (rank correlations computed)."""
    return n_observations * (N_PERMUTATIONS + 1) * len(FEATURES)


def run_ladder(*, ledger: FabricLedger, on: str, tick_id: str,
               index_values: Mapping[str, float],
               baskets: Mapping[str, Mapping[str, float]],
               l0_work: Mapping[str, int], governor, spend_so_far,
               seed: int,
               flags: Optional[Mapping[str, Tuple[int, int]]] = None,
               class_of=None) -> LadderReport:
    """The whole tick's ladder: read levels, move, scan each L1 patch, write
    the rows, report the work ratio. Dates and the seed are supplied (S8)."""
    from adaptive_apex.prospecting.focus_allocator import class_of as _cls
    class_of = class_of or _cls
    levels = levels_from_ledger(ledger.path, tick_id)
    step, moves = ladder_moves(index_values=index_values, levels=levels,
                               flags=flags)
    scanned, unscanned = [], {}
    work: Dict[str, list] = {}
    for m in moves:
        w = work.setdefault(class_of(m.patch_id), [0, 0])
        w[0] += int(l0_work.get(m.patch_id, 0))
        drop_note = (f"; P-R40 drop: {m.flagged[0]} of {m.flagged[1]} stamped "
                     "rows in a flagged class"
                     + (", all, so no climb and one level down" if m.dropped
                        else ", not all, so the move stands")
                     if m.flagged[0] else "")
        held_note = ("; L2 eligible, held: no availability probe (C-D5) and "
                     "no L2 machinery" if m.l2_held else "")
        move_text = (f"L{m.before} -> L{m.after} on index {m.index_value:.4f} "
                     f"vs step {step:.4f} (fabric mean), hysteresis "
                     f"{HYSTERESIS}{held_note}{drop_note}")
        if m.after != m.before or m.l2_held or m.flagged[0]:
            ledger.append(FabricEntry(
                entry_id=f"{tick_id}-level-{m.patch_id}",
                event=FabricEvent.LEVEL_MOVE, recorded_on=on, occurred_at=on,
                patch_id=m.patch_id, expected_value=m.index_value,
                ev_basis="attention index this tick (the allocator's figure)",
                findings=move_text,
                reason=("R-CL1407-1 O2c ladder, PROVISIONAL: one level a "
                        "tick, never above L1")))
        if m.after != 1:
            continue
        basket = baskets.get(m.patch_id) or {}
        why, result = None, None
        ok, gov_reason = governor.authorise_look(
            cost_vector=dict(LOOK_COST), expected_gain=m.index_value,
            spend_so_far=spend_so_far)
        if not ok:
            why = f"look refused by the governor: {gov_reason}"
        elif not basket:
            why = "no basket: the patch has no member series in the cache"
        else:
            try:
                result = light_scan(basket_as_series(basket),
                                    instrument=m.patch_id, computed_on=on,
                                    seed=seed)
            except LightScanMisuse as exc:
                why = f"not scannable: {exc}"
        if result is None:
            unscanned[m.patch_id] = why
            ledger.append(FabricEntry(
                entry_id=f"{tick_id}{L1_UNSCANNED_MARK}{m.patch_id}",
                event=FabricEvent.LOOK, recorded_on=on, occurred_at=on,
                patch_id=m.patch_id, stage="L1", cost_vector=dict(LOOK_COST),
                findings=f"L1 not scanned: {why}; move {move_text}; work 0",
                reason="R-CL1407-1 O2c ladder, PROVISIONAL"))
            continue
        units = l1_work(result.n_observations)
        w[1] += units
        scanned.append(m.patch_id)
        ics = ", ".join(f"{f} IC {ic:+.4f} p {p:.3f}" for f, ic, p in
                        zip(FEATURES, result.ics, result.p_values))
        ledger.append(FabricEntry(
            entry_id=f"{tick_id}{L1_MARK}{m.patch_id}",
            event=FabricEvent.LOOK, recorded_on=on, occurred_at=on,
            patch_id=m.patch_id, stage="L1", cost_vector=dict(LOOK_COST),
            expected_value=m.index_value,
            ev_basis="attention index this tick (the allocator's figure)",
            findings=(f"L1 light scan of the basket, {result.n_observations} "
                      f"obs, seed {seed}: {ics}; best {result.best_feature} "
                      f"|IC| {result.best_abs_ic:.4f}; feeds nothing; work "
                      f"{units} units; move {move_text}; governor: "
                      f"{gov_reason}"),
            reason="R-CL1407-1 O2c ladder, PROVISIONAL"))
    return LadderReport(
        step=step, moves=moves, scanned=tuple(scanned),
        unscanned=dict(unscanned),
        work={c: (a, b, (b / a) if a > 0 and b > 0 else None)
              for c, (a, b) in work.items()})
