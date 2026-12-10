"""CL-04: what should the regime-sizing multipliers be? The pre-registered simulation.

    py -3.14 scripts/mc_cl04_regime_sizing.py            # the run, written to stdout
    py -3.14 scripts/mc_cl04_regime_sizing.py --record   # plus the dated record under artifacts/

PRE-REGISTERED in research/R-CL04-regime-sizing-multipliers.md section 6, committed in 97b1499c
before the first run (sha1 1c2a430e of that note). Read the note for the design. In short:
- Replay each held strategy's daily position from its registered rule, as
  scripts/measure_strategy_metrics.py does.
- Apply four sizing schemes:
  - (a) none;
  - (b) inverse-vol, capped at 1;
  - (c) regime tiers, derived (c1) and an a priori grid (c2);
  - (d) a fragility cut from runtime/regime_exit.
- Decide each multiplier at t-1's close, and charge the side cost on every change of exposure.
- Fit on the estimation half and score on the held-out half.
- Run three controls: exposure-matched, placebo (rotated labels) and lateness (labels shifted
  later).

Reads the LIVE root's stores read-only (`governance.live_root`), and writes nothing outside
artifacts/.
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

from adaptive_apex.governance.live_root import live_root  # noqa: E402
import scripts.measure_strategy_metrics as M  # noqa: E402
from adaptive_apex.runtime import regime_exit as RX  # noqa: E402

LIVE = live_root(REPO)
M.REG = LIVE / "data" / "tester" / "registry.jsonl"
M.CACHE = LIVE / "data" / "cache"
CALLS = LIVE / "data" / "loop_state" / "cross_asset_regime_calls.jsonl"
PANEL = LIVE / "data" / "loop_state" / "cross_asset_panel_i2.json"
METRICS = LIVE / "data" / "tester" / "strategy_metrics.json"
OUT = REPO / "artifacts" / "mc_cl04_regime_sizing"

ON, OFF, DIS = "RISK_ON_TREND", "RISK_OFF_TREND", "HIGH_VOLATILITY_DISLOCATION"
SPLIT = "2023-03-15"            # estimation half ends here (pre-registered)
LAMBDA = 0.94                   # RiskMetrics EWMA
GRID = [(0.75, 0.5), (0.5, 0.25), (0.5, 0.0)]
FRAG_Q, FRAG_CUT = 0.80, 0.5
PLACEBO_N, PLACEBO_SEED, PLACEBO_MIN = 200, 20261116, 60
LAGS = (0, 1, 3, 5, 10)

R24 = {
    "red": ["placebo: the same tiers on regime labels rotated by >= 60 bars; a scheme whose "
            "benefit the placebo matches is de-risking, not regime timing",
            "exposure-matched: a constant multiplier equal to the scheme's own mean"],
    "green": ["NONE (m = 1) reproduces each strategy's own replay"],
    "same_path": "measure_strategy_metrics' rule replay (t0_parity._rule_signals or the "
                 "averaged position), the same adjusted series and R-A1 cleaning",
    "seeds": {"fixed": [PLACEBO_SEED]},
}


# ---------------------------------------------------------------- inputs ----

def regime_labels():
    """{as_of_bar: (state, margin)}: the newest recorded call per bar.

    CL-1371 (F11, session A1, 2026-12-10): a CL-973 back-label row is a LABEL
    written after the fact (information set SMOOTHED for most bars), not a
    call, and is skipped, as `cross_asset_loop.score_recorded_calls` skips it.
    Back-labels reached the log after this gate's run of 2026-11-16, so
    skipping them restores the label set that run read; before the fix a
    re-run started its labels at 2012-03-19 and scored on hindsight."""
    out = {}
    for line in open(CALLS, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("phase") == "back-label":
            continue
        if r.get("as_of_bar") and r.get("declared_regime"):
            out[r["as_of_bar"]] = (r["declared_regime"], float(r.get("margin") or 0.0))
    return dict(sorted(out.items()))


def panel_rows():
    d = json.load(open(PANEL, encoding="utf-8"))
    rows = d["rows"]
    if isinstance(rows, dict):
        return {str(k): v for k, v in rows.items()}
    return {str(r.get("ts") or r.get("date")): r for r in rows}


def held_book():
    """[(sid, cls, cost_side, [(date, px)], {date: position})] for every held strategy.

    F11 / CL-699 (session A5, 2026-11-16): the replay runs under
    `t0_parity.hermetic_aux`. The book comes from the live registry, which may
    hold an aux-fed family (today 9 price families, 0 aux-fed), so the gate is
    NOT declared price-only; the seam makes the position paths read an empty
    aux root, so this gate's verdict is the same in a bare worktree and in a
    close's estate copy rather than measuring the aux store it sits beside."""
    from adaptive_apex.testing import t0_parity as t0
    with t0.hermetic_aux():
        return _held_book()


def _held_book():
    from adaptive_apex.testing.forward_registry import read as read_registry
    from adaptive_apex.testing.averaged_position import (
        StationUnreproducible, forward_params, is_station, position_path)
    held = set(json.load(open(METRICS, encoding="utf-8"))["metrics"])
    view = read_registry(LIVE, path=str(M.REG))
    out, skipped = [], {}
    for s in view.live:
        sid, fam, inst = s["strategy_id"], s["family"], s["instrument"]
        if sid not in held:
            continue
        cls = M.asset_class_of(inst) or "equity"
        cost = M.SIDE_COST_BY_CLASS.get(cls, M.SIDE_COST_BY_CLASS["equity"])
        try:
            params = forward_params(s)
            series, _ = M._clean_series(M._series(inst))
        except (StationUnreproducible, OSError) as e:
            skipped[sid] = repr(e)[:120]
            continue
        if is_station(params):
            targets = position_path(fam, params, series)
        else:
            targets = {d: (1.0 if v else 0.0) for d, v in M._rule_signals(fam, params, series).items()
                       if v is not None}
        pos, cur = {}, 0.0
        for d, _px in series:
            if d in targets:
                cur = float(targets[d])
            pos[d] = cur
        out.append((sid, cls, cost, series, pos))
    return out, skipped


# ------------------------------------------------------------- mechanics ----

def label_on(labels_by_date, dates):
    """As-of label for each date (carry the last label forward; None before the first)."""
    keys = sorted(labels_by_date)
    out, j, cur = {}, 0, None
    for d in dates:
        while j < len(keys) and keys[j] <= d:
            cur = labels_by_date[keys[j]]
            j += 1
        out[d] = cur
    return out


def ewma_vol(series):
    """{date: sigma at that close} from returns up to and including it."""
    out, var, prev = {}, None, None
    for d, px in series:
        if prev is not None and prev > 0:
            r = px / prev - 1
            var = r * r if var is None else LAMBDA * var + (1 - LAMBDA) * r * r
        out[d] = math.sqrt(var) if var is not None else None
        prev = px
    return out


def run_path(series, pos, mult, cost, start, end):
    """Equity path over (start, end]: exposure on day t = pos[t-1] * mult[t-1]."""
    eq, peak, mdd, rets, exp_sum, n, prev_px, prev_exp = 1.0, 1.0, 0.0, [], 0.0, 0, None, 0.0
    prev_d = None
    for d, px in series:
        if d <= start or d > end:
            prev_px, prev_d = px, d
            prev_exp = (pos.get(d, 0.0) * mult.get(d, 1.0)) if d <= start else prev_exp
            continue
        if prev_px is None:
            prev_px, prev_d = px, d
            continue
        e = pos.get(prev_d, 0.0) * mult.get(prev_d, 1.0)
        r = e * (px / prev_px - 1) - abs(e - prev_exp) * cost
        eq *= 1 + r
        rets.append(r)
        peak = max(peak, eq)
        mdd = max(mdd, (peak - eq) / peak)
        exp_sum += mult.get(prev_d, 1.0) if pos.get(prev_d, 0.0) else 0.0
        n += 1 if pos.get(prev_d, 0.0) else 0
        prev_px, prev_d, prev_exp = px, d, e
    return {"rets": rets, "eq": eq, "mdd": mdd, "mean_mult": exp_sum / n if n else None}


def stats(rets, bars_year):
    if len(rets) < 2:
        return {"cagr": None, "maxdd": None, "sharpe": None, "calmar": None}
    eq, peak, mdd = 1.0, 1.0, 0.0
    for r in rets:
        eq *= 1 + r
        peak = max(peak, eq)
        mdd = max(mdd, (peak - eq) / peak)
    yrs = len(rets) / bars_year
    cagr = eq ** (1 / yrs) - 1 if eq > 0 else -1.0
    sd = statistics.pstdev(rets)
    sharpe = statistics.mean(rets) / sd * math.sqrt(bars_year) if sd > 0 else None
    return {"cagr": round(100 * cagr, 2), "maxdd": round(-100 * mdd, 2),
            "sharpe": round(sharpe, 3) if sharpe is not None else None,
            "calmar": round(cagr / mdd, 3) if mdd > 0 else None}


def book_rets(paths):
    """Equal-weight daily book on the union of dates (a strategy absent on a date
    contributes 0 and is not counted in that day's average)."""
    by = {}
    for p in paths:
        for d, r in p:
            by.setdefault(d, []).append(r)
    return [statistics.mean(v) for _, v in sorted(by.items())]


# --------------------------------------------------------------- schemes ----

def derived_tiers(book, lab):
    """(c1): m_s = min(1, sigma_ON / sigma_s), pooled median over the book's
    instruments of daily return vol on estimation-half bars labelled s."""
    per = {ON: [], OFF: [], DIS: []}
    for sid, cls, cost, series, pos in book:
        by = {ON: [], OFF: [], DIS: []}
        prev = None
        for d, px in series:
            if prev and d <= SPLIT and lab.get(d) and lab[d][0] in by:
                by[lab[d][0]].append(px / prev - 1)
            prev = px
        for s, xs in by.items():
            if len(xs) >= 20:
                per[s].append(statistics.pstdev(xs))
    sig = {s: statistics.median(v) for s, v in per.items() if v}
    return {s: min(1.0, sig[ON] / sig[s]) for s in sig}, sig


def fragility_series(labels):
    """{as_of_bar: p_exit} after the estimation half, from regime_exit fitted on it."""
    panel = panel_rows()
    series = [(d, s) for d, (s, _) in labels.items()]
    margins = {d: m for d, (_, m) in labels.items()}
    est = [x for x in series if x[0] <= SPLIT]
    obs = RX.observations(est, panel, margins=margins)
    from adaptive_apex.runtime.parameter_store import ParameterStore
    store = ParameterStore()
    store.register(RX.fit(obs, fit_input_span_end=SPLIT, recorded_at=SPLIT,
                          effective_from=series[len(est)][0], decided_by="mc_cl04",
                          decision_basis="estimation half"))
    mon = RX.ExitMonitor(store)
    out, basis, age = {}, {}, 0
    for i, (d, s) in enumerate(series):
        age = age + 1 if i and series[i - 1][1] == s else 0
        row = panel.get(d)
        if row is None:
            continue
        prior = panel.get(series[i - RX.HORIZON_BARS][0]) if i >= RX.HORIZON_BARS else None
        feats = RX.features_from(row, age=age, margin=margins.get(d, 0.0), prior=prior)
        when = max(d, series[len(est)][0])
        a = mon.assess(state=s, features=feats, computed_at=when)
        out[d], basis[d] = a.probability, a.basis
    est_p = [out[d] for d, _ in est if d in out and basis[d] == "MODEL"]
    q = sorted(est_p)[int(FRAG_Q * (len(est_p) - 1))] if est_p else None
    return out, basis, q


def multipliers(scheme, series, lab, extra):
    mult = {}
    if scheme == "none":
        return {d: 1.0 for d, _ in series}
    if scheme == "invvol":
        vol = ewma_vol(series)
        est = [v for d, v in vol.items() if v and d <= SPLIT]
        star = statistics.median(est) if est else None
        for d, _ in series:
            v = vol.get(d)
            mult[d] = 1.0 if (not star or not v) else min(1.0, star / v)
        return mult
    if scheme.startswith("tiers"):
        tiers = extra[scheme]
        for d, _ in series:
            st = lab.get(d)
            mult[d] = 1.0 if st is None else tiers.get(st[0], 1.0)
        return mult
    if scheme == "frag":
        p, basis, q = extra["frag"]
        keys = sorted(p)
        j, cur = 0, 1.0
        for d, _ in series:
            while j < len(keys) and keys[j] <= d:
                k = keys[j]
                cur = FRAG_CUT if (q is not None and basis[k] == "MODEL" and p[k] is not None
                                   and p[k] >= q) else 1.0
                j += 1
            mult[d] = cur
        return mult
    raise ValueError(scheme)


def shifted(labels, lag):
    keys = list(labels)
    return {keys[i]: labels[keys[i - lag]] for i in range(lag, len(keys))} if lag else labels


def rotated(labels, k):
    keys = list(labels)
    vals = [labels[x] for x in keys]
    return {keys[i]: vals[(i - k) % len(vals)] for i in range(len(keys))}


# ------------------------------------------------------------------ main ----

def evaluate(book, labels, schemes_extra, schemes):
    end = max(series[-1][0] for _, _, _, series, _ in book)
    out = {}
    for sc in schemes:
        per, paths, mm = {}, [], []
        for sid, cls, cost, series, pos in book:
            lab = label_on(labels, [d for d, _ in series])
            m = multipliers(sc, series, lab, schemes_extra)
            p = run_path(series, pos, m, cost, SPLIT, end)
            by = 365 if cls == "crypto" else 252
            dates = [d for d, _ in series if SPLIT < d <= end][-len(p["rets"]):] if p["rets"] else []
            paths.append(list(zip(dates, p["rets"])))
            per[sid] = {**stats(p["rets"], by), "mean_mult": round(p["mean_mult"], 3)
                        if p["mean_mult"] is not None else None}
            if p["mean_mult"] is not None:
                mm.append(p["mean_mult"])
        out[sc] = {"book": stats(book_rets(paths), 252), "per": per,
                   "mean_mult": round(statistics.mean(mm), 3) if mm else None}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--placebo", type=int, default=PLACEBO_N)
    args = ap.parse_args(argv)
    labels_m = regime_labels()
    labels = {d: v for d, v in labels_m.items()}
    book, skipped = held_book()
    lab_all = {d: v for d, v in labels.items()}
    c1, sig = derived_tiers(book, label_on(lab_all, sorted({d for _, _, _, s, _ in book for d, _ in s})))
    extra = {"tiers_c1": c1, "frag": fragility_series(labels)}
    for i, (o, x) in enumerate(GRID):
        extra[f"tiers_c2_{i}"] = {ON: 1.0, OFF: o, DIS: x}
    schemes = ["none", "invvol", "tiers_c1"] + [f"tiers_c2_{i}" for i in range(len(GRID))] + ["frag"]
    res = {"split": SPLIT, "labels": [min(labels), max(labels)], "n_book": len(book),
           "skipped": skipped, "derived_tiers": {k: round(v, 3) for k, v in c1.items()},
           "regime_vol": {k: round(v, 5) for k, v in sig.items()},
           "frag_q": extra["frag"][2],
           "frag_model_share": round(sum(1 for b in extra["frag"][1].values() if b == "MODEL")
                                     / max(1, len(extra["frag"][1])), 3)}
    res["main"] = evaluate(book, labels, extra, schemes)
    # exposure-matched constants
    matched = {sc: res["main"][sc]["mean_mult"] or 1.0 for sc in schemes[1:]}
    res["matched"] = {}
    for sc, k in matched.items():
        extra["tiers_const"] = {ON: k, OFF: k, DIS: k}
        e = evaluate(book, {d: (ON, 0.0) for d in labels}, extra, ["tiers_const"])["tiers_const"]
        res["matched"][sc] = {"k": k, "book": e["book"]}
    # lateness
    res["lateness"] = {}
    for L in LAGS:
        sl = shifted(labels, L)
        e = evaluate(book, sl, extra, [s for s in schemes if s.startswith("tiers")])
        res["lateness"][L] = {s: v["book"] for s, v in e.items()}
    # placebo
    rng = random.Random(PLACEBO_SEED)
    n = len(labels)
    pl = {s: [] for s in schemes if s.startswith("tiers")}
    for _ in range(args.placebo):
        k = rng.randint(PLACEBO_MIN, n - PLACEBO_MIN)
        e = evaluate(book, rotated(labels, k), extra, list(pl))
        for s in pl:
            pl[s].append(e[s]["book"]["calmar"])
    res["placebo"] = {s: {"calmars": [x for x in v if x is not None][:5],
                          "share_beaten": round(sum(1 for x in v if x is not None and
                                                    res["main"][s]["book"]["calmar"] is not None and
                                                    res["main"][s]["book"]["calmar"] > x) / max(1, len(v)), 3)}
                      for s, v in pl.items()}
    res["R24"] = R24
    print(json.dumps({k: v for k, v in res.items() if k != "R24"}, indent=1, default=str)[:20000])
    if args.record:
        from adaptive_apex.governance.gate_report import write_record
        out = write_record(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n",
                           OUT / "run_20261116.json")
        print("record:", out)


if __name__ == "__main__":
    main()
