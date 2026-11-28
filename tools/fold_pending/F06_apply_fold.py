"""F06 fold: write register row L47 and the Status cells of CL-55, CL-78 and
CL-200, ROW BY ROW.

Proves every other line of open-items.md byte-identical and REFUSES rather
than writes on any mismatch (the protocol's rule 2). The addendum number is an
argument so it is the one taken inside the ledger lock.

    py -3.14 tools/fold_pending/F06_apply_fold.py <addendum N>
"""
import sys
from pathlib import Path

VAULT = Path.home() / "Documents" / "AMOS-vault" / "05-build" / "open-items.md"
N = int(sys.argv[1])

ITEM = ("Two trial-registry slots were declared and never filled; the judge never logged "
        "its clustering method (CL-55, 78, 200)")
L47 = (f"| L47 | DONE | CR-TRIAL-SLOTS | {ITEM} | engineering | "
       f"BUILT 2026-10-09 (addendum {N}). `adaptive_apex/research/trial_registry.py`: a "
       "trial's `regime_label` is the FILTERED COMPOSITION of the window its statistic reads, "
       "naming its labeller (`FILTERED-2 640 bars: ...`), joined by `join_regime_label`, which "
       "refuses a hindsight mark, an unlabelled bar and an empty window; `register` refuses a "
       "non-canonical label and ANY cluster id; `resolve(cluster_id=)` writes the MEASURED, "
       "batch-scoped ONC id (`ONC:BG-<sid>:k/K`). Writers: screen, spawn, respawn and pilot "
       "label their windows; `judge_survivor` labels each variant's development window and the "
       "batch's held-out window, resolves each variant with its cluster after the partition, "
       "and writes `clustering_method` (what RAN, `NOMINAL` on a fallback) and the candidate's "
       "`cluster_id` on the judged row. Chosen on data: 20 of 20 judged development windows "
       "span all three regimes, and an as-of label holds family-wise error at 0.19-0.25 against "
       "0.04-0.07 for the composition (nominal 0.05); one family is not one cluster (2 on 4,013, "
       "3-8 on 1,450 of 5,463 judged cells) | nothing blocks it. **Named and NOT done:** (a) the "
       "cluster scope is one cell's grid - pool-wide effective N is CL-07's; (b) ONC cannot read "
       "one cluster (k from 2), E-graded; (c) dormant writers still write blank labels; (d) "
       "R-F06-1 and R-F06-2 are SELF-RESOLVED, PROVISIONAL until Hussain confirms | 2 | "
       "creation-loop | M14 | `tests/test_f06_trial_slots.py` (31), "
       "`tests/test_trial_registry.py` (25) | `scripts/mc_f06_trial_slots.py` GREEN: 21 checks, "
       "10 plant checks over seeds 7, 11 and a fresh seed; the REAL loop vs HEAD identical on "
       "22 ledgers but the intended fields; decisions byte-identical on two runs; "
       f"`research/R-F06-trial-registry-slots.md` | addendum {N} |")

STATUS = {
    "**CL-55**": ("| eng | no | — | OPEN |",
                  f"| eng | no | — | ~~OPEN~~ FOLDED 2026-10-09 as `CR-TRIAL-SLOTS` (addendum "
                  f"{N}) - the label joins every live trial as the FILTERED composition of the "
                  "window it read, naming its labeller; the row's 69,174 trials re-measured UP "
                  "to 84,128, all blank, substance held |"),
    "**CL-78**": ("| eng | no | I18 HC-BLANK-FIELD | OPEN |",
                  f"| eng | no | I18 HC-BLANK-FIELD | ~~OPEN~~ FOLDED 2026-10-09 as "
                  f"`CR-TRIAL-SLOTS` (addendum {N}) - the MEASURED, batch-scoped ONC cluster "
                  "is written at resolution on every judged variant and batch; no a-priori id "
                  "at registration (R-F06-2, provisional); 0 of 168,075 rows filled before, "
                  "substance held |"),
    "**CL-200**": ("| eng | no — R-CL-18 already rules the choice logged | — | OPEN |",
                   "| eng | no — R-CL-18 already rules the choice logged | — | ~~OPEN~~ FOLDED "
                   f"2026-10-09 as `CR-TRIAL-SLOTS` (addendum {N}) - the judged row carries "
                   "`clustering_method`, the method that RAN (`NOMINAL` on a fallback) |"),
}

lines = VAULT.read_text(encoding="utf-8").split("\n")
before = list(lines)
assert not any("CR-TRIAL-SLOTS" in l for l in lines), "already written"
assert not any(l.startswith("| L47 | ") for l in lines), "L47 taken: renumber, never overwrite"
i46 = [i for i, l in enumerate(lines) if l.startswith("| L46 | ")]
assert len(i46) == 1, i46
assert len(ITEM) <= 120, len(ITEM)

changed = {}
for rid, (old, new) in STATUS.items():
    idx = [i for i, l in enumerate(lines) if l.startswith(f"| {rid} |")]
    assert len(idx) == 1 and lines[idx[0]].endswith(old), f"{rid} row changed under us"
    cells = lines[idx[0]].count(" | ")
    lines[idx[0]] = lines[idx[0]][: -len(old)] + new
    assert lines[idx[0]].count(" | ") == cells, f"{rid} cell count moved"
    changed[idx[0]] = rid
lines.insert(i46[0] + 1, L47)

# PROOF: every pre-existing line byte-identical except the three Status cells.
assert len(lines) == len(before) + 1
k = 0
for j, l in enumerate(lines):
    if j == i46[0] + 1:
        continue
    if k in changed:
        assert l != before[k] and l.split(" | ")[0] == before[k].split(" | ")[0]
    else:
        assert l == before[k], (j, k)
    k += 1
assert VAULT.read_text(encoding="utf-8").split("\n") == before, "file moved during the apply"
VAULT.write_text("\n".join(lines), encoding="utf-8")
print(f"written: L47 after L46; Status of {sorted(changed.values())}. Item {len(ITEM)} chars; "
      f"{len(before)} -> {len(lines)} lines")
