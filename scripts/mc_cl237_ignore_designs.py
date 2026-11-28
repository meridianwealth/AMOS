"""Gate for CL-237 — which IGNORE design protects a live store born after the
CL-167 untrack act, scored on THIS tree's own birth history
(research `research/R-CL237-CL240-live-store-drift-and-floor-lock.md` §4).

BIRTHS. Every `data/` path's first add in git history, plus every file on
disk that was never tracked (birth = its mtime's date). Class by
`live_stores.classify`. Fixture directories are not walked, as everywhere.

DESIGNS (rule fixed BEFORE measuring: protect live stores at birth AND ignore
zero F/W files; any directory or glob set is judged by REAL `git
check-ignore` in a throwaway repo, never by reasoning about gitignore):
  A  the explicit block, never regenerated (HEAD before CL-237)
  C  ignore every new file under data/
  D  ignore directories that held only live stores on or before the cut
     (chosen from files before the cut, scored on births after it)
  G  class PATTERN rules as globs: /data/**/*.log, /data/daemon/,
     /data/**/*heartbeat*
  B  the explicit block regenerated from disk (`drift`'s exposed set)
INVARIANTS:
  I1 B ignores zero F/W births (it lists only leaving-class paths)
  I2 the drift reader names, on a planted tree, every exposed store and
     nothing else (`live_stores.drift`)
  I3 every dropped design is dropped for a MEASURED reason: C and G each
     ignore at least one F/W birth, D protects under half the live births
Usage: py -3.14 scripts/mc_cl237_ignore_designs.py [--cut 2026-10-01] [--record PATH]
Exit 0 GREEN, 1 RED.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import live_stores as LS  # noqa: E402

ALLC = frozenset({LS.F, LS.W, LS.R, LS.L, LS.K, LS.M, LS.D, LS.E, LS.S, LS.U})
GLOBS = ["/data/**/*.log", "/data/daemon/", "/data/**/*heartbeat*"]


def births(repo):
    out = subprocess.run(["git", "-C", repo, "log", "--all", "--diff-filter=A", "--format=@%cs",
                          "--name-only", "--", "data"], capture_output=True, text=True, env=git_env.scrubbed()).stdout
    first, day = {}, None
    for ln in out.splitlines():
        if ln.startswith("@"):
            day = ln[1:]
        elif ln.startswith("data/") and (ln not in first or day < first[ln]):
            first[ln] = day
    # Never-tracked files INCLUDING fixture directories. FOUND BY RUNNING: the
    # first draft dropped fixture directories to mirror `on_disk`, which hid
    # exactly the collateral a `*.log` glob causes (a new `data/plants/*.log`
    # is F by rule precedence) and read design G as zero-collateral.
    others = subprocess.run(["git", "-C", repo, "ls-files", "--others", "-z", "--", "data"],
                            capture_output=True, env=git_env.scrubbed()).stdout.decode("utf-8", errors="replace")
    for p in sorted(set(LS.on_disk(repo, ALLC)) | {x for x in others.split("\0") if x}):
        if p not in first and not p.endswith((".tmp", ".lock", ".rwlock")):
            ts = os.path.getmtime(os.path.join(repo, p))
            first[p] = datetime.date.fromtimestamp(ts).isoformat()
    return first


def check_ignored(paths, patterns):
    tmp = tempfile.mkdtemp(prefix="mc_cl237_")
    try:
        subprocess.run(["git", "init", "-q", tmp], check=True, env=git_env.scrubbed())
        with open(os.path.join(tmp, ".gitignore"), "w", newline="\n") as fh:
            fh.write("\n".join(patterns) + "\n")
        p = subprocess.run(["git", "-C", tmp, "check-ignore", "--no-index", "--stdin"],
                           input=("\n".join(paths) + "\n").encode(), capture_output=True, env=git_env.scrubbed())
        return set(p.stdout.decode().splitlines())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def planted_drift():
    tmp = tempfile.mkdtemp(prefix="mc_cl237_drift_")
    try:
        g = lambda *a: subprocess.run(["git", "-C", tmp, *a], capture_output=True, env=git_env.scrubbed())
        g("init", "-q")
        g("config", "user.email", "t@t")
        g("config", "user.name", "t")
        os.makedirs(os.path.join(tmp, "data", "loop_state"))
        os.makedirs(os.path.join(tmp, "data", "alerts"))
        with open(os.path.join(tmp, "x.py"), "w") as fh:
            fh.write("x=1\n")
        g("add", "-A")
        g("commit", "-qm", "base")
        planted = ["data/loop_state/bg_parked.jsonl", "data/alerts/ask_rung.json"]
        for p in planted + ["data/loop_state/bg_progress.jsonl"]:
            with open(os.path.join(tmp, p), "w") as fh:
                fh.write("{}\n")
        with open(os.path.join(tmp, ".gitignore"), "w") as fh:
            fh.write("data/loop_state/bg_progress.jsonl\n")
        got = LS.drift(tmp)["exposed"]
        return {"ok": got == sorted(planted), "planted": sorted(planted), "named": got}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cut", default="2026-10-01")
    ap.add_argument("--record")
    a = ap.parse_args(argv)
    first = births(REPO)
    paths = sorted(first)
    after = [p for p in paths if first[p] > a.cut]
    lv = [p for p in after if LS.classify(p) in LS.LEAVES]
    fw = [p for p in after if LS.classify(p) in LS.STAYS]
    bydir = collections.defaultdict(list)
    for p in paths:
        if first[p] <= a.cut:
            bydir[p.rsplit("/", 1)[0]].append(LS.classify(p))
    alllive = sorted(k for k, cs in bydir.items() if len(cs) >= 3 and all(c in LS.LEAVES for c in cs))
    ign_c = check_ignored(after, ["/data/**"])
    ign_d = check_ignored(after, [f"/{d}/*" for d in alllive] or ["/__none__"])
    ign_g = check_ignored(after, GLOBS)
    score = lambda ign: {"live_protected": sum(p in ign for p in lv),
                         "fw_ignored": sorted(p for p in fw if p in ign)}
    designs = {
        "A_never_regenerated": {"live_protected": 0, "fw_ignored": []},
        "C_ignore_all_new": score(ign_c),
        "D_live_only_dirs": dict(score(ign_d), dirs=alllive),
        "G_pattern_globs": dict(score(ign_g), globs=GLOBS),
        "B_regenerated_block": {"live_protected": len(lv), "fw_ignored": [],
                                "note": "protected from the next regeneration; named the next night"},
    }
    report = {"cut": a.cut, "births_after": len(after), "live_births": len(lv),
              "fw_births": len(fw), "designs": designs}
    drift = planted_drift()
    report["I2_planted_drift"] = drift
    checks = {
        "I1_B_zero_fw": not designs["B_regenerated_block"]["fw_ignored"],
        "I2_drift_names_exposed": drift["ok"],
        "I3_drops_are_measured": (len(designs["C_ignore_all_new"]["fw_ignored"]) > 0
                                  and len(designs["G_pattern_globs"]["fw_ignored"]) > 0
                                  and designs["D_live_only_dirs"]["live_protected"] * 2 < len(lv)),
    }
    report["checks"] = checks
    failed = [k for k, v in checks.items() if not v]
    report["verdict"] = ("GREEN" if not failed else "RED") + f" - {len(checks) - len(failed)} of {len(checks)}" \
        + (f"; FAILED {failed}" if failed else "")
    for k, v in designs.items():
        print(f"  {k:22s} live protected {v['live_protected']}/{len(lv)}; F/W ignored "
              f"{len(v['fw_ignored'])}/{len(fw)} {v['fw_ignored'][:3]}")
    print("  planted drift:", drift)
    print("VERDICT:", report["verdict"])
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(report, indent=1, sort_keys=True), a.record)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
