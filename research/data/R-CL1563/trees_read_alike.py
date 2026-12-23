"""CL-1563 measurement: every worktree of the estate asked the same question, old reader vs line reader."""
import subprocess, sys
sys.path.insert(0, ".")
from adaptive_apex.governance import handoff_check as HC
C, ROWS = "F03-DATA-GATE-GATES-NOTHING", {"1171", "1483", "1506"}
out = subprocess.run(["git", "worktree", "list", "--porcelain"], capture_output=True, text=True).stdout
trees = [l[9:].strip() for l in out.splitlines() if l.startswith("worktree ")]
old_r, new_r = HC.noted_reader, HC.noted_reader()
differ = 0
for t in trees:
    try:
        old = sorted(HC.noted_rows(C, set(ROWS), t))
    except Exception as e:
        old = f"ERR {e}"
    try:
        new = sorted(new_r(C, ROWS))
    except Exception as e:
        new = f"ERR {e}"
    line = sorted(HC.noted_reader(t)(C, ROWS))
    differ += old != line
    print(f"{t}\told(own file)={old}\tline(asked from this tree)={line}")
print(f"trees={len(trees)} own-file reading differs from the line in {differ}")
