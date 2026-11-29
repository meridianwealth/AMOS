"""MC gate for `F57 ISUS-RESEARCH-PROXY` (fault CL-164): the proxy-fidelity
record tells a faithful research proxy from an unfaithful one, on the same
path, for each way the research says a proxy fails.

Every arm builds a synthetic world (a USD research object, a GBPUSD series,
and a GBP trade route derived from them) and reads it through the SHIPPED
`proxy_fidelity.fidelity_row`, which replays the REAL `t1_paper.step_paper`.
Plant and twin differ in exactly one component.

  DIVERGENT-INDEX   the trade route is a different index (drift -4.5%/yr,
                    tracking error ~9%/yr — the measured ISUS-vs-SPY shape);
                    the record's account-currency fit must read it. Twin: the
                    route IS the proxy in GBP.
  CURRENCY-BLIND    a converter that ignores the exchange rate; in a world
                    whose route is exactly proxy/GBPUSD, the account-currency
                    shadow then disagrees with the route's. Twin: the shipped
                    converter, which must agree to the digit.
  DIVIDEND-BLIND    the route read from a price-only close of a distributing
                    fund (1.2%/yr, semi-annual — ISUS's measured shortfall);
                    the fit's drift must show it. Twin: the adjusted close.
  STALE-ROUTE       the route's cache trails by 20 days (ISUS.LSE trailed 20
                    on 2026-10-08); the row must read UNMEASURED. Twin: 2 days.
  COLLAPSED-LIVE    a LIVE store that stepped six bars in one call before
                    per-bar points existed (BH-ISUS-001's 09-01 -> 09-10,
                    measured): the record must say the research-object shadow
                    does NOT reproduce the published score, and why. Twin: a
                    live store stepped bar by bar, which it must reproduce.
                    (The first version of this arm alarmed on the SIZE of the
                    score gap and was FALSE: at a 60-bar window six collapsed
                    bars moved the score 0.02-0.05, under its own 0.05 line.
                    Re-thresholding would have tuned the check to the build;
                    the record now carries a structural reproduction check.)

Alarm thresholds are the gate's own, chosen a priori (R1): a tracking error or
drift of 0.5%/yr is a twentieth of the measured ISUS gap and ten times the
synthetic twins' float noise; a score gap of 0.05 is a thirtieth of one
standard error of a 28-bar score (1.6, measured 2026-10-09).

*Dated note, 2026-11-16 (F118 / CL-626, session A7; a section 46.3 repair
RULED by Hussain, "recommended", ledger e2a0024c):* ~~the 0.05 score line also
judged CURRENCY-BLIND~~. CURRENCY-BLIND checks an IDENTITY (the twin "must
agree to the digit"), so it now alarms on a gap above TOL_IDENTITY = 1e-9,
chosen a priori: over 10^4 times the twin's largest float noise seen
(2.86e-14) and under 10^-5 times the smallest plant gap seen (9.77e-4), over
638 seeds (`research/R-F118-station3-2026-11-16.md` section 3). Under the 0.05
line the plant was quiet on 47 of those 638 seeds (7.4%; seed 20261110 at
0.04972), so a fresh-seed run failed on unchanged code about one night in 14.
This is the COLLAPSED-LIVE precedent applied to its sibling arm. TOL_SCORE
stays 0.05 for every other use; it is now used by no arm.

`--decision` is NOT a plant arm: it is the evidence for ruling R-F57-1, read
from the real cache (ISUS.LSE adjusted, SPY.US, SPUS.US, HLAL.US, GBPUSD):
over block-bootstrapped forward windows, how far each candidate series'
running score sits from the score on the instrument held, and how often its
sign disagrees. It needs `data/cache/ISUS_LSE_ohlcv.csv` (written by
`scripts/measure_proxy_fidelity.py`).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import pathlib
import random
import statistics as st
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import proxy_fidelity as pf          # noqa: E402
from adaptive_apex.testing.t1_paper import (                    # noqa: E402
    running_score_record, step_paper)

R24 = {
    "red": [
        "DIVERGENT-INDEX: a trade route on a different index (drift -4.5%/yr, "
        "TE ~9%/yr) must read as a tracking error above 0.5%/yr",
        "CURRENCY-BLIND: a converter ignoring GBPUSD makes the account-currency "
        "shadow disagree with the route's in a world where they are equal",
        "DIVIDEND-BLIND: a price-only close of a distributing fund must read as "
        "a drift beyond 0.5%/yr",
        "STALE-ROUTE: a route trailing 20 days must read UNMEASURED",
        "COLLAPSED-LIVE: a live store that stepped six bars in one call must "
        "read as NOT reproduced by the research-object shadow",
    ],
    "green": [
        "the shipped fidelity_row on the same worlds with the faithful "
        "component (route = proxy in GBP, the shipped converter, the adjusted "
        "close, a 2-day lag, a bar-by-bar live store) - 0 alarms",
    ],
    "same_path": (
        "plant and twin are read through the SAME proxy_fidelity.fidelity_row "
        "replaying the SAME t1_paper.step_paper over the SAME seeded world; "
        "they differ only in the one swapped component the arm names"),
    "seeds": {"fixed": [7, 11], "fresh": "the --run-on day"},
}

ARMS = ("DIVERGENT-INDEX", "CURRENCY-BLIND", "DIVIDEND-BLIND", "STALE-ROUTE",
        "COLLAPSED-LIVE")
TOL_FIT = 0.005
TOL_SCORE = 0.05
TOL_IDENTITY = 1e-9        # CURRENCY-BLIND's structural line (CL-626, see the docstring)
N_DAYS = 1500
ADMIT_AT = 1440            # 60 forward bars after admission
ROUTE = {"symbol": "ROUTE.LSE", "field": "adjusted_close", "currency": "GBX",
         "account_currency": "GBP", "research_symbol": "PROXY.US",
         "research_field": "adjusted_close", "research_currency": "USD"}


def _bdays(n):
    d, out = dt.date(2019, 1, 1), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _world(seed):
    rng = random.Random(seed)
    ds = _bdays(N_DAYS)
    px, fx, comp = 100.0, 1.30, 0.0
    proxy, gbpusd, route_div = [], [], []
    for d in ds:
        px *= math.exp(rng.gauss(0.0004, 0.011))
        fx *= math.exp(rng.gauss(0.0, 0.006))
        # a different index: daily drift -4.5%/yr and idiosyncratic noise
        # giving ~9%/yr tracking error (0.0057 * sqrt(252) = 0.090)
        comp += rng.gauss(-0.045 / 252, 0.0057)
        proxy.append((d, px))
        gbpusd.append((d, fx))
        route_div.append((d, px / fx * 100 * math.exp(comp)))
    route_same = [(d, p / f * 100) for (d, p), (_, f) in zip(proxy, gbpusd)]
    return ds, proxy, gbpusd, route_same, route_div


def _row(proxy, own, fx, admitted):
    return pf.fidelity_row(
        strategy_id="S-PLANT", family="buy_and_hold", instrument="INST",
        params={}, cost_side=0.000551, admitted_on=admitted, route=ROUTE,
        research=proxy, own=own, fx=fx, live_score=None,
        as_of=proxy[-1][0], fit_since=proxy[0][0])


def _price_only(series, *, yield_pa=0.012):
    """The close of a distributing fund: each semi-annual distribution
    (May, November) is paid out and drops the price by half the yield."""
    out, factor, paid = [], 1.0, set()
    for d, v in series:
        y, m = d[:4], int(d[5:7])
        if m in (5, 11) and (y, m) not in paid:
            paid.add((y, m))
            factor *= (1 - yield_pa / 2)
        out.append((d, v * factor))
    return out


def run(seed):
    ds, proxy, fx, route_same, route_div = _world(seed)
    admitted = ds[ADMIT_AT]
    rows = []

    def add(arm, world, alarmed, detail):
        rows.append({"seed": seed, "arm": arm, "world": world,
                     "alarmed": bool(alarmed), "detail": detail})

    # DIVERGENT-INDEX
    for world, own in (("plant", route_div), ("twin", route_same)):
        r = _row(proxy, own, fx, admitted)
        te = r["fit_research_object_account_ccy"]["tracking_error"]
        add("DIVERGENT-INDEX", world, te > TOL_FIT, {"te": round(te, 5)})

    # CURRENCY-BLIND: the twin is the shipped converter; the plant patches it
    real = pf.to_account_currency
    for world in ("plant", "twin"):
        if world == "plant":
            pf.to_account_currency = lambda s, **k: list(s)
        try:
            r = _row(proxy, route_same, fx, admitted)
        finally:
            pf.to_account_currency = real
        sh = r["shadows"]
        gap = abs(sh["research_object_account_ccy"]["score"]
                  - sh["trade_route"]["score"])
        add("CURRENCY-BLIND", world, gap > TOL_IDENTITY, {"gap": gap})

    # DIVIDEND-BLIND
    for world, own in (("plant", _price_only(route_same)),
                       ("twin", route_same)):
        r = _row(proxy, own, fx, admitted)
        drift = r["fit_research_object_account_ccy"]["drift"]
        add("DIVIDEND-BLIND", world, abs(drift) > TOL_FIT,
            {"drift": round(drift, 5)})

    # STALE-ROUTE: a route whose newest bar trails by 20 vs 2 calendar days
    last = dt.date.fromisoformat(proxy[-1][0])
    for world, lag in (("plant", 20), ("twin", 2)):
        cut = (last - dt.timedelta(days=lag)).isoformat()
        r = _row(proxy, [x for x in route_same if x[0] <= cut], fx, admitted)
        add("STALE-ROUTE", world, r["status"] == "UNMEASURED",
            {"status": r["status"]})

    # COLLAPSED-LIVE: the live store, collapsed (plant) or bar by bar (twin)
    import tempfile
    kw = dict(strategy_id="S-PLANT", family="buy_and_hold", instrument="INST",
              params={}, cost_side=0.000551, start_after=admitted)
    for world in ("plant", "twin"):
        with tempfile.TemporaryDirectory() as tmp:
            state = pathlib.Path(tmp) / "s.jsonl"
            tele = pathlib.Path(tmp) / "t.jsonl"
            if world == "plant":
                # stepped once, then six bars in ONE call, then on — and the
                # six-bar step's per-bar record dropped, as the store held
                # before 2026-10-06
                for upto in (ADMIT_AT + 2, ADMIT_AT + 9, N_DAYS):
                    step_paper(state, tele, series=proxy[:upto], **kw)
                rows_live = [json.loads(l) for l in state.read_text(
                    encoding="utf-8").splitlines() if l.strip()]
                rows_live = [{k: v for k, v in r.items() if k != "bar_equity"}
                             if i == 1 else r for i, r in enumerate(rows_live)]
            else:
                for upto in range(ADMIT_AT + 1, N_DAYS + 1):
                    step_paper(state, tele, series=proxy[:upto], **kw)
                rows_live = [json.loads(l) for l in state.read_text(
                    encoding="utf-8").splitlines() if l.strip()]
        live = running_score_record(rows_live, "S-PLANT")
        r = pf.fidelity_row(
            strategy_id="S-PLANT", family="buy_and_hold", instrument="INST",
            params={}, cost_side=0.000551, admitted_on=admitted, route=ROUTE,
            research=proxy, own=route_same, fx=fx, live_score=live["score"],
            as_of=proxy[-1][0], fit_since=proxy[0][0], live_record=live)
        chk = r["live_vs_research_shadow"]
        add("COLLAPSED-LIVE", world, not chk["reproduced"],
            {"live_n": chk["live_n_points"], "shadow_n": chk["shadow_n_points"]})
    return rows


# ------------------------------------------------------------ decision mode

def _load(path, col="value"):
    with open(path, encoding="utf-8") as fh:
        return {r["date"]: float(r[col]) for r in csv.DictReader(fh)
                if r.get(col) not in (None, "", "None")}


def decision(since="2016-01-01", windows=(20, 60, 120, 250), draws=2000,
             seed=7, block=10):
    """Score error of each candidate series against the held instrument."""
    cache = REPO / "data" / "cache"
    own = _load(cache / "ISUS_LSE_ohlcv.csv", "adjusted_close")
    own_close = _load(cache / "ISUS_LSE_ohlcv.csv", "close")
    fx = sorted(_load(cache / "GBPUSD_FOREX_daily.csv").items())
    cands = {"SPY.US USD": _load(cache / "SPY_US_daily.csv")}
    spus = _load(cache / "SPUS_US_daily.csv")
    hlal = _load(cache / "HLAL_US_daily.csv")
    dates = sorted(d for d in own if d >= since and d in cands["SPY.US USD"])
    if since >= "2020":
        dates = [d for d in dates if d in spus and d in hlal]
    fxv = dict(pf.to_account_currency(
        [(d, 1.0) for d in dates], currency="USD", account_currency="GBP",
        fx=fx, fx_pair="GBPUSD"))
    dates = [d for d in dates if d in fxv]
    cols = {"own": [own[d] for d in dates],
            "own close-only": [own_close[d] for d in dates],
            "SPY.US USD": [cands["SPY.US USD"][d] for d in dates],
            "SPY.US GBP": [cands["SPY.US USD"][d] * fxv[d] for d in dates]}
    if since >= "2020":
        cols["SPUS.US GBP"] = [spus[d] * fxv[d] for d in dates]
        cols["HLAL.US GBP"] = [hlal[d] * fxv[d] for d in dates]
    R = {k: [v[i] / v[i - 1] - 1 for i in range(1, len(v))]
         for k, v in cols.items()}
    n = len(R["own"])

    def score(r):
        sd = st.stdev(r)
        return 0.5 * st.mean(r) / sd * math.sqrt(252) if sd > 0 else 0.0
    rng = random.Random(seed)
    out = {"since": since, "n_days": n, "draws": draws, "block": block,
           "windows": {}}
    for L in windows:
        err = {k: [] for k in R if k != "own"}
        flips = {k: 0 for k in err}
        for _ in range(draws):
            idx = []
            while len(idx) < L:
                s = rng.randrange(0, n - block)
                idx.extend(range(s, s + block))
            idx = idx[:L]
            so = score([R["own"][i] for i in idx])
            for k in err:
                sp = score([R[k][i] for i in idx])
                err[k].append(abs(sp - so))
                flips[k] += (sp > 0) != (so > 0)
        out["windows"][L] = {
            k: {"median_abs_err": round(st.median(v), 3),
                "p90_abs_err": round(sorted(v)[int(0.9 * draws)], 3),
                "sign_disagrees": round(flips[k] / draws, 4)}
            for k, v in err.items()}
    return out


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--run-on", default=None,
                    help="the fresh seed's day; threaded, never read from a "
                         "clock inside a decision path")
    ap.add_argument("--decision", action="store_true",
                    help="print the R-F57-1 evidence from the real cache")
    args = ap.parse_args(argv)
    if args.decision:
        res = [decision("2016-01-01"), decision("2020-01-01")]
        print(json.dumps(res, indent=1))
        return 0
    seeds = list(R24["seeds"]["fixed"])
    if args.run_on:
        seeds.append(int(args.run_on.replace("-", "")))
    rows = []
    for seed in seeds:
        rows.extend(run(seed))
    plants = [r for r in rows if r["world"] == "plant"]
    twins = [r for r in rows if r["world"] == "twin"]
    red = [r for r in plants if r["alarmed"]]
    noisy = [r for r in twins if r["alarmed"]]
    ok = len(red) == len(plants) and not noisy and len(plants) > 0
    verdict = (f"MC F57 PROXY-FIDELITY {'GREEN' if ok else 'RED'}: "
               f"{len(red)} of {len(plants)} plants alarmed "
               f"({len(ARMS)} arms x {len(seeds)} seeds), {len(noisy)} of "
               f"{len(twins)} healthy twins alarmed")
    if args.json:
        print(json.dumps({"verdict": verdict, "ok": ok, "seeds": seeds,
                          "rows": rows}, indent=1))
    else:
        for r in rows:
            want = "ALARM" if r["world"] == "plant" else "quiet"
            got = "ALARM" if r["alarmed"] else "quiet"
            print(f"  seed {r['seed']:>9} {r['arm']:<16} {r['world']:<6} "
                  f"{got:<6}{'' if got == want else '  <-- WRONG'}  "
                  f"{r['detail']}")
        print(verdict)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
