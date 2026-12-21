"""CL-1470: bisect which commit moves section B's seed-4090 k=4 B-END permissive count across the gate's margin.

Each commit's code (adaptive_apex, scripts, config, tools) is exported with `git archive` into a scratch folder,
never checked out, and research/cl1470/b_seed_driver.py runs section B there (seed 4090, 200 worlds).
    py -3.14 research/cl1470/bisect.py SCRATCH GOOD BAD [--check-ends]
Research only. Prints one JSON line per commit tried and the first commit that reads below the margin.
"""
import json
import os
import shutil
import subprocess
import sys
import tarfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DRIVER = os.path.join(REPO, "research", "cl1470", "b_seed_driver.py")
DIRS = ["adaptive_apex", "scripts", "config", "tools"]


def count(scratch, c):
    d = os.path.join(scratch, c[:10])
    if not os.path.isdir(d):
        os.makedirs(d)
        p = subprocess.Popen(["git", "-C", REPO, "archive", "--format=tar", c, *DIRS], stdout=subprocess.PIPE)
        with tarfile.open(fileobj=p.stdout, mode="r|") as t:
            t.extractall(d, filter="data")
        p.wait()
    r = subprocess.run([sys.executable, DRIVER, d, "4090", "200"], capture_output=True, text=True)
    line = [x for x in r.stdout.splitlines() if x.startswith("{")]
    if not line:
        return {"commit": c, "error": r.stderr[-400:]}
    o = json.loads(line[-1])
    o["commit"] = c
    o["below"] = o["k4|B-END"][2] - o["k4|B-HOLD"][2] < 0.05
    return o


def main():
    scratch, good, bad = sys.argv[1:4]
    revs = subprocess.run(["git", "-C", REPO, "rev-list", "--reverse", "--ancestry-path", f"{good}..{bad}"],
                          capture_output=True, text=True).stdout.split()
    revs = [subprocess.run(["git", "-C", REPO, "rev-parse", good], capture_output=True, text=True).stdout.strip()] + revs
    if "--check-ends" in sys.argv:
        for c in (revs[0], revs[-1]):
            print(json.dumps(count(scratch, c)), flush=True)
        return
    lo, hi = 0, len(revs) - 1          # revs[lo] above the margin, revs[hi] below
    while hi - lo > 1:
        mid = (lo + hi) // 2
        o = count(scratch, revs[mid])
        print(json.dumps(o), flush=True)
        if "error" in o:
            return
        if o["below"]:
            hi = mid
        else:
            lo = mid
    print(json.dumps({"first_below": revs[hi], "last_above": revs[lo], "path_len": len(revs)}), flush=True)


if __name__ == "__main__":
    main()
