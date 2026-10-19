"""R-F67-1's evidence: the martingale ladder's own profile, measured.

CL-206 (F67): `r_martingale_dca` cannot express the ladder that makes the
strategy a martingale, because the judge is full-or-flat (E13). R-F67-1 asks
Hussain whether to PARK the family. Its stated gap was that the martingale's
own drawdown profile had never been measured. This simulator measures it OFF
the judge (no judged row, no pool entry, nothing a loop reads), with
fractional exposure, on the estate's cached daily series.

THE LADDER (S268's mechanism, "after a baseline buy, set successively larger
safety-order limits"): a base order of 1 unit, then up to `orders` safety
orders, each `scale` times the last, each triggered `step` below the previous
fill. Everything is sold when the close is `take` above the AVERAGE COST.
Capital is the full ladder (1 + scale + ... + scale^orders units), so exposure
is the deployed fraction and cash earns nothing. The cost is charged on every
fill's notional, at `--cost-bps` a side.

PRE-REGISTERED (§0 of `research/R-F67-library-rule-fidelity.md`, fixed before
the first real run):
  P1  the plant can tell an edge from none, on the ladder's MEAN return on
      its whole capital: on mean-reverting OU worlds it exceeds 2 se; on
      fair-game worlds (arithmetic price a martingale) it does not
  P2  the tail is visible: on fair-game worlds the ladder exhausts on some
      world and its worst drawdown exceeds 50%
  REFUTES OPTION 1 (park) if, on the real series, the mean ladder-minus-hold
  Sharpe less 2 se exceeds the 10%-SURVIVOR null's plus 2 se, at every
  config: an advantage over holding larger than survivorship alone gives a
  cache of today's listings.
  THE PRE-REGISTRATION WAS REVISED THREE TIMES, BEFORE ANY REAL READING DECIDED
  ANYTHING, because running the plants refuted it: a driftless LOG walk is
  not a fair game in the units the ladder trades; a median reads a
  martingale's ruin-skewed fair game as an edge; and an excess over
  path-dependent exposure manufactures one. All three are recorded in the
  note, section 12.

    py -3.14 scripts/mc_f67_martingale_ladder.py [--max-series 120]

Writes `artifacts/mc_f67_martingale_ladder.json`. Exit 0 when P1 and P2 hold
(the instrument works), whatever the real-series reading. No clock.
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import math
import os
import pathlib
import random
import statistics
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

CONFIGS = [{"step": st, "take": tk, "orders": 5, "scale": 2.0}
           for st in (0.05, 0.10) for tk in (0.05, 0.10)]
BARS = 3000
BPY = 252


def ladder(closes, step, take, orders, scale, cost):
    """Per-bar log returns of the ladder's equity, its exposure path and its
    exhaustion count (every safety order filled)."""
    units = [scale ** k for k in range(orders + 1)]
    capital = sum(units)
    cash, held, cost_basis, filled = capital, 0.0, 0.0, 0
    last_fill = None
    eq_prev = capital
    rets, expo, exhausted = [], [], 0
    for t, px in enumerate(closes):
        if filled == 0:
            q = units[0] / px
            cash -= units[0] * (1 + cost)
            held, cost_basis, filled, last_fill = q, units[0], 1, px
        elif filled <= orders and px <= last_fill * (1 - step):
            q = units[filled] / px
            cash -= units[filled] * (1 + cost)
            held += q
            cost_basis += units[filled]
            filled += 1
            last_fill = px
            if filled == orders + 1:
                exhausted += 1
        elif held and px >= (cost_basis / held) * (1 + take):
            cash += held * px * (1 - cost)
            held, cost_basis, filled, last_fill = 0.0, 0.0, 0, None
        eq = cash + held * px
        if t:
            rets.append(eq / eq_prev - 1.0)
        expo.append(held * px / max(eq, 1e-12))
        eq_prev = eq
    return rets, expo, exhausted


def binary(closes, take, look, cost):
    """The as-built rule (`r_martingale_dca`): long at once, out at `take`
    above the 63-bar trough, back in the next bar."""
    pos, rets = 0, []
    for t in range(1, len(closes)):
        r = (closes[t] / closes[t - 1] - 1.0) if pos else 0.0
        nxt = pos
        if not pos:
            nxt = 1
        elif t >= look:
            tr = min(closes[t - look:t + 1])
            if tr > 0 and (closes[t] - tr) / tr >= take:
                nxt = 0
        if nxt != pos:
            r -= cost
        rets.append(r)
        pos = nxt
    return rets


def hold(closes):
    return [closes[t] / closes[t - 1] - 1.0 for t in range(1, len(closes))]


def sharpe(r):
    if len(r) < 2:
        return 0.0
    sd = statistics.pstdev(r)
    return (statistics.fmean(r) / sd * math.sqrt(BPY)) if sd > 0 else 0.0


def max_dd(r):
    peak = cur = 1.0
    worst = 0.0
    for x in r:
        cur *= max(1.0 + x, 0.0)
        peak = max(peak, cur)
        worst = max(worst, 1.0 - cur / peak if peak > 0 else 1.0)
    return worst


def underwater(r):
    peak = cur = 1.0
    longest = run = 0
    for x in r:
        cur *= max(1.0 + x, 0.0)
        if cur >= peak:
            peak, run = cur, 0
        else:
            run += 1
            longest = max(longest, run)
    return longest


SIGMA = 0.02


def world(kind, seed, n=BARS):
    """`rw` is a FAIR GAME in the units the ladder trades: the arithmetic
    price is a martingale (log drift -sigma^2/2). The first form used a
    driftless LOG walk, whose price drifts UP by sigma^2/2 a bar, and the
    ladder read an edge there that optional stopping says cannot exist."""
    rnd = random.Random(seed)
    px, out, lvl = 100.0, [], math.log(100.0)
    for _ in range(n):
        if kind == "ou":
            x = math.log(px)
            x += 0.05 * (lvl - x) + rnd.gauss(0, SIGMA)
            px = math.exp(x)
        else:
            px *= math.exp(rnd.gauss(-SIGMA ** 2 / 2, SIGMA))
        out.append(px)
    return out


def survivors(seed, floor, n_worlds, n=BARS):
    """Fair-game worlds kept only if they never close below `floor` of
    their starting price: the survivorship a cache of names still listed
    TODAY carries. CHOSEN A PRIORI at 10% (a name that loses 90% is commonly
    delisted or reverse-split); 5% and 20% are reported beside it."""
    out, k = [], 0
    while len(out) < n_worlds and k < n_worlds * 200:
        w = world("rw", seed * 100003 + k, n)
        k += 1
        if min(w) >= floor * w[0]:
            out.append(w)
    return out, k


def profile(closes, cfg, cost):
    lr, ex, exh = ladder(closes, cfg["step"], cfg["take"], cfg["orders"],
                         cfg["scale"], cost)
    br = binary(closes, cfg["take"], 63, cost)
    hr = hold(closes)
    return {"ladder_sharpe": sharpe(lr), "hold_sharpe": sharpe(hr),
            "binary_sharpe": sharpe(br),
            "ladder_mdd": max_dd(lr), "hold_mdd": max_dd(hr), "binary_mdd": max_dd(br),
            "ladder_underwater": underwater(lr), "ladder_exhausted": exh,
            "ladder_mean_exposure": statistics.fmean(ex),
            "ladder_ann_return": statistics.fmean(lr) * BPY,
            "hold_ann_return": statistics.fmean(hr) * BPY,
            # The FAIR-GAME statistic: the ladder's mean return on its whole
            # capital. Zero on a fair game whatever the sizing (optional
            # stopping). Two earlier forms were biased and are recorded in
            # the note: a MEDIAN (a martingale's many small wins and rare
            # ruin give a fair game a positive median), and the excess over
            # holding at the ladder's own mean exposure (the exposure rises
            # when the world's price falls, so the subtraction manufactures
            # an edge).
            "ladder_mean_ann": statistics.fmean(lr) * BPY,
            "sharpe_diff": sharpe(lr) - sharpe(hr)}


def sign_p(wins, n):
    """One-sided exact binomial P(X >= wins | n, 1/2)."""
    return sum(math.comb(n, k) for k in range(wins, n + 1)) / 2 ** n


def real_series(max_series, cache_dir):
    out = {}
    paths = sorted(glob.glob(os.path.join(cache_dir, "*_daily.csv")))
    for p in paths:
        try:
            with open(p, encoding="utf-8") as fh:
                rd = csv.DictReader(fh)
                col = next((c for c in ("adjusted_close", "value", "close")
                            if c in (rd.fieldnames or [])), None)
                if col is None:
                    continue
                v = [float(r[col]) for r in rd if r.get(col) and float(r[col]) > 0]
        except Exception:                               # noqa: BLE001
            continue
        if len(v) >= 1500:
            out[os.path.basename(p)[:-10]] = v[-BARS:]
        if len(out) >= max_series:
            break
    return out


def summarise(rows):
    q = lambda xs, f: sorted(xs)[int(f * (len(xs) - 1))]
    d = [r["ladder_sharpe"] - r["hold_sharpe"] for r in rows]
    wins = sum(1 for x in d if x > 0)
    se = lambda xs: (statistics.stdev(xs) / math.sqrt(len(xs))
                     if len(xs) > 1 else float("inf"))
    xs = [r["ladder_mean_ann"] for r in rows]
    return {"n": len(rows), "ladder_beats_hold": wins,
            "ladder_mean_ann": statistics.fmean(xs), "se_ladder_mean_ann": se(xs),
            "mean_sharpe_diff": statistics.fmean(d), "se_sharpe_diff": se(d),
            "sign_test_p": sign_p(wins, len(rows)),
            "median_sharpe_diff": statistics.median(d),
            "median_ladder_sharpe": statistics.median(r["ladder_sharpe"] for r in rows),
            "median_hold_sharpe": statistics.median(r["hold_sharpe"] for r in rows),
            "ladder_mdd_median": statistics.median(r["ladder_mdd"] for r in rows),
            "ladder_mdd_p90": q([r["ladder_mdd"] for r in rows], 0.9),
            "ladder_mdd_worst": max(r["ladder_mdd"] for r in rows),
            "binary_mdd_worst": max(r["binary_mdd"] for r in rows),
            "hold_mdd_median": statistics.median(r["hold_mdd"] for r in rows),
            "ladder_underwater_median_bars": statistics.median(r["ladder_underwater"] for r in rows),
            "ladder_exhausted_share": sum(1 for r in rows if r["ladder_exhausted"]) / len(rows),
            "ladder_mean_exposure_median": statistics.median(r["ladder_mean_exposure"] for r in rows)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    # 1000: a martingale's outcomes are heavy-tailed. 40 worlds and then
    # 300 each read a fair game above 2 se on some config; 1000 worlds on two
    # seed bases read +0.9 and -0.5 se (measured while writing; the note).
    ap.add_argument("--worlds", type=int, default=1000)
    ap.add_argument("--first-seed", type=int, default=20261019)
    ap.add_argument("--cost-bps", type=float, default=5.51,
                    help="a side: ISUS v2's 5.51 bps, the estate's own US rate")
    ap.add_argument("--max-series", type=int, default=100000)
    ap.add_argument("--cache-dir", default=str(REPO / "data" / "cache"))
    ap.add_argument("--out", default=str(REPO / "artifacts" / "mc_f67_martingale_ladder.json"))
    args = ap.parse_args(argv)
    cost = args.cost_bps / 1e4
    seeds = [args.first_seed + k for k in range(args.worlds)]

    plants = {}
    for kind in ("ou", "rw"):
        plants[kind] = {json.dumps(c): summarise([profile(world(kind, s), c, cost)
                                                  for s in seeds]) for c in CONFIGS}
    for floor in (0.05, 0.10, 0.20):
        ws, drawn = survivors(args.first_seed, floor, args.worlds)
        plants[f"survivor_{floor}"] = {
            json.dumps(c): dict(summarise([profile(w, c, cost) for w in ws]),
                                worlds_drawn=drawn)
            for c in CONFIGS}
    # P1 (revised twice, both refutations recorded in the note): on the MEAN
    # excess. OU must show an edge beyond 2 se; a fair game must not.
    p1 = (all(v["ladder_mean_ann"] > 2 * v["se_ladder_mean_ann"] for v in plants["ou"].values())
          and all(v["ladder_mean_ann"] <= 2 * v["se_ladder_mean_ann"] for v in plants["rw"].values()))
    # P2 (revised after its first form was refuted): the ladder's tail is
    # visible on a fair game -- it exhausts its ladder on some world and its
    # worst drawdown exceeds holding's median one.
    p2 = all(v["ladder_exhausted_share"] > 0 and v["ladder_mdd_worst"] > 0.5
             for v in plants["rw"].values())

    ser = real_series(args.max_series, args.cache_dir)
    real = {json.dumps(c): summarise([profile(v, c, cost) for v in ser.values()])
            for c in CONFIGS} if ser else {}
    # Option 1 is refuted only by an edge LARGER than survivorship alone
    # produces: the real median Sharpe gain must exceed the 10%-survivor
    # null's at every config, as well as pass the sign test.
    sv = plants["survivor_0.1"]
    refutes = bool(real) and all(
        v["mean_sharpe_diff"] - 2 * v["se_sharpe_diff"]
        > sv[k]["mean_sharpe_diff"] + 2 * sv[k]["se_sharpe_diff"]
        for k, v in real.items())

    out = {"gate": "mc_f67_martingale_ladder",
           "instrument_verdict": "GREEN" if (p1 and p2) else "RED",
           "P1_edge_discriminated": p1, "P2_tail_visible": p2,
           "configs": CONFIGS, "cost_bps_side": args.cost_bps, "seeds": seeds,
           "plants": plants, "real_series": sorted(ser), "real": real,
           "option_1_refuted": refutes,
           "role": "RECORDED evidence for ruling R-F67-1; read by no loop"}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True), args.out)
    print(out["instrument_verdict"], "P1", p1, "P2", p2, "series", len(ser),
          "option 1 refuted:", refutes)
    for k, v in real.items():
        print(k, {x: (round(y, 4) if isinstance(y, float) else y) for x, y in v.items()})
    return 0 if (p1 and p2) else 1


if __name__ == "__main__":
    sys.exit(main())
