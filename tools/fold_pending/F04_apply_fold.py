"""F04 SHAPE-MAP-COVERAGE: write row L57 and the five CL Status cells.

Proves every pre-existing line byte-identical and REFUSES rather than writes
on any mismatch (the fold protocol, rule 2). Row by row, never a blanket
replace.

    py -3.14 tools/fold_pending/F04_apply_fold.py <addendum N> [--write]
"""
from __future__ import annotations

import sys
from pathlib import Path

VAULT = Path.home() / "Documents" / "AMOS-vault" / "05-build" / "open-items.md"
N = int(sys.argv[1])
WRITE = "--write" in sys.argv

ITEM = ("10 of 16 families filed as another rule; 8 momentum variants a cell; 6 ruled families unhunted "
        "(CL-11/23/30/31/44)")
assert len(ITEM) <= 120, len(ITEM)

ROW = (f"| L57 | DONE | CR-SHAPE-MAP | {ITEM} | engineering | BUILT 2026-10-13 (addendum {N}). "
       "`shape-family-map-2`: `adaptive_apex/research/shape_family_map.py` `FAMILY_SHAPE` names every family's shape "
       "(the ten widened per the 2026-10-09 ruling), `bind_rule` files the RULE's family and `spawn(family=)` carries it "
       "into the KC4 pool; `THEMES` (533 R1, consumed) and `SHAPE_BIAS`. The closed set per theme "
       "(`adaptive_apex/research/theme_variants.py`, `config/theme_variants.yaml`): two per theme, a third only by a "
       "dated admission (CL-11's three); the least-correlated pair was pre-registered and REFUTED. CL-11's four and "
       "CL-23's VRP and low volatility run only where their mechanism and data apply "
       "(`adaptive_apex/research/family_scope.py`), the VIX read a day late, the library's earlier looks counted into "
       "the deflation; carry excluded with its reason (`adaptive_apex/research/known_knowns.py`). Gate "
       "`scripts/mc_f04_shape_map.py` | nothing blocks it. **Named and NOT done:** (a) four of the six new families "
       "wait on feeds with no producer, logged as CL-214 (F14); (b) R-F04-1..7 SELF-RESOLVED, provisional; (c) the "
       "cap's measured price - an edge in one variant is found about a quarter as often (0.15 vs 0.27) | 1 | creation | "
       "M14 | `tests/test_f04_shape_map.py` (27) | `scripts/mc_f04_shape_map.py` GREEN on fixed seeds 20261013 and 41, "
       f"5 of 5 plants RED | addendum {N} |")

STATUS = {
    "CL-11": ("the four families enter the hunt as admissions beyond the theme pair, each scoped to its mechanism "
              "(Bitcoin hash rate on Bitcoin; a Bitcoin leader for crypto followers; TRIN on US-listed equities; own "
              "volume), 1d only; the library's earlier looks counted (S147, S276, S114); a stale feed parks as "
              "AUX_FEED (CL-214)"),
    "CL-23": ("VRP runs as `vrp_timing` on SPUS / HLAL / ISUS (VIX^2/12 minus 21-day realised variance above its "
              "trailing median, read a day late, a 63-bar hold); low volatility as `low_vol_rank` over the 58 "
              "Sharia-PASS single companies; carry EXCLUDED with its reason in the inventory; the tier reads seven "
              "huntable, `known_knowns.huntable()`"),
    "CL-30": ("`shape-family-map-2`: the binding is keyed on the RULE (`bind_rule`), every hunted family's KC4 trial "
              "now files its own family; the 23 live passes re-bind to their own family and the four measured "
              "disagreements reproduce under version 1; older rows are not re-filed (F19 pins their version)"),
    "CL-31": ("recorded as the row asked, and now ENFORCED: a seventeenth `ma_cross` variant cannot run without a "
              "dated admission, because the theme cap counts it against momentum's pair"),
    "CL-44": ("the closed set per theme is BUILT: two variants per theme per instrument (momentum: ts_momentum + "
              "breakout; reversal: stretch_reversion + rsi_reversion), further variants only by a dated admission in "
              "`config/theme_variants.yaml`; 533 R3's grid clause is met by construction (no grid is searched) "
              "- R-F04-7"),
}

text = VAULT.read_text(encoding="utf-8")
lines = text.split("\n")
out, changed, seen = [], 0, set()
l56 = None
for i, ln in enumerate(lines):
    for cl, note in STATUS.items():
        if ln.startswith(f"| **{cl}** |"):
            if not ln.rstrip().endswith("| OPEN |"):
                sys.exit(f"REFUSED: {cl}'s Status cell is not OPEN: {ln[-80:]!r}")
            ln = (ln.rstrip()[: -len("OPEN |")]
                  + f"~~OPEN~~ FOLDED 2026-10-13 as `CR-SHAPE-MAP` (addendum {N}) - {note} |")
            changed += 1
            seen.add(cl)
    out.append(ln)
    if ln.startswith("| L56 |"):
        l56 = len(out)
    if ln.startswith("| L57 |"):
        sys.exit("REFUSED: an L57 row already exists")
if l56 is None:
    sys.exit("REFUSED: no L56 row to anchor after")
out.insert(l56, ROW)
if seen != set(STATUS):
    sys.exit(f"REFUSED: rows not found {sorted(set(STATUS) - seen)}")
# Proof: every pre-existing line is byte-identical, except the five edited.
old = lines
new = out[:l56] + out[l56 + 1:]
diff = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
assert len(old) == len(new), (len(old), len(new))
assert len(diff) == 5 and all(
    any(old[i].startswith(f"| **{c}** |") for c in STATUS) for i in diff), diff
print(f"PROVED: {len(old)} pre-existing lines, 5 Status cells changed, 1 row inserted after L56 (line {l56 + 1})")
if WRITE:
    VAULT.write_text("\n".join(out), encoding="utf-8")
    print("WRITTEN")
