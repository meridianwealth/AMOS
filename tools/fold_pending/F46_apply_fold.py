"""F46 / CL-146 + CL-161 — the register writes for the fold, row by row, proved.

    py -3.14 tools/fold_pending/F46_apply_fold.py --addendum N [--write]

Three kinds of change and NOTHING else:
  1. CL-15, CL-76, CL-77: the EIGHT content pipes — `|ρ₁|`, `|δ̂|` twice,
     `|error|`, `|window mean − p0|` — written `\\|` (ruling R-F46-2,
     self-resolved, provisional). Proved per row: un-escaping the new line
     gives back the old line EXACTLY (no word moves), and the new line splits
     into exactly the header's 10 cells.
  2. CL-146 and CL-161: the Status cell, which must read exactly OPEN.
  3. Seq row L44 (CR-REGISTER-SHAPE; L43 was taken by F56, addendum 668),
     inserted before the first L row above
     44, its figures read from `artifacts/mc_f46_register_shape.json`.
REFUSES — writes nothing — unless every other line is byte-identical, L44 is
free, the Item cell is within ITEM_MAX_CHARS and no new cell carries a pipe.
The file is re-read immediately before the write and refused if it moved.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
from adaptive_apex.governance.id_registry import _cells  # noqa: E402

VAULT = os.environ.get("AMOS_VAULT") or os.path.expanduser("~/Documents/AMOS-vault")
REGISTER = os.path.join(VAULT, "05-build", "open-items.md")
ITEM_MAX_CHARS = 120
SEQ, SEQ_N = "L44", 44
ESC = "\\|"
TARGETS = {"CL-15": [("|ρ₁|", 1)], "CL-76": [("|δ̂|", 2)],
           "CL-77": [("|error|", 1), ("|window mean − p0|", 1)]}

ITEM = ("Nothing watched the registers' shape: a re-render broke every reader and "
        "the obvious repair lost rows (CL-146, CL-161)")


def gate() -> dict:
    with open(os.path.join(REPO, "artifacts", "mc_f46_register_shape.json"), encoding="utf-8") as fh:
        return json.load(fh)


def row(n: int, g: dict) -> str:
    seeds = g["seeds"]
    worlds = sum(o["worlds"] for o in seeds.values())
    h = g["history"]
    cells = [
        SEQ, "", "CR-REGISTER-SHAPE", ITEM, "engineering",
        f"BUILT 2026-10-09 (addendum {n}) — `adaptive_apex/governance/register_shape.py` "
        "reads each site register's shape for its own sake: RERENDERED (an aligning writer's "
        "fingerprint, or the residue of one edited over), MALFORMED (a delimiter row a renderer "
        "will not recognise) or UNPARSEABLE with the cause NOT located; every reader's "
        "`RegisterShapeChanged` now names the cause and the safe route; a P1 alert per damaged "
        "content (`alerts/rules.register_shape`); a last-known-good snapshot of each SOUND "
        "register every alerts cycle, so uncommitted rows have a second source; "
        "`tools/register_shape.py --repair` restores row by row with a proof and refuses what "
        "it cannot prove. **The writer is LOCATED in its own code:** Obsidian 1.14.4's Live "
        "Preview table editor, both 2026-10-08 occurrences replayed byte-exact; the VS Code "
        "formatter the row named is refuted by its own. Applied: the 10-08 repair's padded "
        "delimiter row (open-items line 538) and a committed residue in four retired-items "
        "tables; the three bare-pipe rows escaped (R-F46-2)",
        "nothing blocks it. **Named and NOT done:** (a) the durable prevention is the "
        "operator's — Obsidian has no setting to disable it, so keep the register in SOURCE "
        "mode or closed in Obsidian (R-F46-3, advice only); (b) the five retired-items rows in "
        "`MISSHAPED_ROWS` keep their bare pipes, a closed register; (c) "
        "`alerts/rulings.py` splits the fault log with its own splitter, agreeing with `_cells` "
        "on 163 of 163 rows today, latent; (d) R-F46-1/2 SELF-RESOLVED, PROVISIONAL pending "
        "Hussain's confirm; (e) the `Order` column left unregenerated (CL-151)",
        "2", "governance", "—",
        "`tests/test_f46_register_shape.py`",
        f"`scripts/mc_f46_register_shape.py` {g['verdict'].split(' (')[0]} — {worlds} planted "
        "worlds over both real writers, detection on every one, zero WRONG rows, every plant RED "
        f"on every seed; history {h['versions']} committed versions, {h['tables']} tables, 0 "
        "false positives; the two real damaged files restored with zero content changes",
        f"addendum {n}",
    ]
    for c in cells:
        assert "|" not in c, f"bare pipe in a new cell: {c[:60]}"
    assert len(ITEM) <= ITEM_MAX_CHARS, len(ITEM)
    return "| " + " | ".join(cells) + " |"


STATUS = {
    "CL-146": ("~~OPEN~~ FOLDED 2026-10-09 as `CR-REGISTER-SHAPE` (addendum {n}) — the writer "
               "LOCATED in Obsidian 1.14.4's own code (the Live Preview table editor rewrites the "
               "whole table the cursor is in), both occurrences replayed byte-exact and found to be "
               "ONE mechanism, the VS Code formatter refuted by its own; the shape is now read, "
               "snapshotted and repaired row by row with a proof, and the 10-08 repair's residue "
               "repaired"),
    "CL-161": ("~~OPEN~~ FOLDED 2026-10-09 as `CR-REGISTER-SHAPE` (addendum {n}) — the CL-28 "
               "and CL-107 claim REFUTED: both escape their pipes and both writers honour the "
               "escape; the three bare-pipe rows ESCAPED under R-F46-2 (self-resolved, "
               "provisional), `MISSHAPED_ROWS` 8 to 5"),
}


def body(l: str) -> str:
    return l.rstrip("\r\n")


def ending(l: str) -> str:
    return l[len(body(l)):]


def plan(raw: bytes, n: int, g: dict):
    lines = raw.decode("utf-8").splitlines(keepends=True)
    out = list(lines)
    changed = {}
    # 1 + 2: rows edited in place
    for i, l in enumerate(lines):
        b = body(l)
        m = re.match(r"^\| \*\*(CL-\d+)\*\* \|", b)
        if not m:
            continue
        cid = m.group(1)
        if cid in TARGETS:
            new = b
            for span, count in TARGETS[cid]:
                if new.count(span) != count:
                    raise SystemExit(f"REFUSED: {cid} carries {new.count(span)} of {span!r}, expected {count}")
                new = new.replace(span, ESC + span[1:-1] + ESC)
            if new.replace(ESC, "|") != b:
                raise SystemExit(f"REFUSED: {cid} would not un-escape to its own text")
            if len(_cells(new)) != 10:
                raise SystemExit(f"REFUSED: {cid} splits into {len(_cells(new))} cells, not 10")
            out[i] = new + ending(l)
            changed[i] = cid
        elif cid in STATUS:
            cells = b.split(" | ")
            if cells[-1] != "OPEN |":
                raise SystemExit(f"REFUSED: {cid}'s Status no longer reads OPEN: {cells[-1][:80]!r}")
            s = STATUS[cid].format(n=n)
            assert "|" not in s
            out[i] = " | ".join(cells[:-1] + [s + " |"]) + ending(l)
            changed[i] = cid
    if sorted(changed.values()) != sorted(list(TARGETS) + list(STATUS)):
        raise SystemExit(f"REFUSED: found {sorted(changed.values())}")
    # 3: the new Seq row
    header = next(l for l in lines if body(l).startswith("| Seq |"))
    ncols = body(header).count("|") - 1
    lrows = [(i, int(m.group(1))) for i, l in enumerate(lines)
             if (m := re.match(r"^\| L(\d+) \|", l))]
    if any(k == SEQ_N for _, k in lrows):
        raise SystemExit(f"REFUSED: {SEQ} already exists — another session took it")
    above = [i for i, k in lrows if k > SEQ_N]
    below = [i for i, k in lrows if k < SEQ_N]
    at = above[0] if above else below[-1] + 1
    new_row = row(n, g) + ending(lines[at - 1])
    if body(new_row).count("|") - 1 != ncols:
        raise SystemExit(f"REFUSED: new row has {body(new_row).count('|') - 1} cells, header {ncols}")
    out.insert(at, new_row)
    # THE PROOF: every pre-existing line not named above is byte-identical
    for i, l in enumerate(lines):
        j = i if i < at else i + 1
        if i in changed:
            continue
        if out[j] != l:
            raise SystemExit(f"REFUSED: line {i + 1} would change")
    assert len(out) == len(lines) + 1
    return out, changed, at


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--addendum", type=int, required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    g = gate()
    if not g["verdict"].startswith("GREEN"):
        raise SystemExit(f"REFUSED: the gate reads {g['verdict']}")
    raw = open(REGISTER, "rb").read()
    out, changed, at = plan(raw, a.addendum, g)
    print(f"OK: {SEQ} inserted at line {at + 1}; edited in place: "
          + ", ".join(f"{c} (line {i + 1})" for i, c in sorted(changed.items()))
          + f"; {len(raw.splitlines()) - len(changed)} other lines proved byte-identical")
    if a.write:
        if open(REGISTER, "rb").read() != raw:
            raise SystemExit("REFUSED: the register moved while this ran — re-run")
        open(REGISTER, "wb").write("".join(out).encode("utf-8"))
        print("WRITTEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
