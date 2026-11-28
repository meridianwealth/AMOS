"""F25 GOV-CITED-RULINGS (2026-10-14, session prod-2f): the two register rows this fold settles, written row
by row with every other line PROVEN byte-identical before anything is written.

    py -3.14 tools/fold_pending/F25_apply_fold.py <addendum N> [--write]

L26: Status gains a dated BUILT ahead of the struck history, the Blocked-on cell a dated note that (b) and (c)
are done and (a) stays Hussain's, the Evidence cell this fold's artefacts, the addendum cell the number.
CL-242: Status OPEN -> FOLDED as CR-GOV-CITED-RULINGS, the Register-row cell L26. Without --write it prints
the two new rows and writes nothing. Refuses if either row is not found exactly once or not in the shape read
on 2026-10-14.
"""
from __future__ import annotations

import os
import sys

VAULT = os.path.join(os.path.expanduser("~"), "Documents", "AMOS-vault", "05-build", "open-items.md")


def main(argv) -> int:
    n, write = int(argv[1]), "--write" in argv
    raw = open(VAULT, "rb").read()
    text = raw.decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    l26 = [i for i, ln in enumerate(lines) if ln.startswith("| L26 | 22 | CR-GOV-CITED-RULINGS |")]
    c242 = [i for i, ln in enumerate(lines) if ln.startswith("| **CL-242** |")]
    if len(l26) != 1 or len(c242) != 1:
        print(f"REFUSED: L26 rows {len(l26)}, CL-242 rows {len(c242)}; each must be exactly one")
        return 2
    new = list(lines)

    row = lines[l26[0]]
    a = "| engineering | OPEN — ~~BUILT~~ 2026-10-07 (addendum 629) —"
    b = ("| engineering | BUILT 2026-10-14 (addendum %d) — (b) the haircut's stale reasons struck and corrected "
         "in `adaptive_apex/runtime/economics.py` and `config/system.yaml`, (c) the cited-values lens reads "
         "`config/` YAML and reads a triggered ruling CONDITIONAL, never AGREE; (a) stays Hussain's. "
         "~~OPEN~~ — ~~BUILT~~ 2026-10-07 (addendum 629) —" % n)
    c = "its own mechanism, its own research |"
    d = ("its own mechanism, its own research *Dated note 2026-10-14 (addendum %d): (b) and (c) DONE; (a) is "
         "still Hussain's, and `research/R-CL242-sitting-reach.md` §5 puts the evidence beside it: the "
         "grade-A measurements point below 0.5, not up to 0.75.* |" % n)
    e = "`research/R-F25-cited-rulings.md` | 629 |"
    f = ("`research/R-F25-cited-rulings.md`; 2026-10-14: `tests/test_cited_values.py` (+4), "
         "`tests/test_cl242_sitting_reach.py` (10), `scripts/mc_cl242_sitting_reach.py` "
         "(`artifacts/cl242_sitting_reach/`), `research/R-CL242-sitting-reach.md` | 629, %d |" % n)
    for old, rep in ((a, b), (c, d), (e, f)):
        if row.count(old) != 1:
            print(f"REFUSED: L26 does not hold exactly one {old[:60]!r}")
            return 2
        row = row.replace(old, rep)
    new[l26[0]] = row

    row = lines[c242[0]]
    if not row.endswith("| — | OPEN |"):
        print(f"REFUSED: CL-242 does not end '| — | OPEN |': {row[-60:]!r}")
        return 2
    row = row[: -len("| — | OPEN |")] + (
        "| L26 | ~~OPEN~~ FOLDED 2026-10-14 as `CR-GOV-CITED-RULINGS` (addendum %d) - the sitting reads every "
        "RULINGS paragraph of a block, a note filed under an addendum no longer retires its raises, and a "
        "ruling owed only in prose or left in a closed row's cell is listed for a session by "
        "`tools/rulings_tickets.py`; the floor's own ruling was taken 2026-10-14 |" % n)
    new[c242[0]] = row

    changed = [i for i, (x, y) in enumerate(zip(lines, new)) if x != y]
    if len(new) != len(lines) or changed != sorted(l26 + c242):
        print(f"REFUSED: the edit would touch lines {changed}, expected {sorted(l26 + c242)}")
        return 2
    for i in changed:
        print(new[i][:400], "...\n")
    if write:
        out = nl.join(new).encode("utf-8")
        assert out.replace(new[l26[0]].encode(), b"").replace(new[c242[0]].encode(), b"") == \
            raw.replace(lines[l26[0]].encode(), b"").replace(lines[c242[0]].encode(), b""), "byte proof failed"
        open(VAULT, "wb").write(out)
        print("WRITTEN: two rows; every other line byte-identical")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
