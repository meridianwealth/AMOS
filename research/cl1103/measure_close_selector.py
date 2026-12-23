"""R-CL1103-2 step 1 (session A7, 2026-12-23): does the close's culprit selector see the commit that turned a
file-reading test red? Read-only: git show, the selectors, the close record. Derived from data.

  py -3.14 research/cl1103/measure_close_selector.py culprits    # the known culprit commits, narrow vs wide
  py -3.14 research/cl1103/measure_close_selector.py windows      # record windows: how many candidates each selects

narrow = test_select.select (what red_cause_probe uses today); wide = narrow + test_scanners.scanners (what the
close's check T uses, CL-677) + suite_time.store_census_hits. The index is HEAD's (stated limit: a test's scan or
closure at the culprit's own commit may differ).
"""
import json, os, re, subprocess, sys, glob, collections
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "tools"))
from adaptive_apex.governance import test_select as TS, test_scanners as TSC
import suite_time as ST

CLOSE_RUNS = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\governance\close_runs")
CULPRITS = {  # commit: the test it turned red, each from the record named
    "20bcb62f": "tests/test_decline_staleness.py",        # CL-1380
    "93347e49": "tests/test_decline_staleness.py",        # CL-1599
    "ecb017c3": "tests/test_single_history_channel.py",   # CL-1381
    "d69aa54f": "tests/test_cl807_cache_pair_and_staleness.py",  # A3 F314, fixed c774030d
    "867cf91e": "tests/test_f200_append_census.py",       # CL-1091
    "245af6d6": "tests/test_f200_append_census.py",       # CL-1091
}

def paths_of(sha):
    out = subprocess.run(["git", "show", "--name-only", "--format=", sha], cwd=REPO, capture_output=True,
                         text=True, check=True).stdout
    return [p for p in out.splitlines() if p.strip()]

_IDX = None
def selectors(paths):
    global _IDX
    _IDX = _IDX or TS.Index(str(REPO))
    narrow = set(TS.select(paths, index=_IDX)["tests"])
    scan = set(TSC.scanners(paths, str(REPO)))
    store = set(ST.store_census_hits(paths, REPO))
    return narrow, narrow | scan | store, scan, store

def culprits():
    rows = []
    for sha, test in CULPRITS.items():
        p = paths_of(sha)
        n, w, s, st = selectors(p)
        rows.append({"commit": sha, "test": test, "paths": len(p), "narrow": test in n, "wide": test in w,
                     "via_scanner": test in s, "via_store_census": test in st})
        print(json.dumps(rows[-1]))
    return rows

def windows():
    """For each UNKNOWN red of a file-reading test whose RED CAUSE names its candidate code commits: how many of
    the candidates the wide selector maps to the red's file, and the probes that would need."""
    import math
    from adaptive_apex.governance import red_cause as RC
    seen = set(); out = collections.Counter(); detail = []
    cache = {}
    for f in sorted(CLOSE_RUNS.glob("*-run*.txt")):
        for line in open(f, encoding="utf-8", errors="replace"):
            if not line.startswith("RED CAUSE "):
                continue
            try:
                d = json.loads(line[len("RED CAUSE "):])
            except Exception:
                continue
            red = str(d.get("red", "")); fil = red.split("::")[0]
            cands = d.get("candidates") or []
            if d.get("label") != "UNKNOWN" or not cands or not fil.startswith("tests/"):
                continue
            key = (fil, tuple(cands))
            if key in seen:
                continue
            seen.add(key)
            hit = []
            for c in cands:
                if c not in cache:
                    try:
                        cache[c] = selectors(paths_of(c))[1]
                    except subprocess.CalledProcessError:
                        cache[c] = None
                if cache[c] is not None and fil in cache[c]:
                    hit.append(c)
            n = len(hit)
            row = {"run": f.name, "red": fil, "candidates": len(cands), "wide_selects": n,
                   "probes": RC.probes_needed(n) if n else None}
            detail.append(row); print(json.dumps(row))
    return detail

if __name__ == "__main__":
    {"culprits": culprits, "windows": windows}[sys.argv[1]]()
