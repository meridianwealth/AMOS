"""MC gate — F176 / CL-697 condition (b): the basket's NET power after each
member's fixed fee, priced on the cost registry at the member's own notional.
Session A3, 2026-11-17.

    py -3.14 scripts/mc_cl697_basket_net_cost.py                     # fixed seed, full run
    py -3.14 scripts/mc_cl697_basket_net_cost.py --quick             # smoke, writes nothing
    py -3.14 scripts/mc_cl697_basket_net_cost.py --seed 20261118     # fresh seed
    py -3.14 scripts/mc_cl697_basket_net_cost.py --plant-full-notional   # must go RED
    py -3.14 scripts/mc_cl697_basket_net_cost.py --plant-gross           # must go RED

THE RULING (ledger note f5c169cc, Hussain "yes with two conditions",
2026-11-16): CL-697's basket is set at 4 instruments, under two conditions:
(a) the basket is fixed by a stated rule before returns are seen; (b) its net
Sharpe is measured on the cost registry before a size is adopted. This script
is (b). The size 4 came from `mc_cl697_sample_size_basket.py` (WFR reading,
BHY at q 0.05), whose worlds are GROSS: no member pays a fee.

PRE-REGISTRATION — FIXED BEFORE THE FIRST RUN (its sha256 goes on the record
in a commit before any full run)
==========================================================================
WHAT A MEMBER PAYS. A basket is one rule over B instruments at the creation
notional N = `cell_cost.CREATION_NOTIONAL_USD` (USD 5,000, R1: derived from
data in that module), equal weight, so each member trades N/B. Its round trip
c_B is `cell_cost.registry_cost(symbol, notional_usd=N/B)`: the order edge's
own ALL-IN figure (rate + flat fee + impact at that notional). Priced as of
AS_OF = 2026-11-17 on `build_default_registry()`; a per-share schedule (a US
name) is priced at its last cached daily close on or before AS_OF, as T2 and
`intraday_scope` do. An instrument the registry cannot price is left out and
listed. Instruments are grouped by what they ARE (`cell_cost.cost_kind`, a US
listing split from other equities because only US names carry IBKR's
per-share schedule): us_equity, other_equity, fx, commodity, crypto. A
group's c_B is the MEDIAN of its members' c_B (chosen a priori: a basket
drawn from a group pays about its typical member, and a mean is pulled by
one illiquid name).

HOW OFTEN A RULE PAYS IT. The live judge's own cost door computes
    cost_sr = trips_per_bar * bars_per_year * cost / vol_ann
(`scripts/loop_background.py`, the `cost_speed_limit` door's value, in SR a
year). So tau = cost_sr / cost is a cell's SR drag per unit round trip, and
it is READ, not modelled, from every daily (1d) row of the live stores
`bg_failures.jsonl` and `bg_passes.jsonl` (through `live_root`) that carries
both. Quantiles p50 and p90 of tau over those rows are used; n and the sha256
of the sorted values go into the artifact. A member's annual Sharpe NET of
its fee is
    s_net = s - tau * c_B
(the drag is linear in cost at fixed turnover and vol, which is the door's
own formula). Turnover per member is taken equal to the single-name cell's:
the same rule, the same bars.

WORLDS. Exactly `mc_cl697_sample_size_basket`'s: its `_segment_sums`,
`_readings`, `_pvals` and `_batch_passes` are IMPORTED, not copied, so the
worlds, the WFR reading (walk-forward with per-fold refit plus the holdout,
the ruled reading) and the BHY step-up (the ruled control, q 0.05,
`look_ledger.step_up`) are the ones the size 4 came from. A planted edge cell
carries per-member Sharpe s_net; null cells carry 0 (chosen a priori and
CONSERVATIVE for power: a null that also paid fees would read lower and make
BHY's threshold easier for the edges). A config with s_net <= 0 has true pass
0 by construction and is not simulated.

GRID. s (gross, per member) in {0.5, 0.75}; rho in {0.1, 0.2}; B in
{1, 2, 3, 4, 5, 7, 10}; pi in {0.10, 0.02}; tau at p50 and p90; the five
groups. Batch m = 613. Edge cells 300 per config, null cells 6,000 per
(rho, B), batches 200 (the parent's, edge cells 400 -> 300 for run time; the
se of a 0.80 true pass is then about 0.023).

MEASURE. B*_net(group, tau, s, rho, pi) = the smallest B with WFR/BHY true
pass >= 0.80; None if no B <= 10 reaches it (never extrapolated). B*_gross is
the same with every fee zero, computed in the same run on the same worlds.

DECISION RULE, PRE-REGISTERED (per group, read at tau p50, s 0.5, pi 0.10;
p90, s 0.75 and pi 0.02 are reported beside it and decide nothing):
  HOLDS       B*_net <= 4 at both rho: the ruled 4 stands net for the group.
  LARGER      otherwise, where at least one rho reaches 0.80 at some B <= 10:
              the size 4 does not reach 0.80 net at every rho; the net size
              per rho (None where none reaches) goes back as a ruling.
  NOT VIABLE  no B <= 10 at EITHER rho: the basket lane is refused for that
              group at the creation notional; the row says whether a single
              name (B = 1) is also below 0.80 net, i.e. whether it is the fee
              structure or the lane.
Condition (b) is then answered per group, never pooled.

GATES (R24):
  G1 reproduction: B*_gross (WFR/BHY, s 0.5, pi 0.10) equals the parent's
     committed artifact `artifacts/mc_cl697_sample_size_basket.json` within
     one member at each rho. A run that cannot reproduce the gross size
     cannot speak about the net one.
  G2 the fee scales with the order: for every group with a flat-fee
     component (us_equity, other_equity, fx, commodity), median c_B is
     strictly increasing in B. Crypto (rate only) is exempt and must be flat.
  G3 the net arm charges: for every group, s_net < s at B = 1.
PLANTS:
  --plant-full-notional  each member priced at N, not N/B (the CL-765
                         mechanism: today's hold basket charges this way)
                         -> G2 RED.
  --plant-gross          s_net := s (no fee) -> G3 RED.
GREEN: unplanted, G1-G3 hold; exit 0. A plant run that stays GREEN exits 1.
UNMEASURED: no live row carries tau, or the parent artifact is absent ->
exit 2, never GREEN.

WHAT IS NOT CLAIMED. Turnover is the single-name cell's; a basket rule that
trades its members on different bars pays the same fees at different times,
which this does not change. Impact at N/B is the registry's model, not a
measurement. Costs are as of AS_OF; a schedule registered later moves c_B.
The groups' members are the registry's priced instruments, not a basket the
loop would choose (that choice is condition (a)).

Deterministic: seeded numpy Generator; no clock; AS_OF is a literal. Exit 1 on
a plant seen RED or a green-side breach; 0 GREEN; 2 UNMEASURED.
Artifact artifacts/mc_cl697_basket_net_cost.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys
from datetime import date

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from scripts import mc_cl697_sample_size_basket as P  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402
from adaptive_apex.governance.live_root import live_root  # noqa: E402

R24 = {
    "red": ["--plant-full-notional: members priced at the basket's notional (CL-765's mechanism); G2 (fee strictly increasing in B for flat-fee groups) fails -> RED",
            "--plant-gross: s_net := s; G3 (the net arm charges) fails -> RED"],
    "green": ["unplanted: G1 gross size reproduces the parent artifact within one member; G2; G3; exit 0"],
    "same_path": "the parent MC's own world generator, WFR reading and BHY step-up, imported",
    "seeds": {"fixed": [20261117], "fresh": "--seed <run day + 1> on demand"},
}

AS_OF = date(2026, 11, 17)
SHARPES = (0.5, 0.75)
RHOS = P.RHOS
BASKETS = P.BASKETS
PIS = (0.10, 0.02)
GROUPS = ("us_equity", "other_equity", "fx", "commodity", "crypto")
FLAT_FEE_GROUPS = ("us_equity", "other_equity", "fx", "commodity")
TAU_Q = (("p50", 0.50), ("p90", 0.90))
OUT = os.path.join("artifacts", "mc_cl697_basket_net_cost.json")
PARENT = os.path.join("artifacts", "mc_cl697_sample_size_basket.json")


def _group(sym: str, kind: str) -> str:
    if kind == "equity":
        return "us_equity" if sym.endswith(".US") else "other_equity"
    return kind


def member_costs(full_notional: bool = False):
    """{group: {B: median round trip (fraction)}}, the per-instrument table,
    and the instruments the registry cannot price."""
    from adaptive_apex.research import cell_cost as cc
    from adaptive_apex.research import family_scope as fs
    reg = cc._default_registry()
    live = str(live_root(REPO))
    syms = sorted({s.instrument_id for s in reg.schedules})
    n = cc.CREATION_NOTIONAL_USD
    table, unpriced = {}, []
    for s in syms:
        px = None
        if s.endswith(".US"):
            f = os.path.join(live, "data", "cache", s.replace(".", "_") + "_daily.csv")
            if os.path.exists(f):
                c = [v for d, v in fs.read_closes(f) if d <= AS_OF.isoformat()]
                px = c[-1] if c else None
        row = {}
        for b in BASKETS:
            r = cc.registry_cost(s, as_of=AS_OF, registry=reg, share_price_usd=px,
                                 notional_usd=n if full_notional else n / b)
            if not r.priced:
                row = None
                break
            row[b] = r.round_trip
        if row is None:
            unpriced.append(s)
            continue
        table[s] = {"group": _group(s, cc.cost_kind(s, registry=reg)),
                    "share_price": px, "round_trip_bps": {b: v * 1e4 for b, v in row.items()}}
    groups = {}
    for g in GROUPS:
        mem = [t for t in table.values() if t["group"] == g]
        if mem:
            groups[g] = {b: statistics.median(m["round_trip_bps"][b] for m in mem) / 1e4
                         for b in BASKETS}
    return groups, table, unpriced


def read_tau():
    """tau = cost_speed_limit value / charged round trip, every live 1d row."""
    base = os.path.join(str(live_root(REPO)), "data", "loop_state")
    taus = []
    for name in ("bg_failures.jsonl", "bg_passes.jsonl"):
        p = os.path.join(base, name)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("interval") != "1d":
                    continue
                v = ((r.get("g1_door_values") or {}).get("cost_speed_limit") or {}).get("value")
                c = (r.get("cost") or {}).get("round_trip_bps")
                if v is None or not c:
                    continue
                taus.append(float(v) / (float(c) / 1e4))
    taus.sort()
    if not taus:
        return None
    q = {k: float(np.quantile(taus, f)) for k, f in TAU_Q}
    return {"n": len(taus), **q,
            "sha256_sorted": hashlib.sha256(json.dumps([round(t, 9) for t in taus]).encode()).hexdigest()}


def power_table(seed, s_list, n_edge, n_null, n_b):
    """{(s, rho, B, pi): WFR/BHY true pass} for each distinct planted s > 0."""
    rng = np.random.default_rng(seed)
    brng = np.random.default_rng(seed + 1)
    nulls = {(rho, b): P._readings(P._segment_sums(rng, n_null, 0.0, rho, b))["WFR"]
             for rho in RHOS for b in BASKETS}
    out = {}
    for s in sorted(set(s_list)):
        for rho in RHOS:
            for b in BASKETS:
                ed = P._readings(P._segment_sums(rng, n_edge, s, rho, b))["WFR"]
                ep, nr = P._pvals(ed), nulls[(rho, b)]
                npv = P._pvals(nr)
                for pi in PIS:
                    ne = int(round(pi * P.M_BATCH))
                    acc = 0.0
                    for _ in range(n_b):
                        ie = brng.choice(len(ep), ne, replace=False)
                        inn = brng.choice(len(npv), P.M_BATCH - ne, replace=False)
                        p = np.concatenate([ep[ie], npv[inn]])
                        ok = P._batch_passes(p, None, None, None, ed[3], "BHY")
                        acc += ok[:ne].sum() / max(ne, 1)
                    out[(round(s, 6), rho, b, pi)] = acc / n_b
    return out


def _bstar(pw, s_of_b, rho, pi):
    for b in BASKETS:
        s = s_of_b(b)
        if s > 0 and pw[(round(s, 6), rho, b, pi)] >= 0.80:
            return b
    return None


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261117)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plant-full-notional", action="store_true")
    ap.add_argument("--plant-gross", action="store_true")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    planted = a.plant_full_notional or a.plant_gross
    n_edge, n_null, n_b = (80, 650, 30) if a.quick else (300, 6000, 200)

    parent_path = os.path.join(REPO, PARENT)
    tau = read_tau()
    if tau is None or not os.path.exists(parent_path):
        print("UNMEASURED: " + ("no live 1d row carries tau" if tau is None else f"{PARENT} absent"))
        return 2
    with open(parent_path, encoding="utf-8") as fh:
        parent = json.load(fh)["min_basket_for_power_0.80_at_pi_0.10"]
    groups, table, unpriced = member_costs(full_notional=a.plant_full_notional)

    def s_net(g, tq, s, b):
        if a.plant_gross:
            return s
        return s - tau[tq] * groups[g][b]

    s_needed = list(SHARPES)
    for g in groups:
        for tq, _ in TAU_Q:
            for s in SHARPES:
                for b in BASKETS:
                    v = s_net(g, tq, s, b)
                    if v > 0:
                        s_needed.append(v)
    s_needed = [round(v, 6) for v in s_needed]
    pw = power_table(a.seed, s_needed, n_edge, n_null, n_b)

    red = []
    gross = {}
    for rho in RHOS:
        bg = _bstar(pw, lambda b: 0.5, rho, 0.10)
        gross[rho] = bg
        want = parent.get(f"WFR/BHY/rho={rho}/s=0.5")
        if bg is None or want is None or abs(BASKETS.index(bg) - BASKETS.index(want)) > 1:
            red.append(f"G1 gross B* at rho {rho}: {bg} against the parent's {want}")
    for g, cb in groups.items():
        seq = [cb[b] for b in BASKETS]
        if g in FLAT_FEE_GROUPS and not all(x < y for x, y in zip(seq, seq[1:])):
            red.append(f"G2 {g}: median round trip not strictly increasing in B: "
                       + ", ".join(f"{x * 1e4:.1f}" for x in seq))
        if g == "crypto" and len(set(round(x, 12) for x in seq)) != 1:
            red.append(f"G2 crypto: a rate-only fee moved with B: {seq}")
        if not s_net(g, "p50", 0.5, 1) < 0.5:
            red.append(f"G3 {g}: s_net at B=1 is not below gross ({s_net(g, 'p50', 0.5, 1):.3f})")

    verdicts, grid = {}, {}
    for g in groups:
        for tq, _ in TAU_Q:
            for s in SHARPES:
                for pi in PIS:
                    for rho in RHOS:
                        grid[f"{g}/tau={tq}/s={s}/pi={pi}/rho={rho}"] = {
                            "b_star_net": _bstar(pw, lambda b: s_net(g, tq, s, b), rho, pi),
                            "s_net_by_B": {b: round(s_net(g, tq, s, b), 4) for b in BASKETS}}
        bs = [grid[f"{g}/tau=p50/s=0.5/pi=0.1/rho={rho}"]["b_star_net"] for rho in RHOS]
        if all(b is not None and b <= 4 for b in bs):
            v = "HOLDS"
        elif all(b is None for b in bs):
            v = "NOT VIABLE"
        else:
            v = "LARGER"
        single = [pw.get((round(s_net(g, "p50", 0.5, 1), 6), rho, 1, 0.10), 0.0)
                  if s_net(g, "p50", 0.5, 1) > 0 else 0.0 for rho in RHOS]
        verdicts[g] = {"verdict": v, "b_star_net_rho": dict(zip(RHOS, bs)),
                       "single_name_true_pass": dict(zip(RHOS, single))}

    with open(os.path.abspath(__file__), "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    art = {"script_sha256": sha, "seed": a.seed, "quick": a.quick, "as_of": AS_OF.isoformat(),
           "plants": {"full_notional": a.plant_full_notional, "gross": a.plant_gross},
           "n_edge": n_edge, "n_null": n_null, "n_batches": n_b, "tau": tau,
           "group_median_round_trip_bps": {g: {b: round(v * 1e4, 4) for b, v in cb.items()}
                                           for g, cb in groups.items()},
           "instruments": table, "unpriced": unpriced, "gross_b_star": gross,
           "verdicts": verdicts, "grid": grid,
           "power": {f"s={k[0]}/rho={k[1]}/B={k[2]}/pi={k[3]}": v for k, v in pw.items()},
           "red": red, "R24": R24}
    if a.artifact or not (planted or a.quick):
        write_record(json.dumps(art, indent=1), a.artifact or OUT)

    print(f"tau (SR/yr per unit round trip), n={tau['n']}: p50 {tau['p50']:.2f}  p90 {tau['p90']:.2f}")
    print("group median round trip per member, bps, B = " + " ".join(str(b) for b in BASKETS))
    for g, cb in groups.items():
        print(f"  {g:13s} " + " ".join(f"{cb[b] * 1e4:7.1f}" for b in BASKETS))
    print(f"unpriced: {unpriced}")
    print(f"gross B* (WFR/BHY, s 0.5, pi 0.10): {gross}  parent: "
          f"{ {rho: parent.get(f'WFR/BHY/rho={rho}/s=0.5') for rho in RHOS} }")
    print("verdict per group (tau p50, s 0.5, pi 0.10):")
    for g, v in verdicts.items():
        print(f"  {g:13s} {v['verdict']:10s} B*_net {v['b_star_net_rho']}  single-name true pass {v['single_name_true_pass']}")
    print("reported beside (decides nothing): B*_net at tau p90 / s 0.75 / pi 0.02:")
    for g in groups:
        bits = []
        for key in ("tau=p90/s=0.5/pi=0.1", "tau=p50/s=0.75/pi=0.1", "tau=p50/s=0.5/pi=0.02"):
            bits.append(key + " " + str([grid[f"{g}/{key}/rho={rho}"]["b_star_net"] for rho in RHOS]))
        print(f"  {g:13s} " + "; ".join(bits))
    if red:
        print(("RED (plant seen): " if planted else "RED: ") + f"{len(red)} breach(es)")
        for x in red[:12]:
            print("  " + x)
        return 1
    print("GREEN" + (" — PLANT NOT SEEN" if planted else ""))
    return 1 if planted else 0


if __name__ == "__main__":
    sys.exit(main())
