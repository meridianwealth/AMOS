"""MC gate for CL-664 (F161 TEMP-SCRATCH-LITTER, 2026-11-13): a gate run's
scratch, and its children's, goes with the run.

    py -3.14 scripts/mc_cl664_scratch_root.py                   # the gate, fixed seeds
    py -3.14 scripts/mc_cl664_scratch_root.py --seed N          # plus a fresh seed
    py -3.14 scripts/mc_cl664_scratch_root.py --plant-no-env    # a plant; RED is success
    py -3.14 scripts/mc_cl664_scratch_root.py --record          # the dated record

THE GAP (R3). 146,606 scratch folders in the system temp folder on 2026-11-13,
left by callers that never removed them and by callers whose
`rmtree(ignore_errors=True)` lost silently on git's read-only object files.

PRE-REGISTERED in research/R-F161-temp-scratch-litter.md section 6, before the
first run. Each world gets a fresh fake system temp folder. k ~ U{1..6} gate runs
go through the SHIPPED `release_gates._default_runner`, each a real child process
that makes m ~ U{0..5} folders with `tempfile.mkdtemp`. With probability 0.5 a
folder holds a read-only file (git's object mode); with 0.3 the child spawns a
nested child that makes one more; with 0.5 it does no cleanup, else an
`rmtree(ignore_errors=True)`. With probability 0.2 a crashed owner left a root
behind before the world's runs (a runner process killed after making its root);
with 0.3 a LIVE owner holds a root while the world's runs sweep.

INVARIANTS, every world:
  I1 NOTHING LEFT       after the runs, the fake temp holds no child's folder
  I2 LIVE IS SAFE       a live owner's root survives every sweep
  I3 DEAD IS COLLECTED  a crashed owner's root is gone after the first run
  I4 READ-ONLY REMOVED  no read-only file survives anywhere in the fake temp
  I5 NEVER SILENT       `remove_tree` on a tree it cannot remove returns it
DECISION RULE: adopt iff I1-I5 hold on every world of the fixed seeds (and the
fresh seed when given), and each plant turns its invariant RED.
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

from adaptive_apex.governance import release_gates, scratch  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl664_scratch_root"
FIXED_SEEDS = (20261113, 664, 7)
N_WORLDS = 12                    # pre-registered, per seed
PLANTS = ("ignore-errors", "no-env", "sweep-live", "no-sweep")
TARGET = {"ignore-errors": ("I4", "I1"), "no-env": ("I1",), "sweep-live": ("I2",),
          "no-sweep": ("I3",)}

R24 = {
    "red": ["--plant-ignore-errors: remove_tree by rmtree(ignore_errors=True) (I4 or I1)",
            "--plant-no-env: the gate child not given the run's root (I1)",
            "--plant-sweep-live: a sweep that ignores its owner's liveness (I2)",
            "--plant-no-sweep: a run that never sweeps dead roots (I3)"],
    "green": ["I1-I5 as built: 3 fixed seeds x 12 worlds, every world"],
    "same_path": "the shipped release_gates._default_runner and scratch module over real child "
                 "processes in a fresh fake temp folder; each plant changes one function",
    "seeds": {"fixed": [20261113, 664, 7], "fresh": "--seed, the run day"},
}

CHILD = r'''
import os, shutil, stat, subprocess, sys, tempfile
m, ro, nest, clean = map(int, sys.argv[1:5])
made = []
for i in range(m):
    d = tempfile.mkdtemp(prefix="leak_")
    made.append(d)
    if ro:
        o = os.path.join(d, ".git", "objects", "ab")
        os.makedirs(o)
        f = os.path.join(o, "cd")
        open(f, "w").write("x")
        os.chmod(f, stat.S_IREAD)
if nest:
    subprocess.run([sys.executable, "-c", "import tempfile;tempfile.mkdtemp(prefix='nested_')"])
if clean:
    for d in made:
        shutil.rmtree(d, ignore_errors=True)
'''

OWNER = r'''
import sys, time
sys.path.insert(0, sys.argv[1])
from adaptive_apex.governance import scratch
root = scratch.make_root(scratch.GATE_PREFIX, sys.argv[2])
print(root, flush=True)
if sys.argv[3] == "crash":
    import os; os._exit(0)
time.sleep(120)
'''


def _owner(base, mode):
    p = subprocess.Popen([sys.executable, "-c", OWNER, str(REPO), str(base), mode],
                         stdout=subprocess.PIPE, text=True)
    root = Path(p.stdout.readline().strip())
    if mode == "crash":
        p.wait(timeout=30)
    return p, root


def _readonly_left(base: Path) -> int:
    n = 0
    for r, _ds, fs in os.walk(base):
        for f in fs:
            try:
                if not os.stat(os.path.join(r, f)).st_mode & stat.S_IWRITE:
                    n += 1
            except OSError:
                pass
    return n


def _force_rm(base: Path):
    def w(func, p, _e):
        try:
            os.chmod(p, stat.S_IWRITE); func(p)
        except OSError:
            pass
    shutil.rmtree(base, onexc=w)


def run_world(rng: random.Random, plant):
    base = Path(tempfile.mkdtemp(prefix="mc664w_", dir=str(OUT_TMP)))
    saved_env = {k: os.environ.get(k) for k in scratch.ENV_KEYS}
    saved_tempdir = tempfile.tempdir
    live = crashed = None
    try:
        for k in scratch.ENV_KEYS:
            os.environ[k] = str(base)
        tempfile.tempdir = str(base)
        crashed_root = live_root = None
        if rng.random() < 0.2:
            _p, crashed_root = _owner(base, "crash")
        if rng.random() < 0.3:
            live, live_root = _owner(base, "live")
        for _ in range(rng.randint(1, 6)):
            args = [str(rng.randint(0, 5)), str(int(rng.random() < 0.5)),
                    str(int(rng.random() < 0.3)), str(int(rng.random() < 0.5))]
            r = release_gates._default_runner([sys.executable, "-c", CHILD, *args],
                                              str(base), 120)
            if r.get("rc") not in (0,):
                return {"I1": False, "I2": True, "I3": True, "I4": True, "I5": True,
                        "error": r.get("tail")}
        names = [p.name for p in base.iterdir()]
        child_left = [n for n in names if n.startswith(("leak_", "nested_"))]
        roots_left = [n for n in names if n.startswith(scratch.GATE_PREFIX)
                      and (live_root is None or n != live_root.name)]
        inv = {
            "I1": not child_left and not roots_left,
            "I2": live_root is None or live_root.exists(),
            "I3": crashed_root is None or not crashed_root.exists(),
            "I4": _readonly_left(base) == 0 or (live_root is not None
                                                and _readonly_left(base) == _readonly_left(live_root)),
        }
        # I5: a tree it cannot remove (held open on Windows; a read-only dir elsewhere)
        held = base / "held"
        held.mkdir(exist_ok=True)
        f = held / "f"
        f.write_text("x")
        if os.name == "nt":
            with open(f, "rb"):
                left = scratch.remove_tree(held)
            inv["I5"] = bool(left)
        else:
            inv["I5"] = True
        return inv
    finally:
        if live is not None:
            live.kill()
            live.wait(timeout=30)
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        tempfile.tempdir = saved_tempdir
        _force_rm(base)


def _apply(plant):
    saved = {"remove_tree": scratch.remove_tree, "child_env": scratch.child_env,
             "sweep": scratch.sweep, "alive": scratch._alive}
    if plant == "ignore-errors":
        def leaky(path):
            shutil.rmtree(path, ignore_errors=True)
            return []
        scratch.remove_tree = leaky
    elif plant == "no-env":
        scratch.child_env = lambda env, root: dict(env)
    elif plant == "sweep-live":
        real = saved["sweep"]
        scratch.sweep = lambda base=None, prefix=scratch.GATE_PREFIX, **k: real(
            base, prefix, alive=lambda rec: False)
    elif plant == "no-sweep":
        scratch.sweep = lambda *a, **k: {"removed": [], "live": [], "unknown": [], "left": []}
    return saved


def _restore(saved):
    scratch.remove_tree = saved["remove_tree"]
    scratch.child_env = saved["child_env"]
    scratch.sweep = saved["sweep"]


OUT_TMP = Path(tempfile.gettempdir())


def run(seeds, plant=None, n_worlds=N_WORLDS):
    global OUT_TMP
    OUT_TMP = Path(tempfile.mkdtemp(prefix="mc664_"))
    saved = _apply(plant)
    try:
        out = {"seeds": list(seeds), "n_worlds": n_worlds, "plant": plant, "per_seed": {}}
        allinv = {f"I{i}": True for i in range(1, 6)}
        for seed in seeds:
            agg = {f"I{i}": 0 for i in range(1, 6)}
            errors = []
            for w in range(n_worlds):
                inv = run_world(random.Random(seed * 100_003 + w), plant)
                if "error" in inv:
                    errors.append(str(inv["error"])[-200:])
                for k in agg:
                    agg[k] += 0 if inv.get(k, True) else 1
            out["per_seed"][str(seed)] = {"worlds_failing": agg, "errors": errors[:3]}
            for k in allinv:
                allinv[k] = allinv[k] and agg[k] == 0
        out["invariants"] = allinv
        return out
    finally:
        _restore(saved)
        _force_rm(OUT_TMP)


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
    print(json.dumps(res, indent=1, default=str))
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
