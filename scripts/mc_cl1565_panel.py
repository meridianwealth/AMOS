r"""MC gate and PANEL measurement for CL-1565: simulations 1 and 3 re-run on a
fixed panel of the estate's cached daily series, so that a gain of 0.1 Sharpe
can be detected or ruled out. Pre-registered in
`research/R-CL1565-5-panel-prereg.md` (9b4bb7dd0), committed BEFORE this script.

    py -3.14 scripts/mc_cl1565_panel.py --cache-dir <live cache> --run-on 2026-12-23   # gate: KP1-KP4
    py -3.14 scripts/mc_cl1565_panel.py ... --all-plants                                # each plant RED
    py -3.14 scripts/mc_cl1565_panel.py ... --real --out artifacts/cl1565_panel/real_<day>.json

RESEARCH ONLY. Nothing in the loops reads this. THE HOLDOUT IS NOT READ: every
series is truncated to its development span (`_test_span`) before any family is
computed, and no reservation is written.

ARMS: simulation 1's B, V, E99, E95, H1, H10, CR (`mc_cl1565_weighted_ensemble`)
and simulation 3's RS, RSF (`mc_cl1565_regime_selection`), their code unchanged.

STATISTIC (prereg §4): d_i = Sharpe_test(arm) - Sharpe_test(B); mean, i.i.d. se;
rho-bar = mean Pearson correlation of (net_arm - net_B) daily test streams over
4,000 seeded series pairs with >= 250 shared dates; DE = 1 + (N-1)*max(rho,0)
(Kish 1965); se_adj = se*sqrt(DE).

VERDICT (prereg §5, per arm): ADDS EDGE t_adj >= 2.73 and mean > 0 in >= 3 kinds
with >= 20 series; WORSE t_adj <= -2.73; EQUIVALENT |t_adj| < 2.73 and
|mean| + 2 se_adj <= 0.10; INCONCLUSIVE otherwise.

R1 PROVENANCE: 2,252 bars = WARMUP 252 + 2,000 (a priori, a 500-bar test span);
2.73 = Bonferroni two-sided 0.05/8 arms; 0.10 = the MDE target of survey §10;
4,000 pairs and 250 shared dates chosen a priori; synthetic rho 0.05 / 0.002 and
300 x 500 panels chosen a priori (prereg §6); costs from the registry, else the
same-kind registered median on the run day (derived from data).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from typing import Dict, List, Optional, Sequence, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

R24 = {
    "red": [
        "--plant-iid-se: the design effect is forced to 1, so cross-series "
        "correlation is ignored. KP1 RED - the null rejection rate on panels "
        "with rho 0.05 exceeds 0.05 + 3 binomial se.",
        "--plant-read-holdout: the test span is the holdout [dev, n). KP3 RED - "
        "test spans end after the development boundary.",
        "--plant-zero-imputed: an unpriced series is charged 0. KP4 RED - a "
        "series is charged nothing.",
    ],
    "green": ["the same panels, the same seed, no flag: KP1-KP4 OK, exit 0."],
    "same_path": (
        "`_design_effect` is the one function widening the se; `_test_span` the "
        "one naming the span read; `_imputed_cost` the one charging an unpriced "
        "series. A plant rebinds exactly one at module level and restores it in "
        "a finally block."
    ),
    "seeds": {"fixed": [20261223], "fresh": "--seed, run on the day"},
}

SEED = 20261223
MIN_BARS = 2252
EXCLUDE = {"AMD_US", "BTC-USD_CC", "EURUSD_FOREX", "SPY_US", "XAUUSD_FOREX"}
BAR_T = 2.73
MARGIN = 0.10
PAIRS = 4000
MIN_SHARED = 250
MIN_KIND = 20
ARMS1 = ("V", "E99", "E95", "H1", "H10", "CR")
ARMS3 = ("RS", "RSF")
ARMS = ARMS1 + ARMS3
SYN_PANELS, SYN_N, SYN_T = 200, 300, 500


# ---------------------------------------------------------------------------
# the plant seams
# ---------------------------------------------------------------------------
def _design_effect(rho: float, n: int) -> float:
    return 1.0 + (n - 1) * max(rho, 0.0)


def _test_span(dev: int, n: int) -> Tuple[int, int]:
    """(start, end) of the span read, in bars after WARMUP; never past dev."""
    from scripts.mc_cl1565_weighted_ensemble import FIT_SHARE
    return (int(dev * FIT_SHARE), dev)


def _imputed_cost(kind: str, medians: Dict[str, float]) -> float:
    return medians[kind]


# ---------------------------------------------------------------------------
# the panel
# ---------------------------------------------------------------------------
def kind_of(stem: str) -> str:
    suf = stem.rsplit("_", 1)[1]
    return {"US": "US", "FOREX": "FX", "CC": "CC"}.get(suf, "NONUS")


def symbol_of(stem: str) -> str:
    base, _, suf = stem.rpartition("_")
    return base if suf == "CC" else f"{base}.{suf}"


def stems_in(cache_dir: str) -> List[str]:
    names = os.listdir(cache_dir)
    out = {f[:-len("_daily.csv")] for f in names if f.endswith("_daily.csv")}
    out |= {f[:-len("_ohlcv.csv")] for f in names if f.endswith("_ohlcv.csv")}
    return sorted(s for s in out if "_" in s)


def panel_meta(cache_dir: str, run_on: str) -> dict:
    """Bar counts and costs only - no return is computed here."""
    import scripts.mc_fit_arms as mfa
    import scripts.run_specifications as rs
    from adaptive_apex.research import cell_cost as cc
    from adaptive_apex.research import holdout as ho
    reg = cc._default_registry()
    allrows, priced_by_kind = [], {}
    for st in stems_in(cache_dir):
        s = mfa._cached_series(st, cache_dir)
        if len(s) < 2:
            continue
        r = cc.registry_cost(symbol_of(st), as_of=run_on, share_price_usd=s[-1][1], registry=reg)
        k = kind_of(st)
        if r.priced:
            priced_by_kind.setdefault(k, []).append(r.round_trip)
        allrows.append({"stem": st, "kind": k, "bars": len(s), "priced": r.priced,
                        "rt": r.round_trip if r.priced else None,
                        "schedule": r.schedule if r.priced else ""})
    medians = {k: statistics.median(v) for k, v in priced_by_kind.items()}
    panel = []
    for row in allrows:
        if row["bars"] < MIN_BARS or row["stem"] in EXCLUDE:
            continue
        n = row["bars"] - rs.WARMUP
        dev = ho.boundary_for_dated([None] * n).index if n > 0 else 0
        row = dict(row, n=n, dev=dev, span=list(_test_span(dev, n)))
        if row["priced"]:
            row.update(cost=row["rt"], cost_source=f"registry {row['schedule']}")
        else:
            row.update(cost=_imputed_cost(row["kind"], medians),
                       cost_source=f"same-kind registered median ({row['kind']})")
        panel.append(row)
    return {"medians": {k: round(v, 6) for k, v in medians.items()},
            "priced_counts": {k: len(v) for k, v in priced_by_kind.items()},
            "cached_series": len(allrows), "panel": panel}


def kp3_kp4(meta: dict) -> dict:
    over = [r["stem"] for r in meta["panel"] if _test_span(r["dev"], r["n"])[1] > r["dev"]]
    zero = [r["stem"] for r in meta["panel"]
            if not r["priced"] and not (_imputed_cost(r["kind"], meta["medians"]) > 0)]
    return {"KP3": {"ok": not over, "violations": len(over)},
            "KP4": {"ok": not zero, "charged_zero": len(zero)}}


# ---------------------------------------------------------------------------
# one series (a worker)
# ---------------------------------------------------------------------------
def one_series(args) -> dict:
    stem, cache_dir, cost = args
    import scripts.mc_fit_arms as mfa
    import scripts.run_specifications as rs
    import scripts.mc_cl1565_weighted_ensemble as s1
    import scripts.mc_cl1565_regime_selection as s3
    from scripts.loop_background import EFFECTS
    from adaptive_apex.research import holdout as ho

    full = mfa._cached_series(stem, cache_dir)
    n_all = len(full) - rs.WARMUP
    dev = ho.boundary_for_dated([None] * n_all).index
    a, b = _test_span(dev, n_all)
    series = full[:rs.WARMUP + b]                 # nothing past the span read
    del full
    n = len(series)
    dates = [series[i][0] for i in range(rs.WARMUP, n)]
    ret = [math.log(series[i][1] / series[i - 1][1]) for i in range(rs.WARMUP, n)]
    fam_pos, fams, dropped = [], [], []
    for family, rule in EFFECTS:
        _grid, cand = rs.GRIDS[rule]
        fn = rs.SINGLE[rule]
        pos, p = [], 0
        try:
            for i in range(rs.WARMUP, n):
                p = fn(series, i, cand, p)
                pos.append(p)
        except Exception as exc:                    # noqa: BLE001
            dropped.append(f"{family}: {type(exc).__name__}")
            continue
        fam_pos.append(pos)
        fams.append(family)
    if len(fam_pos) < 2:
        return {"stem": stem, "skipped": f"{len(fam_pos)} families computable"}
    fit = (0, int(dev * s1.FIT_SHARE))
    out = {"stem": stem, "families": len(fams), "dropped": dropped,
           "test_bars": b - a, "first_test_date": dates[a], "last_test_date": dates[b - 1]}
    states = s3.label_seq(ret, list(dates))
    for label, c in (("cost", cost), ("zero", 0.0)):
        p1 = s1.arm_positions(fam_pos, ret, c, fit)
        n1 = s1.arm_nets(p1, ret, c)
        p3 = s3.positions(fam_pos, ret, c, fit, states)
        n3 = s3.nets_of(p3, ret, c)
        nets = dict(n1)
        nets.update({k: n3[k] for k in ARMS3})
        sr = {k: s1.sharpe(v[a:b]) for k, v in nets.items()}
        out[label] = {"sr": {k: round(v, 5) for k, v in sr.items()},
                      "B_family": fams[p3["_best"]]}
        if label == "cost":
            out["diff"] = {k: [round(x - y, 7) for x, y in zip(nets[k][a:b], nets["B"][a:b])]
                           for k in ARMS}
            out["dates"] = dates[a:b]
    return out


# ---------------------------------------------------------------------------
# across the panel
# ---------------------------------------------------------------------------
def _pearson(x: Sequence[float], y: Sequence[float]) -> Optional[float]:
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((u - mx) * (v - my) for u, v in zip(x, y))
    sxx = sum((u - mx) ** 2 for u in x)
    syy = sum((v - my) ** 2 for v in y)
    return None if sxx == 0 or syy == 0 else sxy / math.sqrt(sxx * syy)


def rho_bar(streams: List[Dict[str, float]], rng: random.Random) -> Tuple[float, int]:
    m = len(streams)
    rs_, tried = [], 0
    while len(rs_) < PAIRS and tried < PAIRS * 5 and m > 1:
        tried += 1
        i, j = rng.sample(range(m), 2)
        shared = sorted(set(streams[i]) & set(streams[j]))
        if len(shared) < MIN_SHARED:
            continue
        r = _pearson([streams[i][d] for d in shared], [streams[j][d] for d in shared])
        if r is not None:
            rs_.append(r)
    return (sum(rs_) / len(rs_) if rs_ else 0.0), len(rs_)


def across(d: Sequence[float], rho: float) -> dict:
    n = len(d)
    mean = sum(d) / n
    sd = statistics.stdev(d) if n > 1 else float("inf")
    se = sd / math.sqrt(n)
    de = _design_effect(rho, n)
    se_adj = se * math.sqrt(de)
    return {"n": n, "mean": mean, "sd": sd, "se": se, "rho": rho, "DE": de,
            "se_adj": se_adj, "t_adj": mean / se_adj if se_adj > 0 else 0.0}


def reading(acr: dict, kind_means: Dict[str, Optional[float]]) -> str:
    t, mean, se_adj = acr["t_adj"], acr["mean"], acr["se_adj"]
    pos_kinds = sum(1 for v in kind_means.values() if v is not None and v > 0)
    if t >= BAR_T and pos_kinds >= 3:
        return "ADDS EDGE"
    if t <= -BAR_T:
        return "WORSE"
    if abs(t) < BAR_T and abs(mean) + 2 * se_adj <= MARGIN:
        return "EQUIVALENT"
    return "INCONCLUSIVE"


def summarise(rows: List[dict], kinds: Dict[str, str], seed: int, which: str = "cost",
              with_rho: Optional[Dict[str, float]] = None) -> dict:
    rng = random.Random(seed)
    res = {}
    for k in ARMS:
        d = [r[which]["sr"][k] - r[which]["sr"]["B"] for r in rows]
        if with_rho is None:
            streams = [dict(zip(r["dates"], r["diff"][k])) for r in rows]
            rho, npairs = rho_bar(streams, rng)
        else:
            rho, npairs = with_rho[k], None
        acr = across(d, rho)
        acr["pairs"] = npairs
        km = {}
        for kd in sorted(set(kinds.values())):
            v = [x for x, r in zip(d, rows) if kinds[r["stem"]] == kd]
            km[kd] = (sum(v) / len(v)) if len(v) >= MIN_KIND else None
        acr["kind_means"] = {kd: (round(v, 4) if v is not None else None) for kd, v in km.items()}
        acr["kind_n"] = {kd: sum(1 for r in rows if kinds[r["stem"]] == kd) for kd in km}
        acr["reading"] = reading(acr, km)
        res[k] = {kk: (round(vv, 5) if isinstance(vv, float) else vv) for kk, vv in acr.items()}
    return res


def real_measurement(meta: dict, cache_dir: str, seed: int, workers: int) -> dict:
    jobs = [(r["stem"], cache_dir, r["cost"]) for r in meta["panel"]]
    rows, skipped = [], []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for out in ex.map(one_series, jobs, chunksize=2):
            (skipped if "skipped" in out else rows).append(out)
    kinds = {r["stem"]: r["kind"] for r in meta["panel"]}
    primary = summarise(rows, kinds, seed)
    rhos = {k: primary[k]["rho"] for k in ARMS}
    zero = summarise(rows, kinds, seed, which="zero", with_rho=rhos)
    priced = {r["stem"] for r in meta["panel"] if r["priced"]}
    sub = [r for r in rows if r["stem"] in priced]
    registry_only = summarise(sub, kinds, seed) if len(sub) > 2 else None
    per_series = {r["stem"]: {"kind": kinds[r["stem"]], "families": r["families"],
                              "dropped": r["dropped"], "test_bars": r["test_bars"],
                              "first_test_date": r["first_test_date"],
                              "B_family": r["cost"]["B_family"], "sr": r["cost"]["sr"]}
                  for r in rows}
    return {"N": len(rows), "skipped": skipped, "primary": primary,
            "sensitivity_zero_cost": zero, "sensitivity_registry_only": registry_only,
            "per_series": per_series}


# ---------------------------------------------------------------------------
# the synthetic gate
# ---------------------------------------------------------------------------
def synthetic_panel(np_rng, rho: float, gain_sr: float):
    import numpy as np
    sd_b, sd_d = 0.01, 0.003
    B = np_rng.normal(0.0, sd_b, size=(SYN_N, SYN_T))
    common = np_rng.normal(0.0, 1.0, size=SYN_T)
    idio = np_rng.normal(0.0, 1.0, size=(SYN_N, SYN_T))
    diff = sd_d * (math.sqrt(rho) * common[None, :] + math.sqrt(1 - rho) * idio)
    diff += gain_sr / math.sqrt(252) * sd_b
    A = B + diff
    sr = lambda X: X.mean(axis=1) / X.std(axis=1, ddof=1) * math.sqrt(252)   # noqa: E731
    d = (sr(A) - sr(B)).tolist()
    D = A - B
    return d, D


def _syn_rho(D, rng: random.Random) -> float:
    import numpy as np
    n = D.shape[0]
    Z = (D - D.mean(axis=1, keepdims=True)) / D.std(axis=1, keepdims=True)
    acc = []
    for _ in range(PAIRS):
        i, j = rng.sample(range(n), 2)
        acc.append(float((Z[i] * Z[j]).mean()))
    return float(np.mean(acc))


def run_synthetic(seed: int) -> dict:
    import numpy as np
    np_rng = np.random.default_rng(seed)
    rng = random.Random(seed)
    rej, det = 0, 0
    for _ in range(SYN_PANELS):
        d, D = synthetic_panel(np_rng, 0.05, 0.0)
        if abs(across(d, _syn_rho(D, rng))["t_adj"]) >= 1.96:
            rej += 1
    for _ in range(SYN_PANELS):
        d, D = synthetic_panel(np_rng, 0.002, MARGIN)
        if across(d, _syn_rho(D, rng))["t_adj"] >= BAR_T:
            det += 1
    rate = rej / SYN_PANELS
    bar = 0.05 + 3 * math.sqrt(0.05 * 0.95 / SYN_PANELS)
    return {"KP1": {"ok": rate <= bar, "rejection_rate": rate, "bar": round(bar, 4)},
            "KP2": {"ok": det / SYN_PANELS >= 0.80, "detection_rate": det / SYN_PANELS}}


def run_gate(meta: dict, seed: int) -> dict:
    g = run_synthetic(seed)
    g.update(kp3_kp4(meta))
    g["green"] = all(v["ok"] for v in g.values() if isinstance(v, dict))
    return g


# ---------------------------------------------------------------------------
# plants
# ---------------------------------------------------------------------------
def _plant_iid(rho, n):
    return 1.0


def _plant_holdout(dev, n):
    return (dev, n)


def _plant_zero(kind, medians):
    return 0.0


PLANTS = {"iid-se": ("_design_effect", _plant_iid, "KP1"),
          "read-holdout": ("_test_span", _plant_holdout, "KP3"),
          "zero-imputed": ("_imputed_cost", _plant_zero, "KP4")}


def run_plant(name: str, cache_dir: str, run_on: str, seed: int) -> dict:
    attr, fn, key = PLANTS[name]
    mod = sys.modules[__name__]
    saved = getattr(mod, attr)
    setattr(mod, attr, fn)
    try:
        if key == "KP1":
            g = run_synthetic(seed)
        else:
            g = kp3_kp4(panel_meta(cache_dir, run_on))
    finally:
        setattr(mod, attr, saved)
    return {"plant": name, "expects": key, "result": g[key], "red": not g[key]["ok"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--cache-dir", required=True)
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--all-plants", action="store_true")
    for name in PLANTS:
        ap.add_argument(f"--plant-{name}", action="store_true")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    payload = {"R24": R24, "seed": a.seed, "run_on": a.run_on}
    code = 0
    chosen = [n for n in PLANTS if a.all_plants or getattr(a, "plant_" + n.replace("-", "_"))]
    if chosen:
        payload["plants"] = [run_plant(n, a.cache_dir, a.run_on, a.seed) for n in chosen]
        code = 0 if all(p["red"] for p in payload["plants"]) else 1
    else:
        meta = panel_meta(a.cache_dir, a.run_on)
        payload["panel"] = {k: v for k, v in meta.items() if k != "panel"}
        payload["panel"]["N_panel"] = len(meta["panel"])
        payload["panel"]["by_kind"] = {kd: sum(1 for r in meta["panel"] if r["kind"] == kd)
                                      for kd in ("US", "FX", "CC", "NONUS")}
        payload["panel"]["priced_in_panel"] = sum(1 for r in meta["panel"] if r["priced"])
        if a.real:
            payload["real"] = real_measurement(meta, a.cache_dir, a.seed, a.workers)
        else:
            payload["gate"] = run_gate(meta, a.seed)
            code = 0 if payload["gate"]["green"] else 1
    text = json.dumps(payload, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    print(text if not a.real else json.dumps({k: v for k, v in payload.items() if k != "real"}
                                             | {"primary": payload["real"]["primary"]}, indent=1, default=str))
    return code


if __name__ == "__main__":
    sys.exit(main())
