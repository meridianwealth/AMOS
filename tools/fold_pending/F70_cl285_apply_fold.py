"""F70 `DATA-GAP-OPEN-ITEMS` close — CL-285 folded onto row L58 `CR-DATA-ACTS`.

Writes TWO cells of the vault register and nothing else, proving every other
line byte-identical and REFUSING on any mismatch (the L09 precedent):

  * the CL-285 fault row's Status cell: OPEN -> FOLDED, with the addendum;
  * row L58's Status cell: a dated CL-285 note appended.

    py -3.14 tools/fold_pending/F70_cl285_apply_fold.py <addendum N> [--write]

Without --write it prints the two cells as they will land. The id maps
(`CL_DISPOSITION`, `FOLDED_CL_IDS`) are committed as HEAD-plus-mine blobs by
the session, not written here.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

VAULT = Path(os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault"))
REG = VAULT / "05-build" / "open-items.md"


def cl285_status(n: int) -> str:
    return (f"FOLDED 2026-10-16 as `CR-DATA-ACTS` (row L58, addendum {n}) — the block's "
            f"field is read from the loop series' own sidecar (seven of the eight were a "
            f"field read, `close` against the universe entry's `adjusted_close`, "
            f"BASIS_MISMATCH on the day); the sidecar records what the block was cut "
            f"against (file, content digest, first bar, field, boundary-bar value); "
            f"`series/presample.seam_for` re-reads it against the series NOW — INTACT, "
            f"REBASED (recorded, never refused: measured, a constant factor moves no "
            f"rule), RESPANNED_EARLIER (refused, re-cut at the earlier boundary), "
            f"RESPANNED_LATER (the boundary stands), FIELD_CHANGED (refused, re-cut) — "
            f"and the decision takes the seam; the act re-cuts on the seam, never on the "
            f"digest. Live act: 252 re-cut, 3 real REBASED (TPL.US, FLEX.US, NEM.US), "
            f"TELWY.US EXHAUSTED at 2009-01-21, TIH.TO now ELIGIBLE on its own field |")


def l58_note(n: int) -> str:
    return (f" *Dated note 2026-10-16 (addendum {n}, session prod-8a): CL-285 folded here — "
            f"the pre-sample block carries the identity of the series it was cut against and "
            f"`series/presample.seam_for` re-reads the seam against the series now; the act "
            f"re-cut all 252 blocks (3 REBASED recorded, TELWY.US EXHAUSTED, TIH.TO ELIGIBLE). "
            f"The cluster's nine rows are all folded.*")


def build(text: str, n: int) -> str:
    lines = text.split("\n")
    out = []
    hit285 = hitl58 = 0
    for line in lines:
        if line.startswith("| **CL-285** |"):
            cells = line.split(" | ")
            assert cells[-1] == "OPEN |", cells[-1]
            cells[-1] = cl285_status(n)
            line = " | ".join(cells)
            hit285 += 1
        elif line.startswith("| L58 | "):
            cells = line.split(" | ")
            assert cells[2] == "CR-DATA-ACTS", cells[2]
            assert "CL-285" not in cells[5]
            cells[5] = cells[5] + l58_note(n)
            # Pinned by / Verified by: this fold's test file and gate, appended
            assert cells[10].startswith("`tests/test_f70_data_acts.py`"), cells[10][:40]
            cells[10] = cells[10] + ", `tests/test_cl285_presample_seam.py` (12)"
            assert cells[11].startswith("`scripts/mc_f70_data_acts.py`"), cells[11][:40]
            cells[11] = (cells[11] + "; `scripts/mc_cl285_presample_seam.py` GREEN on fixed "
                         "seeds 285 and 70 and fresh 20261016 (192 worlds, two runs "
                         "identical), 5 of 5 plants RED")
            line = " | ".join(cells)
            hitl58 += 1
        out.append(line)
    assert hit285 == 1 and hitl58 == 1, (hit285, hitl58)
    return "\n".join(out)


def main() -> int:
    n = int(sys.argv[1])
    write = "--write" in sys.argv
    before = REG.read_text(encoding="utf-8")
    after = build(before, n)
    b, a = before.split("\n"), after.split("\n")
    assert len(a) == len(b)
    changed = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    assert len(changed) == 2, changed
    for i in changed:
        assert a[i].startswith("| **CL-285** |") or a[i].startswith("| L58 | ")
    # every other line byte-identical, by construction of the zip above
    print(f"two lines change ({[i + 1 for i in changed]}); every other line of "
          f"{len(b)} byte-identical")
    if not write:
        for i in changed:
            print("---", a[i][:400], "...")
        return 0
    fd, tmp = tempfile.mkstemp(dir=str(REG.parent), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
        fh.write(after)
    try:
        from adaptive_apex.governance.durable_replace import durable_replace
        durable_replace(tmp, str(REG))
    except Exception:
        os.replace(tmp, str(REG))
    print("written:", REG)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    sys.exit(main())
