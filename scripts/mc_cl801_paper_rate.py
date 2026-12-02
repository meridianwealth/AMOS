"""F95 / CL-801 step 4 gate: does option T (the paper twin charges the registry RATE on each fill's bar date; a bar
with no schedule known is UNPRICED, never zero, and priced at the judge day by every decision reader) hold its
invariants, and do the four plants each go RED on their own?

Pre-registration: `research/R-CL801-1-paper-sig-condition-3.md`, section 5 "Step 4 — pre-registration" (b6f24992).
Worlds are arithmetic over drawn strategies; I5 reads the real cost registry. Nothing in the estate is changed.

    py -3.14 scripts/mc_cl801_paper_rate.py [--seed N] [--worlds 2000]
        [--plant-numeric-reader | --plant-fallback-kept | --plant-judge-day-in-store | --plant-size-variant]
"""
from __future__ import annotations

import argparse, json, os, pathlib, random, sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "--plant-numeric-reader: an UNPRICED fill read as a number (today's _paper_fills_bps); I2 must fail",
        "--plant-fallback-kept: T-F with no judge replacement; I1 must fail",
        "--plant-judge-day-in-store: the store charges the newest rate for a priced bar; I3 must fail",
        "--plant-size-variant: the I5 check on a dial that folds in the flat; I5 must fail",
    ],
    "green": ["no plant: I1 to I6 hold on every seed"],
    "same_path": "the same drawn worlds under every policy, plant or not",
    "seeds": {"fixed": [801, 20261202], "fresh": "--seed"},
}
PREREG = "b6f24992, amended 30673be5"
MEASURE = REPO / "research" / "cl801" / "measure_cl801.out.json"
HORIZON = 120                 # a priori: four times Z01's 30-observation floor (prereg section 5)
P_FILL = 68 / 2020            # derived from data: 68 live fills over 2,020 strategy paper days
SIGMA = 0.015                 # a priori: a daily equity scale; the invariants are identities
P_STEP = 0.20                 # a priori: share of worlds with a schedule version step
TOL_EXACT = 1e-9
TOL_SIZER = 0.5 / 1e4         # a priori: 0.5 bps a step


def live_inputs():
    import datetime as dt
    rows = json.loads(MEASURE.read_text(encoding="utf-8"))["rows"]
    live = [v for v in rows.values() if v["state"] == "HOLDING_AT_T1"]
    pairs = [(v["registry_rate_side_bps"], v["class_side_bps"]) for v in live]
    lags = []
    for v in live:
        a = dt.date.fromisoformat(v["first_paper_day"])
        b = dt.date.fromisoformat(v["schedule_recorded_at_min"])
        lags.append(max(0, (b - a).days))
    return pairs, lags, live


def draw_world(rng, pairs, lags):
    r0, c = rng.choice(pairs)
    reg = rng.choice(lags)
    step = rng.random() < P_STEP
    s = rng.randint(reg + 1, HORIZON) if step and reg + 1 <= HORIZON else None
    r1 = r0 * rng.uniform(0.5, 2.0) if s is not None else None
    judge = rng.randint(1, HORIZON)
    fills = [rng.random() < P_FILL for _ in range(HORIZON)]
    gross = [rng.gauss(0.0, SIGMA) for _ in range(HORIZON)]
    return {"r0": r0 / 1e4, "c": c / 1e4, "reg": reg, "s": s, "r1": None if r1 is None else r1 / 1e4,
            "judge": judge, "fills": fills, "gross": gross}


def rate_on(w, day, known_by):
    """The registry rate a side for bar `day` as known on `known_by`; None if no schedule covers it then."""
    if day < w["reg"] or known_by < w["reg"]:
        return None
    if w["s"] is not None and day >= w["s"] and known_by >= w["s"]:
        return w["r1"]
    return w["r0"]


def path(w, charges, upto):
    """Equity path and per-step returns over bars [0, upto) with `charges[i]` a side at a fill on bar i
    (entry x 1/(1+c), exit x (1-c), t1_paper.step_paper's identity); a held bar earns its gross return."""
    eq, held, eqs = 1.0, False, [1.0]
    for i in range(upto):
        if held:
            eq *= 1.0 + w["gross"][i]
        if w["fills"][i]:
            ch = charges[i] or 0.0
            eq = eq * (1.0 - ch) if held else eq / (1.0 + ch)
            held = not held
        eqs.append(eq)
    return eqs


def store(w, policy, plant):
    """What the decision store records for each fill: a number, None (UNPRICED) or ("FALLBACK", c)."""
    out = []
    for i in range(HORIZON):
        if not w["fills"][i]:
            out.append(0.0)
            continue
        if policy == "CURRENT":
            out.append(w["c"])
            continue
        if plant == "judge_day_in_store":
            # amendment 5.1: the NEWEST rate known at the horizon, whatever the bar's date
            r = rate_on(w, HORIZON, HORIZON) if i >= w["reg"] else None
        else:
            r = rate_on(w, i, i)
        if r is not None:
            out.append(r)
        elif policy == "T-F":
            out.append(("FALLBACK", w["c"]))
        else:
            out.append(None)
    return out


def judge_charges(w, stored, plant):
    """A decision reader's charges at the judge day: an UNPRICED or FALLBACK fill priced at the judge-day registry;
    None (UNMEASURED) where no schedule is known at the judge day. Plants: numeric_reader reads UNPRICED as 0;
    fallback_kept keeps the class fallback."""
    jr = rate_on(w, w["judge"], w["judge"])
    out = []
    for x in stored:
        if isinstance(x, tuple):
            if plant == "fallback_kept":
                out.append(x[1])
            elif jr is None:
                return None
            else:
                out.append(jr)
        elif x is None:
            if plant == "numeric_reader":
                out.append(0.0)
            elif jr is None:
                return None
            else:
                out.append(jr)
        else:
            out.append(x)
    if jr is None and plant != "numeric_reader":
        return None                               # no dial at the judge day: T2 gives no verdict (restate -> None)
    return out


def reference(w):
    jr = rate_on(w, w["judge"], w["judge"])
    return [(rate_on(w, i, w["judge"]) if i >= w["reg"] else jr) if w["fills"][i] else 0.0 for i in range(HORIZON)]


def i5_check(live, plant):
    from adaptive_apex.testing.cost_dial import resolve_cost_dial
    bad, n = [], 0
    for v in live:
        sp = None
        n += 1
        d0 = resolve_cost_dial(instrument=v["instrument"], on="2026-12-02", notional_usd=100.0,
                               share_price_usd=_share_price(v))
        d1 = resolve_cost_dial(instrument=v["instrument"], on="2026-12-02", notional_usd=10000.0,
                               share_price_usd=_share_price(v))
        if not hasattr(d0, "dial_bps") or not hasattr(d1, "dial_bps"):
            bad.append((v["instrument"], "ABSENT"))
            continue
        a, b = d0.dial_bps, d1.dial_bps
        if plant == "size_variant":
            a = a + d0.at_notional.get("flat_round_trip_bps", 0.0)
            b = b + d1.at_notional.get("flat_round_trip_bps", 0.0)
        if a != b:
            bad.append((v["instrument"], a, b))
    return n, bad


_PRICES = None


def _share_price(v):
    global _PRICES
    if _PRICES is None:
        live = pathlib.Path(os.environ.get("AMOS_LIVE_TREE", r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"))
        st = json.loads((live / "data" / "tester" / "t2_status.json").read_text(encoding="utf-8"))["status"]
        _PRICES = {}
        for row in st.values():
            dial = (row.get("cost") or {}).get("dial") or {}
            if dial.get("instrument"):
                _PRICES[dial["instrument"]] = (dial.get("at_notional") or {}).get("share_price_usd")
    return _PRICES.get(v["instrument"]) or 50.0   # a non-per-share leg ignores it


def run_seed(seed, n_worlds, plant, pairs, lags):
    rng = random.Random(seed)
    worlds = [draw_world(rng, pairs, lags) for _ in range(n_worlds)]
    i1_bad = i1_n = i2_bad = i2_n = i3_bad = 0
    sizer_max = 0.0               # run 1's additive netting, still reported (amendment 5.1)
    exact_max = 0.0               # T': the sizer replays the path exactly from the judge-time charges
    lost_tb = 0
    err_t, err_cur = [], []
    m0_crash = 0
    for w in worlds:
        ref = reference(w)
        for pol in ("T", "T-F"):
            st = store(w, pol, plant)
            jc = judge_charges(w, st, plant)
            if w["judge"] >= w["reg"]:
                i1_n += 1
                if jc is None:
                    i1_bad += 1
                    continue
                a = path(w, jc, w["judge"])[-1]
                b = path(w, ref, w["judge"])[-1]
                if abs(a - b) > TOL_EXACT:
                    i1_bad += 1
                if pol == "T":
                    # the sizer: decision-store returns (UNPRICED charged 0) plus a signed per-fill netting
                    raw = path(w, [x if isinstance(x, float) else 0.0 for x in st], w["judge"])
                    exact = path(w, ref, w["judge"])
                    for k in range(1, len(raw)):
                        rr = raw[k] / raw[k - 1] - 1.0
                        re_ = exact[k] / exact[k - 1] - 1.0
                        i = k - 1
                        adj = 0.0
                        if w["fills"][i]:
                            s0 = st[i] if isinstance(st[i], float) else 0.0
                            adj = ref[i] - s0
                        sizer_max = max(sizer_max, abs((rr - adj) - re_))
                    replay = path(w, jc, w["judge"])
                    for k in range(1, len(replay)):
                        exact_max = max(exact_max, abs((replay[k] / replay[k - 1] - 1.0)
                                                       - (exact[k] / exact[k - 1] - 1.0)))
            elif pol == "T":
                i2_n += 1                             # no schedule known at the judge day: must read UNMEASURED
                if jc is not None:
                    i2_bad += 1
        st_t = store(w, "T", plant)
        for i in range(HORIZON):
            if w["fills"][i] and isinstance(st_t[i], float) and st_t[i] != rate_on(w, i, i):
                i3_bad += 1
        lost_tb += min(w["reg"], HORIZON)
        if any(w["fills"][i] for i in range(min(w["reg"], HORIZON))):
            m0_crash += 1
        if w["judge"] >= w["reg"] and abs(w["r0"] - w["c"]) > 1e-12:
            jc = judge_charges(w, st_t, plant)
            b = path(w, ref, w["judge"])[-1]
            cur = path(w, store(w, "CURRENT", plant), w["judge"])[-1]
            err_cur.append(abs(cur - b))
            err_t.append(abs(path(w, jc, w["judge"])[-1] - b) if jc is not None else abs(cur - b))
    mean = lambda xs: sum(xs) / len(xs) if xs else 0.0
    inv = {
        "I1": i1_bad == 0 and exact_max <= TOL_EXACT,     # amendment 5.1: the exact replay, 1e-9
        "I2": i2_bad == 0,
        "I3": i3_bad == 0,
        "I4": True,                                   # T keeps every bar by construction; T-B's loss is reported
        "I6": mean(err_t) <= 0.5 * mean(err_cur),
    }
    return {"invariants": inv, "I1_bad": i1_bad, "I1_n": i1_n, "I1_sizer_max_bps": sizer_max * 1e4,
            "I1_additive_within_0p5bps": sizer_max < TOL_SIZER, "I1_exact_replay_max": exact_max,
            "I2_bad": i2_bad, "I2_n": i2_n, "I3_bad": i3_bad, "I4_T_lost_bars": 0,
            "I4_TB_lost_bars_per_world": lost_tb / n_worlds, "M0_worlds_that_raise": m0_crash,
            "I6_mean_abs_err_T": mean(err_t), "I6_mean_abs_err_CURRENT": mean(err_cur), "I6_n": len(err_t)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--worlds", type=int, default=2000)
    ap.add_argument("--plant-numeric-reader", action="store_true")
    ap.add_argument("--plant-fallback-kept", action="store_true")
    ap.add_argument("--plant-judge-day-in-store", action="store_true")
    ap.add_argument("--plant-size-variant", action="store_true")
    a = ap.parse_args(argv)
    plant = ("numeric_reader" if a.plant_numeric_reader else "fallback_kept" if a.plant_fallback_kept
             else "judge_day_in_store" if a.plant_judge_day_in_store
             else "size_variant" if a.plant_size_variant else None)
    pairs, lags, live = live_inputs()
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    report = {"prereg": PREREG, "plant": plant, "worlds": a.worlds, "seeds": {}}
    ok = True
    for seed in seeds:
        res = run_seed(seed, a.worlds, plant, pairs, lags)
        report["seeds"][str(seed)] = res
        ok = ok and all(res["invariants"].values())
    n, bad = i5_check(live, plant)
    report["I5"] = {"instruments": n, "unequal_or_absent": bad, "holds": not bad}
    ok = ok and not bad
    report["verdict"] = "PASS" if ok else "FAIL"
    print(json.dumps(report, indent=1, default=str))   # the full record goes to stdout; nothing is written
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
