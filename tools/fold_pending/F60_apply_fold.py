"""F60 fold: write register row L46 and CL-171's Status cell, ROW BY ROW.

Proves every other line of open-items.md byte-identical and REFUSES rather
than writes on any mismatch (the protocol's rule 2).
"""
from pathlib import Path

VAULT = Path.home() / "Documents" / "AMOS-vault" / "05-build" / "open-items.md"

L46 = ("| L46 | DONE | CR-REGIME-WINDOW | The live regime labeller's threshold read an "
       "unbounded past, so its volatile share drifted toward none (CL-171) | engineering | "
       "BUILT 2026-10-09 (addendum 679). `adaptive_apex/runtime/regime_estimator.py` "
       "`filtered_labels` takes its calm/volatile threshold from the last "
       "`THRESHOLD_DEPTH_BARS` = 1,008 bars, R-EST-5's window depth applied to the live path "
       "(floor 250 refused below; `depth=None` reproduces the retired FILTERED-1); "
       "`LABELLER_VERSION` travels with F59's rows, `_score` re-derives under the labeller a "
       "row was made with, and the regime loop's rows name it. Chosen by a minimax rule fixed "
       "before a 200-seed simulation; on each series' last third the corrected occasion fell "
       "9 to 1 of 10 and 18 to 6 of 40, forward-vol separation rose; all 23 sole two-regime "
       "pilot kills replayed span two or more states under the bound | nothing blocks it. "
       "**Named and NOT done:** (a) records before 2026-10-09 were made under FILTERED-1 and "
       "backtest rows are attributable by `code_hash` only, not a field; (b) the stationary "
       "cost (0.031 accuracy against the unbounded window) is the price, carried; (c) the "
       "occasion test's size under long memory is CL-203 (cluster F65), logged not fixed; "
       "(d) `smoothed_labels`, the scoring target, still takes the whole-series quantile, so "
       "filtered-vs-smoothed agreement will read lower under drift by the target's own "
       "semantics - changing the target is the check, never this build's | 2 | "
       "cost-and-paper | M14 | `tests/test_f60_regime_window.py` | "
       "`scripts/mc_f60_regime_window.py` GREEN: 18 of 18 plants RED on their own clause over "
       "seeds 7, 11 and a fresh seed, twin GREEN, two runs byte-identical | addendum 679 |")

OLD_STATUS = "| eng | no | — | OPEN |"
NEW_STATUS = ("| eng | no | — | ~~OPEN~~ FOLDED 2026-10-09 as `CR-REGIME-WINDOW` (addendum "
              "679) - the threshold sample is bounded at 1,008 bars per R-EST-5 (a ratified "
              "ruling, so none was owed); the row's figures HELD, reproduced byte-exact; the "
              "labeller's version travels with every record that re-derives it. The occasion "
              "test's size under long memory is CL-203 |")

lines = VAULT.read_text(encoding="utf-8").split("\n")
before = list(lines)
assert not any("CR-REGIME-WINDOW" in l for l in lines), "already written"
i45 = [i for i, l in enumerate(lines) if l.startswith("| L45 | ")]
assert len(i45) == 1, i45
assert lines[i45[0] + 1].startswith("| ") is False or not lines[i45[0] + 1].startswith("| L46"), "L46 exists"
i171 = [i for i, l in enumerate(lines) if l.startswith("| **CL-171** |")]
assert len(i171) == 1 and lines[i171[0]].endswith(OLD_STATUS), "CL-171 row changed under us"
cells_before = lines[i171[0]].count(" | ")

lines[i171[0]] = lines[i171[0]][: -len(OLD_STATUS)] + NEW_STATUS
assert lines[i171[0]].count(" | ") == cells_before, "cell count moved"
lines.insert(i45[0] + 1, L46)

# PROOF: every pre-existing line is byte-identical except the one cell.
after = lines
assert len(after) == len(before) + 1
k = 0
for j, l in enumerate(after):
    if j == i45[0] + 1:
        continue
    if k == i171[0]:
        assert l != before[k]
    else:
        assert l == before[k], (j, k)
    k += 1
item = L46.split(" | ")[3]
assert len(item) <= 120, len(item)
assert VAULT.read_text(encoding="utf-8").split("\n") == before, "file moved during the apply"
VAULT.write_text("\n".join(after), encoding="utf-8")
print("written: L46 after L45; CL-171 Status. Item", len(item), "chars;", len(before), "->", len(after), "lines")
