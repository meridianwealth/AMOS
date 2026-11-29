"""MC gate — WHICH lag statistic should gate 1's regime-lag door read? (CL-03,
register row I50; research/R-I50-door-rulings.md)

THE QUESTION. The door compares the MEDIAN detection lag to the median
holding period and has never failed: the median is 0.0 on every class while
16–29% of transitions are NEVER caught and the worst lag reaches 22 bars
(`data/forward/regime_lag_dial.json`). The dial's author chose the median
deliberately so a miss would not be averaged into one number, and reported
misses separately — but only the median reaches the door. CL-03's ruling asks:
which statistic gates?

WORLDS. A two-state regime sequence (mean duration D bars), a causal detector
that catches each transition after a geometric lag (mean L bars) and misses it
altogether with probability m, and a strategy that opens a position on the
label and holds H bars. The DAMAGE a world does is measured directly: the
share of holding bars spent positioned on a stale label (wrong regime), MINUS
the same share under a PERFECT detector on the same truth — a regime that
flips inside the hold costs a perfect detector too, and that cost is the
hold's, not the lag's. A world is HARMFUL when the lag alone costs more than
a quarter of the held bars (0.25, a priori, stated) and HARMLESS otherwise.
That split is the oracle; no candidate statistic sees it.

FINDING (seed 20261005, 1,620 worlds): no candidate compared to H reaches
hit >= 0.80 with false-fail <= 0.20 — the median (the door today) hits 0.27,
the expected lag with misses at regime length hits 0.94 but false-fails 0.39
(a missed 250-bar regime against a 5-bar hold is a large lag and a small
damage). The quantity that discriminates is the damage itself — the STALE
SHARE, (sum of caught lags + sum of missed regime lengths) / bars — which the
dial can already compute from what it records (caught, unresolved, worst,
transitions), and its bound is a NUMBER: CL-03's ruling, not a statistic.

CANDIDATES, each compared to the same hold H (no new number unless stated):
  median        the door today: median caught lag < H
  p90           the 90th-percentile caught lag < H            (quantile: a number)
  mean_caught   mean caught lag < H                             (misses dropped)
  expected      E[lag*] < H, where a MISSED transition counts the regime's
                own duration — the position traded the whole regime wrongly.
                No new number: the comparator is still H.
  miss_rate     misses / transitions <= 0.10                    (a number)

GRADING. Over a sweep of (D, L, m, H) with `--worlds` draws each, every
candidate is scored by its agreement with the oracle: hit rate on HARMFUL
worlds (the door fails them) and false-fail rate on HARMLESS worlds. The
figures are the finding; the ruling is Hussain's.

PLANTS (R-24 (a)): --plant-dead  a statistic that is 0.0 on every world
(the door as it stands on the live record) must score hit rate 0 on HARMFUL
worlds → RED (plant seen). The unplanted run must show at least one
candidate with hit rate >= 0.8 and false-fail <= 0.2, else the gate prints
"NONE" — the finding — and still exits 0: the record is what it is for.

Seeded; no clock.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: R-24 (addendum 549): the two directions this gate tests, declared.
R24 = {
    "red": ["--plant-dead: a statistic reading 0.0 on every world fails no HARMFUL world -> RED (plant seen)"],
    "green": ["the unplanted run: the candidates' hit and false-fail rates against the damage oracle; "
              "exit 0; NONE printed where no candidate reaches hit >= 0.8 and false-fail <= 0.2 (the finding)"],
    "same_path": "the same planted regime worlds under every candidate statistic",
    "seeds": {"fixed": [20261005], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_regime_lag_statistic.json")
SWEEP = {
    "D": (40, 120, 250),        # mean regime duration, bars
    "L": (0, 2, 8, 20),         # mean detection lag, bars
    "m": (0.0, 0.1, 0.3),       # miss probability per transition
    "H": (5, 10, 30),           # holding period, bars
}


def world(rng, n_bars, D, L, m, H):
    """Returns (lags, misses_with_duration, wrong_share)."""
    # regimes
    truth = []
    state = 0
    while len(truth) < n_bars:
        dur = max(1, int(rng.expovariate(1.0 / D)))
        truth.extend([state] * dur)
        state ^= 1
    truth = truth[:n_bars]
    # detector: the label at each bar
    label = [truth[0]] * n_bars
    lags, missed_durations = [], []
    i = 1
    while i < n_bars:
        if truth[i] != truth[i - 1]:
            # regime length from i
            j = i
            while j < n_bars and truth[j] == truth[i]:
                j += 1
            dur = j - i
            if rng.random() < m:
                missed_durations.append(dur)
                for k in range(i, j):
                    label[k] = truth[i - 1]
            else:
                lag = int(rng.expovariate(1.0 / L)) if L > 0 else 0
                lag = min(lag, dur)
                if lag >= dur:
                    missed_durations.append(dur)
                    for k in range(i, j):
                        label[k] = truth[i - 1]
                else:
                    lags.append(lag)
                    for k in range(i, i + lag):
                        label[k] = truth[i - 1]
                    for k in range(i + lag, j):
                        label[k] = truth[i]
            i = j
        else:
            i += 1
    # the strategy: opens on the label every H bars, holds H bars. Damage is
    # the share of held bars on a stale label MINUS the same share under a
    # PERFECT detector (the truth itself): a regime that flips inside a hold
    # costs a perfect detector too, and that cost is the hold's, not the lag's.
    def wrong_share(lbl):
        wrong, held = 0, 0
        for start in range(0, n_bars - H, H):
            opened_on = lbl[start]
            for k in range(start, start + H):
                held += 1
                if truth[k] != opened_on:
                    wrong += 1
        return wrong / held if held else 0.0
    return lags, missed_durations, wrong_share(label) - wrong_share(truth)


def candidates(lags, missed, H, transitions, dead=False):
    if dead:
        return {"median": True, "p90": True, "mean_caught": True, "expected": True, "miss_rate": True}
    s = sorted(lags)
    out = {}
    if s:
        mid = len(s) // 2
        median = float(s[mid]) if len(s) % 2 else (s[mid - 1] + s[mid]) / 2.0
        p90 = s[min(len(s) - 1, int(0.9 * len(s)))]
        mean_c = sum(s) / len(s)
    else:
        median = p90 = mean_c = float("inf")
    all_lags = list(lags) + list(missed)
    expected = (sum(all_lags) / len(all_lags)) if all_lags else float("inf")
    out["median"] = median < H
    out["p90"] = p90 < H
    out["mean_caught"] = mean_c < H
    out["expected"] = expected < H
    out["miss_rate"] = (len(missed) / transitions if transitions else 1.0) <= 0.10
    return out


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261005)
    ap.add_argument("--worlds", type=int, default=20)
    ap.add_argument("--bars", type=int, default=3000)
    ap.add_argument("--plant-dead", action="store_true")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    tally = {c: {"harmful": [0, 0], "harmless": [0, 0]} for c in
             ("median", "p90", "mean_caught", "expected", "miss_rate")}
    cells = 0
    for D in SWEEP["D"]:
        for L in SWEEP["L"]:
            for m in SWEEP["m"]:
                for H in SWEEP["H"]:
                    for _ in range(args.worlds):
                        lags, missed, wrong = world(rng, args.bars, D, L, m, H)
                        harmful = wrong > 0.25
                        passes = candidates(lags, missed, H, len(lags) + len(missed), dead=args.plant_dead)
                        for c, p in passes.items():
                            key = "harmful" if harmful else "harmless"
                            tally[c][key][1] += 1
                            if (harmful and not p) or (not harmful and p):
                                tally[c][key][0] += 1   # the door read the oracle right
                        cells += 1
    rows = {}
    print(f"seed {args.seed}; {cells} worlds; oracle: HARMFUL when lag alone costs > a quarter of the held bars")
    print(f"{'statistic':12} {'hit on HARMFUL':>16} {'quiet on HARMLESS':>18}")
    for c, t in tally.items():
        hit = t["harmful"][0] / t["harmful"][1] if t["harmful"][1] else float("nan")
        quiet = t["harmless"][0] / t["harmless"][1] if t["harmless"][1] else float("nan")
        rows[c] = {"hit_rate": round(hit, 3), "false_fail_rate": round(1 - quiet, 3),
                   "harmful_n": t["harmful"][1], "harmless_n": t["harmless"][1]}
        print(f"{c:12} {hit:>16.3f} {quiet:>18.3f}")
    good = [c for c, r in rows.items() if r["hit_rate"] >= 0.8 and r["false_fail_rate"] <= 0.2]
    print("candidates with hit >= 0.80 and false-fail <= 0.20:", good or "NONE")
    red = False
    if args.plant_dead:
        red = all(r["hit_rate"] == 0.0 for r in rows.values())
        print("PLANT " + ("RED (plant seen): the dead statistic fails no harmful world" if red
                          else "MISSED — the planted dead statistic was not caught"))
    os.makedirs(os.path.join(REPO, "artifacts"), exist_ok=True)
    path = os.path.join(REPO, OUT)
    prev = []
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding="utf-8"))
            prev = prev if isinstance(prev, list) else [prev]
        except (OSError, ValueError):
            prev = []
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(prev + [{"seed": args.seed, "worlds_per_cell": args.worlds, "bars": args.bars,
                           "plant_dead": args.plant_dead, "sweep": SWEEP, "rows": rows,
                           "discriminating": good}], fh, indent=1)
    if args.plant_dead:
        return 1 if red else 0
    return 0          # the unplanted run is the record; the table is the finding


if __name__ == "__main__":
    raise SystemExit(main())
