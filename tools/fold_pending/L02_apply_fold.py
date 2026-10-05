"""Apply the L02 fold to open-items.md — ONE new Seq row and dated notes at the
END of three fault rows' Evidence cells. Asserts nothing else moved.

    py -3.14 tools/fold_pending/L02_apply_fold.py <path-to-open-items.md> <addendum N>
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

item = ("No replay of the paper engine over history, and no proof one is unleaked or unsnooped "
        "(CL-57, CL-58, CL-59)")
assert len(item) <= 120, len(item)
row = (
    f"| L02 |  | CR-PIT-REPLAY | {item} | engineering | "
    f"OPEN — mechanism BUILT {DATE} (addendum {N}): `adaptive_apex/research/pit_replay.py` "
    f"(`replay_window` over the reserved window into REPLAY stores; `admissibility` / `first_look`; "
    f"`timing_skill`; `record_replay`'s one-look rule). **The CALLER is not wired** and the universe "
    f"half is open, so no replay has yet produced evidence | "
    f"none — startable. Two steps, both named: the tester loop calls `replay_window` on admission and "
    f"RESERVES the boundary at spawn (else every replay reads UNRESERVED — the store `I46` built holds "
    f"zero rows); and the departure path still reads one status on 1,205 of 1,205 nodes, so a replay "
    f"trades names whose survival it could not have known (`F04`/`F05` built the derivation). "
    f"**Ruling 2 of CL-59 is PROVISIONAL and Hussain's**: a WINDOW-CONTAMINATED replay is admitted as "
    f"pipeline-and-count evidence and excluded from sizing evidence by `evidence_sizing`'s existing "
    f"informative-forward rule — implemented as the default, nothing newly ruled | "
    f"1 | creation-loop | M14 | "
    f"plants RED in `scripts/mc_pit_replay.py` (5 of 5 on {DATE}); the tester loop replays on admission "
    f"with a reservation written at spawn, so a replay reads ADMISSIBLE rather than UNRESERVED; the "
    f"evidence count for a sized strategy comes from replays rather than from calendar-speed paper "
    f"(21.4 trades/strategy-year measured); the re-score of every scenario bearing on the replay path "
    f"recorded | "
    f"`tests/test_pit_replay.py` (12, two-way); `scripts/mc_pit_replay.py` 6 invariants, 5 plants RED "
    f"(`artifacts/mc_pit_replay.json`); `scripts/measure_pit_replay.py` "
    f"(`artifacts/measure_pit_replay.json`); `research/R-CL57-59-pit-replay.md` (three legs) | {N} |"
)

h = lines.index(SEQ_HEADER)
i = h + 1
while i < len(lines) and lines[i].startswith("|"):
    i += 1
assert not any(l.startswith("| L02 ") for l in lines[h:i]), "L02 already exists"
lines.insert(i, row)


def cells_of(line):
    c = line.split("|")
    assert c[0] == "" and c[-1] == "" and len(c) == 12, (len(c), line[:60])
    return c


notes = {
    "CL-57": (f" *Dated note {DATE} — RE-VERIFIED (fold station 1; `scripts/measure_pit_replay.py`, "
              f"artifact `artifacts/measure_pit_replay.json`): LIVE, and ONE READING RESTATED. Live: sign "
              f"agrees 14/14; 9 of 14 windows hold 30+ completed round trips and the five short ones are the "
              f"same five; all 14 span 3 FILTERED regimes; the level gap is wider than stated, up to 3.05x. "
              f"**RESTATED: the gap is NOT cost.** Paper reads HIGHER than the backtest on TEN of the "
              f"fourteen cells, and the gap decomposes into the return convention (the backtest streams LOG "
              f"returns, the engine compounds SIMPLE ones: -0.082 to +0.237, positive on 12 of 14) plus ONE "
              f"MORE BAR of delay (-0.569 to +0.399, the larger term). T-R1's pessimism is a claim about "
              f"FILLS and holds exactly there, checked trade by trade. Folded as L02 `CR-PIT-REPLAY` "
              f"(addendum {N}); the path is built and the caller is not wired.*"),
    "CL-58": (f" *Dated note {DATE} — RE-VERIFIED (fold station 1): LIVE. `signal_permutation` had ZERO "
              f"production callers (one test file) and the departure path reads `listed` on 1,205 of 1,205 "
              f"nodes across 35 snapshots, so the universe half is unchanged. Folded as L02 `CR-PIT-REPLAY` "
              f"(addendum {N}): the first of the two prescribed plants is built on the replay path — a "
              f"candidate whose basis is full-series is REFUSED, and the MC gate measures the harm the "
              f"refusal exists for (admitted, the leaked candidate out-scores the honest one on 8 of 15 "
              f"worlds); the second is `timing_skill`, which gives `signal_permutation` its first production "
              f"caller and reports p at KC4's ruled 0.05, cited not chosen. The leak plant on the REAL judge "
              f"(not the replay) stays open as CL-29's.*"),
    "CL-59": (f" *Dated note {DATE} — RE-VERIFIED (fold station 1): RESTATED. The record this row asked for "
              f"EXISTS since 2026-10-05 (`research/holdout_reservation.py`, I46, addendum 571) and holds "
              f"ZERO rows, so the fault has moved from 'no record' to 'nothing writes it'. Folded as L02 "
              f"`CR-PIT-REPLAY` (addendum {N}): the admissibility check is built — ADMISSIBLE where the "
              f"reservation's `reserved_on` precedes the family's first REGISTERED look at the instrument, "
              f"WINDOW-CONTAMINATED where it does not with that look named and dated, UNRESERVED where no "
              f"record exists; one look per window per strategy, a relook written as the counted look it is "
              f"(addendum 380). **Ruling 1 (reservation precedes choice) is RESOLVED-PROVISIONAL because it "
              f"is DERIVED from this row's own sentence plus the two records, introducing no number. Ruling "
              f"2 (the sixteen existing families) has its DEFAULT implemented and remains Hussain's**: a "
              f"contaminated replay is pipeline-and-count evidence and is excluded from sizing by "
              f"`evidence_sizing`'s existing informative-forward rule, so nothing new is ruled.*"),
}
reg_note = {k: f" → L02 `CR-PIT-REPLAY` ({DATE})" for k in notes}

changed = 0
for k, line in enumerate(lines):
    for cid, note in notes.items():
        if line.startswith(f"| **{cid}** |"):
            c = cells_of(line)
            c[5] = c[5].rstrip() + note + " "
            c[9] = c[9].rstrip() + reg_note[cid] + " "
            lines[k] = "|".join(c)
            changed += 1
assert changed == 3, changed

out = "\n".join(lines)
orig = text.split("\n")
new = out.split("\n")
assert len(new) == len(orig) + 1
diff = [(a, b) for a, b in zip(orig, new[:i] + new[i + 1:]) if a != b]
assert len(diff) == 3 and all(a.startswith("| **CL-") for a, _ in diff), [a[:30] for a, _ in diff]
path.write_text(out, encoding="utf-8", newline="\n")
print(f"applied: 1 Seq row (L02) at line {i + 1}; 3 fault rows annotated")
