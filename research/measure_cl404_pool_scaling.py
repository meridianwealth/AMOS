"""F118 / cl404 growth: world throughput against pool size, the gate's own run_world and spawn pool.

    py -3.14 research/measure_cl404_pool_scaling.py [--worlds 28] [--sizes 1 4 14]
Prints, per pool size, wall seconds and the mean seconds one world took inside its worker."""
import argparse
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def timed(arm, seed, w):
    import mc_cl404_receipt_chain_anchor as G
    t0 = time.perf_counter()
    G.run_world(arm, seed, w)
    return time.perf_counter() - t0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=28)
    ap.add_argument("--sizes", type=int, nargs="+", default=[1, 4, 14])
    a = ap.parse_args()
    tasks = [("H", 20261027, w) for w in range(a.worlds)]
    for n in a.sizes:
        t0 = time.perf_counter()
        with mp.get_context("spawn").Pool(n) as pool:
            per = pool.starmap(timed, tasks, chunksize=1)
        wall = time.perf_counter() - t0
        print(json.dumps({"pool": n, "worlds": a.worlds, "wall_s": round(wall, 1),
                          "mean_world_s": round(sum(per) / len(per), 2),
                          "throughput_worlds_per_s": round(a.worlds / wall, 3)}), flush=True)
