"""CL-1370 / CL-04: does sizing on the regime predictor (estimator + decay monitor) beat constant size?

    py -3.14 scripts/mc_cl1370_predictor_sizing.py            # the run, to stdout
    py -3.14 scripts/mc_cl1370_predictor_sizing.py --record   # plus artifacts/mc_cl1370_predictor_sizing/

PRE-REGISTERED in research/R-CL04-regime-sizing-multipliers.md section 18, committed in a1de7a71 before
this file existed (session A1, 2026-12-10). Read that section for the design; in short: schemes A
(constant), inverse vol, B-S tiers, C-S fragility rank and D-S (tiers released by the monitor's
within-state fragility rank) are scored on an UNTOUCHED universe U and on the held book in world S,
fit through 2019-12-31, scored from 2020-01-01; the cross-asset pair is reported over the November
2026 dislocations. Two placebo seeds; GREEN and RED plants; the feasibility block is read before any
return is scored (`prereg_feasibility.require_inputs`).

Read-only on the live root. Never reads data/tester/t1_state.jsonl (HELD by Hussain, 2026-12-10).
Writes only its record under artifacts/, through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import bisect
import importlib.util
import json
import random
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.mc_cl04_regime_sizing as G  # noqa: E402
import scripts.mc_f11_regime_modules as F11  # noqa: E402
from adaptive_apex.governance import prereg_feasibility as PF  # noqa: E402
from adaptive_apex.runtime import regime_estimator as RE  # noqa: E402

_spec = importlib.util.spec_from_file_location("r_cl04_step1", REPO / "research" / "R-CL04-step1-break.py")
S1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S1)

OUT = REPO / "artifacts" / "mc_cl1370_predictor_sizing"
SEEDS = (20261210, 20261211)
PLACEBO_N = 200
MATERIALITY = 0.05
DD_CUT, PLACEBO_BAR, LATE_KEEP, LATE_L = 0.20, 0.95, 0.5, 3
MIN_BARS = 250
U_SIZE, U_MIN_ROWS, U_SKIP = 12, 5000, 12
X_FROM = "2023-07-31"
EPISODE_BARS = ("2026-11-20", "2026-11-23", "2026-11-25")
CALM = "LOW_VOLATILITY_RANGE"

R24 = {
    "red": ["D-S with p shuffled within each state must not satisfy the monitor-adds-value clause",
            "placebo: every scheme's signal rotated circularly by >= 60 bars, two seeds"],
    "green": ["A reproduces each series' unmanaged path (all multipliers 1, no sizing turnover)",
              "B-S on hindsight smoothed_labels beats >= 95% of its placebos in U"],
    "same_path": "research/R-CL04-step1-break.py's run/evaluate over mc_cl04_regime_sizing's run_path",
    "seeds": {"fixed": [SEEDS[0]], "fresh": [SEEDS[1]]},
}


# ------------------------------------------------------------------ inputs --
def _sym(x: str) -> str:
    return str(x).split(".")[0].split("_")[0].split("-")[0].upper()


def book_symbols() -> set:
    from adaptive_apex.testing.forward_registry import read as read_registry
    held = set(json.load(open(G.METRICS, encoding="utf-8"))["metrics"])
    view = read_registry(G.LIVE, path=str(G.M.REG))
    return {_sym(s["instrument"]) for s in view.live if s["strategy_id"] in held}


def universe_u(book_syms: set) -> list:
    F11.CACHE = G.LIVE / "data" / "cache"
    eligible = []
    for p in sorted(F11.CACHE.glob("*_US_daily.csv")):
        name = p.name[:-len("_daily.csv")]
        if name in F11.SINGLE_UNIVERSE:
            continue
        with p.open(encoding="utf-8") as fh:
            if sum(1 for _ in fh) - 1 < U_MIN_ROWS:
                continue
        eligible.append(name)
    rest = [n for n in eligible[U_SKIP:] if _sym(n) not in book_syms]
    return rest[:U_SIZE]


def u_book(names):
    cost = G.M.SIDE_COST_BY_CLASS["equity"]
    out = []
    for n in names:
        cl = F11._load_closes(n)
        out.append((n, "equity", cost, cl, {d: 1.0 for d, _ in cl}))
    return out


# ----------------------------------------------------------------- signals --
def build(book):
    """Labels, fragility and the per-state fit CDFs of world S's construction on `book`."""
    labels, frag, start, fit_p, fitted = S1.world_s(book)
    by_state = {}
    for sid in frag:
        for d, (p, b) in frag[sid].items():
            if d <= S1.FIT_END_S and b == "MODEL" and p is not None and labels[sid].get(d):
                by_state.setdefault(labels[sid][d][0], []).append(p)
    return labels, frag, start, fit_p, {s: sorted(v) for s, v in by_state.items()}, fitted


def vol_sig(book):
    out = {}
    for sid, _, _, series, _ in book:
        v = G.ewma_vol(series)
        est = [x for d, x in v.items() if x and d <= S1.FIT_END_S]
        star = statistics.median(est) if est else None
        out[sid] = {d: (x, star) for d, x in v.items()}
    return out


def joint(labels, frag):
    return {sid: {d: (labels[sid][d][0],) + frag[sid].get(d, (None, None))
                  for d in labels[sid]} for sid in labels}


def schemes(tiers, fit_p, cdf_by_state):
    base = S1.schemes(tiers, None, fit_p)

    def invvol(sig):
        v, star = sig
        return 1.0 if (not star or not v) else min(1.0, star / v)

    def release(sig):
        state, p, basis = sig
        t = tiers.get(state, 1.0)
        if state == CALM or t >= 1.0:
            return 1.0
        cdf = cdf_by_state.get(state)
        if basis != "MODEL" or p is None or not cdf:
            return t
        return t + (1.0 - t) * bisect.bisect_right(cdf, p) / len(cdf)
    return {"invvol": ("vol", invvol), "B_tiers": base["B_tiers"], "C_rank": base["C_rank"],
            "D_release": ("joint", release)}


def shuffled_within_state(joint_sig, seed):
    rng = random.Random(seed)
    out = {}
    for sid, sig in joint_sig.items():
        by = {}
        for d, (s, p, b) in sig.items():
            if b == "MODEL" and p is not None:
                by.setdefault(s, []).append(d)
        new = dict(sig)
        for s, ds in by.items():
            ps = [sig[d][1] for d in ds]
            rng.shuffle(ps)
            for d, p in zip(ds, ps):
                new[d] = (s, p, "MODEL")
        out[sid] = new
    return out


def decision_bars(book, start):
    return len({d for _, _, _, s, _ in book for d, _ in s if d > start})


def turnover(book, start, end, mult_of):
    tot, yrs = 0.0, 0.0
    for sid, _, _, series, pos in book:
        m = mult_of(sid, series)
        prev, n = None, 0
        for d, _ in series:
            if start < d <= end:
                e = pos.get(d, 0.0) * m.get(d, 1.0)
                if prev is not None:
                    tot += abs(e - prev)
                prev, n = e, n + 1
        yrs += n / 252
    return round(tot / yrs, 3) if yrs else None


# --------------------------------------------------------------- the rule --
def clauses(res, base):
    m, mat = res["calmar"], res["matched"]["calmar"]
    dd_ok = res["maxdd"] is not None and base["maxdd"] is not None and \
        abs(res["maxdd"]) <= (1 - DD_CUT) * abs(base["maxdd"])
    gain = (m or 0) - (mat or 0)
    lc = res["lateness_calmar"]
    late = lc.get(LATE_L, lc.get(str(LATE_L)))
    late_ok = gain > 0 and late is not None and (late - mat) >= LATE_KEEP * gain
    return {"dd_cut_20pct": dd_ok, "calmar_vs_matched": gain >= MATERIALITY,
            "placebo_95": res["placebo_beaten"] >= PLACEBO_BAR, "late_keeps_half": late_ok}


def score_world(book, start, end, labels, frag, tiers, fit_p, cdf, seeds, placebo_n):
    sigs = {"label": lambda sid: labels[sid], "frag": lambda sid: frag[sid],
            "vol": (lambda v: lambda sid: v[sid])(vol_sig(book)),
            "joint": (lambda j: lambda sid: j[sid])(joint(labels, frag))}
    sch = schemes(tiers, fit_p, cdf)
    by_seed = {}
    for seed in seeds:
        S1.SEED = seed
        by_seed[seed] = S1.evaluate(book, start, end, sigs, sch, placebo_n)
    return by_seed, sch, sigs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--placebo", type=int, default=PLACEBO_N)
    a = ap.parse_args(argv)

    book, skipped = G.held_book()
    names = universe_u(book_symbols())
    ub = u_book(names)
    start = "2020-01-01"
    # FEASIBILITY, read BEFORE any return is scored (pre-registration section 18)
    feas = PF.require_inputs({
        "U_window_bars": PF.times_entry(decision_bars(ub, S1.FIT_END_S), MIN_BARS),
        "S_window_bars": PF.times_entry(decision_bars(book, S1.FIT_END_S), MIN_BARS)})
    feas["read_before_scoring"] = True
    res = {"feasibility": feas, "preregistration": "a1de7a71", "universe_u": names,
           "book": len(book), "skipped": skipped, "seeds": list(SEEDS), "R24": R24}

    worlds = {}
    for wname, b in (("U", ub), ("S", book)):
        end = max(s[-1][0] for _, _, _, s, _ in b)
        labels, frag, ws, fit_p, cdf, fitted = build(b)
        tiers, sig = S1.tiers_from(b, lambda sid: labels[sid], ws, "S")
        by_seed, sch, sigs = score_world(b, ws, end, labels, frag, tiers, fit_p, cdf, SEEDS, a.placebo)
        base = by_seed[SEEDS[0]]["A_const"]
        verdict = {}
        for name in sch:
            cl = {str(s): clauses(by_seed[s][name], base) for s in SEEDS}
            verdict[name] = {"clauses": cl, "passes": all(all(c.values()) for c in cl.values())}
        turn = {name: turnover(b, ws, end, lambda sid, s, k=k, r=r: S1.mult_series(s, sigs[k](sid), r))
                for name, (k, r) in sch.items()}
        a_turn = turnover(b, ws, end, lambda sid, s: {d: 1.0 for d, _ in s})
        # plants
        jsig = joint(labels, frag)
        S1.SEED = SEEDS[0]
        shuf = shuffled_within_state(jsig, SEEDS[0])
        red = S1.evaluate(b, ws, end, {"joint": lambda sid: shuf[sid]},
                          {"D_shuffled": sch["D_release"]}, 0)["D_shuffled"]
        worlds[wname] = {"window": [ws, end], "fitted_states": fitted,
                         "tiers": {k: round(v, 3) for k, v in tiers.items()},
                         "results": {str(s): v for s, v in by_seed.items()}, "verdict": verdict,
                         "turnover": {**turn, "A_const": a_turn},
                         "red_plant_D_shuffled": {k: red[k] for k in ("cagr", "maxdd", "calmar",
                                                                       "mean_mult")},
                         "from_2023_07_31": S1.evaluate(b, X_FROM, end, sigs, sch, 0),
                         "episode_mult": {n: {d: round(statistics.mean(
                             S1.mult_series(s, sigs[k](sid), r).get(d, 1.0)
                             for sid, _, _, s, _ in b), 3) for d in EPISODE_BARS}
                             for n, (k, r) in sch.items()}}
        if wname == "U":
            smooth = {sid: {d: (st, 0.0) for d, (st, *_r) in
                            RE.smoothed_labels([{"ts": d, "close": v} for d, v in s]).items()}
                      for sid, _, _, s, _ in b}
            stiers, _ = S1.tiers_from(b, lambda sid: smooth[sid], ws, "S")
            S1.SEED = SEEDS[0]
            g = S1.evaluate(b, ws, end, {"label": lambda sid: smooth[sid]},
                            {"B_hindsight": ("label", lambda x: stiers.get(x[0], 1.0))},
                            a.placebo)["B_hindsight"]
            worlds[wname]["green_plant_hindsight"] = {k: g[k] for k in ("calmar", "placebo_beaten",
                                                                        "maxdd", "mean_mult")}
    res["worlds"] = worlds

    # the decision
    u, s = worlds["U"], worlds["S"]
    rec = [n for n in u["verdict"] if u["verdict"][n]["passes"] and s["verdict"][n]["passes"]]

    def cal(w, n):
        return w["results"][str(SEEDS[0])][n]["calmar"]
    adds = ("D_release" in rec and cal(u, "D_release") - cal(u, "B_tiers") >= MATERIALITY
            and cal(s, "D_release") - cal(s, "B_tiers") >= MATERIALITY)
    red_adds = (u["red_plant_D_shuffled"]["calmar"] - cal(u, "B_tiers") >= MATERIALITY
                and s["red_plant_D_shuffled"]["calmar"] - cal(s, "B_tiers") >= MATERIALITY
                and "D_release" in rec)
    green_ok = u["green_plant_hindsight"]["placebo_beaten"] >= PLACEBO_BAR
    res["decision"] = {
        "recommended": rec, "monitor_adds_value": adds,
        "inconclusive": (not green_ok) or red_adds,
        "why_inconclusive": [x for x, bad in (("green plant: placebo cannot see hindsight timing",
                                               not green_ok),
                                              ("red plant: shuffled fragility clears the adds clause",
                                               red_adds)) if bad],
        "outcome": ("INCONCLUSIVE" if (not green_ok) or red_adds else
                    ("RECOMMEND " + ", ".join(rec)) if rec else "A STANDS: no scheme passes in U and S")}

    # reported: world X over the November dislocations
    lx, fx, sx = S1.world_x()
    tx, _ = S1.tiers_from(book, lambda sid: lx, sx, "X")
    first = sorted(p for d, (p, b) in fx.items() if b == "MODEL" and p is not None
                   and d < str(int(sx[:4]) + 1) + sx[4:])
    qx = first[int(0.8 * (len(first) - 1))]
    schx = {k: v for k, v in S1.schemes(tx, qx, first).items() if k in ("B_tiers", "C_cut")}
    endb = max(s[-1][0] for _, _, _, s, _ in book)
    S1.SEED = SEEDS[0]
    res["X_book_reported"] = {"window": [sx, endb],
                              "eval": S1.evaluate(book, sx, endb, {"label": lambda sid: lx,
                                                                   "frag": lambda sid: fx}, schx,
                                                  a.placebo),
                              "dislocation_window": S1.episodes(book, lx, fx, schx)}
    txt = json.dumps(res, indent=1, sort_keys=True, default=str)
    print(json.dumps(res["decision"], indent=1))
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        print("record:", write_record(txt + "\n", OUT / "run_20261210.json"))
    else:
        print(txt[:4000])


if __name__ == "__main__":
    main()
