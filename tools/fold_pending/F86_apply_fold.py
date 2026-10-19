"""F86 (CL-291, CL-293, CL-294, CL-296) register writes — row by row, byte-identical or REFUSE.

Five edits and nothing else:
  1. INSERT the `L74 CR-WORK-ORDER-RETIREMENT` row after the last L-row.
  2–5. REPLACE each of the four CL rows' Status cell: `OPEN` -> struck, with the fold's note.

Every other line in the file must be byte-identical to what this script
read, and the file is read IMMEDIATELY before the write (peers write this
register concurrently). The `Order` column is NOT regenerated here
(`tools/register_order.py --write` runs LAST, after other sessions' rows).

    py -3.14 tools/fold_pending/F86_apply_fold.py --addendum N            # dry run
    py -3.14 tools/fold_pending/F86_apply_fold.py --addendum N --write
"""
from __future__ import annotations

import argparse
import io
import os
import pathlib

VAULT = pathlib.Path(os.path.expanduser("~")) / "Documents" / "AMOS-vault"
REG = VAULT / "05-build" / "open-items.md"

SEQ = "L74"

ROW = (
    "| L74 | DONE | CR-WORK-ORDER-RETIREMENT | Work orders had no key to the "
    "fixing row, never closed when rowless, re-minted ids, closed for ever "
    "(CL-291/293/294/296) | engineering | BUILT 2026-10-19 (addendum {add}; "
    "researched by prod-18 in addendum 766). `adaptive_apex/health/"
    "order_retirement.py`: the register's word on every live condition, "
    "read by `fix_loop.checker_step`'s close pass through a DECLARED key "
    "(`id_registry.CONDITION_FAULTS`, exact `condition_key`, never inferred "
    "- 33 of 40 textual matches were a class string in CL-108's prose) - a "
    "keyed CL DONE (its row verified by `done_index` (a commit touching a named "
    "file, its content surviving) AND its own "
    "Status not declaring OPEN, R-F86-3) retires the order with the CL, row "
    "and commit written on the order and on the row's `closed` event (the "
    "fold reads CLOSED) once the detector is quiet on run days after the DONE "
    "date (a day equal to it is before the fix, R-F86-4); a DONE whose "
    "condition fired after its date is a FALSE DONE that keeps the order open "
    "and reads AMBER on `HC.fixloop.retirement`; a quiet condition whose CL "
    "is not DONE closes under I54 and is NAMED QUIET_UNMARKED. CL-293: I54's "
    "own close offered to every OPEN order with no LIVE row (17 on "
    "2026-10-19). CL-294: the order id is the FILING night plus the "
    "condition hash (`order_retirement.order_id_for`; 74 of 804 old ids "
    "carried more than one condition) and a row closes its order by CONDITION, "
    "never by the `meta.order_id` it was opened from (10 live rows carried a "
    "re-minted id; on 2026-10-18 the pass closed another condition's order). "
    "CL-296: a CLOSED condition that returns is re-raised by "
    "`receipt_findings.mechanical_findings` itself over post-close receipts "
    "(a CAPABILITY finding on reappearance), the new order carrying "
    "`reraised_from`; every close now writes `closed_on`. "
    "`full_assurance.work_order_inlet` is the inlet, extracted so a planted "
    "estate drives it. `tools/order_keys.py` prints candidates for a person "
    "to declare | nothing blocks it. **LEFTOVERS:** coverage is forward-only - "
    "the 161 standing orders carry no key and only a session folding a fault "
    "declares one — LIMIT (REG-36b's floor; candidates printed, never joined); "
    "41 orders have no detector to retire on (no own receipt, UNMEASURED, or "
    "no question ids) — LIMIT (they need detectors, not a DONE); a FOLDED_DONE "
    "fault (no register row) can never retire an order by key — LIMIT (no row "
    "to verify against git; R4 clause c); `done_index`'s same-day limit "
    "carries over — LIMIT (its own docstring); R-F86-A (quiet-but-unmarked "
    "stays open or closes under I54) — RULING CL-291 (self-resolved "
    "provisional: I54's close on three MEASURED greens, the staleness named) "
    "| 2 | health-visibility | M14 | done when: a keyed CL's DONE retires its "
    "order only with the detector's agreement and the proof written; a DONE "
    "whose condition still fires is named a false done, never closed; a "
    "quiet order with no row closes under the same rule as one with a row; "
    "no two conditions share an order id; a condition that returns after a "
    "close becomes work again by the inlet's own persistence rule; and "
    "nothing infers a key from text | `tests/test_f86_order_retirement.py` "
    "(20); `scripts/mc_f86_build_retirement.py` GREEN - **20 of 20 plants as "
    "pre-registered through the REAL checker_step and inlet on planted "
    "estates, 3 of 3 mutants caught, 0 invariant violations over 400 worlds "
    "on fixed seeds 7 and 11 and fresh seed 20261019, 10,000 random "
    "conditions to distinct ids, two runs identical; live: 168 condition "
    "units UNKEYED, 17 orphans closable (pre-registered 15-19), 0 false dones, "
    "0 mechanical re-raises (pre-registered 0-2)**; "
    "the pre-registration beside the gate's record, `preregistration_build.md` (SHA-1 "
    "6861ff80, hashed before the first run); `research/R-F86-build-order-"
    "retirement.md` (five A-grade sources, four quoted from source, two "
    "arguing the other way; three legs + agreement) | {add} |"
)

OLD_STATUS = "| OPEN |"
NEW_STATUS = {
    "CL-291": ("| ~~OPEN~~ FOLDED 2026-10-19 as `CR-WORK-ORDER-RETIREMENT` (L74, addendum {add}) - "
               "`id_registry.CONDITION_FAULTS` is the declared key; a keyed CL DONE "
               "(row verified by `done_index` and its own Status not OPEN) retires the order "
               "with the proof written once the detector is quiet after the DONE date; "
               "a DONE whose condition fired after its date is a FALSE DONE, named "
               "AMBER on HC.fixloop.retirement and never closed. Measured 2026-10-19: "
               "161 live orders, 0 keyed, 0 false dones; coverage is forward-only |"),
    "CL-293": ("| ~~OPEN~~ FOLDED 2026-10-19 as `CR-WORK-ORDER-RETIREMENT` (L74, addendum {add}) - "
               "I54's close is offered to every OPEN order with no LIVE row (absent or "
               "closed for an earlier instance). The row's figure HELD: 17 on 2026-10-19, "
               "the same 17 |"),
    "CL-294": ("| ~~OPEN~~ FOLDED 2026-10-19 as `CR-WORK-ORDER-RETIREMENT` (L74, addendum {add}) - "
               "the id is the FILING night plus the condition hash (`order_retirement."
               "order_id_for`), unique with no counter to restart; the fix loop's close "
               "resolves an order by CONDITION, never by `meta.order_id`. Measured "
               "2026-10-19: 10 live rows carried a re-minted id, and on 2026-10-18 the "
               "pass closed `H32.fabric.stage3_filling`'s order for another condition. "
               "Old ids stand; no row is rewritten |"),
    "CL-296": ("| ~~OPEN~~ FOLDED 2026-10-19 as `CR-WORK-ORDER-RETIREMENT` (L74, addendum {add}) - "
               "a CLOSED condition found again is re-raised by `receipt_findings."
               "mechanical_findings` over post-close receipts (RED/ERROR at once, AMBER on "
               "3 run days; a CAPABILITY finding on reappearance), the new order carrying "
               "`reraised_from`; every close writes `closed_on`. Measured 2026-10-19: 4 of "
               "19 CLOSED conditions fired after their close, each one AMBER day, so 0 "
               "re-raise tonight by the rule |"),
}


def read():
    return io.open(REG, encoding="utf-8", newline="").read().split("\n")


def locate(lines):
    l_rows = [i for i, s in enumerate(lines)
              if s.startswith("| L") and s.split("|")[1].strip()[1:].isdigit()]
    if not l_rows:
        raise SystemExit("REFUSE: no L-numbered Seq rows found")
    taken = {lines[i].split("|")[1].strip() for i in l_rows}
    if SEQ in taken:
        raise SystemExit(f"REFUSE: Seq {SEQ} already exists — another session took it")
    cl_lines = {}
    for cl in NEW_STATUS:
        hits = [i for i, s in enumerate(lines) if s.startswith(f"| **{cl}**")]
        if len(hits) != 1:
            raise SystemExit(f"REFUSE: {cl}'s row matched {len(hits)} times")
        if lines[hits[0]].count(OLD_STATUS) != 1:
            raise SystemExit(f"REFUSE: {cl}'s row does not carry exactly one {OLD_STATUS!r}")
        cl_lines[cl] = hits[0]
    return l_rows[-1], cl_lines


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--addendum", required=True)
    args = ap.parse_args()
    add = str(int(args.addendum))
    before = read()
    last_l, cl_lines = locate(before)
    print(f"  last L-row at line {last_l + 1}: {before[last_l].split('|')[1].strip()}")
    after = list(before)
    for cl, i in cl_lines.items():
        after[i] = before[i].replace(OLD_STATUS, NEW_STATUS[cl].format(add=add))
    after.insert(last_l + 1, ROW.format(add=add))
    changed, bi = [], 0
    for i, line in enumerate(after):
        if i == last_l + 1:
            continue
        if bi >= len(before):
            raise SystemExit("REFUSE: the rewrite is longer than one insert")
        if before[bi] != line:
            changed.append(bi)
        bi += 1
    if bi != len(before):
        raise SystemExit(f"REFUSE: consumed {bi} of {len(before)} lines")
    expected = sorted(cl_lines.values())
    if changed != expected:
        raise SystemExit(f"REFUSE: lines {changed} changed; expected only {expected}")
    print(f"  PROVED: {len(before)} pre-existing line(s), exactly {len(expected)} changed "
          f"({', '.join(str(i + 1) for i in expected)}) and 1 inserted (line {last_l + 2})")
    row = ROW.format(add=add)
    print(f"  inserted row is {len(row)} chars, {row.count('|') - 1} cells")
    if not args.write:
        print("  DRY RUN — nothing written")
        return 0
    if read() != before:
        raise SystemExit("REFUSE: the register changed while this ran; re-run")
    io.open(REG, "w", encoding="utf-8", newline="").write("\n".join(after))
    print(f"  WRITTEN: {REG}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
