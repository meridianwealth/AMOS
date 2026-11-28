"""F13 BREADTH-AND-THEME: write row L62 and the six CL Status cells.

Proves every pre-existing line byte-identical and REFUSES rather than writes
on any mismatch (the fold protocol, rule 2). Row by row, never a blanket
replace. Adapted from F04's apply script, which caught its own mistakes.

    py -3.14 tools/fold_pending/F13_apply_fold.py <addendum N> [--write]
"""
from __future__ import annotations

import sys
from pathlib import Path

VAULT = Path.home() / "Documents" / "AMOS-vault" / "05-build" / "open-items.md"
N = int(sys.argv[1])
WRITE = "--write" in sys.argv

ITEM = ("Breadth never measured at admission or recorded; phantom bets; no theme coverage map "
        "(CL-18/32/33/35/98/220)")
assert len(ITEM) <= 120, len(ITEM)

ROW = (f"| L62 | DONE | CR-BREADTH-AND-THEME | {ITEM} | engineering | BUILT 2026-10-13 (addendum {N}). "
       "`adaptive_apex/research/breadth_admission.py`: R2's two conjuncts (the median delta of the ruled effective rank "
       "over in-scope reference instruments at 3,300 bars; the screen leg as ruled, BHY reported), the admission "
       "register `config/family_admissions.yaml` (every hunted family dated, enforced at the edit by test), R5's "
       "never-fall on cluster representatives with a 0.10 floor, constant streams excluded (CL-220). "
       "`adaptive_apex/research/theme_coverage.py`: per-theme routes, data, Sharia line and long-leg share, read "
       "against today's permissions from their owners: LIVE / LIVE_PARKED / REACHABLE_NO_FAMILY / UNREACHABLE / "
       "OUT_OF_MANDATE. `tools/breadth.py` (coverage, check, admit, record); first record "
       "`artifacts/breadth/breadth_2026-10-13.json`; P6.2 now names `theme_variants.py`. Gate "
       "`scripts/mc_f13_breadth.py` | nothing blocks it. **LEFTOVERS:** R2's screen conjunct as worded - "
       "`RULING CL-246`; the accounting themes' vocabulary act - `RULING CL-247`; the futures owners disagree - "
       "`RULING CL-221`; the yearly record has no scheduler - `CL-248`; the screen leg reads UNMEASURED until the "
       "live screen carries a calibrated p - `ROW L09`; R-F13-2..7 - `LIMIT - self-resolved readings, provisional "
       "until Hussain confirms`; P6.2 unexercised - `LIMIT - by design, the lens prints it nightly as its planter "
       "backlog`; F04's families unmeasured on the reference series - `LIMIT - by design, scope-bound, named in "
       "each record` | 1 | creation | M14 | "
       "`tests/test_f13_breadth_and_theme.py` (35) | `scripts/mc_f13_breadth.py` GREEN (seeds 20261013 twice, 43; four plants RED) | "
       f"addendum {N} |")

STATUS = {
    "CL-18": ("the breadth figure is now RECORDED as R5 rules: `tools/breadth.py record`, the ruled effective rank "
              "per reference series with its block-bootstrap sd, the representative rank and never-fall paired on one "
              "window (`artifacts/breadth/breadth_2026-10-13.json`, 3.6-4.1 for the hunted price book); the cap's act "
              "is recorded as R3's price (R-F13-7); phantom constant streams excluded (CL-220)"),
    "CL-32": ("the vocabulary was ruled (533 R1) and consumed by F04; what was missing - which return sources the "
              "estate captures - is `adaptive_apex/research/theme_coverage.py`: momentum, reversal, seasonality, low "
              "risk and regime-fragility LIVE, liquidity LIVE_PARKED (CL-214), skewness REACHABLE_NO_FAMILY"),
    "CL-33": ("reachability is DERIVED: per-theme routes (instruments, data, cross-section, side, leverage, a Sharia "
              "line no permission unlocks) read against the signed classes AND the gate's type list, the "
              "constitutional floor and the data the cache holds; a futures permission lights commodity basis carry "
              "as a vocabulary act owed, never live; rates carry closed under every permission"),
    "CL-35": ("admission is MEASURED: `breadth_admission.assess` (median delta >= 0.5 at 3,300 bars AND the ruled "
              "screen leg), and every hunted family carries a dated basis in `config/family_admissions.yaml`, "
              "refused at the edit by `tests/test_f13_breadth_and_theme.py`; the screen leg's measured weakness is "
              "carried on every verdict"),
    "CL-98": ("the bound IS enforced - F04's `theme_variants.py`, called by the loop at every cell - and the "
              "protocol lens now names it: P6.2 reads UNEXERCISED (reached), no longer ABSENT"),
    "CL-220": ("constant streams are excluded and named in every breadth figure (`breadth_admission.prepare`) and in "
               "F24's CL-18 re-measure; `_pearson`'s convention is kept for `sim_calibration`, where it is right"),
}

text = VAULT.read_text(encoding="utf-8")
lines = text.split("\n")
out, changed, seen = [], 0, set()
l61 = None
for i, ln in enumerate(lines):
    for cl, note in STATUS.items():
        if ln.startswith(f"| **{cl}** |"):
            if not ln.rstrip().endswith("| OPEN |"):
                sys.exit(f"REFUSED: {cl}'s Status cell is not OPEN: {ln[-80:]!r}")
            ln = (ln.rstrip()[: -len("OPEN |")]
                  + f"~~OPEN~~ FOLDED 2026-10-13 as `CR-BREADTH-AND-THEME` (addendum {N}) - {note} |")
            changed += 1
            seen.add(cl)
    out.append(ln)
    if ln.startswith("| L61 |"):
        l61 = len(out)
    if ln.startswith("| L62 |"):
        sys.exit("REFUSED: an L62 row already exists")
if l61 is None:
    sys.exit("REFUSED: no L61 row to anchor after")
out.insert(l61, ROW)
if seen != set(STATUS):
    sys.exit(f"REFUSED: rows not found {sorted(set(STATUS) - seen)}")
# Proof: every pre-existing line is byte-identical, except the five edited.
old = lines
new = out[:l61] + out[l61 + 1:]
diff = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
assert len(old) == len(new), (len(old), len(new))
assert len(diff) == len(STATUS) and all(
    any(old[i].startswith(f"| **{c}** |") for c in STATUS) for i in diff), diff
print(f"PROVED: {len(old)} pre-existing lines, 6 Status cells changed, 1 row inserted after L61 (line {l61 + 1})")
if WRITE:
    # bytes, never write_text: on Windows it rewrites every line ending to CRLF
    # (it did, 2026-10-13; corrected the same hour - addendum 703's dated note)
    VAULT.write_bytes("\n".join(out).encode("utf-8"))
    print("WRITTEN")
