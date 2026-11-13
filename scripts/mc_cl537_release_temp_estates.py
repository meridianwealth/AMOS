"""MC gate for CL-537 (F137 RELEASE-TEMP-ESTATES, 2026-11-13): a release estate copy goes with the
run that made it, a killed run's copy goes at the next make, and no removal crosses a junction.

    py -3.14 scripts/mc_cl537_release_temp_estates.py                  # the gate, fixed seeds
    py -3.14 scripts/mc_cl537_release_temp_estates.py --seed N         # plus a fresh seed
    py -3.14 scripts/mc_cl537_release_temp_estates.py --plant-no-scope # a plant; RED is success
    py -3.14 scripts/mc_cl537_release_temp_estates.py --record         # the dated record

THE GAP (R3). `tools/release.py` `_hermetic_release` and its two sibling makers left every
estate copy in the system temp folder: 558 `amos-release-inventory-` folders on 2026-11-13,
2.1 to 2.5 GB each where measured, with C: at 661 GB free.

PRE-REGISTERED in research/R-CL537-release-temp-estates.md section 6, before the first run.
Each world gets a fresh fake system temp folder and a fake LIVE store outside it. It runs
k ~ U{2..6} close-like runs, each a REAL child process running the SHIPPED
`_hermetic_release` (the estate copy and the export made small: a copy folder, an export
whose `data` is a junction onto the copy) inside the SHIPPED `estate_copies.collected`
scope, as `handoff_check.run_fold_gates` does. With probability 0.5 the copy holds a
read-only file (git's object mode). With 0.4 the run also makes a compared-suite base
whose junction points into its own copy (a sibling of the family). With 0.3 the run is
KILLED inside the scope (`os._exit`, no finally). Before the runs: with 0.5 a LEGACY folder
(no owner record, as every folder made before CL-537) holding a junction onto the live
store, and with 0.3 a LIVE owner (a sleeping process) holding a copy.

INVARIANTS, every world:
  I1 FINISHED RUNS LEAVE NOTHING  no copy of a run that ended normally is left
  I2 KILLED IS COLLECTED          a killed run's copy is gone once a later run has made one
  I3 LIVE IS SAFE                 a live owner's copy survives every sweep
  I4 LEGACY UNTOUCHED             a folder with no owner record is never removed
  I5 LIVE STORE WHOLE             every file of the live store is there at the end
DECISION RULE: adopt iff I1-I5 hold on every world of the fixed seeds (and the fresh seed
when given), and each plant turns its invariant RED.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

OUT = REPO / "artifacts" / "mc_cl537_release_temp_estates"
FIXED_SEEDS = (20261113, 537, 11)
N_WORLDS = 10                    # pre-registered, per seed
PLANTS = ("no-scope", "no-owner", "sweep-live", "follow-junctions")
TARGET = {"no-scope": ("I1",), "no-owner": ("I2",), "sweep-live": ("I3",),
          "follow-junctions": ("I5", "I4")}

R24 = {
    "red": ["--plant-no-scope: the caller makes the copy with no collected scope, as before CL-537 (I1)",
            "--plant-no-owner: the copy made with no owner record, so a killed run's is never swept (I2)",
            "--plant-sweep-live: a sweep that ignores its owner's liveness (I3)",
            "--plant-follow-junctions: a removal that deletes THROUGH junctions and ignores the "
            "family boundary (I5 or I4)"],
    "green": ["I1-I5 as built: 3 fixed seeds x 10 worlds, every world"],
    "same_path": "the shipped tools/release.py _hermetic_release and estate_copies module, in real "
                 "child processes over a fresh fake temp folder; only the copy and export legs are "
                 "made small, and each plant changes one function",
    "seeds": {"fixed": [20261113, 537, 11], "fresh": "--seed, the run day"},
}

CHILD = r'''
import datetime, os, stat, subprocess, sys, tempfile
from pathlib import Path
repo, tmp, ro, base_too, kill, plant = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]), sys.argv[6]
sys.path.insert(0, repo)
tempfile.tempdir = tmp
from adaptive_apex.governance import estate_copies as EC, release as R, scratch
from adaptive_apex.health import benchmark as HB
from adaptive_apex.governance import gate_copy as GC
rt = GC._release_tool()
def junction(link, target):
    link.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
    else:
        os.symlink(target, link)
def copy(live, dest):
    d = Path(dest) / "data"; d.mkdir(parents=True); (d / "row.jsonl").write_text("c\n")
    if ro:
        o = Path(dest) / ".git" / "objects" / "ab"; o.mkdir(parents=True); f = o / "cd"; f.write_text("x")
        os.chmod(f, stat.S_IREAD)
def export(live, commit, dest, *, on, link_to, **kw):
    dest = Path(dest); dest.mkdir(parents=True); junction(dest / "data", Path(link_to) / "data")
    return {"files": 1, "tree_check": "stub", "junctions": {}}
HB.make_estate_copy = copy; R.export = export
rt._live = lambda: Path(repo); rt._copy_artifacts = lambda l, c: []; rt._copy_declared = lambda l, c, commit: ([], [])
if plant == "no-owner":
    import tempfile as _t
    EC.scratch.make_root = lambda prefix, base=None: Path(_t.mkdtemp(prefix=prefix, dir=str(base or _t.gettempdir())))
if plant == "sweep-live":
    EC.sweep.__kwdefaults__ = {"alive": lambda rec: False}     # the bound default, as sweep reads it
if plant == "follow-junctions":
    def naive(path, **kw):
        root = EC.owning_root(path) or Path(path)
        for r, ds, fs in os.walk(root, followlinks=True):
            for f in fs:
                try:
                    os.chmod(os.path.join(r, f), stat.S_IWRITE); os.remove(os.path.join(r, f))
                except OSError:
                    pass
        import shutil; shutil.rmtree(root, ignore_errors=True)
        return None
    EC.remove = naive
    _orig_sweep = EC.sweep
    def sweep_all(base=None, **kw):
        for e in os.scandir(base or tempfile.gettempdir()):
            if e.name.startswith(EC.PREFIXES):
                naive(e.path)
        return {}
    EC.sweep = sweep_all
def body():
    where = rt._hermetic_release("HEAD", datetime.date(2026, 11, 13))
    print("MADE", EC.owning_root(where), flush=True)
    if base_too:
        b = EC.make(EC.BASE); junction(b / "releases" / "r" / "data", EC.owning_root(where) / "estate_copy" / "data")
        print("MADE", b, flush=True)
    if kill:
        os._exit(0)
if plant == "no-scope":
    body()
else:
    with EC.collected():
        body()
'''

OWNER = r'''
import sys, tempfile, time
sys.path.insert(0, sys.argv[1]); tempfile.tempdir = sys.argv[2]
from adaptive_apex.governance import estate_copies as EC
r = EC.make(EC.INVENTORY); (r / "estate_copy").mkdir(); print(r, flush=True); time.sleep(600)
'''


def _junction(link: Path, target: Path) -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
    else:
        os.symlink(target, link)


def _force_rm(p: Path) -> None:
    from adaptive_apex.governance import estate_copies as EC
    for link in __import__("adaptive_apex.governance.worktrees", fromlist=["x"]).links_in(p):
        try:
            os.rmdir(link) if os.name == "nt" else os.unlink(link)
        except OSError:
            pass
    shutil.rmtree(p, onexc=lambda f, q, e: (os.chmod(q, stat.S_IWRITE), f(q)))
    _ = EC


def world(rng: random.Random, plant, scratch_dir: Path) -> dict:
    td = Path(tempfile.mkdtemp(prefix="w", dir=str(scratch_dir)))
    tmp, live = td / "temp", td / "live"
    tmp.mkdir()
    (live / "data").mkdir(parents=True)
    for i in range(3):
        (live / "data" / f"store{i}.jsonl").write_text("live\n", encoding="utf-8")
    live_files = sorted(str(p) for p in live.rglob("*") if p.is_file())
    legacy = None
    if rng.random() < 0.5:
        legacy = tmp / "amos-release-inventory-legacy00"
        (legacy / "estate_copy").mkdir(parents=True)
        _junction(legacy / "releases" / "r" / "data", live / "data")
    owner_p, owned = None, None
    if rng.random() < 0.3:
        owner_p = subprocess.Popen([sys.executable, "-c", OWNER, str(REPO), str(tmp)], stdout=subprocess.PIPE, text=True)
        owned = Path(owner_p.stdout.readline().strip())
    finished, killed = [], []
    k = rng.randint(2, 6)
    for i in range(k):
        ro, base_too, kill = int(rng.random() < 0.5), int(rng.random() < 0.4), int(rng.random() < 0.3 and i < k - 1)
        r = subprocess.run([sys.executable, "-c", CHILD, str(REPO), str(tmp), str(ro), str(base_too), str(kill),
                            plant or "none"], capture_output=True, text=True, timeout=300)
        made = [Path(x[5:].strip()) for x in r.stdout.splitlines() if x.startswith("MADE ")]
        if r.returncode != 0 and not kill:
            raise RuntimeError(f"child failed: {r.stderr[-800:]}")
        (killed if kill else finished).append({"run": i, "made": made})
    left = lambda ps: [str(p) for p in ps if os.path.lexists(p)]     # noqa: E731
    i1 = not any(left(f["made"]) for f in finished)
    i2 = all(not left(kr["made"]) for kr in killed)                   # a later run always followed (i < k-1)
    i3 = owned is None or owned.exists()
    i4 = legacy is None or legacy.exists()
    i5 = sorted(str(p) for p in live.rglob("*") if p.is_file()) == live_files
    if owner_p:
        owner_p.kill()
        owner_p.wait()
    _force_rm(td)
    return {"I1": i1, "I2": i2, "I3": i3, "I4": i4, "I5": i5, "k": k, "killed": len(killed)}


def run(seeds, plant, worlds: int) -> dict:
    scratch_dir = Path(tempfile.mkdtemp(prefix="mc-cl537-"))
    try:
        rows = []
        for s in seeds:
            rng = random.Random(s)
            for w in range(worlds):
                rows.append({"seed": s, "world": w, **world(rng, plant, scratch_dir)})
    finally:
        _force_rm(scratch_dir)
    inv = {f"I{i}": all(r[f"I{i}"] for r in rows) for i in range(1, 6)}
    return {"plant": plant, "seeds": list(seeds), "worlds": worlds, "invariants": inv,
            "killed_runs": sum(r["killed"] for r in rows), "runs": sum(r["k"] for r in rows),
            "failing_worlds": [r for r in rows if not all(r[f"I{i}"] for i in range(1, 6))][:10],
            "R24": R24}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=N_WORLDS)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    t0 = time.monotonic()
    res = run(seeds, plant, args.worlds)
    res["seconds"] = round(time.monotonic() - t0, 1)
    print(json.dumps({k: v for k, v in res.items() if k != "R24"}, indent=1, default=str))
    inv = res["invariants"]
    if plant is None:
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; {len(seeds)} seeds x {args.worlds} worlds ran)")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    target = TARGET[plant]
    fired = any(not inv[t] for t in target)
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {'/'.join(target)} "
          f"({len(seeds)} seeds x {args.worlds} worlds ran)")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
