"""MC gate for CL-741: a registered spread whose statistic is UNDECLARED. Which reading is right?

PRE-REGISTERED in research/R-F85-entitlement-and-what-waits-on-it.md section 14 (commit b842dca5), before this
file existed. The arms, worlds, truth, seeds, criterion and plant below are that section's; nothing here may
differ from it, and a threshold is never revisited after a run.

THE QUESTION (R-CL711-1, sent back by Hussain 2026-11-16): `venue_fee_measure.drift_vs_registry` reads an
undeclared point against the sample MEDIAN, labelled. Three options: (a) that, as built; (b) refuse,
NOT_COMPARABLE; (c') read the median AND the p90, a verdict where both agree, STATISTIC_DEPENDENT otherwise.

ARMS, through the SHIPPED `drift_vs_registry` on the SHIPPED default registry, against one shipped undeclared
schedule (CHFZAR at ibkr, registered 1.309 bps, untouched):
  a   the shipped reader on the row as written
  c   the shipped reader twice on the same row, once as written and once with the row's own p90 in the median's
      place; EQUAL if both EQUAL, DRIFT if both DRIFT, otherwise STATISTIC_DEPENDENT
  b   NOT_COMPARABLE on every row, by definition: a constant, no code path

WORLDS: a night's quotes are lognormal, scaled so that the statistic the world SECRETLY gave the point (its KIND)
equals the registered figure on registration day. Kinds scored: MEDIAN, P90, MEAN. Sigma store-shaped 0.06, 0.12,
0.17; wide 0.30, 0.54 (reported only). Scenarios H healthy, S every quote x1.6, N every quote x0.6, T a 30% tail
at x2.2. n in {5, 17, 60}; 100 nights per cell per seed.
TRUTH: the world's own statistic for its kind on tonight's population against the registered figure at the
reader's tolerance. Analytic for H, S, N; 200,000 draws on a fixed seed for T. Never a sample, never a reader.

REPORTED ONLY, never in the criterion: the Roll kinds (the point is 0.71 or 1.54 of the population median), each
arm's DRIFT share on HEALTHY nights; and the zero-spread schedule (Kraken BTC-USD, registered 0.0, healthy median
0.016 bps), worlds H, every quote x100, a 30% tail at x150, each arm's verdict shares.

CRITERION, fixed before running; at n >= 17, on the store-shaped sigmas, on EVERY seed. Wrong = a verdict of
EQUAL or DRIFT that differs from truth; saying nothing is counted separately.
  C1  c's wrong rate <= 0.10 in each kind
  C2  c's wrong rate pooled over the kinds < a's
  C3  on HEALTHY nights c reads STATISTIC_DEPENDENT <= 0.25 of the time in each kind (pooled over the sigmas)
  C4  on S and N where truth is DRIFT, c says DRIFT >= 0.90 of the time in each kind
  PLANT, must read RED on every seed: a on the P90 kind in scenario T has a wrong rate > 0.10
GREEN = C1..C4 and the plant RED. Anything else is NOT GREEN.

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on. No clock is read.

    py -3.14 scripts/mc_cl741_undeclared_statistic.py --run-on 2026-11-20 [--nights 100]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import random
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.execution import cost_registry as CR  # noqa: E402
from adaptive_apex.execution import venue_fee_measure as VF  # noqa: E402
from adaptive_apex.execution.spread_estimate import _nearest_rank  # noqa: E402

R24 = {
    "red": ["arm a, the shipped median read of an undeclared point, on a point that is secretly a p90, in the "
            "tail scenario T: the CL-711 defect in this gate's worlds"],
    "green": ["arm c, the shipped drift_vs_registry read twice (median, then the row's p90) and a verdict given "
              "only where the two agree"],
    "same_path": ("every arm calls venue_fee_measure.drift_vs_registry on the shipped default registry with the "
                  "same row; arm c differs only by a second call with the row's p90 in the median field"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT = REPO / "artifacts" / "mc_cl741_undeclared_statistic"
Z90 = 1.2815515655
KINDS = ("MEDIAN", "P90", "MEAN")
ROLL_KINDS = {"ROLL_LOW": 0.71, "ROLL_HIGH": 1.54}
SIGMAS_STORE = (0.06, 0.12, 0.17)
SIGMAS_WIDE = (0.30, 0.54)
SCENARIOS = ("H", "S", "N", "T")
NS = (5, 17, 60)
TOL = CR.MEASUREMENT_SPREAD_TOLERANCE_REL
ZERO_MEDIAN_BPS = 0.016
ZERO_SIGMA = 0.12
ZERO_SCENARIOS = {"H": (1.0, 0.0, 1.0), "X100": (100.0, 0.0, 1.0), "TAIL150": (1.0, 0.30, 150.0)}
BAR_WRONG, BAR_SILENT, BAR_CAUGHT = 0.10, 0.25, 0.90


def draw(rng, sigma, scen, scale):
    x = scale * math.exp(rng.gauss(0.0, sigma))
    if scen == "S":
        return 1.6 * x
    if scen == "N":
        return 0.6 * x
    if scen == "T" and rng.random() < 0.30:
        return 2.2 * x
    return x


def kind_stat(kind, sigma):
    """The kind's statistic of a unit-scale HEALTHY population (analytic lognormal)."""
    if kind == "MEDIAN":
        return 1.0
    if kind == "P90":
        return math.exp(Z90 * sigma)
    if kind == "MEAN":
        return math.exp(sigma * sigma / 2.0)
    return ROLL_KINDS[kind]                     # a Roll point is a fixed multiple of the median


def population(kind, sigma, scen, scale, seed=20261120, m=200_000):
    """Tonight's population statistic for the kind. Analytic for H, S, N; drawn for T."""
    mult = {"H": 1.0, "S": 1.6, "N": 0.6}.get(scen)
    if mult is not None:
        return scale * mult * kind_stat(kind, sigma)
    rng = random.Random(seed)
    xs = sorted(draw(rng, sigma, "T", scale) for _ in range(m))
    if kind == "MEDIAN":
        return statistics.median(xs)
    if kind == "P90":
        return _nearest_rank(xs, 0.9)
    return sum(xs) / len(xs)


def undeclared_target(reg):
    """One shipped undeclared schedule with a spread: CHFZAR at ibkr. Read, never modified."""
    cands = [s for s in reg.schedules if s.venue == "ibkr" and s.instrument_id.startswith("CHFZAR")
             and not s.spread_statistic and s.spread_bps > 0 and s.effective_to is None]
    assert cands, "the shipped registry has no open undeclared CHFZAR schedule"
    return cands[-1]


def row_of(venue, instrument, source, sp, on):
    return {"run_on": on, "venue": venue, "instrument": instrument, "source": source, "measured": True,
            "median_spread_bps": round(statistics.median(sp), 3),
            "p90_spread_bps": round(_nearest_rank(sp, 0.9), 3), "two_sided": len(sp), "samples": len(sp)}


def read_arms(row, on, reg):
    """arm a and arm c, both through the shipped reader.

    *Dated note, 2026-12-18 (F118 / CL-1095, session A4):* ~~arm a is the shipped reader on the row as
    written~~ - struck. 9a0f7d2c (F85 / CL-741, R-CL741-1 option (c'), as ruled) moved arm c INTO the shipped
    reader, so the row as written now reads c' and the plant arm vanished: the gate read RED on C2 on every
    promotion from 88437fee. The arms keep their pre-registered meaning on the same path: the shipped reader
    gives an undeclared schedule one verdict where the median and the p90 agree, so a row whose p90 is set to
    its own median reads exactly the median alone (arm a, the pre-build reader), and one whose median is set to
    its p90 reads the p90 alone. No old source is compiled and no git is run."""
    a = VF.drift_vs_registry([dict(row, p90_spread_bps=row["median_spread_bps"])], on=on, registry=reg)[0]
    assert a.get("statistic") == "UNDECLARED", f"the target is not read as undeclared: {a}"
    swapped = dict(row, median_spread_bps=row["p90_spread_bps"])
    p = VF.drift_vs_registry([swapped], on=on, registry=reg)[0]
    c = a["status"] if a["status"] == p["status"] else "STATISTIC_DEPENDENT"
    return a["status"], c


def run_seed(seed, nights, reg, target, on, truths):
    rng = random.Random(seed)
    registered = target.spread_bps
    cells = {}
    for kind in (*KINDS, *ROLL_KINDS):
        for sigma in (*SIGMAS_STORE, *SIGMAS_WIDE):
            scale = registered / kind_stat(kind, sigma)
            for scen in SCENARIOS:
                truth = truths.get((kind, sigma, scen))
                for n in NS:
                    c = cells.setdefault((kind, sigma, scen, n), {"n": 0, "truth": truth, "a": {}, "c": {}})
                    for _ in range(nights):
                        sp = sorted(draw(rng, sigma, scen, scale) for _ in range(n))
                        va, vc = read_arms(row_of("ibkr", target.instrument_id, "quote sample", sp, on), on, reg)
                        c["n"] += 1
                        c["a"][va] = c["a"].get(va, 0) + 1
                        c["c"][vc] = c["c"].get(vc, 0) + 1
    zero = {}
    for name, (mult, tail_p, tail_mult) in ZERO_SCENARIOS.items():
        for n in NS:
            z = zero.setdefault((name, n), {"n": 0, "a": {}, "c": {}})
            for _ in range(nights):
                sp = sorted(ZERO_MEDIAN_BPS * mult * math.exp(rng.gauss(0.0, ZERO_SIGMA))
                            * (tail_mult if rng.random() < tail_p else 1.0) for _ in range(n))
                row = row_of("kraken", "BTC-USD", "public Ticker", sp, on)
                va, vc = read_arms(row, on, reg)
                z["n"] += 1
                z["a"][va] = z["a"].get(va, 0) + 1
                z["c"][vc] = z["c"].get(vc, 0) + 1
    return cells, zero


def share(cells, arm, statuses, pred):
    """Share of nights on which `arm` read one of `statuses`, over the cells `pred` admits."""
    tot = sum(c["n"] for k, c in cells.items() if pred(k))
    hit = sum(c[arm].get(s, 0) for k, c in cells.items() if pred(k) for s in statuses)
    return hit / max(tot, 1)


def wrong(cells, arm, pred):
    """A verdict of EQUAL or DRIFT that differs from truth. Saying nothing is not wrong."""
    tot = sum(c["n"] for k, c in cells.items() if pred(k))
    bad = sum(c[arm].get("DRIFT" if c["truth"] == "EQUAL" else "EQUAL", 0) for k, c in cells.items() if pred(k))
    return bad / max(tot, 1)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--nights", type=int, default=100)
    a = ap.parse_args(argv)
    on = a.run_on
    seeds = [*R24["seeds"]["fixed"], _dt.date.fromisoformat(on).toordinal()]
    reg = CR.build_default_registry()
    target = undeclared_target(reg)
    registered = target.spread_bps
    truths = {}
    for kind in KINDS:
        for sigma in (*SIGMAS_STORE, *SIGMAS_WIDE):
            scale = registered / kind_stat(kind, sigma)
            for scen in SCENARIOS:
                now = population(kind, sigma, scen, scale)
                truths[(kind, sigma, scen)] = "EQUAL" if abs(now - registered) <= TOL * registered else "DRIFT"

    def store(k):
        return k[0] in KINDS and k[1] in SIGMAS_STORE and k[3] >= 17

    per_seed, green, plant_red = {}, True, True
    for sd in seeds:
        cells, zero = run_seed(sd, a.nights, reg, target, on, truths)
        c1 = {kd: round(wrong(cells, "c", lambda k, kd=kd: store(k) and k[0] == kd), 4) for kd in KINDS}
        c2 = {"c": round(wrong(cells, "c", store), 4), "a": round(wrong(cells, "a", store), 4)}
        c3 = {kd: round(share(cells, "c", ("STATISTIC_DEPENDENT",),
                              lambda k, kd=kd: store(k) and k[0] == kd and k[2] == "H"), 4) for kd in KINDS}
        c4 = {kd: round(share(cells, "c", ("DRIFT",),
                              lambda k, kd=kd: store(k) and k[0] == kd and k[2] in ("S", "N")
                              and truths[(k[0], k[1], k[2])] == "DRIFT"), 4) for kd in KINDS}
        plant = round(wrong(cells, "a", lambda k: store(k) and k[0] == "P90" and k[2] == "T"), 4)
        ok = {"C1": all(v <= BAR_WRONG for v in c1.values()), "C2": c2["c"] < c2["a"],
              "C3": all(v <= BAR_SILENT for v in c3.values()), "C4": all(v >= BAR_CAUGHT for v in c4.values())}
        green &= all(ok.values())
        plant_red &= plant > BAR_WRONG
        big = lambda k: k[3] >= 17      # noqa: E731
        per_seed[str(sd)] = {
            "C1_c_wrong_by_kind": c1, "C2_wrong_pooled": c2, "C3_c_silent_healthy_by_kind": c3,
            "C4_c_caught_gross_by_kind": c4, "plant_a_wrong_P90_T": plant, "clauses": ok,
            "c_silent_healthy_by_cell": {
                f"{kd}/{sg}": round(share(cells, "c", ("STATISTIC_DEPENDENT",),
                                          lambda k, kd=kd, sg=sg: big(k) and k[0] == kd and k[1] == sg
                                          and k[2] == "H"), 4)
                for kd in KINDS for sg in (*SIGMAS_STORE, *SIGMAS_WIDE)},
            "a_wrong_by_kind_store": {kd: round(wrong(cells, "a", lambda k, kd=kd: store(k) and k[0] == kd), 4)
                                      for kd in KINDS},
            "by_kind_scenario_store": {
                f"{kd}/{sc}": {"truths": sorted({truths[(kd, sg, sc)] for sg in SIGMAS_STORE}),
                               "a": {s: round(share(cells, "a", (s,), lambda k, kd=kd, sc=sc: store(k)
                                                    and k[0] == kd and k[2] == sc), 4)
                                     for s in ("EQUAL", "DRIFT")},
                               "c": {s: round(share(cells, "c", (s,), lambda k, kd=kd, sc=sc: store(k)
                                                    and k[0] == kd and k[2] == sc), 4)
                                     for s in ("EQUAL", "DRIFT", "STATISTIC_DEPENDENT")}}
                for kd in KINDS for sc in SCENARIOS},
            "wide_sigma_reported": {
                f"{kd}/{sg}": {"c_wrong": round(wrong(cells, "c", lambda k, kd=kd, sg=sg: big(k) and k[0] == kd
                                                      and k[1] == sg), 4),
                               "a_wrong": round(wrong(cells, "a", lambda k, kd=kd, sg=sg: big(k) and k[0] == kd
                                                      and k[1] == sg), 4),
                               "c_silent": round(share(cells, "c", ("STATISTIC_DEPENDENT",),
                                                       lambda k, kd=kd, sg=sg: big(k) and k[0] == kd
                                                       and k[1] == sg), 4)}
                for kd in KINDS for sg in SIGMAS_WIDE},
            "roll_reported_healthy_drift_share": {
                rk: {arm: round(share(cells, arm, ("DRIFT",), lambda k, rk=rk: big(k) and k[0] == rk
                                      and k[1] in SIGMAS_STORE and k[2] == "H"), 4) for arm in ("a", "c")}
                for rk in ROLL_KINDS},
            "zero_reported": {f"{nm}/n{n}": {"a": z["a"], "c": z["c"], "nights": z["n"]}
                              for (nm, n), z in sorted(zero.items())},
        }
    verdict = "GREEN" if green and plant_red else "NOT GREEN"
    res = {"R24": R24, "run_on": on, "seeds": seeds, "nights_per_cell": a.nights,
           "target": f"{target.schedule_id}@{target.version}", "registered_bps": registered, "tolerance_rel": TOL,
           "bars": {"wrong": BAR_WRONG, "silent": BAR_SILENT, "caught": BAR_CAUGHT},
           "truths": {f"{k[0]}/{k[1]}/{k[2]}": v for k, v in sorted(truths.items())},
           "arm_b": "NOT_COMPARABLE on every row by definition: wrong 0, silent 1, caught 0",
           "per_seed": per_seed, "plant_red": plant_red, "verdict": verdict}
    from adaptive_apex.governance import gate_report
    OUT.mkdir(parents=True, exist_ok=True)
    path = gate_report.write_record(json.dumps(res, indent=1, sort_keys=True) + "\n",
                                    str(OUT / f"mc_cl741_{on}.json"))
    keys = ("C1_c_wrong_by_kind", "C2_wrong_pooled", "C3_c_silent_healthy_by_kind", "C4_c_caught_gross_by_kind",
            "plant_a_wrong_P90_T", "clauses")
    print(json.dumps({"verdict": verdict, "plant_red": plant_red,
                      "per_seed": {s: {k: v[k] for k in keys} for s, v in per_seed.items()}}, indent=1))
    print(f"wrote {path.relative_to(REPO).as_posix()}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
