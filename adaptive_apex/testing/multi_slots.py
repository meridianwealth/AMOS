"""T-R21 — a multi's treatment at the deployment scheduler: footprint,
basket D, netting, and the exclusivity clause.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The scheduler scores
single-instrument candidates; a multi entering with a single's footprint
would under-count its capital, and a multi live BESIDE one of its own
singles on the same instrument is the same exposure twice wearing two
ids. What the system does in its absence: double exposure the netting
rule (T-R9) exists to prevent, arriving through the slot door.
"""

from __future__ import annotations

from typing import Mapping, Sequence, Tuple


class MultiSlotMisuse(Exception):
    pass


def multi_footprint(member_capital: Mapping[str, float], *,
                    margin: float = 0.0) -> float:
    """T-R21: the multi's slot footprint is the SUM of members' capital
    plus margin — never one member's."""
    if not member_capital:
        raise MultiSlotMisuse("a multi with no members has no footprint")
    if any(v < 0 for v in member_capital.values()) or margin < 0:
        raise MultiSlotMisuse("negative capital is not a footprint")
    return float(sum(member_capital.values()) + margin)


def exclusivity_check(*, candidate_id: str,
                      candidate_instruments: Sequence[str],
                      candidate_is_multi: bool,
                      live_slots: Mapping[str, Sequence[str]]
                      ) -> Tuple[bool, str]:
    """T-R21's clause, verbatim: a multi and any of its singles never
    both hold live slots on the same instrument. `live_slots` maps
    live strategy id -> its instruments. Symmetric: a multi is refused
    where a single already holds one of its instruments, and a single is
    refused where a live multi already covers it."""
    mine = set(candidate_instruments)
    for live_id, insts in live_slots.items():
        overlap = mine & set(insts)
        if not overlap:
            continue
        live_is_multi = len(set(insts)) > 1
        if candidate_is_multi != live_is_multi:
            return False, (f"exclusivity (T-R21): {candidate_id} and live "
                           f"{live_id} would both hold "
                           f"{sorted(overlap)} — a multi and its single "
                           "never share a live instrument; the same "
                           "exposure twice wearing two ids")
    return True, "no exclusivity conflict"


#: The family a basket hold and a single-name hold share (`hold_route.FAMILY`).
HOLD_FAMILY = "buy_and_hold"


def paper_exclusivity_check(*, candidate_id: str,
                            candidate_instruments: Sequence[str],
                            candidate_family: str,
                            admitted_rows: Sequence[Mapping]
                            ) -> Tuple[bool, str]:
    """CL-401 (R-CL401-1 (6), RULED, ledger addendum 1588): T-R21's
    exclusivity extended to PAPER for a basket hold and a single-name hold on
    the same instrument. `admitted_rows` are the tester registry's rows. The
    clause is the live one (`exclusivity_check`), applied to the admitted
    holds: a basket is refused where a single-name hold of one of its members
    is admitted, and a single-name hold where an admitted basket holds it. The
    first admitted stands, as `intake.admit` keeps the first admission.
    Anything that is not a hold is out of this clause and passes."""
    if candidate_family != HOLD_FAMILY:
        return True, "not a hold: paper exclusivity reads holds only"
    held = {}
    for r in admitted_rows:
        if r.get("family") != HOLD_FAMILY or r.get("strategy_id") == candidate_id:
            continue
        insts = list(r.get("instruments") or []) or [r.get("instrument")]
        held[str(r.get("strategy_id"))] = [i for i in insts if i]
    return exclusivity_check(candidate_id=candidate_id,
                             candidate_instruments=candidate_instruments,
                             candidate_is_multi=len(set(candidate_instruments)) > 1,
                             live_slots=held)
