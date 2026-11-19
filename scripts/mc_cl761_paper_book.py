"""MONTE CARLO gate for the silent paper book (F195 / CL-761, session A5, 2026-11-19).

    py -3.14 scripts/mc_cl761_paper_book.py [--seed N ...] [--worlds N] [--write]
        [--plant-period-keyed | --plant-no-grace | --plant-day-unit | --plant-double-rate]

PRE-REGISTERED in `research/R-CL761-silent-paper-book.md`, step 4a, commit a033a8e7,
before this file or the judges existed. Nothing here chooses a threshold: every
bound, world and decision rule below is that section's, copied.

It runs the PRODUCTION judges, `adaptive_apex/health/paper_book.py` `judge_drought`
and `judge_faults`, on every night of synthetic books, each night seeing only its
own past.

ARMS  D1 = judge_drought(arm="own"); D8 = judge_drought(arm="replay");
      D10 = D8 or the cumulative leg; F4 = judge_faults.
WORLDS (4a.3)  W1 healthy; W2 healthy clustered; W3a/b/c the replay rate does not
      transfer (k = 0.5, 0.75, 1.5); W4 every leg stops at night 40; W4-low the same
      with every rate halved; W5 a book that never trades; W7 four of twelve legs
      with no replay rate (healthy, and stopping); W8 six of twelve legs stop
      (reported only); WF fault books through the engine's own classifier.
CRITERIA (4a.4)  an ONSET is an AMBER night after a night that was not.
      C1  W1 onsets per 100 nights <= 3        C2  W2 <= 6        C3  W3c <= 3
      C4  W4 >= 95% filed within 21 days of the stop; W4-low >= 95% within the
          floor plus 3 nights
      C5  W5 >= 95% filed within 21 days       C6  W7 healthy <= 3
      CF  (i) healthy books raised 0%; (ii) a fault named 100% on its first fault
          night; (iii) an admission raised 0% on each of its first six nights;
          (iv) a leg still without a bar on its seventh night raised 100%.
DECISION RULES (4a.5) are applied by `decide` and printed; this gate's own verdict
is GREEN when the recommended design holds (D8 meets C1-C6 and CF holds).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import random
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from adaptive_apex.health import paper_book as pb                    # noqa: E402
from adaptive_apex.testing import forward_exposure as fe             # noqa: E402

PREREG = "a033a8e7"
R24 = {
    "red": [
        "--plant-period-keyed: faults are read from the PERIOD's word (the parked "
        "reader). A leg whose bars stop files its STALE under its old bar date, "
        "where the QUIET outranks it, so it is never named. CF (ii) goes RED.",
        "--plant-no-grace: GRACE_DAYS read as -1, so a leg STALE before its first "
        "bar is raised on its first night. CF (iii) goes RED - the 2026-10-29 "
        "false alarm.",
        "--plant-day-unit: the drought run is counted in DAYS, each charged as one "
        "leg-day. A stopped book is filed too late. C4 or C5 goes RED.",
        "--plant-double-rate: TRADE_BARS_PER_ROUND_TRIP read as 4, so every replay "
        "rate is doubled and a healthy book files on ordinary quiet. C1 goes RED.",
    ],
    "green": [
        "the same gate, worlds and seeds with no flag: D8 meets C1-C6 and CF "
        "holds, exit 0. The twin differs from each plant by one substituted "
        "module attribute.",
    ],
    "same_path": (
        "`paper_book.judge_drought`, `judge_faults`, `rates_from_metrics`, "
        "`exposures`-shaped lists and rows in the real period-row shape built with "
        "`forward_exposure.classify_leg_step` and `period_exposure`; a plant swaps "
        "one module attribute and restores it in a finally block, so plant and "
        "twin read identical worlds from the same seed."
    ),
    "seeds": {"fixed": [20261119, 20261120],
              "fresh": "--seed, any value the caller gives; reported, decides nothing"},
}

#: 4a.2 - derived from data: the twelve live timing legs' replay rates, two
#: trade-bars per closed round trip, data/tester/strategy_metrics.json as read
#: on 2026-11-19.
RATES = (0.0041, 0.0237, 0.0238, 0.0241, 0.0345, 0.0396, 0.0400, 0.0406, 0.0406,
         0.0428, 0.0747, 0.0752)
WEEKEND_LEGS = (5, 9)                      # the two fx legs, 0.0396 and 0.0428
NIGHTS = 120
STOP_AT = 40
WITHIN = 21
START = dt.date(2026, 1, 5)                # a Monday; the calendar only sets weekends
NO_RATE_LEGS = (0, 3, 6, 9)                # W7, chosen a priori: every third leg
HALF_LEGS = (0, 2, 4, 6, 8, 10)            # W8, chosen a priori: every second leg
N_BARS = 10000
BOUND = pb.QUIET_BOUND
SID = [f"S-{i:02d}" for i in range(len(RATES))]
DAYS = [(START + dt.timedelta(days=i)).isoformat() for i in range(NIGHTS)]
WEEKEND = [(START + dt.timedelta(days=i)).weekday() >= 5 for i in range(NIGHTS)]


def replay_rates(scale=1.0, drop=()):
    """The rates dict the judge is handed, through the PRODUCTION conversion."""
    metrics = {SID[i]: {"trades": scale * q * N_BARS / 2.0, "n_bars": N_BARS}
               for i, q in enumerate(RATES) if i not in drop}
    return pb.rates_from_metrics(metrics)


def book(rng, *, k=1.0, clustered=False, stop_at=None, stop_legs=None,
         scale=1.0, dead=False):
    """[[(day, sid, traded)] per night] for one world."""
    hot = rng.random() < 0.5
    mean = (2.5 + 0.2) / 2.0
    out = []
    for n in range(NIGHTS):
        if clustered and rng.random() < 0.1:
            hot = not hot
        f = ((2.5 if hot else 0.2) / mean) if clustered else 1.0
        legs = WEEKEND_LEGS if WEEKEND[n] else range(len(RATES))
        night = []
        for i in legs:
            q = RATES[i] * scale * k * f
            if dead or (stop_at is not None and n >= stop_at
                        and (stop_legs is None or i in stop_legs)):
                q = 0.0
            night.append((DAYS[n], SID[i], rng.random() < q))
        out.append(night)
    return out


def nightly(world, rates):
    """Per night: (D1 amber, D8 amber, D10 amber), each from the production judge."""
    expo = []
    out = []
    for night in world:
        expo.extend(night)
        own = pb.judge_drought(expo, rates, arm=pb.OWN)
        rep = pb.judge_drought(expo, rates, arm=pb.REPLAY, cumulative=True)
        # D8 is the same call's run leg alone (the judge's own fields)
        d8 = rep["exposed"] > 0 and rep["run"] > 0 and rep["chance"] < BOUND
        out.append((own["state"] == "AMBER", d8, rep["state"] == "AMBER"))
    return out


def onsets_per_100(flag_runs, arm):
    n = on = 0
    for flags in flag_runs:
        prev = False
        for f in flags:
            n += 1
            on += 1 if (f[arm] and not prev) else 0
            prev = f[arm]
    return 100.0 * on / n


def filed_within(flag_runs, arm, start, limits):
    """Share of worlds whose first AMBER night at or after `start` is within
    each world's limit (nights after `start`)."""
    hit = 0
    for flags, lim in zip(flag_runs, limits):
        first = next((n for n in range(start, NIGHTS) if flags[n][arm]), None)
        hit += 1 if (first is not None and first - start <= lim) else 0
    return 100.0 * hit / len(flag_runs)


def floor_nights(scale):
    """Nights after the stop until the product of (1 - true rate) over the
    leg-days since the stop is under the bound (deterministic: the calendar)."""
    logp = 0.0
    for n in range(STOP_AT, NIGHTS):
        legs = WEEKEND_LEGS if WEEKEND[n] else range(len(RATES))
        logp += sum(math.log(1.0 - RATES[i] * scale) for i in legs)
        if math.exp(logp) < BOUND:
            return n - STOP_AT
    return NIGHTS


def drought_worlds(rng, worlds):
    res = {}

    def run(name, rates, **kw):
        res[name] = [nightly(book(rng, **kw), rates) for _ in range(worlds)]

    full = replay_rates()
    run("W1", full)
    run("W2", full, clustered=True)
    run("W3a", full, k=0.5)
    run("W3b", full, k=0.75)
    run("W3c", full, k=1.5)
    run("W4", full, stop_at=STOP_AT)
    run("W4low", replay_rates(scale=0.5), stop_at=STOP_AT, scale=0.5)
    run("W5", full, dead=True)
    part = replay_rates(drop=NO_RATE_LEGS)
    run("W7h", part)
    run("W7s", part, stop_at=STOP_AT)
    run("W8", full, stop_at=STOP_AT, stop_legs=HALF_LEGS)
    return res


def drought_measures(res, worlds):
    arms = {"D1": 0, "D8": 1, "D10": 2}
    fl = floor_nights(0.5)
    m = {"floor_nights_W4low": fl, "floor_nights_W4": floor_nights(1.0)}
    for a, i in arms.items():
        m[a] = {
            "W1_onsets": onsets_per_100(res["W1"], i),
            "W2_onsets": onsets_per_100(res["W2"], i),
            "W3a_onsets": onsets_per_100(res["W3a"], i),
            "W3b_onsets": onsets_per_100(res["W3b"], i),
            "W3c_onsets": onsets_per_100(res["W3c"], i),
            "W4_within21": filed_within(res["W4"], i, STOP_AT, [WITHIN] * worlds),
            "W4low_within_floor3": filed_within(res["W4low"], i, STOP_AT, [fl + 3] * worlds),
            "W4low_within21": filed_within(res["W4low"], i, STOP_AT, [WITHIN] * worlds),
            "W5_within21": filed_within(res["W5"], i, 0, [WITHIN] * worlds),
            "W7_healthy_onsets": onsets_per_100(res["W7h"], i),
            "W7_stop_within21": filed_within(res["W7s"], i, STOP_AT, [WITHIN] * worlds),
            "W8_within21": filed_within(res["W8"], i, STOP_AT, [WITHIN] * worlds),
            "W8_within42": filed_within(res["W8"], i, STOP_AT, [42] * worlds),
        }
    return m


# ------------------------------------------------------------------- faults

F_NIGHTS = 22
F_DAYS = [(START + dt.timedelta(days=i)).isoformat() for i in range(F_NIGHTS)]


def _row(sid, period_end, as_of, status, why):
    return {"shape": "period", "strategy_id": sid, "period_end": period_end,
            "stage": "T1",
            "exposure": fe.period_exposure([(sid, status, why)], as_of=as_of)}


def fault_book(rng, *, fault=None, admit=None):
    """Rows per night for 47 strategies (12 timing, 35 hold). `fault` =
    (sid, kind, night); `admit` = (n_new, night, n_never) where the last
    `n_never` of the batch never get a bar."""
    sids = [f"S-{i:02d}" for i in range(12)] + [f"HOLD-{i:02d}" for i in range(35)]
    last = {s: None for s in sids}
    new = []
    if admit:
        new = [f"HOLD-N{i:02d}" for i in range(admit[0])]
    nights = []
    for n in range(F_NIGHTS):
        day = F_DAYS[n]
        weekday = dt.date.fromisoformat(day).weekday() < 5
        rows = []
        for s in sids:
            stopped = fault and fault[0] == s and fault[1] == "STALE" and n >= fault[2]
            if fault and fault[0] == s and n >= fault[2] and fault[1] == "BLOCKED":
                st, why = fe.classify_leg_step(None, as_of=day, asset_class=None,
                                               blocked_reason="planted: no price")
            elif fault and fault[0] == s and n >= fault[2] and fault[1] == "STUCK":
                st, why = fe.classify_leg_step(
                    {"pending_expired": {"reason": "planted"}, "last_date": last[s]},
                    as_of=day, asset_class=None)
            else:
                bar = weekday and not stopped
                if bar:
                    last[s] = day
                step = {"bars_this_step": 1 if bar else 0,
                        "trades_this_step": 1 if (bar and rng.random() < 0.04) else 0,
                        "last_date": last[s]}
                st, why = fe.classify_leg_step(step, as_of=day, asset_class=None)
            rows.append(_row(s, last[s] or day, day, st, why))
        if admit and n >= admit[1]:
            first_bar = admit[1] + 2          # the batch's first bar, two nights on
            for j, s in enumerate(new):
                never = j >= len(new) - admit[2]
                got = (not never) and n >= first_bar and weekday
                if got:
                    last[s] = day
                elif s not in last:
                    last[s] = None
                step = {"bars_this_step": 1 if got else 0, "trades_this_step": 0,
                        "last_date": last[s]}
                st, why = fe.classify_leg_step(step, as_of=day, asset_class=None)
                rows.append(_row(s, last[s] or day, day, st, why))
        nights.append(rows)
    return nights


def _raised(rows):
    f = pb.judge_faults(rows)
    return {x["strategy_id"] for x in f.get("raised", [])}


def fault_measures(rng, worlds):
    healthy_raised = named_first = named_early = 0
    admit_raised = [0] * 6
    seventh = 0
    for _ in range(worlds):
        # (i) a healthy book, every night
        rows, bad = [], False
        for night in fault_book(rng):
            rows.extend(night)
            bad = bad or bool(_raised(rows))
        healthy_raised += bad
        # (ii) one strategy into a fault after it had bars
        kind = rng.choice(["STALE", "BLOCKED", "STUCK"])
        sid = rng.choice([f"S-{i:02d}" for i in range(12)]
                         + [f"HOLD-{i:02d}" for i in range(35)])
        at = rng.randrange(3, 10)
        rows, first_fault, ok, early = [], None, False, False
        for n, night in enumerate(fault_book(rng, fault=(sid, kind, at))):
            rows.extend(night)
            word = next(r for r in night if r["strategy_id"] == sid)["exposure"]["status"]
            got = sid in _raised(rows)
            if word in fe.FAULTS and first_fault is None:
                first_fault = n
                ok = got
            if first_fault is None and got:
                early = True
        named_first += ok
        named_early += early
        # (iii) and (iv): a batch admitted with no first bar; one never gets one
        size = rng.randrange(5, 35)
        at = rng.randrange(1, 8)
        rows = []
        for n, night in enumerate(fault_book(rng, admit=(size, at, size))):
            rows.extend(night)
            k = n - at
            if 0 <= k < 6:
                admit_raised[k] += bool(_raised(rows))
            if k == 6:
                seventh += bool(_raised(rows))
    pct = lambda x: 100.0 * x / worlds                      # noqa: E731
    return {"healthy_raised": pct(healthy_raised), "named_on_first_fault_night": pct(named_first),
            "named_before_fault": pct(named_early),
            "admission_raised_by_night": [pct(x) for x in admit_raised],
            "seventh_night_raised": pct(seventh)}


# ----------------------------------------------------------------- verdicts

def criteria(m, f):
    c = {}
    for a in ("D1", "D8", "D10"):
        x = m[a]
        c[a] = {"C1": x["W1_onsets"] <= 3.0, "C2": x["W2_onsets"] <= 6.0,
                "C3": x["W3c_onsets"] <= 3.0,
                "C4": x["W4_within21"] >= 95.0 and x["W4low_within_floor3"] >= 95.0,
                "C5": x["W5_within21"] >= 95.0, "C6": x["W7_healthy_onsets"] <= 3.0}
    c["CF"] = {"i": f["healthy_raised"] == 0.0,
               "ii": f["named_on_first_fault_night"] == 100.0 and f["named_before_fault"] == 0.0,
               "iii": all(v == 0.0 for v in f["admission_raised_by_night"]),
               "iv": f["seventh_night_raised"] == 100.0}
    return c


def decide(per_seed):
    """4a.5, on the fixed seeds: every clause must hold on both."""
    both = lambda fn: all(fn(s) for s in per_seed)          # noqa: E731
    d8 = both(lambda s: all(s["criteria"]["D8"].values()))
    d1 = both(lambda s: all(s["criteria"]["D1"][k] for k in ("C1", "C2", "C4")))
    d10 = (both(lambda s: s["criteria"]["D10"]["C1"] and s["criteria"]["D10"]["C2"])
           and both(lambda s: s["measures"]["D10"]["W3a_onsets"] < s["measures"]["D8"]["W3a_onsets"]))
    cf = both(lambda s: all(s["criteria"]["CF"].values()))
    drought = ("rule 1: D8 is built" if d8 else
               "rule 2: D1 is built" if d1 else
               "rule 3: the drought question measures only")
    return {"drought": drought,
            "cumulative_leg": ("rule 4: the cumulative leg raises" if d10 else
                               "rule 4: the cumulative figure is a detail line and raises nothing"),
            "faults": ("rule 5: F4 is built" if cf else "rule 5: F4 is NOT wired; a part of CF failed"),
            "recommended_design_holds": bool(d8 and cf)}


def run_seed(seed, worlds):
    rng = random.Random(seed)
    m = drought_measures(drought_worlds(rng, worlds), worlds)
    f = fault_measures(random.Random(seed + 1), worlds)
    return {"seed": seed, "worlds": worlds, "measures": m, "faults": f,
            "criteria": criteria(m, f)}


def show(r):
    m, c = r["measures"], r["criteria"]
    print(f"seed {r['seed']}, {r['worlds']} worlds per world type; floor W4 "
          f"{m['floor_nights_W4']} nights, W4-low {m['floor_nights_W4low']} nights")
    for a in ("D1", "D8", "D10"):
        x = m[a]
        print(f"  {a:3s} onsets/100 nights  W1 {x['W1_onsets']:.2f}  W2 {x['W2_onsets']:.2f}  "
              f"W3a(k.5) {x['W3a_onsets']:.2f}  W3b(k.75) {x['W3b_onsets']:.2f}  "
              f"W3c(k1.5) {x['W3c_onsets']:.2f}  W7h {x['W7_healthy_onsets']:.2f}")
        print(f"      filed %  W4<=21d {x['W4_within21']:.1f}  W4low<=floor+3 "
              f"{x['W4low_within_floor3']:.1f}  W4low<=21d {x['W4low_within21']:.1f}  "
              f"W5<=21d {x['W5_within21']:.1f}  W7stop<=21d {x['W7_stop_within21']:.1f}  "
              f"W8<=21d {x['W8_within21']:.1f}  W8<=42d {x['W8_within42']:.1f}")
        print("      " + "  ".join(f"{k} {'OK' if v else 'FAIL'}" for k, v in c[a].items()))
    f = r["faults"]
    print(f"  F4  healthy raised {f['healthy_raised']:.1f}%  named on first fault night "
          f"{f['named_on_first_fault_night']:.1f}% (before it {f['named_before_fault']:.1f}%)  "
          f"admission raised by night {f['admission_raised_by_night']}  seventh night "
          f"{f['seventh_night_raised']:.1f}%")
    print("      " + "  ".join(f"CF({k}) {'OK' if v else 'FAIL'}" for k, v in c["CF"].items()))


def _period_keyed(rows):
    """The parked reader, for --plant-period-keyed: a strategy's word is its
    newest PERIOD's word (`forward_exposure.period_word` over that period)."""
    per = {}
    for r in rows:
        e = r.get("exposure") or {}
        sid = str(r["strategy_id"])
        per.setdefault(sid, {}).setdefault(str(r["period_end"]), []).append(r)
    out = {}
    newest_cycle = max(str((r.get("exposure") or {}).get("as_of")) for r in rows)
    for sid, ps in per.items():
        rs = ps[max(ps)]
        word = fe.period_word([fe.exposure_of(r) for r in rs])
        every = [r for p in ps.values() for r in p]
        out[sid] = {"first": min(str(r["exposure"]["as_of"]) for r in every),
                    "exposed_ever": any(fe.exposure_of(r) in fe.EXPOSED for r in every),
                    "as_of": newest_cycle, "word": word, "reasons": []}
    return out


def _day_unit(expo):
    newest_trade = max((d for d, _, a in expo if a), default=None)
    seen, out = set(), []
    for d, s, _ in expo:
        if (newest_trade is None or d > newest_trade) and d not in seen:
            seen.add(d)
            out.append(s)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--write", action="store_true",
                    help="record the fixed-seed run under artifacts/ (twin only)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-period-keyed", action="store_true")
    g.add_argument("--plant-no-grace", action="store_true")
    g.add_argument("--plant-day-unit", action="store_true")
    g.add_argument("--plant-double-rate", action="store_true")
    a = ap.parse_args(argv)
    seeds = a.seed or list(R24["seeds"]["fixed"])
    planted = (a.plant_period_keyed or a.plant_no_grace or a.plant_day_unit
               or a.plant_double_rate)
    keep = (pb.latest_words, pb.GRACE_DAYS, pb.trailing_run, pb.TRADE_BARS_PER_ROUND_TRIP)
    try:
        if a.plant_period_keyed:
            pb.latest_words = _period_keyed
        if a.plant_no_grace:
            pb.GRACE_DAYS = -1
        if a.plant_day_unit:
            pb.trailing_run = _day_unit
        if a.plant_double_rate:
            pb.TRADE_BARS_PER_ROUND_TRIP = 4
        per_seed = [run_seed(s, a.worlds) for s in seeds]
    finally:
        (pb.latest_words, pb.GRACE_DAYS, pb.trailing_run,
         pb.TRADE_BARS_PER_ROUND_TRIP) = keep
    for r in per_seed:
        show(r)
    verdict = decide(per_seed)
    for k, v in verdict.items():
        print(f"  {k}: {v}")
    ok = verdict["recommended_design_holds"]
    if a.write and not planted:
        from adaptive_apex.governance.gate_report import write_record
        record = {"gate": "scripts/mc_cl761_paper_book.py", "prereg": PREREG,
                  "worlds": a.worlds, "seeds": seeds, "runs": per_seed,
                  "decision": verdict}
        out = write_record(json.dumps(record, indent=1, sort_keys=True) + "\n",
                           os.path.join("artifacts", "mc_cl761_paper_book.json"))
        print(f"  record: {out}")
    print("GREEN" if ok else "RED")
    return 0 if ok else 1


REPLAY_SEED = R24["seeds"]["fixed"][0]

if __name__ == "__main__":
    sys.exit(main())
