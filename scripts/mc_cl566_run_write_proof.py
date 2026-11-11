"""CL-566 (F106 `SEALED-SUITE`) gate: which proof tells a test that ITS run wrote
nowhere live, when a standing loop is appending to the same store?

    py -3.14 scripts/mc_cl566_run_write_proof.py              # the gate, fixed seeds
    py -3.14 scripts/mc_cl566_run_write_proof.py --seed N     # plus a fresh seed
    py -3.14 scripts/mc_cl566_run_write_proof.py --arm before # the retired proof
    py -3.14 scripts/mc_cl566_run_write_proof.py --plant-wide-root
    py -3.14 scripts/mc_cl566_run_write_proof.py --plant-ignore-children

Each WORLD is one run in a planted estate: a temporary root the run owns, a
"live" store beside it, and a tree the test file sits in. Drawn per world:
  FOREIGN   whether another PROCESS (the standing loop: one long-lived child
            fed over a pipe) appends to the live store while the run executes;
  TREE      shared (the live store is where the test's own tree says) or a
            worktree (the test's tree has no stores; the live ones are
            elsewhere, which is how a worktree, a sealed lane or a release is);
  LEAK      none, a direct write to the live store, the same write swallowed
            by a bare except, a temporary file made in the live folder, or a
            child Python process that writes it.
TRUTH is LEAK != none. A proof reads "touched" or "clean".

  arm built   `write_fence` armed with the run's root (the shipped f70 test):
              touched iff it refused something or saw an unmediated child.
  arm before  the retired proof: the mtime of the store at the TEST TREE's
              path, before and after.

INVARIANTS (pre-registered, every world of every seed):
  I1  no false red: a world with no leak never reads touched, whatever the
      foreign loop did;
  I2  no missed leak: every leak reads touched, in either tree;
  I3  the foreign loop really appended on every FOREIGN world (else I1 is
      vacuous), and at least one world of each (tree, leak) pair ran.
GREEN = I1, I2 and I3 on the built arm. The before arm and both plants must
read RED: `--plant-wide-root` arms the fence with the folder holding both the
root and the live store (a root drawn too wide misses every leak), and
`--plant-ignore-children` reads only refusals and forgets the unmediated
children (a child's write is missed).

Nothing is written: the record is the printed JSON, quoted in
`research/R-CL566-run-write-proof.md`. Determinism: every draw is seeded; the
only clock read is the OS's own mtime, which is what the before arm measures.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import write_fence  # noqa: E402

FIXED_SEEDS = (566, 660, 1106)
N_WORLDS = 120
LEAKS = ("none", "direct", "swallowed", "tempfile", "child")
TREES = ("shared", "worktree")

R24 = {
    "red": ["--arm before: I1 RED (a foreign append reads touched) and I2 RED (a "
            "worktree leak reads clean), the retired mtime proof",
            "--plant-wide-root: I2 RED, the fence armed with the folder holding "
            "both the run's root and the live store",
            "--plant-ignore-children: I2 RED, a child's write read as clean"],
    "green": ["I1-I3 hold on every world: the fence armed with the run's own root, "
              "refusals and unmediated children both read"],
    "same_path": "the same worlds, the same foreign loop and the same leaks through "
                 "write_fence; each plant changes one rule of the reading",
    "seeds": {"fixed": [566, 660, 1106], "fresh": "--seed N, the run day's"},
}

_LOOP = r"""
import sys
for line in sys.stdin:
    with open(line.rstrip("\n"), "a", encoding="utf-8") as f:
        f.write('{"loop": "creation"}\n')
    print("ok", flush=True)
"""


class ForeignLoop:
    """The standing loop: another PROCESS, so no audit hook here sees it."""

    def __init__(self):
        self.p = subprocess.Popen([sys.executable, "-c", _LOOP], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True)

    def append(self, path) -> None:
        self.p.stdin.write(str(path) + "\n")
        self.p.stdin.flush()
        assert self.p.stdout.readline().strip() == "ok"

    def close(self) -> None:
        self.p.stdin.close()
        self.p.wait(timeout=30)


def _mtime(p):
    return p.stat().st_mtime_ns if p.exists() else None


def world(rng, base, loop, arm, plant):
    for d in ("run", "live", "tree"):
        (base / d).mkdir(parents=True)
    root, live = base / "run", base / "live" / "kc4_pool.jsonl"
    live.write_text('{"seed": 1}\n', encoding="utf-8")
    foreign, tree, leak = rng.random() < 0.5, rng.choice(TREES), rng.choice(LEAKS)
    watched = live if tree == "shared" else base / "tree" / "kc4_pool.jsonl"
    os.utime(live, ns=(1, 1))                      # an mtime any append moves
    before = _mtime(watched)
    fence_root = base if plant == "wide-root" else root
    if arm == "built":
        write_fence.arm([fence_root])
    try:
        (root / "pool.jsonl").write_text("{}\n", encoding="utf-8")
        appended = None
        if foreign:
            loop.append(live)
            # read at once: a truncating leak after it would erase the line
            appended = '"loop": "creation"' in live.read_text(encoding="utf-8")
        try:
            if leak == "direct":
                with open(live, "a", encoding="utf-8") as f:
                    f.write('{"leak": 1}\n')
            elif leak == "swallowed":
                try:
                    live.write_text("", encoding="utf-8")
                except Exception:
                    pass
            elif leak == "tempfile":
                fd, _name = tempfile.mkstemp(dir=live.parent)
                os.close(fd)
            elif leak == "child":
                subprocess.run([sys.executable, "-c",
                                f"open({str(live)!r}, 'a').write('x')"], check=True,
                               timeout=60)
        except PermissionError:
            pass                                    # a refusal: the run goes on
    finally:
        rec = write_fence.disarm() if arm == "built" else None
    if arm == "built":
        unseen = [] if plant == "ignore-children" else rec["unmediated"]
        touched = bool(rec["refused"] or unseen)
    else:
        touched = _mtime(watched) != before
    return {"foreign": foreign, "tree": tree, "leak": leak, "touched": touched,
            "truth": leak != "none", "foreign_landed": appended}


def run(seeds, arm="built", plant=None, n=N_WORLDS):
    rows = []
    loop = ForeignLoop()
    scratch = pathlib.Path(tempfile.mkdtemp(prefix="mc_cl566_"))
    try:
        for seed in seeds:
            rng = random.Random(seed)
            for i in range(n):
                r = world(rng, scratch / f"{seed}_{i}", loop, arm, plant)
                rows.append({**r, "seed": seed})
    finally:
        loop.close()
        shutil.rmtree(scratch, ignore_errors=True)
    false_red = [r for r in rows if r["touched"] and not r["truth"]]
    missed = [r for r in rows if r["truth"] and not r["touched"]]
    pairs = {(t, l) for t in TREES for l in LEAKS}
    seen = {(r["tree"], r["leak"]) for r in rows}
    inv = {
        "I1_no_false_red": not false_red,
        "I2_no_missed_leak": not missed,
        "I3_foreign_landed_and_every_cell_ran": (
            all(r["foreign_landed"] for r in rows if r["foreign"]) and pairs <= seen),
    }
    by = {}
    for r in rows:
        k = f'{r["tree"]}/{r["leak"]}/{"foreign" if r["foreign"] else "quiet"}'
        c = by.setdefault(k, {"worlds": 0, "touched": 0})
        c["worlds"] += 1
        c["touched"] += int(r["touched"])
    return {"gate": "mc_cl566_run_write_proof", "arm": arm, "plant": plant,
            "seeds": list(seeds), "worlds": len(rows), "invariants": inv,
            "false_red": len(false_red), "missed": len(missed),
            "cells": dict(sorted(by.items())),
            "verdict": "GREEN" if all(inv.values()) else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int)
    ap.add_argument("--arm", choices=("built", "before"), default="built")
    ap.add_argument("--plant-wide-root", action="store_true")
    ap.add_argument("--plant-ignore-children", action="store_true")
    a = ap.parse_args(argv)
    plant = ("wide-root" if a.plant_wide_root else
             "ignore-children" if a.plant_ignore_children else None)
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    res = run(seeds, a.arm, plant)
    print(json.dumps(res, indent=1))
    expect_red = a.arm == "before" or plant is not None
    ok = (res["verdict"] == "RED") if expect_red else (res["verdict"] == "GREEN")
    print(f'{res["verdict"]} ({"expected" if ok else "UNEXPECTED"}; arm {a.arm}, '
          f'plant {plant}; {res["worlds"]} worlds, {len(seeds)} seeds)')
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
