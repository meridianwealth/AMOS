"""MC gate — F176 / CL-697: the US basket SIZE, read at each B's OWN members.
Session A3, 2026-11-17. Step 4 of the redo sent back by Hussain (steps 2-3:
research/R-CL697-sample-size-and-basket.md, commits d8a817d1 and 54b8f83f).

    py -3.14 scripts/mc_cl697_us_basket_size.py --prereg SHA                 # fixed seed
    py -3.14 scripts/mc_cl697_us_basket_size.py --prereg SHA --seed 20261118 --artifact X
    py -3.14 scripts/mc_cl697_us_basket_size.py --quick                      # smoke, writes nothing
    py -3.14 scripts/mc_cl697_us_basket_size.py --plant-one-rho              # must go RED
    py -3.14 scripts/mc_cl697_us_basket_size.py --plant-full-notional        # must go RED

PRE-REGISTRATION — FIXED BEFORE THE FIRST RUN, smoke included. A full run
REFUSES without --prereg and writes it into the artifact.
=========================================================================
OPTIONS. US B in {1, 2, 3, 4, 5, 6, 7, 10}. B's members are condition (a)'s
rule R-a applied at B: the cheapest name per sector at the fixed USD 100
price, then the cheapest overall once the six sectors are used. Order (step
3): AMD LIN COST DE MSFT TJX AAPL AVGO CAT LRCX.
EACH B's INPUTS (derived from data):
  rho_B  the mean pairwise daily price correlation of B's members, from the
         frozen artifacts/mc_cl697_basket_selection_rho10.json (B = 1: 0.1,
         where rho only shapes tails, as the size run).
  fee_B  the median over B's members of `cell_cost.registry_cost` at USD
         5,000/B at each member's own last cached close (as of 2026-11-17).
  tau    the live judge's cost-door drag per unit round trip, p50 (imported
         from mc_cl697_basket_net_cost.read_tau).
QUANTITY. MDS80_B = the smallest gross per-member Sharpe on {0.5, 0.6, 0.7,
0.8, 0.9, 1.0, 1.2} at which WFR + BHY q 0.05 (the parent's code, imported via
mc_cl697_basket_size_decide.Power) reach true pass >= 0.80 at pi 0.10, net:
s - tau * fee_B, in worlds of B members at rho_B.
DECISION RULE. The US size is the B with the smallest MDS80_B; a tie goes to
the smaller B; None everywhere -> no US basket.
REPORTED, DECIDING NOTHING: MDS80 at rho_B + 0.1 (the stress arm: a timing
rule whose returns co-move more than prices); MDS80 at pi 0.02.
GATES (R24):
  G1 the members per B are R-a's order above.
  G2 rho_B as committed in step 3 within 0.002: B2 0.272, B3 0.285, B4 0.269,
     B5 0.289, B6 0.300, B7 0.329, B10 0.342.
  G3 ONE member's fee (AMD's) strictly increasing in B (it is priced at
     N/B). CORRECTED after the first full runs, whose G3 read the set median
     and did not see --plant-full-notional; the decision rule is unchanged.
PLANTS:
  --plant-one-rho        every B read at rho 0.3 (the size run's 8464447c
                         construction) -> G2 RED.
  --plant-full-notional  members priced at USD 5,000 whatever B -> G3 RED.
GREEN: unplanted, G1-G3 hold; exit 0. A plant that stays GREEN exits 1.
Deterministic: seeded; no clock. Exit 1 RED, 0 GREEN, 2 refused/unmeasured.
Artifact artifacts/mc_cl697_us_basket_size.json.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
import statistics
import sys
from datetime import date

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from scripts import mc_cl697_basket_net_cost as NC  # noqa: E402
from scripts import mc_cl697_basket_size_decide as D  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402
from adaptive_apex.governance.live_root import live_root  # noqa: E402

R24 = {"red": ["--plant-one-rho: every B at rho 0.3 (8464447c's construction); G2 -> RED",
               "--plant-full-notional: members priced at USD 5,000 whatever B; G3 -> RED"],
       "green": ["unplanted: G1 members are R-a's; G2 rho per B as measured in step 3; G3 fee rises with B; exit 0"],
       "same_path": "the parent's worlds, WFR and BHY via mc_cl697_basket_size_decide.Power; registry pricing via cell_cost",
       "seeds": {"fixed": [20261117], "fresh": "--seed 20261118"}}

ORDER = ("AMD.US", "LIN.US", "COST.US", "DE.US", "MSFT.US", "TJX.US", "AAPL.US",
         "AVGO.US", "CAT.US", "LRCX.US")
OPTIONS = (1, 2, 3, 4, 5, 6, 7, 10)
RHO_STEP3 = {2: 0.272, 3: 0.285, 4: 0.269, 5: 0.289, 6: 0.300, 7: 0.329, 10: 0.342}
AS_OF = date(2026, 11, 17)
OUT = os.path.join("artifacts", "mc_cl697_us_basket_size.json")


def rho_of(members):
    with open(os.path.join(REPO, "artifacts", "mc_cl697_basket_selection_rho10.json"),
              encoding="utf-8") as fh:
        r = json.load(fh)
    if len(members) < 2:
        return 0.1
    v = [r.get(f"{x}|{y}", r.get(f"{y}|{x}")) for x, y in itertools.combinations(members, 2)]
    return float(np.mean(v))


def fee_of(members, b, full_notional):
    from adaptive_apex.research import cell_cost as cc
    from adaptive_apex.research import family_scope as fs
    reg = cc._default_registry()
    live = str(live_root(REPO))
    out = []
    for s in members:
        f = os.path.join(live, "data", "cache", s.replace(".", "_") + "_daily.csv")
        c = [v for d, v in fs.read_closes(f) if d <= AS_OF.isoformat()]
        n = cc.CREATION_NOTIONAL_USD if full_notional else cc.CREATION_NOTIONAL_USD / b
        r = cc.registry_cost(s, as_of=AS_OF, registry=reg, share_price_usd=c[-1], notional_usd=n)
        if not r.priced:
            return None
        out.append(r.round_trip)
    return statistics.median(out)


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261117)
    ap.add_argument("--prereg", default=None)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plant-one-rho", action="store_true")
    ap.add_argument("--plant-full-notional", action="store_true")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    planted = a.plant_one_rho or a.plant_full_notional
    if not (a.quick or planted) and not a.prereg:
        print("REFUSED: a full run names its pre-registration commit with --prereg")
        return 2
    n_edge, n_null, n_b = (80, 650, 30) if a.quick else (300, 6000, 200)
    tau = NC.read_tau()
    if tau is None:
        print("UNMEASURED: no live tau")
        return 2
    t = tau["p50"]
    rows, red = {}, []
    for b in OPTIONS:
        mem = ORDER[:b]
        rho = 0.3 if a.plant_one_rho else rho_of(mem)
        fee = fee_of(mem, b, a.plant_full_notional)
        if fee is None:
            print(f"UNMEASURED: a member of B={b} is not priced")
            return 2
        rows[b] = {"members": list(mem), "rho": rho, "fee_bps": fee * 1e4}
        if b in RHO_STEP3 and abs(rho - RHO_STEP3[b]) > 0.002:
            red.append(f"G2 B={b}: rho {rho:.3f} is not step 3's {RHO_STEP3[b]}")
    if [r["members"] for r in rows.values()][-1] != list(ORDER):
        red.append("G1 members are not R-a's order")
    # CORRECTED after the first full runs (the plant --plant-full-notional was
    # NOT seen): the SET median rises with B whatever the pricing, because
    # costlier members join. G3 now prices ONE member, ORDER[0], at N/B.
    fees = [fee_of(ORDER[:1], b, a.plant_full_notional) * 1e4 for b in OPTIONS]
    if not all(x < y for x, y in zip(fees, fees[1:])):
        red.append("G3 the first member's fee is not strictly increasing in B: "
                   + ", ".join(f"{x:.1f}" for x in fees))

    pw = D.Power(a.seed, n_edge, n_null, n_b)
    for b, r in rows.items():
        fee = r["fee_bps"] / 1e4
        r["mds80"] = D.mds80(pw, lambda _b: fee, t, r["rho"], b, 0.10)
        r["mds80_pi0.02"] = D.mds80(pw, lambda _b: fee, t, r["rho"], b, 0.02)
        r["mds80_stress_rho+0.1"] = D.mds80(pw, lambda _b: fee, t, min(r["rho"] + 0.1, 0.95), b, 0.10)
    found = [(D.S_GRID.index(r["mds80"]), b) for b, r in rows.items() if r["mds80"] is not None]
    chosen = min(found)[1] if found else None

    with open(os.path.abspath(__file__), "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    art = {"prereg_commit": a.prereg, "script_sha256": sha, "seed": a.seed, "quick": a.quick,
           "plants": {"one_rho": a.plant_one_rho, "full_notional": a.plant_full_notional},
           "n_edge": n_edge, "n_null": n_null, "n_batches": n_b, "tau": tau,
           "rows": {str(b): r for b, r in rows.items()}, "chosen_us_basket": chosen,
           "red": red, "R24": R24}
    if not (a.quick or planted):
        write_record(json.dumps(art, indent=1), a.artifact or OUT)
    print(f"prereg {a.prereg}  seed {a.seed}  tau p50 {t:.2f}")
    for b, r in rows.items():
        print(f"  B={b:2d} rho {r['rho']:.3f} fee {r['fee_bps']:6.2f}  MDS80 {r['mds80']}  "
              f"(pi .02 {r['mds80_pi0.02']}; stress rho+0.1 {r['mds80_stress_rho+0.1']})")
    print(f"CHOSEN US BASKET: {chosen}")
    if red:
        print(("RED (plant seen): " if planted else "RED: ") + f"{len(red)} breach(es)")
        for x in red:
            print("  " + x)
        return 1
    print("GREEN" + (" — PLANT NOT SEEN" if planted else ""))
    return 1 if planted else 0


if __name__ == "__main__":
    sys.exit(main())
