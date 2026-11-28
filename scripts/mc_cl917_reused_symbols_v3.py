"""MC gate for F14 / CL-917, THIRD ROUND: the planted worlds read through F199's
own engine, with their parameters drawn from our own stores.

Pre-registered in research/R-CL917-reused-symbols.md, section "Step 4g — FRESH
pre-registration, third round (committed before its gate exists)", commit
446065ae, before this file was written. Two changes against the first two
rounds, as that section states them:

  1. each member's figure is F199's own (`research/measure_f199_cl58_survivorship.py`
     `positions`, `bounds`, `engine`, called as its `measure` calls them) for
     `ts_momentum` and `ma_cross`, at its decision delta, with its own rule for
     a departed name;
  2. the worlds' parameters are drawn from Step 4f's measurements: an ordinary
     member's (mean, volatility) from the 500 current members; a departing
     company's from the served departed series inside the members' largest
     volatility; a reusing listing's (gap, mean, volatility) from the reused
     series inside the same bound. The member moments are recomputed here from
     the frozen cache by Step 4f's own function, because its record keeps only
     their summary; the reused and departed rows are read from its record.

Counts are the second round's (4 reused, 17 that leave, 10 that depart
unreused, 2 old-holder traps of 120). Rule A and the date test are the first
round's, imported. Arms AS_IS, A, AB, C and criteria S1 to S5 are unchanged;
S5 is the plant (C's mean error above AS_IS's, every seed).

Run: py -3.14 scripts/mc_cl917_reused_symbols_v3.py [--seed N ...] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in (REPO, REPO / "research"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import scripts.mc_cl917_reused_symbols as G1  # noqa: E402

#: F199's measurement module and the window's dates, bound by `init()`. It is imported there and
#: not here because it lives under research/, which the commit route's landed-tree import check
#: does not carry; nothing below runs before `init()`.
F = None
TOTAL = None
DATES: list = []
T0 = END = None


def init():
    global F, TOTAL, DATES, T0, END
    if F is not None:
        return
    import measure_f199_cl58_survivorship as _F
    F = _F
    TOTAL = F.WARM + WINDOW
    DATES = [str(np.busday_offset("2015-01-02", k, roll="forward")) for k in range(TOTAL)]
    T0, END = DATES[F.WARM], DATES[-1]

R24 = {
    "red": [
        "C: every removed member cut at its removal day, so F199's own rule treats it as departed and the "
        "haircut lands when the timing rule holds it; S5 needs its mean error ABOVE doing nothing, every seed.",
        "AS_IS: joined by ticker, a reused symbol's member reads another listing; S1 needs AB no worse.",
    ],
    "green": [
        "AB on the same worlds: S1 no worse than AS_IS, S2 no worse than A, S3 no old-holder series "
        "admitted, S4 rule A exact, in every seed.",
    ],
    "same_path": (
        "Every figure is F199's shipped positions, bounds and engine, called as its measure calls them; "
        "the four arms differ only in which series each member's name is joined to."),
    "seeds": {
        "fixed": [91731, 141131],
        "fresh": "2026112031, passed with --seed, run once after the fixed seeds",
    },
}

FAMILIES = ("ts_momentum", "ma_cross")
WINDOW = 1260
WORLDS = 200
N_MEMBERS = 120
N_REUSED, N_LEAVE, N_DEPART_CLEAN, N_TRAP = 4, 17, 10, 2
P_SERVED_OLD = 0.8
PARAMS = REPO / "artifacts" / "cl917_reused_tickers" / "world_parameters_run1.json"



def tables():
    """The three empirical tables the worlds draw from (Step 4g, change two)."""
    import measure_cl917_options as O
    import measure_cl917_world_parameters as W
    doc = json.loads(PARAMS.read_text(encoding="utf-8"))
    _series_by, m = F.load()
    every = O.all_series()
    members = []
    for s in sorted(every):
        if s in m._current:
            mo = W.moments(every[s])
            if mo:
                members.append((mo["mean"], mo["sd"]))
    cap = max(sd for _, sd in members)
    departed = [(r["mean"], r["sd"]) for _, r in sorted(doc["departed"].items()) if r["sd"] <= cap]
    reusing = [(r["gap_trading_days"], r["mean"], r["sd"]) for _, r in sorted(doc["reused"].items())
               if r["sd"] <= cap]
    return {"members": members, "departed": departed, "reusing": reusing, "cap": cap}


def series_of(returns, first_index):
    px = 100.0 * np.cumprod(1.0 + np.asarray(returns, dtype=float))
    return [(DATES[first_index + k], float(v)) for k, v in enumerate(px)]


def figures(series):
    """{family: F199's Sharpe at its decision delta}, or None where F199 would not load or
    measure the series."""
    if series is None or len(series) <= F.WARM + 2:
        return None
    sb, eb = F.bounds(series, T0, END)
    if eb - sb < 2:
        return None
    departed = series[-1][0] < END
    out = {}
    for f in FAMILIES:
        sh, _net, _ = F.engine(series, F.positions(f, series), sb, eb, F.DECISION_DELTA, departed)
        out[f] = sh
    return out


def one_world(rng, tb):
    idx = rng.permutation(N_MEMBERS).tolist()
    reused = set(idx[:N_REUSED])
    clean = set(idx[N_REUSED:N_REUSED + N_DEPART_CLEAN])
    a = N_REUSED + N_DEPART_CLEAN
    leave = set(idx[a:a + N_LEAVE])
    trap = set(idx[a + N_LEAVE:a + N_LEAVE + N_TRAP])
    truth, arms = [], {"AS_IS": [], "A": [], "AB": [], "C": []}
    c = {"recall_n": 0, "recall_hit": 0, "false_leave": 0, "admitted_old_holder": 0,
         "trap_as_if_removed": 0, "reusing_listing_in_window": 0}
    for i in range(N_MEMBERS):
        departs = i in reused or i in clean
        mean, sd = (tb["departed"] if departs else tb["members"])[
            int(rng.integers(len(tb["departed"] if departs else tb["members"])))]
        own = rng.normal(mean, sd, TOTAL)
        removed = None
        if departs or i in leave:
            removed = F.WARM + int(rng.integers(1, WINDOW))
        own_full = series_of(own, 0)
        own_cut = own_full[:removed + 1] if removed is not None else None
        f_full = figures(own_full)
        f_cut = figures(own_cut) if own_cut is not None else None
        if departs:
            truth.append(f_cut)
        else:
            truth.append(f_full)
        if i in reused:
            gap, lmean, lsd = tb["reusing"][int(rng.integers(len(tb["reusing"])))]
            start = removed + int(gap)
            listing = None
            if start < TOTAL - 1:
                listing = series_of(rng.normal(lmean, lsd, TOTAL - start), start)
                c["reusing_listing_in_window"] += 1
            served = rng.random() < P_SERVED_OLD
            f_plain = figures(listing)
            gap_named = G1.rule_a(start, removed)
            c["recall_n"] += 1
            c["recall_hit"] += int(gap_named)
            arms["AS_IS"].append(f_plain)
            arms["A"].append(None if gap_named else f_plain)
            old = (0, removed) if served else None
            arms["AB"].append(f_cut if (gap_named and G1.date_test(old, removed)) else
                              (None if gap_named else f_plain))
            arms["C"].append(None)            # a series that starts after the cut is empty
        else:
            first = 0
            gap_named = G1.rule_a(first, removed)
            if i in leave and gap_named:
                c["false_leave"] += 1
            plain = f_cut if departs else f_full
            arms["AS_IS"].append(plain)
            arms["A"].append(None if gap_named else plain)
            arms["AB"].append(None if gap_named else plain)
            arms["C"].append(f_cut if removed is not None else f_full)
            if i in trap:
                old = (-300, -1)
                c["admitted_old_holder"] += int(G1.date_test(old, None))
                c["trap_as_if_removed"] += int(G1.date_test(old, F.WARM + int(rng.integers(1, WINDOW))))

    def mean_of(rows, f):
        xs = [r[f] for r in rows if r is not None and r.get(f) is not None]
        return float(np.mean(xs)) if xs else float("nan")
    errs = {}
    for k, rows in arms.items():
        errs[k] = float(np.mean([abs(mean_of(rows, f) - mean_of(truth, f)) for f in FAMILIES]))
    return errs, c


def run(seed: int, tb) -> dict:
    rng = np.random.default_rng(seed)
    errs = {k: [] for k in ("AS_IS", "A", "AB", "C")}
    tot = {}
    for _ in range(WORLDS):
        e, c = one_world(rng, tb)
        for k in errs:
            errs[k].append(e[k])
        for k, v in c.items():
            tot[k] = tot.get(k, 0) + v
    me = {k: float(np.mean(v)) for k, v in errs.items()}
    v = {"seed": seed, "worlds": WORLDS, "mean_error": me, "counts": tot,
         "S1": me["AB"] <= me["AS_IS"], "S2": me["AB"] <= me["A"],
         "S3": tot["admitted_old_holder"] == 0,
         "S4": tot["recall_hit"] == tot["recall_n"] and tot["false_leave"] == 0,
         "S5_plant_red": me["C"] > me["AS_IS"],
         "not_preregistered": {"trap_as_if_removed_admitted": tot["trap_as_if_removed"],
                               "reusing_listing_in_window": tot["reusing_listing_in_window"]}}
    v["GATE_SOUND"] = v["S5_plant_red"]
    v["PASS"] = bool(v["GATE_SOUND"] and v["S1"] and v["S2"] and v["S3"] and v["S4"])
    return v


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    init()
    tb = tables()
    runs = [run(s, tb) for s in (a.seed or R24["seeds"]["fixed"])]
    doc = {"prereg": "research/R-CL917-reused-symbols.md Step 4g (446065ae)", "r24": R24,
           "families": FAMILIES, "window": WINDOW, "warm": F.WARM, "delta": F.DECISION_DELTA,
           "tables": {"members": len(tb["members"]), "departed": len(tb["departed"]),
                      "reusing": len(tb["reusing"]), "volatility_cap": tb["cap"]},
           "planted": {"reused": N_REUSED, "leave": N_LEAVE, "depart_unreused": N_DEPART_CLEAN,
                       "trap": N_TRAP},
           "runs": runs}
    text = json.dumps(doc, indent=1, sort_keys=True, default=float)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    print(text)
    ok = all(v["PASS"] for v in runs)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
