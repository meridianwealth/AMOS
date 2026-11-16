"""MONTE CARLO gate for the weekly trading headline (F168 / CL-685, R-CL685-1).

    py -3.14 scripts/mc_cl685_trading_headline.py              # seeds 7, 11, and 685
    py -3.14 scripts/mc_cl685_trading_headline.py --seed N     # plus a fresh seed
    py -3.14 scripts/mc_cl685_trading_headline.py --plant P    # run one plant as the reader; RED is success

The headline moves no threshold and no policy. What can be wrong is the READER, so
each world is a random planted paper book and creation ledger whose TRUE counts are
known by construction, and each plant is a reader built on a trap this estate has
measured. The shipped reader (`reporting/trading_headline.measure`) must read every
world's truth; every plant must miss it on at least PLANT_RED_AT of worlds.

DECISION RULE (pre-registered): adopt iff the shipped reader matches truth on 100%
of worlds for every seed, and every plant is RED (misses truth on >= PLANT_RED_AT of
worlds) on every seed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.reporting import trading_headline as TH  # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_cl685_trading_headline.json"
SEEDS = (7, 11, 685)
WORLDS = 60
#: A plant is RED when it misses truth on at least this share of worlds. Chosen a
#: priori: every world carries each trap with probability >= 0.6, so a reader that
#: falls for the trap misses well above half; 0.5 leaves margin for worlds that miss
#: the trap by chance.
PLANT_RED_AT = 0.5
MONDAY = "2026-11-16"
START, END = "2026-11-09", "2026-11-15"

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "last-row: trades read from the LAST row of each (strategy, last_date) step; "
        "a replay writes 0, so a traded step whose last row is a replay reads 0 "
        "(measured 2026-11-16: 5 trades against 66)",
        "no-asof: rows and passes dated after the week's Sunday are read, so a "
        "headline for a closed week moves when later records land",
        "pooled: hold and timing trades and passes counted together, so the ruled "
        "split (timing and hold apart) is lost",
    ],
    "green": "the shipped reader: max per step, as of the week's Sunday, hold apart",
    "decision": "adopt iff GREEN matches truth on every world of every seed and each plant misses "
                "truth on >= PLANT_RED_AT of worlds on every seed",
}


def _world(rng):
    """(t1 rows, pass rows, truth) for one random planted estate."""
    t1, passes = [], []
    truth = {"trades_timing": 0, "trades_hold": 0, "traded": set(), "created_timing": 0, "created_hold": 0}
    days = [(dt.date(2026, 11, 2) + dt.timedelta(days=i)).isoformat() for i in range(16)]  # to 11-17
    for i in range(rng.randint(4, 12)):
        hold = rng.random() < 0.4
        sid = f"HOLD-{i}-1d" if hold else f"S-BG-{i}"
        for d in rng.sample(days, rng.randint(2, 8)):
            n = 1 if rng.random() < 0.5 else 0
            t1.append({"strategy_id": sid, "held": bool(n), "equity": 1.0, "last_date": d, "trades_this_step": n})
            if n and rng.random() < 0.6:     # a replay of the traded step, writing 0
                t1.append({"strategy_id": sid, "held": True, "equity": 1.0, "last_date": d, "trades_this_step": 0})
            if n and START <= d <= END:
                truth["trades_hold" if hold else "trades_timing"] += 1
                if not hold:
                    truth["traded"].add(sid)
    for j in range(rng.randint(2, 10)):
        hold = rng.random() < 0.4
        d = rng.choice(days)
        passes.append({"strategy_id": f"HOLD-P{j}" if hold else f"BG-{j}",
                       "family": "buy_and_hold" if hold else "ma_cross", "run_on": d})
        if START <= d <= END:
            truth["created_hold" if hold else "created_timing"] += 1
    truth["traded"] = len(truth["traded"])
    return t1, passes, truth


def _read(rows_t1, rows_pass, plant):
    """(trades_timing, trades_hold, traded, created_timing, created_hold) by a reader."""
    if plant is None:
        # The shipped reader, fed the world IN MEMORY: its two store readers are
        # swapped for the run and restored, so the gate writes no file but its
        # record (the store reads themselves are pinned by the unit tests).
        keep = TH._t1_rows, TH._passes
        TH._t1_rows, TH._passes = (lambda _root: rows_t1), (lambda _root: rows_pass)
        try:
            h = TH.measure("<in memory>", day=MONDAY)
        finally:
            TH._t1_rows, TH._passes = keep
        return (h.trades_timing, h.trades_hold, h.timing_legs_traded, h.created_timing, h.created_hold)
    end = "9999-12-31" if plant == "no-asof" else END
    step = {}
    for r in rows_t1:
        if r["last_date"] > end:
            continue
        k = (r["strategy_id"], r["last_date"])
        n = r["trades_this_step"]
        step[k] = n if plant == "last-row" else max(step.get(k, 0), n)
    wk = {k: n for k, n in step.items() if k[1] >= START and n}
    hold = (lambda s: False) if plant == "pooled" else TH.is_hold_leg
    tt = sum(n for (s, _), n in wk.items() if not hold(s))
    th = sum(n for (s, _), n in wk.items() if hold(s))
    traded = len({s for (s, _) in wk if not hold(s)})
    ps = [p for p in rows_pass if START <= p["run_on"] <= end]
    ph = (lambda p: False) if plant == "pooled" else (lambda p: p["family"] == "buy_and_hold")
    return (tt, th, traded, sum(1 for p in ps if not ph(p)), sum(1 for p in ps if ph(p)))


def run(seeds, readers):
    out = {}
    for seed in seeds:
        rng = random.Random(seed)
        worlds = [_world(rng) for _ in range(WORLDS)]
        per = {}
        for name in readers:
            miss = 0
            for t1, ps, tr in worlds:
                want = (tr["trades_timing"], tr["trades_hold"], tr["traded"], tr["created_timing"], tr["created_hold"])
                miss += _read(t1, ps, None if name == "green" else name) != want
            per[name] = miss / WORLDS
        out[seed] = per
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append", default=[])
    ap.add_argument("--plant", choices=["last-row", "no-asof", "pooled"])
    a = ap.parse_args(argv)
    seeds = list(SEEDS) + a.seed
    if a.plant:
        res = run(seeds, ["green", a.plant])
        ok = all(r["green"] == 0 for r in res.values())
        red = all(r[a.plant] >= PLANT_RED_AT for r in res.values())
        print(json.dumps(res, indent=1))
        print(f"PLANT {a.plant}: {'RED (success)' if red else 'NOT RED'}")
        return 1 if (ok and red) else 0          # a plant run is RED by design: exit 1
    res = run(seeds, ["green", "last-row", "no-asof", "pooled"])
    green = all(r["green"] == 0 for r in res.values())
    plants = all(r[p] >= PLANT_RED_AT for r in res.values() for p in ("last-row", "no-asof", "pooled"))
    verdict = "GREEN" if green and plants else "RED"
    rec = {"gate": "mc_cl685_trading_headline", "seeds": seeds, "worlds": WORLDS,
           "plant_red_at": PLANT_RED_AT, "miss_rate": {str(k): v for k, v in res.items()},
           "verdict": verdict, "R24": R24}
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(rec, indent=1) + "\n", ARTIFACT)
    print(json.dumps(rec["miss_rate"], indent=1))
    print(f"VERDICT {verdict}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
