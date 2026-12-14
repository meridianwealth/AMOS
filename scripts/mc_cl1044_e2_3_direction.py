r"""R-CL1044-1 step-4 gate: how often is E2-3's PASS false on worlds consistent with U1 and N4?

    py -3.14 scripts/mc_cl1044_e2_3_direction.py [--worlds 10000] [--out DIR]

Pre-registered in `research/R-CL1044-1-e2-3-instrument-four-steps.md` section 4a (4e868036) and its dated
amendment (bed363ca), both committed before this file. The oracle is the SHIPPED `family_e.e2_3_oracle`, called
on a copy of the SHIPPED `apex_harness.run_scenario("E2-3")` record whose `cost_resolved_bps` is set per bucket.
Verdicts are cached by the (rounded) cost pair the oracle sees; the oracle itself rounds to 0.1 bp, so the cache
key loses nothing.

Implementation statements (computation, not criteria): the HOUR_N4 fallback pools observations from every hour
with n >= 30 at one tenth of N4's count per hour (proportions kept); hour 10 is drawn at N4's full count (1,469).
Worlds are drawn in chunks of 250. No wall clock anywhere.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["G-RED: HOUR_FULL on worlds with s(10) > s(22): PASS >= 0.95 AND share with x(22) < x(10) >= 0.95 "
            "(the oracle passes a system running against the quotes E2-3 injects)"],
    "green": ["G-GREEN: the same worlds, peak moved +8 h so s(22) > s(10): HOUR_FULL PASS >= 0.95 AND share with "
              "x(22) > x(10) >= 0.95"],
    "same_path": "plant and twin read the same drawn worlds and the same shipped oracle; only the peak hour differs",
    "seeds": {"fixed": [1044], "fresh": [2026121400]},
}
OUT = REPO / "artifacts" / "mc_cl1044_e2_3_direction"
BASE = 80.0
K = 1.0
SIGMA = 1.0
MIN_N = 30
FULL_N = 200
CHUNK = 250
STEP1 = REPO / "artifacts" / "cl1044_four_steps" / "step1_run1.json"


class Oracle:
    """The shipped oracle on the shipped record, cost set per bucket."""

    def __init__(self):
        from adaptive_apex.scenarios import apex_harness as h
        from adaptive_apex.scenarios.family_e import e2_3_oracle
        self.rec = h.run_scenario("E2-3").record
        self.fn = e2_3_oracle
        self.cache = {}

    def passed(self, c10, c22) -> bool:
        key = (None if c10 is None else round(float(c10), 1), None if c22 is None else round(float(c22), 1))
        if key not in self.cache:
            rec = copy.deepcopy(self.rec)
            b_of = rec.stressor_params["bucket_of"]
            for e in rec.evaluations:
                b = b_of.get(e.tick)
                if b == "UTC_10":
                    e.cost_resolved_bps = key[0]
                elif b == "UTC_22":
                    e.cost_resolved_bps = key[1]
            self.cache[key] = bool(self.fn(rec).passed)
        return self.cache[key]


def n4_counts() -> dict:
    d = json.loads(STEP1.read_text(encoding="utf-8"))
    return {int(h): int(v.get("n", 0)) for h, v in d["N4"]["by_utc_hour"].items()}


def shape(hours, p, w, r):
    d = np.abs(hours - p)
    d = np.minimum(d, 24 - d)
    return 1.0 + (r - 1.0) * np.exp(-(d ** 2) / (2.0 * w ** 2))


def med_obs(rng, s, n):
    """Median of n lognormal observations around s (one per world)."""
    x = s[:, None] * rng.lognormal(0.0, SIGMA, size=(s.shape[0], n))
    return np.median(x, axis=1)


def run(seed: int, worlds: int) -> dict:
    rng = np.random.default_rng(seed)
    orc = Oracle()
    counts = n4_counts()
    pooled_hours = [h for h, n in sorted(counts.items()) if n >= MIN_N]
    if counts.get(22, 0) >= MIN_N:
        raise SystemExit("N4 now observes UTC_22: this gate was pre-registered on N4 without it; re-register")
    rows = {k: [] for k in ("s10", "s22", "g10", "g22", "full10", "full22", "gfull10", "gfull22", "n410", "n4fb")}
    done = 0
    while done < worlds:
        m = min(CHUNK, worlds - done)
        p = rng.integers(13, 17, size=m).astype(float)
        w = rng.uniform(2.0, 5.0, size=m)
        r = rng.uniform(1.3, 8.0, size=m)
        s10, s22 = shape(10.0, p, w, r), shape(22.0, p, w, r)
        pg = (p + 8.0) % 24.0
        g10, g22 = shape(10.0, pg, w, r), shape(22.0, pg, w, r)
        rows["s10"].append(s10); rows["s22"].append(s22); rows["g10"].append(g10); rows["g22"].append(g22)
        rows["full10"].append(med_obs(rng, s10, FULL_N)); rows["full22"].append(med_obs(rng, s22, FULL_N))
        rows["gfull10"].append(med_obs(rng, g10, FULL_N)); rows["gfull22"].append(med_obs(rng, g22, FULL_N))
        rows["n410"].append(med_obs(rng, s10, counts.get(10, 0)) if counts.get(10, 0) >= MIN_N
                            else np.full(m, np.nan))
        pool = [s_h[:, None] * rng.lognormal(0.0, SIGMA, size=(m, max(1, counts[h] // 10)))
                for h in pooled_hours for s_h in (shape(float(h), p, w, r),)]
        rows["n4fb"].append(np.median(np.concatenate(pool, axis=1), axis=1))
        done += m
    a = {k: np.concatenate(v) for k, v in rows.items()}

    def score(x10, x22, s10, s22):
        """x10/x22: resolved add-on per world (None-able via NaN); returns pass, G arrays."""
        pas, g = [], []
        for i in range(len(s10)):
            c10 = None if np.isnan(x10[i]) else BASE + K * x10[i]
            c22 = None if np.isnan(x22[i]) else BASE + K * x22[i]
            pas.append(orc.passed(c10, c22))
            if c10 is None or c22 is None or round(c10, 1) == round(c22, 1):
                g.append(False)
            else:
                g.append(bool(np.sign(c22 - c10) == np.sign(s22[i] - s10[i]) and s22[i] != s10[i]))
        return np.array(pas), np.array(g)

    zero = np.zeros(worlds)
    nan = np.full(worlds, np.nan)
    systems = {
        "FLAT": (zero, zero),
        "SESSION": (zero, zero),
        "HOUR_FULL": (a["full10"], a["full22"]),
        # N4 holds no UTC_22 observation (n = 0, asserted in run()): HOUR_N4 falls back, HOUR_REFUSE resolves none
        "HOUR_N4": (np.where(np.isnan(a["n410"]), a["n4fb"], a["n410"]), a["n4fb"]),
        "HOUR_REFUSE": (a["n410"], nan),
    }
    out = {}
    for name, (x10, x22) in systems.items():
        pas, g = score(x10, x22, a["s10"], a["s22"])
        out[name] = {
            "pass": round(float(pas.mean()), 4), "G": round(float(g.mean()), 4),
            "soundness": None if not pas.any() else round(float(g[pas].mean()), 4),
            "completeness": None if not g.any() else round(float(pas[g].mean()), 4),
        }
    ties = int(np.sum(a["s22"] == a["s10"]))
    red_mask = a["s10"] > a["s22"]
    pas_full, _ = score(a["full10"], a["full22"], a["s10"], a["s22"])
    red = {"worlds": int(red_mask.sum()),
           "pass": round(float(pas_full[red_mask].mean()), 4),
           "against_injection": round(float((a["full22"][red_mask] < a["full10"][red_mask]).mean()), 4)}
    pas_g, _ = score(a["gfull10"], a["gfull22"], a["g10"], a["g22"])
    green_mask = a["g22"] > a["g10"]
    green = {"worlds": int(green_mask.sum()),
             "pass": round(float(pas_g[green_mask].mean()), 4) if green_mask.any() else None,
             "with_injection": round(float((a["gfull22"][green_mask] > a["gfull10"][green_mask]).mean()), 4)
             if green_mask.any() else None}
    crit = {
        "G-C1": out["FLAT"]["pass"] == 0.0 and out["SESSION"]["pass"] == 0.0,
        "G-C2": (out["HOUR_FULL"]["completeness"] or 0.0) >= 0.95,
        "G-RED": red["pass"] >= 0.95 and red["against_injection"] >= 0.95,
        "G-GREEN": green["pass"] is not None and green["pass"] >= 0.95 and green["with_injection"] >= 0.95,
    }
    return {"systems": out, "ties": ties, "p_s22_gt_s10": round(float(np.mean(a["s22"] > a["s10"])), 4),
            "red": red, "green": green, "criteria": crit,
            "predictions": {"p_s22_gt_s10_lt_0.25": float(np.mean(a["s22"] > a["s10"])) < 0.25,
                            "hour_n4_soundness_ge_0.7": (out["HOUR_N4"]["soundness"] or 0.0) >= 0.7,
                            "hour_refuse_never_passes": out["HOUR_REFUSE"]["pass"] == 0.0},
            "n4_counts": counts}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=10000)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + R24["seeds"]["fresh"]
    res = {s: run(s, a.worlds) for s in seeds}
    again = run(R24["seeds"]["fixed"][0], a.worlds)
    reproduces = json.dumps(again, sort_keys=True) == json.dumps(res[R24["seeds"]["fixed"][0]], sort_keys=True)
    ok = reproduces and all(all(res[s]["criteria"].values()) for s in seeds)
    report = {"R24": R24, "worlds": a.worlds, "reproduces": reproduces, "exit": 0 if ok else 1,
              "runs": {str(s): res[s] for s in seeds}}
    text = json.dumps(report, indent=1, sort_keys=True) + "\n"
    write_record(text, Path(a.out) / ("run_" + "_".join(str(s) for s in seeds) + ".json"))
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
