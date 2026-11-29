"""MC gate — F176 / CL-697: the REPLACEMENT basket size, decided per asset group
by the smallest edge each option makes findable, net of each member's fee.
Session A3, 2026-11-17. Step 4 of four (steps 1-3: the dated addition of
2026-11-17 in research/R-CL697-sample-size-and-basket.md, commit a01aeb27).

    py -3.14 scripts/mc_cl697_basket_size_decide.py --prereg SHA            # fixed seed, full
    py -3.14 scripts/mc_cl697_basket_size_decide.py --prereg SHA --seed 20261118 --artifact X
    py -3.14 scripts/mc_cl697_basket_size_decide.py --quick                 # smoke, writes nothing
    py -3.14 scripts/mc_cl697_basket_size_decide.py --plant-full-notional   # must go RED
    py -3.14 scripts/mc_cl697_basket_size_decide.py --plant-untradeable     # must go RED

WHY. Condition (b) (`mc_cl697_basket_net_cost.py`, 9a1af1a0) found the ruled
4 does not survive fees at gross s 0.5. A replacement chosen on one s arm is
a choice of that s; this run decides on a quantity that needs no chosen s.

PRE-REGISTRATION — FIXED BEFORE THE FIRST RUN, smoke included. A full run
REFUSES without `--prereg <commit>` and writes it into the artifact.
=========================================================================
OPTIONS, PER GROUP, BOUNDED BY WHAT IS TRADEABLE (step 1's breaks):
  us_equity     B in {1, 2, 3, 4, 5, 7, 10}       (29 priced US names)
  fx            B in {1, 2}                        (EURUSD, CHFZAR; CHFSGD and
                MXNZAR are RESEARCH-ONLY, register G26 / addendum 488)
  commodity     B = 1                              (XAUUSD alone)
  other_equity  B = 1;  crypto B = 1               (their B = 1 net power is
                ~0 at s 0.75 already: step 1)
  A group's member fee is the median over its TRADEABLE priced members of
  `cell_cost.registry_cost` at USD 5,000/B, as of 2026-11-17 (imported:
  `mc_cl697_basket_net_cost.member_costs`), and tau the live judge's own
  cost-door drag per unit round trip at p50 (imported `read_tau`).
RHO, PER GROUP (derived from data, step 1: daily price correlation over five
years, an upper proxy for a rule's return correlation; grade E):
  us_equity  DECIDED at rho 0.3 (measured p50 0.26, p75 0.37), reported at 0.2
  fx         DECIDED at rho 0.1 (measured EURUSD-CHFZAR -0.02; 0.1 is the
             ruling's lower value, kept rather than a measured zero from one
             pair), reported at 0.0
  B = 1 groups: rho 0.1 (it changes only the tails at B = 1)
THE QUANTITY. MDS80 = the smallest GROSS per-member annual Sharpe s on the
grid {0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.2} at which the ruled reading and
control (WFR, BHY q 0.05; the parent's code, imported) reach true pass >=
0.80 at pi 0.10, net: s_net = s - tau_p50 * c_B. None if no s <= 1.2.
DECISION RULE, PER GROUP:
  the chosen B is the option with the smallest MDS80 at the DECIDING rho; a
  tie on the grid goes to the SMALLER B (fewer fees, fewer trials to fix by
  condition (a)). If every option is None, the group gets NO basket and the
  row says no option finds an edge of s <= 1.2.
  Reported beside, deciding nothing: MDS80 at the other rho; at pi 0.02;
  and the LARGER-NOTIONAL arm (each member at USD 5,000, so c_1 for every B),
  which leaves the ratified new-cell band and cannot be chosen here.
GATES (R24):
  G1 diversification is free when fees are zero: for us_equity at rho 0.3 the
     no-fee MDS80 is non-increasing in B, within one grid step.
  G2 the fee scales with the order: us_equity and fx median c_B strictly
     increasing in B.
  G3 the option set is the tradeable one: fx has exactly 2 tradeable members
     and no option exceeds a group's tradeable count.
PLANTS:
  --plant-full-notional  members priced at USD 5,000 whatever B -> G2 RED.
  --plant-untradeable    the research-only crosses are admitted and fx is
                         offered B up to 4 -> G3 RED.
GREEN: unplanted, G1-G3 hold; exit 0. A plant run that stays GREEN exits 1.
UNMEASURED (exit 2): no live tau, or the registry prices no tradeable member.
Edge cells 300 per config, null cells 6,000 per (rho, B), batches 200.

WHAT IS NOT CLAIMED: everything the parent and the net-cost run do not
claim; price correlation stands in for rule-return correlation; the grid's
step (0.1, then 0.2) bounds MDS80's resolution.

Deterministic: seeded; no clock. Exit 1 RED, 0 GREEN, 2 UNMEASURED.
Artifact artifacts/mc_cl697_basket_size_decide.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from scripts import mc_cl697_sample_size_basket as P  # noqa: E402
from scripts import mc_cl697_basket_net_cost as NC  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["--plant-full-notional: members priced at USD 5,000 whatever B; G2 -> RED",
            "--plant-untradeable: research-only crosses admitted, fx offered B up to 4; G3 -> RED"],
    "green": ["unplanted: G1 no-fee MDS80 non-increasing in B (one grid step); G2; G3; exit 0"],
    "same_path": "the parent's worlds, WFR reading and BHY step-up, and the net-cost run's registry pricing and tau, imported",
    "seeds": {"fixed": [20261117], "fresh": "--seed 20261118"},
}

RESEARCH_ONLY = ("CHFSGD.FOREX", "MXNZAR.FOREX")       # register G26, addendum 488
S_GRID = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.2)
OPTIONS = {"us_equity": (1, 2, 3, 4, 5, 7, 10), "fx": (1, 2),
           "commodity": (1,), "other_equity": (1,), "crypto": (1,)}
RHO = {"us_equity": (0.3, 0.2), "fx": (0.1, 0.0), "commodity": (0.1,),
       "other_equity": (0.1,), "crypto": (0.1,)}          # (deciding, reported)
PIS = (0.10, 0.02)
OUT = os.path.join("artifacts", "mc_cl697_basket_size_decide.json")


def group_fees(full_notional, untradeable):
    _, table, unpriced = NC.member_costs(full_notional=full_notional)
    fees, counts = {}, {}
    for g in OPTIONS:
        mem = [s for s, t in table.items() if t["group"] == g
               and (untradeable or s not in RESEARCH_ONLY)]
        counts[g] = len(mem)
        if mem:
            fees[g] = {b: statistics.median(table[s]["round_trip_bps"][b] for s in mem) / 1e4
                       for b in P.BASKETS}
    return fees, counts, unpriced


class Power:
    """WFR/BHY true pass at (s, rho, B, pi), simulated on demand, cached."""

    def __init__(self, seed, n_edge, n_null, n_b):
        self.rng = np.random.default_rng(seed)
        self.brng = np.random.default_rng(seed + 1)
        self.n_edge, self.n_null, self.n_b = n_edge, n_null, n_b
        self.nulls, self.cache = {}, {}

    def __call__(self, s, rho, b, pi):
        if s <= 0:
            return 0.0
        key = (round(s, 6), rho, b)
        if key not in self.cache:
            if (rho, b) not in self.nulls:
                self.nulls[(rho, b)] = P._pvals(P._readings(
                    P._segment_sums(self.rng, self.n_null, 0.0, rho, b))["WFR"])
            ed = P._readings(P._segment_sums(self.rng, self.n_edge, s, rho, b))["WFR"]
            ep, npv = P._pvals(ed), self.nulls[(rho, b)]
            res = {}
            for p_i in PIS:
                ne = int(round(p_i * P.M_BATCH))
                acc = 0.0
                for _ in range(self.n_b):
                    ie = self.brng.choice(len(ep), ne, replace=False)
                    inn = self.brng.choice(len(npv), P.M_BATCH - ne, replace=False)
                    ok = P._batch_passes(np.concatenate([ep[ie], npv[inn]]),
                                         None, None, None, ed[3], "BHY")
                    acc += ok[:ne].sum() / max(ne, 1)
                res[p_i] = acc / self.n_b
            self.cache[key] = res
        return self.cache[key][pi]


def mds80(pw, fee_of_b, tau, rho, b, pi):
    for s in S_GRID:
        if pw(s - tau * fee_of_b(b), rho, b, pi) >= 0.80:
            return s
    return None


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261117)
    ap.add_argument("--prereg", default=None)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plant-full-notional", action="store_true")
    ap.add_argument("--plant-untradeable", action="store_true")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    planted = a.plant_full_notional or a.plant_untradeable
    if not (a.quick or planted) and not a.prereg:
        print("REFUSED: a full run names its pre-registration commit with --prereg")
        return 2
    n_edge, n_null, n_b = (80, 650, 30) if a.quick else (300, 6000, 200)

    tau = NC.read_tau()
    fees, counts, unpriced = group_fees(a.plant_full_notional, a.plant_untradeable)
    if tau is None or not fees:
        print("UNMEASURED: no live tau or no tradeable priced member")
        return 2
    t = tau["p50"]
    options = dict(OPTIONS)
    if a.plant_untradeable:
        options["fx"] = (1, 2, 3, 4)
    pw = Power(a.seed, n_edge, n_null, n_b)

    red = []
    if counts.get("fx") != 2:
        red.append(f"G3 fx tradeable members {counts.get('fx')} (want 2: EURUSD, CHFZAR)")
    for g, opts in options.items():
        if g in counts and max(opts) > max(counts[g], 1):
            red.append(f"G3 {g}: option B={max(opts)} exceeds its {counts[g]} tradeable members")
    for g in ("us_equity", "fx"):
        seq = [fees[g][b] for b in P.BASKETS]
        if not all(x < y for x, y in zip(seq, seq[1:])):
            red.append(f"G2 {g}: fee not strictly increasing in B: "
                       + ", ".join(f"{x * 1e4:.1f}" for x in seq))
    nofee = [mds80(pw, lambda b: 0.0, t, 0.3, b, 0.10) for b in OPTIONS["us_equity"]]
    for i in range(1, len(nofee)):
        prev, cur = nofee[i - 1], nofee[i]
        if prev is not None and (cur is None or S_GRID.index(cur) > S_GRID.index(prev) + 1):
            red.append(f"G1 us_equity no-fee MDS80 rose with B: {dict(zip(OPTIONS['us_equity'], nofee))}")
            break

    decided, table = {}, {}
    for g, opts in options.items():
        if g not in fees:
            continue
        fee = lambda b, g=g: fees[g][b]
        full = lambda b, g=g: fees[g][1]
        for rho in RHO[g]:
            for pi in PIS:
                table[f"{g}/rho={rho}/pi={pi}"] = {
                    b: {"mds80": mds80(pw, fee, t, rho, b, pi),
                        "mds80_larger_notional": mds80(pw, full, t, rho, b, pi) if pi == 0.10 else None}
                    for b in opts}
        rho_d = RHO[g][0]
        row = table[f"{g}/rho={rho_d}/pi=0.1"]
        found = [(S_GRID.index(v["mds80"]), b) for b, v in row.items() if v["mds80"] is not None]
        decided[g] = ({"basket": min(found)[1], "mds80": S_GRID[min(found)[0]], "rho": rho_d}
                      if found else {"basket": None, "mds80": None, "rho": rho_d,
                                     "why": "no option finds an edge of s <= 1.2"})

    with open(os.path.abspath(__file__), "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    art = {"prereg_commit": a.prereg, "script_sha256": sha, "seed": a.seed, "quick": a.quick,
           "plants": {"full_notional": a.plant_full_notional, "untradeable": a.plant_untradeable},
           "n_edge": n_edge, "n_null": n_null, "n_batches": n_b, "tau": tau,
           "tradeable_counts": counts, "unpriced": unpriced,
           "fee_bps": {g: {b: round(v * 1e4, 4) for b, v in f.items()} for g, f in fees.items()},
           "no_fee_mds80_us_rho0.3": dict(zip(OPTIONS["us_equity"], nofee)),
           "decided": decided, "table": table, "red": red, "R24": R24}
    if not (planted or a.quick):
        write_record(json.dumps(art, indent=1), a.artifact or OUT)

    print(f"prereg {a.prereg}  seed {a.seed}  tau p50 {t:.2f} (n={tau['n']})  tradeable {counts}")
    print(f"G1 no-fee MDS80, us_equity rho 0.3: {dict(zip(OPTIONS['us_equity'], nofee))}")
    for k, row in table.items():
        print(f"  {k:28s} " + "  ".join(
            f"B{b}:{v['mds80']}" + (f"(LN {v['mds80_larger_notional']})" if v['mds80_larger_notional'] is not None else "")
            for b, v in row.items()))
    print("DECIDED (deciding rho, pi 0.10):")
    for g, d in decided.items():
        print(f"  {g:13s} {d}")
    if red:
        print(("RED (plant seen): " if planted else "RED: ") + f"{len(red)} breach(es)")
        for x in red[:12]:
            print("  " + x)
        return 1
    print("GREEN" + (" — PLANT NOT SEEN" if planted else ""))
    return 1 if planted else 0


if __name__ == "__main__":
    sys.exit(main())
