"""R-CL995-1 run 2 measurement (session A2): which rows of each label set's pinned fault log does a GFM table-grammar
oracle (split on every pipe not escaped by a backslash) find at a width other than the header's 10 cells, against the
gate's own " | " split. Reads the vault's git; writes nothing.

    py -3.14 research/measure_cl995_run2.py
"""
import re
import subprocess
import sys
sys.path.insert(0, ".")
sys.path.insert(0, "scripts")
import mc_cl132_sitting_route as G
from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import git_env

PIPE = re.compile("(?<!" + re.escape(chr(92)) + ")" + re.escape("|"))   # a pipe not escaped by a backslash (GFM)
for ls in G.LABEL_SETS:
    r = subprocess.run(["git", "-C", RL.DEFAULT_VAULT, "show", f"{ls['vault_commit']}:05-build/open-items.md"],
                       capture_output=True, env=git_env.scrubbed())
    rows = [l for l in r.stdout.decode("utf-8").splitlines() if l.startswith("| **CL-")]
    gfm = sorted(l.split(" | ")[0].strip("| *") for l in rows if len(PIPE.split(l.strip().strip("|"))) != 10)
    sp = sorted(l.split(" | ")[0].strip("| *") for l in rows if len(l.split(" | ")) != 10)
    print(ls["id"], "rows", len(rows), "gfm-misshaped", gfm, "space-split-misshaped", sp)
