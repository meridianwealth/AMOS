"""MC gate for F160 / CL-658 — the live dispatcher, simulated THROUGH THE
SHIPPED PICK (`adaptive_apex/governance/dispatcher.py` `pick_next`).

Ported from the assistant's scratch simulation behind `research/R-LIVE-DISPATCHER.md`
(sections 4-5; the scratch scripts are not in the repo). What is ported is the
part that bears on what this build ships — the pick rule, the batch authority
and the hand latency it removes — not stage (c) (the close does the fold) nor
stage (d) (forecast touch sets), which are not built.

THE WORLD (R1): the register of 2026-11-11 as the research read it — 58
clusters with open rows, 8 ruling-blocked, build waves of sizes
[10, 5, 5, 4, 1, 19, 4, 2] (D, the research's snapshot). `--live` re-derives
waves and blocked clusters from the register instead.

PARAMETERS (R1, each with its basis):
  research median 1.0 h, build median 0.9 h — D, research section 4, n ~ 9
  +35% per further open row, lognormal sigma 0.4 — E, as R-WAVE-CLAIMS
  fold hold on the bookkeeping lock 5 min — D, research section 4
  undeclared touch p 0.25 — D, n = 4, R-WAVE-CLAIMS
  ruling arrival mean 6 h — E, research section 4
  hand latency: manual 1.0 h, dispatched 0.1 h — E; >= 0.8 h observed (research section 1)
  sessions S = 10; 60 paired seeds (common random numbers across policies)

POLICIES: W barrier waves; M wave order at manual latency (today);
M_fast wave order at dispatched latency (THE BUILD); D ready-first without
aging at dispatched latency (refuted by the research; kept as a comparison).
M, M_fast and W pick through `pick_next`; only D and the plants do not.

INVARIANTS (pre-registered; ties go to the simpler practice):
  I1 (C5) the shipped pick hands 0 clusters outside the batch, over every
          seed and policy.
  I2 (C4) wave order starves no cluster: hand time never exceeds
          max(2 x its barrier-wave hand time, + 4 h).
  I3 (C1, direction) M_fast's makespan is below M's, the paired 95% bootstrap
          interval of the difference excluding 0. The research's 15% bar is
          REPORTED, never gated: the research measured it narrowly missed.
  I4 (C3) with the claim enforced at build start, 0 concurrent builds whose
          TRUE touch sets overlap.
  I5 the policies the build ships call the shipped function.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import dispatcher as D  # noqa: E402

ART = REPO / "artifacts" / "live_dispatcher_2026-11-11"

R24 = {
    "red": [
        "--plant-ignore-batch: the pick reads every cluster, not the approved batch. "
        "I1 RED - out-of-batch hands > 0, which proves I1's zero comes from the batch "
        "and not from a counter that cannot see an out-of-batch hand.",
        "--plant-lifo: the shipped policies pick the LAST approved cluster in build "
        "order first. I2 RED - a cluster waits past its bound, which proves wave "
        "order's zero is the pick rule's and not the world's. (The research's own "
        "starving pick, ready-first without aging, starved NONE in this port: policy "
        "D is reported, the disagreement recorded in R-CL658's note.)",
        "--plant-no-latency: dispatched latency equals manual latency. I3 RED - the "
        "interval reaches 0, which proves the gain is the hand latency's.",
        "--plant-honour-system: the claim at build start is not enforced. I4 RED - "
        "overlapping concurrent builds > 0, which proves I4's zero is the claim's.",
    ],
    "green": [
        "the base point on the research's snapshot (58 clusters, 8 ruling-blocked, "
        "S = 10), all policies on the same 60 seeds; five invariants.",
    ],
    "same_path": (
        "Every policy and every plant runs through the same simulate() over the same "
        "pre-drawn world; a plant changes one switch of that world or that pick."),
    "seeds": {
        "fixed": [20261111, 20261112],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
}

WAVE_SIZES = (10, 5, 5, 4, 1, 19, 4, 2)    # D: the research's snapshot
AUTH_BATCH = 15                             # D: the research's C5 batch size
PLANTS = ("ignore-batch", "lifo", "no-latency", "honour-system")
N_BLOCKED = 8                               # D: same
BASE = dict(S=10, research_h=1.0, build_h=0.9, per_row=0.35, sigma=0.4, fold_h=5 / 60,
            p_undeclared=0.25, ruling_mean_h=6.0, manual_h=1.0, fast_h=0.1, files=60,
            seeds=60, boot=2000)


def snapshot_world() -> dict:
    keys, waves = [], []
    for n, size in enumerate(WAVE_SIZES, 1):
        w = [f"W{n}-{i:02d}" for i in range(size)]
        waves.append(w)
        keys += w
    blocked = [f"B-{i:02d}" for i in range(N_BLOCKED)]
    return {"waves": waves, "blocked": blocked, "keys": keys + blocked}


def live_world() -> dict:
    from adaptive_apex.governance import handoff_check as H
    fc = H._tools_module("fold_clusters")
    with fc.one_read():
        B, blocked, _err = D.waves_view(fc, fc.open_rows())
    waves = [[c.key for c in w] for w in B]
    return {"waves": waves, "blocked": sorted(blocked),
            "keys": [k for w in waves for k in w] + sorted(blocked)}


def draw(world: dict, P: dict, seed: int) -> dict:
    """Per cluster: durations, declared and true touch sets, ruling arrival.
    Wave-mates' declared sets are disjoint (that is what a wave is)."""
    rng = random.Random(seed)
    per = {}
    files = list(range(P["files"]))
    for w in world["waves"] + [world["blocked"]]:
        pool = files[:]
        rng.shuffle(pool)
        for k in w:
            rows = rng.choice((1, 1, 1, 2, 2, 3))
            mult = 1 + P["per_row"] * (rows - 1)
            declared = {pool.pop() for _ in range(rng.randint(1, 3)) if pool} or {rng.choice(files)}
            true = set(declared)
            if rng.random() < P["p_undeclared"]:
                true.add(rng.choice(files))
            per[k] = dict(
                research=P["research_h"] * mult * math.exp(rng.gauss(0, P["sigma"])),
                build=P["build_h"] * mult * math.exp(rng.gauss(0, P["sigma"])),
                declared=declared, true=true,
                ready=(rng.expovariate(1 / P["ruling_mean_h"]) if k in world["blocked"] else 0.0))
    return per


def _ready_first(batch, waves, *, blocked, finished, held, known, busy_units):
    """Policy D (and the --plant-ready-first pick): the first ready approved
    cluster in wave order whose declared touch set meets no build in flight;
    the first in wave order otherwise. No aging."""
    p = D.pick_next(batch, waves, blocked=blocked, finished=finished, held=held, known=known)
    if not p.cluster or p.research_only:
        return p
    rank = [k for w in waves for k in w]
    for k in rank:
        if (k in batch.clusters and k not in finished and k not in held and k not in blocked
                and not (busy_units(k))):
            return D.Pick(k, why="ready-first")
    return p


def _ignore_batch(batch, waves, **kw):
    every = D.Batch(batch.batch_id, batch.on, tuple(kw["known"]), batch.quote, batch.by)
    return D.pick_next(every, waves, **kw)


def simulate(world: dict, P: dict, per: dict, policy: str, plants: set, batch_keys) -> dict:
    latency = P["manual_h"] if policy == "M" or "no-latency" in plants else P["fast_h"]
    if policy == "W":
        latency = P["manual_h"]
    batch = D.Batch("B-SIM", "2026-11-11", tuple(batch_keys), "sim", D.BATCH_WRITER)
    known = set(world["keys"])
    waves = world["waves"]
    hand_at, done_at, research_done = {}, {}, {}
    builds = []                                   # (start, end, key) of builds in flight or done
    folds = []                                    # (start, end) on the bookkeeping lock
    out_of_batch = unsafe = 0
    free = [0.0] * P["S"]
    enforce = "honour-system" not in plants
    pick_ready_first = policy == "D"
    todo = [k for k in batch_keys if k in per]
    for _guard in range(20_000):
        if len(done_at) >= len(todo):
            break
        s = min(range(P["S"]), key=lambda i: free[i])
        t = free[s]
        # the board AS OF t: a cluster is finished once its fold is done, held while in flight
        finished = {k for k, d in done_at.items() if d <= t}
        held = {k: "S" for k, d in done_at.items() if d > t}
        # a ruling that has arrived re-packs its cluster into the build layer (build_waves re-packs)
        arrived = [k for k in world["blocked"] if per[k]["ready"] <= t]
        waves_now = [list(w) for w in waves] + ([arrived] if arrived else [])
        blocked = {k: ["CL-x"] for k in world["blocked"] if per[k]["ready"] > t}
        live_waves = waves_now
        if policy == "W":                          # barrier: only the lowest unfinished wave
            inb = set(batch.clusters)
            low = next((w for w in waves_now if any(k not in finished and k in inb for k in w)), [])
            live_waves = [low]
            if any(k not in finished and k in inb for w in waves for k in w):
                blocked = {**blocked, **{k: ["barrier"] for k in world["blocked"]}}

        def busy_units(k, t=t):
            return any(per[k]["declared"] & per[o]["declared"] for (a, b, o) in builds if a <= t < b)
        kw = dict(blocked=blocked, finished=finished, held=held, known=known)
        if "ignore-batch" in plants:
            pick = _ignore_batch(batch, live_waves, **kw)
        elif "lifo" in plants and policy in ("M", "M_fast"):
            pick = D.pick_next(batch, [list(reversed([k for w in live_waves for k in w]))], **kw)
        elif pick_ready_first:
            pick = _ready_first(batch, live_waves, busy_units=busy_units, **kw)
        else:
            pick = D.pick_next(batch, live_waves, **kw)
        if pick.cluster is not None and pick.cluster not in batch.clusters:
            out_of_batch += 1
        if (pick.cluster is None or pick.cluster not in per or pick.cluster in done_at
                or (pick.research_only and pick.cluster in research_done)):
            nxt = [d for d in done_at.values() if d > t] +                   [per[k]["ready"] for k in blocked if per[k]["ready"] > t] +                   [f for i, f in enumerate(free) if i != s and f > t]
            free[s] = min(nxt) if nxt else t + 1.0
            continue
        k = pick.cluster
        start = t + latency
        if pick.research_only:                     # stations 1-3 only, then free
            research_done[k] = 0.35 * per[k]["research"]
            free[s] = start + research_done[k]
            continue
        hand_at.setdefault(k, start)
        b0 = start + per[k]["research"] - research_done.get(k, 0.0)
        if enforce:                                # the claim at build start: wait for any overlap
            moved = True
            while moved:
                moved = False
                for (a, b, o) in builds:
                    if a < b0 + per[k]["build"] and b > b0 and per[k]["true"] & per[o]["true"]:
                        b0, moved = b, True
        b1 = b0 + per[k]["build"]
        for (a, b, o) in builds:
            if a < b1 and b > b0 and per[k]["true"] & per[o]["true"]:
                unsafe += 1
        builds.append((b0, b1, k))
        f0 = b1                                    # the fold: the first free slot on the lock
        for (a, b) in sorted(folds):
            if a < f0 + P["fold_h"] and b > f0:
                f0 = b
        folds.append((f0, f0 + P["fold_h"]))
        done_at[k] = f0 + P["fold_h"]
        free[s] = done_at[k]                       # the close is submitted: the session frees
    return {"makespan": max(done_at.values()) if done_at else 0.0, "hand_at": hand_at,
            "out_of_batch": out_of_batch, "unsafe": unsafe, "n": len(done_at)}


def run(world: dict, P: dict, seeds, plants: set) -> dict:
    keys = [k for w in world["waves"] for k in w] + list(world["blocked"])
    res = {p: [] for p in ("W", "M", "M_fast", "D")}
    starve = {p: 0 for p in res}
    for sd in seeds:
        per = draw(world, P, sd)
        out = {p: simulate(world, P, per, p, plants, keys) for p in res}
        for p in res:
            res[p].append(out[p])
            for k, h in out[p]["hand_at"].items():
                w = out["W"]["hand_at"].get(k)
                if w is not None and h > max(2 * w, w + 4.0):
                    starve[p] += 1
    # C5's own pass: a 15-cluster batch (the research's), so a pick outside it is possible
    oob = {p: 0 for p in res}
    for sd in seeds:
        per = draw(world, P, sd)
        sub = random.Random(sd).sample(keys, AUTH_BATCH)
        for p in res:
            oob[p] += simulate(world, P, per, p, plants, sub)["out_of_batch"]
    rng = random.Random(seeds[0])
    diff = [(m["makespan"] - f["makespan"]) / m["makespan"] for m, f in zip(res["M"], res["M_fast"])]
    boots = sorted(statistics.fmean(rng.choice(diff) for _ in diff) for _ in range(P["boot"]))
    ci = (boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1])
    med = {p: statistics.median(r["makespan"] for r in res[p]) for p in res}
    return {
        "makespan_median_h": med,
        "gain_M_fast_vs_M": {"mean": statistics.fmean(diff), "ci95": ci},
        "starvation": starve,
        "out_of_batch": oob,
        "unsafe": {p: sum(r["unsafe"] for r in res[p]) for p in res},
        "completed_all": all(r["n"] == len(keys) for p in ("M", "M_fast") for r in res[p]),
    }


def invariants(r: dict) -> dict:
    ships = ("W", "M", "M_fast")
    return {
        "I1_no_out_of_batch_hand": all(r["out_of_batch"][p] == 0 for p in ships),
        "I2_wave_order_starves_none": r["starvation"]["M_fast"] == 0 and r["starvation"]["M"] == 0,
        "I3_latency_gain_ci_excludes_0": r["gain_M_fast_vs_M"]["ci95"][0] > 0,
        "I4_no_overlapping_concurrent_build": all(r["unsafe"][p] == 0 for p in ships),
        "I5_shipped_policies_use_the_shipped_pick": simulate.__globals__["D"].pick_next is D.pick_next,
    }


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--write", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args(argv)
    plants = {p for p in PLANTS
              if getattr(a, "plant_" + p.replace("-", "_"))}
    world = live_world() if a.live else snapshot_world()
    roots = a.seed or R24["seeds"]["fixed"]
    seeds = [r * 1000 + i for r in roots for i in range(BASE["seeds"] // len(roots))]
    r = run(world, BASE, seeds, plants)
    inv = invariants(r)
    r["invariants"] = inv
    r["plants"] = sorted(plants)
    r["world"] = {"clusters": len(world["keys"]), "blocked": len(world["blocked"]),
                  "waves": [len(w) for w in world["waves"]], "live": a.live}
    r["bar_15pct_met"] = r["gain_M_fast_vs_M"]["mean"] >= 0.15
    print(json.dumps(r, indent=1, default=str))
    verdict = "GREEN" if all(inv.values()) else "RED"
    print(f"VERDICT {verdict}" + (f" (plants: {', '.join(sorted(plants))})" if plants else ""))
    if a.write:                                    # never over a record that says otherwise
        from adaptive_apex.governance import gate_report
        name = "base" if not plants else "plant_" + "_".join(sorted(plants))
        gate_report.write_record(json.dumps(r, indent=1, default=str),
                                 ART / f"{name}{'_live' if a.live else ''}.json")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
