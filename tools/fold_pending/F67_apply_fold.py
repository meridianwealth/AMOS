"""F67 (CL-206, CL-297) register writes — row by row, byte-identical or REFUSE.

Three edits and nothing else:
  1. INSERT the `L76 CR-LIBRARY-RULE-FIDELITY` row after the last L-row
     (L75 is prod-49's F14 row, CR-VENDOR-FETCH-AND-TIME, agreed 2026-10-19).
  2-3. REPLACE CL-206's and CL-297's Status cell: `OPEN` -> struck, with the
     fold's note.

Every other line in the file must be byte-identical to what this script
read, and the file is read IMMEDIATELY before the write (peers write this
register concurrently). The `Order` column is NOT regenerated here
(`tools/register_order.py --write` runs last).

    py -3.14 tools/fold_pending/F67_apply_fold.py --addendum N            # dry run
    py -3.14 tools/fold_pending/F67_apply_fold.py --addendum N --write
"""
from __future__ import annotations

import argparse
import io
import os
import pathlib

VAULT = pathlib.Path(os.path.expanduser("~")) / "Documents" / "AMOS-vault"
REG = VAULT / "05-build" / "open-items.md"

SEQ = "L76"

ROW = (
    "| L76 | DONE | CR-LIBRARY-RULE-FIDELITY | A library rule decided on another "
    "series' EMA; martingale_dca tested a rule it is not and counted one trial "
    "twice (CL-206/297) | engineering | BUILT 2026-10-19 (addendum {add}; "
    "R-F67-1 RULED by Hussain, addendum 797). CL-297: `scripts/run_specifications.py` "
    "`_ema` keyed its cache on `id(s)`, which CPython recycles; an entry now holds "
    "its series and is served only to that object, unchanged in length and "
    "endpoints, at most `EMA_CACHE_SERIES` (32) series (readers: macd and "
    "ma_crossover's EMA members; the row named hull_ma, which never calls it). "
    "Exposure 1,108 judged rows (2 passes); which were actually served stale is "
    "unrecoverable (1,104 carry no run id); the one forward EMA strategy "
    "(S-BG-10924) matches a clean replay. CL-206: the grid crosses `take` only "
    "(`step` was never read; 118 duplicate pool trials recorded; effective_trials "
    "already 2 by clustering), and martingale_dca is PARKED by R-F67-1: "
    "`config/theme_variants.yaml` `parked` read first by `theme_variants.ThemePlan."
    "allowed`, UNTESTABLE UNDER E13 on every cell, the family still admitted, its "
    "63 rows recorded as verdicts on a different rule "
    "(`artifacts/f67_martingale_dca_verdicts.json`), nothing deleted. "
    "**LEFTOVERS:** an interior bar rewritten in place in an already-cached list "
    "is not detected - LIMIT (no caller does; stated in `_ema`); the parked "
    "family leaves the KC4 cross-rule pool, which is the planned set by its own "
    "docstring - LIMIT (consequence of the ruling, no check changed); the "
    "martingale ladder is measured off the judge only - LIMIT (building it is "
    "money-path work, option 2 of R-F67-1, not chosen) | nothing blocks it | 3 "
    "| creation | M14 | `tests/test_f67_rule_fidelity.py` (10), "
    "`tests/test_f67_park.py` (9) | `scripts/mc_f67_rule_fidelity.py` GREEN (20 "
    "seeds, I1-I6; the id-keyed replica RED on every seed, wrong on 2,967 of "
    "3,000 under tight reuse); `scripts/mc_f67_martingale_ladder.py` instrument "
    "GREEN at 1,000 worlds (OU edge, fair game, survivorship plants), real "
    "ladder trails holding by 0.048-0.057 Sharpe on 1,158 series; "
    "`research/R-F67-library-rule-fidelity.md` | addendum {add} |"
)

OLD_STATUS = "| OPEN |"
NEW_STATUS = {
    "CL-206": ("| ~~OPEN~~ FOLDED 2026-10-19 as `CR-LIBRARY-RULE-FIDELITY` (L76, addendum {add}) - "
               "the grid crosses `take` only (`step` carried fixed, unread, so the candidate "
               "and pool ids are unchanged); PARKED by R-F67-1 (RULED, addendum 797) as "
               "UNTESTABLE UNDER E13 in `config/theme_variants.yaml`, the family still "
               "admitted; its 63 rows and 118 duplicate sweep trials recorded in "
               "`artifacts/f67_martingale_dca_verdicts.json`. Measured: every row's "
               "effective_trials read 2, so the deflation's effective count was protected "
               "by clustering and the row's harm was the pool's nominal count |"),
    "CL-297": ("| ~~OPEN~~ FOLDED 2026-10-19 as `CR-LIBRARY-RULE-FIDELITY` (L76, addendum {add}) - "
               "the cache holds the series it computed from and serves only that object, "
               "unchanged in length and endpoints, bounded at 32 series. The row's reader "
               "list is corrected by measurement: `r_hull_ma` never calls `_ema`; "
               "`r_ma_crossover`'s EMA members do. Exposure 1,108 judged rows, 2 passes; "
               "the forward strategy S-BG-10924 matches a clean-cache replay |"),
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
