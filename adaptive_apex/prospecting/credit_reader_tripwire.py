"""A tripwire on the return router's unread credits (F283 / CL-1137, session A2).

THE GAP, NAMED BEFORE THE BUILD (R3). `router_credits.jsonl` has no reader:
no decision moves on a matured credit. Two research rounds
(`research/R-CL1134-router-maturation-legs.md` sections 5 to 8) found that NO
reader should be built yet: every form tried misses the pre-registered
criterion (e) at the outcome counts a group can hold, and the binding quantity
is matured outcomes per group, not the reader's form. So the row cannot be
fixed today, and the only thing that said "build the reader once the data can
carry it" was an OPEN cell in the register. Nothing in the system would notice
the day the store holds enough matured outcomes for a reader to inform a
decision: the credits would keep accruing, unread, with nobody told.

WHAT THIS DOES. `reading` counts, per group (patch), the DISTINCT strategies
whose matured outcome the router has credited to it, over every boundary row
of the store, and names each group that has reached `INFORMING_COUNT`. The
test `tests/test_cl1137_credit_reader_tripwire.py` reads the live store in
the live lane and turns RED when any group trips, with a message saying the
reader CL-1137 deferred is now due (CL-1455's tripwire is the precedent).

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. It counts distinct strategies,
never summed `n_outcomes`, because `boundary_learning.recorded_outcomes`
routes every MATURED strategy again at each later boundary (the maturation
state is cumulative), so a sum across rows would trip early on repeats; and
an absent or unreadable store reads QUIET WITH ITS REASON, never as a count
of zero that was measured.

THE COUNT, WITH ITS BASIS (R1). `INFORMING_COUNT = 13` is DERIVED FROM DATA,
grade D: A13's exploration e4 (`research/data/R-CL1137/e4.py`, outputs
`research/data/R-CL1137/explore_outputs.md`, on gate 2's a-priori world) is
the first horizon at which the best reader form (an empirical-Bayes magnitude
reader) clears criterion (e)'s 0.3 on EVERY seed, at 12.9 to 13.5 matured
outcomes per patch; at about 8 per patch one seed of five still reads 0.22.
It is a health trigger that says a reader is worth researching again, never
a number in a trading or targeting decision. e4 was exploration, not a
pre-registered gate, so the count is where to LOOK again, not a proof that a
reader will pass.

STATED LIMITS.
  * The count is gate 2's world's, whose hand-off rate is richer than the
    estate's measured one (research note section 6); in a sparser world the
    informing count could be higher. The tripwire re-opens research; the
    reader's own gate still decides.
  * Groups are counted as the router credits them (`credits`, membership 1.0
    per strategy today). A strategy's stock record (`stock_credits`) is a
    subset of its group's and is not counted separately.

DETERMINISM: pure over the rows given; no clock; read-only.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence

#: Derived from data, grade D: research/data/R-CL1137/explore_outputs.md, e4,
#: 14-year horizon, 12.9-13.5 matured outcomes per patch, every seed >= 0.3.
INFORMING_COUNT = 13
BASIS = ("INFORMING_COUNT 13 matured outcomes per group: derived from data, "
         "grade D (A13's e4 on gate 2's world, research/data/R-CL1137/"
         "explore_outputs.md: the first horizon where every seed clears "
         "criterion (e)'s 0.3); a trigger to research the reader again "
         "(CL-1137), never a decision number")
STORE = Path("data") / "prospecting" / "router_credits.jsonl"


def read_rows(path) -> Optional[List[dict]]:
    """The store's rows, or None when it is absent. A torn or non-object line
    is skipped and counted by the caller through `reading`'s `unreadable`."""
    p = Path(path)
    if not p.is_file():
        return None
    rows: List[dict] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            rows.append({"_unreadable": line[:80]})
            continue
        rows.append(r if isinstance(r, dict) else {"_unreadable": line[:80]})
    return rows


def matured_by_group(rows: Sequence[Mapping]) -> Dict[str, int]:
    """group -> distinct strategies credited to it over every row. A credit
    with no member list (a row written before CL-1458) counts its
    `n_outcomes`, the largest seen, since repeats cannot be told apart."""
    ids: Dict[str, set] = {}
    bare: Dict[str, int] = {}
    for r in rows:
        credits = r.get("credits") if isinstance(r, Mapping) else None
        if not isinstance(credits, Mapping):
            continue
        for group, c in credits.items():
            if not isinstance(c, Mapping):
                continue
            members = c.get("members")
            if isinstance(members, list) and members:
                ids.setdefault(str(group), set()).update(
                    str(m.get("strategy_id")) for m in members
                    if isinstance(m, Mapping) and m.get("strategy_id"))
            else:
                try:
                    n = int(c.get("n_outcomes") or 0)
                except (TypeError, ValueError):
                    n = 0
                bare[str(group)] = max(bare.get(str(group), 0), n)
    out = {g: len(s) for g, s in ids.items()}
    for g, n in bare.items():
        out[g] = max(out.get(g, 0), n)
    return dict(sorted(out.items()))


def reading(rows: Optional[Sequence[Mapping]], *,
            count: int = INFORMING_COUNT) -> dict:
    """The tripwire's reading: `tripped` lists each group at or over `count`.
    An absent store is quiet WITH its reason, never a measured zero."""
    if rows is None:
        return {"tripped": [], "by_group": {}, "rows": 0, "unreadable": 0,
                "quiet_because": "router_credits.jsonl absent: no boundary "
                                  "has written credits here", "basis": BASIS}
    unreadable = sum(1 for r in rows if "_unreadable" in r)
    by_group = matured_by_group([r for r in rows if "_unreadable" not in r])
    tripped = [g for g, n in by_group.items() if n >= count]
    rep = {"tripped": tripped, "by_group": by_group, "rows": len(rows),
           "unreadable": unreadable, "basis": BASIS}
    if not tripped:
        top = max(by_group.values()) if by_group else 0
        rep["quiet_because"] = (f"largest group holds {top} matured "
                                f"outcome(s) < {count}")
    return rep


def message(rep: Mapping) -> str:
    groups = ", ".join(f"{g} ({rep['by_group'][g]})" for g in rep["tripped"])
    return (f"CL-1137 TRIPWIRE: {groups} reached {INFORMING_COUNT} matured "
            "outcomes. The router's credits now carry enough per group for a "
            "reader to inform a decision (A13's e4). Research the reader again "
            "under research/R-CL1134-router-maturation-legs.md section 4's "
            "criterion (e), through the four steps, and retire this test in "
            "that act. " + BASIS)
