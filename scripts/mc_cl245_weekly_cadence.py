r"""CL-245 (F75) gate: does the weekly cost-sensitivity loop run ONCE A WEEK
whatever restarts it, and never lose a week to a killed run?

    py -3.14 scripts/mc_cl245_weekly_cadence.py                  # fixed seeds
    py -3.14 scripts/mc_cl245_weekly_cadence.py --seed 281028    # plus one fresh seed
    py -3.14 scripts/mc_cl245_weekly_cadence.py --record         # write the record

Drives the REAL `main` of `scripts/cost_sensitivity_weekly.py` on a simulated
clock: `time.sleep` and the date the loop reads at its edge are the
simulation's, the record folder and latest copy are temporary, and `run_once`
is a two-hour stub that writes the dated summary first-record-stands and
replaces the latest copy, as the real one does. Restarts kill the process and
start a new one at once with `--run-on` the simulated date. The decision rules
are fixed BEFORE this file in `artifacts/mc_cl245_weekly_cadence/
preregistration.md`; read it before changing a check. The record is written
only with --record, through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _real_dt
import importlib.util
import io
import json
import pathlib
import random
import shutil
import sys
import tempfile
import types

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

OUT = REPO / "artifacts" / "mc_cl245_weekly_cadence"
HORIZON_DAYS = 182
RUN_HOURS = 2.0
LAMBDAS = (0.1, 1.0, 3.0)
DRY_RATE = 0.05
WORLDS = 40
FIXED_SEEDS = (7, 11, 245)
I2_MAX_GAP_DAYS = 7.5
I3_MAX_RUNS_PER_WEEK = 1.5
PLANTS = ("no-guard", "start-record", "full-sleep", "count-dry", "folder-only", "dry-takes-record")
BASE = _real_dt.date(2026, 1, 5)


def _load():
    spec = importlib.util.spec_from_file_location("cost_sensitivity_weekly_mc245",
                                                  REPO / "scripts" / "cost_sensitivity_weekly.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class _Kill(Exception):
    pass


class _End(Exception):
    pass


def simulate(restarts, drys, *, plant=None, horizon_days=HORIZON_DAYS):
    """One world: restart times and dry-run times in hours. Returns the
    completed real runs as (run_on, finished_hour) and the killed count."""
    m = _load()
    H = horizon_days * 24.0
    st = {"t": 0.0, "ri": 0, "di": 0}
    restarts = sorted(r for r in restarts if 0 < r < H)
    drys = sorted(d for d in drys if 0 <= d < H)
    completed, killed = [], [0]
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="mc245_"))
    records, latest = tmp / "counterfactual", tmp / "latest.json"
    records.mkdir()

    def day_of(t):
        return (BASE + _real_dt.timedelta(days=int(t // 24))).isoformat()

    def publish(run_on, dry):
        d = records / run_on
        name = "summary_dry.json" if dry and plant not in ("dry-takes-record", "folder-only") else "summary.json"
        if not (d / name).exists():                           # the first record stands
            d.mkdir(exist_ok=True)
            (d / name).write_text(json.dumps({"run_on": run_on, "sample": {"dry_run": dry}}),
                                            encoding="utf-8")
        latest.write_text(json.dumps({"run_on": run_on, "sample": {"dry_run": dry}}), encoding="utf-8")

    def advance(to):
        while st["di"] < len(drys) and drys[st["di"]] <= to:
            dt_ = drys[st["di"]]
            st["di"] += 1
            publish(day_of(dt_), dry=(plant != "count-dry"))
        if st["ri"] < len(restarts) and restarts[st["ri"]] <= to:
            st["t"] = restarts[st["ri"]]
            st["ri"] += 1
            raise _Kill()
        if to >= H:
            st["t"] = H
            raise _End()
        st["t"] = to

    def fake_run_once(*, run_on, **_kw):
        if plant == "start-record":
            publish(run_on, dry=False)
        try:
            advance(st["t"] + RUN_HOURS)
        except _Kill:
            killed[0] += 1
            raise
        publish(run_on, dry=False)
        completed.append((run_on, st["t"]))
        return {"kc4_pool": {"untouched": True}}

    class SimDate(_real_dt.date):
        @classmethod
        def today(cls):
            return cls.fromisoformat(day_of(st["t"]))

    class SimDateTime(_real_dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.combine(BASE, _real_dt.time()) + _real_dt.timedelta(hours=st["t"])

    shim = types.ModuleType("datetime")
    shim.__dict__.update({k: v for k, v in _real_dt.__dict__.items() if not k.startswith("__")})
    shim.date = SimDate
    shim.datetime = SimDateTime

    m.RECORDS = records
    m.LATEST = tmp / "latest_never_written.json" if plant == "folder-only" else latest
    m.run_once = fake_run_once
    m.cs = types.SimpleNamespace(one_line=lambda s: "ok")
    m.time = types.SimpleNamespace(sleep=lambda s: advance(st["t"] + s / 3600.0))
    real_due = m.cadence_due
    if plant == "no-guard":
        m.cadence_due = lambda *a, **k: (True, "plant: no guard", 0)
    elif plant == "full-sleep":
        def full(*a, **k):
            due, why, wait = real_due(*a, **k)
            return (due, why, wait if due else k["cadence_days"])
        m.cadence_due = full
    saved = sys.modules["datetime"]
    sys.modules["datetime"] = shim
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            while True:
                try:
                    m.main(["--run-on", day_of(st["t"]), "--continuous", "--interval-seconds", "604800"])
                    break
                except _Kill:
                    continue
                except _End:
                    break
    finally:
        sys.modules["datetime"] = saved
        shutil.rmtree(tmp, ignore_errors=True)
    return completed, killed[0]


def judge(completed, killed, horizon_days=HORIZON_DAYS):
    """(I1, I2, I3) holds, with the figures."""
    days = [_real_dt.date.fromisoformat(r) for r, _ in completed]
    gaps = [(b - a).days for a, b in zip(days, days[1:])]
    i1 = all(g >= 7 for g in gaps)
    hours = [h for _, h in completed]
    hg = [(b - a) / 24.0 for a, b in zip(hours, hours[1:])]
    if hours:
        hg.append((horizon_days * 24.0 - hours[-1]) / 24.0)
    i2 = bool(hours) and all(g <= I2_MAX_GAP_DAYS for g in hg)
    per_week = (len(completed) + killed) / (horizon_days / 7.0)
    i3 = per_week <= I3_MAX_RUNS_PER_WEEK
    return {"I1": i1, "I2": i2, "I3": i3, "min_gap_days": min(gaps) if gaps else None,
            "max_gap_days": round(max(hg), 3) if hg else None, "runs_per_week": round(per_week, 3),
            "completed": len(completed), "killed": killed}


def worlds(seed, n=WORLDS):
    rng = random.Random(seed)
    for lam in LAMBDAS:
        for w in range(n):
            H = HORIZON_DAYS * 24.0
            rs, t = [], 0.0
            while True:
                t += rng.expovariate(lam / 24.0)
                if t >= H:
                    break
                rs.append(t)
            ds, t = [], 0.0
            while True:
                t += rng.expovariate(DRY_RATE / 24.0)
                if t >= H:
                    break
                ds.append(t)
            yield f"lambda={lam} world={w}", rs, ds


S_DRY_FIRST = ("S-DRY-FIRST", [7 * 24 + 5.0], [7 * 24.0])
S_DRY_TWICE = ("S-DRY-TWICE", [9 * 24 + 5.0], [7 * 24.0, 8 * 24 + 6.0])


def run_arm(seeds, plant=None, n=WORLDS):
    fails, tally = [], {"worlds": 0}
    for name, rs, ds in [S_DRY_FIRST, S_DRY_TWICE] + [w for s in seeds for w in worlds(s, n)]:
        c, k = simulate(rs, ds, plant=plant)
        j = judge(c, k)
        tally["worlds"] += 1
        for inv in ("I1", "I2", "I3"):
            if not j[inv]:
                tally[inv] = tally.get(inv, 0) + 1
                if len(fails) < 5:
                    fails.append({"world": name, "broke": inv, **j})
    return fails, tally


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, action="append", default=[])
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--plant-worlds", type=int, default=10)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS) + a.seed
    fails, tally = run_arm(seeds, n=a.worlds)
    print(f"twin (the build): {tally}")
    plants = {}
    for p in PLANTS:
        pf, pt = run_arm([FIXED_SEEDS[0]], plant=p, n=a.plant_worlds)
        plants[p] = {"red": bool(pf), "tally": pt, "first": pf[:1]}
        print(f"plant {p}: {'RED' if pf else 'GREEN (unfireable?)'} {pt}")
    green = not fails and all(v["red"] for v in plants.values())
    report = {"gate": "mc_cl245_weekly_cadence", "seeds": seeds, "worlds_per_lambda": a.worlds,
              "lambdas": list(LAMBDAS), "dry_rate": DRY_RATE, "twin": {"tally": tally, "fails": fails},
              "plants": plants, "verdict": "GREEN" if green else "RED"}
    print("VERDICT:", report["verdict"])
    for f in fails:
        print("  twin broke:", f)
    if a.record:
        from adaptive_apex.governance import gate_report
        tag = "_".join(str(s) for s in seeds)
        print("record:", gate_report.write_record(json.dumps(report, indent=1, sort_keys=True),
                                                  OUT / f"run_seeds_{tag}.json"))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
