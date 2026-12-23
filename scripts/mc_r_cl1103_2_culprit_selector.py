"""Gate for R-CL1103-2 (F140 / CL-1103, CL-1390; session A7, 2026-12-23): does the close's culprit finder, given check
T's selector (closure plus folder scanners, C1), see the commits that turn file-reading tests red, lose none it sees
today, and stay within the probe budget?

Pre-registration: `research/R-CL1103-2-close-culprit-selector.md` section 5 (commit 38f540eb), committed before this
gate. This gate imports nothing from the build; it composes the two arms from the pinned modules.

    py -3.14 scripts/mc_r_cl1103_2_culprit_selector.py [--out artifacts/mc_r_cl1103_2/run.json]

Exit 0 GREEN (K1, K2, K3 hold), 1 RED, 2 refused (a pinned blob differs). Read-only: git and the close record.
"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

R24 = {
    "red": ["NARROW: test_select.select alone, the finder today; must select the red file at no more than 1 of the 6 "
            "plants (K1)"],
    "green": ["WIDE: closure plus test_scanners.scanners, check T's selector (C1); 6 of 6 plants (K1), no loss on the "
              "LOCATED twin (K2), at least 0.90 of held-out WINDOWS within MAX_PROBES (K3)"],
    "same_path": "one per-commit selection function, git show --name-only of each commit, the same close record; only "
                 "the scanner term differs between the arms",
    "seeds": {"fixed": [], "fresh": "none: no randomness; the held-out population is K3's WINDOWS minus the eleven "
                                    "step-1 windows"},
}

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
CLOSE_RUNS = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\governance\close_runs")
PINS = {
    "adaptive_apex/governance/test_select.py": "495d3cda7421920efdf5ee840620d4f6245f96d5",
    "adaptive_apex/governance/test_scanners.py": "70c25fcb69b3f8a948e845243b4ab65398bbb6af",
    "adaptive_apex/governance/red_cause.py": "808d8a75edb40ad3972470874ccbfbe71e66c414",
    "adaptive_apex/governance/handoff_check.py": "5c021c62d4fb84aae8a84c67d3b8c2e5ebab8e02",
}
PLANTS = {
    "20bcb62f": "tests/test_decline_staleness.py",
    "93347e49": "tests/test_decline_staleness.py",
    "ecb017c3": "tests/test_single_history_channel.py",
    "d69aa54f": "tests/test_cl807_cache_pair_and_staleness.py",
    "867cf91e": "tests/test_f200_append_census.py",
    "245af6d6": "tests/test_f200_append_census.py",
}
STEP1_WINDOWS = REPO / "research/cl1103/windows.out.jsonl"
K3_SHARE, K4_SECONDS, K4_SAMPLE = 0.90, 5.0, 50


def git(*a) -> str:
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True, check=True).stdout


def pins_hold() -> list:
    bad = []
    for path, want in PINS.items():
        got = git("hash-object", path).strip()
        if got != want:
            bad.append(f"{path}: {got} != pinned {want}")
    return bad


_paths: dict = {}


def paths_of(sha: str):
    if sha not in _paths:
        try:
            _paths[sha] = [p for p in git("show", "--name-only", "--format=", sha).splitlines() if p.strip()]
        except subprocess.CalledProcessError:
            _paths[sha] = None
    return _paths[sha]


class Arms:
    def __init__(self):
        from adaptive_apex.governance import test_select as TS
        from adaptive_apex.governance import test_scanners as TSC
        self.TS, self.TSC = TS, TSC
        self.idx = TS.Index(str(REPO))
        self.cache: dict = {}
        self.secs: dict = {}

    def both(self, sha: str):
        """(narrow, wide) test sets of one commit, or None when git does not know it."""
        if sha not in self.cache:
            p = paths_of(sha)
            if p is None:
                self.cache[sha] = None
            else:
                t0 = time.perf_counter()
                narrow = set(self.TS.select(p, index=self.idx)["tests"])
                wide = narrow | set(self.TSC.scanners(p, str(REPO)))
                self.secs[sha] = time.perf_counter() - t0
                self.cache[sha] = (narrow, wide)
        return self.cache[sha]


def records():
    for f in sorted(CLOSE_RUNS.glob("*-run*.txt")):
        for line in open(f, encoding="utf-8", errors="replace"):
            if line.startswith("RED CAUSE "):
                try:
                    d = json.loads(line[len("RED CAUSE "):])
                except ValueError:
                    continue
                if isinstance(d, dict) and d.get("kind") == "test":
                    yield f.name, d


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    bad = pins_hold()
    if bad:
        print("REFUSED: a pinned blob differs:\n  " + "\n  ".join(bad))
        return 2
    from adaptive_apex.governance import red_cause as RC
    arms = Arms()
    out: dict = {"pre_registration": "38f540eb", "head": git("rev-parse", "HEAD").strip()}

    # K1 plants
    k1 = []
    for sha, test in PLANTS.items():
        n, w = arms.both(sha)
        k1.append({"commit": sha, "red": test, "narrow": test in n, "wide": test in w})
    wide_hits, narrow_hits = sum(r["wide"] for r in k1), sum(r["narrow"] for r in k1)
    out["K1"] = {"plants": k1, "wide": wide_hits, "narrow": narrow_hits,
                 "pass": wide_hits == 6 and narrow_hits <= 1}

    # K2 located twin
    seen, located = set(), []
    step1 = set()
    for line in open(STEP1_WINDOWS, encoding="utf-8"):
        r = json.loads(line)
        step1.add((r["run"], r["red"], r["candidates"]))
    windows, wseen, dropped = [], set(), 0
    for run, d in records():
        fil = str(d.get("red", "")).split("::")[0]
        if not fil.startswith("tests/"):
            continue
        if d.get("label") in ("PEER", "OWN") and d.get("repo") == "code" and d.get("commit"):
            key = (fil, d["commit"])
            if key not in seen:
                seen.add(key)
                located.append(key)
        cands = d.get("candidates") or []
        if cands:
            key = (fil, tuple(cands))
            if key in wseen:
                continue
            wseen.add(key)
            if (run, fil, len(cands)) in step1:
                dropped += 1
                continue
            windows.append((run, fil, cands))
    k2, lost = {"pairs": len(located), "narrow": 0, "wide": 0, "unknown_commit": 0}, []
    for fil, sha in located:
        got = arms.both(sha)
        if got is None:
            k2["unknown_commit"] += 1
            continue
        n, w = fil in got[0], fil in got[1]
        k2["narrow"] += n
        k2["wide"] += w
        if n and not w:
            lost.append([fil, sha])
    k2["lost"] = lost
    k2["pass"] = not lost and k2["wide"] >= k2["narrow"]
    out["K2"] = k2

    # K3 held-out windows
    rows, within = [], 0
    for run, fil, cands in windows:
        sel = [c for c in cands if (arms.both(c) or (set(), set()))[1].__contains__(fil)]
        need = RC.probes_needed(len(sel)) if sel else 0
        ok = need <= RC.MAX_PROBES
        within += ok
        rows.append({"run": run, "red": fil, "candidates": len(cands), "wide_selects": len(sel), "probes": need,
                     "within": ok})
    share = within / len(rows) if rows else None
    out["K3"] = {"windows": len(rows), "step1_dropped": dropped, "within": within, "share": share,
                 "bar": K3_SHARE, "pass": share is not None and share >= K3_SHARE, "rows": rows}

    # K4 selector cost
    sample = list(PLANTS)
    for _run, _fil, cands in windows:
        for c in cands:
            if c not in sample and len(sample) < len(PLANTS) + K4_SAMPLE:
                arms.both(c)
                sample.append(c)
    secs = [arms.secs[s] for s in sample if s in arms.secs]
    med = statistics.median(secs) if secs else None
    out["K4"] = {"commits": len(secs), "median_s": med, "bar_s": K4_SECONDS,
                 "pass": med is not None and med <= K4_SECONDS}

    green = out["K1"]["pass"] and out["K2"]["pass"] and out["K3"]["pass"]
    out["verdict"] = "GREEN" if green else "RED"
    for k in ("K1", "K2", "K3", "K4"):
        v = {x: y for x, y in out[k].items() if x not in ("rows", "plants")}
        print(k, json.dumps(v))
    print("VERDICT", out["verdict"])
    if a.out:
        from adaptive_apex.governance import gate_report as GR
        print("record:", GR.write_record(json.dumps(out, indent=1), a.out))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
