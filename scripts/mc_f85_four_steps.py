r"""MC gate for R-CL286-3 and R-CL797-1 (F85, session A14) — exactly as pre-registered at 092d78a0.

    py -3.14 scripts/mc_f85_four_steps.py [--worlds-p N] [--worlds-q N] [--out DIR]

The pre-registration is section 4 of `research/R-F85-four-steps-CL286-3-CL797-1.md`; nothing here departs from it.
Part P: account-cause worlds kept only where they reproduce our stores (US grade D, FX grade R); arms TABLE, TABLE3,
ENABLE, WAIT; criteria P-C1, P-C2, P-C3 (a reading), plant P-RED and twin P-GREEN.
Part Q: a 390-minute session with FLAT, U and L spread shapes; regimes RT, DL_STAMP, DL_CORR, STORE; one-sided
Mann-Whitney OPEN+CLOSE against MID at 0.05; criteria Q-C1, Q-C2 (a reading), Q-C3, plant Q-RED and twin Q-GREEN.
Exit 0 iff the exit criteria hold on both seeds and the fixed seed reproduces. No wall clock in any verdict.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["P-RED: Hussain's two answers flipped with probability 0.5; TABLE must fall below 0.85",
            "Q-RED: a delayed quote placed at its stamp; size under FLAT must exceed 0.07"],
    "green": ["P-GREEN: answers exact (e = 0) on the same worlds meet P-C1",
              "Q-GREEN: the same delayed values placed at stamp - 15 min; size under FLAT <= 0.07"],
    "same_path": ("each plant and its twin read the same drawn worlds; only the answer error (P) or the phase "
                  "placement (Q) differs"),
    "seeds": {"fixed": [85], "fresh": [2026120300]},
}
OUT = REPO / "artifacts" / "mc_f85_four_steps"

# ---------------------------------------------------------------- Part P (R-CL286-3)


def part_p(seed: int, n: int) -> dict:
    rng = np.random.default_rng(seed)
    s = rng.random(n) < 0.5
    held = rng.random(n) < 0.9
    ack = rng.random(n) < 0.5
    pro = rng.random(n) < 0.5
    n_letter = rng.random(n) < 0.5
    fx_blocked = rng.random(n) < 0.5
    unmet = ~ack | ~pro
    us_r = ~s & held & ack & pro
    us_n = ~us_r & unmet & n_letter
    us_d = ~us_r & ~us_n
    fx_r = ~(unmet & fx_blocked)
    keep = us_d & fx_r
    flips = {e: (rng.random(n) < e, rng.random(n) < e, rng.random(n) < e) for e in (0.0, 0.05, 0.5)}
    idx = np.flatnonzero(keep)

    def truth(i):
        if s[i]:
            return "NONE-FREE"
        return frozenset(a for a, need in (("sign", not ack[i]), ("enable", not held[i]), ("plan", not pro[i])) if need)

    def after(i, acts):
        return (not s[i]) and (held[i] or "enable" in acts) and (ack[i] or "sign" in acts) and (pro[i] or "plan" in acts)

    def arm(name, e):
        fa, fp, fh = flips[e]
        ok = 0
        for i in idx:
            a_ack = bool(ack[i]) ^ bool(fa[i])
            a_pro = bool(pro[i]) ^ bool(fp[i])
            a_held = bool(held[i]) ^ bool(fh[i])
            if name == "WAIT":
                concl = "UNRESOLVED"
            elif name == "ENABLE":
                concl = frozenset({"enable"}) if after(i, {"enable"}) else "UNRESOLVED"
            else:
                acts = set()
                if not a_ack:
                    acts.add("sign")
                if not a_pro:
                    acts.add("plan")
                if name == "TABLE3" and not a_held:
                    acts.add("enable")
                concl = frozenset(acts) if after(i, acts) else "NONE-FREE"
            ok += concl == truth(i)
        return round(ok / max(len(idx), 1), 4)

    res = {"kept_worlds": int(len(idx)), "drawn_worlds": n,
           "posterior_s": round(float(s[idx].mean()), 4),
           "posterior_ack_unsigned": round(float((~ack[idx]).mean()), 4),
           "posterior_not_pro": round(float((~pro[idx]).mean()), 4),
           "posterior_not_held": round(float((~held[idx]).mean()), 4)}
    for e in (0.0, 0.05):
        for name in ("TABLE", "TABLE3", "ENABLE", "WAIT"):
            res[f"{name}@e={e}"] = arm(name, e)
    res["P-RED TABLE@e=0.5"] = arm("TABLE", 0.5)
    c = {}
    c["P-C1"] = res["TABLE@e=0.0"] >= 0.85 and res["TABLE@e=0.05"] >= 0.80
    c["P-C2"] = all(res[f"TABLE@e={e}"] - max(res[f"ENABLE@e={e}"], res[f"WAIT@e={e}"]) >= 0.20 for e in (0.0, 0.05))
    c["P-C3 (reading)"] = all(res[f"TABLE3@e={e}"] - res[f"TABLE@e={e}"] <= 0.10 for e in (0.0, 0.05))
    c["P-RED"] = res["P-RED TABLE@e=0.5"] < 0.85
    c["P-GREEN"] = c["P-C1"]
    c["prediction posterior_s > 0.5"] = res["posterior_s"] > 0.5
    c["prediction posterior_ack_unsigned < 0.5"] = res["posterior_ack_unsigned"] < 0.5
    res["criteria"] = c
    return res

# ---------------------------------------------------------------- Part Q (R-CL797-1)


SESSION, TAU, SIGMA, PER_DAY = 390.0, 15.0, 0.3, 40
SHAPES = {"FLAT": (1.0, 1.0)}
for r in (1.5, 2.0, 3.0):
    SHAPES[f"U{r}"] = (r, r)
    SHAPES[f"L{r}"] = (r, 1.0)


def spread(t, ro, rc):
    v = 1.0 + (ro - 1) * np.exp(-t / TAU) + (rc - 1) * np.exp(-(SESSION - t) / TAU)
    return np.where(t < 0, 1.5 * ro, v)


def phase(t):
    return np.where((t < 0) | (t >= SESSION), 0, np.where(t < 30, 1, np.where(t >= SESSION - 30, 1, 2)))
    # 0 outside, 1 OPEN or CLOSE, 2 MID


def detects(vals, ph) -> bool:
    a, b = vals[ph == 1], vals[ph == 2]
    if len(a) == 0 or len(b) == 0:
        return False
    return mannwhitneyu(a, b, alternative="greater", method="asymptotic").pvalue < 0.05


def part_q(seed: int, worlds: int) -> dict:
    rng = np.random.default_rng(seed + 1)
    out = {}
    for days in (5, 20):
        n = PER_DAY * days
        for shape, (ro, rc) in SHAPES.items():
            hits = {"RT": 0, "DL_STAMP": 0, "DL_CORR": 0, "STORE": 0}
            for _ in range(worlds):
                t = rng.uniform(0, SESSION, n)
                d = rng.uniform(15, 20, n)
                noise = np.exp(rng.normal(0, SIGMA, n))
                noise2 = np.exp(rng.normal(0, SIGMA, n))
                rt = spread(t, ro, rc) * noise
                dl = spread(t - d, ro, rc) * noise2
                hits["RT"] += detects(rt, phase(t))
                hits["DL_STAMP"] += detects(dl, phase(t))
                hits["DL_CORR"] += detects(dl, phase(t - 15))
                ts = rng.uniform(45, SESSION - 30, n)  # MID only once placed by the delay (M4)
                hits["STORE"] += detects(spread(ts - rng.uniform(15, 20, n), ro, rc) * noise, phase(ts - 15))
            out[f"{shape}|N={days}"] = {k: round(v / worlds, 4) for k, v in hits.items()}
    c = {}
    u20 = [out[f"U{r}|N=20"] for r in (2.0, 3.0)]
    flat = [out[f"FLAT|N={d}"] for d in (5, 20)]
    c["Q-C1"] = all(x["RT"] >= 0.80 for x in u20) and all(f["RT"] <= 0.07 for f in flat)
    c["Q-C2 (reading)"] = (all(abs(x["RT"] - x["DL_CORR"]) <= 0.10 for x in u20)
                           and all(f["DL_CORR"] <= 0.07 for f in flat))
    c["Q-C3"] = all(v["STORE"] == 0 for v in out.values())
    c["Q-RED"] = all(f["DL_STAMP"] > 0.07 for f in flat)
    c["Q-GREEN"] = all(f["DL_CORR"] <= 0.07 for f in flat)
    out["criteria"] = c
    return out


def run(seed: int, wp: int, wq: int) -> dict:
    return {"seed": seed, "P": part_p(seed, wp), "Q": part_q(seed, wq)}


EXIT_KEYS = {"P": ("P-C1", "P-C2", "P-RED", "P-GREEN"), "Q": ("Q-C1", "Q-C3", "Q-RED", "Q-GREEN")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds-p", type=int, default=20000)
    ap.add_argument("--worlds-q", type=int, default=500)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + R24["seeds"]["fresh"]
    res = {s: run(s, a.worlds_p, a.worlds_q) for s in seeds}
    again = run(R24["seeds"]["fixed"][0], a.worlds_p, a.worlds_q)
    reproduces = json.dumps(again, sort_keys=True) == json.dumps(res[R24["seeds"]["fixed"][0]], sort_keys=True)
    ok = reproduces and all(res[s][p]["criteria"][k] for s in seeds for p, ks in EXIT_KEYS.items() for k in ks)
    report = {"R24": R24, "worlds_p": a.worlds_p, "worlds_q": a.worlds_q, "reproduces": reproduces,
              "exit": 0 if ok else 1, "runs": {str(s): res[s] for s in seeds}}
    text = json.dumps(report, indent=1, sort_keys=True) + "\n"
    name = "run_" + "_".join(str(s) for s in seeds) + ".json"
    write_record(text, Path(a.out) / name)
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
