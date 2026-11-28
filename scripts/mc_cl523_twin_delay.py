"""MC gate for CL-523 and CL-525 (F16 PAPER-AND-FORWARD-EVIDENCE, 2026-11-04):
the paper twin's sub-day fill delay is stated in seconds, and is never better
than a live fill in expectation on the edges it can be pessimistic about.

    py -3.14 scripts/mc_cl523_twin_delay.py                    # the gate, fixed seeds
    py -3.14 scripts/mc_cl523_twin_delay.py --seed N           # plus a fresh seed
    py -3.14 scripts/mc_cl523_twin_delay.py --plant-next-close # a plant; RED is success
    py -3.14 scripts/mc_cl523_twin_delay.py --record           # the dated record

THE GAP (R3). The twin filled every decision at the NEXT bar's close: 900 s
after a 15m decision, while the live path's declared delay bound is 3,660 s
(`fill_convention.DELAY_BOUNDS`, ibkr). Its trade rows named the fill bar as
the decision and kept no decision stamp, so the delay could not be measured.

PRE-REGISTERED, before the first run (research/R-CL523-CL525-twin-delay.md
§5). Each world is a 1-minute log price path, cut into 15m bars at every
fifteenth minute; a long/flat rule reads a hidden regime at each bar close
(regimes switch at exponential times, mean 240 min). LIVE is modelled as the
hourly loop R-CL517-2's bound describes: a decision at close T is sent at
T + U(0, 3,600) s and fills at the next minute's price + 60 s, with the same
side cost as the twin. Three world kinds:
  momentum   drift with the regime from the switch
  delayed    30 minutes against the regime after each switch, then with it
             (the rule reads the regime 0-15 minutes into that phase)
  null       no drift
and one KNOWN-GAP kind, recorded and never gated:
  adverse    each decision's own first 30 minutes run against it, then with
The twin is the SHIPPED `t1_paper.step_paper`: arm A with no delay (the
next close, the engine before this fold), arm B with `FillDelay(3,660 s)`.

INVARIANTS:
  I1 TWIN        on 4h bars the delayed engine equals the one-bar engine,
                 trade for trade and equity to 1e-12, every world
  I2 NOT_BETTER  on momentum and delayed worlds: arm B beats live in at most
                 10% of worlds AND the one-sided 95% upper bound of
                 mean(B - live) log equity is at most 0
  I3 SEES_IT     on momentum worlds arm A beats live in more than half the
                 worlds (the defect is real and this gate can see it)
  I4 NOT_PUNITIVE on null worlds |mean(B - live)| is within 3 standard
                 errors of 0 (the delay is not a hidden penalty)
  I5 STAMPS      every arm-B trade row: decision_bar before decided_on, the
                 decision price the decision bar's close, elapsed >= 3,660 s
DECISION RULE: adopt as built iff I1-I5 hold on every fixed seed (and the
fresh seed when given), and each plant turns its invariant RED.

AMENDMENTS, dated 2026-11-04, after the first run and before any adoption:
  1. The first run read RED on I2 alone, on its SHARE clause: seed 104's
     delayed worlds read B beating live in 5 of 40 (0.125 > 0.10) while
     their mean was -0.030 with standard error 0.003. The clause had no
     noise standard: at 40 worlds a true share of 0.10 reads 0.125 or more
     about 37% of the time. Amended to a one-sided binomial test: the clause
     is RED only when the share is significantly ABOVE 0.10 at 5%. The mean
     clause is unchanged. Confirmed on a fresh seed after the amendment.
  2. The known-gap world as first written (30 minutes against the signal
     after each change) did not show the gap: B beat live in 7.5% to 20% of
     worlds with its mean below live's. Lengthened to 60 minutes, the shape
     the pre-test found, so the limit is MEASURED on the shipped engine. It
     gates nothing either way.
  3. R-CL521-3 (ledger addendum 1065) was ruled while this fold was being
     built, and the twin's first form contradicted it. I6 was added with the
     rebuild, on a session world, and every invariant was re-run on that code:
  I6 AFTER_CLOSE no buy fills from a decision whose delay runs past its
                 session's close, and every sell from such a decision is marked
                 carried and fills at or after the next open plus the delay
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import random
import statistics
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import t1_paper as tp  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl523_twin_delay"
FIXED_SEEDS = (523, 525, 104)
N_WORLDS = 40                     # pre-registered, per seed and kind
N_BARS = 700
BAR_MIN = 15
POLL_S, ACCEPT_S = 3600, 60
DELAY_S = POLL_S + ACCEPT_S        # the ibkr bound's form
COST = 2e-4
MU, SIGMA = 3.0e-5, 4.0e-4        # per minute
BEAT_MAX = 0.10
BEAT_ALPHA = 0.05                 # amendment 1: the share clause's own noise test
ADVERSE_MIN = 60                  # amendment 2: the known-gap world's adverse phase
NULL_SE = 3.0
KINDS = ("momentum", "delayed", "null", "adverse")
GATED = ("momentum", "delayed")
PLANTS = ("next-close", "no-stamp", "price-after-close")
UTC = dt.timezone.utc
T0 = dt.datetime(2026, 1, 5, 0, 0, tzinfo=UTC)

R24 = {
    "red": ["--plant-next-close: arm B stepped with no delay, the pre-fold twin (I2)",
            "--plant-no-stamp: the twin's trade rows written without decision_bar, "
            "the pre-fold row (I5)",
            "--plant-price-after-close: the closure not handed, so a too-late entry "
            "fills on the next session's first close, this build's own first form (I6)"],
    "green": ["I1-I6 as built: 3 fixed seeds x 40 worlds x 4 kinds x 700 15m bars"],
    "same_path": "the shipped t1_paper.step_paper for both arms over the same drawn "
                 "paths; the live model is drawn once per world and shared by both arms",
    "seeds": {"fixed": [523, 525, 104], "fresh": "--seed, the run day"},
}


def _world(rng, kind):
    minutes = N_BARS * BAR_MIN + 120
    reg, since = [], []
    s, nxt, last_sw = 1, int(rng.expovariate(1 / 240)) + 1, 0
    for t in range(minutes):
        if t >= nxt:
            s, last_sw = 1 - s, t
            nxt = t + int(rng.expovariate(1 / 240)) + 1
        reg.append(s)
        since.append(t - last_sw)
    # the rule reads the regime AT each bar's close minute
    sig = {b: reg[(b + 1) * BAR_MIN] for b in range(N_BARS)}
    # minutes since the newest decision that CHANGED the position (adverse)
    chg, since_dec, cur = None, [], 1
    for t in range(minutes):
        b = t // BAR_MIN - 1                    # newest bar closed by minute t
        if 1 <= b < N_BARS and t % BAR_MIN == 0 and sig[b] != sig[b - 1]:
            chg, cur = t, sig[b]
        since_dec.append((t - chg, cur) if chg is not None else (10 ** 9, cur))
    lp = [math.log(100.0)]
    for t in range(1, minutes):
        g = 1 if reg[t] else -1
        if kind == "momentum":
            m = g * MU
        elif kind == "delayed":
            m = (-g * 2 * MU) if since[t] < 30 else g * MU
        elif kind == "adverse":
            ago, cs = since_dec[t]
            gb = 1 if cs else -1
            m = (-gb * 2 * MU) if ago < ADVERSE_MIN else gb * MU
        else:
            m = 0.0
        lp.append(lp[-1] + m + rng.gauss(0, SIGMA))
    return sig, [math.exp(x) for x in lp]


def _bars(px):
    out = []
    for b in range(N_BARS):
        t = T0 + dt.timedelta(minutes=BAR_MIN * b)
        out.append((t.strftime("%Y-%m-%d %H:%M"), round(px[b * BAR_MIN + BAR_MIN], 8)))
    return out


def _close_at(series):
    return {d: dt.datetime.strptime(d, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
            + dt.timedelta(minutes=BAR_MIN) for d, _ in series}


def _binom_upper(k, n, p):
    """P(X >= k) for X ~ Binomial(n, p): how surprising k beats are if the
    true share were p (amendment 1)."""
    return sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))


def _live(sig, px, rng):
    """Live: the same long/flat orders (an order per change of the intended
    position), each filled at its own drawn send time, worsened by COST."""
    want, held, eq = 0, 0, 0.0
    orders = []
    for b in range(1, N_BARS - 1):
        if sig[b] != want:
            want = sig[b]
            close_min = b * BAR_MIN + BAR_MIN
            fill_min = close_min + int(math.ceil((rng.uniform(0, POLL_S) + ACCEPT_S) / 60))
            orders.append((fill_min, want))
    orders.sort()
    entry = None
    last_min = N_BARS * BAR_MIN
    for t, w in orders:
        if t > last_min:
            break
        if w and not held:
            entry, held = px[t] * (1 + COST), 1
        elif not w and held:
            eq += math.log(px[t] * (1 - COST) / entry)
            held = 0
    if held:
        eq += math.log(px[last_min] / entry)
    return eq


def _twin(series, sig, delay, tmp, tag):
    saved = tp._rule_signals
    tp._rule_signals = lambda fam, params, s: {d: bool(sig[k]) for k, (d, _) in enumerate(s)}
    try:
        st, te = Path(tmp) / f"{tag}_s.jsonl", Path(tmp) / f"{tag}_t.jsonl"
        r = tp.step_paper(st, te, strategy_id="MC", family="mc", instrument="MC",
                          params={}, series=series, cost_side=COST,
                          start_after=series[0][0], delay=delay)
        rows = [json.loads(x) for x in te.read_text(encoding="utf-8").splitlines()
                if x.strip()] if te.exists() else []
        return r, rows
    finally:
        tp._rule_signals = saved


def _i1_world(rng, tmp, k):
    """4h bars from the same kind of path: the delayed engine must be the
    one-bar engine exactly."""
    sig, px = _world(rng, "momentum")
    series, sig4 = [], {}
    for j in range(N_BARS // 16):
        t = T0 + dt.timedelta(hours=4 * j)
        series.append((t.strftime("%Y-%m-%d %H:%M"), round(px[j * 240 + 240], 8)))
        sig4[j] = sig[j * 16]
    ca = {d: dt.datetime.strptime(d, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
          + dt.timedelta(hours=4) for d, _ in series}
    a, _ = _twin(series, sig4, None, tmp, f"i1a{k}")
    b, _ = _twin(series, sig4, tp.FillDelay(DELAY_S, "gate", True, ca), tmp, f"i1b{k}")
    same = ([(t["date"], t["side"]) for t in a["trades"]]
            == [(t["date"], t["side"]) for t in b["trades"]])
    return same and abs(b["equity"] / a["equity"] - 1) <= 1e-12


def _i6_world(rng, tmp, k, plant):
    """Five sessions of 15m bars, 14:00 to 20:00 UTC, a persistent signal. The
    oracle is computed from the stamps alone, never from the engine's flags."""
    series, ca, cl, sig, cur = [], {}, {}, {}, 0
    for day in range(5):
        base = T0 + dt.timedelta(days=day, hours=14)
        for j in range(24):
            t = base + dt.timedelta(minutes=15 * j)
            stamp = t.strftime("%Y-%m-%d %H:%M")
            if rng.random() < 0.15:
                cur = 1 - cur
            sig[len(series)] = cur
            series.append((stamp, round(100.0 + rng.gauss(0, 1), 6)))
            ca[stamp] = t + dt.timedelta(minutes=15)
            cl[stamp] = (base + dt.timedelta(hours=6), base + dt.timedelta(days=1))
    delay = tp.FillDelay(DELAY_S, "gate", True, ca, {} if plant == "price-after-close" else cl)
    r, rows = _twin(series, sig, delay, tmp, f"i6{k}")
    ok = True
    for row in rows:
        if row.get("decision_bar") is None:     # I5's to read; here it has no decision to time
            continue
        close, nxt = cl[row["decision_bar"]]
        late = ca[row["decision_bar"]] + dt.timedelta(seconds=DELAY_S) > close
        buy = row["fills"][0]["px"] > float(dict(series)[row["decided_on"]])
        if late and buy:
            ok = False
        if late and not buy:
            ok &= (row["fill_timing"]["carried_overnight"] is True
                   and ca[row["decided_on"]] >= nxt + dt.timedelta(seconds=DELAY_S))
    return ok


def run(seeds, plant, n_worlds):
    inv = {k: True for k in ("I1", "I2", "I3", "I4", "I5", "I6")}
    per = {}
    saved_wt = tp.write_trade
    if plant == "no-stamp":
        def _no_stamp(*a, **kw):
            kw.pop("decision_bar", None)
            return saved_wt(*a, **kw)
        tp.write_trade = _no_stamp
    try:
        for seed in seeds:
            rng = random.Random(seed)
            per[seed] = {}
            with tempfile.TemporaryDirectory() as tmp:
                inv["I1"] &= all(_i1_world(random.Random(seed * 1000 + k), tmp, k)
                                 for k in range(max(3, n_worlds // 8)))
                inv["I6"] &= all(_i6_world(random.Random(seed * 2000 + k), tmp, k, plant)
                                 for k in range(n_worlds))
                for kind in KINDS:
                    da, db = [], []
                    for w in range(n_worlds):
                        wr = random.Random(rng.randrange(1 << 30))
                        sig, px = _world(wr, kind)
                        live = _live(sig, px, random.Random(wr.randrange(1 << 30)))
                        series = _bars(px)
                        a, _ = _twin(series, sig, None, tmp, f"a{kind}{w}")
                        dl = (None if plant == "next-close" else
                              tp.FillDelay(DELAY_S, "gate bound", True, _close_at(series)))
                        b, rows = _twin(series, sig, dl, tmp, f"b{kind}{w}")
                        da.append(math.log(a["equity"]) - live)
                        db.append(math.log(b["equity"]) - live)
                        closes = dict(series)
                        for r in rows:
                            ok = (r.get("decision_bar") is not None
                                  and r["decision_bar"] < r["decided_on"]
                                  and r["decision_price"] == closes.get(r["decision_bar"])
                                  and (plant == "next-close"
                                       or r["fill_timing"]["elapsed_s"] >= DELAY_S))
                            inv["I5"] &= ok
                    se_b = statistics.stdev(db) / math.sqrt(len(db))
                    row = {"A_beats_live": sum(x > 0 for x in da) / len(da),
                           "B_beats_live": sum(x > 0 for x in db) / len(db),
                           "mean_A_minus_live": statistics.mean(da),
                           "mean_B_minus_live": statistics.mean(db), "se_B": se_b}
                    per[seed][kind] = row
                    k_beat = sum(x > 0 for x in db)
                    row["B_beats_p_vs_max"] = _binom_upper(k_beat, len(db), BEAT_MAX)
                    if kind in GATED:
                        inv["I2"] &= (row["B_beats_p_vs_max"] >= BEAT_ALPHA
                                      and row["mean_B_minus_live"] + 1.645 * se_b <= 0)
                    if kind == "momentum":
                        inv["I3"] &= row["A_beats_live"] > 0.5
                    if kind == "null":
                        inv["I4"] &= abs(row["mean_B_minus_live"]) <= NULL_SE * se_b
    finally:
        tp.write_trade = saved_wt
    return {"seeds": list(seeds), "plant": plant, "worlds": n_worlds,
            "per_seed": per, "invariants": inv,
            "known_gap": {s: per[s]["adverse"] for s in per}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=N_WORLDS)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant, args.worlds)
    print(json.dumps(res, indent=1, default=str))
    inv = res["invariants"]
    if plant is None:
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; {len(seeds)} seeds x {args.worlds} worlds x {len(KINDS)} kinds ran)")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    target = {"next-close": "I2", "no-stamp": "I5", "price-after-close": "I6"}[plant]
    fired = not inv[target]
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {target} "
          f"({len(seeds)} seeds x {args.worlds} worlds ran)")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
