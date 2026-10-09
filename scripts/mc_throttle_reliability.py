r"""Do the ratified risk throttles FIRE when they should — and how often do they miss?

    python scripts/mc_throttle_reliability.py [--paths 1500] [--no-write]

Hussain, 2026-10-09: *"if all the gates get fired there and how likely are the
gates prone to missing a signal where it could have fired"*. The throttles are
addendum 665's, derived from L = 30% and ratified: book exposure HALVED at a
15% drawdown, QUARTERED at 22.5%, STOPPED at 30%; a one-day circuit breaker at
5 x (L / 2.165) / sqrt(252) = 4.37% of capital. Decides nothing; no live path
reads it.

THE MECHANISM UNDER TEST (Broadie, Glasserman & Kou 1997, Math. Finance, A,
read from source): a barrier checked at discrete instants is crossed more
often than it is SEEN — *"Many (if not most) real contracts with barrier
provisions specify discrete monitoring instants"*; the discrete barrier
behaves like the continuous one *"shift[ed] ... away from the underlying by a
factor of exp(beta sigma sqrt(dt)), where beta ~ 0.5826"*. The throttles here
are checked once a day, at the close, and act from the NEXT bar. The source
pulling the other way (Kaminski & Lo 2014, A): an intraday excursion that has
recovered by the close is not obviously a loss worth acting on — monitoring
more often would fire on dips that come back. Both are measured, never
assumed.

TRUTH. The book's intraday path between two closes is a Brownian bridge (26
steps a day) with the book's own daily volatility — BGK's own model of what a
discrete monitor cannot see. A gap is a jump the bridge cannot represent, so
gaps are planted separately (SHOCK).

WORLDS (the 11 passed daily cells, MXNZAR void excluded, at the ratified
equal-risk weights fitted on 2004-2015; worlds resampled from 2015-2026 rows,
stationary blocks of 17, demeaned — no edge, the cautious case):
  NORMAL  three-year paths of the test half
  CRISIS  rows drawn only from the worst-decile 60-day book windows
  SHOCK   NORMAL plus one forced day of TWICE every cell's worst recorded
          day, at a random date — the addendum-665 stress, a gap by
          construction (it happens between two checks)
  Vol is ALSO scaled x2 in a STRESSED variant of NORMAL so the 22.5% and 30%
  lines are crossed often enough to measure (a priori, stated).

MEASURED per throttle line T (15%, 22.5%, 30%):
  crossed      paths whose TRUE (intraday) drawdown reaches T
  seen         paths whose CLOSE drawdown reaches T (the throttle fires)
  never_seen   crossed but never seen at any close in the path — split into
               RECOVERED (the excursion came back; Kaminski & Lo's case) and
               LATER_WORSE (the path went on to a deeper close drawdown)
  lag_days     first true crossing to first firing
  overshoot    close drawdown at firing minus T (p50, p95)
  past_L       for the stop: the managed book's final max drawdown minus 30%
Circuit breaker: days whose loss >= 4.37% (fires), and SLOW CRASHES — five-day
losses >= 2 x 4.37% with no single day firing (what a one-day breaker cannot
see by construction).

R24 plants (each must break its invariant):
  --plant-continuous   the monitor reads the intraday low: never_seen must
                       read 0 (it then sees everything) — invariant M fails,
                       proving the harness can tell the two monitors apart
  ~~--plant-same-bar     the throttle acts on the bar it measured: past_L
                       shrinks — invariant A (acting next bar costs > 0)~~
                       REFUTED as a test on its first full run (2026-10-09):
                       the loss past L comes from the GAP (SHOCK's jump lands
                       between two checks), which no choice of acting bar can
                       prevent, so same-bar and next-bar read alike (p95
                       0.021 vs 0.023). Replaced, recorded, counted:
  --plant-no-stop      the 30% stop disabled — exposure floors at a quarter
                       and never reaches zero: the loss past L must GROW on
                       the same worlds — invariant S, the stop's own effect
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_per_strategy_limits as psl  # noqa: E402  (data, weights, resampler)

R24 = {
    "red": [
        "--plant-continuous: a monitor reading the intraday low sees every crossing; never_seen reads 0 (M RED)",
        "--plant-no-stop: the 30% stop disabled (exposure floors at a quarter); the loss past L must grow (S RED)",
    ],
    "green": ["daily close monitor, acting next bar: never_seen > 0 on crossings and next-bar overshoot > 0"],
    "same_path": "the same worlds and seeds, one monitoring property reversed",
    "seeds": {"fixed": [20261009, 20261010], "fresh": "the run day"},
}
ARTIFACT = REPO / "artifacts" / "mc_throttle_reliability.json"
L = 0.30
LINES = (0.15, 0.225, 0.30)
BREAKER = 5 * (L / 2.165) / math.sqrt(252)
STEPS = 26
H = 756


def book_rows(seed):
    names, dates, X = psl.load_matrix()
    half = len(X) // 2
    psl.RAW_FIT = psl.RAW[:half]
    F = psl.fit(X[:half], np.random.default_rng(seed))
    Xt = X[half:]
    book = Xt @ F["w"]
    worst = psl.RAW[:, :].min(axis=0)                  # each cell's worst day
    return names, Xt, F["w"], book, worst


def bridge_low(rng, start, end, sd_day):
    """Minimum of a Brownian bridge from start to end (log-equity), 26 steps."""
    z = rng.standard_normal(STEPS) * (sd_day / math.sqrt(STEPS))
    w = np.concatenate([[0.0], np.cumsum(z)])
    t = np.linspace(0.0, 1.0, STEPS + 1)
    b = start + w - t * w[-1] + t * (end - start)
    return b.min()


def run_path(rng, rets, sd_day, *, continuous=False, same_bar=False, no_stop=False):
    """One managed path. Returns per-line records and the breaker record."""
    eq, peak = 0.0, 0.0                                # log equity, managed
    mult, stopped = 1.0, False
    first_true = {T: None for T in LINES}
    first_seen = {T: None for T in LINES}
    seen_dd = {T: None for T in LINES}
    max_close_dd, max_true_dd = 0.0, 0.0
    breaker_fires, slow = 0, 0
    day_losses = []
    for t, r in enumerate(rets):
        g = 0.0 if stopped else mult * r
        start = eq
        eq = eq + g
        low = bridge_low(rng, start, eq, sd_day * (0.0 if stopped else mult))
        true_dd = 1 - math.exp(min(low, eq) - peak)
        peak = max(peak, eq)
        close_dd = 1 - math.exp(eq - peak)
        max_true_dd = max(max_true_dd, true_dd)
        max_close_dd = max(max_close_dd, close_dd)
        mon = true_dd if continuous else close_dd
        for T in LINES:
            if first_true[T] is None and true_dd >= T:
                first_true[T] = t
            if first_seen[T] is None and mon >= T:
                first_seen[T] = t
                seen_dd[T] = mon
        day_loss = -(math.exp(g) - 1)
        day_losses.append(day_loss)
        if day_loss >= BREAKER:
            breaker_fires += 1
        if len(day_losses) >= 5 and sum(day_losses[-5:]) >= 2 * BREAKER \
                and max(day_losses[-5:]) < BREAKER:
            slow += 1
        new_mult = (0.0 if mon >= L else 0.25 if mon >= 0.75 * L
                    else 0.5 if mon >= 0.5 * L else 1.0)
        if no_stop and new_mult == 0.0:
            new_mult = 0.25                            # PLANT: no stop
        if same_bar and new_mult < mult and not stopped:
            # PLANT: undo today's loss beyond what the new multiplier allows
            eq = start + new_mult * r
            peak = max(peak, eq)
        mult = new_mult
        stopped = stopped or mult == 0.0
    return first_true, first_seen, seen_dd, max_close_dd, max_true_dd, breaker_fires, slow


def world_rows(kind, rng, Xt, w, book, worst):
    n = len(Xt)
    if kind == "CRISIS":
        roll = np.convolve(book, np.ones(60), mode="valid")
        bad = np.where(roll <= np.quantile(roll, 0.10))[0]
        pool = np.unique(np.concatenate([np.arange(b, b + 60) for b in bad]))
        idx = pool[psl.stationary_rows(rng, len(pool), H)]
    else:
        idx = psl.stationary_rows(rng, n, H)
    R = Xt[idx] @ w
    if kind == "STRESSED":
        R = R * 2.0
    if kind == "SHOCK":
        R[rng.integers(30, H)] += 2.0 * float(worst @ w)
    return R


def measure(seed, paths, *, continuous=False, same_bar=False, no_stop=False):
    names, Xt, w, book, worst = book_rows(seed)
    out = {}
    for kind in ("NORMAL", "STRESSED", "CRISIS", "SHOCK"):
        rng = np.random.default_rng(seed + hash(kind) % 1000 if False else seed * 13 + len(kind))
        sd_day = float(book.std(ddof=1)) * (2.0 if kind == "STRESSED" else 1.0)
        rec = {T: {"crossed": 0, "seen": 0, "recovered": 0, "later_worse": 0,
                   "lags": [], "overshoot": []} for T in LINES}
        past_L, bf, slow = [], 0, 0
        for _ in range(paths):
            R = world_rows(kind, rng, Xt, w, book, worst)
            ft, fs, sdd, mcd, mtd, b, s = run_path(rng, R, sd_day,
                                                   continuous=continuous, same_bar=same_bar,
                                                   no_stop=no_stop)
            bf += b; slow += s
            for T in LINES:
                r = rec[T]
                if ft[T] is not None:
                    r["crossed"] += 1
                    if fs[T] is None:
                        if mcd < T:
                            r["recovered"] += 1
                        else:
                            r["later_worse"] += 1
                    else:
                        r["lags"].append(fs[T] - ft[T])
                if fs[T] is not None:
                    r["seen"] += 1
                    r["overshoot"].append(sdd[T] - T)
            if fs[0.30] is not None:
                past_L.append(mcd - L)
        q = lambda v, p: float(np.quantile(v, p)) if len(v) else None  # noqa: E731
        out[kind] = {
            "lines": {str(T): {
                "crossed": r["crossed"], "seen": r["seen"],
                "never_seen": r["recovered"] + r["later_worse"],
                "never_seen_share": ((r["recovered"] + r["later_worse"]) / r["crossed"]) if r["crossed"] else None,
                "never_seen_recovered": r["recovered"], "never_seen_later_worse": r["later_worse"],
                "lag_days_p50": q(r["lags"], 0.5), "lag_days_p95": q(r["lags"], 0.95),
                "overshoot_p50": q(r["overshoot"], 0.5), "overshoot_p95": q(r["overshoot"], 0.95),
            } for T, r in rec.items()},
            "stop_fired_paths": len(past_L),
            "past_L_p50": q(past_L, 0.5), "past_L_p95": q(past_L, 0.95),
            "past_L_max": (max(past_L) if past_L else None),
            "breaker_fires_per_path": bf / paths, "slow_crash_windows_per_path": slow / paths,
        }
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=1500)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    res, ok = {"breaker": BREAKER, "runs": {}}, True
    for s in R24["seeds"]["fixed"]:
        twin = measure(s, a.paths)
        # SAME worlds as the twin: identical seed and path count, and the
        # per-day random draws are consumed identically, so the two runs differ
        # only by the monitoring property reversed (R24's same path). The first
        # draft ran the plants on fewer, different paths and its A comparison
        # read noise on seed 20261009 — found by its own RED.
        cont = measure(s, a.paths, continuous=True)
        same = measure(s, a.paths, no_stop=True)
        # M: the daily monitor misses some crossings; the continuous plant misses none
        M_twin = any((v["lines"]["0.15"]["never_seen"] or 0) > 0 for v in twin.values())
        M_plant = any((v["lines"][k]["never_seen"] or 0) > 0 for v in cont.values() for k in v["lines"])
        # A: acting next bar leaves loss past L; the same-bar plant leaves less
        def worst_past(o):
            return o["SHOCK"]["past_L_max"]
        A_twin, A_plant = worst_past(twin), worst_past(same)
        A_red = (A_twin is not None and A_plant is not None and A_plant > A_twin + 0.01)
        inv = {"M_twin_misses_some": M_twin, "M_plant_red": not M_plant,
               "S_twin_past_L_max": A_twin, "S_plant_past_L_max": A_plant, "S_plant_red": A_red}
        ok &= M_twin and (not M_plant) and A_red
        res["runs"][str(s)] = {"daily_close_next_bar": twin, "invariants": inv}
        print(f"seed {s}: {inv}")
        for k, v in twin.items():
            ls = v["lines"]
            print(f"  {k:8s} " + " | ".join(
                f"{T}: crossed {ls[T]['crossed']} seen {ls[T]['seen']} missed {ls[T]['never_seen']} "
                f"(rec {ls[T]['never_seen_recovered']}, worse {ls[T]['never_seen_later_worse']}) "
                f"lag p95 {ls[T]['lag_days_p95']} over p95 {ls[T]['overshoot_p95'] and round(ls[T]['overshoot_p95'],4)}"
                for T in ("0.15", "0.225", "0.3")))
            print(f"           stop fired {v['stop_fired_paths']}; past L p50/p95/max {v['past_L_p50']}/{v['past_L_p95']}/{v['past_L_max']}; "
                  f"breaker/path {v['breaker_fires_per_path']:.3f}; slow-crash windows/path {v['slow_crash_windows_per_path']:.3f}")
    res["verdict"] = f"{'GREEN' if ok else 'RED'}: 2 plants x 2 seeds"
    print(res["verdict"])
    if not a.no_write:
        ARTIFACT.write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
