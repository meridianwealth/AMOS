"""CL-04 / F11: experiments E2, E3 and E4, as pre-registered before any run.

    py -3.14 scripts/mc_cl04_e2_e4.py            # the run, to stdout
    py -3.14 scripts/mc_cl04_e2_e4.py --record   # plus artifacts/mc_cl04_e2_e4/run_20261116.json

PRE-REGISTERED in research/R-CL04-regime-sizing-multipliers.md, sections 13.3 to 13.5,
committed in caaa1408 before any run. This script reuses section 6's machinery from
`scripts/mc_cl04_regime_sizing.py` unchanged: the same held book, labels, split, mechanics,
cost, placebo seed and statistics.

IMPLEMENTATION CHOICES the note leaves open. They are stated here and committed with the
script, before its first run.

E2 (persistence-penalised labels, the jump-model form of Shu, Yu & Mulvey 2024):
  - Loss of state s at bar t is -log p_t(s), from the call's own recorded `distribution`
    (floored at 1e-6).
  - A switch costs lambda.
  - The relabelling is CAUSAL. It is the online form: a forward dynamic programme, and the
    label at t is argmin_s V_t(s) using bars <= t only. An offline Viterbi would use the
    future and is a hindsight label, so it is not used.
  - lambda grid, chosen a priori: {0, 0.25, 0.5, 1, 2, 4, 8}. lambda = 0 reproduces the
    argmax.
  - lambda is chosen on the ESTIMATION half (start of labels to SPLIT) by the book Calmar of
    c1 on penalised labels. Ties go to the smaller lambda.
  - c1's tiers are the frozen 1.0 / 0.755 / 0.547 of section 10. They are NOT re-derived on
    the new labels, so the only thing that changes is the labels.
  - The held-out comparison is against the raw labels, on section 6's held-out half, the lag
    sweep {0, 1, 3, 5, 10}, and 200 rotated placebo draws of the PENALISED labels (seed
    20261116, offset >= 60).
  - PASS: c1 on penalised labels beats its exposure-matched constant (Calmar) AND beats 95 %
    of the placebo draws.

E3 (the rebound test):
  - An episode is a maximal run of DISLOCATION labels over every recorded bar.
  - Its 20 bars after are the 20 bars that follow the episode's last bar.
  - Per strategy: two paths over the 21 bars after its last bar dated at or before the
    episode's last bar (the anchor, at most 5 calendar days before it; otherwise skipped).
    Both start from the CUT exposure pos x 0.547 at the anchor, as c1 would hold during the
    episode, so they differ only in how long the cut lingers. HELD restores m = 1 at the
    anchor's close. CUT keeps m = 0.547 for the anchor's close and the next 19 closes, then
    restores. Both pay section 6's side cost on every exposure change, including the
    restore.
  - Per episode: the equal-weight book's compounded window return, HELD minus CUT, over the
    strategies with a series covering the window.
  - Reported: the mean, the median, the count positive, and a two-sided exact sign test.
  - Grade E beside it, reported and deciding nothing: the same split by episodes on or after
    2021-07-22, the PANEL-I2 era, because 17 of 27 episodes come from retired definitions.

E4 (inverse vol with a dead band, and on downside vol):
  - (b) as in section 6. The dead-band variant moves m to the target only when
    |target - m| > band, band in {0.05, 0.10, 0.20}.
  - The downside variant takes the EWMA (lambda 0.94) of min(r, 0)^2, with its own
    estimation-half median as sigma*.
  - Measured on the held-out half, per class: the gross return each variant adds over NONE,
    divided by the extra exposure it trades. That is the break-even side cost in bps per unit
    traded, compared against `SIDE_COST_BY_CLASS`.
  - PASS: section 6's clauses that apply to (b), on the book:
    1. max drawdown improves >= 20 % against NONE;
    2. Calmar >= the exposure-matched constant.
    Clauses 3 and 4 are label-based and section 6 scopes them to (c) and (d).

Writes nothing outside artifacts/. Reads the live root read-only.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.mc_cl04_regime_sizing as G  # noqa: E402

ON, OFF, DIS = G.ON, G.OFF, G.DIS
C1 = {ON: 1.0, OFF: 0.755, DIS: 0.547}          # frozen, section 10
LAMBDAS = (0.0, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0)  # chosen a priori
BANDS = (0.05, 0.10, 0.20)                      # pre-registered, note 13.5
REBOUND_BARS = 20
I2_FROM = "2021-07-22"
OUT = REPO / "artifacts" / "mc_cl04_e2_e4"

R24 = {
    "red": ["E2: the penalised labels rotated by >= 60 bars (placebo)",
            "E2: the exposure-matched constant"],
    "green": ["E2: lambda 0 reproduces the raw argmax labels exactly"],
    "same_path": "scripts/mc_cl04_regime_sizing.py's held_book, run_path, evaluate and stats",
    "seeds": {"fixed": [G.PLACEBO_SEED]},
}


# ------------------------------------------------------------------ E2 ----

def distributions():
    """{as_of_bar: {state: p}}: the newest recorded call per bar (as `regime_labels`)."""
    out = {}
    for line in open(G.CALLS, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        if isinstance(r, dict) and r.get("as_of_bar") and r.get("declared_regime"):
            out[r["as_of_bar"]] = r.get("distribution") or {r["declared_regime"]: 1.0}
    return dict(sorted(out.items()))


def penalised(dists, labels, lam):
    """Online jump-model labels: forward DP, label at t = argmin V_t (bars <= t only).
    Margin is carried from the raw call."""
    states = (ON, OFF, DIS)
    out, V = {}, None
    for d, dist in dists.items():
        loss = {s: -math.log(max(1e-6, float(dist.get(s, 0.0)))) for s in states}
        if V is None:
            V = dict(loss)
        else:
            V = {s: loss[s] + min(V[s2] + (lam if s2 != s else 0.0) for s2 in states)
                 for s in states}
        best = min(states, key=lambda s: (V[s], states.index(s)))
        out[d] = (best, labels[d][1])
    return out


def window_book(book, labels, tiers, start, end):
    """Book stats of fixed tiers on `labels` over (start, end]."""
    paths = []
    for sid, cls, cost, series, pos in book:
        lab = G.label_on(labels, [d for d, _ in series])
        m = {d: (1.0 if lab.get(d) is None else tiers.get(lab[d][0], 1.0)) for d, _ in series}
        p = G.run_path(series, pos, m, cost, start, end)
        dates = [d for d, _ in series if start < d <= end][-len(p["rets"]):] if p["rets"] else []
        paths.append(list(zip(dates, p["rets"])))
    return G.stats(G.book_rets(paths), 252)


def e2(book, labels, args):
    dists = distributions()
    first = min(labels)
    raw_check = penalised(dists, labels, 0.0)
    argmax_ok = all(raw_check[d][0] == labels[d][0] for d in labels)
    fit = {}
    for lam in LAMBDAS:
        pl = penalised(dists, labels, lam)
        fit[lam] = {"calmar_est": window_book(book, pl, C1, first, G.SPLIT)["calmar"],
                    "switches": sum(1 for a, b in zip(list(pl.values()), list(pl.values())[1:])
                                    if a[0] != b[0])}
    lam = max(LAMBDAS, key=lambda x: ((fit[x]["calmar_est"] or -1e9), -x))
    pen = penalised(dists, labels, lam)
    extra = {"tiers_c1": C1}
    raw = G.evaluate(book, labels, extra, ["none", "tiers_c1"])
    pena = G.evaluate(book, pen, extra, ["tiers_c1"])["tiers_c1"]
    k = pena["mean_mult"] or 1.0
    extra["tiers_const"] = {ON: k, OFF: k, DIS: k}
    matched = G.evaluate(book, {d: (ON, 0.0) for d in labels}, extra,
                         ["tiers_const"])["tiers_const"]["book"]
    lateness = {}
    for L in G.LAGS:
        lateness[L] = {"raw": G.evaluate(book, G.shifted(labels, L), extra,
                                         ["tiers_c1"])["tiers_c1"]["book"],
                       "penalised": G.evaluate(book, G.shifted(pen, L), extra,
                                               ["tiers_c1"])["tiers_c1"]["book"]}
    rng = random.Random(G.PLACEBO_SEED)
    n, cal = len(pen), []
    for _ in range(args.placebo):
        kk = rng.randint(G.PLACEBO_MIN, n - G.PLACEBO_MIN)
        cal.append(G.evaluate(book, G.rotated(pen, kk), extra,
                              ["tiers_c1"])["tiers_c1"]["book"]["calmar"])
    mine = pena["book"]["calmar"]
    beaten = sum(1 for x in cal if x is not None and mine is not None and mine > x) / max(1, len(cal))
    passed = (mine is not None and matched["calmar"] is not None
              and mine >= matched["calmar"] and beaten >= 0.95)
    return {"lambda_fit": {str(k_): v for k_, v in fit.items()}, "lambda": lam,
            "green_lambda0_is_argmax": argmax_ok,
            "switches_heldout": {"raw": _switches(labels, G.SPLIT),
                                 "penalised": _switches(pen, G.SPLIT)},
            "held_out": {"none": raw["none"]["book"], "c1_raw": raw["tiers_c1"]["book"],
                         "c1_penalised": pena["book"], "mean_mult": k,
                         "matched_constant": matched},
            "lateness": {str(L): v for L, v in lateness.items()},
            "placebo_share_beaten": round(beaten, 3), "placebo_n": len(cal),
            "PASS": passed}


def _switches(labels, after):
    v = [s for d, (s, _) in labels.items() if d > after]
    return sum(1 for a, b in zip(v, v[1:]) if a != b)


# ------------------------------------------------------------------ E3 ----

def episodes(labels):
    keys, out, prev = list(labels), [], None
    for i, d in enumerate(keys):
        s = labels[d][0]
        if s == DIS and prev != DIS:
            out.append([i, i])
        elif s == DIS:
            out[-1][1] = i
        prev = s
    return [(keys[a], keys[b]) for a, b in out]


def sign_test(pos, n):
    """Two-sided exact binomial p for `pos` successes of `n` at 0.5."""
    if n == 0:
        return None
    k = min(pos, n - pos)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return round(min(1.0, 2 * tail), 4)


def e3(book, labels):
    import datetime as dt
    rows = []
    for first, last in episodes(labels):
        held, cut = [], []
        for sid, cls, cost, series, pos in book:
            dates = [d for d, _ in series]
            px = dict(series)
            before = [k for k, d in enumerate(dates) if d <= last]
            if not before:
                continue
            i = before[-1]
            gap = (dt.date.fromisoformat(last) - dt.date.fromisoformat(dates[i])).days
            if gap > 5 or i + REBOUND_BARS + 1 >= len(dates):
                continue
            window = set(dates[i:i + REBOUND_BARS])
            e0 = pos.get(dates[i], 0.0) * C1[DIS]
            for target, m in ((held, lambda d: 1.0),
                              (cut, lambda d: C1[DIS] if d in window else 1.0)):
                eq, prev_e = 1.0, e0
                for k in range(i + 1, i + REBOUND_BARS + 2):
                    dp = dates[k - 1]
                    e = pos.get(dp, 0.0) * m(dp)
                    eq *= 1 + e * (px[dates[k]] / px[dp] - 1) - abs(e - prev_e) * cost
                    prev_e = e
                target.append(eq - 1.0)
        if held:
            rows.append({"first": first, "last": last, "n_strategies": len(held),
                         "held": round(statistics.mean(held), 5),
                         "cut": round(statistics.mean(cut), 5),
                         "held_minus_cut": round(statistics.mean(held) - statistics.mean(cut), 5)})

    def summary(rs):
        diffs = [r["held_minus_cut"] for r in rs]
        pos = sum(1 for x in diffs if x > 0)
        return {"n_episodes": len(diffs),
                "mean": round(statistics.mean(diffs), 5) if diffs else None,
                "median": round(statistics.median(diffs), 5) if diffs else None,
                "n_positive": pos, "sign_test_p": sign_test(pos, len(diffs))}
    return {"episodes": rows, "all": summary(rows),
            "grade_E_panel_i2_era": summary([r for r in rows if r["first"] >= I2_FROM])}


# ------------------------------------------------------------------ E4 ----

def ewma_downside(series):
    out, var, prev = {}, None, None
    for d, px in series:
        if prev is not None and prev > 0:
            r = min(0.0, px / prev - 1)
            var = r * r if var is None else G.LAMBDA * var + (1 - G.LAMBDA) * r * r
        out[d] = math.sqrt(var) if var else None
        prev = px
    return out


def invvol_mult(series, *, band=0.0, downside=False):
    vol = (ewma_downside if downside else G.ewma_vol)(series)
    est = [v for d, v in vol.items() if v and d <= G.SPLIT]
    star = statistics.median(est) if est else None
    mult, cur = {}, 1.0
    for d, _ in series:
        v = vol.get(d)
        target = 1.0 if (not star or not v) else min(1.0, star / v)
        if abs(target - cur) > band:
            cur = target
        mult[d] = cur
    return mult


def gross_and_turnover(series, pos, mult, start, end):
    p = G.run_path(series, pos, mult, 0.0, start, end)
    turn, prev_e, prev_d = 0.0, None, None
    for d, _ in series:
        if prev_d is not None and start < d <= end:
            e = pos.get(prev_d, 0.0) * mult.get(prev_d, 1.0)
            if prev_e is not None:
                turn += abs(e - prev_e)
            prev_e = e
        elif d <= start:
            prev_e = pos.get(d, 0.0) * mult.get(d, 1.0)
        prev_d = d
    return sum(p["rets"]), turn


def e4(book):
    end = max(s[-1][0] for _, _, _, s, _ in book)
    variants = {"b": {}, **{f"b_band_{b}": {"band": b} for b in BANDS},
                "b_downside": {"downside": True}}
    out = {}
    for name, kw in variants.items():
        paths, mm, per_class = [], [], {}
        for sid, cls, cost, series, pos in book:
            m = invvol_mult(series, **kw)
            p = G.run_path(series, pos, m, cost, G.SPLIT, end)
            dates = [d for d, _ in series if G.SPLIT < d <= end][-len(p["rets"]):] if p["rets"] else []
            paths.append(list(zip(dates, p["rets"])))
            if p["mean_mult"] is not None:
                mm.append(p["mean_mult"])
            g1, t1 = gross_and_turnover(series, pos, m, G.SPLIT, end)
            g0, t0 = gross_and_turnover(series, pos, {d: 1.0 for d, _ in series}, G.SPLIT, end)
            c = per_class.setdefault(cls, {"gain": 0.0, "extra_turn": 0.0, "side_cost": cost})
            c["gain"] += g1 - g0
            c["extra_turn"] += t1 - t0
        for c in per_class.values():
            c["break_even_bps"] = (round(1e4 * c["gain"] / c["extra_turn"], 2)
                                   if c["extra_turn"] > 0 else None)
            c["side_cost_bps"] = round(1e4 * c["side_cost"], 2)
            c["gain"], c["extra_turn"] = round(c["gain"], 5), round(c["extra_turn"], 3)
        out[name] = {"book": G.stats(G.book_rets(paths), 252),
                     "mean_mult": round(statistics.mean(mm), 3) if mm else None,
                     "per_class": per_class}
    none = G.evaluate(book, {}, {}, ["none"])["none"]["book"]
    for name, v in out.items():
        k = v["mean_mult"] or 1.0
        # a constant needs a label on every date (the tiers path gives m = 1 without one)
        all_on = {d: (ON, 0.0) for _, _, _, s, _ in book for d, _ in s}
        matched = G.evaluate(book, all_on, {"tiers_const": {ON: k, OFF: k, DIS: k}},
                             ["tiers_const"])["tiers_const"]["book"]
        dd_ok = (none["maxdd"] is not None and v["book"]["maxdd"] is not None
                 and abs(v["book"]["maxdd"]) <= 0.8 * abs(none["maxdd"]))
        cal_ok = (v["book"]["calmar"] is not None and matched["calmar"] is not None
                  and v["book"]["calmar"] >= matched["calmar"])
        v["matched_constant"] = matched
        v["clause1_dd_20pct"], v["clause2_calmar_vs_matched"] = dd_ok, cal_ok
        v["PASS"] = dd_ok and cal_ok
    return {"none": none, "variants": out}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--placebo", type=int, default=G.PLACEBO_N)
    ap.add_argument("--only", choices=("e2", "e3", "e4"))
    args = ap.parse_args(argv)
    labels = G.regime_labels()
    book, skipped = G.held_book()
    res = {"split": G.SPLIT, "labels": [min(labels), max(labels)], "n_book": len(book),
           "skipped": skipped}
    if args.only in (None, "e3"):
        res["E3"] = e3(book, labels)
    if args.only in (None, "e4"):
        res["E4"] = e4(book)
    if args.only in (None, "e2"):
        res["E2"] = e2(book, labels, args)
    res["R24"] = R24
    print(json.dumps({k: v for k, v in res.items() if k != "R24"}, indent=1, default=str)[:30000])
    if args.record:
        from adaptive_apex.governance.gate_report import write_record
        out = write_record(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n",
                           OUT / "run_20261116.json")
        print("record:", out)


if __name__ == "__main__":
    main()
