"""CL-806 simulation (F207, G40 CP-UNIVERSE-TWO-SOURCES): does the SHIPPED
reconciler, `adaptive_apex.compliance.traded_universe_check.reconcile`, refuse
every drift of the three lists and stay quiet on every world that does not
drift — and does the one check that existed before (g1_ready's one-way
declared -> record blocker) miss the drifts this build exists for?

Worlds: random declared / edge / record sets drawn from a 12-instrument pool,
KNOWN set to exactly that world's findings (the estate's carried state), then
ONE drift applied: an instrument added to an edge, added to the declaration,
dropped from an edge, or dropped from the declaration. A healthy world gets no
drift. Research: research/R-CL806-traded-universe-one-source.md section 9.

Run:  py -3.14 scripts/mc_cl806_universe_reconcile.py              # fixed seeds
      py -3.14 scripts/mc_cl806_universe_reconcile.py --seed 20261119
      py -3.14 scripts/mc_cl806_universe_reconcile.py --plant-one-way
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from adaptive_apex.compliance import traded_universe_check as T  # noqa: E402

R24 = {
    "red": [
        "drift worlds: one of add-to-edge / add-to-declared / drop-from-edge / "
        "drop-from-declared applied after KNOWN was fixed; the shipped reconcile must "
        "refuse every drift that changes the disagreement set (I1 = 1.0) and pass every "
        "drift that leaves it unchanged (I4 = 1.0)",
        "--plant-one-way: the pre-build check only (declared without a record); it must "
        "MISS the add-to-edge drifts (I3 shows the gap the build closes)",
    ],
    "green": ["healthy worlds, the same draw with no drift: reconcile passes every one (I2 = 1.0)"],
    "same_path": "the same reconcile() over the same drawn world, drift applied or not",
    "seeds": {"fixed": [806, 11], "fresh": "--seed"},
}
POOL = ["BTC-USD", "XRP-USD", "ETH-USD", "SOL-USD", "BTC-GBP", "ISUS", "SPUS",
        "SGLN", "CHFZAR", "ADA-USD", "LTC-USD", "AAPL"]
WORLDS = 2000
DRIFTS = ("add_edge", "add_declared", "drop_edge", "drop_declared")


def draw(rng):
    pick = lambda k: set(rng.sample(POOL, k))                       # noqa: E731
    declared = pick(rng.randint(1, 4))
    kraken, ibkr = pick(rng.randint(1, 4)), pick(rng.randint(0, 3))
    venues = ("kraken", "ibkr")
    records = {(s, rng.choice(venues)) for s in pick(rng.randint(1, 6))}
    return declared, {"kraken": kraken, "ibkr": ibkr}, records


def edges_of(e):
    return (T.Edge("kraken", frozenset(e["kraken"]), True, "mc"),
            T.Edge("ibkr", frozenset(e["ibkr"]), True, "mc"))


def drift(rng, kind, declared, e):
    declared, e = set(declared), {k: set(v) for k, v in e.items()}
    routable = e["kraken"] | e["ibkr"]
    if kind == "add_edge":
        free = [s for s in POOL if s not in routable and s not in declared]
        if not free:
            return None
        e[rng.choice(("kraken", "ibkr"))].add(rng.choice(free))
    elif kind == "add_declared":
        free = [s for s in POOL if s not in declared and s not in routable]
        if not free:
            return None
        declared.add(rng.choice(free))
    elif kind == "drop_edge":
        v = rng.choice([v for v in ("kraken", "ibkr") if e[v]] or [None])
        if v is None:
            return None
        e[v].discard(rng.choice(sorted(e[v])))
    else:
        if len(declared) < 2:
            return None
        declared.discard(rng.choice(sorted(declared)))
    return declared, e


def one_way_refuses(declared, records):
    """The check that existed before: g1_ready's declared-without-record blocker."""
    have = {a for a, _ in records}
    return bool(set(declared) - have)


def run(seed, plant_one_way=False):
    rng = random.Random(seed)
    caught = {k: [0, 0] for k in DRIFTS}
    healthy_ok = healthy_n = 0
    benign = [0, 0]
    for _ in range(WORLDS):
        declared, e, records = draw(rng)
        base = T.find(declared, edges_of(e), records)
        known = {f.key: "carried" for f in base}
        r = T.reconcile(declared=declared, edges=edges_of(e), records=records, known=known)
        healthy_n += 1
        healthy_ok += r.ok
        kind = rng.choice(DRIFTS)
        d = drift(rng, kind, declared, e)
        if d is None:
            continue
        dd, de = d
        if plant_one_way:
            refused = one_way_refuses(dd, records) and not one_way_refuses(declared, records)
        else:
            refused = not T.reconcile(declared=dd, edges=edges_of(de), records=records,
                                      known=known).ok
        truth = {f.key for f in T.find(dd, edges_of(de), records)} != set(known)
        if not plant_one_way and not truth:
            # a drift every typed relationship survives (e.g. an instrument dropped
            # from one venue while still declared, routable and recorded at the other)
            benign[0] += not refused
            benign[1] += 1
            continue
        caught[kind][0] += refused
        caught[kind][1] += 1
    rate = {k: (c / n if n else None) for k, (c, n) in caught.items()}
    return {"seed": seed, "plant_one_way": plant_one_way, "worlds": WORLDS,
            "I1_drift_refused": rate, "I2_healthy_pass": healthy_ok / healthy_n,
            "I4_benign_pass": (benign[0] / benign[1]) if benign[1] else None,
            "n": {k: n for k, (_, n) in caught.items()}, "n_benign": benign[1]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--plant-one-way", action="store_true")
    a = ap.parse_args(argv)
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    bad = False
    for s in seeds:
        res = run(s, a.plant_one_way)
        print(json.dumps(res))
        if a.plant_one_way:
            # I3: the old check must MISS drifts this build exists for.
            bad |= res["I1_drift_refused"]["add_edge"] != 0.0
        else:
            bad |= any(v != 1.0 for v in res["I1_drift_refused"].values() if v is not None)
            bad |= res["I2_healthy_pass"] != 1.0
            bad |= res["I4_benign_pass"] not in (None, 1.0)
    print("FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
