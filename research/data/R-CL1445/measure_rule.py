"""CL-1445 measurement: what GLOB_MODULE_RULE adds to and drops from the scanner
selection, over every tracked .py under adaptive_apex/, scripts/ and tools/ as
the changed set. Run from the repo root: py -3.14 research/data/R-CL1445/measure_rule.py"""
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ["AMOS_TEST_INDEX_CACHE"] = "0"
sys.path.insert(0, str(Path.cwd()))
from adaptive_apex.governance import test_scanners as T

files = [f for f in subprocess.run(["git", "ls-files", "adaptive_apex", "scripts", "tools"],
                                   capture_output=True, text=True, check=True).stdout.split()
         if f.endswith(".py")]
pairs = {}
for flag in (False, True):
    T.GLOB_MODULE_RULE = flag
    sel = T.scanners(files, Path("."))
    pairs[flag] = {(t, p) for t, ps in sel.items() for p in ps}
added = sorted(pairs[True] - pairs[False])
lost = sorted(pairs[False] - pairs[True])
by_test = {}
for t, p in added:
    by_test.setdefault(t, []).append(p)
out = {"changed_files": len(files),
       "pairs_before": len(pairs[False]), "pairs_after": len(pairs[True]),
       "pairs_added": len(added), "pairs_lost": len(lost),
       "tests_before": len({t for t, _ in pairs[False]}),
       "tests_after": len({t for t, _ in pairs[True]}),
       "tests_gaining": {t: len(ps) for t, ps in sorted(by_test.items())},
       "lost": lost}
print(json.dumps(out, indent=1))
