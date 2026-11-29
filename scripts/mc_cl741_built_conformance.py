"""MC gate for the CL-741 BUILD: does the shipped reader give option (c')'s verdict, as ruled, on every night of
the pre-registered worlds?

R-CL741-1 option (c') was RULED by Hussain ("both", ledger note d374390f under addendum 1421) on the record of
`scripts/mc_cl741_undeclared_statistic.py` (committed alone at cc29f8c0, run once 2026-11-20, GREEN on every seed).
That gate built arm c OUTSIDE the reader, from two calls of the pre-build median read. The build moved (c') INTO
`venue_fee_measure.drift_vs_registry`, so that gate cannot be re-run faithfully on the built tree: its arm a is no
longer the median read. This gate is the build's simulation leg (FIX_DRILL step 13). It reuses that gate's worlds,
seeds, truths, scoring helpers and bars UNCHANGED (imported, never copied), and asks two things:

  CONFORMANCE  on every night of every world (the scored kinds, the wide sigmas, the Roll kinds and the zero-spread
               schedule), the shipped reader's status equals the ruled combinator computed here, independently of
               the reader, from the row's median and p90 at the reader's tolerance and 1 bp touch bound: EQUAL if
               both EQUAL, DRIFT if both DRIFT, otherwise STATISTIC_DEPENDENT. Must be 0 mismatches.
  RE-SCORE     the pre-registered criterion C1..C4 with the SHIPPED reader as arm c and the pre-build median read
               (reimplemented here, frozen) as arm a. Must pass on every seed, as it did before the build.
  PLANT, must read RED on every seed: the pre-build median read, scored as arm c, fails conformance (mismatches
               > 0) and its P90/T wrong rate exceeds the bar. If the gate cannot see the old reader, it is blind.

GREEN = conformance 0 and C1..C4 on every seed, and the plant RED. Thresholds are the pre-registered gate's own.
DETERMINISM: seeds 7, 11 and the ordinal of --run-on, as the pre-registered gate. No clock is read.

    py -3.14 scripts/mc_cl741_built_conformance.py --run-on 2026-11-29 [--nights 100]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.execution import cost_registry as CR  # noqa: E402
from adaptive_apex.execution import venue_fee_measure as VF  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "mc_cl741_undeclared_statistic", REPO / "scripts" / "mc_cl741_undeclared_statistic.py")
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)

R24 = {
    "red": ["the pre-build median read of an undeclared point (reimplemented and frozen here), scored as the "
            "built reader: it must fail conformance and the pre-registered P90/T plant"],
    "green": ["venue_fee_measure.drift_vs_registry as shipped, which reads an undeclared point against both the "
              "median and the p90 (R-CL741-1 option (c'), ruled)"],
    "same_path": ("both arms read the same row drawn by the pre-registered gate's own world generator, against "
                  "the shipped default registry's undeclared CHFZAR point and Kraken's zero-spread point"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT = REPO / "artifacts" / "mc_cl741_built_conformance"
TOL = CR.MEASUREMENT_SPREAD_TOLERANCE_REL


def _eq(x, registered):
    """The reader's comparison of ONE statistic, written here independently of it."""
    return abs(x - registered) <= TOL * max(registered, 1e-9) or (registered == 0 and x <= 1.0)


def ruled(row, registered):
    m, p = _eq(row["median_spread_bps"], registered), _eq(row["p90_spread_bps"], registered)
    return "EQUAL" if m and p else "DRIFT" if not (m or p) else "STATISTIC_DEPENDENT"


def median_read(row, registered):
    """The pre-build reader (CL-711's UNDECLARED branch), frozen: the median alone."""
    return "EQUAL" if _eq(row["median_spread_bps"], registered) else "DRIFT"


def run(seed, nights, reg, target, on, truths, arm):
    """Runs the pre-registered gate's own run_seed with its arms bound to (median read, `arm`)."""
    tally = {"nights": 0, "mismatch": 0, "examples": []}

    def read_arms(row, on_, reg_):
        shipped = VF.drift_vs_registry([row], on=on_, registry=reg_)[0]
        assert shipped.get("statistic") == "UNDECLARED", f"the target is not read as undeclared: {shipped}"
        registered = float(shipped["registered_bps"])
        c = shipped["status"] if arm == "shipped" else median_read(row, registered)
        want = ruled(row, registered)
        tally["nights"] += 1
        if c != want:
            tally["mismatch"] += 1
            if len(tally["examples"]) < 3:
                tally["examples"].append({"row": {k: row[k] for k in ("instrument", "median_spread_bps",
                                                                       "p90_spread_bps")},
                                          "got": c, "ruled": want})
        return median_read(row, registered), c

    saved = G.read_arms
    G.read_arms = read_arms
    try:
        cells, _zero = G.run_seed(seed, nights, reg, target, on, truths)
    finally:
        G.read_arms = saved
    return cells, tally


def score(cells, truths):
    def store(k):
        return k[0] in G.KINDS and k[1] in G.SIGMAS_STORE and k[3] >= 17
    c1 = {kd: round(G.wrong(cells, "c", lambda k, kd=kd: store(k) and k[0] == kd), 4) for kd in G.KINDS}
    c2 = {"c": round(G.wrong(cells, "c", store), 4), "a": round(G.wrong(cells, "a", store), 4)}
    c3 = {kd: round(G.share(cells, "c", ("STATISTIC_DEPENDENT",),
                            lambda k, kd=kd: store(k) and k[0] == kd and k[2] == "H"), 4) for kd in G.KINDS}
    c4 = {kd: round(G.share(cells, "c", ("DRIFT",),
                            lambda k, kd=kd: store(k) and k[0] == kd and k[2] in ("S", "N")
                            and truths[(k[0], k[1], k[2])] == "DRIFT"), 4) for kd in G.KINDS}
    p90_t = round(G.wrong(cells, "c", lambda k: store(k) and k[0] == "P90" and k[2] == "T"), 4)
    ok = {"C1": all(v <= G.BAR_WRONG for v in c1.values()), "C2": c2["c"] < c2["a"],
          "C3": all(v <= G.BAR_SILENT for v in c3.values()), "C4": all(v >= G.BAR_CAUGHT for v in c4.values())}
    return {"C1": c1, "C2": c2, "C3": c3, "C4": c4, "c_wrong_P90_T": p90_t, "clauses": ok}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--nights", type=int, default=100)
    a = ap.parse_args(argv)
    on = a.run_on
    seeds = [*R24["seeds"]["fixed"], _dt.date.fromisoformat(on).toordinal()]
    reg = CR.build_default_registry()
    target = G.undeclared_target(reg)
    registered = target.spread_bps
    truths = {}
    for kind in G.KINDS:
        for sigma in (*G.SIGMAS_STORE, *G.SIGMAS_WIDE):
            scale = registered / G.kind_stat(kind, sigma)
            for scen in G.SCENARIOS:
                now = G.population(kind, sigma, scen, scale)
                truths[(kind, sigma, scen)] = "EQUAL" if abs(now - registered) <= TOL * registered else "DRIFT"
    per_seed, green, plant_red = {}, True, True
    for sd in seeds:
        cells, tally = run(sd, a.nights, reg, target, on, truths, "shipped")
        pcells, ptally = run(sd, a.nights, reg, target, on, truths, "median")
        s, p = score(cells, truths), score(pcells, truths)
        seed_green = tally["mismatch"] == 0 and all(s["clauses"].values())
        seed_plant_red = ptally["mismatch"] > 0 and p["c_wrong_P90_T"] > G.BAR_WRONG
        green &= seed_green
        plant_red &= seed_plant_red
        per_seed[str(sd)] = {"shipped": {"conformance": tally, **s},
                             "plant_median_read": {"conformance": ptally, **p},
                             "green": seed_green, "plant_red": seed_plant_red}
    verdict = "GREEN" if green and plant_red else "NOT GREEN"
    res = {"R24": R24, "run_on": on, "seeds": seeds, "nights_per_cell": a.nights,
           "target": f"{target.schedule_id}@{target.version}", "registered_bps": registered, "tolerance_rel": TOL,
           "pre_registered_gate": "scripts/mc_cl741_undeclared_statistic.py (cc29f8c0), imported, unchanged",
           "per_seed": per_seed, "plant_red": plant_red, "verdict": verdict}
    from adaptive_apex.governance import gate_report
    OUT.mkdir(parents=True, exist_ok=True)
    path = gate_report.write_record(json.dumps(res, indent=1, sort_keys=True) + "\n",
                                    str(OUT / f"mc_cl741_built_{on}.json"))
    print(json.dumps({"verdict": verdict, "plant_red": plant_red, "per_seed": {
        k: {"green": v["green"], "plant_red": v["plant_red"],
            "mismatch": v["shipped"]["conformance"]["mismatch"],
            "nights": v["shipped"]["conformance"]["nights"],
            "plant_mismatch": v["plant_median_read"]["conformance"]["mismatch"],
            "clauses": v["shipped"]["clauses"], "C3": v["shipped"]["C3"],
            "plant_P90_T": v["plant_median_read"]["c_wrong_P90_T"]} for k, v in per_seed.items()}}, indent=1))
    print(f"wrote {path.relative_to(REPO).as_posix()}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
