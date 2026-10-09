"""F59 (CL-168) register writes — row by row, byte-identical or REFUSE.

Two edits and nothing else:
  1. INSERT the `L42 CR-REGIME-PROPOSALS` row after the last L-row.
  2. REPLACE CL-168's Status cell: `OPEN` -> struck, with the fold's note.

Every other line in the file must be byte-identical to what this script
read, and the file is read IMMEDIATELY before the write — session -29 is
repairing line 538's delimiter row concurrently, so a snapshot taken
earlier would refuse on a repair rather than carry it.

The `Order` column is NOT regenerated (CL-151, concurrent sessions).

    py -3.14 tools/fold_pending/F59_apply_fold.py            # dry run
    py -3.14 tools/fold_pending/F59_apply_fold.py --write
"""
from __future__ import annotations

import argparse
import io
import os
import pathlib
import sys

VAULT = pathlib.Path(os.path.expanduser("~")) / "Documents" / "AMOS-vault"
REG = VAULT / "05-build" / "open-items.md"

SEQ = "L42"

ROW = (
    "| L42 | DONE | CR-REGIME-PROPOSALS | D7 grades TWO adaptation classes "
    "Stage-1 shadow-testable and nothing proposed in the first, so exit "
    "measure 7 could not close by running (CL-168) | engineering | "
    "BUILT 2026-10-09 (addendum {add}). `adaptive_apex/research/"
    "regime_proposals.py` probes the LIVE calm/volatile boundary "
    "(`filtered_labels`' `vol_quantile`, read from its signature, never "
    "copied) on the regime loop's own ten instruments: the occasion is "
    "Kupiec unconditional coverage CORRECTED for serial dependence by the "
    "hit process' own (1+rho)/(1-rho), at R-KILL-4's existing alpha against "
    "a DERIVED chi2(1) critical value; the proposal is the quantile "
    "restoring the declared tail share, BOUNDED at the median by the "
    "parameter's own documented purpose; both forecast heads score from "
    "market data alone, so no head waits on a human act. Measured: realised "
    "tail share 0.083-0.200 against a declared 0.300 on 10 of 10, adjusted "
    "LR 7.50-34.18; the bound BINDS on 6, which are DECLINED with the "
    "contradiction written. Measure 7's NO_INSTRUMENT is GONE | nothing "
    "blocks it. **Named and NOT done:** (a) the first SCORED row arrives "
    "one horizon after the first raise (63-126 bars), so the class reads "
    "AWAITING_HORIZON, a move in kind and not a close; (b) the sweep is a "
    "CLI (`scripts/run_regime_proposals.py`), run once for real on "
    "2026-10-09 and not yet scheduled; (c) the measured CAUSE is the "
    "expanding estimation window, logged as CL-171 (new cluster "
    "F60-REGIME-WINDOW-UNBOUNDED) and deliberately NOT proposed - Pesaran "
    "and Timmermann 2007 refuse a blanket shortening; (d) two of the "
    "class's three named sub-classes hold NO parameter in this estate and "
    "are recorded ABSENT, so the class is generated and not complete | 2 | "
    "cost-and-paper | M14 | done when: D7's first Stage-1 class has a live "
    "generator whose occasion is measured on market data with a "
    "serial-dependence correction; no proposal is raised that violates the "
    "parameter's own documented purpose, and one that would is recorded as "
    "a contradiction rather than a silence; both forecast heads are "
    "scorable without a human act; the sub-classes the estate holds no "
    "parameter for are named ABSENT rather than implied covered; and "
    "nothing is ever applied | `tests/test_f59_regime_proposals.py` (41); "
    "`scripts/mc_f59_regime_proposals.py` GREEN - **12 of 12 plants RED "
    "over fixed seeds 7 and 11 plus a fresh seed, 200 worlds per rate "
    "cell**, green twin inside the size band on every seed, size 3.5% and "
    "power 65/99/100% (discrimination is power AT a controlled size, two "
    "conditions), two runs byte-identical; THREE of its own checks were "
    "FALSE first and were repaired by running them, not by reading them - "
    "a 2-seed test of a 5%-size rule, a near-absorbing world that does not "
    "concentrate, and a plant world that was seed-dependent; "
    "`research/R-F59-regime-threshold-proposals.md` (five A-grade sources, "
    "three quoted from source, one arguing the other way; three legs + "
    "agreement) | {add} |"
)

OLD_STATUS = "| OPEN |"
NEW_STATUS = (
    "| ~~OPEN~~ FOLDED 2026-10-09 as `CR-REGIME-PROPOSALS` (addendum {add}) "
    "- the first class has a generator: `research/regime_proposals.py`, the "
    "live `vol_quantile`, a Markov-corrected coverage occasion bounded by "
    "the parameter's own purpose, both heads scorable from market data. The "
    "row's figures HELD and moved by one sweep (44 rows / 22 sweeps, still "
    "0 raised). Measure 7's NO_INSTRUMENT is gone; the class reads "
    "AWAITING_HORIZON. The expanding window is the measured cause and is "
    "CL-171 |"
)


def read():
    return io.open(REG, encoding="utf-8", newline="").read().split("\n")


def locate(lines):
    """(index of the last L-row, index of CL-168's row). Both must be
    unambiguous or this refuses."""
    l_rows = [i for i, s in enumerate(lines)
              if s.startswith("| L") and s[3:4].isdigit() or
              (s.startswith("| L") and s[2:4].rstrip(" ").isdigit())]
    l_rows = [i for i, s in enumerate(lines)
              if s.startswith("| L") and s.split("|")[1].strip()[1:].isdigit()]
    if not l_rows:
        raise SystemExit("REFUSE: no L-numbered Seq rows found")
    taken = {lines[i].split("|")[1].strip() for i in l_rows}
    if SEQ in taken:
        raise SystemExit(f"REFUSE: Seq {SEQ} already exists — another session "
                         "took it; pick the next and re-run")
    cl = [i for i, s in enumerate(lines) if s.startswith("| **CL-168**")]
    if len(cl) != 1:
        raise SystemExit(f"REFUSE: CL-168's row matched {len(cl)} times")
    if lines[cl[0]].count(OLD_STATUS) != 1:
        raise SystemExit("REFUSE: CL-168's row does not carry exactly one "
                         f"{OLD_STATUS!r}; it may already be folded")
    return l_rows[-1], cl[0]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--addendum", required=True,
                    help="the addendum number, taken inside the lock")
    args = ap.parse_args()
    add = str(int(args.addendum))

    before = read()
    last_l, cl_i = locate(before)
    print(f"  last L-row at line {last_l + 1}: "
          f"{before[last_l].split('|')[1].strip()}")
    print(f"  CL-168's row at line {cl_i + 1}")

    after = list(before)
    after[cl_i] = before[cl_i].replace(OLD_STATUS, NEW_STATUS.format(add=add))
    after.insert(last_l + 1, ROW.format(add=add))

    # THE PROOF: every pre-existing line byte-identical except the two named.
    changed = []
    bi = 0
    for i, line in enumerate(after):
        if i == last_l + 1:
            continue                      # the inserted row
        if bi >= len(before):
            raise SystemExit("REFUSE: the rewrite is longer than one insert")
        if before[bi] != line:
            changed.append(bi)
        bi += 1
    if bi != len(before):
        raise SystemExit(f"REFUSE: consumed {bi} of {len(before)} lines")
    expected = [cl_i]
    if changed != expected:
        raise SystemExit(f"REFUSE: lines {changed} changed; expected only "
                         f"{expected} (CL-168's Status cell)")
    print(f"  PROVED: {len(before)} pre-existing line(s), exactly 1 changed "
          f"(line {cl_i + 1}) and 1 inserted (line {last_l + 2})")
    print(f"  inserted row is {len(ROW.format(add=add))} chars, "
          f"{ROW.format(add=add).count('|') - 1} cells")

    if not args.write:
        print("  DRY RUN — nothing written")
        return 0
    # Re-read and refuse if the file moved while this ran.
    if read() != before:
        raise SystemExit("REFUSE: the register changed while this ran "
                         "(another session wrote it); re-run")
    io.open(REG, "w", encoding="utf-8", newline="").write("\n".join(after))
    print(f"  WRITTEN: {REG}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
