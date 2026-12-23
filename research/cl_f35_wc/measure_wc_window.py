"""CL-1570 measurement: how long write_working_copy's read->replace window is on the real register.

Times the steps that run between its read of open-items.md and its replace (row lookup and
set_cell for one row, _prove_only_rows, register_shape.diagnose), on vault HEAD's register.
Read-only: the vault is never written."""
import subprocess, time, statistics
from adaptive_apex.governance import ruling_record as RR, register_shape as RS
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.governance import git_env
v = vault_root()
text = subprocess.run(["git", "-C", str(v), "show", f"HEAD:{RR.OPEN_ITEMS_GIT}"], capture_output=True,
                      check=True, env=git_env.scrubbed()).stdout.decode("utf-8")
row = next(l.split(" | ")[0].strip("| *") for l in text.split("\n") if l.startswith("| **CL-1"))
ts = []
for _ in range(7):
    t0 = time.perf_counter()
    lines = text.split("\n")
    i, line = RR.find_row(text, row)
    lines[i] = RR.set_cell(line, RR.row_cells(line)[RR.NEEDS_COL] + " x")
    built = "\n".join(lines)
    RR._prove_only_rows(text, built, [row])
    RS.diagnose(built)
    ts.append(time.perf_counter() - t0)
print(f"register bytes {len(text.encode()):,}; rows {text.count(chr(10) + '| **CL-'):,}")
print(f"read->replace window, 7 runs: median {statistics.median(ts):.3f}s min {min(ts):.3f}s max {max(ts):.3f}s")
