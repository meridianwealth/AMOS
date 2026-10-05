"""Apply the L01 fold to an open-items.md — ONE new Seq row, dated notes at the
END of three fault rows' Evidence cells, one Status cell OPEN -> CLOSED, and
an appended pointer in the Register-row cell. Asserts that nothing else moved.

    py -3.14 apply_fold.py <path-to-open-items.md> <addendum N>
"""
import sys
from pathlib import Path

path, N = Path(sys.argv[1]), sys.argv[2]
DATE = "2026-10-05"
text = path.read_text(encoding="utf-8")
lines = text.split("\n")

SEQ_HEADER = "| Seq | Order | id | Item | Owner | Status | Blocked on | Tier | Workstream | Milestone | Pinned by | Verified by | Source |"
CL_HEADER = "| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | Needs a ruling | Register row | Status |"
assert lines.count(SEQ_HEADER) == 1 and lines.count(CL_HEADER) == 1

item = ("The pilot sizes its window in flips and counts trades off net returns "
        "— one position-based trade unit (CL-37, CL-38)")
assert len(item) <= 120, len(item)
row = (
    f"| L01 |  | CR-PILOT-TRADE-UNIT | {item} | engineering | "
    f"OPEN — mechanism BUILT {DATE} (addendum {N}) in `adaptive_apex/research/pilot_test.py` "
    f"(`round_trips`, `trips_per_bar_from_positions`, `run_pilot(in_sample_positions=)`); the live "
    f"loop's wiring is the creation track's and is NOT done | "
    f"none — startable: `scripts/loop_background.py` three lines (trips/bar from positions; pass "
    f"`in_sample_positions`; drop the two `/ 2` at the trips/yr cap and the toll gate that corrected "
    f"the flips unit locally) once that in-flight file is committed; then `TURNOVER` and "
    f"`scripts/phase1_measurements.py` re-derived in completed trips, and the four other callers | "
    f"1 | creation-loop | M14 | "
    f"plants RED in `scripts/mc_pilot_trade_unit.py` (4 of 4 on {DATE}); the live loop passes "
    f"positions and sizes in completed trips, and the pool's kill-on-minimum share (80% of 29,168 "
    f"pilot resolutions on {DATE}) is re-measured by `scripts/measure_pilot_trade_unit.py` after; "
    f"the data gate's turnover estimate reads the same unit; the re-score of every scenario bearing "
    f"on the pilot recorded | "
    f"`tests/test_pilot_trade_unit.py` (12, two-way), `tests/test_pilot_test.py` (13 pins kept); "
    f"`scripts/mc_pilot_trade_unit.py` 6 invariants, 4 plants RED (`artifacts/mc_pilot_trade_unit.json`); "
    f"`scripts/measure_pilot_trade_unit.py` (`artifacts/measure_pilot_trade_unit.json`) | {N} |"
)

# --- the Seq row: after the last row of the Seq table ----------------------
h = lines.index(SEQ_HEADER)
i = h + 1
while i < len(lines) and lines[i].startswith("|"):
    i += 1
assert not any(l.startswith("| L") for l in lines[h:i]), "the L block is not unused"
lines.insert(i, row)

# --- the fault rows ---------------------------------------------------------
def cells_of(line):
    c = line.split("|")
    assert c[0] == "" and c[-1] == "" and len(c) == 12, (len(c), line[:60])
    return c

notes = {
    "CL-37": (f" *Dated note {DATE} — RE-VERIFIED (fold station 1; `scripts/measure_pilot_trade_unit.py`, "
              f"artifact `artifacts/measure_pilot_trade_unit.json`): LIVE. True round trips completed inside "
              f"the flips-sized window over 24 named-family cells: 11 to 23, never 30 (was 10 to 23 on 14 cells); "
              f"pool kills on the minimum 23,360 vs 5,808 continues (was 10,065 vs 5,098), median N/M 0.57 — "
              f"80% of pilot resolutions, not two-thirds. The Where cell's line numbers have moved "
              f"(`loop_background.py` ~1556–1567 today); the arithmetic is unchanged. Folded as L01 "
              f"`CR-PILOT-TRADE-UNIT` (addendum {N}); mechanism built in `pilot_test.py`, the loop's wiring named.*"),
    "CL-38": (f" *Dated note {DATE} — RE-VERIFIED (fold station 1; `scripts/measure_pilot_trade_unit.py`): LIVE. "
              f"Full-series counted/true: AMD/ts_momentum 1.98x (226 vs 114; was 2.00x), breakout 1.65x, stretch "
              f"1.39x, rsi 2.15x; EURUSD/ts_momentum 0.89x, BTC/ts_momentum 0.81x; range 0.73x–2.15x over the "
              f"named cells. A third slip found on the way: the counter reads runs STARTED (trips opened), not "
              f"completed, so an open last trip counts as done. Folded as L01 `CR-PILOT-TRADE-UNIT` (addendum {N}); "
              f"`pilot_test.round_trips` on the position sequence is the one definition, the runs counter the "
              f"declared fallback.*"),
    "CL-89": (f" *Dated note {DATE} — RE-VERIFIED (fold station 1, the CONTROL): CLOSED-BY addendum 550. The "
              f"closure evidence is a store row: `data/alerts/outbox.jsonl` carries kind digest, day 2026-10-03, "
              f"message_id 5 — the first delivered digest, the condition this row set for its own close; a second "
              f"(day 2026-10-04, message_id 30) follows it. The build is addenda 550, 564, 568, 569. Disposition "
              f"FOLDED_DONE in `CL_DISPOSITION` (addendum {N}); no register row is owed.*"),
}
reg_note = {
    "CL-37": f" → L01 `CR-PILOT-TRADE-UNIT` ({DATE})",
    "CL-38": f" → L01 `CR-PILOT-TRADE-UNIT` ({DATE})",
    "CL-89": f" → FOLDED_DONE: built, no row owed ({DATE})",
}
changed = 0
for k, line in enumerate(lines):
    for cid, note in notes.items():
        if line.startswith(f"| **{cid}** |"):
            c = cells_of(line)
            c[5] = c[5].rstrip() + note + " "
            c[9] = c[9].rstrip() + reg_note[cid] + " "
            if cid == "CL-89":
                assert c[10].strip() == "OPEN", c[10]
                c[10] = f" CLOSED {DATE} (addendum {N}) "
            lines[k] = "|".join(c)
            changed += 1
assert changed == 3, changed

out = "\n".join(lines)
# nothing else moved: every original line is present in order, plus one
orig = text.split("\n")
new = out.split("\n")
assert len(new) == len(orig) + 1
diff = [(a, b) for a, b in zip(orig, new[:i] + new[i + 1:]) if a != b]
assert len(diff) == 3 and all(a.startswith("| **CL-") for a, _ in diff), [a[:30] for a, _ in diff]
path.write_text(out, encoding="utf-8", newline="\n")
print(f"applied: 1 Seq row (L01) at line {i + 1}; 3 fault rows annotated; CL-89 CLOSED")
