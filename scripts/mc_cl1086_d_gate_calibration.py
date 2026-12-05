"""MC gate for F277 / CL-1086 (session A11): condition (d)'s stopping interval calibrated on our
own shortfall shapes, as pre-registered in research/R-CL1086-d-gate-calibration.md section 4
(commit abaf0c90), committed alone before any run of record.

    py -3.14 scripts/mc_cl1086_d_gate_calibration.py [--live-root PATH] [--quick]

A world draws per-fill shortfalls iid from a shape, looks once per fill from n = 30 to 230, and
stops the first time the SHIPPED stopping width (`containment.uniform_half_width`, what
`promotion_judge.shortfall_ci_gate` stops on since 103a0de8) is at or below the limit; the
reported interval is mean +/- 1.96 s / sqrt(n), as that gate reports. Judged per seed, per shape
and per ratio, never pooled. Read-only over the live tree's two spread stores. --quick is a smoke
run and is NEVER a run of record. Exit 0 on GREEN, 1 on RED.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from adaptive_apex.testing.containment import FLOOR_N, uniform_half_width  # noqa: E402

R24 = {
    "red": [
        "P1 (plant): at sd/limit = 3.0 on normal shortfalls the share of stops at n = 30 is < 0.5 "
        "(the regime reading must see the width regime)",
        "C1 fails: share of stops at n = 30 < 0.99 at a measured ratio",
        "C2 fails: p99 |mean - true mean| among stops > the limit at a measured ratio",
    ],
    "green": ["T1: normal shortfalls at sd/limit = 0.34, coverage of the reported interval >= 0.93",
              "C1 and C2 hold at every measured ratio, shape and seed"],
    "same_path": "every arm reads the shipped containment.uniform_half_width and FLOOR_N; only the "
                 "shape and the limit change between cells",
    "seeds": {"fixed": [20261205, 7], "fresh": "the run day's ordinal (date.toordinal())"},
}

WORLDS, HORIZON, Z95 = 20000, 230, 1.959963984540054
MEASURED = (0.0055, 0.34, 0.65)
PLANTED = 3.0
SHAPES = ("normal", "t3", "lognormal", "three_point", "btc_store", "chfzar_store")


def _store_half_spreads(root: Path, name: str, inst: str) -> np.ndarray:
    out = []
    for line in (root / "data/health" / name).read_text(encoding="utf-8").splitlines():
        line = line.strip().strip("\x00")
        if not line:
            continue
        r = json.loads(line)
        if (r.get("instrument") or r.get("symbol")) != inst:
            continue
        for s in r.get("series") or []:
            if not s.get("two_sided") or ("counted" in s and not s.get("counted")):
                continue
            if isinstance(s.get("spread_bps"), (int, float)):
                out.append(s["spread_bps"] / 2.0)
    return np.asarray(out, dtype=float)


def _sampler(shape: str, stores: dict):
    """(draw(rng, size) -> array, true mean, true sd)."""
    if shape == "normal":
        return (lambda g, k: g.standard_normal(k)), 0.0, 1.0
    if shape == "t3":
        return (lambda g, k: g.standard_t(3, k)), 0.0, float(np.sqrt(3.0))
    if shape == "lognormal":
        s = 0.75
        mu, sd = float(np.exp(s * s / 2)), float(np.sqrt((np.exp(s * s) - 1) * np.exp(s * s)))
        return (lambda g, k: g.lognormal(0.0, s, k)), mu, sd
    if shape == "three_point":
        v, p = np.array([-1.408, 1.0, 20.0]), np.array([0.495, 0.495, 0.01])
        mu = float((v * p).sum())
        sd = float(np.sqrt(((v - mu) ** 2 * p).sum()))
        return (lambda g, k: g.choice(v, size=k, p=p)), mu, sd
    xs = stores[shape]
    return (lambda g, k: xs[g.integers(0, len(xs), size=k)]), float(xs.mean()), float(xs.std())


def run_cell(draw, mu, sd, ratio, seed, worlds=WORLDS, horizon=HORIZON):
    limit = sd / ratio
    g = np.random.default_rng(seed)
    x = draw(g, (worlds, horizon))
    n = np.arange(1, horizon + 1, dtype=float)
    cs, cs2 = np.cumsum(x, axis=1), np.cumsum(x * x, axis=1)
    mean = cs / n
    var = np.maximum((cs2 - n * mean * mean) / np.maximum(n - 1, 1), 0.0)
    lo = FLOOR_N - 1
    ns = n[lo:]
    hw_u = np.array([[uniform_half_width(1.0, int(k))] for k in ns]).T * np.sqrt(var[:, lo:])
    ok = hw_u <= limit
    stopped = ok.any(axis=1)
    idx = np.where(stopped, ok.argmax(axis=1), -1)
    rows = np.nonzero(stopped)[0]
    k = idx[rows] + lo
    m, v, nn = mean[rows, k], var[rows, k], n[k]
    cover = np.abs(m - mu) <= Z95 * np.sqrt(v / nn)
    err = np.abs(m - mu) / limit
    return {"ratio": ratio, "limit": round(limit, 6), "stop_share": round(stopped.mean(), 4),
            "stops": int(stopped.sum()),
            "floor_share": round(float((nn == FLOOR_N).mean()), 4) if len(rows) else None,
            "coverage": round(float(cover.mean()), 4) if len(rows) else None,
            "p99_err_over_limit": round(float(np.quantile(err, 0.99)), 4) if len(rows) else None,
            "median_stop_n": int(np.median(nn)) if len(rows) else None}


def judge(runs):
    fails, notes = [], []
    for seed, cells in runs.items():
        for shape, by in cells.items():
            for r in MEASURED:
                c = by[str(r)]
                if c["floor_share"] is None or c["floor_share"] < 0.99:
                    fails.append(f"C1 seed {seed} {shape} r={r}: floor share {c['floor_share']}")
                if c["p99_err_over_limit"] is None or c["p99_err_over_limit"] > 1.0:
                    fails.append(f"C2 seed {seed} {shape} r={r}: p99 err/limit "
                                 f"{c['p99_err_over_limit']}")
        p1 = cells["normal"][str(PLANTED)]["floor_share"]
        if p1 is None or not p1 < 0.5:
            fails.append(f"P1 seed {seed}: plant did not read (floor share {p1} at r=3.0)")
        t1 = cells["normal"]["0.34"]["coverage"]
        if t1 is None or t1 < 0.93:
            fails.append(f"T1 seed {seed}: twin coverage {t1}")
        c3 = cells["btc_store"]["0.0055"]["coverage"]
        notes.append(f"C3 seed {seed}: BTC floor coverage {c3} "
                     + ("(< 0.95: replicates step 1)" if c3 is not None and c3 < 0.95
                        else "(>= 0.95: K7 wording rests on S3 alone)"))
    return fails, notes


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", default="C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.live_root)
    stores = {"btc_store": _store_half_spreads(root, "venue_fee_measurements.jsonl", "BTC-USD"),
              "chfzar_store": _store_half_spreads(root, "ibkr_quote_spreads.jsonl",
                                                  "CHFZAR.FOREX")}
    worlds = 2000 if a.quick else WORLDS
    seeds = R24["seeds"]["fixed"] + [date.today().toordinal()]
    runs = {}
    for seed in seeds:
        runs[seed] = {}
        for si, shape in enumerate(SHAPES):
            draw, mu, sd = _sampler(shape, stores)
            runs[seed][shape] = {str(r): run_cell(draw, mu, sd, r, seed * 100 + si * 10 + j,
                                                  worlds=worlds)
                                 for j, r in enumerate(MEASURED + (PLANTED,))}
    fails, notes = judge(runs)
    verdict = "GREEN" if not fails else "RED"
    print(json.dumps({"gate": "CL-1086 d-gate calibration", "quick": a.quick,
                      "store_samples": {k: int(len(v)) for k, v in stores.items()},
                      "seeds": seeds, "runs": runs, "fails": fails, "notes": notes,
                      "verdict": verdict, "R24": R24}, indent=1))
    print(f"VERDICT {verdict}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
