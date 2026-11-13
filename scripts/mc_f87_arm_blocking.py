"""MC gate for R-F87-3 and R-F87-4 (F87-OCCASION-STALE-EVIDENCE), sent back
by Hussain for graded research and a Monte Carlo. The research note is
`research/R-F87-3-4-arm-blocking-and-all-calm.md`; its §0 is the
pre-registration, and every policy, world and decision rule here is copied
from it.

**R-F87-3.** What happens to a raise while the instrument's arm is open or
cooling down: `drop` (as built: nothing opens, and the next look after the
cooldown re-reads the occasion), `queue_first` and `queue_last` (open the
value raised while blocked at cooldown's end, without a re-read), and
`stacked` (a REFERENCE that re-opens D7 §3.2 (2)'s cooldown: every raise opens
an arm at once).

**R-F87-4.** A decided window whose hits never vary: `wald` (as built,
REVERTED) against `exact` (a one-sided Markov-chain test of the all-one-state
run, stay-probability estimated on the bars BEFORE the window), and the plant
`calm_keeps_all`.

Nothing here is a new number except §0.2's OPERATING span and two world
kinds, each chosen a priori in the note. Everything else is imported from
`scripts/mc_adopt_under_cooldown.py` (M) and
`scripts/mc_f87_occasion_window.py` (F).

Run:  py -3.14 scripts/mc_f87_arm_blocking.py --run-on YYYY-MM-DD
      py -3.14 scripts/mc_f87_arm_blocking.py --run-on ... --worlds 4 --seeds 7
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import multiprocessing as mp
import pathlib
import random
import statistics
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
for p in (REPO, REPO / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import mc_adopt_under_cooldown as M  # noqa: E402
import mc_f87_occasion_window as F  # noqa: E402
from adaptive_apex.research import regime_proposals as RP  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_f87_arm_blocking.json"

R24 = {
    "red": ["stacked: every raise opens an arm, re-opening D7 3.2 (2)'s cooldown -> RED if it breaks the ratchet band or doubles arms with no gain (P3)",
            "calm_keeps_all: every no-variance window KEPT in either direction -> RED wherever one lies against the prediction; SILENT recorded as the worlds' limit"],
    "green": ["drop + wald (the build) reproduces F87's first-cycle rule-E power band on the fixed seeds, and the decision rules of note 0.5 are applied as written"],
    "same_path": "every policy reads the identical world, the identical cached labels and rule E's identical proposal at each look",
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal (2026-11-13 -> 739933)"},
}

W, C, D = F.W, F.C, F.D
#: chosen a priori (note 0.2): room for two decision cycles plus F87's remainder
OPERATING = 4 * W + 252
WORLD_BARS = M.STALE_STOP_BAR + OPERATING + 600
S0 = M.STALE_STOP_BAR
#: kind -> drift segments [(from_bar, drift_per_bar), ...]; note 0.2
KINDS = {
    "unchanged": [(0, 0.0)],
    "stale": [(0, M.WORLD_KINDS["stale"][0]), (S0, 0.0)],
    "material": [(0, M.WORLD_KINDS["material"][0])],
    "reverting": [(0, 0.0), (S0, -4e-4), (S0 + W, 4e-4), (S0 + 2 * W, 0.0)],
    "deep": [(0, -6e-4)],
}
POLICIES = ("drop", "queue_first", "queue_last", "stacked")
CRITERIA = ("wald", "exact", "calm_keeps_all")


def world(seed: int, *, bars: int, segments) -> list:
    """`M.world` with a piecewise drift: the same random draws in the same
    order, the level compounding each bar's own drift."""
    import mc_f59_regime_proposals as F59
    rng = random.Random(int(seed))
    px, out, hi, lvl = 100.0, [], False, F59.VOL_LOW
    seg = sorted(segments)
    for i in range(bars):
        if rng.random() > F59.P_STAY:
            hi = not hi
        if i:
            d = [dd for b, dd in seg if b <= i - 1][-1]
            lvl *= (1.0 + d)
        sd = lvl * (F59.VOL_RATIO if hi else 1.0)
        px *= math.exp(rng.gauss(0.0, sd))
        out.append({"ts": (F59.START + dt.timedelta(days=i)).isoformat(), "close": px})
    return out


def same_world_check() -> bool:
    a = world(5, bars=1500, segments=[(0, -2e-4)])
    b = M.world(5, bars=1500, drift_per_bar=-2e-4)
    c = world(5, bars=1500, segments=[(0, -4e-4), (900, 0.0)])
    e = M.world(5, bars=1500, drift_per_bar=-4e-4, stop_bar=900)
    close = lambda x, y: all(abs(p["close"] - q["close"]) <= 1e-9 * q["close"] and p["ts"] == q["ts"]
                             for p, q in zip(x, y)) and len(x) == len(y)
    return close(a, b) and close(c, e)


def decide(criterion, h, a, b, side_below, alpha_k, pref):
    """(kept, calm, calm_predicted) for the window h[a:b]."""
    xs = h[a:b]
    n = len(xs)
    mean = sum(xs) / n
    calm = all(x == xs[0] for x in xs)
    predicted = calm and ((side_below and xs[0] == 0) or ((not side_below) and xs[0] == 1))
    if not calm:
        return M.one_sided(xs, side_below, alpha_k), False, False
    if criterion == "wald":
        return False, True, predicted
    if criterion == "calm_keeps_all":
        return True, True, predicted
    # exact: Markov all-one-state run under the declared stationary share,
    # stay-probability from the labelled bars BEFORE the window only
    if not predicted or a < 2:
        return False, True, predicted
    n00, n01, n10, n11 = pref.t[a - 1]
    if xs[0] == 0:
        if not (n00 + n01) or n01 == 0:
            return False, True, predicted
        stay, pi = n00 / (n00 + n01), 1.0 - M.DECLARED
    else:
        if not (n10 + n11) or n10 == 0:
            return False, True, predicted
        stay, pi = n11 / (n10 + n11), M.DECLARED
    logp = math.log(pi) + (n - 1) * math.log(stay)
    return logp < math.log(alpha_k), True, predicted


def run(cache, prefixes, policy, criterion):
    q = M.INCUMBENT
    h = cache[q]
    pref = prefixes[q]
    n = len(h)
    start, end = M.HISTORY_LABELLED, min(n, M.HISTORY_LABELLED + OPERATING)
    looks = range(start, end, M.SWEEP_BARS)
    prop = {t: F.proposal("E", prefixes, t) for t in looks}
    ok = lambda v: v is not None and v >= RP.MEDIAN_FLOOR and v != q
    arms, decisions = [], []
    if policy == "stacked":
        for t in looks:
            if ok(prop[t]):
                arms.append((t, prop[t], True))
    else:
        t, queued = start, None
        while t < end:
            v = prop.get(t) if t in prop else F.proposal("E", prefixes, t)
            fresh = ok(v)
            if queued is not None:
                arms.append((t, queued, fresh))
                v_open, queued = queued, None
            elif fresh:
                arms.append((t, v, True))
                v_open = v
            else:
                t += M.SWEEP_BARS
                continue
            a, b = t, t + W
            if b > end:
                break
            if policy in ("queue_first", "queue_last"):
                for u in range(a + M.SWEEP_BARS, b + C, M.SWEEP_BARS):
                    if u >= end:
                        break
                    w = prop.get(u) if u in prop else F.proposal("E", prefixes, u)
                    if ok(w) and (queued is None or policy == "queue_last"):
                        queued = w
            t = b + C
            if t >= end:
                queued = None
    k = 0
    for a, v, fresh in sorted(arms, key=lambda x: x[0] + W):
        b = a + W
        if b > end:
            continue
        k += 1
        kept, calm, pred = decide(criterion, h, a, b, v < q, M.spent_alpha(k), pref)
        decisions.append({"a": a, "b": b, "to": v, "kept": kept, "calm": calm,
                          "pred": pred, "fresh": fresh})
    return {"arms": len(arms), "stale_opens": sum(1 for x in arms if not x[2]),
            "decisions": decisions, "start": start}


def one_world(args):
    kind, seed = args
    series = world(seed, bars=WORLD_BARS, segments=KINDS[kind])
    cache = M.label_cache(series)
    prefixes = {g: F.WPrefix(cache[g]) for g in M.GRID}
    n = len(cache[M.INCUMBENT])
    truth = min(M.GRID, key=lambda g: (abs(prefixes[g].share(n - W, n) - M.DECLARED), g))
    out = {"kind": kind, "seed": seed, "truth_q": truth,
           "occasion_ok": M.occasion_check(cache, prefixes),
           "window_ok": F.window_check(cache, prefixes), "runs": {}}
    for pol in POLICIES:
        for cr in (CRITERIA if pol == "drop" else ("wald",)):
            r = run(cache, prefixes, pol, cr)
            ds = r["decisions"]
            tow = [d for d in ds if d["kept"] and M.toward({"from": M.INCUMBENT, "to": d["to"]}, truth)]
            away = [d for d in ds if d["kept"] and not M.toward({"from": M.INCUMBENT, "to": d["to"]}, truth)]
            first = ds[0] if ds else None
            out["runs"][f"{pol}+{cr}"] = {
                "arms": r["arms"], "decisions": len(ds), "stale_opens": r["stale_opens"],
                "toward": len(tow), "away": len(away),
                "latency_toward": (tow[0]["b"] - r["start"]) if tow else None,
                "first_kept_toward": bool(first and first["kept"]
                                          and M.toward({"from": M.INCUMBENT, "to": first["to"]}, truth)),
                "calm": sum(d["calm"] for d in ds), "calm_pred": sum(d["pred"] for d in ds),
                "calm_toward": sum(1 for d in tow if d["calm"]),
                "calm_away": sum(1 for d in away if d["calm"])}
    return out


def summarise(rows, kind):
    rs = [r for r in rows if r["kind"] == kind]
    out = {}
    for key in rs[0]["runs"]:
        xs = [r["runs"][key] for r in rs]
        lats = [x["latency_toward"] for x in xs if x["latency_toward"] is not None]
        dec = sum(x["decisions"] for x in xs)
        out[key] = {
            "worlds": len(xs),
            "arms_mean": round(sum(x["arms"] for x in xs) / len(xs), 3),
            "decisions_mean": round(dec / len(xs), 3),
            "stale_opens_mean": round(sum(x["stale_opens"] for x in xs) / len(xs), 3),
            "ratchet": round(sum(1 for x in xs if x["away"]) / len(xs), 4),
            "kept_toward_any": round(sum(1 for x in xs if x["toward"]) / len(xs), 4),
            "first_kept_toward": round(sum(1 for x in xs if x["first_kept_toward"]) / len(xs), 4),
            "latency_toward_median": (statistics.median(lats) if lats else None),
            "calm_windows": sum(x["calm"] for x in xs),
            "calm_predicted": sum(x["calm_pred"] for x in xs),
            "calm_kept_toward": sum(x["calm_toward"] for x in xs),
            "calm_kept_away": sum(x["calm_away"] for x in xs),
            "calm_share_of_decisions": (round(sum(x["calm"] for x in xs) / dec, 5) if dec else None)}
    out["_world"] = {"checks_ok": all(r["occasion_ok"] and r["window_ok"] for r in rs),
                     "truth_q_median": statistics.median(r["truth_q"] for r in rs)}
    return out


def se2(p, n=200):
    return 2 * math.sqrt(max(p * (1 - p), 1e-12) / n)


def decide_rules(per_seed) -> dict:
    """Note 0.5, applied as written across every seed."""
    seeds = list(per_seed)
    S = lambda sd, kind, key: per_seed[sd][kind][key]
    band = M.RATCHET_BAND
    res = {}
    # R-F87-3
    quals = {}
    for pol in ("queue_first", "queue_last"):
        key, base = f"{pol}+wald", "drop+wald"
        a = all(S(sd, k, key)["ratchet"] <= band for sd in seeds for k in ("unchanged", "stale", "reverting"))
        def better(sd, k):
            x, y = S(sd, k, key), S(sd, k, base)
            gain = x["kept_toward_any"] - y["kept_toward_any"] > se2(y["kept_toward_any"])
            lx, ly = x["latency_toward_median"], y["latency_toward_median"]
            faster = lx is not None and ly is not None and ly - lx >= W / 4
            return gain or faster
        b = all(better(sd, "material") or better(sd, "deep") for sd in seeds)
        quals[pol] = {"ratchet_ok": a, "beats_drop": b}
    ok = [p for p, v in quals.items() if v["ratchet_ok"] and v["beats_drop"]]
    if ok:
        pick = min(ok, key=lambda p: max(S(sd, "reverting", f"{p}+wald")["stale_opens_mean"] for sd in seeds))
    else:
        pick = "drop"
    res["R-F87-3"] = {"chosen": pick, "candidates": quals,
                      "why": ("drop stands: no queue met note 0.5 on every seed" if pick == "drop"
                              else f"{pick} met note 0.5 on every seed")}
    # R-F87-4
    any_calm = sum(S(sd, k, "drop+wald")["calm_windows"] for sd in seeds for k in KINDS)
    e = "drop+exact"
    a = all(S(sd, k, e)["ratchet"] <= band for sd in seeds for k in ("unchanged", "stale", "reverting"))
    b = all(S(sd, k, e)["calm_kept_away"] == 0 for sd in seeds for k in KINDS)
    c = any(S(sd, k, e)["kept_toward_any"] > S(sd, k, "drop+wald")["kept_toward_any"]
            for sd in seeds for k in ("deep", "material"))
    if any_calm == 0:
        r4 = {"chosen": "wald", "why": "no all-calm window on any seed or kind: the gap is MEASURED-RARE on these worlds; wald stands"}
    else:
        r4 = {"chosen": "exact" if (a and b and c) else "wald",
              "why": f"exact: ratchet_ok {a}, never_away {b}, gains {c}"}
    r4["calm_windows_total"] = any_calm
    res["R-F87-4"] = r4
    return res


def plants(per_seed) -> dict:
    seeds = list(per_seed)
    S = lambda sd, kind, key: per_seed[sd][kind][key]
    band = M.RATCHET_BAND
    st = {}
    broke = any(S(sd, k, "stacked+wald")["ratchet"] > band for sd in seeds for k in KINDS)
    double = any(S(sd, k, "stacked+wald")["arms_mean"] >= 2 * max(S(sd, k, "drop+wald")["arms_mean"], 1e-9)
                 and S(sd, k, "stacked+wald")["kept_toward_any"] <= S(sd, k, "drop+wald")["kept_toward_any"] + se2(S(sd, k, "drop+wald")["kept_toward_any"])
                 for sd in seeds for k in ("material", "deep", "stale"))
    st["stacked"] = "RED" if (broke or double) else "GREEN (P3 refuted)"
    cka = sum(S(sd, k, "drop+calm_keeps_all")["calm_kept_away"] for sd in seeds for k in KINDS)
    calm_any = sum(S(sd, k, "drop+wald")["calm_windows"] for sd in seeds for k in KINDS)
    st["calm_keeps_all"] = ("RED" if cka else ("SILENT: no all-calm window occurred" if not calm_any
                                               else "GREEN: every all-calm window lay in the predicted direction"))
    return st


def twin(per_seed) -> dict:
    lo, hi = 0.880, 0.915
    out = {}
    for sd in per_seed:
        if sd not in (7, 11):
            continue
        p = per_seed[sd]["material"]["drop+wald"]["first_kept_toward"]
        out[str(sd)] = {"first_kept_toward": p, "in_band": lo - se2(p) <= p <= hi + se2(p)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True, help="YYYY-MM-DD; the fresh seed is its ordinal")
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--seeds", default=None)
    ap.add_argument("--procs", type=int, default=max(1, mp.cpu_count() - 4))
    ap.add_argument("--out", default=str(ARTIFACT))
    args = ap.parse_args(argv)
    if not same_world_check():
        print("RED: the piecewise generator is not M.world")
        return 1
    fresh = dt.date.fromisoformat(args.run_on).toordinal()
    seeds = ([int(x) for x in args.seeds.split(",")] if args.seeds else [7, 11, fresh])
    per_seed = {}
    for sd in seeds:
        jobs = [(k, sd * 100000 + i) for k in KINDS for i in range(args.worlds)]
        with mp.Pool(args.procs) as pool:
            rows = pool.map(one_world, jobs, chunksize=1)
        per_seed[sd] = {k: summarise(rows, k) for k in KINDS}
        print(f"seed {sd} done")
    rec = {"version": 1, "run_on": args.run_on, "seeds": seeds, "worlds_per_kind": args.worlds,
           "R24": R24,
           "constants": {"W": W, "C": C, "D": D, "operating": OPERATING, "kinds": KINDS,
                         "ratchet_band": M.RATCHET_BAND, "sweep": M.SWEEP_BARS},
           "per_seed": {str(k): v for k, v in per_seed.items()},
           "checks_ok": all(per_seed[sd][k]["_world"]["checks_ok"] for sd in per_seed for k in KINDS),
           "decision": decide_rules(per_seed), "plants": plants(per_seed), "twin": twin(per_seed)}
    body = json.dumps(rec, indent=1, sort_keys=True) + "\n"
    held = gate_report.write_record(body, args.out)
    print("record", held)
    print("sha1", hashlib.sha1(body.encode()).hexdigest()[:12])
    print(json.dumps({"decision": rec["decision"], "plants": rec["plants"], "twin": rec["twin"],
                      "checks_ok": rec["checks_ok"]}, indent=1))
    for sd in per_seed:
        for k in KINDS:
            for key, v in per_seed[sd][k].items():
                if key.startswith("_"):
                    continue
                print(f"{sd:>7} {k:9s} {key:22s} arms {v['arms_mean']:7.3f} dec {v['decisions_mean']:5.2f} "
                      f"stale {v['stale_opens_mean']:5.2f} ratchet {v['ratchet']:.3f} toward {v['kept_toward_any']:.3f} "
                      f"first {v['first_kept_toward']:.3f} lat {v['latency_toward_median']} calm {v['calm_windows']}/{v['calm_predicted']} "
                      f"ct {v['calm_kept_toward']} ca {v['calm_kept_away']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
