"""R-CL1629-1 step 1: is the value ALREADY at each remote head, and how often have commits re-added it?
Counts only; the value is never printed (S11). Read-only. Session A2, 2026-12-23."""
import os, sys, json, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
from adaptive_apex.governance import backup as B, git_env
from adaptive_apex.governance.live_root import live_root
live = str(live_root(ROOT)); vault = os.path.expanduser("~/Documents/AMOS-vault")
v = B.private_values(live)[0]
heads = json.load(open(os.path.join(os.path.dirname(__file__), "hits_2026-12-23.json")))["targets"]
out = {}
for name, path in (("repo", live), ("vault", vault)):
    rh = heads[name]["remote_head"]
    g = subprocess.run(["git", "-C", path, "grep", "-c", "-F", v, rh], capture_output=True, text=True,
                       encoding="utf-8", env=git_env.scrubbed()).stdout
    rows = [l.rsplit(":", 1) for l in g.splitlines() if l]
    s = subprocess.run(["git", "-C", path, "log", "--format=%H %cI", "-S", v, "--all" if False else "HEAD"],
                       capture_output=True, text=True, encoding="utf-8", env=git_env.scrubbed(), timeout=1800).stdout
    commits = [l.split() for l in s.splitlines() if l]
    out[name] = {"remote_head": rh, "occurrences_at_remote_head": sum(int(r[1]) for r in rows),
                 "files_at_remote_head": len(rows),
                 "commits_changing_count_since_first (git log -S)": len(commits),
                 "first": commits[-1][1] if commits else None, "last": commits[0][1] if commits else None,
                 "since_2026-12-22T18:37Z": sum(1 for c in commits if c[1] >= "2026-12-22T18:37")}
print(json.dumps(out, indent=1))
