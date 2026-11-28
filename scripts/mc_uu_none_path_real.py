r"""Read-only REAL-DATA leg of the UU finder and its NONE path (CL-34; addendum 529: "the real-data leg ... was not
run"). One look per instrument: the battery p, rule A's residual p, the top cluster, and the LEAD — a lead only,
never a strategy. BH at 10% across the set.

    python scripts/mc_uu_none_path_real.py [--n 24] [--artifact artifacts/mc_uu_none_path_real.json]

STATED LIMITS: the CAL cluster reads the synthetic calendar of `mc_edge_screen_shapes.DATES`, not the series' own
dates, so a calendar attribution on a real series is not valid here; no volume (VOLUME cluster constant); the
partner is SPY for every series (SPY's own row uses EURUSD). The selection of series is deterministic (every k-th
of the cached daily series with >= 3,300 bars, by name) and blind to any result.
"""
from __future__ import annotations
import argparse, glob, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scripts.mc_uu_finder as F  # noqa: E402
import scripts.mc_uu_none_path as NP  # noqa: E402


def load(name):
    p = F.ps.REPO / "data" / "cache" / f"{name}_daily.csv"
    px = np.array([float(l.split(",")[1]) for l in p.read_text(encoding="utf-8").splitlines()[1:] if l and float(l.split(",")[1]) > 0])
    r = np.diff(np.log(px)); return r[np.isfinite(r)]


def one(args):
    name, seed = args
    r = load(name)[-F.N:]; r = np.clip(r, -0.5, 0.5)
    pr_ = load("EURUSD_FOREX" if name == "SPY_US" else "SPY_US")[-F.N:]
    vol = np.ones(F.N); rng = np.random.default_rng([seed, sum(map(ord, name))])
    _, pb = F.battery_p(r, pr_, vol, rng, draws=NP.K)
    e = NP.project_residual(r, pr_, vol, NP.VOCAB_ALL, seed=int(rng.integers(0, 2 ** 31)))
    pres, each = NP.residual_battery_p(e, rng)
    r2, imp, top, spread, learner = F.attribute(r, pr_, vol, rng)
    top_v = max(NP.VOCAB_ALL, key=lambda c: imp[c])
    return {"series": name, "p_batt": pb, "p_resid": pres, "top": top, "top_vocab": top_v, "cv_r2": r2,
            "lead_A": ("NONE" if pres <= 0.05 else top_v) if pb <= 0.05 else "-",
            "lead_B": ("NONE" if top not in NP.VOCAB_ALL else top) if pb <= 0.05 else "-"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=24); ap.add_argument("--seed", type=int, default=20261007)
    ap.add_argument("--artifact", default=None); a = ap.parse_args()
    names = []
    for p in sorted(glob.glob(str(F.ps.REPO / "data" / "cache" / "*_daily.csv"))):
        with open(p, encoding="utf-8") as fh:
            if sum(1 for _ in fh) - 1 >= F.N + 1:
                names.append(os.path.basename(p)[:-len("_daily.csv")])
    step = max(1, len(names) // a.n); pick = names[::step][:a.n]
    with ProcessPoolExecutor(min(a.n, 48)) as ex:
        rows = list(ex.map(one, [(n, a.seed) for n in pick]))
    pv = np.array([x["p_batt"] for x in rows]); m = len(pv); o = np.argsort(pv)
    ok = pv[o] <= 0.10 * np.arange(1, m + 1) / m; kmax = (np.max(np.where(ok)[0]) + 1) if ok.any() else 0
    disc = set(o[:kmax].tolist())
    for i, x in enumerate(rows):
        x["bh10"] = bool(i in disc)
        print(f"  {x['series']:22s} batt p {x['p_batt']:.3f}  resid p {x['p_resid']:.3f}  top {x['top']:8s} lead A {x['lead_A']:8s} lead B {x['lead_B']:8s} BH10 {x['bh10']}")
    print(f"\n{len(rows)} series from {len(names)} eligible; battery p<=0.05 on {int((pv<=0.05).sum())}; BH-10% discoveries {kmax}")
    if a.artifact:
        Path(a.artifact).write_text(json.dumps({"seed": a.seed, "eligible": len(names), "rows": rows, "bh10": int(kmax)}, indent=2, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
