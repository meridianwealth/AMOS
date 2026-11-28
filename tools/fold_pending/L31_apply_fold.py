"""Apply the L31 fold to open-items.md — ONE new Seq row and dated notes at the
END of CL-142's Evidence and Register-row cells. Asserts nothing else moved.

Cluster `F43-TRUSTED-PREFIX-UNENFORCED` (CL-142). Research note:
`research/R-CL142-trusted-prefix-at-the-sweep.md`.

    py -3.14 tools/fold_pending/L31_apply_fold.py <path-to-open-items.md> <addendum N>

Carried from L29 unchanged: the git pre-flight says, before anything is
written, whose lines are ALREADY in the file and will travel in the commit;
the proof drops the inserted Seq row and requires every remaining line
byte-identical except the fault rows this script annotates, and REFUSES
rather than writes on any mismatch.

ONE THING IS NEW AND IT IS WHY THIS SCRIPT IS NOT L29's WITH THE STRINGS
SWAPPED. `CL-146` was logged through the door earlier in this same session
because a markdown table formatter re-rendered this entire file at 14:11:03,
destroying its shape while moving no content. So this script also PROVES THE
FILE IS STILL IN ITS LINE-PER-ROW SHAPE before it writes: every fault row
must be one physical line, and the two headers must each appear exactly once.
A re-render makes a row span many lines, and the L29-shaped proof would then
compare the wrong lines and could pass while writing nonsense.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
# The SHIPPED escape-aware splitter, so this script validates its own new row
# exactly as the estate will read it (CL-107's lesson: a naive `split("|")`
# counts a correct row wrong).
from adaptive_apex.governance.id_registry import _cells as _shipped_cells

path, N = Path(sys.argv[1]), sys.argv[2]
DATE = "2026-10-08"


def _already_dirty(p: Path) -> None:
    def _git(*args):
        try:
            return subprocess.run(["git", *args], cwd=str(p.parent),
                                  capture_output=True, text=True,
                                  encoding="utf-8", errors="replace",
                                  timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"  !! could not run git: {exc}")
            return None

    probe = _git("rev-parse", "--is-inside-work-tree")
    if probe is None or probe.returncode != 0 \
            or (probe.stdout or "").strip() != "true":
        print(f"  !! {p.name} is NOT inside a git work tree: UNKNOWN, not clean.")
        return
    out = _git("diff", "--numstat", "HEAD", "--", p.name)
    if out is None or out.returncode != 0:
        print(f"  !! git refused to diff {p.name}: UNKNOWN, not clean.")
        return
    line = (out.stdout or "").strip()
    if not line:
        print(f"  {p.name} is UNMODIFIED against HEAD (git answered).")
        return
    print(f"  {p.name} ALREADY DIFFERS FROM HEAD: {line}")
    print("  >> those lines are SOMEONE ELSE'S and will travel in your commit.")


print(f"pre-flight on {path}:")
_already_dirty(path)
mtime_before = path.stat().st_mtime_ns
text = path.read_text(encoding="utf-8")
lines = text.split("\n")

SEQ_HEADER = ("| Seq | Order | id | Item | Owner | Status | Blocked on | Tier "
              "| Workstream | Milestone | Pinned by | Verified by | Source |")
CL_HEADER = ("| ID | Fault | Where | What happens today | Evidence (measured / "
             "quoted) | Why it matters | Owner | Needs a ruling | Register row "
             "| Status |")
assert lines.count(SEQ_HEADER) == 1 and lines.count(CL_HEADER) == 1

# CL-146's shape proof: a re-render wraps a logical row across physical lines,
# and the byte proof at the end of this script cannot tell that from content.
# A fault row has 10 content cells, so 11 separators on ONE line.
_fault_rows = [l for l in lines if l.startswith("| **CL-")]
assert len(_fault_rows) >= 140, f"only {len(_fault_rows)} fault rows parsed"
_wrapped = [l[:30] for l in _fault_rows if l.count("|") < 11]
assert not _wrapped, (
    f"{len(_wrapped)} fault row(s) are not one physical line — the file has "
    f"been re-rendered (CL-146). Restore its shape before folding: {_wrapped[:3]}")

EMD = "—"
Q = '"'


def cells_of(line):
    c = line.split("|")
    assert c[0] == "" and c[-1] == "" and len(c) == 12, (len(c), line[:60])
    return c


# ------------------------------------------------------------------ the Seq row
item = ("R-TB-4's trusted-prefix exclusion is ruled and reaches no loop "
        "(CL-142)")
assert len(item) <= 120, len(item)

status = (
    f"BUILT {DATE} (addendum {N}). `adaptive_apex/series/trusted_series.py` "
    f"gives R-TB-4 its consumer at the loader the sweep ACTUALLY uses: "
    f"`resolve_cache_read` names the file `get_bars` reads and the resample "
    f"factor from `market_data`'s own tables, `trusted_reading` returns the "
    f"prefix with a `provenance.TailExclusion` record, and a NAMED state "
    f"where the record cannot answer. Wired at four points in "
    f"`scripts/loop_background.py` {EMD} the slice sitting ABOVE the "
    f"`TRUNCATE` front-trim, which is part of the fix because a trusted count "
    f"counts from the START. **STATION 1 MOVED THE FIX SITE:** the row names "
    f"`held_book.load_adjusted_series`, which is NOT the sweep's loader "
    f"(it feeds g4's held book and the forward-regime weights), so building "
    f"there would have closed nothing")

blocked = (
    f"nothing blocks it. **THREE things are named and NOT done.** (a) The "
    f"**244 `UNDETERMINED` series** (venue `unregistered`: `.FOREX` 157, "
    f"`.TO` 24, `.HK` 21 and the rest) will lose their newest daily bar on "
    f"every run until their venues' calendars are registered, because "
    f"`UNDETERMINED` is a property of the venue mapping and not of the "
    f"moment {EMD} an INGEST-path act for whoever owns the data layer. (b) "
    f"The **134 unreadable `_ohlcv` sidecars**, the file g4's loader reaches "
    f"for FIRST, predate the schema and are a write-site repair. (c) "
    f"`held_book.load_adjusted_series` is unchanged deliberately; its own "
    f"defect is **CL-147**, logged here. The register's `Order` column is "
    f"left UNREGENERATED: `tools/register_order.py --write` flips the whole "
    f"register to CRLF on Windows (CL-151), and running it behind four "
    f"concurrent sessions would corrupt their rows")

pinned = (
    f"done when: a series the sweep loads is fitted only on bars its own "
    f"record declares complete, at every hunted interval and through the "
    f"4h/8h resample; the exclusion is VISIBLE on a record a reader can open "
    f"rather than silent; a record that cannot answer reads as a NAMED state "
    f"and never as a clean pass; and the money-path effect is measured before "
    f"and after rather than argued")

verified = (
    f"`tests/test_f43_trusted_prefix.py` (16, none skipped); "
    f"`scripts/mc_f43_trusted_prefix.py` six arms, **18 of 18 plants ALARMED "
    f"across 3 seeds and 0 of 18 healthy twins**, two runs byte-identical; "
    f"R24-conforming (6 red, 1 green, fixed seeds 7 and 11). **The gate's own "
    f"first draft was FALSE** {EMD} its arms were conformance checks on "
    f"healthy worlds and it reported RED on a correct reader, so each plant "
    f"now injects the DEFECT. Measured: 870 of 5,105 cells lose exactly one "
    f"bar, 3 newly fail the bar floor of 2,840 passing, 0 newly stale of "
    f"3,013 fresh, 0 identity flips, `data_date` moves on all 870. "
    f"`research/R-CL142-trusted-prefix-at-the-sweep.md` (three legs; the "
    f"real-time data-vintage literature quoted from source BOTH ways)")

seq_row = (f"| L31 |  | CR-TRUSTED-PREFIX | {item} | engineering | {status} | "
           f"{blocked} | 2 | creation-loop | M14 | {pinned} | {verified} | {N} |")
assert len(_shipped_cells(seq_row)) == 13, len(_shipped_cells(seq_row))

# ------------------------------------------------- the fault row's own notes
notes = {
    "CL-142": (
        f" *Dated note {DATE} {EMD} RE-VERIFIED (fold station 1): the DEFECT "
        f"holds and FOUR of the row's own claims moved, one of them the fix "
        f"site. (1) The count is **316**, not 315, and "
        f"`adaptive_apex/series/cache_provenance.py`'s own docstring already "
        f"said 316 {EMD} a contradiction between two owners is the finding "
        f"(R4 clause (a)). (2) **`held_book.load_adjusted_series` is NOT the "
        f"sweep's loader.** It appears twice in `scripts/loop_background.py`, "
        f"its import and the forward-regime `series_fn`; the sweep loads "
        f"through `adaptive_apex/data_vendors/market_data.py` `get_bars`, and "
        f"`load_adjusted_series` feeds g4's held book and the forward-regime "
        f"weights only. (3) The exposure is larger than the row's count "
        f"because the census reads only the two files the HELD BOOK prefers: "
        f"over every cache CSV, **786 files** past their prefix (daily 323, "
        f"1h 232, 15m 231), with 949 stems carrying an intraday file and 32 "
        f"of those absent from the census's stem set. (4) The 143 "
        f"unanswerable records are **146**, and all 134 `_ohlcv` files are "
        f"unreadable. **AND THE FIGURE IS NOT A CONSTANT:** identical code "
        f"twenty minutes apart read **790 then 786**, because the fetch "
        f"daemons rewrite the cache continuously and a refetch after the bar "
        f"closed moves a file from past=1 to past=0. Folded as L31 "
        f"`CR-TRUSTED-PREFIX` (addendum {N}). Three measured findings the row "
        f"did not carry: the exclusion's BASIS splits 450 "
        f"`VENDOR_CLOSE_TIME` / 96 `UTC_GRID` / **244 `UNDETERMINED` at venue "
        f"`unregistered`**, where the exclusion is the absence of a "
        f"measurement turned into a value (R4 clause (c)) and R-TB-4's own "
        f"implementation already ruled it; 4h and 8h have NO cache file and "
        f"the count must be translated `trusted // k` through the resample, "
        f"which a naive slice gets wrong by a factor of k; and a resampled "
        f"series loses a bar only when the untrusted source bar is a "
        f"group-CLOSING one, about one time in k (59 of 948 at 4h, 25 at 8h, "
        f"against 232 at 1h). Two designs were REFUTED by building them "
        f"(slicing inside `get_bars`; re-establishing completeness at read "
        f"time) {EMD} research note {Q}6. BREAK TESTS{Q}.*"),
}
reg_note = {k: f" {EMD}> L31 `CR-TRUSTED-PREFIX` ({DATE})" for k in notes}

# ----------------------------------------------------------------- the edits
h = lines.index(SEQ_HEADER)
i = h + 1
while i < len(lines) and lines[i].startswith("|"):
    i += 1
assert not any(line.startswith("| L31 ") for line in lines[h:i]), \
    "L31 already exists — another session took it; pick the next free Seq"
lines.insert(i, seq_row)

changed = 0
for k, line in enumerate(lines):
    for cid, note in notes.items():
        if line.startswith(f"| **{cid}** |"):
            c = cells_of(line)
            assert "L31" not in c[9], f"{cid} is already folded as L31"
            c[5] = c[5].rstrip() + note + " "
            c[9] = c[9].rstrip() + reg_note[cid] + " "
            lines[k] = "|".join(c)
            changed += 1
assert changed == 1, changed

out = "\n".join(lines)
if path.stat().st_mtime_ns != mtime_before:
    sys.exit("ABORTED: the file changed between read and write. Nothing written.")

orig, new = text.split("\n"), out.split("\n")
assert len(new) == len(orig) + 1, (len(orig), len(new))
# EXACT proof: drop the inserted Seq row and every remaining line must be
# byte-identical except the fault row this script annotated.
rest = new[:i] + new[i + 1:]
assert len(rest) == len(orig)
diff = [(a, b) for a, b in zip(orig, rest) if a != b]
assert len(diff) == 1 and all(a.startswith("| **CL-") for a, _ in diff), \
    [a[:30] for a, _ in diff]
for before, after in diff:
    assert after.startswith(before.rstrip().rstrip("|").rstrip()[:60]), \
        "a fault row's existing words changed"

path.write_text(out, encoding="utf-8", newline="\n")
print(f"applied: 1 Seq row (L31) at line {i + 1}; "
      f"{changed} fault row annotated, nothing else moved")
for a, _ in diff:
    print(f"  annotated: {a[:24]}")
