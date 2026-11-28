"""F53 / CL-154 — the register writes for the fold, row by row, proved.

    py -3.14 tools/fold_pending/F53_apply_fold.py --addendum N [--write]

Inserts Seq row L36 (CR-MILESTONE-SCORE) positionally before the first L row
numbered above 36, and replaces CL-154's Status cell (which must read exactly
OPEN). REFUSES — writes nothing — unless every other line of the register is
byte-identical after the edit, L36 is free, the Item cell is within
ITEM_MAX_CHARS, the new row has the header's cell count, and no new cell
carries a bare pipe (CL-161). Newline style is preserved per line.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

VAULT = os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault")
REGISTER = os.path.join(VAULT, "05-build", "open-items.md")
ITEM_MAX_CHARS = 120
SEQ = "L36"

ITEM = ("Nothing scored the current milestone's done-measures; distance was a "
        "three-week-old ledger sentence (CL-154)")


def row(n: int) -> str:
    cells = [
        SEQ, "", "CR-MILESTONE-SCORE", ITEM, "engineering",
        f"BUILT 2026-10-08 (addendum {n}) — `adaptive_apex/health/milestone_score.py` "
        "reads each of the contract's done-measures from its OWN record as of run_on: MET, "
        "NOT_MET (a criterion evaluated and failed) or UNMEASURED with a reason class and the "
        "distance (NO_INSTRUMENT, BELOW_FLOOR, AWAITING_HORIZON, NO_OCCASION, STALE past a "
        "90-day shelf life, POSTDATES_RUN); non-compensatory, no tally; audits itself against "
        "the contract (a measure with no reader or an unenforced negative-clause fragment reads "
        "AMBER). Nightly shadow receipt `HC.milestone.stage_exit`, history "
        "`data/health/milestone_scores.jsonl`, CLI `scripts/score_milestone.py`. **The row's "
        "figure held in outcome and was wrong in kind:** nothing is met, but of the seven only "
        "measure 4 is a measured fail (the 2026-08-08 gate run); six are UNMEASURED",
        "nothing blocks it. **Named and NOT done:** (a) **CL-168 logged** (K09, new cluster "
        "`F59-D7-CLASS-UNPROPOSED`) — D7 grades regime thresholds, sizing and signal decay "
        "Stage-1 testable and nothing proposes in that class, so measure 7 cannot be met as "
        "built; (b) measures 1, 5 and 6 wait on a section-42 instrument whose success criteria "
        "are the owner's pre-registration, not engineering's; (c) M14's ground-truth set has no "
        "store; (d) R-F53-1..3 SELF-RESOLVED, PROVISIONAL pending Hussain's confirm; (e) the "
        "`Order` column left unregenerated behind concurrent sessions (CL-151)",
        "2", "governance", "M14",
        "done when: every measure the ratified contract carries is read nightly from its own "
        "record with that record's date; an absent or below-floor measurement never reads as a "
        "fail; a stale or post-dated record is never carried as current; the milestone line is "
        "words, never a count; and nothing that learns or decides reads the readout",
        "`tests/test_f53_milestone_score.py` (23); `scripts/mc_f53_milestone_score.py` GREEN — "
        "the real scorer agrees with an independent oracle on 400 planted estates over 2 fixed "
        "seeds and 200 on a fresh one, 5 of 5 plants RED on EVERY seed, two runs byte-identical "
        "(`artifacts/mc_f53_milestone_score.json`); the gate's first version was too weak (one "
        "plant caught on 1 and 0 worlds) and was repaired by break-testing it; "
        "`research/R-F53-milestone-score.md` (three legs + agreement, R-24 conforming)",
        str(n),
    ]
    for c in cells:
        assert "|" not in c, f"bare pipe in a new cell: {c[:60]}"
    assert len(ITEM) <= ITEM_MAX_CHARS, len(ITEM)
    return "| " + " | ".join(cells) + " |"


def status(n: int) -> str:
    s = (f"~~OPEN~~ FOLDED 2026-10-08 as `CR-MILESTONE-SCORE` (addendum {n}) — each measure "
         "scored nightly from its own record; the row's figure held in outcome and not in kind: "
         "measure 4 is the one measured fail, six are UNMEASURED; the D7 class with no "
         "generator logged as CL-168")
    assert "|" not in s
    return s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--addendum", type=int, required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    raw = open(REGISTER, "rb").read()
    lines = raw.decode("utf-8").splitlines(keepends=True)

    def body(l):
        return l.rstrip("\r\n")

    def ending(l):
        return l[len(body(l)):]

    header = next(l for l in lines if body(l).startswith("| Seq |"))
    ncols = body(header).count("|") - 1
    lrows = [(i, int(m.group(1))) for i, l in enumerate(lines)
             if (m := re.match(r"^\| L(\d+) \|", l))]
    if any(n == 36 for _, n in lrows):
        print("REFUSED: L36 already exists — another session took it")
        return 2
    above = [i for i, n in lrows if n > 36]
    below = [i for i, n in lrows if n < 36]
    at = above[0] if above else below[-1] + 1
    cl = [i for i, l in enumerate(lines) if body(l).startswith("| **CL-154** |")]
    if len(cl) != 1:
        print(f"REFUSED: {len(cl)} CL-154 lines")
        return 2
    ci = cl[0]
    cells = body(lines[ci]).split(" | ")
    if cells[-1] != "OPEN |":
        print(f"REFUSED: CL-154's Status cell no longer reads OPEN: {cells[-1][:80]!r}")
        return 2
    new_cl = " | ".join(cells[:-1] + [status(a.addendum) + " |"]) + ending(lines[ci])
    new_row = row(a.addendum) + ending(lines[at - 1])
    if body(new_row).count("|") - 1 != ncols:
        print(f"REFUSED: new row has {body(new_row).count('|') - 1} cells, header {ncols}")
        return 2
    out = list(lines)
    out[ci] = new_cl
    out.insert(at, new_row)
    # THE PROOF: by exact index offset, every pre-existing line but CL-154's
    # is byte-identical; exactly one line was inserted, at `at`.
    for i, l in enumerate(lines):
        j = i if i < at else i + 1
        if i == ci:
            continue
        if out[j] != l:
            print(f"REFUSED: line {i + 1} would change")
            return 2
    assert len(out) == len(lines) + 1
    print(f"OK: L36 inserted at line {at + 1}; CL-154 Status replaced at line {ci + 1}; "
          f"{len(lines) - 1} other lines proved byte-identical")
    if a.write:
        open(REGISTER, "wb").write("".join(out).encode("utf-8"))
        print("WRITTEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
