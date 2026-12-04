"""F118 / cl404 growth: time and profile run_world in ONE process, per arm, over a few worlds.

    py -3.14 research/measure_cl404_world_profile.py [--worlds 4] [--profile]
Prints per-arm seconds per world and, with --profile, the top cumulative functions."""
import argparse
import cProfile
import io
import json
import pstats
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import mc_cl404_receipt_chain_anchor as G  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--worlds", type=int, default=4)
ap.add_argument("--profile", action="store_true")
a = ap.parse_args()
pr = cProfile.Profile() if a.profile else None
out = {}
for arm in G.ARMS:
    t0 = time.perf_counter()
    if pr:
        pr.enable()
    for w in range(a.worlds):
        G.run_world(arm, G.FIXED_SEEDS[0], w)
    if pr:
        pr.disable()
    out[arm] = round((time.perf_counter() - t0) / a.worlds, 3)
print(json.dumps({"s_per_world": out, "workers": G.WORKERS, "steps": G.STEPS}))
if pr:
    s = io.StringIO()
    pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(30)
    print(s.getvalue())
