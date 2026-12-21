"""CL-1470: section B of scripts/mc_cl409_g4_intraday.py for one seed, printing each k's B-END and B-HOLD counts.

    py -3.14 research/cl1470/b_seed_driver.py [ROOT] [SEED] [WORLDS]
ROOT is a tree holding the gate (default: this repository). Research only; writes nothing.
"""
import importlib.util
import json
import os
import sys

root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 4090
worlds = int(sys.argv[3]) if len(sys.argv) > 3 else 200
sys.path.insert(0, root)
spec = importlib.util.spec_from_file_location("g", os.path.join(root, "scripts", "mc_cl409_g4_intraday.py"))
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
r = g.run_b_seed(seed, worlds)
out = {"root": root, "seed": seed, "worlds": worlds, "hashseed": os.environ.get("PYTHONHASHSEED")}
for k in g.B_KS:
    for a in ("B-END", "B-HOLD"):
        v = r["by_k"][k][a]
        out[f"k{k}|{a}"] = [v["permissive"], v["scored"], v["rate"]]
print(json.dumps(out))
