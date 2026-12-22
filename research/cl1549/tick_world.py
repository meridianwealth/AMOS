"""CL-1549: a tick-grid world for misplaced_prints. A fat-tailed intraday walk ROUNDED to a
tick (what a real print is), a split of factor f at session start bj, the pre-split bars
scaled by f (px is ALREADY adjusted, as misplaced_prints receives it). Twin pairs:
  none   nothing stale: every deletion is a real bar lost
  stale  the last pre-split print repeated as the last bar of bj's session (VWDRY.US shape)
Counts deletions per variant (head, A) from research/cl1549/proto.py. Read-only.
  py -3.14 research/cl1549/tick_world.py --seed 1 [--worlds 400]
"""
from __future__ import annotations
import argparse, datetime as dt, json, math, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "research" / "cl1549"))
from adaptive_apex.series import split_adjust as sa  # noqa: E402
import proto  # noqa: E402

BPD = 7
FACTORS = (0.9615, 0.9794, 0.95, 0.9, 0.8, 0.5, 0.2)   # 068270.KO, CNQ.TO, then larger
TICKS = (0.01, 0.05, 100.0)
LEVELS = {0.01: 70.0, 0.05: 70.0, 100.0: 160000.0}


def world(rng, tick, sigma, n=40 * BPD):
    lp, px, dates = math.log(LEVELS[tick]), [], []
    d0 = dt.date(2025, 1, 1)
    for i in range(n):
        day, h = divmod(i, BPD)
        z = rng.gauss(0, 1) / math.sqrt(max(1e-12, sum(rng.gauss(0, 1) ** 2 for _ in range(4)) / 4))
        lp += sigma * (3.0 if h == 0 else 1.0) * z / math.sqrt(2.0)
        px.append(max(tick, round(math.exp(lp) / tick) * tick))
        dates.append(f"{(d0 + dt.timedelta(days=day)).isoformat()} {13 + h:02d}:30")
    return dates, px


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--worlds", type=int, default=400)
    a = ap.parse_args(argv)
    rng = random.Random(a.seed)
    res = {}
    for f in FACTORS:
        for kind in ("none", "stale"):
            cnt = {"head": [0, 0], "A": [0, 0], "R": [0, 0], "A2": [0, 0], "A0": [0, 0]}   # [worlds with a real bar lost, worlds the stale print kept]
            for w in range(a.worlds):
                tick = TICKS[w % len(TICKS)]
                sigma = (0.002, 0.005, 0.01)[w % 3]
                dates, post = world(rng, tick, sigma)
                bj = 20 * BPD
                # raw pre-split prints sit at 1/f of the post level; on the tick grid
                raw = [p if i >= bj else max(tick, round(p / f / tick) * tick) for i, p in enumerate(post)]
                stale_at = None
                if kind == "stale":
                    stale_at = bj + BPD - 1
                    raw[stale_at] = raw[bj - 1]
                adj = [p * f if i < bj else p for i, p in enumerate(raw)]
                e = math.log(f)
                for v in ("head", "A", "A2", "A0", "R"):
                    out = set(proto.HEAD_MP(dates, adj, bj, e) if v == "head" else proto._variant(dates, adj, bj, e, v))
                    real = out - ({stale_at} if stale_at is not None else set())
                    cnt[v][0] += bool(real)
                    cnt[v][1] += bool(stale_at is not None and stale_at not in out)
            res[f"f={f} {kind}"] = {v: {"worlds_real_bar_lost": c[0], "worlds_stale_kept": c[1]} for v, c in cnt.items()}
    print(json.dumps({"seed": a.seed, "worlds": a.worlds, "res": res}, indent=1))


if __name__ == "__main__":
    main()
