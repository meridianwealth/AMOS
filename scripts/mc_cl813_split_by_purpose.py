"""CL-813 / R-F57-1 step 4 — the simulation of option (H), split by purpose.

Pre-registered in `research/R-CL813-isus-proxy-experiments.md` section 11
(commit 8c754548) BEFORE this script was written. Read it for the world, the
arms and every line. This script decides nothing; it reads no store.

WORLD (one per seed and index): a US factor f (daily sd 1.1%); the fund's
synchronous FAIR VALUE fv = f + an index-methodology difference (10%/yr TE);
GBPUSD log returns x (8%/yr). In GBP a USD return r becomes r - x.
  ROUTE (ISUS.LSE, GBP): lam * fvG_t + (1 - lam) * fvG_{t-1} + e_t - e_{t-1},
    with lam = 0.5 and e ~ N(0, sigma_r), sigma_r in SIGMAS.
  PROXY USD (SPY): f_t.  PROXY GBP: f_t - x_t + u_t - u_{t-1}, u ~ N(0, 0.3%)
    (the FX fix).
  TRUTH for a score: the Sharpe of fvG over the same window.
  MEMBERS: four US-close strategies m_k = b_k f + idiosyncratic noise,
    b_k in 0.3..0.6; the TRUTH for co-movement is the tail correlation of
    fv (synchronous, USD) with each member.

ARMS (the lines are the note's, section 11)
  S1  median |score - truth| and sign disagreement at 60 and 250 bars, for
      the route, proxy GBP and proxy USD, per sigma_r.
  S2  share of worlds where the route's own |ac1| > 2/sqrt(n), and the mean
      ac1 of the tracking difference route - proxy GBP, per sigma_r.
  S3  mean over members of |tail(series, m) - tail(fv, m)|, through the
      SHIPPED `tail_correlation.tail_correlations`, for the route (GBP, as
      on the stores in E4) and the proxy (USD), at sigma_r = 0.26%.

R24 checks the INSTRUMENTS, not the hypothesis: the arms may go either way.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import pathlib
import random
import statistics as st
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import tail_correlation as tc       # noqa: E402

R24 = {
    "red": [
        "WORLD-MATCHES-STORES (amendment 1): the section-11 smoothing clock "
        "must read a mean route lag-1 autocorrelation above +0.3",
        "SIGN-FLIPPED: a score series equal to minus the truth must read sign "
        "disagreement above 95% in S1's scorer",
        "NOISY-OWN: a route with sigma_r 0.64% must be flagged by S2's ac1 "
        "test in at least 90% of worlds (the method's power)",
        "ASYNC-TAIL: a member observed with lam 0.5 must read a larger S3 "
        "tail error than the same member observed synchronously",
    ],
    "green": [
        "the same scorer on a series equal to the truth: error 0, sign "
        "disagreement 0; S2's test at sigma_r 0 with no clock: flagged in at "
        "most 10% of worlds; S3 on the synchronous series: error under 0.05; the amended split clock "
        "at sigma_r 0 reads a route lag-1 autocorrelation within +/-0.05 of 0 "
        "(the stores: -0.017)",
    ],
    "same_path": ("plant and twin go through the SAME scorer, the SAME ac1 "
                  "test and the SAME shipped tail_correlations over the SAME "
                  "seeded worlds; they differ in the one component named"),
    "seeds": {"fixed": [7, 11], "fresh": "the --run-on day"},
}

N_DAYS = 2343
WORLDS = 200
SIGMAS = (0.0, 0.0014, 0.0026, 0.0064)
LAM = 0.5
F_SD = 0.011
TE_SD = 0.10 / math.sqrt(252)
FX_SD = 0.08 / math.sqrt(252)
FIX_SD = 0.003
HORIZONS = (60, 250)
WINDOWS_PER_WORLD = 20
S3_SIGMA = 0.0026
BETAS = (0.3, 0.4, 0.5, 0.6)
#: Amendment 1 (section 11.2): the share of a US day before the London close,
#: chosen a priori (16:30 London = 11:30 New York; overnight gap and opening
#: hour carry much of the variance); PHI_SENS is the reported sensitivity.
PHI = 0.5
PHI_SENS = 0.3


def sharpe(r):
    sd = st.stdev(r)
    return st.mean(r) / sd * math.sqrt(252) if sd > 0 else 0.0


def ac1(x):
    mu = st.mean(x)
    v = sum((a - mu) ** 2 for a in x)
    return sum((x[i] - mu) * (x[i - 1] - mu) for i in range(1, len(x))) / v


def _dates(n):
    out, d = [], _dt.date(2016, 1, 4)
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += _dt.timedelta(days=1)
    return out


DATES = _dates(N_DAYS)


def world(rng, sigma_r, lam=LAM, clock="split", phi=None):
    """`clock="split"` (amendment 1, section 11.2): each day is two
    independent pieces, before and after the London close, with shares phi and
    1 - phi; route_t = before_t + after_{t-1}. `clock="smooth"` is the
    section-11 world (route_t = lam*fvG_t + (1-lam)*fvG_{t-1}), kept ONLY as
    the WORLD-MATCHES-STORES plant. lam = 1.0 means synchronous either way."""
    n = N_DAYS
    phi = PHI if phi is None else phi
    if clock == "smooth" or lam == 1.0:
        f = [rng.gauss(0.0003, F_SD) for _ in range(n)]
        fv = [f[i] + rng.gauss(0.0, TE_SD) for i in range(n)]
        x = [rng.gauss(0.0, FX_SD) for _ in range(n)]
        fvg = [fv[i] - x[i] for i in range(n)]
        route = [lam * fvg[i] + (1 - lam) * (fvg[i - 1] if i else 0.0) for i in range(n)]
    else:
        def piece(share):
            k = math.sqrt(share)
            fp = [rng.gauss(0.0003 * share, F_SD * k) for _ in range(n)]
            ip = [rng.gauss(0.0, TE_SD * k) for _ in range(n)]
            xp = [rng.gauss(0.0, FX_SD * k) for _ in range(n)]
            return fp, ip, xp
        fb, ib, xb = piece(phi)
        fa, ia, xa = piece(1.0 - phi)
        f = [fb[i] + fa[i] for i in range(n)]
        fv = [f[i] + ib[i] + ia[i] for i in range(n)]
        x = [xb[i] + xa[i] for i in range(n)]
        fvg = [fv[i] - x[i] for i in range(n)]
        before = [fb[i] + ib[i] - xb[i] for i in range(n)]
        after = [fa[i] + ia[i] - xa[i] for i in range(n)]
        route = [before[i] + (after[i - 1] if i else 0.0) for i in range(n)]
    e = [rng.gauss(0.0, sigma_r) for _ in range(n + 1)] if sigma_r else [0.0] * (n + 1)
    route = [route[i] + e[i + 1] - e[i] for i in range(n)]
    u = [rng.gauss(0.0, FIX_SD) for _ in range(n + 1)]
    pgbp = [f[i] - x[i] + u[i + 1] - u[i] for i in range(n)]
    members = [[b * f[i] + rng.gauss(0.0, 0.012) for i in range(n)] for b in BETAS]
    return {"f": f, "fv": fv, "fvg": fvg, "route": route, "pgbp": pgbp,
            "pusd": f, "members": members}


def s1_world(rng, w, acc):
    for L in HORIZONS:
        for _ in range(WINDOWS_PER_WORLD):
            s = rng.randrange(1, N_DAYS - L)
            t = sharpe(w["fvg"][s:s + L])
            for k in ("route", "pgbp", "pusd"):
                v = sharpe(w[k][s:s + L])
                a = acc[L][k]
                a["err"].append(abs(v - t))
                a["flip"] += (v > 0) != (t > 0)


def tail_err(series, members, truth):
    errs = []
    for k, m in enumerate(members):
        md = dict(zip(DATES, m))
        a = tc.tail_correlations({"s": dict(zip(DATES, series)), "m": md})
        b = tc.tail_correlations({"t": dict(zip(DATES, truth)), "m": md})
        if a and b and a[0].tail_correlation is not None and b[0].tail_correlation is not None:
            errs.append(abs(a[0].tail_correlation - b[0].tail_correlation))
    return st.mean(errs) if errs else None


def instruments(seed):
    rng = random.Random(seed)
    rows = []
    w = world(rng, 0.0)
    t = [sharpe(w["fvg"][s:s + 60]) for s in range(1, 1200, 60)]
    flipped = [-v for v in t]
    rows.append({"arm": "SIGN-FLIPPED", "world": "plant",
                 "alarmed": sum((a > 0) != (b > 0) for a, b in zip(flipped, t)) / len(t) > 0.95})
    rows.append({"arm": "SIGN-FLIPPED", "world": "twin",
                 "alarmed": any(abs(a - b) > 0 or ((a > 0) != (b > 0)) for a, b in zip(t, t))})
    flags_p = flags_t = 0
    for _ in range(40):
        wp = world(rng, 0.0064, lam=1.0)
        flags_p += abs(ac1(wp["route"])) > 2 / math.sqrt(N_DAYS)
        wt = world(rng, 0.0, lam=1.0)
        flags_t += abs(ac1(wt["route"])) > 2 / math.sqrt(N_DAYS)
    rows.append({"arm": "NOISY-OWN", "world": "plant", "alarmed": flags_p / 40 >= 0.9,
                 "detail": flags_p / 40})
    rows.append({"arm": "NOISY-OWN", "world": "twin", "alarmed": flags_t / 40 > 0.1,
                 "detail": flags_t / 40})
    wa = world(rng, 0.0)
    sync = world(random.Random(seed), 0.0, lam=1.0)
    ea = tail_err(wa["route"], wa["members"], wa["fv"])
    es = tail_err(sync["fv"], sync["members"], sync["fv"])
    rows.append({"arm": "ASYNC-TAIL", "world": "plant", "alarmed": ea > es,
                 "detail": {"async": ea, "sync": es}})
    rows.append({"arm": "ASYNC-TAIL", "world": "twin", "alarmed": es >= 0.05,
                 "detail": es})
    smooth = st.mean(ac1(world(rng, 0.0, clock="smooth")["route"]) for _ in range(10))
    split = st.mean(ac1(world(rng, 0.0)["route"]) for _ in range(10))
    rows.append({"arm": "WORLD-MATCHES-STORES", "world": "plant", "alarmed": smooth > 0.3,
                 "detail": smooth})
    rows.append({"arm": "WORLD-MATCHES-STORES", "world": "twin", "alarmed": abs(split) > 0.05,
                 "detail": split})
    for r in rows:
        r["seed"] = seed
    return rows


def run(seed, phi=None):
    rng = random.Random(seed)
    out = {"S1": {}, "S2": {}}
    for sg in SIGMAS:
        acc = {L: {k: {"err": [], "flip": 0} for k in ("route", "pgbp", "pusd")}
               for L in HORIZONS}
        flags, td_ac = 0, []
        for _ in range(WORLDS):
            w = world(rng, sg, phi=phi)
            s1_world(rng, w, acc)
            flags += abs(ac1(w["route"])) > 2 / math.sqrt(N_DAYS)
            td_ac.append(ac1([a - b for a, b in zip(w["route"], w["pgbp"])]))
        out["S1"][str(sg)] = {str(L): {k: {"median_abs_err": round(st.median(a["err"]), 4),
                                           "sign_disagrees": round(a["flip"] / len(a["err"]), 4)}
                                       for k, a in v.items()} for L, v in acc.items()}
        out["S2"][str(sg)] = {"route_flagged_share": flags / WORLDS,
                              "td_ac1_mean": round(st.mean(td_ac), 4)}
    er, ep = [], []
    for _ in range(WORLDS):
        w = world(rng, S3_SIGMA, phi=phi)
        a = tail_err(w["route"], w["members"], w["fv"])
        b = tail_err(w["pusd"], w["members"], w["fv"])
        if a is not None and b is not None:
            er.append(a)
            ep.append(b)
    out["S3"] = {"sigma_r": S3_SIGMA, "worlds": len(er),
                 "route_mean_err": round(st.mean(er), 4),
                 "proxy_mean_err": round(st.mean(ep), 4),
                 "proxy_better_share": round(sum(b < a for a, b in zip(er, ep)) / len(er), 4)}
    return out


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-on", required=True, help="the fresh seed's day; threaded")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"]) + [int(args.run_on.replace("-", ""))]
    rows = [r for s in seeds for r in instruments(s)]
    plants = [r for r in rows if r["world"] == "plant"]
    twins = [r for r in rows if r["world"] == "twin"]
    ok = all(r["alarmed"] for r in plants) and not any(r["alarmed"] for r in twins)
    verdict = (f"MC CL813 SPLIT-BY-PURPOSE instruments {'GREEN' if ok else 'RED'}: "
               f"{sum(r['alarmed'] for r in plants)} of {len(plants)} plants alarmed, "
               f"{sum(r['alarmed'] for r in twins)} of {len(twins)} twins")
    rec = {"verdict": verdict, "ok": ok, "seeds": seeds, "instruments": rows}
    if ok:
        rec["arms"] = {str(s): run(s) for s in seeds}
        rec["arms_phi_sensitivity"] = {"phi": PHI_SENS,
                                       **{str(s): run(s, phi=PHI_SENS) for s in seeds}}
    text = json.dumps(rec, indent=1, default=str)
    if args.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, args.out)
    print(verdict)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
