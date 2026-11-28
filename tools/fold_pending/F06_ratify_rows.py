"""F06 after the sitting (addendum 682): strike, never delete, in two rows.

L47's limit (b) was false as written and its item (d) is settled by ratification;
CL-78's Status said R-F06-2 was provisional. Every other line of open-items.md
is proved byte-identical; refuses rather than writes on any mismatch.
"""
from pathlib import Path

VAULT = Path.home() / "Documents" / "AMOS-vault" / "05-build" / "open-items.md"
EDITS = {
    "| L47 |": [
        ("(b) ONC cannot read one cluster (k from 2), E-graded;",
         "(b) ~~ONC cannot read one cluster (k from 2), E-graded~~ *(struck 2026-10-12, "
         "addendum 682: identical members read K = 1, a noisy single bet 2-6 - measured; "
         "every departure is the harsher hurdle)*;"),
        ("(d) R-F06-1 and R-F06-2 are SELF-RESOLVED, PROVISIONAL until Hussain confirms",
         "(d) ~~R-F06-1 and R-F06-2 are SELF-RESOLVED, PROVISIONAL until Hussain confirms~~ "
         "*(2026-10-12: both RATIFIED by Hussain, addendum 682)*"),
    ],
    "| **CL-78** |": [
        ("(R-F06-2, provisional)", "(R-F06-2, ~~provisional~~ ratified 2026-10-12, addendum 682)"),
    ],
}

lines = VAULT.read_text(encoding="utf-8").split("\n")
before = list(lines)
touched = {}
for prefix, subs in EDITS.items():
    idx = [i for i, l in enumerate(lines) if l.startswith(prefix)]
    assert len(idx) == 1, (prefix, idx)
    row = lines[idx[0]]
    cells = row.count(" | ")
    for old, new in subs:
        assert row.count(old) == 1, (prefix, old[:40])
        row = row.replace(old, new)
    assert row.count(" | ") == cells, f"{prefix} cell count moved"
    lines[idx[0]] = row
    touched[idx[0]] = prefix
for k, (a, b) in enumerate(zip(before, lines)):
    assert (a != b) == (k in touched), k
assert len(lines) == len(before)
assert VAULT.read_text(encoding="utf-8").split("\n") == before, "file moved during the apply"
VAULT.write_text("\n".join(lines), encoding="utf-8")
print("written:", sorted(touched.values()))
