"""F37-SALTED-HASH-SEEDS (CL-134): the vault register's two lines, written ROW
BY ROW. Every other line of `05-build/open-items.md` is proved byte-identical,
and nothing is written on any mismatch.

    py -3.14 tools/fold_pending/F37_apply_fold.py <addendum N> [--write]

Edits exactly:
  * the CL-134 row: a dated italic fold note appended to its evidence cell,
    its register cell `—` -> `L14`, its status `OPEN` -> `FIXED 2026-10-08
    (addendum N)` -- CL-118's shape (its sibling, addendum 632);
  * L14's named-and-not-done cell: one dated italic note after item (c)'s.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"

n = int(sys.argv[1])
write = "--write" in sys.argv[2:]

raw = REG.read_bytes()
nl = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(nl)

cl = [i for i, l in enumerate(lines) if l.startswith("| **CL-134** |")]
l14 = [i for i, l in enumerate(lines) if l.startswith("| L14 | DONE | CR-CHECK-CAN-ANSWER |")]
assert len(cl) == 1 and len(l14) == 1, (cl, l14)
ci, li = cl[0], l14[0]

old_cl = lines[ci]
TAIL = " | eng | no | — | OPEN |"
assert old_cl.endswith(TAIL), old_cl[-80:]
EV_END = " How far the salt moves either recorded figure is UNMEASURED"
assert old_cl.count(EV_END + " |") == 1, "the evidence cell's end moved"
note = (f" *Folded 2026-10-08 (addendum {n}, attached to L14 beside CL-118): MEASURED. "
        "The salt reached ONE predictor (`subset_std`, 204 of 204 cells; its AUC 0.517-0.635 and its "
        "Spearman sign both moved over 8 interpreters, every other field byte-identical) and the sim's "
        "rotten types (32 of 32 verdicts held; governance incidents 12,756-15,192; B_DYNAMIC's worst "
        "margin +0.26% to +0.40%). Seeds are now the cell's name (numpy's recipe) and a str seed "
        "(`types_seed`); the store refuses a mixed resume; `adaptive_apex/governance/salted_hash_scan.py` "
        "makes every builtin hash() call in the estate carry a reason. Found here and logged: CL-136; "
        "research/R-CL134-salted-hash-seeds.md.*")
new_cl = old_cl.replace(EV_END + " |", EV_END + "." + note + " |", 1)
new_cl = new_cl[: -len(TAIL)] + f" | eng | no | L14 | FIXED 2026-10-08 (addendum {n}) |"

old_l14 = lines[li]
C_DONE = ("*(c) DONE 2026-10-07 (addendum 632): CL-118 fixed as its own act - the re-judge names each "
          "spawn by its cell and hands its rows back in order, so two identical runs write "
          "byte-identical rows.*")
assert old_l14.count(C_DONE) == 1, "item (c)'s note moved"
new_l14 = old_l14.replace(
    C_DONE, C_DONE + f" *CL-134, (c)'s sibling, attached and FIXED 2026-10-08 (addendum {n}): the decay "
    "gate and the remediation-authority sim seeded from the salted builtin hash(); both now draw the "
    "same streams in every interpreter, and a guard makes every builtin hash() call carry a reason.*", 1)

out = list(lines)
out[ci], out[li] = new_cl, new_l14
changed = [i for i, (a, b) in enumerate(zip(lines, out)) if a != b]
assert len(out) == len(lines) and changed == sorted([ci, li]), changed
for i, (a, b) in enumerate(zip(lines, out)):
    if i not in (ci, li):
        assert a == b
blob = nl.join(out).encode("utf-8")
assert blob.count(b"\n") == raw.count(b"\n")
print(f"lines {ci + 1} and {li + 1} change; {len(lines) - 2} lines proved byte-identical")
if write:
    if REG.read_bytes() != raw:
        sys.exit("REFUSED: the register changed while this ran; nothing written")
    REG.write_bytes(blob)
    print("WRITTEN")
else:
    print("DRY RUN; pass --write")
