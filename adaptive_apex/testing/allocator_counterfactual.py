"""F18 — the structured counterfactual allocation table, derived from the
batch's own candidate table, and the one part of it that is NOT derivable.

Charter build order addendum 46 (2026-10-01). Research:
charter ``research/R-F18-allocator-counterfactual.md``.

THE ROW. *"a structured counterfactual allocation table beside each ``ALLOC-``
batch (the scheduler records prose) — needed before the allocator's
``improving`` can be measured"*.

**MEASURED 2026-10-01, and the row is right about the symptom and wrong about
the cause.**

*(a) There are ZERO ``ALLOC-`` batches.* `data/tester/telemetry.jsonl` carries
13,446 rows and not one of them is a batch: the allocator has never run one.
So this is built against PLANTED batches and proved on them, per the ruling
that a build is never blocked on evidence that does not exist yet.

*(b) The scheduler does not record prose. It records a CONSTANT.*
`testing/scheduler.py` has the only production call to
`telemetry_store.write_batch`, and it passes `counterfactual_allocation` as an
unconditional string literal — *"hysteresis inactive: with contests enabled the
top remainder scores would have challenged the incumbents — recorded for the
margin's future calibration"* — identical on every batch, depending on no
candidate, no score and no class. `write_batch`'s own `_require` checks that the
field is non-empty, which a literal satisfies, so the guard measures presence
and not content.

*(c) Most of the counterfactual was already in the record.* The row reads as
though the data is missing. `candidate_table` carries **every scored candidate,
winners and losers** — `telemetry_store.write_batch` refuses an empty one
precisely because *"an allocator that records only its picks has hidden its own
counterfactual"* — and `remainder_T1` rows carry their `score` and their
`reason`. The structured table is therefore a DERIVATION, not a new
measurement.

*(d) The one genuinely missing piece, and it explains the constant.* The prose
claims the top remainders *"would have challenged the incumbents"*. That
contest cannot be evaluated from the record, even in principle: `schedule`
receives `incumbents` as a mapping of slot class to **strategy IDs only**, with
no scoreable candidate behind them, so no incumbent is ever scored at decision
time. The author could not compute the contest, so a sentence was written in
its place. **Closing it is a change to the scheduler's CALLER contract** —
incumbents would have to arrive as scoreable candidates — not a line in the
scheduler, and it is recorded rather than taken here.

WHAT IS DERIVABLE, AND THE SPLIT THAT MAKES IT HONEST. A `remainder_T1` row
means one of two quite different things, and lumping them is what would make a
structured table as useless as the constant:

  * **lost on score** — the batch filled at least one slot in that class, so
    this candidate was scored against the winners and lost. Its margin against
    the lowest filled score is a real, derivable counterfactual: *this is who
    was next, and by how much.*
  * **never competed** — the class was already full, so no contest happened at
    all. Its counterfactual is the incumbent contest, which needs the
    incumbents' scores. **Reported as UNDERIVABLE with the reason**, never as a
    margin of zero and never silently omitted.

WHAT THIS MECHANISM DOES THAT NO CHECK REQUIRES (R3). It makes the allocator's
own near-misses a readable table — who was next in each class and by how much —
and it makes the constant prose field detectable: `prose_variation` counts the
distinct values across batches, so a field that is the same sentence every time
is a finding rather than a decoration. Neither is required to turn any check
green; today both are invisible because no batch exists.

DETERMINISM. Pure functions over caller-supplied rows. No clock, no randomness,
no file access.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Mapping, Optional, Sequence

#: The outcomes `scheduler` writes on a candidate-table row.
FILLED = "filled"
REMAINDER = "remainder_T1"
INELIGIBLE = "ineligible"
PINNED = "pinned"
PARKED = "parked"

#: Why a remainder's counterfactual cannot be derived. Named once so the
#: reason travels with every row that carries it.
NO_INCUMBENT_SCORES = (
    "the class was already full, so no contest happened: the counterfactual "
    "is the incumbent contest, and `schedule` receives incumbents as strategy "
    "IDs with no scoreable candidate behind them, so no incumbent is scored "
    "at decision time"
)


class CounterfactualRefused(Exception):
    """Raised rather than guessed — a batch this cannot read is not
    summarised, because a summary of a misread batch is worse than none."""


def _rows(batch: Mapping) -> List[dict]:
    table = batch.get("candidate_table")
    if not isinstance(table, (list, tuple)) or not table:
        raise CounterfactualRefused(
            f"{batch.get('batch_id', '<no batch_id>')!r}: no candidate table. "
            "`write_batch` refuses an empty one because an allocator that "
            "records only its picks has hidden its own counterfactual; there "
            "is nothing here to derive from")
    return [dict(r) for r in table if isinstance(r, Mapping)]


def _score(row: Mapping) -> Optional[float]:
    v = row.get("score")
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def derive(batch: Mapping) -> dict:
    """The structured counterfactual for one batch, per slot class.

    Nothing here reads ``counterfactual_allocation``: the field is a constant
    in the only production writer, so deriving from it would import the defect.
    """
    rows = _rows(batch)
    by_class: Dict[str, List[dict]] = {}
    for r in rows:
        by_class.setdefault(str(r.get("slot_class") or ""), []).append(r)

    classes: Dict[str, dict] = {}
    for cls, rs in sorted(by_class.items()):
        filled = [r for r in rs if r.get("outcome") == FILLED]
        remainder = [r for r in rs if r.get("outcome") == REMAINDER]
        filled_scores = [s for s in (_score(r) for r in filled) if s is not None]
        lowest_filled = min(filled_scores) if filled_scores else None
        contested = bool(filled)          # this batch filled a slot here

        near: List[dict] = []
        for r in sorted(remainder, key=lambda x: -(_score(x) or float("-inf"))):
            s = _score(r)
            entry = {
                "strategy_id": r.get("strategy_id"),
                "score": s,
                "reason": r.get("reason"),
            }
            if not contested:
                entry["counterfactual"] = "UNDERIVABLE"
                entry["why"] = NO_INCUMBENT_SCORES
                entry["margin"] = None
            elif s is None or lowest_filled is None:
                entry["counterfactual"] = "UNDERIVABLE"
                entry["why"] = ("no score on the row, so the margin cannot be "
                                "computed; an unscored candidate is not a "
                                "near miss of zero")
                entry["margin"] = None
            else:
                entry["counterfactual"] = "LOST_ON_SCORE"
                entry["why"] = ("scored against the winners in a class this "
                                "batch filled")
                entry["margin"] = round(lowest_filled - s, 6)
                # A NEGATIVE margin is possible and is not an error, which was
                # found by running the MC gate rather than by reading the
                # scheduler: `schedule` recomputes each score through
                # `rho_after_fill` after every addition, so a winner's score is
                # the one it had when it was taken while a remainder's is the
                # one it had at the end. A remainder above the lowest filled
                # score therefore means "this candidate ended up ranking above
                # a candidate that had already been given a slot" — a real and
                # interesting statement about the fill ORDER, and silently
                # clamping it to zero would hide it.
                if entry["margin"] < 0:
                    entry["why"] += (
                        "; NEGATIVE margin — it ends above a candidate already "
                        "given a slot, because scores are recomputed as slots "
                        "fill (rho_after_fill), so this is about the fill "
                        "order and not an error")
            near.append(entry)

        derivable = [e for e in near if e["counterfactual"] == "LOST_ON_SCORE"]
        classes[cls] = {
            "filled": [{"strategy_id": r.get("strategy_id"),
                        "score": _score(r)} for r in filled],
            "lowest_filled_score": lowest_filled,
            "contested": contested,
            "near_misses": near,
            "closest_margin": (min(e["margin"] for e in derivable)
                               if derivable else None),
            "underivable": len(near) - len(derivable),
            "ineligible": sum(1 for r in rs if r.get("outcome") == INELIGIBLE),
            "pinned": sum(1 for r in rs if r.get("outcome") == PINNED),
            "parked": sum(1 for r in rs if r.get("outcome") == PARKED),
        }

    total_near = sum(len(c["near_misses"]) for c in classes.values())
    total_underivable = sum(c["underivable"] for c in classes.values())
    return {
        "batch_id": batch.get("batch_id"),
        "decided_on": batch.get("decided_on"),
        "classes": classes,
        "near_misses": total_near,
        "derivable": total_near - total_underivable,
        "underivable": total_underivable,
        "basis": ("DERIVED from the batch's own candidate_table — every scored "
                  "candidate, winners and losers, which write_batch already "
                  "refuses to omit. The prose field is NOT read: it is an "
                  "unconditional literal in the only production writer"),
        "not_a_claim": (
            "a near miss is a margin against the LOWEST FILLED score in the "
            "same class and the same batch, which is the only comparison the "
            "record supports. It is not a claim the candidate would have "
            "performed better, and where the class was already full there is "
            "no margin at all — see `underivable`"),
    }


def prose_variation(batches: Iterable[Mapping]) -> dict:
    """How many DISTINCT values the prose field takes across batches.

    A counterfactual that is the same sentence on every batch is carrying no
    information about any of them. One distinct value over two or more batches
    is the defect; the field's own guard only checks that it is non-empty, so
    nothing else can see this.
    """
    vals: List[str] = []
    for b in batches:
        v = b.get("counterfactual_allocation")
        if v is not None:
            vals.append(str(v))
    distinct = sorted(set(vals))
    constant = len(vals) >= 2 and len(distinct) == 1
    return {
        "batches": len(vals),
        "distinct": len(distinct),
        "constant": constant,
        "sample": distinct[0][:160] if distinct else None,
        "note": ("a prose counterfactual identical across every batch carries "
                 "no information about any of them; write_batch's guard checks "
                 "only that the field is non-empty, which a literal satisfies"
                 if constant else
                 "fewer than two batches, or the field varies"),
    }


def summarise(batches: Sequence[Mapping]) -> dict:
    """Every batch derived, plus the prose finding. An empty sequence reads
    as an explicit absence, never as a healthy zero — the allocator having
    run no batch is a condition of the estate, not a clean bill."""
    if not batches:
        return {
            "batches": 0,
            "derived": [],
            "prose": prose_variation([]),
            "note": ("no ALLOC- batch exists: `data/tester/telemetry.jsonl` "
                     "carried 13,446 rows and no batch when this was built, "
                     "so there is nothing to derive. An absent batch is not "
                     "an allocation that went well"),
        }
    derived = [derive(b) for b in batches]
    return {
        "batches": len(batches),
        "derived": derived,
        "prose": prose_variation(batches),
        "near_misses": sum(d["near_misses"] for d in derived),
        "derivable": sum(d["derivable"] for d in derived),
        "underivable": sum(d["underivable"] for d in derived),
        "note": ("per batch, per slot class: who was next and by how much, "
                 "with the incumbent contest reported UNDERIVABLE rather than "
                 "as a margin of zero"),
    }
