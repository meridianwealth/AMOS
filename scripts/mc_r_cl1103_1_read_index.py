"""R-CL1103-1 gate (F140 / CL-1103, CL-1390; session A12, 2026-12-10), as pre-registered at 7824fd53
(research/R-CL1103-1104-estate-census-selection.md section 8). Committed ALONE before any scored run.

Does a recorded READ index, with a per-test budget B, select the file-reading tests that went red on peers'
closes, at a cost a builder will pay? B is chosen on the DESIGN part of the record and scored on the HOLDOUT part.

    py -3.14 scripts/mc_r_cl1103_1_read_index.py RECORDING_DIR CLOSE_RUNS_DIR [--out FILE]

RECORDING_DIR holds the `r*.json` files `research/measure_r_cl1103.py run` writes. Imports nothing from the build:
the selector is written here and the build ports it.
"""
from __future__ import annotations

import glob
import json
import os
import random
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

R24 = {
    "red": ["the pre-build verb (an EMPTY recording): the selector adds no reading test for any of the four "
            "culprit commits (C4, 0 of 4)"],
    "green": ["the recording: the selector selects or names the red test for 4 of 4 culprits (C4), covers at least "
              "0.60 of the holdout events at the design-chosen B (C2), and adds nothing for research/*.md (C5)"],
    "same_path": "one select() per world; the arms differ only by the recording, empty or as measured",
    "seeds": {"fixed": [1103, 20261210], "fresh": [20261211]},
    "PREREG": "7824fd53", "SPLIT": "2026-11-25T00:00:00Z", "B_CANDIDATES": [10, 15, 30, 60],
    "C1_COVER": 0.70, "C1_COST": 300, "C2_COVER": 0.60, "C3_COST": 400, "BOOT": 1000,
}

ROOTS = ("adaptive_apex", "scripts", "tools")
CULPRITS = {"ecb017c3": "tests/test_single_history_channel.py", "20bcb62f": "tests/test_decline_staleness.py",
            "867cf91e": "tests/test_f200_append_census.py", "245af6d6": "tests/test_f200_append_census.py"}
SPLIT = datetime(2026, 11, 25, tzinfo=timezone.utc).timestamp()
BASE = "200345c1"


def git(*a) -> str:
    return subprocess.run(["git", *a], cwd=str(REPO), capture_output=True, text=True).stdout


class Recording:
    def __init__(self, folder):
        self.opened, self.listed = {}, {}
        for f in sorted(glob.glob(os.path.join(folder, "r*.json"))):
            d = json.load(open(f, encoding="utf-8"))
            for k, v in d.get("open", {}).items():
                self.opened.setdefault(k, set()).update(v)
            for k, v in d.get("list", {}).items():
                self.listed.setdefault(k, set()).update(v)
        tracked = [n for n in git("ls-files", *ROOTS).split() if n.endswith(".py")]
        by_dir = {}
        for n in tracked:
            by_dir.setdefault(os.path.dirname(n), set()).add(n)
        self.by_path, self.by_dir = {}, {}
        for t, v in self.opened.items():
            for p in v:
                self.by_path.setdefault(p, set()).add(t)
            for d, files in by_dir.items():          # a directory whose every tracked .py the test read
                if files <= v:
                    self.by_dir.setdefault(d, set()).add(t)
        for t, v in self.listed.items():
            for d in v:
                self.by_dir.setdefault(d, set()).add(t)

    def readers(self, paths) -> set:
        out = set()
        for p in paths:
            out |= self.by_path.get(p, set())
            out |= self.by_dir.get(os.path.dirname(p), set())
        return out


EMPTY = type("Empty", (), {"readers": staticmethod(lambda paths: set()), "opened": {}, "listed": {}})()


def select(rec, paths, secs, B):
    """(run, named): the readers of `paths` at most B seconds, and the rest."""
    r = rec.readers([p for p in paths if not p.startswith("tests/")])
    run = {t for t in r if secs.get(t, 0.0) <= B}
    return run, r - run


def events(close_runs, rec):
    pat = re.compile(r"BAD T .*?selection: (tests/\w+\.py)::[^\[]*\[red at HEAD")
    design, hold = [], []
    for f in sorted(glob.glob(os.path.join(close_runs, "*-run*.txt"))):
        side = design if os.path.getmtime(f) < SPLIT else hold
        for line in open(f, encoding="utf-8", errors="replace"):
            for t in pat.findall(line):
                if rec.opened.get(t) or rec.listed.get(t):
                    side.append(t)
    return design, hold


def commits():
    out, cur = [], None
    for line in git("log", "--format=@%h %ct", "--name-only", "-n", "2000", BASE).splitlines():
        if line.startswith("@"):
            h, ct = line[1:].split()
            cur = [h, int(ct), []]
            out.append(cur)
        elif line.strip() and cur:
            cur[2].append(line.strip())
    code = [(h, ct, ps) for h, ct, ps in out
            if any(p.endswith(".py") and p.split("/")[0] in ROOTS for p in ps)]
    return [c for c in code if c[1] < SPLIT], [c for c in code if c[1] >= SPLIT]


def added(rec, cs, secs, B):
    return [sum(secs.get(t, 0.0) for t in select(rec, ps, secs, B)[0]) for _h, _ct, ps in cs]


def median(xs):
    s = sorted(xs)
    n = len(s)
    return 0.0 if not n else (s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2)


def cover(evs, secs, B):
    return sum(1 for t in evs if secs.get(t, 0.0) <= B) / len(evs) if evs else 0.0


def main(argv) -> int:
    # F140 / CL-1661: argparse positionals, so a bare run (as the release and promotion gate runner runs it)
    # exits 2 with its usage, which release_gates.read_run reads NEEDS_ARGS (CL-543), never an IndexError read RED
    import argparse
    ap = argparse.ArgumentParser(description="R-CL1103-1 gate, pre-registered at 7824fd53")
    ap.add_argument("recording_dir")
    ap.add_argument("close_runs_dir")
    ap.add_argument("--out")
    a = ap.parse_args(argv[1:])
    rec, close_runs = Recording(a.recording_dir), a.close_runs_dir
    out_path = a.out
    from adaptive_apex.governance import test_durations as TD
    secs = {r["id"]: r["s"] for r in TD.slowest(TD.read(), n=10 ** 6, by_file=True)}
    ev_d, ev_h = events(close_runs, rec)
    c_d, c_h = commits()
    res = {"PREREG": R24["PREREG"], "events": {"design": len(ev_d), "holdout": len(ev_h)},
           "commits": {"design": len(c_d), "holdout": len(c_h)}, "curve": {}}
    chosen = None
    for B in R24["B_CANDIDATES"]:
        cv, md = cover(ev_d, secs, B), median(added(rec, c_d, secs, B))
        res["curve"][B] = {"design_cover": round(cv, 3), "design_median_s": round(md, 1)}
        if chosen is None and cv >= R24["C1_COVER"] and md <= R24["C1_COST"]:
            chosen = B
    res["C1"] = {"B": chosen, "pass": chosen is not None}
    if chosen is not None:
        hc = cover(ev_h, secs, chosen)
        res["C2"] = {"holdout_cover": round(hc, 3), "pass": hc >= R24["C2_COVER"]}
        xs = added(rec, c_h, secs, chosen)
        c3 = {}
        for seed in R24["seeds"]["fixed"] + R24["seeds"]["fresh"]:
            rng = random.Random(seed)
            meds = sorted(median([rng.choice(xs) for _ in xs]) for _ in range(R24["BOOT"])) if xs else [0.0]
            c3[seed] = round(meds[int(0.9 * (len(meds) - 1))], 1)
        res["C3"] = {"median_s": round(median(xs), 1), "upper90_by_seed": c3,
                     "pass": all(v <= R24["C3_COST"] for v in c3.values())}
    c4 = {}
    for h, t in CULPRITS.items():
        paths = [p for p in git("show", "--name-only", "--format=", h).split() if p]
        g_run, g_named = select(rec, paths, secs, chosen if chosen is not None else 0)
        r_run, r_named = select(EMPTY, paths, secs, chosen if chosen is not None else 0)
        c4[h] = {"test": t, "green": "RUN" if t in g_run else ("NAMED" if t in g_named else "MISSED"),
                 "red": "RUN" if t in r_run else ("NAMED" if t in r_named else "MISSED")}
    res["C4"] = {"by_commit": c4, "green_hits": sum(v["green"] != "MISSED" for v in c4.values()),
                 "red_hits": sum(v["red"] != "MISSED" for v in c4.values())}
    res["C4"]["pass"] = res["C4"]["green_hits"] == 4 and res["C4"]["red_hits"] == 0
    twin = [p for p in git("ls-files", "research").split() if p.endswith(".md")]
    tw = sum(len(rec.readers([p])) for p in twin)
    res["C5"] = {"paths": len(twin), "tests_added": tw, "pass": tw == 0}
    res["verdict"] = "GREEN" if all(res.get(k, {}).get("pass") for k in ("C1", "C2", "C4", "C5")) else "RED"
    text = json.dumps(res, indent=1, sort_keys=True)
    print(text)
    if out_path:
        # CL-1661: the record goes through write_record, never over an existing record that says something else
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", out_path)
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
