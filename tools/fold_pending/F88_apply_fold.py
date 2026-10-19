"""F88 (CL-298) register writes — row by row, byte-identical or REFUSE.

Two edits and nothing else:
  1. INSERT the `L78 CR-CREATION-E-FORM` row after the last L-row (L77 is
     prod-49's F14 row CR-FX-ALIGNED-CANDLE, agreed 2026-10-19).
  2. REPLACE CL-298's Status cell: `OPEN` -> struck, with the fold's note.

Every other line in the file must be byte-identical to what this script read,
and the file is read IMMEDIATELY before the write.

    py -3.14 tools/fold_pending/F88_apply_fold.py --addendum N            # dry run
    py -3.14 tools/fold_pending/F88_apply_fold.py --addendum N --write
"""
from __future__ import annotations

import argparse
import io
import os
import pathlib

VAULT = pathlib.Path(os.path.expanduser("~")) / "Documents" / "AMOS-vault"
REG = VAULT / "05-build" / "open-items.md"

SEQ = "L78"

ROW = (
    "| L78 | DONE | CR-CREATION-E-FORM | The creation loop's §E form was built "
    "from a constant table, dropped after spawn, missing E15 and every R1 "
    "basis, and false on four families (CL-298) | engineering | BUILT "
    "2026-10-19 (addendum {add}; RULED by Hussain, addendum 799: record now, "
    "gate later). `adaptive_apex/research/creation_form.py` builds each "
    "family's form from the owners the loop already reads (the effect's "
    "known_knowns citation or KU_HYPS hypothesis, E15a, the runner's "
    "conventions, `run_specifications.GRIDS`, and `FORM_BASIS` in "
    "`scripts/loop_background.py`, transcribed from each GRIDS comment or "
    "E15a and citing which); a basis stated nowhere is named NO_BASIS, never "
    "invented. The four E11/E10 contradictions are resolved by each rule's "
    "own hold, read in code first. `spawn()` carries the form's digest and "
    "verdict on the trial basis, so intake's spec hash covers it; "
    "`judge_survivor` writes the record as the row's `form` block; "
    "`creation_completeness.GATES` stays False and nothing reads the record. "
    "Live before/after: 0 of 5,497 judged rows carried a form; after, 4,750 "
    "COMPLETE, 747 NO_BASIS (CL-328), 0 contradictions where 425 rows sat. "
    "**LEFTOVERS:** stoch_rsi, divergence and lead_lag candidates carry no "
    "basis in any owner - FAULT CL-328 (F92, logged OPEN by this fold); "
    "gating on the record - RULING later, on CL-39 sub-ruling 1's shadow "
    "evidence (addendum 799); the loops run it only after a release - LIMIT "
    "(CL-244) | nothing blocks it | 2 | creation | M14 | "
    "`tests/test_f88_creation_form.py` (12) | "
    "`scripts/mc_f88_creation_form.py` GREEN (20 seeds, P1-P6; before/after "
    "recorded); `research/R-F88-creation-form.md` | addendum {add} |"
)

OLD_STATUS = "| OPEN |"
NEW_STATUS = {
    "CL-298": ("| ~~OPEN~~ FOLDED 2026-10-19 as `CR-CREATION-E-FORM` (L78, addendum {add}) - "
               "RULED record now, gate later (addendum 799). The form is built from the "
               "loop's own owners, recorded on every judged row and by digest on the "
               "spawn trial's basis, assessed in shadow, GATES False. Measured: 0 of "
               "5,497 rows carried a form; after, 4,750 COMPLETE, 747 NO_BASIS "
               "(CL-328), 0 contradictions |"),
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
    eol = "\r" if before[last_l].endswith("\r") else ""
    after.insert(last_l + 1, ROW.format(add=add) + eol)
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
    data = "\n".join(after)
    if read() != before:
        raise SystemExit("REFUSE: the register changed while this ran; re-run")
    io.open(REG, "w", encoding="utf-8", newline="").write(data)
    print(f"  WRITTEN: {REG}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
