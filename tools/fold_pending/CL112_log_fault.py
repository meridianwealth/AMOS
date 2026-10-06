"""LOG fault CL-112 in open-items.md's fault table. Logged, NOT folded.

Found while verifying L08's commit: `test_same_inputs_build_byte_identical_l_
except_seq` asserts exclusive ownership of a SHARED global counter while live
emitters are running, so it cannot be made to pass by any change to the code it
tests. Logged rather than fixed in this act for the same reason as CL-111: the
repair is to a CHECK, and R3 forbids changing a check inside a build act.

    py -3.14 tools/fold_pending/CL112_log_fault.py <path-to-open-items.md>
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

fault = ("**[REPORTING]** A determinism test asserts EXCLUSIVE ownership of a "
         "SHARED global counter, so live emitters make it fail for a reason "
         "that is not determinism")
where = ("`tests/test_l_metamorphic.py` "
         f"`test_same_inputs_build_byte_identical_l_except_seq` {EMD} "
         f"`assert b[{Q}meta{Q}][{Q}seq{Q}] == a[{Q}meta{Q}][{Q}seq{Q}] + 1`, "
         f"against `adaptive_apex/reporting/l_emitter.py` `_next_seq`, a "
         f"read-modify-write on a single counter file under the charter's state "
         f"directory")
today = (f"The test builds `L` twice and requires the counter to advance by "
         f"EXACTLY one. Any other emitter {EMD} the executor daemon, the tester "
         f"loop, a concurrent session {EMD} advancing it in between makes the "
         f"assertion fail. **No change to the code under test can fix it**, and "
         f"a re-run alone passes, which is the signature that gets a check muted "
         f"rather than read")
evidence = (
    f"measured {DATE}: the test failed three consecutive runs at `30004` vs an "
    f"expected `30003`, and the counter was then sampled twice SIX SECONDS "
    f"APART with nothing of this session's running {EMD} **30032 then 30034**, "
    f"so a live emitter advances it about every three seconds. It PASSED in the "
    f"same session's full-suite run minutes earlier. Its own comment already "
    f"records the class: *{Q}the pair flaked four times in four days and passed "
    f"every time it was re-run alone{Q}*, and the F25 fix froze the STORES "
    f"(`frozen_stores()`) without freezing the counter")
why = (f"**A test that cannot pass while the estate is running teaches sessions "
       f"to ignore a red.** The emit lock (`_emit_lock_acquire`, C1 2026-09-19) "
       f"serialises writers and deliberately does NOT give any caller exclusive "
       f"use {EMD} *{Q}on timeout the emit proceeds WITHOUT the lock (a loop is "
       f"never blocked on reporting){Q}* {EMD} so the invariant the test asserts "
       f"is one the design never promised. **The determinism it is FOR is "
       f"already proven by the byte-identity assertion on the line above it**")

cl_row = (f"| **CL-112** | {fault} | {where} | {today} | {evidence} | {why} | "
          f"eng | no | {EMD} | OPEN |")
assert len(_shipped_cells(cl_row)) == 10, len(_shipped_cells(cl_row))

assert not any(l.startswith("| **CL-112** ") for l in lines), "CL-112 exists"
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
print(f"logged CL-112 at line {last_cl + 2}; {len(orig)} prior lines "
      f"byte-identical; NO Seq row and NO disposition, by design")
