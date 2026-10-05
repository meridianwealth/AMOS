"""Apply the L06 fold to open-items.md — ONE new Seq row and a dated note at
the END of ONE fault row's Evidence cell (CL-61 is a one-row cluster).

Verified as CL-100 asks: the mtime is captured before the read and re-checked
before the write, the line-survival proof is EXACT, and a PREFLIGHT asks git
what the file already carries so the commit message cannot claim a clean file
it never checked — the gap ledger addendum 589's dated note recorded.

    py -3.14 tools/fold_pending/L06_apply_fold.py <path-to-open-items.md> <addendum N>
"""
import subprocess
import sys
from pathlib import Path

path, N = Path(sys.argv[1]), sys.argv[2]
DATE = "2026-10-05"


def _already_dirty(p: Path) -> None:
    """WHAT DOES THIS FILE ALREADY CARRY AGAINST ITS OWN HEAD?

    Added for L06 after L05's vault commit claimed "other sessions' uncommitted
    work ... left alone" on the strength of the LEDGER's superset proof, run on
    the wrong file. Requires git to ANSWER (exit 0, inside a work tree) or says
    UNKNOWN — its own first version read empty output as clean, which is the
    defect it exists to prevent wearing the fix's clothes (R4 clause b).
    """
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
        return
    out = _git("diff", "--numstat", "HEAD", "--", p.name)
    if out is None or out.returncode != 0:
        print(f"  !! git refused to diff {p.name}: UNKNOWN — not clean.")
        return
    line = (out.stdout or "").strip()
    if not line:
        print(f"  {p.name} is UNMODIFIED against HEAD (git answered): nothing "
              f"else travels.")
        return
    print(f"  {p.name} ALREADY DIFFERS FROM HEAD before this fold: {line}")
    print("  >> those lines are SOMEONE ELSE'S and will travel in your commit.")
    print("  >> name them in the commit message.")


print(f"pre-flight on {path}:")
_already_dirty(path)
mtime_before = path.stat().st_mtime_ns
text = path.read_text(encoding="utf-8")
lines = text.split("\n")

SEQ_HEADER = "| Seq | Order | id | Item | Owner | Status | Blocked on | Tier | Workstream | Milestone | Pinned by | Verified by | Source |"
CL_HEADER = "| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | Needs a ruling | Register row | Status |"
assert lines.count(SEQ_HEADER) == 1 and lines.count(CL_HEADER) == 1

Q = '"'

item = ("The series cache's CSV and sidecar are rewritten in place while two "
        "daemons read them (CL-61)")
assert len(item) <= 120, len(item)

status = (
    f"BUILT {DATE} (addendum {N}) — a per-pair re-entrant advisory lock "
    f"(`pair_lock` in `adaptive_apex/governance/locked_append.py`, the module "
    f"that already owns this platform's lock) taken by READERS AND WRITERS "
    f"inside the one door: `market_data`'s four read branches go through "
    f"`_read_cached` and its four write sites are now ONE `_publish` holding "
    f"the lock across the CSV and its sidecar together. `write_text` is kept "
    f"deliberately — **tmp + `os.replace`, which CL-61 itself prescribes, "
    f"fails 99%+ of writes on this platform** (a Windows reader's open handle "
    f"denies the delete a replace needs)")

blocked = (
    f"nothing blocks it — the door is closed. **THREE things are named and NOT "
    f"done.** (a) `adaptive_apex/data_vendors/storage.py`'s own "
    f"`_atomic_write_rows` does tmp + `os.replace` and carries the same "
    f"exposure; its callers are the canonical bar store, whether they are ever "
    f"concurrent is UNMEASURED, and it is neither fixed nor declared safe here. "
    f"(b) The 17 cache readers OUTSIDE the door — including "
    f"`adaptive_apex/prospecting/emission.py` and "
    f"`adaptive_apex/research/held_book.py` plus ten scripts — stay exposed; "
    f"routing them through it changes behaviour in modules this cluster did not "
    f"re-verify. (c) The sentinel's 30-CALENDAR-DAY staleness gate is what "
    f"bounds the silent window, and because it is calendar-based the bound is "
    f"30 bars on a daily series and **2,903 on a 15-minute one** — tightening "
    f"it re-judges which cells are admitted at all, so it is Hussain's")

pinned = (
    f"done when: no reader reached through the one door can observe a cache "
    f"CSV that disagrees with the sidecar beside it, or a short series, or an "
    f"unparseable one; the lock is per PAIR so two instruments never wait on "
    f"each other; and nesting cannot deadlock the door against itself")

verified = (
    f"`tests/test_cache_pair_write.py` (12, incl. re-entrancy, cross-thread "
    f"exclusion, the one-write-pair AST pin and a live writer/reader race over "
    f"the shipped `_publish`); `scripts/mc_cache_pair_write.py` 7 invariants, "
    f"4 plants RED over REAL processes "
    f"(`artifacts/mc_cache_pair_write.json`); `scripts/measure_cache_write.py` "
    f"(`artifacts/measure_cache_write.json`); "
    f"`research/R-CL61-cache-pair-write.md` (three legs; the A-grade source "
    f"argues the other way and is REFUTED for this platform by leg 3)")

row = (f"| L06 |  | CR-CACHE-PAIR-WRITE | {item} | engineering | {status} | "
       f"{blocked} | 2 | creation-loop | M14 | {pinned} | {verified} | {N} |")

h = lines.index(SEQ_HEADER)
i = h + 1
while i < len(lines) and lines[i].startswith("|"):
    i += 1
assert not any(l.startswith("| L06 ") for l in lines[h:i]), "L06 already exists"
lines.insert(i, row)


def cells_of(line):
    c = line.split("|")
    assert c[0] == "" and c[-1] == "" and len(c) == 12, (len(c), line[:60])
    return c


note_61 = (
    f" *Dated note {DATE} — RE-VERIFIED (fold station 1; "
    f"`scripts/measure_cache_write.py` and `scripts/mc_cache_pair_write.py`, "
    f"artifacts `artifacts/measure_cache_write.json` and "
    f"`artifacts/mc_cache_pair_write.json`): LIVE, CONFIRMED WITH FORCE, and "
    f"RESTATED THREE WAYS. **(1) The row's ABSENCE claim is false.** It says "
    f"{Q}No `os.replace`, no lock, anywhere in `data_vendors/`{Q}; there is "
    f"one — `storage.py:118` in `_atomic_write_rows`, whose module docstring "
    f"opens {Q}Every write: to a `.tmp` file first, `os.replace` (atomic on "
    f"POSIX and{Q} — so this was a BYPASS, not an absence, and the line "
    f"numbers it cites moved when L04 edited all four sites. **(2) THE REMEDY "
    f"THE ROW PRESCRIBES DOES NOT WORK HERE.** It names tmp + `os.replace`; "
    f"measured on this machine with real processes it fails **1,302 of 1,315 "
    f"writes** with a Windows sharing violation, because a reader's open handle "
    f"denies the delete a replace needs (Microsoft's `CreateFileW`: "
    f"{Q}CreateFile would fail and the GetLastError function would return "
    f"ERROR_SHARING_VIOLATION{Q}). POSIX `rename()` is atomic and the row would "
    f"be right there. Had the break test not been run FIRST, the obvious fix "
    f"would have shipped. **(3) The CONSEQUENCE is restated.** The row says the "
    f"lost tail is {Q}the reserved last-25% holdout{Q} and that {Q}the 504-bar "
    f"floor cannot see a truncated tail{Q}. The floor cannot — but the "
    f"sentinel's staleness gate (`STALE_MAX_AGE_DAYS = 30`, addendum 226), "
    f"which the row does not name, catches anything deeper, so the SILENT "
    f"window is **30 bars on BTC daily, 9 on ISUS, 2,903 on BTC 15-minute** — "
    f"0.2% to 0.9% of a series, and on intraday more history than the daily "
    f"floor requires a cell to have at all. A mid-line tear RAISES and is "
    f"recorded as a vendor refusal; a zero-byte read is recorded as "
    f"{Q}0 bars < 504{Q}. **The dominant harm is a write race MISATTRIBUTED to "
    f"the vendor**, not a wrong verdict. Tearing itself is not rare: "
    f"unprotected, **283 of 3,617 reads were clean**. Folded as L06 "
    f"`CR-CACHE-PAIR-WRITE` (addendum {N}).*")

notes = {"CL-61": note_61}
reg_note = {k: f" to L06 `CR-CACHE-PAIR-WRITE` ({DATE})" for k in notes}

changed = 0
for k, line in enumerate(lines):
    for cid, note in notes.items():
        if line.startswith(f"| **{cid}** |"):
            c = cells_of(line)
            c[5] = c[5].rstrip() + note + " "
            if c[9].strip() in ("", "—", "-"):
                c[9] = f" L06 `CR-CACHE-PAIR-WRITE` ({DATE}) "
            else:
                c[9] = c[9].rstrip() + reg_note[cid] + " "
            lines[k] = "|".join(c)
            changed += 1
assert changed == 1, changed

out = "\n".join(lines)
if path.stat().st_mtime_ns != mtime_before:
    sys.exit("ABORTED: the file changed between read and write (the concurrent "
             "session is mid-append). Nothing was written.")

orig, new = text.split("\n"), out.split("\n")
assert len(new) == len(orig) + 1, (len(orig), len(new))
assert new[i] == row, "the inserted row is not where it was put"
rest = new[:i] + new[i + 1:]
assert len(rest) == len(orig)
diffs = [(k, orig[k]) for k in range(len(orig)) if rest[k] != orig[k]]
assert len(diffs) == 1, [k for k, _ in diffs]
for k, old_line in diffs:
    cid = old_line.split("**")[1] if "**" in old_line else "?"
    assert cid in notes, f"line {k + 1} changed and is not the folded fault row"
    assert rest[k].startswith(f"| **{cid}** |")
    for cell_old, cell_new in zip(cells_of(old_line), cells_of(rest[k])):
        assert cell_new.startswith(cell_old.rstrip()) \
            or cell_old.strip() in ("", "—", "-"), \
            f"{cid}: a cell was rewritten, not appended to: {cell_old[:60]!r}"
path.write_text(out, encoding="utf-8", newline="\n")
print(f"applied: 1 Seq row (L06) at line {i + 1}; 1 fault row annotated "
      f"(CL-61); {len(orig)} prior lines verified line-for-line, 1 changed and "
      f"it is the folded fault row, every prior cell appended to rather than "
      f"rewritten")
