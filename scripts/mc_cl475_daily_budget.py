"""R-CL475-1 (ledger addendum 1024; CL-475, CL-488) — the gate for the daily
budget and for removing the preparation waste.

Research note: research/R-F07-hunt-allocator-learner.md section 9. Every
invariant was written before the first run. A plant is the failure the ruling
or the literature names, and it must turn its own invariant RED.

  I1  THE FIRST PLANT (1024 (ii)): the fabric hand-off. Over random worlds of
      gate records, restarts and skipping sweeps, the hand-off's own reader
      (`adaptive_apex/prospecting/handoff.py` `gate_finding`), run over the
      file a skipping loop writes, gives every spawned strategy the state the
      LATEST measurement of its record gives, and never reads "unmeasured"
      for a record that was ever measured. Every record carries the day it
      was last gated.
      (A first plant, stale_wins - the file carried in OVER this sweep's
      measurements - never fired: the loop writes the file from the same
      records mid-sweep and at the end, so the file is never older than the
      process. It described no reachable failure and was replaced by
      stamp_all before any result was used.)
  I2  CL-488: the budget is a function of the arm table alone. Worlds with
      the same arm table and different throughput histories give one day
      budget.
  I3  Per DAY, never per sweep: over a day of sweeps with the shadow rotation
      moving, the cells charged never exceed the day budget, and no arm
      exceeds its own daily capacity (+1 for rounding).
  I4  The skip changes no outcome: over random queue walks, the cells a
      skipping sweep RUNS equal the cells a preparing sweep runs, quota looks
      included, and no daily instrument is ever skipped.
  I5  The waste, measured on tick 288's shape (556/563/157 instruments per
      intraday arm, one cell per intraday arm): preparations with and without
      the skip, REPORTED. It passes when the skip prepares fewer.

Run:  py -3.14 scripts/mc_cl475_daily_budget.py [--plant NAME] [--seed N] [--all]
Exit 0 GREEN, 1 RED.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.prospecting.handoff import gate_finding          # noqa: E402
from adaptive_apex.research import hunt_allocation as ha            # noqa: E402
from adaptive_apex.research import sweep_preparation as swp         # noqa: E402

R24 = {
    "red": ["--plant no_carry: the gate file written from the process's records only -> I1 RED",
            "--plant stamp_all: every record dated with the run day, carried or not -> I1 RED",
            "--plant sweep_mode: the retired self-measured per-sweep budget -> I2 RED",
            "--plant per_arm_only: each arm's spend subtracted, no day total -> I3 RED",
            "--plant skip_quota: the skip ignores a pending quota look -> I4 RED",
            "--plant skip_daily: the daily interval skipped like intraday -> I4 RED"],
    "green": ["I1-I5 on the shipped modules, healthy"],
    "same_path": ("each plant swaps ONE function on the path the loop uses: the "
                  "carry, the budget, the day clamp, the skip"),
    "seeds": {"fixed": [20261024, 11], "fresh": "the run day"},
}

OUT = REPO / "artifacts" / "mc_cl475_daily_budget"
IVS = ("1d", "8h", "4h", "1h", "15m")


def _state(finding: str) -> str:
    return ("ready" if finding.startswith("gate: ready") else
            "not-ready" if finding.startswith("gate: not-ready") else "unmeasured")


# --------------------------------------------------------------------- I1
def _carry(records, prev, plant):
    if plant == "no_carry":
        return
    swp.carry_in(records, prev)


def i1(rng, plant):
    worlds, bad_state, unmeasured, undated = 120, 0, 0, 0
    for _ in range(worlds):
        syms = [f"S{i}.CC" for i in range(int(rng.integers(8, 20)))]
        keys = [f"{s}@{iv}@eodhd" for s in syms for iv in IVS]
        truth, last_day = {}, {}
        file = None
        records = {}
        for day in range(1, 8):
            on = f"2026-11-{day:02d}"
            if day == 1 or rng.random() < 0.4:      # a restart: a new process
                records = {}
            _carry(records, file, plant)
            # this sweep measures the daily keys and a random subset of the rest
            for k in keys:
                if k.split("@")[1] == "1d" or rng.random() < 0.3 or day == 1:
                    ready = bool(rng.random() < 0.6)
                    records[k] = ({"ready": True} if ready else
                                  {"ready": False, "hard_fails": ["stale"]})
                    truth[k], last_day[k] = ("ready" if ready else "not-ready"), on
            if plant == "stamp_all":
                for rec in records.values():
                    rec["gated_on"] = on
            else:
                swp.stamp_out(records, on)
            file = json.loads(json.dumps({"run_on": on, "records": records}))
        recs = file["records"]
        for k in keys:
            sym, iv = k.split("@")[0], k.split("@")[1]
            st = _state(gate_finding(recs, sym, iv))
            if st == "unmeasured":
                unmeasured += 1
            elif st != truth[k]:
                bad_state += 1
            rec = recs.get(k) or {}
            if rec.get("gated_on") != last_day[k]:
                undated += 1
    return {"worlds": worlds, "wrong_state": bad_state, "unmeasured": unmeasured,
            "wrong_gated_on": undated,
            "ok": bad_state == 0 and unmeasured == 0 and undated == 0}


# --------------------------------------------------------------------- I2
ARM_TABLE = {"equity@1d": 563, "crypto@1d": 556, "forex@1d": 157,
             "crypto@15m": 556, "crypto@1h": 556, "crypto@4h": 556, "crypto@8h": 556,
             "equity@15m": 563, "equity@1h": 563, "equity@4h": 563, "equity@8h": 563,
             "forex@15m": 157, "forex@1h": 157, "forex@4h": 157, "forex@8h": 157}
N_EFFECTS = 22


def _history(rng, per_day, days=14, on="2026-11-02"):
    rows = []
    d0 = _dt.date.fromisoformat(on)
    for k in range(1, days + 1):
        d = (d0 - _dt.timedelta(days=k)).isoformat()
        for i in range(int(per_day * rng.uniform(0.5, 1.5))):
            rows.append({"cell": f"S{i}.US|trend|{d}", "outcome": "toll gate: 1bps"})
    return rows


def _day_budget(rows, plant, on="2026-11-02"):
    if plant == "sweep_mode":
        return ha.budget_per_sweep(rows, on=on, fallback=0.0)[0]
    return ha.day_budget(ARM_TABLE, n_effects=N_EFFECTS)[0]


def i2(rng, plant):
    budgets = {_day_budget(_history(rng, per_day), plant)
               for per_day in (20, 80, 200, 800)}
    return {"distinct_budgets": sorted(budgets), "ok": len(budgets) == 1}


# --------------------------------------------------------------------- I3
def _plan(rows, plans, tick, plant, on):
    b, basis = ha.day_budget(ARM_TABLE, n_effects=N_EFFECTS)
    spent, sb = ha.spent_on_day(rows, plans, on=on)
    if plant == "per_arm_only":
        spent_for_total = {}                     # the day total is not clamped
        p = ha.build_plan(progress_rows=rows, cells_by_arm=ARM_TABLE,
                          n_effects=N_EFFECTS, tick_ordinal=tick, on=on,
                          phase="2026-Q4", density_gate=(True, "gate"),
                          quota=([], {}), day={"budget": b, "basis": basis,
                                               "spent": spent_for_total})
        cap = ha.capacity_per_arm(ARM_TABLE, n_effects=N_EFFECTS)
        for a, v in p["arms"].items():           # each arm only clamped per arm
            v["cells"] = int(max(0, min(v["cells"], cap.get(a, 0) - spent.get(a, 0))))
    else:
        p = ha.build_plan(progress_rows=rows, cells_by_arm=ARM_TABLE,
                          n_effects=N_EFFECTS, tick_ordinal=tick, on=on,
                          phase="2026-Q4", density_gate=(True, "gate"),
                          quota=([], {}), day={"budget": b, "basis": basis,
                                               "spent": spent, "spent_basis": sb})
    p["progress_rows_at_start"] = len(rows)
    return p, b


def i3(rng, plant):
    on = "2026-11-02"
    rows = [{"cell": f"A{i}.US|trend|2026-10-{(i % 28) + 1:02d}",
             "outcome": "judged: PASSED FINAL PASS" if i % 50 == 0 else "toll gate: 1bps"}
            for i in range(600)]                 # a history so arms have indices
    rows += [{"cell": f"B{i}.FOREX|trend|2026-10-{(i % 28) + 1:02d}",
              "outcome": "judged: PASSED FINAL PASS" if i % 70 == 0 else "toll gate: 1bps"}
             for i in range(400)]
    plans, b_day = [], None
    sweeps = int(rng.integers(4, 9))
    for s in range(sweeps):
        p, b_day = _plan(rows, plans, tick=s + int(rng.integers(0, 100)), plant=plant, on=on)
        plans.append(p)
        for a, v in p["arms"].items():           # the sweep spends what it was given
            cls, iv = a.split("@", 1)
            sfx = {"crypto": ".CC", "forex": ".FOREX"}.get(cls, ".US")
            for i in range(int(v["cells"] * rng.uniform(0.6, 1.0)) if s < sweeps - 1
                           else int(v["cells"])):
                cell = (f"X{s}_{i}{sfx}|trend|2026-11-02" if iv == "1d"
                        else f"X{s}_{i}{sfx}|trend|@{iv}|2026-11-02")
                rows.append({"cell": cell, "outcome": "toll gate: 1bps"})
    spent, _ = ha.spent_on_day(rows, plans, on=on)
    cap = ha.capacity_per_arm(ARM_TABLE, n_effects=N_EFFECTS)
    total = sum(spent.values())
    over_arm = [a for a, n in spent.items() if n > cap.get(a, 0) + 1]
    slack = len(ARM_TABLE)                         # one cell a arm of rounding
    return {"day_budget": b_day, "charged": total, "sweeps": sweeps,
            "arms_over_capacity": over_arm,
            "ok": total <= b_day + slack and not over_arm}


# --------------------------------------------------------------------- I4/I5
def _walk(queue, cap, pending, member, bucket_of, plant, use_skip):
    run_by_arm, ran, prepared = {}, [], 0
    pending = set(pending)
    for spec in queue:
        sym, iv = spec["symbol"], spec["_iv"]
        arm = ha.arm_of(sym, iv)
        if use_skip:
            qok = swp.quota_candidate(sym, bucket_of=bucket_of, quota_pending=pending,
                                      quota_member=member)
            if plant == "skip_quota":
                qok = False
            ivx = "8h" if (plant == "skip_daily" and iv == "1d") else iv
            ok, _ = swp.should_prepare(interval=ivx, arm=arm, run_by_arm=run_by_arm,
                                       cap_by_arm=cap, quota_ok=qok)
            if not ok:
                continue
        prepared += 1
        if spec["refused"]:
            continue
        for eff in spec["cells"]:
            key = (eff, bucket_of.get(sym, "unbucketed"))
            is_q = key in pending and member.get(key, sym) == sym
            if not is_q and run_by_arm.get(arm, 0) >= cap.get(arm, 10 ** 9):
                continue
            run_by_arm[arm] = run_by_arm.get(arm, 0) + 1
            if is_q:
                pending.discard(key)
            ran.append((sym, iv, eff))
    return ran, prepared


def _world(rng, n_by_cls, cap, effects=("trend", "carry", "meanrev", "breakout")):
    queue, bucket_of = [], {}
    sfx = {"crypto": ".CC", "equity": ".US", "forex": ".FOREX"}
    for cls, n in n_by_cls.items():
        for i in range(n):
            sym = f"{cls[:2].upper()}{i}{sfx[cls]}"
            bucket_of[sym] = f"b{int(rng.integers(0, 6))}"
            for iv in IVS:
                k = int(rng.integers(0, len(effects) + 1))
                queue.append({"symbol": sym, "_iv": iv,
                              "refused": bool(rng.random() < 0.12),
                              "cells": list(rng.choice(effects, size=k, replace=False))})
    pending = {(e, f"b{b}") for e in effects for b in range(6) if rng.random() < 0.15}
    syms = list(bucket_of)
    member = {k: syms[int(rng.integers(0, len(syms)))] for k in pending
              if rng.random() < 0.5}
    return queue, bucket_of, pending, member


def i4(rng, plant):
    diffs, daily_skipped = 0, 0
    worlds = 150
    for _ in range(worlds):
        n = {"crypto": int(rng.integers(3, 25)), "equity": int(rng.integers(3, 25)),
             "forex": int(rng.integers(2, 10))}
        cap = {f"{c}@{iv}": int(rng.integers(0, 6)) for c in n for iv in IVS}
        queue, bucket_of, pending, member = _world(rng, n, cap)
        a, _ = _walk(queue, cap, pending, member, bucket_of, plant, use_skip=False)
        b, _ = _walk(queue, cap, pending, member, bucket_of, plant, use_skip=True)
        diffs += (a != b)
        # a daily instrument the skip would refuse is a skipped daily instrument
        rb = {k: 10 ** 6 for k in cap}
        for spec in queue:
            if spec["_iv"] == "1d":
                ivx = "8h" if plant == "skip_daily" else "1d"
                ok, _ = swp.should_prepare(interval=ivx, arm=ha.arm_of(spec["symbol"], "1d"),
                                           run_by_arm=rb, cap_by_arm=cap, quota_ok=False)
                daily_skipped += (not ok)
    return {"worlds": worlds, "worlds_where_runs_differ": diffs,
            "daily_instruments_skipped": daily_skipped,
            "ok": diffs == 0 and daily_skipped == 0}


def i5(rng, plant):
    n = {"crypto": 556, "equity": 563, "forex": 157}
    cap = {f"{c}@{iv}": 1 for c in n for iv in IVS[1:]}
    cap.update({"equity@1d": 86, "forex@1d": 127, "crypto@1d": 1})
    queue, bucket_of, pending, member = _world(rng, n, cap)
    _, before = _walk(queue, cap, pending, member, bucket_of, None, use_skip=False)
    _, after = _walk(queue, cap, pending, member, bucket_of, plant, use_skip=True)
    intraday = sum(1 for s in queue if s["_iv"] != "1d")
    return {"queued": len(queue), "intraday_queued": intraday,
            "prepared_without_skip": before, "prepared_with_skip": after,
            "share_saved": round(1 - after / before, 4), "ok": after < before}


INVARIANTS = {"I1": i1, "I2": i2, "I3": i3, "I4": i4, "I5": i5}
PLANT_TARGET = {"no_carry": "I1", "stamp_all": "I1", "sweep_mode": "I2",
                "per_arm_only": "I3", "skip_quota": "I4", "skip_daily": "I4"}


def run(seed, plant=None):
    res = {}
    for name, fn in INVARIANTS.items():
        rng = np.random.default_rng([seed, int(name[1:])])
        res[name] = fn(rng, plant)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--plant", choices=sorted(PLANT_TARGET))
    ap.add_argument("--seed", type=int)
    ap.add_argument("--all", action="store_true",
                    help="fixed seeds, the fresh seed, and every plant")
    a = ap.parse_args(argv)
    if not a.all:
        seed = a.seed if a.seed is not None else R24["seeds"]["fixed"][0]
        res = run(seed, a.plant)
        print(json.dumps(res, indent=1, default=float))
        return 0 if all(v["ok"] for v in res.values()) else 1
    fresh = int(_dt.date.today().strftime("%Y%m%d"))
    report = {"seeds": {}, "plants": {}}
    green = True
    for s in R24["seeds"]["fixed"] + [fresh]:
        res = run(s)
        report["seeds"][str(s)] = res
        green &= all(v["ok"] for v in res.values())
    for pl, inv in PLANT_TARGET.items():
        res = run(R24["seeds"]["fixed"][0], pl)
        report["plants"][pl] = {"target": inv, "target_red": not res[inv]["ok"],
                                "result": res[inv]}
        green &= not res[inv]["ok"]
    report["verdict"] = "GREEN" if green else "RED"
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(report, indent=1, default=float, sort_keys=True),
                             OUT / f"run_{fresh}.json")
    print(json.dumps({"verdict": report["verdict"],
                      "seeds": {k: {i: v[i]["ok"] for i in v} for k, v in report["seeds"].items()},
                      "plants": {k: v["target_red"] for k, v in report["plants"].items()},
                      "I5": report["seeds"][str(R24["seeds"]["fixed"][0])]["I5"],
                      "I3": report["seeds"][str(R24["seeds"]["fixed"][0])]["I3"]},
                     indent=1, default=float))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
