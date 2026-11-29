"""F14 / CL-979, step 4 GATE: the time an FX daily row's price is FROM, stamped by
the symbol's measured clock (o1r) against a constant stamp (o0, o1c), in planted
worlds read by the REAL `series_clock.read_clock`. Pre-registered at
research/R-CL979-fx-decision-stamp.md section 6 (commit 1bad49ef), committed alone
before any scored run. Pure simulation, stdout only, writes nothing.

    py -3.14 scripts/mc_cl979_fx_stamp.py [--seed FRESH] [--worlds 50]

Readings the pre-registration left open, fixed here before any result:
  * "the price at instant T" is the close of the last hourly bar closing at or
    before T (a bar keyed by its open closes one hour later);
  * a day is "stamped" by o1r when its quarter reads OFFSET with lag -1 or
    ALIGNED with lag 0; every other verdict or lag is UNMEASURED;
  * F2's share is over ALL MIXED days (stamped or not), as written;
  * F4 compares each policy's admission instant with the fx calendar's
    bar_close_utc(D); every policy admits at that close, so F4 counts the
    gate's own reads (prediction 1).
"""

import argparse
import bisect
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.series import fx_day, series_clock as sc          # noqa: E402
from adaptive_apex.runtime.session_calendar import build_default_session_calendar  # noqa: E402

SYMBOL = "XXXYYY.FOREX"
START = dt.datetime(2023, 1, 1, 22, 0, tzinfo=dt.timezone.utc)     # Sunday 17:00 NY (EST)
END = dt.datetime(2026, 1, 1, 0, 0, tzinfo=dt.timezone.utc)
SIG_H = 0.10 / np.sqrt(8760)
SWITCH_DAY = dt.date(2024, 8, 15)
SWITCH_Q = "2024Q3"
KINDS = ("OFFSET", "ALIGNED", "SWITCH", "MIXED")
FIXED_SEEDS = (979, 20261129)
F1_MEAN_H, F1_SHARE, F2_SHARE, F3_SHARE = 1.0, 0.01, 0.05, 0.90
NY = ZoneInfo("America/New_York")
CAL = build_default_session_calendar().for_venue("fx")

R24 = {
    "red": ["o0 (17:00 NY always) fails F1 on OFFSET worlds",
            "o1c (00:00 UTC always) fails F1 on ALIGNED worlds"],
    "green": ["o0 passes F1 on ALIGNED worlds (the current stamp is right there)"],
    "same_path": "world() and score()",
    "seeds": {"fixed": [979, 20261129], "fresh": "--seed (declared 11)"},
}


def _open(t):
    n = t.astimezone(NY)
    wd, hm = n.weekday(), (n.hour, n.minute)
    if wd == 5:
        return False
    if wd == 4 and hm >= (17, 0):
        return False
    if wd == 6 and hm < (17, 0):
        return False
    return True


HOURS = []
_t = START
while _t < END:
    if _open(_t):
        HOURS.append(_t)
    _t += dt.timedelta(hours=1)
CLOSES = [h + dt.timedelta(hours=1) for h in HOURS]
DAYS = []
_d = dt.date(2023, 1, 2)
while _d <= dt.date(2025, 12, 31):
    if _d.weekday() < 5:
        DAYS.append(_d)
    _d += dt.timedelta(days=1)
T_OFF = {d: dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc) for d in DAYS}
T_ALI = {d: fx_day.day_end_utc(d).astimezone(dt.timezone.utc) for d in DAYS}
ADMIT = {d: CAL.bar_close_utc(d) for d in DAYS}


def world(rng, kind):
    """(daily_rows, hourly_rows, true_time per day)."""
    px = 100.0 * np.exp(np.cumsum(rng.normal(0.0, SIG_H, len(HOURS))))
    hourly = [(h.strftime("%Y-%m-%d %H:%M"), float(p)) for h, p in zip(HOURS, px)]

    def at(t):
        i = bisect.bisect_right(CLOSES, t) - 1
        return float(px[i]) if i >= 0 else float(px[0])

    rows, true = [], {}
    for d in DAYS:
        if kind == "OFFSET":
            clock = "o"
        elif kind == "ALIGNED":
            clock = "a"
        elif kind == "SWITCH":
            clock = "o" if d < SWITCH_DAY else "a"
        else:
            clock = "o" if rng.random() < 0.5 else "a"
        t = T_OFF[d] if clock == "o" else T_ALI[d]
        rows.append((d.isoformat(), at(t)))
        true[d] = t
    return rows, hourly, true


def stamps(rows, hourly):
    reading = sc.read_clock(SYMBOL, rows, [("intraday", sc.intraday_anchor(hourly, SYMBOL))])
    by_q = {p.period: p for p in reading.periods}
    out = {}
    for d in DAYS:
        p = by_q.get(sc.quarter_of(d.isoformat()))
        if p is not None and p.verdict == "OFFSET" and p.lag == -1:
            out[d] = T_OFF[d]
        elif p is not None and p.verdict == "ALIGNED" and p.lag == 0:
            out[d] = T_ALI[d]
        else:
            out[d] = None
    return out, by_q


def score(stamp, true, days):
    errs = [abs((stamp[d] - true[d]).total_seconds()) / 3600 for d in days if stamp[d] is not None]
    wrong = sum(1 for e in errs if e > 1.0)
    return {"stamped": len(errs), "days": len(days),
            "mean_err": float(np.mean(errs)) if errs else None,
            "wrong_share_stamped": wrong / len(errs) if errs else None,
            "wrong_share_all": wrong / len(days) if days else None,
            "coverage": len(errs) / len(days) if days else None}


def run(seed, worlds):
    res = {}
    for ki, kind in enumerate(KINDS):
        rng = np.random.default_rng([seed, ki])
        agg = {"o1r": [], "o0": [], "o1c": []}
        early, ahead, verdicts = 0, 0, {}
        for _ in range(worlds):
            rows, hourly, true = world(rng, kind)
            s1r, by_q = stamps(rows, hourly)
            for p in by_q.values():
                verdicts[(p.verdict, p.lag)] = verdicts.get((p.verdict, p.lag), 0) + 1
            days = [d for d in DAYS if not (kind == "SWITCH" and sc.quarter_of(d.isoformat()) == SWITCH_Q)]
            agg["o1r"].append(score(s1r, true, days))
            agg["o0"].append(score({d: T_ALI[d] for d in DAYS}, true, days))
            agg["o1c"].append(score({d: T_OFF[d] for d in DAYS}, true, days))
            # F4 as pre-registered: the policy's admission instant (the calendar
            # close, for every policy) against the calendar close; zero by
            # construction (prediction 1). Reported beside it, UNSCORED: days
            # the calendar admits a row before its price exists (look-ahead).
            admit_policy = ADMIT
            early += sum(1 for d in DAYS if admit_policy[d] is None or admit_policy[d] < ADMIT[d])
            ahead += sum(1 for d in DAYS if ADMIT[d] is not None and ADMIT[d] < true[d])
        res[kind] = {"agg": agg, "early": early, "ahead": ahead, "verdicts": verdicts}
    return res


def _pool(lst, key):
    vals = [x[key] for x in lst if x[key] is not None]
    if key == "mean_err":
        tot = sum(x["mean_err"] * x["stamped"] for x in lst if x["mean_err"] is not None)
        n = sum(x["stamped"] for x in lst)
        return tot / n if n else None
    if key == "wrong_share_stamped":
        w = sum(x["wrong_share_stamped"] * x["stamped"] for x in lst if x["stamped"])
        n = sum(x["stamped"] for x in lst)
        return w / n if n else None
    return float(np.mean(vals)) if vals else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=50)
    a = ap.parse_args()
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    crit_ok = plants_ok = True
    for seed in seeds:
        res = run(seed, a.worlds)
        print(f"\n=== seed {seed}, {a.worlds} worlds per cell ===")
        for kind in KINDS:
            r = res[kind]
            o1r, o0, o1c = (r["agg"][k] for k in ("o1r", "o0", "o1c"))
            line = {p: (_pool(v, "mean_err"), _pool(v, "wrong_share_stamped"),
                        _pool(v, "wrong_share_all"), _pool(v, "coverage"))
                    for p, v in (("o1r", o1r), ("o0", o0), ("o1c", o1c))}
            v = {}
            if kind in ("OFFSET", "ALIGNED", "SWITCH"):
                m, ws = line["o1r"][0], line["o1r"][1]
                v["F1 o1r"] = m is not None and m <= F1_MEAN_H and ws <= F1_SHARE
            if kind == "MIXED":
                v["F2 o1r"] = line["o1r"][2] <= F2_SHARE
            if kind in ("OFFSET", "ALIGNED"):
                v["F3 o1r"] = line["o1r"][3] >= F3_SHARE
            v["F4 o1r"] = r["early"] == 0
            if kind == "OFFSET":
                v["o0 plant fails F1"] = not (line["o0"][0] <= F1_MEAN_H and line["o0"][1] <= F1_SHARE)
            if kind == "ALIGNED":
                v["o1c plant fails F1"] = not (line["o1c"][0] <= F1_MEAN_H and line["o1c"][1] <= F1_SHARE)
                v["o0 twin passes F1"] = line["o0"][0] <= F1_MEAN_H and line["o0"][1] <= F1_SHARE
            bad = [k for k, ok in v.items() if not ok]
            for k in bad:
                if "plant" in k or "twin" in k:
                    plants_ok = False
                else:
                    crit_ok = False
            fmt = lambda t: ("mean_err %s h, wrong(stamped) %s, wrong(all) %s, coverage %s" %  # noqa: E731
                             tuple("-" if x is None else f"{x:.4f}" for x in t))
            print(f"{kind:<8} o1r: {fmt(line['o1r'])}")
            print(f"{'':<8} o0 : {fmt(line['o0'])}")
            print(f"{'':<8} o1c: {fmt(line['o1c'])}")
            print(f"{'':<8} admitted before the price exists (unscored): {r['ahead']}")
            print(f"{'':<8} verdicts (quarter count): {dict(sorted(r['verdicts'].items(), key=str))}")
            print(f"{'':<8} " + ("all hold" if not bad else "NOT HOLDING: " + "; ".join(bad)))
    print("\nCRITERIA (F1-F4 for o1r):", "ALL PASS" if crit_ok else "A CRITERION FAILS")
    print("PLANTS AND TWIN:", "AS STATED" if plants_ok
          else "A PLANT OR TWIN DID NOT BEHAVE AS STATED (a defect of the gate, reported)")


if __name__ == "__main__":
    main()
