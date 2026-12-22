"""R-CL1416-3 gate: does the settle rule S1' (two consecutive identical reads
AND the creation loop ran between them) settle a closed phase on the verdict a
complete read would give, at least as often as S1 and S2? Pre-registration:
research/R-CL1416-3-g3-readings.md section 4 (commit 9308d0af), written before
this file. F336 / CL-1416, G3's P2 reading.

Inputs measured at run time (derived from data): the arrival-lag histogram in
research/data/R-CL1416/r3_step1_pool_lag_2026-12-22.txt (lower bound; the upper
bound as sensitivity) and the creation loop's down-day rate from the live
data/loop_state/bg_progress.jsonl, 2026-10-13..2026-12-21. Fixed inputs (1807's
live measure): 161 episodes a day, table share 0.106, incumbent yield 0.754.

Usage:
  py -3.14 scripts/mc_r_cl1416_3_settle.py --live <live root> --fresh YYYYMMDD [--out F]
  py -3.14 scripts/mc_r_cl1416_3_settle.py --live <live root> --fresh YYYYMMDD --plant-coinflip
Determinism: seeded numpy generators; no clock is read (the fresh seed is passed).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from datetime import date, timedelta

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": ["--plant-coinflip: S1' replaced by a fair coin per phase; C1 must fail on at least one seed"],
    "green": ["S1, S1' and S2 scored on C1 and C2 at every d, lower-bound lags; upper-bound lags reported"],
    "same_path": "adaptive_apex/prospecting/cutover_comparison.tick settle rule (two identical reads), "
                 "the (b) verdict table >= incumbent with ties passing, data/trials/kc4_pool.jsonl lag",
    "seeds": {"fixed": [1416, 1876], "fresh": "the run day as YYYYMMDD"},
}

PHASE_DAYS = 92
LATE_DAYS = 8
PER_DAY = 161.0
SHARE = 0.106
P_INC = 0.754
DELTAS = (-0.02, -0.01, 0.0, 0.01, 0.02)
PHASES = 2000
K_MAX = 30
HORIZON = 60
LAG_FILE = REPO / "research/data/R-CL1416/r3_step1_pool_lag_2026-12-22.txt"


def lag_pmf(bound: str) -> np.ndarray:
    text = LAG_FILE.read_text(encoding="utf-8")
    sec = text.split(f"lag {bound} bound")[1].split("lag ")[0] if bound == "lower" else \
        text.split("lag upper bound")[1].split("rows placed")[0]
    counts = {int(k): int(v) for k, v in re.findall(r"^\s+(\d+):\s+(\d+)", sec, re.M)}
    pmf = np.zeros(max(counts) + 1)
    for k, v in counts.items():
        pmf[k] = v
    return pmf / pmf.sum()


def down_rate(live: pathlib.Path, start: str = "2026-10-13", end: str = "2026-12-21") -> dict:
    days = set()
    with open(live / "data/loop_state/bg_progress.jsonl", encoding="utf-8") as fh:
        for line in fh:
            i = line.find('"t": "')
            if i >= 0:
                days.add(line[i + 6:i + 16])
    d0, d1 = date.fromisoformat(start), date.fromisoformat(end)
    span = [(d0 + timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1)]
    down = [d for d in span if d not in days]
    return {"window": [start, end], "days": len(span), "down": len(down), "down_days": down,
            "q": len(down) / len(span)}


def simulate(rng, pmf: np.ndarray, q: float, d: float, plant: bool) -> dict:
    P, L = PHASES, len(pmf)
    p_tab = P_INC * (1 + d)
    p_off = (P_INC - SHARE * p_tab) / (1 - SHARE)
    early_days = PHASE_DAYS - LATE_DAYS
    # early rows: all arrived by the boundary
    et = rng.poisson(PER_DAY * early_days * SHARE, P)
    eo = rng.poisson(PER_DAY * early_days * (1 - SHARE), P)
    eth, eoh = rng.binomial(et, p_tab), rng.binomial(eo, p_off)
    # up/down per post-boundary day; next up day for each day
    up = rng.random((P, HORIZON)) >= q
    up[:, -1] = True
    nxt = np.empty((P, HORIZON), dtype=int)
    nxt[:, -1] = HORIZON - 1
    for t in range(HORIZON - 2, -1, -1):
        nxt[:, t] = np.where(up[:, t], t, nxt[:, t + 1])
    # arrivals by effective day, offset so day -LATE_DAYS is index 0
    OFF = LATE_DAYS
    arr = np.zeros((P, 4, OFF + HORIZON), dtype=np.int64)   # tab_n, tab_hit, off_n, off_hit
    for j in range(1, LATE_DAYS + 1):
        nt = rng.poisson(PER_DAY * SHARE, P)
        no = rng.poisson(PER_DAY * (1 - SHARE), P)
        ht, ho = rng.binomial(nt, p_tab), rng.binomial(no, p_off)
        for src, (n_all, n_hit) in enumerate(((nt, ht), (no, ho))):
            for is_hit, n in ((1, n_hit), (0, n_all - n_hit)):
                lags = rng.multinomial(n, pmf)          # (P, L)
                for lag in range(L):
                    c = lags[:, lag]
                    if not c.any():
                        continue
                    a = -j + lag
                    if a >= 0:
                        eff = nxt[np.arange(P), min(a, HORIZON - 1)]
                    else:
                        eff = np.full(P, a)
                    idx = eff + OFF
                    np.add.at(arr[:, 2 * src], (np.arange(P), idx), c)
                    if is_hit:
                        np.add.at(arr[:, 2 * src + 1], (np.arange(P), idx), c)
    cum = np.cumsum(arr, axis=2)
    base = np.stack([et, eth, eo, eoh], axis=1)

    def read(k):        # arrivals up to day k-1
        i = k - 1 + OFF
        return base + (cum[:, :, i] if i >= 0 else 0)

    def verdict(s):
        tab_rate = s[:, 1] / np.maximum(s[:, 0], 1)
        inc_rate = (s[:, 1] + s[:, 3]) / np.maximum(s[:, 0] + s[:, 2], 1)
        return tab_rate >= inc_rate

    complete = verdict(base + cum[:, :, -1])
    reads = [read(k) for k in range(K_MAX + 1)]
    v = [verdict(r) for r in reads]
    out = {}
    s2 = v[0]
    out["S2"] = {"mismatch": float(np.mean(s2 != complete)), "delay": 0.0}
    for name, need_up in (("S1", False), ("S1'", True)):
        fin = np.full(P, -1)
        for k in range(1, K_MAX + 1):
            same = np.all(reads[k] == reads[k - 1], axis=1)
            ok = same & (up[:, k - 1] if need_up else True) & (fin < 0)
            fin[ok] = k
        settled = fin >= 0
        fv = np.array([v[k][i] if k >= 0 else False for i, k in enumerate(fin)])
        if plant and name == "S1'":
            fv = rng.random(P) < 0.5
        mism = (~settled) | (fv != complete)
        out[name] = {"mismatch": float(np.mean(mism)), "unsettled": int((~settled).sum()),
                     "delay": float(np.mean(np.where(settled, fin, K_MAX)))}
    out["late_flip_possible"] = float(np.mean(v[0] != complete))
    return out


def run(seeds, pmf, q, plant):
    per = []
    for seed in seeds:
        res = {}
        for d in DELTAS:
            rng = np.random.default_rng([seed, int(round(d * 1000)) + 1000])
            res[str(d)] = simulate(rng, pmf, q, d, plant)
        c1 = all(res[k]["S1'"]["mismatch"] <= 0.01 for k in res)
        c2 = all(res[k]["S1'"]["mismatch"] <= res[k]["S2"]["mismatch"] for k in res)
        per.append({"seed": seed, "by_d": res, "criteria": {"C1": c1, "C2": c2}})
    return per


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--fresh", type=int, required=True)
    ap.add_argument("--plant-coinflip", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    dr = down_rate(pathlib.Path(a.live))
    lower, upper = lag_pmf("lower"), lag_pmf("upper")
    per = run(seeds, lower, dr["q"], a.plant_coinflip)
    passes = all(all(x["criteria"].values()) for x in per)
    if a.plant_coinflip:
        outcome = "RED-AS-EXPECTED" if any(not x["criteria"]["C1"] for x in per) else "VOID (plant not caught)"
        sens = None
    else:
        outcome = "PASS" if passes else "FAIL"
        sens = run(seeds, upper, dr["q"], False)
    out = {"gate": "mc_r_cl1416_3_settle", "prereg": "9308d0af", "r24": R24, "seeds": seeds,
           "phases": PHASES, "deltas": list(DELTAS), "lag_pmf_lower": lower.round(6).tolist(),
           "lag_pmf_upper": upper.round(6).tolist(), "down_rate": dr, "per_seed": per,
           "upper_bound_sensitivity": sens, "outcome": outcome}
    text = json.dumps(out, indent=1, sort_keys=True) + "\n"
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        write_record(text, a.out)
    print(json.dumps({"outcome": outcome, "q": dr["q"], "per_seed": [
        {"seed": x["seed"], "crit": x["criteria"],
         "mismatch": {d: {r: x["by_d"][d][r]["mismatch"] for r in ("S2", "S1", "S1'")} for d in x["by_d"]},
         "delay_S1'": {d: x["by_d"][d]["S1'"]["delay"] for d in x["by_d"]}} for x in per],
        "upper_sens": None if sens is None else [
            {"seed": x["seed"], "crit": x["criteria"],
             "mismatch_S1'": {d: x["by_d"][d]["S1'"]["mismatch"] for d in x["by_d"]},
             "mismatch_S2": {d: x["by_d"][d]["S2"]["mismatch"] for d in x["by_d"]}} for x in sens]},
        indent=1))
    if a.plant_coinflip:
        return 0 if outcome == "RED-AS-EXPECTED" else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
