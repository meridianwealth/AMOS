r"""CL-994 (F266 `NESTED-TRIAL-UNCOUNTED`), R-CL994-1: does the recommended reader R2
count a nested regime-weight look as it says it does?

    py -3.14 scripts/mc_cl994_nested_count.py [--seed N] [--worlds N]

Pre-registered in `research/R-CL994-1-nested-trial-count-ask.md` section 8 (commit
dd40d5e9), before this file existed. The arms, plants, worlds, invariants and seeds
below are that section's; nothing here was chosen after a run.

THE ARMS, on planted pools:
  O0   the shipped `pool_deflation.read_pool`
  R2   O0 plus three terms: a `-NESTED` EPISODE joins its (family, instrument, bar
       size) cell (a cell present only through looks counts UNMEASURED_CELL_K); a look
       whose `w_form` is None or not `flat` adds one; the reading records looks read,
       cells added and non-flat looks counted
  C1   each look adds one (recorded, not judged)

THE PLANTS (each R2 with one term removed or broken), each against its invariant:
  PLANT_SILENT (O0) -> I4, PLANT_RAW (C1) -> I1, PLANT_NO_NEW_CELL -> I2,
  PLANT_FLAT_ONLY -> I3, PLANT_LATE -> I5

THE INVARIANTS (section 8): I1 a flat look in a counted cell adds 0; I2 a cell
present only through looks adds K once; I3 a None or non-flat look adds exactly 1;
I4 the reading names the looks, cells added and non-flat counted; I5 monotonic in
as_of, a later look unread, order-free over five permutations; I6 the writer leg
(a BUILD plant, RED on HEAD: `run_nested_test` leaves `w_form` None) and `gates`
False; I7 the bar ratio at the measured scale below 1.001.

The record is printed as JSON on stdout; this script writes no file of its own (the
writer leg's scratch pool lives in a TemporaryDirectory and is written by the
registry's own `register`).

Determinism: `random.Random` per seed; nothing reads a clock. A fresh seed is the
caller's (`--seed`), recorded in the output.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import random
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import pool_deflation as pd  # noqa: E402
from adaptive_apex.research.trial_registry import Trial, TrialType  # noqa: E402

FIXED_SEEDS = (994, 20261202)
WORLDS = 200
GRID_Q = (0.0, 0.01, 0.05)
GRID_V = (0.0, 0.5, 1.0)
GRID_U = (0.0, 0.02)
AS_OF = "2026-11-20"
AS_OFS = ("2026-11-05", "2026-11-12", "2026-11-20", "2026-11-30")
N0_LIVE, LOOKS_PER_DAY, DAYS = 17_732, 40.7, 365       # step 1, measured 2026-12-02
SCALE_BAR = 1.001
PLANTS = {"PLANT_SILENT": "I4", "PLANT_RAW": "I1", "PLANT_NO_NEW_CELL": "I2",
          "PLANT_FLAT_ONLY": "I3", "PLANT_LATE": "I5"}

R24 = {
    "red": [f"{p}: R2 with one term removed or broken, must fail {i}"
            for p, i in PLANTS.items()] +
           ["I6 writer leg on HEAD: run_nested_test leaves w_form None (a BUILD plant)"],
    "green": ["R2: the cell term, the w_form term and the disclosure record over the "
              "shipped read_pool"],
    "same_path": "every arm reads the same planted Trial rows through the shipped "
                 "pool_deflation.read_pool; the writer leg runs the real run_nested_test "
                 "and run_station",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed, recorded"},
}


# ---------------------------------------------------------------- the readers
def _is_look(t):
    return t.trial_type is TrialType.EPISODE and t.trial_id.endswith("-NESTED")


def read_r2(trials, *, as_of, interval="1d", plant=None):
    """(count, record) for R2, or for the named plant."""
    trials = list(trials)
    base = pd.read_pool(trials, as_of=as_of, interval=interval)
    if plant == "PLANT_SILENT":
        return base.effective_trials, {}
    day = as_of[:10]
    cells = {pd._cell_of(t) for t in trials
             if t.trial_type is TrialType.SWEEP_VARIANT and (t.date or "")[:10] <= day}
    cells.discard(None)
    looks, new_cells, non_flat = 0, set(), 0
    for t in trials:
        if not _is_look(t):
            continue
        if plant != "PLANT_LATE" and (t.date or "")[:10] > day:
            continue
        looks += 1
        if plant == "PLANT_RAW":
            continue
        c = pd._cell_of(t)
        if plant != "PLANT_NO_NEW_CELL" and c is not None and c not in cells:
            new_cells.add(c)
        if plant != "PLANT_FLAT_ONLY" and t.w_form != "flat":
            non_flat += 1
    if plant == "PLANT_RAW":
        add = looks
    else:
        add = len(new_cells) * pd.UNMEASURED_CELL_K + non_flat
    return base.effective_trials + add, {"nested_looks": looks,
                                         "nested_cells_added": len(new_cells),
                                         "nested_non_flat": non_flat}


# ---------------------------------------------------------------- the worlds
def _t(tid, date, kind, *, family=None, ibs=None, cluster=None, w_form=None,
       summary=None):
    return Trial(trial_id=tid, date=date, trial_type=kind, basis="planted",
                 family=family, instrument_bar_size=ibs, cluster_id=cluster,
                 w_form=w_form, result_summary=summary)


def _cluster_id(k):
    # the registry's own form, parsed by parse_cluster_id: <method>:<scope>:<k>/<K>
    return f"ONC:planted-2026-10-01:1/{k}"


def build_world(rng, q, v, u):
    """A planted pool and its looks; the truth for every invariant at AS_OF."""
    families = ["macd", "breakout", "ma_cross", "rsi_reversion", "vcp"]
    n_cells = rng.randint(40, 400)
    pool, counted = [], []
    for i in range(n_cells):
        cell = (rng.choice(families), f"I{i:04d}.US", "1d")
        counted.append(cell)
        k = rng.randint(1, 3) if rng.random() >= 0.5 else None
        for m in range(rng.randint(2, 6)):
            pool.append(_t(f"SV-{i}-{m}", "2026-10-01", TrialType.SWEEP_VARIANT,
                           family=cell[0], ibs=f"{cell[1]} {cell[2]}",
                           cluster=_cluster_id(k) if k else None,
                           summary=f"dev Sharpe {rng.gauss(0, 0.05):.4f} over 1500 bars"))
    for h in range(rng.randint(0, 20)):
        pool.append(_t(f"HOLD-SCREEN-H{h}", "2026-10-02", TrialType.EPISODE))
    for s in range(rng.randint(0, 30)):
        pool.append(_t(f"SCREEN-X{s}.US 1D-MACD-2026-10-03", "2026-10-03",
                       TrialType.EPISODE))
    looks, j = [], 0
    for cell in counted:
        for _ in range(rng.randint(1, 3)):
            j += 1
            uncounted = rng.random() < q
            c = (cell[0], f"NEW{j:05d}.US", "1d") if uncounted else cell
            sid = f"S-PL-{j}"
            day = f"2026-11-{rng.randint(1, 30):02d}"
            w = None if rng.random() < u else (
                "volatility-scaled" if rng.random() < v else "flat")
            pool.append(_t(sid, "2026-10-05", TrialType.EPISODE, family=c[0],
                           ibs=f"{c[1]} {c[2]}", w_form="flat"))
            looks.append(_t(f"{sid}-NESTED", day, TrialType.EPISODE, family=c[0],
                            ibs=f"{c[1]} {c[2]}", w_form=w))
            if uncounted and rng.random() < 0.5:   # a second look in the same new cell
                j += 1
                looks.append(_t(f"S-PL-{j}-NESTED", day, TrialType.EPISODE,
                                family=c[0], ibs=f"{c[1]} {c[2]}", w_form="flat"))
    return pool, looks


def _truth(looks, cells, as_of):
    seen = [t for t in looks if t.date[:10] <= as_of]
    new = {pd._cell_of(t) for t in seen} - cells
    return {"nested_looks": len(seen), "nested_cells_added": len(new),
            "nested_non_flat": sum(1 for t in seen if t.w_form != "flat")}


def check_world(pool, looks, rng, plant=None):
    """Which of I1-I5 the reader (R2 or a plant) breaks on this world."""
    fails = set()
    n_pool = pd.read_pool(pool, as_of=AS_OF, interval="1d").effective_trials
    cells = {pd._cell_of(t) for t in pool if t.trial_type is TrialType.SWEEP_VARIANT}
    seen = [t for t in looks if t.date[:10] <= AS_OF]
    flat_in = [t for t in seen if t.w_form == "flat" and pd._cell_of(t) in cells]
    new = [t for t in seen if pd._cell_of(t) not in cells]
    odd_in = [t for t in seen if t.w_form != "flat" and pd._cell_of(t) in cells]
    # I1
    if flat_in and read_r2(pool + flat_in, as_of=AS_OF, plant=plant)[0] != n_pool:
        fails.add("I1")
    # I2: flat looks only, in new cells; K once per cell
    new_flat = [t for t in new if t.w_form == "flat"]
    if new_flat:
        want = n_pool + len({pd._cell_of(t) for t in new_flat}) * pd.UNMEASURED_CELL_K
        if read_r2(pool + new_flat, as_of=AS_OF, plant=plant)[0] != want:
            fails.add("I2")
    # I3
    if odd_in and read_r2(pool + odd_in, as_of=AS_OF, plant=plant)[0] != n_pool + len(odd_in):
        fails.add("I3")
    # I4
    n_full, rec = read_r2(pool + looks, as_of=AS_OF, plant=plant)
    if rec != _truth(looks, cells, AS_OF):
        fails.add("I4")
    # I5: monotonic, later looks unread, order-free
    series = [read_r2(pool + looks, as_of=d, plant=plant)[0] for d in AS_OFS]
    if any(a > b for a, b in zip(series, series[1:])):
        fails.add("I5")
    if n_full != read_r2(pool + seen, as_of=AS_OF, plant=plant)[0]:
        fails.add("I5")
    both = pool + looks
    for _ in range(5):
        perm = list(both)
        rng.shuffle(perm)
        if read_r2(perm, as_of=AS_OF, plant=plant)[0] != n_full:
            fails.add("I5")
            break
    return fails


# ---------------------------------------------------------------- the writer leg
def writer_leg():
    """I6 on the real station. Returns the facts; the verdict is the caller's."""
    from adaptive_apex.research import regime_weight_test as rw
    from adaptive_apex.research.regime_lag import measure_lag
    from adaptive_apex.research.spawn import spawn
    from adaptive_apex.research.trial_registry import read
    e = {"E9_entry": "close >= highest close of prior 20 bars [CONVENTION]",
         "E10_exit": "close <= lowest close of prior 10 bars [CONVENTION]",
         "E11_holding": "none (conditional exit)",
         "E12_lookback": "20 bars + 252 warm-up", "E13_sizing": "full",
         "E14_benchmark": "buy-and-hold of the same instrument"}
    truth = {f"t{i:03d}": ("A" if i < 10 else "B", "SMOOTHED") for i in range(20)}
    calls = {f"t{i:03d}": ("A" if i < 10 else "B", "FILTERED") for i in range(20)}
    lag = measure_lag(calls, truth)
    r = random.Random(4)
    rets = {f"d{i:04d}": r.gauss(0.0005, 0.01) for i in range(300)}
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        for w in ("flat", "volatility-scaled"):
            sid = f"N994{w[0].upper()}"
            s = spawn(tmp / f"spawn-{sid}.jsonl", strategy_id=sid,
                      spawned_on="2026-08-28", shape="breakout",
                      convention_cutoff="2026-08-25", instrument="SPY", bar_size="1d",
                      origin="mechanism-cited",
                      origin_reference="Dennis & Eckhardt (1983)",
                      mechanism_stated=True, e_fields=e, w_form=w, route="harness")
            pool = tmp / f"pool-{sid}.jsonl"
            rec = rw.run_station(pool, strategy=s, dated_returns=rets,
                                 benchmark_returns={d: 0.0003 for d in rets}, lag=lag,
                                 median_hold_bars=10.0,
                                 pool_returns={"other": [0.0001] * len(rets)},
                                 run_on="2026-08-28", seed=7,
                                 cost_basis="net of registry cost")
            looks = [t for t in read(pool) if t.trial_id.endswith("-NESTED")]
            out[w] = {"status": rec.status,
                      "gates": rec.as_record()["gates"],
                      "nested_w_form": looks[0].w_form if looks else "NO LOOK",
                      "r2_adds_for_this_look": (read_r2(looks, as_of="2026-08-28")[1]
                                                ["nested_non_flat"] if looks else None)}
    return out


# ---------------------------------------------------------------- the run
def run_seed(seed, worlds):
    rng = random.Random(seed)
    r2_fail, plant_hit, grid_fail = {}, {p: 0 for p in PLANTS}, []
    k = 0
    for wi in range(worlds):
        q = GRID_Q[wi % len(GRID_Q)]
        v = GRID_V[(wi // len(GRID_Q)) % len(GRID_V)]
        u = GRID_U[(wi // (len(GRID_Q) * len(GRID_V))) % len(GRID_U)]
        pool, looks = build_world(rng, q, v, u)
        f = check_world(pool, looks, random.Random(seed * 1000 + wi))
        for i in f:
            r2_fail[i] = r2_fail.get(i, 0) + 1
            grid_fail.append([wi, q, v, u, i])
        for p, inv in PLANTS.items():
            if inv in check_world(pool, looks, random.Random(seed * 1000 + wi), plant=p):
                plant_hit[p] += 1
        k += 1
    return {"seed": seed, "worlds": k, "r2_failures": r2_fail,
            "r2_failure_examples": grid_fail[:10], "plant_worlds_red": plant_hit}


def scale():
    looks = round(LOOKS_PER_DAY * DAYS)
    return {"n0": N0_LIVE, "looks": looks,
            "r2_flat_count": N0_LIVE,
            "r2_bar_ratio": 1.0,
            "c1_count": N0_LIVE + looks,
            "c1_bar_ratio": pd.expected_bar_change(N0_LIVE, N0_LIVE + looks),
            "note": "every look flat and in a counted cell adds 0 under R2 (I1); the "
                    "measured +4 a month from uncounted cells is "
                    f"{pd.expected_bar_change(N0_LIVE, N0_LIVE + 4 * 12):.6f} a year"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append",
                    help="a seed to run in place of the fixed ones (the fresh seed)")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--after-build", action="store_true",
                    help="section 8: after the build, I6's writer half must read GREEN")
    a = ap.parse_args()
    seeds = a.seed or list(FIXED_SEEDS)
    per = [run_seed(s, a.worlds) for s in seeds]
    wl = writer_leg()
    sc = scale()
    i7 = (pd.expected_bar_change(N0_LIVE, N0_LIVE + 4 * 12) < SCALE_BAR)
    # I6 writer half: GREEN when every look carries its strategy's own w_form
    i6_writer_green = all(v["nested_w_form"] == w for w, v in wl.items())
    gates_false = all(v["gates"] is False for v in wl.values())
    plants_all_red = all(all(r["plant_worlds_red"][p] > 0 for p in PLANTS) for r in per)
    r2_clean = all(not r["r2_failures"] for r in per)
    i6_ok = i6_writer_green if a.after_build else not i6_writer_green
    verdict = "PASS" if (r2_clean and plants_all_red and i6_ok and gates_false
                         and i7) else "RED"
    print(json.dumps({"gate": "mc_cl994_nested_count", "prereg": "dd40d5e9",
                      "mode": "after-build" if a.after_build else "on HEAD",
                      "r24": R24, "seeds": per, "writer_leg": wl,
                      "i6_writer_green": i6_writer_green,
                      "i6_gates_false": gates_false, "i7": i7, "scale": sc,
                      "verdict": verdict}, indent=1))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
