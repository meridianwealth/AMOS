"""LOG fault CL-111 in open-items.md's fault table. Logged, NOT folded.

Why logged and not folded in the same act, unlike CL-107: the fix is a change to
`done_index`'s GRADING RULE, and R3's line is that nothing about a check may be
changed to accommodate a build and never in the same act as one. So this fault
gets a log entry, no Seq row, and no `CL_DISPOSITION` entry — which is exactly
what `tools/id_namespace.py --check CL-111` will report as "logged, not yet
folded".

Id coordination: CL-111 confirmed free by `tools/id_namespace.py --check`
(NOTHING ISSUES IT) and by grep across the repo and the vault, and the
concurrent session states it holds nothing past CL-110.

    py -3.14 tools/fold_pending/CL111_log_fault.py <path-to-open-items.md>
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.governance.id_registry import _cells as _shipped_cells

path = Path(sys.argv[1])
DATE = "2026-10-06"
Q = '"'
EMD = "—"


def _already_dirty(p: Path) -> None:
    def _git(*args):
        try:
            return subprocess.run(["git", *args], cwd=str(p.parent),
                                  capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:   # pragma: no cover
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
    print("  >> some of those lines are other sessions' and travel in your commit.")


print(f"pre-flight on {path}:")
_already_dirty(path)
mtime_before = path.stat().st_mtime_ns
text = path.read_text(encoding="utf-8")
lines = text.split("\n")

CL_HEADER = ("| ID | Fault | Where | What happens today | "
             "Evidence (measured / quoted) | Why it matters | Owner | "
             "Needs a ruling | Register row | Status |")
assert lines.count(CL_HEADER) == 1

fault = ("**[GOVERNANCE]** `done_index` reads a BUILT claim out of PROSE, so a "
         "row whose Status declares OPEN grades as a FALSE DONE")
where = ("`adaptive_apex/governance/done_index.py` `verify_item` line 284, "
         f"`if BUILT not in status:` with `BUILT = {Q}BUILT{Q}` at line 120 "
         f"{EMD} a bare substring test, with no guard for a status that "
         f"declares its own state")
today = (f"Any row whose Status mentions the word BUILT descriptively {EMD} "
         f"about a MODULE rather than about the row {EMD} is treated as "
         f"claiming the row is built. With no `BUILT <date>` to find, it grades "
         f"`CLAIMED-NOT-VERIFIED`, which is the one state `false_dones()` "
         f"returns and the estate-wide test fails on")
evidence = (
    f"measured {DATE}: row `I57` `HC-LENS-RECORD` (open-items.md:243) is graded "
    f"a false done while its own Status reads "
    f"*{Q}**OPEN {EMD} opened 2026-10-06 (addendum 597).** "
    f"`adaptive_apex/research/breaktest_record.py` is BUILT and tested{Q}* "
    f"{EMD} the row says OPEN and the tool reports a broken done claim. "
    f"**The contradiction is between two owners and that IS the finding** "
    f"(R4 clause a). It was HIDDEN until {DATE}: `done_index` crashed outright "
    f"on L08's row-shape refusal, so `test_no_row_in_the_register_is_a_false_"
    f"done` ERRORED rather than ran")
why = (f"It is the tool CLAUDE.md names for *{Q}what is BUILT{Q}*, and a false "
       f"done is *{Q}the one state that causes damage in both directions{Q}* by "
       f"that module's own words. A substring is not a reference {EMD} the same "
       f"class as L08's own two mis-measurements")

cl_row = (f"| **CL-111** | {fault} | {where} | {today} | {evidence} | {why} | "
          f"eng | no | {EMD} | OPEN |")
assert len(_shipped_cells(cl_row)) == 10, len(_shipped_cells(cl_row))

assert not any(l.startswith("| **CL-111** ") for l in lines), "CL-111 exists"
last_cl = max(n for n, l in enumerate(lines) if l.startswith("| **CL-"))
lines.insert(last_cl + 1, cl_row)

out = "\n".join(lines)
if path.stat().st_mtime_ns != mtime_before:
    sys.exit("ABORTED: the file changed between read and write. Nothing written.")

orig, new = text.split("\n"), out.split("\n")
assert len(new) == len(orig) + 1
rest = [l for k, l in enumerate(new) if k != last_cl + 1]
assert rest == orig, "a line other than the inserted one changed"
path.write_text(out, encoding="utf-8", newline="\n")
print(f"logged CL-111 at line {last_cl + 2}; {len(orig)} prior lines "
      f"byte-identical; NO Seq row and NO disposition, by design")
