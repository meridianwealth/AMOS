"""Apply the L05 fold to open-items.md — ONE new Seq row and dated notes at the
END of two fault rows' Evidence cells.

Verified as CL-100 asks, and more strictly than L04's: the mtime is captured
before the read and re-checked before the write, and the line-survival proof is
EXACT rather than a skip-forward scan — the new content must be the old content
with exactly one line inserted and exactly two lines changed, each of which
starts with the CL id it is supposed to be. L04's version advanced a cursor
until it found a match, which cannot tell a lost line from a reordered one.

    py -3.14 tools/fold_pending/L05_apply_fold.py <path-to-open-items.md> <addendum N>
"""
import subprocess
import sys
from pathlib import Path

path, N = Path(sys.argv[1]), sys.argv[2]
DATE = "2026-10-05"


def _already_dirty(p: Path) -> None:
    """WHAT DOES THIS FILE ALREADY CARRY AGAINST ITS OWN HEAD?

    ADDED 2026-10-05, after this script's own fold got it wrong (ledger
    addendum 589's dated note). The survival proof below shows the edit is
    ADDITIVE against the file AS FOUND, which says nothing about what the file
    already carried from another session — and the vault commit's message
    asserted "other sessions' uncommitted work ... left alone" on the strength
    of the ledger's superset proof, which was run on the wrong file.

    So: print it, before anything is written. The committer then cannot claim
    a clean file without having read this.
    """
    # THE FIRST VERSION OF THIS CHECK REPORTED A FALSE CLEAN, and it was caught
    # by running it on a scratch copy minutes after it was written: outside a
    # work tree `git diff` fails, stdout is empty, and empty-stdout was being
    # read as "unmodified". **SILENCE IS NOT AN EXPLANATION** (R4 clause (b)) —
    # a check that cannot tell "nothing changed" from "nobody answered" is the
    # defect it was built to prevent, wearing the fix's clothes. So git must
    # ANSWER: exit 0, from inside a work tree, or this says UNKNOWN.
    def _git(*args):
        try:
            return subprocess.run(["git", *args], cwd=str(p.parent),
                                  capture_output=True, text=True,
                                  encoding="utf-8", errors="replace",
                                  timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:   # pragma: no cover
            print(f"  !! could not run git: {exc}")
            return None

    probe = _git("rev-parse", "--is-inside-work-tree")
    if probe is None or probe.returncode != 0 \
            or (probe.stdout or "").strip() != "true":
        print(f"  !! {p.name} is NOT inside a git work tree, so what it already "
              f"carries is UNKNOWN — not clean.")
        print("  !! do NOT claim a clean file in the commit message.")
        return
    out = _git("diff", "--numstat", "HEAD", "--", p.name)
    if out is None or out.returncode != 0:
        print(f"  !! git refused to diff {p.name} "
              f"({(out.stderr or '').strip()[:120] if out else 'no result'}): "
              f"what it already carries is UNKNOWN — not clean.")
        print("  !! do NOT claim a clean file in the commit message.")
        return
    line = (out.stdout or "").strip()
    if not line:
        print(f"  {p.name} is UNMODIFIED against HEAD (git answered): nothing "
              f"else travels.")
        return
    print(f"  {p.name} ALREADY DIFFERS FROM HEAD before this fold: {line}")
    print("  >> those lines are SOMEONE ELSE'S and will travel in your commit.")
    print("  >> name them in the commit message. `git diff HEAD -- "
          f"{p.name} | grep -E '^[+-]\\| '` says which rows.")


print(f"pre-flight on {path}:")
_already_dirty(path)
mtime_before = path.stat().st_mtime_ns
text = path.read_text(encoding="utf-8")
lines = text.split("\n")

SEQ_HEADER = "| Seq | Order | id | Item | Owner | Status | Blocked on | Tier | Workstream | Milestone | Pinned by | Verified by | Source |"
CL_HEADER = "| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | Needs a ruling | Register row | Status |"
assert lines.count(SEQ_HEADER) == 1 and lines.count(CL_HEADER) == 1

item = ("A door record never said which comparison produced its verdict "
        "(CL-36, CL-79)")
assert len(item) <= 120, len(item)

status = (
    f"BUILT {DATE} (addendum {N}) — a `Door` carries the COMPARISON applied, "
    f"the ARM of its owner's rule that ran and the SCALE its pair is measured "
    f"in; `kill_criteria.kc1_comparison` / `kc2_comparison` / "
    f"`kc3_comparison` are the one definition of §6's arms, serving the "
    f"verdict and the record from the same expression; `door_records` COMPUTES "
    f"`replays` rather than labelling it; the reason is never blank and "
    f"\"not evaluated\" is reserved for CANNOT_EVALUATE; "
    f"`l_emitter.door_replay` reads the declared comparison instead of its own "
    f"table and WITHHOLDS the ±1 step on a foreign scale; the creation loop is "
    f"WIRED (unlike L01 and L02)")

blocked = (
    f"nothing blocks it — the declaration, the publisher and the wiring are "
    f"done. **TWO things are named and NOT done.** (a) A ±1-step basis for the "
    f"DIFFERENCE-scale arms: 354 KC1 and 342 KC2 records are judged on a "
    f"difference of return-per-maxDD and the published step is *\"0.05 of the "
    f"risk ratio\"*, which has no meaning there — choosing one is a NEW NUMBER "
    f"in a path that reports sensitivity, so it is Hussain's, and until it is "
    f"ruled those rows read ABSENT with the reason rather than a figure on the "
    f"wrong scale. (b) The 2,192 records already on disk are NOT rewritten: "
    f"they stay legacy, are counted and reported as legacy, and are read under "
    f"the door's own table — rewriting an append-only store is not a repair")

pinned = (
    f"done when: every persisted door record names the comparison that "
    f"produced its state, the arm that ran and the scale of its pair; a record "
    f"with a pair and a comparison REPLAYS, and one that cannot says so by "
    f"computation; no reason contradicts its own state; and no consumer takes "
    f"a step measured on one scale on a record declared on another")

verified = (
    f"`tests/test_door_record_self_stating.py` (23, incl. the six-branch no-op "
    f"against HEAD's own expressions and the wiring pinned on the loop's "
    f"source); `scripts/mc_door_record.py` 9 invariants, 8 plants RED, three "
    f"invariants found FALSE on known-good worlds first "
    f"(`artifacts/mc_door_record.json`, 400 worlds, stable on a fresh seed); "
    f"`scripts/measure_door_record.py` "
    f"(`artifacts/measure_door_record.json`); "
    f"`research/R-CL36-79-door-record.md` (three legs, one contrary A source "
    f"that REVERSED the design); one pre-existing pin updated, not silently, "
    f"in `tests/test_l_emitter_door_rows.py`")

row = (f"| L05 |  | CR-DOOR-SELF-STATING | {item} | engineering | {status} | "
       f"{blocked} | 2 | creation-loop | M14 | {pinned} | {verified} | {N} |")

h = lines.index(SEQ_HEADER)
i = h + 1
while i < len(lines) and lines[i].startswith("|"):
    i += 1
assert not any(l.startswith("| L05 ") for l in lines[h:i]), "L05 already exists"
lines.insert(i, row)


def cells_of(line):
    c = line.split("|")
    assert c[0] == "" and c[-1] == "" and len(c) == 12, (len(c), line[:60])
    return c


notes = {
    "CL-36": (
        f" *Dated note {DATE} — RE-VERIFIED (fold station 1; "
        f"`scripts/measure_door_record.py`, artifact "
        f"`artifacts/measure_door_record.json`): LIVE and RESTATED UPWARD. "
        f"Not 887 / 817 / 1,153 and *\"2,857 records whose reason contradicts "
        f"their state\"* but **1,334 KC1, 1,233 KC2, 1,731 KC3 = 4,298**, over "
        f"the 2,192 rows carrying the C8b `g1_door_values` block (2,185 in "
        f"`bg_failures.jsonl`, 7 in `bg_passes.jsonl`). The store grew; the "
        f"writer did not change. **The blank-reason half now has a number "
        f"too: 8,127 PASSED records carry no reason at all**, which is why the "
        f"one prose field a consumer could have read the comparison out of was "
        f"empty exactly where the door had something to say. **The row's "
        f"2026-10-02 correction is NOT contradicted — it is a different "
        f"scope**: its *\"FAILED 3,773, PASSED 1,373, CANNOT_EVALUATE 28 of "
        f"5,174\"* counts the verdict-word `g1_doors` block over the whole "
        f"store, and this table counts the block that carries a pair. **And "
        f"the grading this row inherits is scope-limited, not stale:** "
        f"addendum 126 (2026-08-26) called the fallback text *\"cosmetic; the "
        f"ratios above are the evaluations\"*, which was true of a calibration "
        f"report in prose — C8b made the record machine-read on 2026-09-19 "
        f"(addendum 328) and I17 gave it a consumer on 2026-10-02 (addendum "
        f"503). The dependency landed after the grading. Folded as L05 "
        f"`CR-DOOR-SELF-STATING` (addendum {N}): the reason is never blank, "
        f"\"not evaluated\" is reserved for CANNOT_EVALUATE, and the fallback "
        f"was found still reachable for an UNDECLARED caller by this build's "
        f"own test rather than by reading it.*"),
    "CL-79": (
        f" *Dated note {DATE} — RE-VERIFIED (fold station 1; same artifact): "
        f"LIVE and RESTATED. **The central figure exists four times and reads "
        f"four ways:** this row says *\"about 316 KC1 and 305 KC2\"*, the "
        f"`I17` row's Source cell says 323 and 312, "
        f"`adaptive_apex/health/door_records.py`'s docstring says 321 and 310, "
        f"and today it is **354 and 342** of 2,192 (16.2% and 15.6%) under the "
        f"comparison the PUBLISHER applies. Four records of one quantity, none "
        f"naming the comparison it was counted under — the fault reproducing "
        f"itself inside the accounts of the fault. **THE MECHANISM IS "
        f"CONFIRMED and the VERDICTS ARE RIGHT:** all 354 KC1 disagreements "
        f"carry `kc1_benchmark_met = null` and all 1,838 that replay carry a "
        f"boolean, independently reproducing addendum 238's branch proof. "
        f"**TWO things the row does not name.** (1) The naive branch marker is "
        f"WRONG on 14 of 354: two negative legs give a POSITIVE ratio, so "
        f"`S-BG-18891` reads PASSED at 0.9517 against 1.0 — and borrowing "
        f"KC1's field to read KC2's arm is wrong on 12 rows that AGREE with it "
        f"null, so KC2's arm is not recoverable from the record at all. (2) A "
        f"LIVE CONSUMER PUBLISHES A FIGURE FROM THE WRONG PAIR: "
        f"`l_emitter.door_replay` takes a step of *\"0.05 of the risk ratio\"* "
        f"on those 696 records, whose verdict was a difference. **THE ROUTE "
        f"WAS ALREADY RULED** — addendum 238, same day as the branch proof: "
        f"*\"if it recurs, the fix is a branch note on the EMITTER's row "
        f"(creation loop, its own act), never on the gate\"*, and it has "
        f"recurred twice (addenda 328, 503). No ruling was raised. Folded as "
        f"L05 `CR-DOOR-SELF-STATING` (addendum {N}); `kill_criteria`'s "
        f"decision is byte-identical, proven on six branches in test and 400 "
        f"planted worlds.*"),
}
reg_note = {k: f" → L05 `CR-DOOR-SELF-STATING` ({DATE})" for k in notes}

changed, touched = 0, {}
for k, line in enumerate(lines):
    for cid, note in notes.items():
        if line.startswith(f"| **{cid}** |"):
            c = cells_of(line)
            c[5] = c[5].rstrip() + note + " "
            c[9] = (c[9].rstrip() + reg_note[cid] + " ") if c[9].strip() not in ("", "—") \
                else f" L05 `CR-DOOR-SELF-STATING` ({DATE}) "
            lines[k] = "|".join(c)
            touched[k] = cid
            changed += 1
assert changed == 2, changed

out = "\n".join(lines)
if path.stat().st_mtime_ns != mtime_before:
    sys.exit("ABORTED: the file changed between read and write (the concurrent "
             "session is mid-append). Nothing was written.")

# EXACT survival proof: old + one inserted line, two lines changed, nothing else.
orig, new = text.split("\n"), out.split("\n")
assert len(new) == len(orig) + 1, (len(orig), len(new))
assert new[i] == row, "the inserted row is not where it was put"
rest = new[:i] + new[i + 1:]
assert len(rest) == len(orig)
diffs = [(k, orig[k]) for k in range(len(orig)) if rest[k] != orig[k]]
assert len(diffs) == 2, [k for k, _ in diffs]
for k, old_line in diffs:
    cid = old_line.split("**")[1] if "**" in old_line else "?"
    assert cid in notes, f"line {k + 1} changed and is not a folded fault row: {old_line[:70]!r}"
    assert rest[k].startswith(f"| **{cid}** |")
    # the old text survives verbatim inside the new line: an APPEND, not a rewrite
    for cell_old, cell_new in zip(cells_of(old_line), cells_of(rest[k])):
        assert cell_new.startswith(cell_old.rstrip()) or cell_old.strip() in ("", "—"), \
            f"{cid}: a cell was rewritten, not appended to: {cell_old[:60]!r}"
path.write_text(out, encoding="utf-8", newline="\n")
print(f"applied: 1 Seq row (L05) at line {i + 1}; 2 fault rows annotated "
      f"({', '.join(notes)}); {len(orig)} prior lines verified line-for-line, "
      f"2 changed and both are folded fault rows, every prior cell appended to "
      f"rather than rewritten")
