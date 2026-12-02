#!/usr/bin/env python3
"""
tablesim.py — design_sims class
================================
Rules the targeting-table size (top_n): how many rows should the fabric
hand the creation loop? The current 25 is an UNRULED CLI DEFAULT with no
recorded basis (found 2026-09-09; R1).

WHAT k ACTUALLY DOES (measured wiring, addendum 225): the handoff
REORDERS the creation sweep — table rows are hunted first — and never
filters, so k does not change total trials or the deflation hurdle. Its
whole effect is PRIORITIZATION SPEED: a hot instrument inside the table
is hunted today; outside it, whenever the catalogue walk arrives.

MEASURED INPUTS (grade D, 2026-09-09, datasets named in the ledger):
* consumption C: creation processes 12-94 distinct instruments/day,
  median 35, mean 40 (kc4_pool REGISTERED by day, last 7 days);
* refresh W: the table rebuilds ~once/day (fabric ledger tick ids);
* supply S: 335-462 quality-passed instruments per tick compete;
* movers: ~3 ruled qualifying moves arrive per day (the H37 list's own
  rate: 21 in 7 days), holding ~1-3 days.

RESEARCH FRAME: Little's law (L = lambda x W, grade A) says the buffer
should cover one refresh cycle of consumption (~35-40) with headroom
for the measured max (94). CONTRARY pressure: attention scores are a
NOISY ranking (the sentinel's vol proxy), so slots deep in the tail
prioritize noise; and a table near supply size (~400) is no selection
at all. The sim measures where capture saturates against the noise.

DECISION RULE — PRE-REGISTERED BEFORE FIRST RUN (do not edit after):
  k* = the smallest k in the sweep whose 1-day mover-capture rate is
  within 2 points (absolute) of the k=400 ceiling's, averaged over 200
  seeds, in EVERY world swept (attention-noise x consumption). Ties to
  the smaller k. Directions carry; absolute capture rates do not.

Seeds: 200, base 20260910. Worlds via CRN: all k values face identical
arrival/consumption/noise streams.
"""

import random
import statistics

BASE_SEED = 20260910
N_SEEDS = 200
DAYS = 56                 # 8 weeks
N_INSTRUMENTS = 740       # tonight's universe
MOVER_RATE = 3.0          # qualifying moves/day: addendum 223 mechanised Hussain's criterion "top gainers of the day" as top 3 per UTC day (CL-106)
MOVER_HOLD = (1, 3)       # days a move stays capturable
K_SWEEP = (10, 25, 40, 60, 80, 120, 200, 400)
NOISE_SWEEP = (0.5, 1.0, 2.0)     # attention noise sd vs mover signal 1.0
CONSUMPTION = (12, 35, 94)        # min / median / max measured; per-day
                                  # draw triangles around the median


def run_world(seed, k, noise_sd):
    rng = random.Random(seed)
    base_attention = [rng.gauss(0, 0.5) for _ in range(N_INSTRUMENTS)]
    movers = []      # (instrument, arrive_day, expire_day)
    # Pre-draw arrivals and consumption with the SAME stream per seed
    # regardless of k/noise consumption order: draw day-indexed.
    arrivals = []
    for d in range(DAYS):
        n = 0
        x = rng.random()
        # Poisson(3) via inversion on a fixed draw (cheap, deterministic)
        import math
        p = math.exp(-MOVER_RATE)
        cum = p
        while x > cum and n < 12:
            n += 1
            p *= MOVER_RATE / n
            cum += p
        day_movers = [(rng.randrange(N_INSTRUMENTS),
                       d, d + rng.randint(*MOVER_HOLD)) for _ in range(n)]
        arrivals.append(day_movers)
    consumption = [max(5, int(rng.triangular(*CONSUMPTION)))
                   for _ in range(DAYS)]
    noise = [[rng.gauss(0, 1) for _ in range(N_INSTRUMENTS)]
             for _ in range(DAYS)]

    captured = total = 0
    catalogue_pos = 0
    active = []
    for d in range(DAYS):
        active = [m for m in active if m[2] >= d]
        active += arrivals[d]
        total += len(arrivals[d])
        hot = {m[0] for m in active}
        # attention score: base + mover signal + noise (the sentinel's
        # imperfect view), ranked; top-k = the table.
        scores = [(base_attention[i]
                   + (1.0 if i in hot else 0.0)
                   + noise_sd * noise[d][i], i)
                  for i in range(N_INSTRUMENTS)]
        scores.sort(reverse=True)
        table = [i for _, i in scores[:k]]
        # creation consumes: table rows first, then the catalogue walk.
        processed = set(table[:consumption[d]])
        remaining = consumption[d] - len(processed)
        while remaining > 0:
            inst = catalogue_pos % N_INSTRUMENTS
            catalogue_pos += 1
            if inst not in processed:
                processed.add(inst)
                remaining -= 1
        # a mover is CAPTURED if processed on arrival day (1-day rule).
        for inst, a, e in arrivals[d]:
            if inst in processed:
                captured += 1
    return captured / total if total else 0.0


def mc(k, noise_sd):
    return statistics.mean(
        run_world(BASE_SEED + s * 7919, k, noise_sd)
        for s in range(N_SEEDS))


# ---------------------------------------------------------------------------
# REV 2 (2026-09-09, operator: "shouldn't it be dynamic?") — static k=40 vs
# consumption-tracking k, DECISION RULE PRE-REGISTERED BEFORE FIRST RUN:
#   adopt dynamic iff (1) it never trails static-40 by more than 1 point of
#   capture in the STATIONARY world (where 40 was tuned), AND (2) it beats
#   static-40 by >= 2 points in at least one NON-STATIONARY world (speedup /
#   slowdown / trend). Boundary-cadence dynamic is preferred over daily when
#   within 1 point of it (estate law: re-rule from measurement at
#   boundaries, H16; k is a WAITING parameter, adjustable by doctrine).
# Dynamic policy: k_t = clamp(round(1.15 * p75(last 7 observed
# consumption days)), 20, 120); the margin, window, floor and cap are
# declared priors (grade E), the SHAPE under test, not the constants.
# ---------------------------------------------------------------------------

def _p75(xs):
    ys = sorted(xs)
    return ys[min(len(ys) - 1, (3 * len(ys)) // 4)]


def _dynamic_k(history, boundary_only, day, held):
    if boundary_only and day % 7 != 0 and held is not None:
        return held
    window = history[-7:] if history else [35]
    return max(20, min(120, round(1.15 * _p75(window))))


def _consumption_profile(rng, world):
    base = [max(5, int(rng.triangular(12, 94, 35))) for _ in range(DAYS)]
    if world == "stationary":
        return base
    if world == "speedup":       # loop gets 2.5x faster mid-horizon
        return [c if d < DAYS // 2 else int(c * 2.5)
                for d, c in enumerate(base)]
    if world == "slowdown":      # vendor trouble: 0.4x mid-horizon
        return [c if d < DAYS // 2 else max(5, int(c * 0.4))
                for d, c in enumerate(base)]
    if world == "trend":         # steady growth to 3x
        return [max(5, int(c * (1 + 2 * d / DAYS)))
                for d, c in enumerate(base)]
    raise ValueError(world)


def run_world_rev2(seed, arm, world, noise_sd=1.0):
    rng = random.Random(seed)
    base_attention = [rng.gauss(0, 0.5) for _ in range(N_INSTRUMENTS)]
    import math
    arrivals = []
    for d in range(DAYS):
        n = 0
        x = rng.random()
        p = math.exp(-MOVER_RATE)
        cum = p
        while x > cum and n < 12:
            n += 1
            p *= MOVER_RATE / n
            cum += p
        arrivals.append([(rng.randrange(N_INSTRUMENTS), d,
                          d + rng.randint(*MOVER_HOLD))
                         for _ in range(n)])
    consumption = _consumption_profile(rng, world)
    noise = [[rng.gauss(0, 1) for _ in range(N_INSTRUMENTS)]
             for _ in range(DAYS)]

    captured = total = 0
    catalogue_pos = 0
    active = []
    history = []
    held_k = None
    for d in range(DAYS):
        if arm == "static40":
            k = 40
        else:
            k = _dynamic_k(history, arm == "dyn_boundary", d, held_k)
            held_k = k
        active = [m for m in active if m[2] >= d]
        active += arrivals[d]
        total += len(arrivals[d])
        hot = {m[0] for m in active}
        scores = [(base_attention[i] + (1.0 if i in hot else 0.0)
                   + noise_sd * noise[d][i], i)
                  for i in range(N_INSTRUMENTS)]
        scores.sort(reverse=True)
        table = [i for _, i in scores[:k]]
        processed = set(table[:consumption[d]])
        remaining = consumption[d] - len(processed)
        while remaining > 0:
            inst = catalogue_pos % N_INSTRUMENTS
            catalogue_pos += 1
            if inst not in processed:
                processed.add(inst)
                remaining -= 1
        history.append(consumption[d])   # the loop's own ledger, observed
        for inst, a, e in arrivals[d]:
            if inst in processed:
                captured += 1
    return captured / total if total else 0.0


def rev2():
    worlds = ("stationary", "speedup", "slowdown", "trend")
    arms = ("static40", "dyn_daily", "dyn_boundary")
    print("\nREV 2 — static 40 vs consumption-tracking k (noise=1.0):")
    table = {}
    for world in worlds:
        row = {}
        for arm in arms:
            row[arm] = statistics.mean(
                run_world_rev2(BASE_SEED + s * 7919, arm, world)
                for s in range(N_SEEDS))
        table[world] = row
        print(f"  {world:>10}: " + "  ".join(
            f"{a}={v:.3f}" for a, v in row.items()))
    ok1 = (table["stationary"]["static40"]
           - max(table["stationary"]["dyn_daily"],
                 table["stationary"]["dyn_boundary"])) <= 0.01
    gains = {w: max(table[w]["dyn_daily"], table[w]["dyn_boundary"])
             - table[w]["static40"]
             for w in ("speedup", "slowdown", "trend")}
    ok2 = any(g >= 0.02 for g in gains.values())
    pick = None
    if ok1 and ok2:
        pick = ("dyn_boundary"
                if all(table[w]["dyn_daily"] - table[w]["dyn_boundary"]
                       <= 0.01 for w in worlds) else "dyn_daily")
    print(f"  PRE-REGISTERED VERDICT: condition1(stationary no-loss)="
          f"{ok1}, condition2(nonstationary gain>=2pts)={ok2}, "
          f"gains={ {w: round(g, 3) for w, g in gains.items()} } -> "
          f"{'ADOPT ' + pick if pick else 'STATIC 40 STANDS'}")


if __name__ == "__main__":
    print(f"tablesim | seeds={N_SEEDS} days={DAYS} instruments="
          f"{N_INSTRUMENTS} movers={MOVER_RATE}/day consumption="
          f"{CONSUMPTION} (measured)")
    print("DECISION RULE (pre-registered): smallest k within 2 points of "
          "k=400's 1-day capture in EVERY noise world.\n")
    results = {}
    for noise_sd in NOISE_SWEEP:
        row = {k: mc(k, noise_sd) for k in K_SWEEP}
        results[noise_sd] = row
        print(f"noise={noise_sd}: " + "  ".join(
            f"k={k}:{v:.3f}" for k, v in row.items()))
    ceiling = {n: results[n][400] for n in NOISE_SWEEP}
    verdict = None
    for k in K_SWEEP:
        if all(ceiling[n] - results[n][k] <= 0.02 for n in NOISE_SWEEP):
            verdict = k
            break
    print(f"\nPRE-REGISTERED VERDICT: k* = {verdict} "
          f"(ceilings {['%.3f' % ceiling[n] for n in NOISE_SWEEP]})")
    rev2()
