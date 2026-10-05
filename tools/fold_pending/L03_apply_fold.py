"""Apply the L03 fold to open-items.md — ONE new Seq row and dated notes at the
END of two fault rows' Evidence cells.

Verified like CL-100 asks: the mtime is captured before the read and re-checked
before the write, and every prior line must survive verbatim and in order,
because the concurrent session appends to this same file.

    py -3.14 tools/fold_pending/L03_apply_fold.py <path-to-open-items.md> <addendum N>
"""
import sys
from pathlib import Path

path, N = Path(sys.argv[1]), sys.argv[2]
DATE = "2026-10-05"
mtime_before = path.stat().st_mtime_ns
text = path.read_text(encoding="utf-8")
lines = text.split("\n")

SEQ_HEADER = "| Seq | Order | id | Item | Owner | Status | Blocked on | Tier | Workstream | Milestone | Pinned by | Verified by | Source |"
CL_HEADER = "| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | Needs a ruling | Register row | Status |"
assert lines.count(SEQ_HEADER) == 1 and lines.count(CL_HEADER) == 1

item = ("One owner for §46.9's boundary: it was re-derived at 18 sites over 5 inputs "
        "(CL-95, CL-96)")
assert len(item) <= 120, len(item)
row = (
    f"| L03 |  | CR-BOUNDARY-OWNER | {item} | engineering | "
    f"BUILT {DATE} (addendum {N}) — `adaptive_apex/research/holdout.py` "
    f"`boundary_for_dated` and `reserve_dated`, beside `partition` and sharing its "
    f"fraction; **all 18 production sites across 9 files rewired**, and "
    f"`scripts/measure_boundary_sites.py` now reads 0 re-derivations | "
    f"nothing blocks it — the consolidation is DONE. **Three things are named and NOT "
    f"done because each MOVES a boundary and re-judges history, which a consolidation "
    f"may not do (R3):** (a) `scripts/loop_kk_queue.py:317` still splits RAW bars where "
    f"the other 17 split label-filtered returns, putting the same instrument's boundary "
    f"68 bars away — now in ONE visible place instead of 18; (b) §46.9 says *at least "
    f"25% of the SPAN* and the loops split by COUNT, which on real instruments delivers "
    f"ISUS 24.3% and MXNZAR 24.1% — short on BOTH readings of the span, so the breach "
    f"does not turn on which reading is meant, and it is REPORTED on every result "
    f"rather than silently corrected; (c) the screen's span, the pilot's positions and "
    f"the replay path still have no production caller — `reserve_dated` makes the "
    f"reservation half one line, and the loops must call it | "
    f"1 | creation-loop | M14 | "
    f"plants RED in `scripts/mc_boundary_owner.py` (4 of 4 on {DATE}); the production "
    f"re-derivation count stays at 0 as measured by `scripts/measure_boundary_sites.py`; "
    f"the raw-bar site and the span-versus-count reading are RULED or recorded as "
    f"declined; the three remaining stage contracts have a production caller; the "
    f"re-score of every scenario bearing on the boundary recorded | "
    f"`tests/test_boundary_owner.py` (15, two-way, incl. the no-op at nine lengths); "
    f"`scripts/mc_boundary_owner.py` 6 invariants, 4 plants RED "
    f"(`artifacts/mc_boundary_owner.json`); `scripts/measure_boundary_sites.py` "
    f"(`artifacts/measure_boundary_sites.json`); 84 real (instrument, family, input) "
    f"combinations show 0 difference from the replaced expression; "
    f"`research/R-CL95-96-boundary-owner.md` (three legs) | {N} |"
)

h = lines.index(SEQ_HEADER)
i = h + 1
while i < len(lines) and lines[i].startswith("|"):
    i += 1
assert not any(l.startswith("| L03 ") for l in lines[h:i]), "L03 already exists"
lines.insert(i, row)


def cells_of(line):
    c = line.split("|")
    assert c[0] == "" and c[-1] == "" and len(c) == 12, (len(c), line[:60])
    return c


notes = {
    "CL-95": (f" *Dated note {DATE} — RE-VERIFIED (fold station 1; `scripts/measure_boundary_sites.py`, "
              f"artifact `artifacts/measure_boundary_sites.json`, which parses the AST rather than "
              f"grepping the literal): RESTATED, and much wider. **Not three scripts and four sites — "
              f"NINE production files and EIGHTEEN sites**, over FIVE different inputs (`dated`, "
              f"`dated_net`, `dated_gross`, `bars`, `rets`) and TWO spellings of the fraction "
              f"(seventeen hardcode 0.75; `run_specifications.py:1432` alone reads "
              f"`1.0 - holdout_frac`). **And the clone is already INCONSISTENT:** "
              f"`loop_kk_queue.py:317` splits RAW bars where every other site splits the "
              f"label-filtered returns, and the two put the same instrument's boundary **68 bars "
              f"apart on every one of five instruments measured** — exactly 0.25 of the 272 bars "
              f"dropped before the split. `holdout.partition` has ONE caller and it is not a loop, "
              f"because its contract takes rows with `information_anchor`/`resolved_at` while every "
              f"loop holds `[(date, return)]`: the intent was built for a different caller, which "
              f"explains eighteen copies better than carelessness. A SECOND finding: §46.9 says *at "
              f"least 25% of the SPAN* and the count rule delivers ISUS 24.3% and MXNZAR 24.1%, "
              f"short on both readings. Folded as L03 `CR-BOUNDARY-OWNER` (addendum {N}); all 18 "
              f"sites rewired to one owner as a PROVABLE no-op (84 real combinations, 0 difference), "
              f"and the two verdict-moving questions left on the row.*"),
    "CL-96": (f" *Dated note {DATE} — RE-VERIFIED (fold station 1): LIVE and GROWN. The row names two "
              f"unpassed contracts; measured today it is **FOUR, with zero production callers each** "
              f"— `development_bars` (I45), `reservation=` (I46), `in_sample_positions` (L01) and "
              f"`replay_window(` (L02). Every fold adds one, which is the shape of the fault rather "
              f"than a count to keep re-measuring. Folded as L03 `CR-BOUNDARY-OWNER` (addendum {N}): "
              f"`holdout.reserve_dated` returns the boundary AND writes I46's reservation record in "
              f"ONE call, so the row's *\"two lines per caller\"* becomes one — the difference "
              f"between a wiring that lands and a wiring that is named and never done. The three "
              f"other contracts still have no production caller and stay on the row.*"),
}
reg_note = {k: f" → L03 `CR-BOUNDARY-OWNER` ({DATE})" for k in notes}

changed = 0
for k, line in enumerate(lines):
    for cid, note in notes.items():
        if line.startswith(f"| **{cid}** |"):
            c = cells_of(line)
            c[5] = c[5].rstrip() + note + " "
            c[9] = c[9].rstrip() + reg_note[cid] + " "
            lines[k] = "|".join(c)
            changed += 1
assert changed == 2, changed

out = "\n".join(lines)
if path.stat().st_mtime_ns != mtime_before:
    sys.exit("ABORTED: the file changed between read and write (the concurrent "
             "session is mid-append). Nothing was written.")
orig = text.split("\n")
new = out.split("\n")
assert len(new) == len(orig) + 1
j = 0
for original in orig:
    while new[j] != original and not new[j].startswith("| **CL-9"):
        j += 1
        assert j < len(new), f"a prior line was LOST: {original[:70]!r}"
    j += 1
path.write_text(out, encoding="utf-8", newline="\n")
print(f"applied: 1 Seq row (L03) at line {i + 1}; 2 fault rows annotated; "
      f"{len(orig)} prior lines verified")
