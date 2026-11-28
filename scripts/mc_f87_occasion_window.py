"""MC gate for F87 / CL-295 — WHICH BARS F59's OCCASION READS, under D7 §3.2's
computed arm (ratified, ledger addendum 796). Research note:
`research/R-CL295-occasion-evidence-window.md`; its §0 is the
pre-registration and every rule and prediction here is copied from it.

**THE QUESTION.** `regime_proposals.probe_vol_quantile` tests coverage and
computes the restoring value over EVERY labelled bar, while the live
labeller's threshold reads only the last `THRESHOLD_DEPTH_BARS`. After a past
volatility decline the labeller has absorbed, the whole-history occasion keeps
firing and names a value that is wrong going forward (CL-295, measured by
`scripts/mc_adopt_under_cooldown.py`). Four occasion rules are run on the SAME
worlds and the SAME cached labels, each feeding the same computed arm:

  A  whole            occasion and restoring value on every labelled bar (HEAD)
  B  depth            both on the last D labelled bars
  C  whole+direction  occasion on all; restoring value on the last D; declined
                      unless both restoring values lie on one side of the
                      incumbent
  E  both             occasion on all AND on the last D; restoring on the last D

D is `regime_estimator.THRESHOLD_DEPTH_BARS`, imported. Nothing here is a new
number: the worlds, grid, alpha, spending, window, cooldown, bands and floors
are `mc_adopt_under_cooldown`'s, imported from it.

**THE ARM** is COMPUTED (D7 §3.2 clause 1): the incumbent never changes; an
arm opened at sweep t is decided at t + W by the replication criterion at the
spent alpha, and the instrument is held for C = W. A KEPT arm is a promotion
candidate, scored here as toward or away from the forward truth.

Run:  py -3.14 scripts/mc_f87_occasion_window.py --run-on YYYY-MM-DD
      py -3.14 scripts/mc_f87_occasion_window.py --quick --run-on ...
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import multiprocessing as mp
import pathlib
import statistics
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

import mc_adopt_under_cooldown as M  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.research import regime_proposals as RP  # noqa: E402
from adaptive_apex.runtime.regime_estimator import THRESHOLD_DEPTH_BARS  # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_f87_occasion_window.json"

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "A (whole history, the rule on HEAD): on STALE worlds it must open an "
        "arm AFTER the labeller has absorbed the decline (after_absorb) on at "
        "least half the worlds on every seed, and the chosen rule's "
        "after_absorb must be lower on every seed. VERSION 2: version 1's "
        "plant compared the FIRST proposal, which every window makes while "
        "the drift is still running (note section 0.1)",
    ],
    "green": [
        "the chosen rule: ratchet inside RATCHET_BAND on unchanged and stale "
        "worlds, power at N = 1 at least POWER_FLOOR on material worlds, and "
        "no more arms per UNCHANGED world than A, on every seed; lowest "
        "after_absorb on stale worlds among admissible rules",
    ],
    "same_path": ("every rule runs on the SAME cached labels of the SAME worlds "
                  "and feeds the SAME computed arm; they differ only in which "
                  "bars the occasion and the restoring value read"),
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal"},
}

D = THRESHOLD_DEPTH_BARS
W = M.W_REP
C = M.W_REP
OPERATING = 2 * W + 252
WORLD_BARS = M.STALE_STOP_BAR + OPERATING + 600
RULES = ("A", "B", "C", "E")


class WPrefix(M.Prefix):
    """`mc_adopt_under_cooldown.Prefix` with the corrected occasion on any
    WINDOW [a, t), checked against `coverage_test` on every world."""

    def occasion_on(self, a, t):
        n = t - a
        if n < RP.MIN_LABELLED_BARS:
            return False
        e = self.t[t - 1]
        s = self.t[a] if a > 0 else [0, 0, 0, 0]
        n00, n01, n10, n11 = (e[i] - s[i] for i in range(4))
        if not (n00 + n01) or not (n10 + n11):
            return False
        rho = n11 / (n10 + n11) - n01 / (n00 + n01)
        if rho >= 1.0:
            return False
        infl = (1 + rho) / (1 - rho)
        x = self.s[t] - self.s[a]
        p = x / n
        import math

        def ll(pp):
            return x * math.log(pp) + (n - x) * math.log(1 - pp)
        best = ll(p) if 0 < p < 1 else 0.0
        return (-2.0 * (ll(M.DECLARED) - best) / infl) > RP.chi2_1_critical()


def window_check(cache, prefixes) -> bool:
    h = cache[M.INCUMBENT]
    n = len(h)
    for t in (D + 400, n // 2, n - 1):
        a = max(0, t - D)
        ref = RP.coverage_test(h[a:t], M.DECLARED)
        if bool(ref.get("significant")) != prefixes[M.INCUMBENT].occasion_on(a, t):
            return False
    return True


def restoring(prefixes, a, t):
    return min(M.GRID, key=lambda g: (abs(prefixes[g].share(a, t) - M.DECLARED), g))


def proposal(rule, prefixes, t):
    """(proposed value or None) at look t under `rule`."""
    q = M.INCUMBENT
    a = max(0, t - D)
    whole = prefixes[q].occasion_on(0, t)
    if rule == "A":
        return restoring(prefixes, 0, t) if whole else None
    if rule == "B":
        return restoring(prefixes, a, t) if prefixes[q].occasion_on(a, t) else None
    if rule == "C":
        if not whole:
            return None
        rw, rd = restoring(prefixes, 0, t), restoring(prefixes, a, t)
        return rd if (rw - q) * (rd - q) > 0 else None
    if rule == "E":
        return restoring(prefixes, a, t) if (whole and prefixes[q].occasion_on(a, t)) else None
    raise ValueError(rule)


def run_rule(cache, prefixes, rule, absorbed) -> dict:
    q = M.INCUMBENT
    n = len(cache[q])
    start, end = M.HISTORY_LABELLED, min(n, M.HISTORY_LABELLED + OPERATING)
    t, k = start, 0
    arms, keeps, first, latency, undecided = 0, [], None, None, False
    late = 0
    while t < end:
        rest = proposal(rule, prefixes, t)
        if rest is None or rest < RP.MEDIAN_FLOOR or rest == q:
            t += M.SWEEP_BARS
            continue
        arms += 1
        if t >= absorbed:
            late += 1
        if latency is None:
            latency = t - start
        a, b = t, t + W
        if b > end:
            undecided = True
            if first is None:
                first = {"kept": None, "q_to": rest}
            break
        k += 1
        kept = M.one_sided(cache[q][a:b], rest < q, M.spent_alpha(k))
        if first is None:
            first = {"kept": kept, "q_to": rest}
        if kept:
            keeps.append({"from": q, "to": rest})
        t = b + C
    return {"arms": arms, "decisions": k, "keeps": keeps, "first": first,
            "latency": latency, "undecided": undecided, "late_arms": late}


def one_world(args):
    kind, seed = args
    drift, stop = M.WORLD_KINDS[kind]
    series = M.world(seed, bars=WORLD_BARS, drift_per_bar=drift, stop_bar=stop)
    cache = M.label_cache(series)
    prefixes = {g: WPrefix(cache[g]) for g in M.GRID}
    n = len(cache[M.INCUMBENT])
    truth = min(M.GRID, key=lambda g: (abs(prefixes[g].share(n - W, n) - M.DECLARED), g))
    # The labelled index of the stale world's stop bar, plus D: from there on
    # every threshold sample is post-drift. The same index on every kind.
    ks, _ = RP.hit_sequence(series, M.INCUMBENT)
    stop_ts = series[M.STALE_STOP_BAR]["ts"]
    absorbed = next(i for i, k in enumerate(ks) if str(k) >= str(stop_ts)) + D
    return {"kind": kind, "seed": seed, "truth_q": truth,
            "prefix_ok": M.prefix_check(series, cache, cut=WORLD_BARS // 3),
            "occasion_ok": M.occasion_check(cache, prefixes),
            "window_ok": window_check(cache, prefixes),
            "absorbed": absorbed,
            "rules": {r: run_rule(cache, prefixes, r, absorbed) for r in RULES}}


def summarise(rows, kind):
    rs = [r for r in rows if r["kind"] == kind]
    out = {}
    for rule in RULES:
        ps = [(r, r["rules"][rule]) for r in rs]
        firsts = [(r["truth_q"], x["first"]) for r, x in ps if x["first"]]
        errs = [abs(f["q_to"] - tq) for tq, f in firsts]
        lats = [x["latency"] for _, x in ps if x["latency"] is not None]
        out[rule] = {
            "worlds": len(ps),
            "raised_any": round(sum(1 for _, x in ps if x["arms"]) / len(ps), 4),
            "arms_mean": round(sum(x["arms"] for _, x in ps) / len(ps), 3),
            "after_absorb": round(sum(1 for _, x in ps if x["late_arms"]) / len(ps), 4),
            "ratchet": round(sum(1 for r, x in ps if any(not M.toward(kp, r["truth_q"]) for kp in x["keeps"])) / len(ps), 4),
            "kept_first_toward": round(sum(1 for r, x in ps if x["first"] and x["first"]["kept"]
                                           and M.toward({"from": M.INCUMBENT, "to": x["first"]["q_to"]}, r["truth_q"]))
                                       / len(ps), 4),
            "first_err_median": (round(statistics.median(errs), 4) if errs else None),
            "latency_median": (statistics.median(lats) if lats else None),
        }
    out["_world"] = {"truth_q_median": statistics.median(r["truth_q"] for r in rs),
                     "checks_ok": all(r["prefix_ok"] and r["occasion_ok"] and r["window_ok"] for r in rs)}
    return out


def admissible(s, rule) -> dict:
    u, st, m = s["unchanged"][rule], s["stale"][rule], s["material"][rule]
    return {"ratchet_unchanged": u["ratchet"] <= M.RATCHET_BAND,
            "ratchet_stale": st["ratchet"] <= M.RATCHET_BAND,
            "power_material": m["kept_first_toward"] >= M.POWER_FLOOR,
            "no_more_false_arms_than_A": u["arms_mean"] <= s["unchanged"]["A"]["arms_mean"]}


def run(seed_base: int, worlds: int, procs: int):
    jobs = [(k, seed_base * 100000 + i) for k in M.WORLD_KINDS for i in range(worlds)]
    with mp.Pool(procs) as pool:
        rows = pool.map(one_world, jobs, chunksize=1)
    s = {k: summarise(rows, k) for k in M.WORLD_KINDS}
    return s, {r: admissible(s, r) for r in RULES}


def choose(per_seed) -> dict:
    """The §0 decision rule, applied across every seed."""
    ok = [r for r in RULES if all(all(per_seed[sd]["admissible"][r].values()) for sd in per_seed)]
    if not ok:
        return {"chosen": None, "admissible": [], "why": "no rule admissible on every seed: RED"}
    if ok == ["A"]:
        return {"chosen": "A", "admissible": ok, "why": "only HEAD's rule is admissible; nothing changes"}
    late = {r: max(per_seed[sd]["summary"]["stale"][r]["after_absorb"] for sd in per_seed) for r in ok}
    arms = {r: max(per_seed[sd]["summary"]["stale"][r]["arms_mean"] for sd in per_seed) for r in ok}
    order = {"B": 0, "C": 1, "E": 2, "A": 3}
    pick = min(ok, key=lambda r: (late[r], arms[r], order[r]))
    return {"chosen": pick, "admissible": ok, "stale_after_absorb_worst_seed": late,
            "stale_arms_worst_seed": arms,
            "why": "lowest worst-seed after_absorb on stale worlds; ties to fewer stale arms, then B, C, E"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--procs", type=int, default=14)
    ap.add_argument("--run-on", required=True, help="YYYY-MM-DD; the fresh seed is its ordinal")
    ap.add_argument("--seeds", default=None, help="comma list overriding the registered seeds")
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args(argv)
    fresh = dt.date.fromisoformat(args.run_on).toordinal()
    seeds = ([int(x) for x in args.seeds.split(",")] if args.seeds else [7, 11, fresh])
    worlds = 40 if args.quick else M.WORLDS_PER_CELL
    print(f"run-on {args.run_on}; D {D}, W {W}, C {C}, operating {OPERATING}, "
          f"bars {WORLD_BARS}, worlds/cell {worlds}, seeds {seeds}")
    if not M.same_generator_check():
        print("RED: the world generator is not F59's")
        return 1
    per_seed = {}
    for sd in seeds:
        s, adm = run(sd, worlds, args.procs)
        per_seed[sd] = {"summary": s, "admissible": adm}
        print(f"seed {sd}:")
        for kind in M.WORLD_KINDS:
            print(f"  {kind:9s} truth~{s[kind]['_world']['truth_q_median']}  checks {s[kind]['_world']['checks_ok']}")
            for r in RULES:
                x = s[kind][r]
                print(f"    {r}: raised {x['raised_any']:.3f} arms {x['arms_mean']:.3f} late {x['after_absorb']:.3f} ratchet {x['ratchet']:.3f} "
                      f"power {x['kept_first_toward']:.3f} err {x['first_err_median']} lat {x['latency_median']}")
        print(f"  admissible: { {r: all(v.values()) for r, v in adm.items()} }")
    decision = choose(per_seed)
    st = {sd: per_seed[sd]["summary"]["stale"] for sd in per_seed}
    chosen = decision["chosen"]
    verdicts = {
        "checks_ok": all(per_seed[sd]["summary"][k]["_world"]["checks_ok"] for sd in per_seed for k in M.WORLD_KINDS),
        "plant_fires_A_stale_after_absorb": all(st[sd]["A"]["after_absorb"] >= 0.5 for sd in st),
        "chosen_exists": chosen is not None,
        "chosen_quiets_stale_after_absorb": (chosen not in (None, "A") and all(
            st[sd][chosen]["after_absorb"] < st[sd]["A"]["after_absorb"] for sd in st)),
    }
    green = all(verdicts.values())
    print(f"decision: {decision}")
    print(f"verdicts: {verdicts}  -> {'GREEN' if green else 'RED'}")
    rec = {"version": 2, "run_on": args.run_on, "seeds": seeds, "worlds_per_cell": worlds,
           "R24": R24, "constants": {"D": D, "W": W, "C": C, "operating": OPERATING,
                                     "ratchet_band": M.RATCHET_BAND, "power_floor": M.POWER_FLOOR},
           "per_seed": {str(k): v for k, v in per_seed.items()}, "decision": decision,
           "verdicts": verdicts, "gate": "GREEN" if green else "RED"}
    body = json.dumps(rec, indent=1, sort_keys=True)
    print(f"sha1 {hashlib.sha1(body.encode()).hexdigest()[:12]}")
    if not args.quick and not args.no_write:
        held = gate_report.write_record(body + "\n", ARTIFACT)
        print(f"record: {held}")
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
