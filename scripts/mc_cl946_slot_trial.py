"""Analysis gate for trial E of R-CL946 cycle 2 (F257 / CL-946): do three close slots beat two on this machine?

Pre-registered in research/R-CL946-close-queue-backlog.md section 12 (commit 6f9926cb), before this file existed.

TWO MODES.
  --plants  (the only mode before the trial): proves the gate on synthetic worlds drawn from the record's stamped
            verify-phase hours. RED (true R 1.8) must read "do not adopt" in >= 95% of worlds; GREEN twin (true R
            1.0) must read "adopt" in >= 80% (else the gate prints the run count that reaches 80%); RED-stop (true R
            2.5) must fire the stopping rule by run 20 in >= 95%.
  default   (after R-CL946-2 is ruled and the trial has run): reads the live record's `started` rows carrying
            `concurrent`, the runs' verify-phase stamps and the deaths, and prints the verdict. With no trial rows it
            says so and exits 2.

RULES (verbatim from section 12):
  R = mean verify hours at three / mean at two; its 95% interval by a bootstrap of runs, 10,000 resamples, seed 946.
  ADOPT iff R's upper 95% bound < 1.5 (three beat two iff 3 / R > 2) AND trial deaths per run (MACHINE_STOP and the
  CL-899 command-line death excluded) do not exceed the comparison period's binomial 95% upper bound.
  STOP (checked after every 10 trial runs, from the 10th): R's lower 95% bound > 1.5, or deaths per trial run > 0.39.

Run: py -3.14 scripts/mc_cl946_slot_trial.py --plants [--seed N ...] [--worlds N]
     py -3.14 scripts/mc_cl946_slot_trial.py            # the trial's own verdict, after it has run
Reads the live record and run outputs; writes nothing.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import close_phases as CP  # noqa: E402
from adaptive_apex.governance import close_queue as CQ  # noqa: E402

R24 = {
    "red": [
        "--plants RED: synthetic worlds with a true R of 1.8 (three slots slow each run by 1.8x); the gate must read "
        "'do not adopt' in >= 95% of worlds.",
        "--plants RED-stop: true R 2.5; the stopping rule must fire by run 20 in >= 95% of worlds.",
    ],
    "green": [
        "--plants GREEN twin: the same draws with a true R of 1.0; the gate must read 'adopt' in >= 80% of worlds.",
    ],
    "same_path": (
        "One world per draw: both arms resample the record's stamped verify hours; RED, GREEN and RED-stop differ only "
        "in the true R multiplying the three-slot arm, and every arm goes through the same decide() and stop()."),
    "seeds": {"fixed": [946, 20261120], "fresh": "none: the plants prove the gate; the trial is the experiment"},
}

N_TRIAL = 40
N_COMPARE = 40
BOOT = 10_000
BOOT_SEED = 946
R_BAR = 1.5
DEATH_STOP = 0.39
WORLDS = 1000


def ratio_interval(three, two, rng, boot=BOOT):
    three, two = np.asarray(three, float), np.asarray(two, float)
    a = three[rng.integers(0, len(three), (boot, len(three)))].mean(axis=1)
    b = two[rng.integers(0, len(two), (boot, len(two)))].mean(axis=1)
    r = a / b
    return float(np.quantile(r, 0.025)), float(np.quantile(r, 0.975)), float(three.mean() / two.mean())


def binom_upper(k, n, z=1.96):
    """Wilson 95% upper bound on a rate."""
    if n == 0:
        return 1.0
    p = k / n
    c = (p + z * z / (2 * n) + z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)
    return min(1.0, c)


def decide(three, two, deaths_trial, n_trial, deaths_cmp, n_cmp, rng):
    lo, hi, r = ratio_interval(three, two, rng)
    deaths_ok = (deaths_trial / max(1, n_trial)) <= binom_upper(deaths_cmp, n_cmp)
    return {"adopt": hi < R_BAR and deaths_ok, "R": r, "lo": lo, "hi": hi, "deaths_ok": deaths_ok}


def stop_at(three, two, deaths_by_run, rng):
    """The first checkpoint (10, 20, ...) at which the stopping rule fires, or None."""
    for k in range(10, len(three) + 1, 10):
        lo, _hi, _r = ratio_interval(three[:k], two, rng)
        if lo > R_BAR or sum(deaths_by_run[:k]) / k > DEATH_STOP:
            return k
    return None


def stamped_verify_hours(root=None):
    rows = CQ.read(CQ.record_path(root))
    out = []
    for r in CP.runs(rows):
        p = Path(r["output"]) if r.get("output") else None
        if not r.get("ended") or not p or not p.exists():
            continue
        v = CP.split(p.read_text(encoding="utf-8", errors="replace"), ended=r["ended"])["seconds"].get("verify")
        if v:
            out.append(v / 3600.0)
    return out


def plants(pool, seed, worlds):
    rng = np.random.default_rng(seed)
    pool = np.asarray(pool, float)
    p_death = 0.195                       # the record's per-run death rate (section 0); deaths do not differ by arm
    res = {}
    for name, true_r in (("RED", 1.8), ("GREEN", 1.0), ("RED_STOP", 2.5)):
        adopt = stops = 0
        for _ in range(worlds):
            two = rng.choice(pool, N_COMPARE)
            three = rng.choice(pool, N_TRIAL) * true_r
            d3 = (rng.random(N_TRIAL) < p_death).astype(int)
            d2 = int((rng.random(N_COMPARE) < p_death).sum())
            if name == "RED_STOP":
                k = stop_at(three, two, d3, rng)
                stops += int(k is not None and k <= 20)
            else:
                adopt += int(decide(three, two, int(d3.sum()), N_TRIAL, d2, N_COMPARE, rng)["adopt"])
        res[name] = (stops if name == "RED_STOP" else adopt) / worlds
    verdict = {"RED_reads_do_not_adopt": 1 - res["RED"] >= 0.95, "GREEN_reads_adopt": res["GREEN"] >= 0.80,
               "RED_STOP_fires_by_20": res["RED_STOP"] >= 0.95}
    out = {"seed": seed, "worlds": worlds, "adopt_share_RED": res["RED"], "adopt_share_GREEN": res["GREEN"],
           "stop_by_20_share_RED_STOP": res["RED_STOP"], "verdict": verdict}
    if not verdict["GREEN_reads_adopt"]:
        for n in (60, 80, 120, 160, 240):
            hits = 0
            for _ in range(200):
                two = rng.choice(pool, n)
                three = rng.choice(pool, n)
                hits += int(ratio_interval(three, two, rng, boot=2000)[1] < R_BAR)
            if hits / 200 >= 0.80:
                out["runs_a_side_for_80pct_power"] = n
                break
        else:
            out["runs_a_side_for_80pct_power"] = "> 240"
    return out


def trial(root=None):
    rows = CQ.read(CQ.record_path(root))
    tagged = [r for r in rows if r.get("event") == "started" and r.get("concurrent") is not None]
    if not tagged:
        return None
    raise SystemExit("trial rows exist: the trial reader is built with the trial's own build (section 12), "
                     "after R-CL946-2; this gate does not guess its form")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plants", action="store_true")
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root")
    a = ap.parse_args(argv)
    if not a.plants:
        if trial(a.root) is None:
            print("NO TRIAL DATA: no started row carries `concurrent`; the trial waits on R-CL946-2")
            return 2
    pool = stamped_verify_hours(a.root)
    results = [plants(pool, s, a.worlds) for s in (a.seed or R24["seeds"]["fixed"])]
    ok = all(all(r["verdict"].values()) for r in results)
    payload = {"pool_n": len(pool), "pool_hours": sorted(round(x, 3) for x in pool), "results": results, "pass": ok}
    print(json.dumps(payload, indent=1) if a.json else "\n".join(
        [f"POOL {len(pool)} stamped verify hours: {payload['pool_hours']}"]
        + [json.dumps(r) for r in results] + ["PASS" if ok else "FAIL"]))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
