"""CL-813 (F57-ISUS-RESEARCH-PROXY #2) — R-F57's pre-registered experiments,
run on our stores, plus the held book's ISUS co-movement series.

Pre-registered in `research/R-CL813-isus-proxy-experiments.md` section 6
(commit 1db7a723) BEFORE this script was written. Read that section for
what each experiment breaks and where its materiality line is drawn. This
script decides nothing: it reads caches and the held book READ-ONLY and
prints, or writes with `--out`, one JSON record.

EXPERIMENTS (the note's names)
  E1'  weekly tracking-difference attribution, 2020+: ISUS(GBP) - SPY(GBP)
       = (ISUS - SPUS_GBP) + (SPUS_GBP - SPY_GBP); each leg's share of the
       variance (cov(leg, TD) / var(TD)); weekly TE of each candidate to the
       route; calendar-year 2020 and 2024 returns.
  E2'  transient noise of the route against SPY(GBP): Var(TD_k) = a + b*k
       over k = 1..10 days by OLS; noise sd = sqrt(max(a, 0) / 2); then the
       median score error that this noise alone induces on the route's own
       score in the block bootstrap.
  E3   sign disagreement and median absolute score error against the route,
       at daily, weekly (5-day) and monthly (21-day) sampling, for windows
       of 60, 120 and 250 trading days. Two forms are reported: (i) the
       pre-registered block bootstrap, aggregating the stitched path into
       5- and 21-day groups; (ii) contiguous calendar windows sampled on
       real ISO weeks and calendar months, because a stitched path has no
       calendar. Form (ii) is a STATED ADDITION, not a replacement.
  E4   per held-book member: daily Pearson, the SHIPPED lower-tail
       correlation (`tail_correlation.tail_correlations`) and weekly Pearson
       of the member's replayed returns against each candidate ISUS
       buy-and-hold series.

R24 — the planted run checks that each estimator SEES the effect it is
meant to measure, on synthetic worlds with known truth, before the real
stores are read. A plant that does not alarm makes the run RED, and no
store result is printed as evidence.
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import math
import pathlib
import random
import statistics as st
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import proxy_fidelity as pf          # noqa: E402
from adaptive_apex.research import tail_correlation as tc       # noqa: E402

R24 = {
    "red": [
        "NOISY-ROUTE: a route carrying iid log-price noise of sd 0.8% on top "
        "of a common factor must read an E2' noise sd of at least 0.4%",
        "ASYNC-ROUTE: a route observed one day LATE against a member (50% of "
        "the factor carried into the next bar) must read a daily Pearson "
        "at least 0.15 below its weekly Pearson (the Epps signature, E4)",
        "OFF-INDEX-ROUTE: a route whose drift differs by 5%/yr with 9% TE "
        "must read a weekly TE above 6%/yr (E1')",
    ],
    "green": [
        "the same estimators on the same worlds with the effect removed but "
        "a 9%/yr idiosyncratic tracking error kept (no transient noise; "
        "synchronous; a 1%/yr TE for the same-index twin): noise sd under "
        "0.4% (NOISE_LINE), daily vs weekly Pearson gap under 0.08, weekly TE under 2%/yr",
    ],
    "same_path": ("plant and twin go through the SAME estimator functions "
                  "below over the SAME seeded world; they differ only in the "
                  "one component the arm names"),
    "seeds": {"fixed": [7, 11], "fresh": "the --run-on day"},
}

#: E2's alarm line, one line for plant and twin. R1: the a-priori twin line
#: was 0.1%, and it was FALSE. On seed 11 a twin with NO transient noise read
#: 0.21%: the OLS intercept carries the sampling error of a 9%/yr random-walk
#: tracking difference. Measured before any store was read, over 40 seeds
#: (100..139, 1,500 days, TE 9%): the twin reads at most 0.27% (21 of 40 read
#: 0), and a 0.8% plant reads at least 0.74%. 0.4% separates the two with
#: margin both ways. The same floor bounds E2' on the stores: a reading under
#: about 0.3% cannot be told from zero.
NOISE_LINE = 0.004

WINDOWS = (60, 120, 250)
E2_WINDOWS = (20, 60, 120, 250)
DRAWS = 2000
BLOCK = 10
SINCE = "2016-01-01"
SINCE_ISLAMIC = "2020-01-01"


# ------------------------------------------------------------- estimators

def pearson(a, b):
    if len(a) < 3:
        return None
    ma, mb = st.mean(a), st.mean(b)
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    if sa == 0 or sb == 0:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def sharpe(r, per_year):
    if len(r) < 2:
        return None
    sd = st.stdev(r)
    return st.mean(r) / sd * math.sqrt(per_year) if sd > 0 else None


def noise_sd(td_levels, kmax=10):
    """E2': OLS of Var(TD_{t+k} - TD_t) on k = 1..kmax; sd = sqrt(a/2)."""
    ks, vs = [], []
    for k in range(1, kmax + 1):
        d = [td_levels[i + k] - td_levels[i] for i in range(len(td_levels) - k)]
        ks.append(k)
        vs.append(st.pvariance(d))
    mk, mv = st.mean(ks), st.mean(vs)
    b = sum((k - mk) * (v - mv) for k, v in zip(ks, vs)) / sum((k - mk) ** 2 for k in ks)
    a = mv - b * mk
    return math.sqrt(max(a, 0.0) / 2.0), a, b


def group_sum(r, g):
    return [sum(r[i:i + g]) for i in range(0, len(r) - g + 1, g)]


def by_period(dates, logret, key):
    out, cur, acc = [], None, 0.0
    for d, x in zip(dates, logret):
        k = key(d)
        if cur is not None and k != cur:
            out.append(acc)
            acc = 0.0
        cur = k
        acc += x
    if cur is not None:
        out.append(acc)
    return out


def iso_week(d):
    y, w, _ = _dt.date.fromisoformat(d).isocalendar()
    return (y, w)


def month(d):
    return d[:7]


# ------------------------------------------------------------- planted run

def _world(seed, *, noise=0.0, lag=False, drift=0.0, te=0.0, n=1500):
    rng = random.Random(seed)
    f = [rng.gauss(0.0003, 0.01) for _ in range(n)]
    idio = [rng.gauss(drift / 252, te / math.sqrt(252)) for _ in range(n)]
    proxy = list(f)
    if lag:
        route = [0.5 * f[i] + 0.5 * (f[i - 1] if i else 0.0) + idio[i]
                 for i in range(n)]
    else:
        route = [f[i] + idio[i] for i in range(n)]
    eps = [rng.gauss(0, noise) for _ in range(n + 1)]
    route = [route[i] + eps[i + 1] - eps[i] for i in range(n)]
    start = _dt.date(2018, 1, 1)
    dates, d = [], start
    while len(dates) < n:
        if d.weekday() < 5:
            dates.append(d.isoformat())
        d += _dt.timedelta(days=1)
    return dates, proxy, route


def planted(seed):
    rows = []

    def add(arm, world, alarmed, detail):
        rows.append({"seed": seed, "arm": arm, "world": world,
                     "alarmed": bool(alarmed), "detail": detail})

    for world, nz in (("plant", 0.008), ("twin", 0.0)):
        _, p, r = _world(seed, noise=nz, te=0.09)
        lev, acc = [], 0.0
        for x, y in zip(r, p):
            acc += x - y
            lev.append(acc)
        sd, _, _ = noise_sd(lev)
        add("NOISY-ROUTE", world, sd >= NOISE_LINE if world == "plant" else sd >= NOISE_LINE,
            {"noise_sd": round(sd, 5)})
    for world, lag in (("plant", True), ("twin", False)):
        dates, p, r = _world(seed, lag=lag, te=0.09)
        dp = pearson(p, r)
        wp = pearson(by_period(dates, p, iso_week), by_period(dates, r, iso_week))
        gap = wp - dp
        add("ASYNC-ROUTE", world, gap >= 0.15 if world == "plant" else gap >= 0.08,
            {"daily": round(dp, 3), "weekly": round(wp, 3)})
    for world, (dr, te) in (("plant", (-0.05, 0.09)), ("twin", (0.0, 0.01))):
        dates, p, r = _world(seed, drift=dr, te=te)
        wd = [a - b for a, b in zip(by_period(dates, r, iso_week),
                                    by_period(dates, p, iso_week))]
        wte = st.stdev(wd) * math.sqrt(52)
        add("OFF-INDEX-ROUTE", world, wte > 0.06 if world == "plant" else wte >= 0.02,
            {"weekly_te": round(wte, 4)})
    return rows


# ------------------------------------------------------------- the stores

def _load(path, col="value"):
    with open(path, encoding="utf-8") as fh:
        return {r["date"]: float(r[col]) for r in csv.DictReader(fh)
                if r.get(col) not in (None, "", "None")}


def load_cols(cache, since):
    own = _load(cache / "ISUS_LSE_ohlcv.csv", "adjusted_close")
    spy = _load(cache / "SPY_US_daily.csv")
    spus = _load(cache / "SPUS_US_daily.csv")
    hlal = _load(cache / "HLAL_US_daily.csv")
    fx = sorted(_load(cache / "GBPUSD_FOREX_daily.csv").items())
    dates = sorted(d for d in own if d >= since and d in spy)
    if since >= "2020":
        dates = [d for d in dates if d in spus and d in hlal]
    fxv = dict(pf.to_account_currency([(d, 1.0) for d in dates], currency="USD",
                                      account_currency="GBP", fx=fx, fx_pair="GBPUSD"))
    dates = [d for d in dates if d in fxv]
    cols = {"route": [own[d] for d in dates],
            "SPY USD": [spy[d] for d in dates],
            "SPY GBP": [spy[d] * fxv[d] for d in dates]}
    if since >= "2020":
        cols["SPUS GBP"] = [spus[d] * fxv[d] for d in dates]
        cols["HLAL GBP"] = [hlal[d] * fxv[d] for d in dates]
    return dates, cols


def logret(v):
    return [math.log(v[i] / v[i - 1]) for i in range(1, len(v))]


def e1(cache):
    dates, cols = load_cols(cache, SINCE_ISLAMIC)
    L = {k: logret(v) for k, v in cols.items()}
    d1 = dates[1:]
    W = {k: by_period(d1, v, iso_week) for k, v in L.items()}
    td = [a - b for a, b in zip(W["route"], W["SPY GBP"])]
    meth = [a - b for a, b in zip(W["route"], W["SPUS GBP"])]
    screen = [a - b for a, b in zip(W["SPUS GBP"], W["SPY GBP"])]
    vt = st.pvariance(td)
    cov = lambda x, y: st.mean([(a - st.mean(x)) * (b - st.mean(y)) for a, b in zip(x, y)])  # noqa: E731
    te = {k: round(st.stdev([a - b for a, b in zip(W["route"], W[k])]) * math.sqrt(52), 4)
          for k in W if k != "route"}
    cal = {}
    for yr in ("2020", "2024", "2025"):
        idx = [i for i, d in enumerate(dates) if d.startswith(yr)]
        if not idx:
            continue
        a = idx[0] - 1 if idx[0] > 0 else idx[0]
        z = idx[-1]
        cal[yr] = {k: round(v[z] / v[a] - 1, 4) for k, v in cols.items()}
    return {"since": SINCE_ISLAMIC, "weeks": len(td),
            "share_methodology_isus_minus_spus": round(cov(meth, td) / vt, 3),
            "share_screen_spus_minus_spy": round(cov(screen, td) / vt, 3),
            "weekly_te_to_route": te, "calendar_year_gbp": cal}


def _boot_idx(rng, n, L):
    idx = []
    while len(idx) < L:
        s = rng.randrange(0, n - BLOCK)
        idx.extend(range(s, s + BLOCK))
    return idx[:L]


def e2(cache, seed):
    dates, cols = load_cols(cache, SINCE)
    lr, ls = [math.log(x) for x in cols["route"]], [math.log(x) for x in cols["SPY GBP"]]
    td = [a - b for a, b in zip(lr, ls)]
    sd, a, b = noise_sd(td)
    R = logret(cols["route"])
    n = len(R)
    rng = random.Random(seed)
    out = {"since": SINCE, "n_days": n, "noise_sd": round(sd, 5),
           "intercept_a": a, "slope_b": b, "windows": {}}
    for L in E2_WINDOWS:
        errs = []
        for _ in range(DRAWS):
            idx = _boot_idx(rng, n, L)
            r = [R[i] for i in idx]
            e = [rng.gauss(0, sd) for _ in range(L + 1)]
            rn = [r[i] + e[i + 1] - e[i] for i in range(L)]
            s0, s1 = sharpe(r, 252), sharpe(rn, 252)
            if s0 is not None and s1 is not None:
                errs.append(abs(s1 - s0))
        out["windows"][L] = {"median_abs_err": round(st.median(errs), 3),
                             "p90_abs_err": round(sorted(errs)[int(0.9 * len(errs))], 3)}
    return out


def _cmp(sc_route, sc_cand, acc):
    if sc_route is None or sc_cand is None:
        acc["undefined"] += 1
        return
    acc["err"].append(abs(sc_cand - sc_route))
    acc["flips"] += (sc_cand > 0) != (sc_route > 0)


def _summ(acc):
    k = len(acc["err"])
    return {"median_abs_err": round(st.median(acc["err"]), 3) if k else None,
            "sign_disagrees": round(acc["flips"] / k, 4) if k else None,
            "n": k, "undefined": acc["undefined"]}


def e3(cache, since, seed):
    dates, cols = load_cols(cache, since)
    LR = {k: logret(v) for k, v in cols.items()}
    d1 = dates[1:]
    n = len(LR["route"])
    cands = [k for k in LR if k != "route"]
    samp = {"daily": (1, 252), "weekly": (5, 52), "monthly": (21, 12)}
    rng = random.Random(seed)
    boot, cont = {}, {}
    for L in WINDOWS:
        acc = {s: {c: {"err": [], "flips": 0, "undefined": 0} for c in cands} for s in samp}
        for _ in range(DRAWS):
            idx = _boot_idx(rng, n, L)
            for s, (g, py) in samp.items():
                rt = group_sum([LR["route"][i] for i in idx], g)
                sr = sharpe(rt, py)
                for c in cands:
                    _cmp(sr, sharpe(group_sum([LR[c][i] for i in idx], g), py), acc[s][c])
        boot[L] = {s: {c: _summ(a) for c, a in v.items()} for s, v in acc.items()}
        acc2 = {s: {c: {"err": [], "flips": 0, "undefined": 0} for c in cands} for s in samp}
        keys = {"daily": None, "weekly": iso_week, "monthly": month}
        for _ in range(DRAWS):
            s0 = rng.randrange(0, n - L)
            dd = d1[s0:s0 + L]
            for s, kf in keys.items():
                py = samp[s][1]
                f = (lambda v: v) if kf is None else (lambda v, kf=kf: by_period(dd, v, kf))
                sr = sharpe(f(LR["route"][s0:s0 + L]), py)
                for c in cands:
                    _cmp(sr, sharpe(f(LR[c][s0:s0 + L]), py), acc2[s][c])
        cont[L] = {s: {c: _summ(a) for c, a in v.items()} for s, v in acc2.items()}
    return {"since": since, "n_days": n, "draws": DRAWS, "block": BLOCK,
            "block_bootstrap": boot, "contiguous_calendar": cont}


def e4(live):
    from adaptive_apex.research import held_book as H
    book, rep = H.load_held_book(str(live))
    dates, cols = load_cols(live / "data" / "cache", SINCE)
    cand = {}
    for k in ("SPY USD", "SPY GBP", "route"):
        v = cols[k]
        cand[k] = {dates[i]: v[i] / v[i - 1] - 1 for i in range(1, len(v))}
    out = {"members": [m[0] for m in book],
           "isus_excluded_because": rep["excluded"].get("BH-ISUS-001"),
           "per_member": {}}
    for sid, rets, w in book:
        row = {"weight": w}
        for k, s in cand.items():
            common = sorted(d for d in rets if d in s and d >= SINCE)
            a = [rets[d] for d in common]
            b = [s[d] for d in common]
            la = [math.log1p(x) for x in a]
            lb = [math.log1p(x) for x in b]
            tl = tc.tail_correlations({sid: {d: rets[d] for d in common},
                                       k: {d: s[d] for d in common}})
            t = tl[0] if tl else None
            row[k] = {"n_days": len(common),
                      "daily_pearson": None if pearson(a, b) is None else round(pearson(a, b), 3),
                      "weekly_pearson": (lambda p: None if p is None else round(p, 3))(
                          pearson(by_period(common, la, iso_week), by_period(common, lb, iso_week))),
                      "tail_corr": None if t is None or t.tail_correlation is None else round(t.tail_correlation, 3),
                      "tail_reported": None if t is None else t.correlation,
                      "tail_unmeasured": None if t is None else t.unmeasured}
        tr, tp = row["route"]["tail_corr"], row["SPY USD"]["tail_corr"]
        row["tail_gap_route_minus_spy_usd"] = None if tr is None or tp is None else round(tr - tp, 3)
        out["per_member"][sid] = row
    return out


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-on", required=True,
                    help="the fresh seed's day (YYYY-MM-DD); threaded, never a clock")
    ap.add_argument("--live", required=True,
                    help="the estate's live root, read-only (caches, held book)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"]) + [int(args.run_on.replace("-", ""))]
    rows = [r for s in seeds for r in planted(s)]
    plants = [r for r in rows if r["world"] == "plant"]
    twins = [r for r in rows if r["world"] == "twin"]
    ok = all(r["alarmed"] for r in plants) and not any(r["alarmed"] for r in twins)
    verdict = (f"MC CL813 ISUS-PROXY-EXPERIMENTS planted {'GREEN' if ok else 'RED'}: "
               f"{sum(r['alarmed'] for r in plants)} of {len(plants)} plants alarmed, "
               f"{sum(r['alarmed'] for r in twins)} of {len(twins)} twins")
    rec = {"verdict": verdict, "ok": ok, "seeds": seeds, "run_on": args.run_on,
           "planted": rows}
    if ok:
        live = pathlib.Path(args.live)
        cache = live / "data" / "cache"
        rec["E1p"] = e1(cache)
        rec["E2p"] = {str(s): e2(cache, s) for s in seeds}
        rec["E3"] = {str(s): [e3(cache, SINCE, s), e3(cache, SINCE_ISLAMIC, s)] for s in seeds}
        rec["E4"] = e4(live)
    text = json.dumps(rec, indent=1, default=str)
    if args.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, args.out)
    print(verdict)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
