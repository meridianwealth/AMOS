"""F63 EXECUTION-LATENCY-UNMEASURED, second fold (CL-228; CL-278 fixed inside it):
the vault register's cells, and the four shared repo files, as HEAD-plus-mine.

Proves every pre-existing line byte-identical and REFUSES rather than writes on
any mismatch (the fold protocol, rule 2). Row by row, never a blanket replace.
Adapted from F77's apply script.

    py -3.14 tools/fold_pending/F63_apply_fold.py <addendum N> vault  <src.md>  <out.md>
    py -3.14 tools/fold_pending/F63_apply_fold.py <addendum N> repo   <name> <src.py> <out.py> [--baseline K]

`vault` applies the register cells to <src.md> (the working copy, or
`git show HEAD:05-build/open-items.md` for the HEAD-plus-mine blob; HEAD has
no CL-278 row, so the row is inserted after CL-277 when absent) and writes
<out.md>. `repo` applies one shared file's lines: name is one of
id_registry, test_one_register, benchmark, fold_clusters. Bytes in, bytes
out — never write_text, which rewrites line endings on Windows.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

N = int(sys.argv[1])
MODE = sys.argv[2]
DATE = "2026-10-16"

CL278_ROW_WORKING = Path.home() / "Documents" / "AMOS-vault" / "05-build" / "open-items.md"

NOTE_228 = (f"~~OPEN~~ FOLDED {DATE} as `CR-EXECUTION-DELAY` (L45 second fold, addendum {N}) - "
            "the IBKR adapter now answers `sync_order` / `poll_order` in the estate's shape with the venue's OWN "
            "execution time: the last execution's `trade_time_r` from `/iserver/account/trades` (ms to s), "
            "`lastExecutionTime_r` the fallback, ABSENT with its reason when neither is on record - never "
            "`order_time`; `live_bot._journal_fill` no longer stamps an untimed fill at its submission")
NOTE_278 = (f"~~OPEN~~ FIXED {DATE} inside the CL-228 fold (L45, addendum {N}) - the estate's quantity fields "
            "are ADDED to the same status read (Y01's shape kept), so T2's bounded wait sees an IBKR fill; "
            "plant and twin in `tests/test_cl228_ibkr_fill_time.py`")
L45_BUILT_APPEND = (f" **Second fold {DATE} (CL-228, addendum {N}):** `adaptive_apex/execution/live_ibkr_adapter.py` "
                    "`normalize_ibkr_order` / `sync_order` / `poll_order` put the venue's execution time on the IBKR "
                    "leg's FILL row (the last execution's `trade_time_r`, terminal orders only, `fill_time_basis` "
                    "named; untimed with its reason, never the submission); `_journal_fill`'s `open_time` fallback "
                    "struck; CL-278 (T2's fill wait blind to IBKR's `cum_fill`) fixed in the same diff. Reading "
                    f"{DATE}: still 0 orders on the journal, WAITS_ON_EXECUTION on both venues - now for want of "
                    "orders, not by construction")
L45_C_OLD = "(c) IBKR fills reach the journal untimed (its sync status carries no execution time);"
L45_C_NEW = (f"~~(c) IBKR fills reach the journal untimed (its sync status carries no execution time)~~ (c) DONE "
             f"{DATE}, CL-228 (addendum {N});")
L45_TESTS_APPEND = ", `tests/test_cl228_ibkr_fill_time.py` (24)"
L45_GATE_APPEND = (f"; `scripts/mc_cl228_ibkr_fill_time.py` GREEN on 3 seeds (addendum {N}): 4 of 4 invariants, "
                   "4 of 4 plants RED - the submission, first-execution and share-weighted stamps each call a "
                   "20-minute completion FAST 100% on T_tail where the completion stamp never does")


def _vault(src: Path, out: Path) -> None:
    text = src.read_bytes().decode("utf-8")
    lines = text.split("\n")
    new, changed, inserted = [], {}, False
    have_278 = any(ln.startswith("| **CL-278** |") for ln in lines)
    row_278 = None
    if not have_278:
        for ln in CL278_ROW_WORKING.read_bytes().decode("utf-8").split("\n"):
            if ln.startswith("| **CL-278** |"):
                row_278 = ln
        if row_278 is None:
            sys.exit("REFUSED: no CL-278 row in the working copy to insert")
    for ln in lines:
        if ln.startswith("| **CL-228** |"):
            if not ln.rstrip().endswith("| OPEN |"):
                sys.exit(f"REFUSED: CL-228's Status cell is not OPEN: {ln[-80:]!r}")
            ln = ln.rstrip()[: -len("OPEN |")] + NOTE_228 + " |"
            changed["228"] = 1
        elif ln.startswith("| **CL-278** |"):
            if not ln.rstrip().endswith("| OPEN |"):
                sys.exit(f"REFUSED: CL-278's Status cell is not OPEN: {ln[-80:]!r}")
            ln = ln.rstrip()[: -len("OPEN |")] + NOTE_278 + " |"
            changed["278"] = 1
        elif ln.startswith("| L45 |"):
            cells = ln.split(" | ")
            if len(cells) != 13:
                sys.exit(f"REFUSED: L45 has {len(cells)} cells, expected 13")
            # cells: [0]'| L45', [1]Status, [2]Id, [3]Item, [4]Owner, [5]BUILT, [6]Blocked on,
            #        [7]Tier, [8]Workstream, [9]Milestone, [10]Tests, [11]Gate, [12]'Source |' (the row's end)
            if "CL-228" in ln:
                sys.exit("REFUSED: L45 already carries the CL-228 fold")
            if L45_C_OLD not in cells[6]:
                sys.exit("REFUSED: L45's (c) clause not found as expected")
            cells[5] = cells[5] + L45_BUILT_APPEND
            cells[6] = cells[6].replace(L45_C_OLD, L45_C_NEW, 1)
            cells[10] = cells[10] + L45_TESTS_APPEND
            cells[11] = cells[11] + L45_GATE_APPEND
            ln = " | ".join(cells)
            changed["L45"] = 1
        new.append(ln)
        if row_278 is not None and ln.startswith("| **CL-277** |"):
            r = row_278
            if r.rstrip().endswith("| OPEN |"):
                r = r.rstrip()[: -len("OPEN |")] + NOTE_278 + " |"
                changed["278"] = 1
            elif r.rstrip().endswith(NOTE_278 + " |"):
                changed["278"] = 1          # the working copy already carries this fold's cell
            else:
                sys.exit(f"REFUSED: the working copy's CL-278 Status cell is neither OPEN nor this fold's: {r[-120:]!r}")
            new.append(r)
            inserted = True
    if set(changed) != {"228", "278", "L45"}:
        sys.exit(f"REFUSED: changed {sorted(changed)}, expected 228, 278, L45")
    # proof: every pre-existing line unchanged except the three edited rows
    old_rows = lines
    new_rows = [ln for ln in new if not (inserted and ln.startswith("| **CL-278** |"))]
    assert len(old_rows) == len(new_rows), (len(old_rows), len(new_rows))
    diff = [i for i, (a, b) in enumerate(zip(old_rows, new_rows)) if a != b]
    # a HEAD source has no CL-278 row: it is INSERTED, so only two pre-existing rows change
    expect = 3 if have_278 else 2
    assert len(diff) == expect and all(
        old_rows[i].startswith(("| **CL-228** |", "| **CL-278** |", "| L45 |")) for i in diff), diff
    out.write_bytes("\n".join(new).encode("utf-8"))
    print(f"PROVED vault: {len(old_rows)} pre-existing lines, 3 rows changed"
          f"{', CL-278 row inserted after CL-277' if inserted else ''} -> {out}")


REPO_EDITS = {
    "id_registry": [
        ('    "197": "CR-EXECUTION-DELAY",\n',
         '    "197": "CR-EXECUTION-DELAY",\n'
         '    # F63 second fold (CL-228): the IBKR leg\'s FILL row carries the venue\'s\n'
         '    # own execution time (the last execution\'s trade_time_r; untimed with its\n'
         '    # reason, never the submission); _journal_fill\'s open_time fallback struck.\n'
         f'    # Attaches to L45 (addendum {N}).\n'
         '    "228": "CR-EXECUTION-DELAY",\n'
         '    # CL-278, fixed INSIDE the CL-228 fold (FIX_DRILL LEFTOVERS rule, all five\n'
         '    # held): T2\'s fill wait could not read IBKR\'s cum_fill; the estate\'s\n'
         '    # quantities are added to the same status read. Logged through the door\n'
         f'    # into F79, disposed in the same commit. Attaches to L45 (addendum {N}).\n'
         '    "278": "CR-EXECUTION-DELAY",\n'),
    ],
    "test_one_register": [
        ('    "197",    # L45 CR-EXECUTION-DELAY — how fast we trade, computed from the journal (F63, addendum 674)\n',
         '    "197",    # L45 CR-EXECUTION-DELAY — how fast we trade, computed from the journal (F63, addendum 674)\n'
         f'    "228",    # L45 CR-EXECUTION-DELAY — the IBKR leg\'s FILL row carries the venue\'s own execution time (F63 second fold, addendum {N})\n'
         f'    "278",    # L45 CR-EXECUTION-DELAY — T2\'s fill wait sees an IBKR fill from the same status read; fixed inside the CL-228 fold (F63, addendum {N})\n'),
        ("UNFOLDED_CL_BASELINE = 48   # RAISED 2026-10-15 by F68's third fold (+1: CL-276 logged OPEN, addendum 740), measured on HEAD+mine\n",
         "#: ~~UNFOLDED_CL_BASELINE = 48~~   # RAISED 2026-10-15 by F68's third fold (+1: CL-276 logged OPEN, addendum 740), measured on HEAD+mine\n"
         f"#: LOWERED {DATE} by F63's second fold (CL-228 folded onto L45; CL-278 logged\n"
         "#: through the door and FIXED inside the same fold, so +1 and -1 cancel;\n"
         f"#: session prod-07, addendum {N}). MEASURED with `build_index()` and this\n"
         "#: file's own filter on the vault working copy (HEAD 51ad8f9 plus every\n"
         "#: peer's uncommitted row, CL-279 among them) under HEAD 5bd426d's\n"
         "#: CL_DISPOSITION plus \"228\" and \"278\": BASELINE_MEASURED_HERE. Session\n"
         "#: prod-c5's CL-231 (-1, addendum 747) is on disk uncommitted and NOT in this\n"
         "#: figure; whichever of us lands second re-measures.\n"
         f"UNFOLDED_CL_BASELINE = BASELINE_MEASURED_HERE   # LOWERED {DATE} by the F63 second fold (CL-228), measured on HEAD+mine\n"),
    ],
    "benchmark": [
        ('    "CL-277": "K16",\n',
         '    "CL-277": "K16",\n'
         "    # a venue field never read: IBKR's cum_fill / average_price not mapped to\n"
         "    # the estate's filled_quantity / avg_fill_price on the status read T2\n"
         "    # waits on (fixed inside the CL-228 fold)\n"
         '    "CL-278": "K05",\n'),
    ],
    "fold_clusters": [
        ('        rows=("277",),\n', '        rows=("277", "278"),\n'),
    ],
}


def _repo(name: str, src: Path, out: Path, baseline: str | None) -> None:
    text = src.read_bytes().decode("utf-8")
    for old, new in REPO_EDITS[name]:
        if baseline is not None:
            new = new.replace("BASELINE_MEASURED_HERE", baseline)
        if text.count(old) != 1:
            sys.exit(f"REFUSED: {name}: anchor found {text.count(old)} times: {old[:70]!r}")
        text = text.replace(old, new, 1)
    if "BASELINE_MEASURED_HERE" in text:
        sys.exit("REFUSED: the ratchet baseline was not supplied (--baseline K)")
    out.write_bytes(text.encode("utf-8"))
    print(f"PROVED repo {name}: {len(REPO_EDITS[name])} anchor(s) replaced once each -> {out}")


if MODE == "vault":
    _vault(Path(sys.argv[3]), Path(sys.argv[4]))
elif MODE == "repo":
    bl = None
    if "--baseline" in sys.argv:
        bl = sys.argv[sys.argv.index("--baseline") + 1]
    _repo(sys.argv[3], Path(sys.argv[4]), Path(sys.argv[5]), bl)
else:
    sys.exit("mode is vault or repo")
