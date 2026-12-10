"""F101 / CL-1183 gate (R-CL1183-1): the book-level ES budget caps every recommended point, a book below its
floors recommends nothing and says UNMEASURED, and a cost floor above the bounded point reads NOT FUNDABLE AT
FRAMEWORK SIZE instead of a range at the floor.

Pre-registration: `research/R-CL1183-book-es-budget.md` section 4 (committed alone at c2e31677, before this
gate and before any build). Every world runs the REAL `budget_estimator.estimate_budget` and the REAL
`dynamic_envelope.es_budget_fraction` on drawn returns; nothing in the estate is read or written.

    py -3.14 scripts/mc_cl1183_book_es.py [--seed N] [--worlds 2000] [--plant floor|claim] [--out PATH]
"""
from __future__ import annotations

import argparse, json, pathlib, random, sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "--plant floor: the range collapses onto the floor when floor > 1.5 x point, as HEAD does; I1 must fail",
        "--plant claim: the book ES fraction is not passed, so the record keeps the clamp sentence; I2 or I3 must fail",
    ],
    "green": ["no plant: I1, I2 and I3 hold on every world; I4 holds on >= 50 qualifying worlds a seed"],
    "same_path": "the same drawn worlds under every plant, plant or not",
    "seeds": {"fixed": [1183, 20261210], "fresh": "--seed, drawn at run time and recorded"},
}
PREREG = "research/R-CL1183-book-es-budget.md section 4 (c2e31677), corrected 4.1 (df1bd08e) after run 1"
CAPITAL = 10_000.0          # derived from data: the live framework's capital (t2_status, 2026-12-10)
KELLY_CAP = 0.213           # derived from data: the live framework's c(L) (t2_status, 2026-12-10)
TOL = 1e-6                  # I2 (point vs es_fraction x capital), unchanged
TOL_I1 = 0.0125              # derived: the record rounds to pennies; 0.005 + 1.5 x 0.005 (correction 4.1)
I4_MIN = 50                 # chosen a priori (pre-registration section 4)


def _gauss_path(rng, n, mu, sigma):
    return [rng.gauss(mu, sigma) for _ in range(n)]


def _world(rng):
    n = rng.randint(50, 300)
    k = rng.randint(3, 40)
    strategies = [(rng.uniform(-0.0005, 0.002), rng.uniform(0.003, 0.03)) for _ in range(k)]
    paths = [_gauss_path(rng, n, mu, s) for mu, s in strategies]
    book = [sum(p[i] for p in paths) / k for i in range(n)]
    mu, s = rng.uniform(-0.0005, 0.002), rng.uniform(0.003, 0.03)
    cand = _gauss_path(rng, n, mu, s)
    floor = 10 ** rng.uniform(1.0, 3.69897)        # GBP 10 to 5,000, log-uniform
    bound = 10 ** rng.uniform(1.30103, 3.30103)    # GBP 20 to 2,000, log-uniform
    return n, book, cand, floor, bound


def _estimate(BE, cand, floor, bound, es_frac, es_basis, plant):
    kw = dict(strategy_id="S-1183", venue="ibkr", declared_side_cost_bps=10.0,
              median_dollar_volume=1e12, capital_gbp=CAPITAL, forward_returns=cand,
              current_drawdown=0.0, ruled_dd_limit=0.30, kelly_cap=KELLY_CAP,
              framework_notional_gbp=bound,
              floor={"floor_gbp": floor, "basis": "drawn a priori (CL-1183 gate)"})
    if plant != "claim":
        kw.update(book_es_fraction=es_frac, book_es_basis=es_basis)
    return BE.estimate_budget(**kw)


def run_seed(seed, n_worlds, plant):
    from adaptive_apex.testing import budget_estimator as BE
    from adaptive_apex.testing.dynamic_envelope import es_budget_fraction
    rng = random.Random(seed)
    res = {"seed": seed, "worlds": 0, "ranged": 0, "not_fundable": 0, "es_zero": 0,
           "i1_bad": 0, "i2_bad": 0, "i3_bad": 0, "i4_worlds": 0, "i4_bad": 0, "examples": []}
    for _ in range(n_worlds):
        n, book, cand, floor, bound = _world(rng)
        es_frac = es_budget_fraction(book)
        es_basis = f"book ES budget on a drawn paper book of {n} days (gate world)"
        est = _estimate(BE, cand, floor, bound, es_frac, es_basis, plant)
        res["worlds"] += 1
        rec = est.recommended_gbp
        point = getattr(est, "point_gbp", None)
        if plant == "floor" and point is not None and rec is None and "NOT FUNDABLE" in est.basis:
            # HEAD's arithmetic: the range collapses onto the floor
            lo = max(floor, 0.5 * point)
            hi = min(est.ceiling_gbp, max(1.5 * point, floor))
            rec = (lo, max(lo, hi))
        basis = est.basis or ""
        bad = []
        if rec is not None:
            res["ranged"] += 1
            lo, hi = rec
            p = point if point is not None else (est.sizing_fraction or 0.0) * CAPITAL
            if hi > 1.5 * p + TOL_I1 or hi > bound + TOL_I1 or lo < floor - TOL_I1:
                bad.append("i1")
            if p > es_frac * CAPITAL + TOL:
                bad.append("i2")
        elif "NOT FUNDABLE AT FRAMEWORK SIZE" in basis:
            res["not_fundable"] += 1
        if es_frac == 0.0:
            res["es_zero"] += 1
            if rec is not None or not ("UNMEASURED" in basis or "non-positive" in basis) \
                    or "clamps at allocation" in basis:
                bad.append("i3")
        if (n >= 100 and es_frac > 0 and point is not None and point > 0
                and floor <= 0.5 * point and plant is None):
            res["i4_worlds"] += 1
            if rec is None:
                bad.append("i4")
        for b in bad:
            res[f"{b}_bad"] += 1
        if bad and len(res["examples"]) < 3:
            res["examples"].append({"bad": bad, "n": n, "es": es_frac, "floor": round(floor, 2),
                                    "bound": round(bound, 2), "point": point, "rec": rec,
                                    "basis": basis[:240]})
    res["i1_holds"] = res["i1_bad"] == 0
    res["i2_holds"] = res["i2_bad"] == 0
    res["i3_holds"] = res["i3_bad"] == 0
    res["i4_holds"] = res["i4_bad"] == 0 and (plant is not None or res["i4_worlds"] >= I4_MIN)
    res["i4_void"] = plant is None and res["i4_worlds"] < I4_MIN
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--worlds", type=int, default=2000)
    ap.add_argument("--plant", choices=("floor", "claim"))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(1, 2**32)
    res = dict(run_seed(seed, a.worlds, a.plant), plant=a.plant, prereg=PREREG)
    if a.plant is None:
        res["verdict"] = ("VOID" if res["i4_void"] else
                          "PASS" if res["i1_holds"] and res["i2_holds"] and res["i3_holds"] and res["i4_holds"]
                          else "FAIL")
    elif a.plant == "floor":
        res["verdict"] = "RED (plant caught)" if not res["i1_holds"] else "GREEN (plant MISSED)"
    else:
        res["verdict"] = ("RED (plant caught)" if not (res["i2_holds"] and res["i3_holds"])
                          else "GREEN (plant MISSED)")
    text = json.dumps(res, indent=2, sort_keys=True, default=str)
    print(text)
    if a.out:
        from adaptive_apex.runtime.durable_replace import write_text
        write_text(pathlib.Path(a.out), text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
