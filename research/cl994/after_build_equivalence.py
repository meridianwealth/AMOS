"""CL-994 after the build: is the SHIPPED `read_pool` the pre-registered R2?

The gate (`scripts/mc_cl994_nested_count.py`, ddcf5ad4) builds R2 as a wrapper over
the shipped reader, which was O0 when it ran. After the build the shipped reader
carries R2's terms itself, so the wrapper counts them twice and `--after-build`
reads I2/I3 RED by construction. This script answers the question the re-run was
for, without editing the gate: it loads O0 from the build's base commit (cfc55ab7)
into a module of its own, points the gate's R2 at it, and asserts on every world of
the three seeds that the shipped reader's count and its three nested fields equal
the gate's R2. It also runs the gate's I6 writer leg on the built code. READ ONLY.

    py -3.14 research/cl994/after_build_equivalence.py
"""
from __future__ import annotations

import importlib.util
import json
import random
import subprocess
import sys
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_cl994_nested_count as gate  # noqa: E402
from adaptive_apex.research import pool_deflation as shipped  # noqa: E402

BASE = "cfc55ab7"
SEEDS = (994, 20261202, 474876493)


def _o0():
    src = subprocess.run(["git", "show", f"{BASE}:adaptive_apex/research/pool_deflation.py"],
                         cwd=REPO, capture_output=True, check=True).stdout.decode("utf-8")
    mod = types.ModuleType("pool_deflation_o0")
    sys.modules["pool_deflation_o0"] = mod     # dataclasses read the module
    exec(compile(src, "pool_deflation_o0", "exec"), mod.__dict__)
    return mod


def main():
    o0 = _o0()
    gate.pd = o0                      # the gate's R2 = O0 at the base + its terms
    mism, worlds = [], 0
    for seed in SEEDS:
        rng = random.Random(seed)
        for wi in range(gate.WORLDS):
            q = gate.GRID_Q[wi % 3]
            v = gate.GRID_V[(wi // 3) % 3]
            u = gate.GRID_U[(wi // 9) % 2]
            pool, looks = gate.build_world(rng, q, v, u)
            trials = pool + looks
            for as_of in gate.AS_OFS:
                n_r2, rec = gate.read_r2(trials, as_of=as_of)
                r = shipped.read_pool(trials, as_of=as_of, interval="1d")
                got = (r.effective_trials, r.nested_looks, r.nested_cells_added,
                       r.nested_non_flat)
                want = (n_r2, rec["nested_looks"], rec["nested_cells_added"],
                        rec["nested_non_flat"])
                if got != want:
                    mism.append([seed, wi, as_of, got, want])
            worlds += 1
    gate.pd = shipped
    wl = gate.writer_leg()
    out = {"base": BASE, "worlds": worlds, "readings": worlds * len(gate.AS_OFS),
           "mismatches": len(mism), "examples": mism[:5], "writer_leg": wl,
           "i6_writer_green": all(v["nested_w_form"] == w for w, v in wl.items()),
           "gates_false": all(v["gates"] is False for v in wl.values())}
    print(json.dumps(out, indent=1))
    return 0 if not mism and out["i6_writer_green"] and out["gates_false"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
