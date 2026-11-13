"""MC gate for CL-135: is the re-judge's regime-lag dial fixed by data, or by scheduling?

THE GAP (R3, research/R-CL135-rejudge-dial-race.md). The creation loop's
`_class_dial_measure` measures a class's dial on the first series it is handed
and keeps it in a store. A harness that runs the judge in a pool of workers
has no "first": in `scripts/counterfactual_cost_rejudge.py` the workers share
one scratch store, so the instrument the dial is measured on is whichever
worker's cell arrives first. The shipped repair measures every dial in the
parent, before the pool, on the first usable instrument of the class in sorted
UNIVERSE order (`loop_sandbox.measure_class_dials`), and a worker refuses any
cell whose dial was not seeded (`loop_sandbox.dial_seeded`,
`counterfactual_cost_rejudge._worker_dials`).

THE WORLDS. Each world draws a universe of instruments over two classes and
the five intervals, gives every instrument-interval its OWN dial (drawn from
0 to 6 bars, so the race can show, which it cannot on today's stores where
every dial is 0.0), marks a share of series unusable (too short), and draws
the candidate cells of three cost points as nested subsets, the widest first,
as the weekly curve does. Every run goes through a REAL multiprocessing pool.
Its workers do what `_class_dial_measure` does on a store: read it, measure the
dial on their own cell's series if the class is absent, write it back, and
judge with the stored dial. A seeded run writes the store in the parent first.

WHAT IS CHECKED, on the shipped functions and, on the SAME path, on each plant:

  I1 ONE DIAL   within a run, every cell of a class is judged against one dial.
  I2 SCHEDULE   the dial each cell is judged against is the same across
                schedules: one worker forward, one worker reversed, four
                workers with jitter.
  I3 COST       the dial a class is judged against is the same at every cost
                point (each point's cells a subset of the last).
  I4 DATA       every cell is judged against the dial of the first usable
                instrument of its class in sorted universe order; a class the
                seed could not read (one world in five, a seed-time read
                failure while the cells' own series are fine) is REFUSED,
                never measured by a worker.

THE PLANTS, each MUST read RED:
  no-seed     the old shape: workers share an empty store (I2).
  from-cells  the seed is taken from the first CELL of the class, not from the
              universe, so it moves with the cost point (I3).
  per-worker  each worker has its own empty store, the shape of
              `scripts/mc_cost_wiring_proposal.py` (I1).
  no-refusal  a cell whose dial was not seeded is judged anyway, so a worker
              measures it (I4).

DETERMINISM: the worlds are drawn from a seeded RNG. The jitter is real
scheduling and is the thing under test: a green run is green whatever the
jitter does. no-seed, from-cells and no-refusal are red on the two
deterministic one-worker schedules alone; per-worker needs two workers to
differ, so it is red by its count over the worlds, and the record states the
count. The fresh seed is the ordinal of --run-on, never the wall clock.

    py -3.14 scripts/mc_cl135_dial_seed.py --run-on 2026-11-13 [--plant P] [--worlds N]
    py -3.14 scripts/mc_cl135_dial_seed.py --run-on 2026-11-13 --all   # every arm; writes the record
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import multiprocessing as mp
import pathlib
import random
import shutil
import sys
import tempfile
import time
import types

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

R24 = {
    "red": ["no-seed: workers share an empty store, so the schedule picks the dial (I2)",
            "from-cells: the seed follows the cost point's cells (I3)",
            "per-worker: each worker measures its own dial (I1)",
            "no-refusal: an unseeded class is measured by a worker (I4)"],
    "green": ["measure_class_dials in the parent, dial_seeded and _worker_dials in the "
              "worker, as shipped in loop_sandbox.py and counterfactual_cost_rejudge.py"],
    "same_path": ("every world runs the same three schedules through the same real Pool "
                  "and the same store-reading worker; a plant changes only the seed or "
                  "the worker's refusal"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}

OUT = REPO / "artifacts" / "mc_cl135_dial_seed.json"
N_WORLDS = 60          # chosen a priori: 60 worlds x 3 cost points x 3 schedules per seed
MIN_BARS = 504         # the re-judge's own floor (MIN_SERIES_BARS)
INTERVALS = ("1d", "1h", "4h", "8h", "15m")
PLANTS = ("no-seed", "from-cells", "per-worker", "no-refusal")


# ------------------------------------------------------------ a world

def world(rng, seed_read_fails=False):
    """A universe, each instrument-interval's own dial and length, and three
    nested cost points' cells. With `seed_read_fails`, one class's every read
    fails AT SEED TIME (a transient cache read failure in the parent), while
    the cells' own series are fine when the workers judge them."""
    syms = sorted({f"S{rng.randrange(1000):03d}.CC" for _ in range(rng.randint(4, 9))} |
                  {f"F{rng.randrange(1000):03d}.FOREX" for _ in range(rng.randint(2, 5))})
    dial, bars = {}, {}
    for s in syms:
        for iv in INTERVALS:
            dial[(s, iv)] = float(rng.randint(0, 6))
            bars[(s, iv)] = MIN_BARS + 50 if rng.random() > 0.3 else rng.randint(100, MIN_BARS - 1)
    usable = [(s, iv) for (s, iv), n in bars.items() if n >= MIN_BARS]
    wide = sorted({(s, rng.choice(["e1", "e2"]), iv)
                   for (s, iv) in rng.sample(usable, min(len(usable), 14))})
    mid = sorted(rng.sample(wide, max(1, len(wide) * 2 // 3)))
    narrow = sorted(rng.sample(mid, max(1, len(mid) // 2)))
    fails = set()
    if seed_read_fails:
        from adaptive_apex.research import loop_sandbox as sb
        c = wide[0]
        fails.add(sb.dial_class_key(c[0], c[2]))
    return {"syms": syms, "dial": dial, "bars": bars, "points": [wide, mid, narrow],
            "seed_read_fails": sorted(fails)}


def _statistic(w):
    def stat(series):
        return types.SimpleNamespace(median_lag=w["dial"][series[0][1]], transitions=10, unresolved=0)
    return stat


def _loader(w):
    """The parent's series loader. A stand-in series: its length is the
    world's, and its first close names the instrument-interval so the
    statistic can look its dial up."""
    from adaptive_apex.research import loop_sandbox as sb

    def load(s, iv):
        if sb.dial_class_key(s, iv) in w["seed_read_fails"]:
            raise OSError("the cache read failed at seed time")
        return [(i, (s, iv)) for i in range(w["bars"][(s, iv)])]
    return load


def seed_for(w, cells, plant):
    """The parent's seed: as shipped, or as each plant takes it."""
    from unittest import mock
    from adaptive_apex.research import loop_sandbox as sb
    if plant in ("no-seed", "per-worker"):
        return None
    instruments = w["syms"] if plant != "from-cells" else sorted({c[0] for c in cells})
    # the stand-in series carry no prices; every one the world calls usable has labels
    with mock.patch("adaptive_apex.runtime.regime_estimator.filtered_labels",
                    lambda window: {0: 1}):
        return sb.measure_class_dials(cells, instruments, _loader(w),
                                      min_bars=MIN_BARS, statistic=_statistic(w))


def truth(w, cell):
    """What I4 says the cell must be judged against: the dial of the first
    instrument of its class, in sorted universe order, that the seed could
    read and that has enough bars; REFUSED when there is none."""
    from adaptive_apex.research import loop_sandbox as sb
    key = sb.dial_class_key(cell[0], cell[2])
    if key in sb.FILE_READ_DIAL_CLASSES:
        return None
    if key in w["seed_read_fails"]:
        return "REFUSED"
    return next((w["dial"][(s, cell[2])] for s in w["syms"]
                 if sb.dial_class_key(s, cell[2]) == key and w["bars"][(s, cell[2])] >= MIN_BARS),
                "REFUSED")


# ------------------------------------------------------------ the worker

def _judge(task):
    """One cell in a worker: the re-judge's refusal, then what the loop's
    `_class_dial_measure` does on a store: read it, measure on THIS cell's
    series if the class is absent, write it back, judge with what it holds.
    Returns (cell, the dial judged against, or REFUSED)."""
    import os
    from adaptive_apex.research import loop_sandbox as sb
    import counterfactual_cost_rejudge as cr
    store, cell, own_dial, dials, refuse, jitter = task
    if store.startswith("PER-WORKER:"):
        store = os.path.join(store[len("PER-WORKER:"):], f"w_{os.getpid()}.json")
    if refuse and not sb.dial_seeded(cell[0], cell[2], cr._worker_dials(store, dials)):
        return cell, "REFUSED"
    if jitter:
        time.sleep(jitter)
    key = sb.dial_class_key(cell[0], cell[2])
    held = _read(store)
    if key not in held:
        held[key] = own_dial
        # The scratch store, outside artifacts/, so write_record writes it
        # plainly. The loop's write is atomic; the pair lock keeps this one
        # whole against another worker's write. Only the WRITE is locked: the
        # read-modify-write stays unguarded, as in the loop, so the lost
        # update under test is kept. A read that meets a write is retried.
        from adaptive_apex.governance import gate_report
        from adaptive_apex.governance.locked_append import pair_lock
        with pair_lock(str(store)):
            gate_report.write_record(json.dumps(held, indent=1), store)
    return cell, held[key]            # `_class_dial_measure` returns its own dict's value


def _read(store):
    """The store, read as the loop reads it. Windows refuses a read that
    meets another process's replace mid-way; the stand-in retries, because
    the race under test is WHICH dial is kept, not whether a read collides."""
    from adaptive_apex.research import loop_sandbox as sb
    for _ in range(400):
        try:
            return sb.read_class_dials(store)
        except (PermissionError, json.JSONDecodeError):
            time.sleep(0.005)
    return sb.read_class_dials(store)


# ------------------------------------------------------------ one run

def run_cells(pool, w, cells, plant, schedule, rng, work):
    """Judge `cells` once under `schedule`; returns {cell: dial or REFUSED}."""
    run_dir = pathlib.Path(tempfile.mkdtemp(dir=work))
    store = run_dir / "bg_regime_dials.json"
    seed = seed_for(w, cells, plant)
    dials = None
    if seed is not None:
        dials = seed["dials"]
        from adaptive_apex.governance import gate_report    # a scratch file, outside artifacts/
        gate_report.write_record(json.dumps(dials, indent=1), store)
    refuse = plant != "no-refusal"
    where = f"PER-WORKER:{run_dir}" if plant == "per-worker" else str(store)
    order = list(cells) if schedule != "reverse" else list(reversed(cells))
    tasks = [(where, c, w["dial"][(c[0], c[2])], dials, refuse and seed is not None,
              rng.random() * 0.01 if schedule == "jitter" else 0.0) for c in order]
    return {tuple(c): d for c, d in pool.map(_judge, tasks, chunksize=1)}


def check_world(pools, w, plant, rng, work):
    """I1-I4 for one world. Returns the invariants it broke."""
    from adaptive_apex.research import loop_sandbox as sb
    broke = set()
    first_schedule = []
    for cells in w["points"]:
        by_sched = []
        for pool, sched in ((pools[1], "forward"), (pools[1], "reverse"), (pools[4], "jitter")):
            got = run_cells(pool, w, cells, plant, sched, rng, work)
            by_sched.append(got)
            per_class = {}
            for c, d in got.items():
                if d != "REFUSED":
                    per_class.setdefault(sb.dial_class_key(c[0], c[2]), set()).add(d)
                t = truth(w, c)
                if t is not None and d != t:
                    broke.add("I4")
            if any(len(v) > 1 for v in per_class.values()):
                broke.add("I1")
        if any(g != by_sched[0] for g in by_sched[1:]):
            broke.add("I2")
        first_schedule.append(by_sched[0])
    dial_at = {}
    for got in first_schedule:
        for c, d in got.items():
            if d != "REFUSED":
                dial_at.setdefault(sb.dial_class_key(c[0], c[2]), set()).add(d)
    if any(len(v) > 1 for v in dial_at.values()):
        broke.add("I3")
    return sorted(broke)


def run(seed, plant, n_worlds, work):
    rng = random.Random(seed)
    broke = {"I1": 0, "I2": 0, "I3": 0, "I4": 0}
    with mp.Pool(1) as one, mp.Pool(4) as four:
        pools = {1: one, 4: four}
        for k in range(n_worlds):
            w = world(rng, seed_read_fails=(k % 5 == 4))   # one world in five, chosen a priori
            for inv in check_world(pools, w, plant, rng, work):
                broke[inv] += 1
    return {"seed": seed, "plant": plant, "worlds": n_worlds, "broke": broke,
            "green": not any(broke.values())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--worlds", type=int, default=N_WORLDS)
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--all", action="store_true", help="shipped and every plant, and write the record")
    a = ap.parse_args(argv)
    fresh = _dt.date.fromisoformat(a.run_on).toordinal()
    seeds = R24["seeds"]["fixed"] + [fresh]
    work = pathlib.Path(tempfile.mkdtemp(prefix="mc_cl135_"))
    try:
        if not a.all:
            res = [run(s, a.plant, a.worlds, work) for s in seeds]
            for r in res:
                print(r)
            ok = all(r["green"] for r in res)
            print("GREEN" if ok else "RED", "plant:", a.plant or "none")
            return 0 if ok else 1
        record = {"gate": "mc_cl135_dial_seed", "run_on": a.run_on, "R24": R24,
                  "seeds": seeds, "worlds_per_seed": a.worlds, "runs": []}
        for p in (None,) + PLANTS:
            for s in seeds:
                r = run(s, p, a.worlds, work)
                record["runs"].append(r)
                print(r, flush=True)
        shipped = [r for r in record["runs"] if r["plant"] is None]
        record["verdict"] = "GREEN" if all(r["green"] for r in shipped) else "RED"
        record["plants_must_be_red"] = {
            p: ("RED" if all(not r["green"] for r in record["runs"] if r["plant"] == p) else "GREEN")
            for p in PLANTS}
        from adaptive_apex.governance import gate_report
        where = gate_report.write_record(json.dumps(record, indent=1), OUT)
        print(record["verdict"], record["plants_must_be_red"], "->", where)
        ok = record["verdict"] == "GREEN" and set(record["plants_must_be_red"].values()) == {"RED"}
        return 0 if ok else 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
