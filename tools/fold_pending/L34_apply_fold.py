"""Apply the L34 fold to open-items.md — ONE new Seq row and dated notes at the
END of CL-159's Evidence and Register-row cells. Asserts nothing else moved.

Cluster `F27-FAULT-INTAKE` (CL-159). Research note:
`research/R-F27-CL159-cluster-status.md`.

    py -3.14 tools/fold_pending/L34_apply_fold.py <path-to-open-items.md> <addendum N>

L31's script with its proofs unchanged: the git pre-flight names whose lines
already travel, the line-per-row shape proof (CL-146) runs before anything is
written, and the byte proof drops the inserted row and requires every other
line identical except the one fault row annotated — REFUSING on any mismatch.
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
item = ("The cluster tool counted folded rows as work and printed a stale "
        "known-failure list (CL-159)")
assert len(item) <= 120, len(item)

status = (
    f"BUILT {DATE} (addendum {N}). `tools/fold_clusters.py` derives each "
    f"cluster's OPEN rows from the live register (`open_in`, `folded_in`, "
    f"`rows_label`) in every display; `waves()` packs only open rows' modules "
    f"and no DONE cluster, and enforces the ruled `TIER_GATE`, which was "
    f"declared on 2026-10-06 and read by NOTHING; the owner block reads the "
    f"sitting's live queue instead of grepping notes. The known-failure list "
    f"is `tools/known_failures.py`: a declared attribution (owner fault, "
    f"source, date, failure signature) whose state is RUN every time {EMD} "
    f"FAILS, CHANGED, PASSES, FLAKY, NOT_COLLECTED, UNVERIFIED {EMD} and "
    f"`tools/gen_build_orders.py` emits open rows and points at it")

blocked = (
    f"nothing blocks it. **Named and NOT done:** (a) **CL-166**, logged "
    f"through the door in this act: `--check` still reads a partly-folded "
    f"cluster as NOT OK and prescribes dropping folded rows, while the door "
    f"writes new rows into folded clusters {EMD} a CHECK repair, which R3 "
    f"keeps out of a build. (b) The tier gate's ruling is a verbatim quote in "
    f"two code comments and NOT a ledger entry; enforcing it is "
    f"SELF-RESOLVED, PROVISIONAL pending Hussain's confirm. (c) `AGED_AFTER_"
    f"DAYS` = 14 and `RERUNS` = 3 are chosen a priori and PROVISIONAL. (d) "
    f"`BUILD_ORDERS.md` regenerated from the new generator; the `Order` "
    f"column is left unregenerated behind concurrent sessions")

pinned = (
    f"done when: no display names a folded row as work; a finished cluster "
    f"steers nothing; tier 3 waits on tiers 1 and 2 as ruled; a declared "
    f"known failure that passes, vanishes or fails for a NEW reason is loud "
    f"in the same suite run; and the owner reads waiting rulings from the "
    f"live queue")

verified = (
    f"`tests/test_known_failures.py` (9) and `tests/test_fold_clusters_open_"
    f"work.py` (9); `scripts/mc_cluster_status.py` GREEN {EMD} 1,500 seeded "
    f"worlds over 3 seeds, I1-I5 hold on the twin, **4 of 4 plants RED** (the "
    f"old totals fail I1 on 1,500 worlds, ungated waves fail I5 on 1,013, "
    f"DONE-in-waves fails I2 on 858, the literal list fails K1), two runs "
    f"byte-identical; R24-conforming. Measured live: F21 read 7 rows with 6 "
    f"folded; the list's passing entry was stale five hours after it was "
    f"written; the owner block named 0 clusters and now names 9. "
    f"`research/R-F27-CL159-cluster-status.md` (three legs)")

seq_row = (f"| L34 |  | CR-CLUSTER-STATUS | {item} | engineering | {status} | "
           f"{blocked} | 2 | governance | M14 | {pinned} | {verified} | {N} |")
assert len(_shipped_cells(seq_row)) == 13, len(_shipped_cells(seq_row))

# ------------------------------------------------- the fault row's own notes
notes = {
    "CL-159": (
        f" *Dated note {DATE} {EMD} RE-VERIFIED (fold station 1): BOTH halves "
        f"hold and the row's own instance MOVED. F01 has since folded "
        f"completely, so it no longer shows; the live instance is "
        f"`F21-GOVERNANCE-TOOLING` reading 7 rows with 6 folded, and F27 "
        f"itself reading 2 with 1 folded. The passing entry was listed at "
        f"11:59 on 2026-10-07 (`8ef2016`) and its test repaired at 16:56 the "
        f"same day (`323739e`, addendum 630). Three siblings the row did not "
        f"name, all in the same listing: `waves()` counted folded rows' "
        f"modules and DONE clusters (F46 sat out of wave 1 on F27's folded "
        f"row alone); `TIER_GATE` was read by nothing, so wave 1 held three "
        f"tier-3 clusters; and the owner block grepped notes and printed "
        f"nothing where the live queue names 9 clusters. Folded as L34 "
        f"`CR-CLUSTER-STATUS` (addendum {N}).*"),
}
reg_note = {k: f" {EMD}> L34 `CR-CLUSTER-STATUS` ({DATE})" for k in notes}

# ----------------------------------------------------------------- the edits
h = lines.index(SEQ_HEADER)
i = h + 1
while i < len(lines) and lines[i].startswith("|"):
    i += 1
assert not any(line.startswith("| L34 ") for line in lines[h:i]), \
    "L34 already exists — another session took it; pick the next free Seq"
lines.insert(i, seq_row)

changed = 0
for k, line in enumerate(lines):
    for cid, note in notes.items():
        if line.startswith(f"| **{cid}** |"):
            c = cells_of(line)
            assert "L34" not in c[9], f"{cid} is already folded as L34"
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
print(f"applied: 1 Seq row (L34) at line {i + 1}; "
      f"{changed} fault row annotated, nothing else moved")
for a, _ in diff:
    print(f"  annotated: {a[:24]}")
