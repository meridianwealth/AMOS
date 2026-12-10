"""R-CL04 / CL-1370 STEP 1 — break each sizing option ALONE on our stores (session A1, 2026-12-10).

    py -3.14 research/R-CL04-step1-break.py [--placebo N] > OUT.json

A MEASUREMENT for step 1 of the four steps, NOT a gate: it decides nothing and is not the
pre-registered run (that is step 4's `scripts/mc_*.py`, committed alone after its pre-registration).
Reads the LIVE root's stores read-only through `scripts/mc_cl04_regime_sizing.py`'s own loaders
(the held book replayed from each strategy's registered rule on vendor history; never the paper book,
which Hussain HELD on 2026-12-10). Writes nothing: the result is printed as JSON.

Three options, each broken alone, in two worlds:

  WORLD X (cross-asset, the composition that runs): labels = the cross-asset loop's own CAUSAL calls
  on PANEL-I2 / CROSS-2 (historical-sweep and live rows; CL-973 back-label rows EXCLUDED - they are
  hindsight labels), fragility = the p_exit_within_5 the loop RECORDED on each call (the monitor as
  it answered then, with its CL-725 refit chain). Window: the first recorded fragility bar to the
  newest call (2023-07-31 .. 2026-12-09), which holds the 2026-11-20..23 and 11-25 dislocations.
  WORLD S (single-asset): labels = `regime_estimator.filtered_labels` on each strategy's own
  instrument; fragility = `regime_exit` fitted on every book instrument's bars through FIT_END with
  `mc_f11_regime_modules`' price-derived proxies, applied forward. Window: FIT_END .. newest bar.

  A  constant size, m = 1
  B  regime tiers, m_s = min(1, sigma_calm / sigma_s), sigma from bars before the window (c1's rule)
  C  fragility-keyed: C-cut m = 0.5 when p >= q80 (q from before the window), else 1 (R-CL04 (d));
                      C-rank m = 1 - 0.5 * F(p), F the empirical CDF of p before the window
                      (uses the monitor's RANKING, not its level: it discriminates, it is not calibrated)
     A BASE_RATE answer (no fitted model) never moves size in either C variant.

Controls per scheme: exposure-matched constant; lateness (signal shifted L bars later); placebo
(signal rotated circularly by >= 60 bars, seed 20261210).
"""
from __future__ import annotations

import argparse
import bisect
import json
import random
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.mc_cl04_regime_sizing as G  # noqa: E402
import scripts.mc_f11_regime_modules as F11  # noqa: E402
from adaptive_apex.runtime import regime_exit as RX  # noqa: E402
from adaptive_apex.runtime.parameter_store import ParameterStore  # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402

DEFINITION, VERSION, BACK = "PANEL-I2", "CROSS-2", "back-label"
SEED, PLACEBO_MIN, LAGS = 20261210, 60, (0, 1, 3, 5, 10)
FIT_END_S = "2019-12-31"   # world S: chosen a priori so 2020 and 2022 are scored, not fitted
CALM = {"X": G.ON, "S": "LOW_VOLATILITY_RANGE"}


# ------------------------------------------------------------------ world X --
def calls_x():
    """{bar: row} newest causal PANEL-I2 / CROSS-2 call per bar (no back-labels)."""
    out = {}
    for line in open(G.CALLS, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        if (r.get("as_of_bar") and r.get("declared_regime") and r.get("phase") != BACK
                and r.get("panel_definition") == DEFINITION
                and r.get("estimator_version") == VERSION):
            out[r["as_of_bar"]] = r
    return dict(sorted(out.items()))


def world_x():
    rows = calls_x()
    labels = {d: (r["declared_regime"], float(r.get("margin") or 0)) for d, r in rows.items()}
    frag = {d: (r["fragility"]["p_exit_within_5"], r["fragility"]["basis"])
            for d, r in rows.items() if r.get("fragility")}
    start = min(frag)
    return labels, frag, start


# ------------------------------------------------------------------ world S --
def world_s(book):
    closes = {sid: series for sid, _, _, series, _ in book}
    cov_u = F11._single_covariates(closes)
    labels, frag_all = {}, {}
    obs = []
    for sid, series in closes.items():
        lab = filtered_labels([{"ts": d, "close": v} for d, v in series])
        seq = [(d, lab[d][0]) for d, _ in series if d in lab]
        labels[sid] = {d: (s, 0.0) for d, s in seq}
        cov = {d: cov_u[(sid, d)] for d, _ in seq if (sid, d) in cov_u}
        o = RX.observations(seq, cov, unit=sid)
        obs += [x for x in o if x["ts"] <= FIT_END_S]
        frag_all[sid] = (seq, cov)
    store = ParameterStore()
    nxt = "2020-01-01"
    store.register(RX.fit(obs, fit_input_span_end=FIT_END_S, recorded_at=FIT_END_S,
                          effective_from=nxt, decided_by="R-CL04 step 1",
                          decision_basis="world S fit through FIT_END_S"))
    mon = RX.ExitMonitor(store)
    frag, fit_p = {}, []
    for sid, (seq, cov) in frag_all.items():
        out, age = {}, 0
        for i, (d, s) in enumerate(seq):
            age = age + 1 if i and seq[i - 1][1] == s else 0
            row = cov.get(d)
            if row is None:
                continue
            prior = cov.get(seq[i - RX.HORIZON_BARS][0]) if i >= RX.HORIZON_BARS else None
            a = mon.assess(state=s, features=RX.features_from(row, age=age, margin=0.0, prior=prior),
                           computed_at=max(d, nxt))
            out[d] = (a.probability, a.basis)
            if d <= FIT_END_S and a.basis == "MODEL":
                fit_p.append(a.probability)
        frag[sid] = out
    fitted = {s: ("weights" in e, e.get("n")) for s, e in store.resolve(
        effective_at=nxt, family=RX.FAMILY).parameters["per_state"].items()}
    return labels, frag, nxt, sorted(fit_p), fitted


# ------------------------------------------------------------------ schemes --
def tiers_from(book, labels_of, before, world):
    per = {}
    for sid, _, _, series, _ in book:
        lab = G.label_on(labels_of(sid), [d for d, _ in series])
        by, prev = {}, None
        for d, px in series:
            if prev and d < before and lab.get(d):
                by.setdefault(lab[d][0], []).append(px / prev - 1)
            prev = px
        for s, xs in by.items():
            if len(xs) >= 20:
                per.setdefault(s, []).append(statistics.pstdev(xs))
    sig = {s: statistics.median(v) for s, v in per.items()}
    calm = sig[CALM[world]]
    return {s: min(1.0, calm / v) for s, v in sig.items()}, sig


def mult_series(series, sig_of, rule):
    """As-of multiplier per bar of `series`: carry the newest signal at or before each date."""
    keys = sorted(sig_of)
    out, j, cur = {}, 0, 1.0
    for d, _ in series:
        while j < len(keys) and keys[j] <= d:
            cur = rule(sig_of[keys[j]])
            j += 1
        out[d] = cur
    return out


def run(book, start, end, mult_of):
    paths, mm = [], []
    for sid, cls, cost, series, pos in book:
        m = mult_of(sid, series)
        p = G.run_path(series, pos, m, cost, start, end)
        dates = [d for d, _ in series if start < d <= end][-len(p["rets"]):] if p["rets"] else []
        paths.append(list(zip(dates, p["rets"])))
        if p["mean_mult"] is not None:
            mm.append(p["mean_mult"])
    return {**G.stats(G.book_rets(paths), 252), "mean_mult": round(statistics.mean(mm), 3)}


def shift(sig, L):
    k = list(sig)
    return {k[i]: sig[k[i - L]] for i in range(L, len(k))} if L else sig


def rotate(sig, r):
    k = list(sig)
    v = [sig[x] for x in k]
    return {k[i]: v[(i - r) % len(v)] for i in range(len(k))}


def schemes(tiers, q, cdf):
    def cut(sig):
        p, basis = sig
        return 0.5 if (basis == "MODEL" and p is not None and p >= q) else 1.0

    def rank(sig):
        p, basis = sig
        if basis != "MODEL" or p is None:
            return 1.0
        return 1.0 - 0.5 * bisect.bisect_right(cdf, p) / len(cdf)
    return {"B_tiers": ("label", lambda s: tiers.get(s[0], 1.0)),
            "C_cut": ("frag", cut), "C_rank": ("frag", rank)}


def evaluate(book, start, end, sig_by_kind, sch, placebo_n):
    out = {"A_const": run(book, start, end, lambda sid, s: {d: 1.0 for d, _ in s})}
    rng = random.Random(SEED)
    for name, (kind, rule) in sch.items():
        sig = sig_by_kind[kind]
        main = run(book, start, end, lambda sid, s: mult_series(s, sig(sid), rule))
        k = main["mean_mult"]
        matched = run(book, start, end, lambda sid, s: {d: k for d, _ in s})
        late = {L: run(book, start, end,
                       lambda sid, s: mult_series(s, shift(sig(sid), L), rule))["calmar"]
                for L in LAGS}
        pl = []
        for _ in range(placebo_n):
            r = rng.randint(PLACEBO_MIN, 10 ** 6)
            pl.append(run(book, start, end, lambda sid, s: mult_series(
                s, rotate(sig(sid), r % max(1, len(sig(sid)) - PLACEBO_MIN) + PLACEBO_MIN), rule))["calmar"])
        out[name] = {**main, "matched": matched, "lateness_calmar": late,
                     "placebo_beaten": round(sum(1 for x in pl if x is not None and main["calmar"] > x)
                                             / max(1, len(pl)), 3)}
    return out


def episodes(book, labels_x, frag_x, mult_rules, bars=("2026-11-13", "2026-12-09")):
    """Per-bar book multipliers and the book return over the dislocation window, per scheme."""
    rows = []
    for d in sorted(x for x in labels_x if bars[0] <= x <= bars[1]):
        f = frag_x.get(d, (None, None))
        rows.append({"bar": d, "state": labels_x[d][0], "p": None if f[0] is None else round(f[0], 3),
                     "basis": f[1], **{n: round(r(labels_x[d] if k == "label" else f), 3)
                                       for n, (k, r) in mult_rules.items()}})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--placebo", type=int, default=200)
    a = ap.parse_args(argv)
    book, skipped = G.held_book()
    end = max(s[-1][0] for _, _, _, s, _ in book)
    res = {"book": len(book), "skipped": skipped, "end": end}

    lx, fx, sx = world_x()
    tiers_x, sig_x = tiers_from(book, lambda sid: lx, sx, "X")
    pre = sorted(p for d, (p, b) in fx.items() if b == "MODEL" and p is not None)
    # q and the CDF from the loop's own recorded answers in the first year it answered: the window
    # starts there too, so this is in-sample for the cut point; stated, and read with the matched control
    first_year = sorted(p for d, (p, b) in fx.items() if b == "MODEL" and p is not None
                        and d < str(int(sx[:4]) + 1) + sx[4:])
    qx = first_year[int(0.8 * (len(first_year) - 1))]
    sch_x = schemes(tiers_x, qx, first_year)
    res["X"] = {"labels": [min(lx), max(lx), len(lx)], "window_start": sx,
                "tiers": {k: round(v, 3) for k, v in tiers_x.items()},
                "sigma": {k: round(v, 5) for k, v in sig_x.items()}, "q80": round(qx, 3),
                "model_share": round(len(pre) / len(fx), 3),
                "basis_by_state": _basis(lx, fx),
                "eval": evaluate(book, sx, end, {"label": lambda sid: lx, "frag": lambda sid: fx},
                                 sch_x, a.placebo),
                "dislocation_window": episodes(book, lx, fx, sch_x)}

    ls, fs, ss, fit_p, fitted = world_s(book)
    tiers_s, sig_s = tiers_from(book, lambda sid: ls[sid], ss, "S")
    qs = fit_p[int(0.8 * (len(fit_p) - 1))]
    sch_s = schemes(tiers_s, qs, fit_p)
    res["S"] = {"window_start": ss, "fitted_states": fitted,
                "tiers": {k: round(v, 3) for k, v in tiers_s.items()},
                "sigma": {k: round(v, 5) for k, v in sig_s.items()}, "q80": round(qs, 3),
                "eval": evaluate(book, ss, end, {"label": lambda sid: ls[sid],
                                                 "frag": lambda sid: fs[sid]}, sch_s, a.placebo),
                "eval_from_2023_07_31": evaluate(book, sx, end, {"label": lambda sid: ls[sid],
                                                                 "frag": lambda sid: fs[sid]},
                                                 sch_s, 0)}
    print(json.dumps(res, indent=1, default=str))


def _basis(lx, fx):
    out = {}
    for d, (p, b) in fx.items():
        s = lx[d][0]
        out.setdefault(s, {}).setdefault(b, 0)
        out[s][b] += 1
    return out


if __name__ == "__main__":
    main()
