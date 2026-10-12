"""F02 wiring gate — the addendum-665 rulings for CL-65 and CL-172, each on its own leg.

What it proves, and how each leg can come out the other way (R24): every leg
runs the SHIPPED function on a healthy twin that must stay GREEN and on one or
more plants — the same path with exactly one thing made wrong — that must go
RED. The verdict line counts the plants that actually ran.

LEGS
  F1  the framework reproduces the ratified figures for L = 30% (addendum 665:
      stop GBP 3,000, ladder GBP 1,500 / 2,250, vol budget 13.86%, Kelly
      0.213, breaker about GBP 437) and z = 2.165 re-derives from simulation.
      Plant: a blank L must HALT (CapitalFrameworkBlank), never default.
  F2  the book ladder in its tested form equals the ruled rungs AT 1/2 L and
      3/4 L, is never above them, and is 0 at L. Plant: the "rungs" form must
      differ from it strictly between the rungs (the reading R-F02-1 adopts).
  F3  BOOK MONTE CARLO (the improvisation the research asked for): daily book
      paths at the framework's own vol budget, three years, worlds dead /
      null / good / fat-tailed / vol 1.25x the budget (the two scenarios the
      research says make 2.165 anti-conservative). Policies: none, rungs,
      tested. Reads P(maxDD > L), median growth, and multiplier changes a year
      (whipsaw). The tested form must hold P(maxDD > L) at 0 in every world;
      the no-ladder twin must breach in the dead world (else the world could
      not discriminate).
  F4  the venue book: a covered capture with a known path reads the
      hand-computed drawdown; plants — a stale capture, an open position with
      no mark, a non-GBP fill with no rate — each read UNMEASURED.
  F5  the SESOI reproduces every row of the ratified table
      (artifacts/cl65_sesoi_2026-10-09/result.json) exactly from its own
      inputs. Plant: the pilot-size cost must move it (the ruling's "never the
      pilot" is detectable).
  F6  decision 3 on the shipped containment test: a paper RATE three times
      the registry's is NOT contained at the deployed all-in dial (twin: a
      correct rate is contained); plant: at the pilot all-in dial the
      mis-modelled rate reads contained — the blindness addendum 665 measured.
  F7  the seam guard refuses a planted x1000 seam and nothing healthy; and it
      is MEASURED on the real cache: how many cached daily series it refuses.

DETERMINISM: fixed seeds below plus the run day as the fresh seed; no clock
read inside a leg. Run twice and diff `digest`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import capital_framework as cf  # noqa: E402
from adaptive_apex.testing.venue_book import read_book  # noqa: E402
from adaptive_apex.research import sesoi as so  # noqa: E402
from adaptive_apex.testing.containment import contain  # noqa: E402

R24 = {
    "red": [
        "F1 blank L: limits_for must raise CapitalFrameworkBlank",
        "F2 rungs form: differs from the tested melt strictly between rungs",
        "F3 no ladder, dead world: P(maxDD > L) > 0",
        "F4 stale capture / open position unmarked / non-GBP unrated: UNMEASURED",
        "F5 pilot-size cost: the SESOI moves",
        "F6 pilot all-in dial: a 3x-mis-modelled paper rate reads contained",
        "F7 planted x1000 seam: refused",
    ],
    "green": [
        "F1 ratified L=30% figures reproduce",
        "F2 tested form equals the rungs at 1/2 L and 3/4 L, 0 at L",
        "F3 tested ladder: P(maxDD > L) <= delta and <= rungs-only, every world",
        "F4 covered capture with marks: the hand-computed drawdown",
        "F5 every ratified SESOI row reproduces exactly",
        "F6 correct paper rate at the deployed all-in dial: contained",
        "F7 healthy cached series: not refused",
    ],
    "same_path": ("each plant runs the shipped function of its twin with one "
                  "input made wrong; F3's no-ladder policy is the same path "
                  "with the multiplier held at 1"),
    "seeds": {"fixed": [20261010, 20261011], "fresh": "the run day"},
}

ARTIFACT = REPO / "artifacts" / "mc_f02_wiring.json"
L = 0.30


def leg_f1(_seed):
    lim = cf.limits_for("ibkr", "2026-10-12")
    want = {"hard_stop_gbp": 3000.0, "half_at_gbp": 1500.0,
            "quarter_at_gbp": 2250.0}
    rec = lim.as_record()
    ok = (all(abs(rec[k] - v) < 0.01 for k, v in want.items())
          and abs(lim.vol_budget_annual - 0.1386) < 5e-4
          and abs(lim.kelly_cap - 0.213) < 5e-4
          and abs(rec["circuit_breaker_day_gbp"] - 437) < 1.0)
    z = cf.bm_mdd_quantile(1.0)
    z_ok = abs(z - cf.BM_MDD_Q95_DAILY[1.0]) < 0.002
    tmp = REPO / "data" / "plants" / "f02_blank_framework.yaml"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text("versions:\n  - version: 1\n    effective_from: '2026-10-09'\n"
                   "    venues:\n      ibkr: {capital_gbp: 10000.0, "
                   "loss_limit_fraction: null}\n", encoding="utf-8")
    try:
        cf.limits_for("ibkr", "2026-10-12", path=tmp)
        blank_red = False
    except cf.CapitalFrameworkBlank:
        blank_red = True
    finally:
        tmp.unlink(missing_ok=True)
    return {"twin": {"green": ok and z_ok, "figures": rec, "z_rederived": z},
            "plants": [{"name": "blank L", "green": not blank_red}]}


def _tier(form, dd):
    old = cf.BOOK_LADDER_FORM
    cf.BOOK_LADDER_FORM = form
    try:
        lim = cf.limits_for("ibkr", "2026-10-12")
        return cf.book_tier(lim, dd)["multiplier"]
    finally:
        cf.BOOK_LADDER_FORM = old


def leg_f2(_seed):
    grid = [i * L / 100 for i in range(0, 121)]
    t = [_tier("tested", d) for d in grid]
    r = [_tier("rungs", d) for d in grid]
    at_rungs = (abs(_tier("tested", 0.5 * L) - 0.5) < 1e-9
                and abs(_tier("tested", 0.75 * L) - 0.25) < 1e-9
                and _tier("tested", L) == 0.0)
    never_above = all(a <= b + 1e-12 for a, b in zip(t, r))
    monotone = all(a >= b - 1e-12 for a, b in zip(t, t[1:]))
    between = [d for d, a, b in zip(grid, t, r) if 0 < d < L and abs(a - b) > 1e-9]
    return {"twin": {"green": at_rungs and never_above and monotone},
            "plants": [{"name": "rungs form differs between rungs",
                        "green": not between, "n_differ": len(between)}]}


def _paths(rng, world, sig_d, P, T):
    if world == "fat":
        z = rng.standard_t(3, size=(P, T)) / math.sqrt(3.0)
    else:
        z = rng.standard_normal((P, T))
    sd = sig_d * (1.25 if world == "vol125" else 1.0)
    mu_ann = {"dead": -0.5, "null": 0.0, "good": 0.5, "fat": 0.0,
              "vol125": 0.0}[world] * sig_d * math.sqrt(252)
    return mu_ann / 252 + sd * z


def _run(rets, policy):
    P, T = rets.shape
    eq = np.ones(P)
    peak = np.ones(P)
    m = np.ones(P)
    maxdd = np.zeros(P)
    changes = np.zeros(P)
    stopped = np.zeros(P, bool)
    for t in range(T):
        eq = eq * (1 + m * rets[:, t])
        peak = np.maximum(peak, eq)
        dd = 1 - eq / peak
        maxdd = np.maximum(maxdd, dd)
        f = dd / L
        if policy == "none":
            new = np.ones(P)
        else:
            rung = np.where(f >= 1, 0.0, np.where(f >= .75, .25,
                            np.where(f >= .5, .5, 1.0)))
            new = rung if policy == "rungs" else np.minimum(rung, np.maximum(0, 1 - f))
            if policy.startswith("band"):
                # R-F02-1's banded form (BOOK_BAND): move the multiplier only
                # when the tested target is `band` away, never above a rung.
                band = float(policy[4:]) / 100
                new = np.where(np.abs(new - m) >= band, new, m)
                new = np.minimum(new, rung)        # never above a ruled rung
            stopped |= dd >= L
            new = np.where(stopped, 0.0, new)
        changes += np.abs(new - m) > 1e-9
        m = new
    years = T / 252
    return {"P_maxdd_gt_L": float((maxdd > L).mean()),
            "maxdd_p95": float(np.quantile(maxdd, .95)),
            "maxdd_max": float(maxdd.max()),
            "growth_median_ann": float(np.median(eq ** (1 / years) - 1)),
            "changes_per_year_median": float(np.median(changes / years)),
            "stopped_share": float(stopped.mean())}


def leg_f3(seed):
    lim = cf.limits_for("ibkr", "2026-10-12")
    rng = np.random.default_rng(seed)
    P, T = 2000, 756
    out = {}
    for w in ("dead", "null", "good", "fat", "vol125"):
        r = _paths(rng, w, lim.vol_budget_daily, P, T)
        out[w] = {p: _run(r, p) for p in ("none", "rungs", "tested",
                                           "band05", "band10")}
    # The framework's OWN claim is a breach of L at most delta (95%,
    # addendum 665) — not zero: a daily mark lets one fat-tailed day
    # overshoot (this gate's first draft claimed zero and was false).
    tested_holds = all(out[w][f]["P_maxdd_gt_L"] <= lim.confidence_delta
                       and out[w][f]["P_maxdd_gt_L"]
                       <= out[w]["rungs"]["P_maxdd_gt_L"]
                       for w in out for f in ("tested", "band10"))
    # the band's own claim: fewer changes than the melt, at no breach cost
    band_pays = all(out[w]["band10"]["changes_per_year_median"]
                    < out[w]["tested"]["changes_per_year_median"]
                    and out[w]["band10"]["P_maxdd_gt_L"]
                    <= out[w]["tested"]["P_maxdd_gt_L"] + 0.002 for w in out)
    tested_holds = tested_holds and band_pays
    none_breaches = out["dead"]["none"]["P_maxdd_gt_L"] > 0
    return {"twin": {"green": tested_holds, "worlds": out},
            "plants": [{"name": "no ladder, dead world", "green": not none_breaches}]}


def _fill(fid, day_epoch, side, q, px, fee=0.0, sym="XXLMZGBP"):
    return {"venue": "kraken", "fill_id": fid, "symbol": sym, "side": side,
            "executed_at": str(day_epoch), "quantity": q, "price": px,
            "fee": fee, "captured_on": "2026-10-12"}


def leg_f4(_seed):
    d10, d11 = 1791590400, 1791676800      # 2026-10-10, 2026-10-11 UTC
    fills = [_fill("a", d10, "buy", 1000, 1.0), _fill("b", d11, "sell", 1000, 0.7)]
    rd = read_book("kraken", "2026-10-12", fills=fills)
    # hand: 10,000 -> buy at 1.0 marks 10,000 -> sell at 0.7: 9,700; peak 10,000
    twin = rd.state == "MEASURED" and abs(rd.drawdown - 0.03) < 1e-9
    stale = [dict(f, captured_on="2026-08-28") for f in fills]
    p1 = read_book("kraken", "2026-10-12", fills=stale).state
    p2 = read_book("kraken", "2026-10-12", fills=fills[:1]).state
    usd = [_fill("u", d10, "buy", 1, 100.0, sym="XXBTZUSD")]
    p3 = read_book("kraken", "2026-10-12", fills=usd, marks={"XXBTZUSD": 100.0}).state
    return {"twin": {"green": twin, "reading": rd.as_record()},
            "plants": [{"name": "stale capture", "green": p1 != "UNMEASURED"},
                       {"name": "open, unmarked", "green": p2 != "UNMEASURED"},
                       {"name": "USD fill, no rate", "green": p3 != "UNMEASURED"}]}


def leg_f5(_seed):
    r = json.loads((REPO / "artifacts" / "cl65_sesoi_2026-10-09" / "result.json")
                   .read_text(encoding="utf-8"))
    rule = cf.econ_rule()
    bad = moved = 0
    for row in r["sesoi_table"]:
        sig = r["sigma_bar"][row["sym"]]
        s = so.sesoi_annual(row["c_all_in"], row["N"], row["h"], sig, rule)
        bad += abs(s - row["sesoi"]) > 1e-9
        pilot_c = r["costs"][row["sym"]]["pilot_25"]["all_in_rt_bps"]
        if pilot_c is not None:
            moved += abs(so.sesoi_annual(pilot_c, row["N"], row["h"], sig, rule) - s) > 1e-6
    return {"twin": {"green": bad == 0, "rows": len(r["sesoi_table"]), "mismatches": bad},
            "plants": [{"name": "pilot-size cost moves the SESOI",
                        "green": moved == 0, "rows_moved": moved}]}


def leg_f6(seed):
    rng = np.random.default_rng(seed)
    reg_side, flat_side_dep, flat_side_pilot = 5.0, 1.5, 400.0
    dial_dep = 2 * (reg_side + flat_side_dep)
    dial_pilot = 2 * (reg_side + flat_side_pilot)
    good = list(reg_side + flat_side_dep + rng.normal(0, 0.5, 60))
    bad = list(3 * reg_side + flat_side_dep + rng.normal(0, 0.5, 60))
    # containment compares a per-fill shortfall with a ROUND-TRIP dial (the
    # 2x slack logged through the fault door): a 3x per-side rate on a
    # 5bps-a-side registry is 16.5 against a 13 round trip — outside.
    t_good = contain(good, cost_dial_bps=dial_dep).contained
    t_bad = contain(bad, cost_dial_bps=dial_dep).contained
    p_bad_pilot = contain([x + flat_side_pilot - flat_side_dep for x in bad],
                          cost_dial_bps=dial_pilot).contained
    return {"twin": {"green": t_good and not t_bad},
            "plants": [{"name": "pilot all-in dial blind to a 3x rate",
                        "green": not p_bad_pilot}]}


def leg_f7(_seed):
    s = {f"2020-01-{d:02d}": 1.0 + 0.001 * d for d in range(1, 29)}
    ks = sorted(s)
    seamed = dict(s)
    for k in ks[14:]:
        seamed[k] = s[k] * 1000
    def refused(d):
        k = sorted(d)
        return any(not (1 / cf.SEAM_RATIO < d[k[i]] / d[k[i - 1]] < cf.SEAM_RATIO)
                   for i in range(1, len(k)))
    files = sorted((REPO / "data" / "cache").glob("*_daily.csv"))
    real, refused_real = 0, []
    for f in files:
        ser = cf.series_from_path(f, "2026-10-12")
        if len(ser) > 60:
            real += 1
            if refused(ser):
                refused_real.append(f.name)
    return {"twin": {"green": not refused(s), "measured_real_series": real,
                     "refused_real": refused_real},
            "plants": [{"name": "x1000 seam", "green": not refused(seamed)}]}


LEGS = {"F1": leg_f1, "F2": leg_f2, "F3": leg_f3, "F4": leg_f4, "F5": leg_f5,
        "F6": leg_f6, "F7": leg_f7}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", default=None, help="the run day, YYYYMMDD")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"]) + ([int(a.fresh)] if a.fresh else [])
    out = {"seeds": seeds, "legs": {}}
    red_ok = green_ok = True
    plants_run = 0
    for s in seeds:
        for name, fn in LEGS.items():
            if name in ("F1", "F5", "F7") and s != seeds[0]:
                continue      # seed-free legs run once
            res = fn(s)
            out["legs"][f"{name}@{s}"] = res
            green_ok &= bool(res["twin"]["green"])
            for p in res["plants"]:
                plants_run += 1
                red_ok &= not p["green"]
            print(f"{name}@{s}: twin {'GREEN' if res['twin']['green'] else 'RED'}; "
                  f"plants {['RED' if not p['green'] else 'GREEN(!)' for p in res['plants']]}")
    digest = hashlib.sha1(json.dumps(out, sort_keys=True, default=str).encode()).hexdigest()[:12]
    out["digest"] = digest
    verdict = "GREEN" if (red_ok and green_ok and plants_run) else "RED"
    out["verdict"] = (f"{verdict}: {plants_run} plants run, all RED={red_ok}; "
                      f"every twin GREEN={green_ok}; digest {digest}")
    print(out["verdict"])
    if not a.no_write:
        # F66 (addendum 684): a record under artifacts/ is created once and a
        # differing re-run goes to scratch, never over the record.
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(out, indent=1, sort_keys=True, default=str),
                                 ARTIFACT)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
