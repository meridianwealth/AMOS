"""MC gate for F170 / CL-687 — a shadow promotion APPLIED at the next cadence
tick, and how long it should hold. Pre-registration: section 0 of
`research/R-F170-shadow-promotion-applied.md`; every policy, world and
decision rule here is copied from it.

POLICIES (the tenure of an applied promotion; the spec is silent on it):
  none      the pre-fix allocator: the promotion is ledgered, never applied
            (the PLANT: it must read applied share 0 and be RED)
  one_tick  AS BUILT: applied at the next allocating tick, then the index
            governs again (the spec's "existing behaviour stands")
  mvt_hold  holds while its yield stays ABOVE the fabric-wide pooled yield
            (spec leaving_rule, P-R3; `attention_index.mvt_should_leave`)
  rechallenge_hold
            holds while its yield still beats the weakest index-focused
            patch by the pre-registered margin (the entry test, re-run)

WORLDS (each a fabric of P patches mirroring `scripts/run_prospecting.py`'s
evidence fold: looks = this tick's sentinel looks + the creation loop's
cumulative attempts, finds = this tick's anomaly flags + cumulative hits,
trials_in_cluster = cumulative attempts):
  healthy   presence hit rates h ~ Beta(6, 4) (live pooled yield 0.71),
            each patch arriving with 10-2,000 attempts (log-uniform) drawn at
            its own h; nothing planted
  crowded   healthy + 3 RICH patches (h = 0.85) whose index a measured
            crowding of 0.9 crushes (the plant the allocator tests use)
  depleted  healthy + 3 RICH patches (h = 0.85) arriving with 1,500 prior
            trials (live forex/global/majors: depletion 0.014)

The `none` and `one_tick` legs run the SHIPPED allocator
(`focus_allocator.allocate_attention` on a real FabricLedger) on the first
worlds of every kind and every seed, and the mirror must equal it tick for
tick; the holding policies cannot be shipped-path (they are not built).

Run:  py -3.14 scripts/mc_f170_promotion_tenure.py --run-on YYYY-MM-DD
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import multiprocessing as mp
import pathlib
import random
import statistics
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.prospecting import focus_allocator as FA  # noqa: E402
from adaptive_apex.prospecting.attention_index import (  # noqa: E402
    PatchEvidence, attention_index, mvt_should_leave)

ARTIFACT = REPO / "artifacts" / "mc_f170_promotion_tenure.json"

R24 = {
    "red": ["none: the pre-fix allocator; the next focus is the index's alone -> applied share below 1.0 on every kind is RED (live: 0 of 23)"],
    "green": ["one_tick (the build): applied share 1.0 on every kind, mirror equals the shipped allocator on every shipped-path tick, captured hits >= none's - 2% on healthy"],
    "same_path": "every policy reads the identical world draws (sentinel anomalies and creation hits are pre-drawn per patch per tick)",
    "seeds": {"fixed": [7, 11], "fresh": "the run day's ordinal (date.toordinal())"},
}

POLICIES = ("none", "one_tick", "mvt_hold", "rechallenge_hold")
KINDS = ("healthy", "crowded", "depleted")
P, K, T = 30, 8, 90           # a priori: live fabric 43 patches, k 8, 94 ticks
ATTEMPTS = 1                  # calibrated: live focus churn (19 set changes in 94 ticks)
RICH_H, N_RICH = 0.85, 3
HISTORY = (10, 2000)          # log-uniform; live trials 39 (EU/staples) to ~1,700 (forex)
PRIOR_TRIALS = 1500           # live forex/global/majors (depletion 0.014)
MATERIAL = 0.05               # pre-registered materiality for a tenure ruling
NO_LOSS = 0.02                # pre-registered: the build loses < 2% vs none


def _tick_id(t):
    return (dt.date(2026, 1, 1) + dt.timedelta(days=t)).isoformat()


def _world(kind, rng):
    pats = [f"p{i:02d}" for i in range(P)]
    w = {"pats": pats, "n": {}, "a": {}, "h": {}, "crowd": {}, "prior": {},
         "sent": {}, "hit": {}}
    for i, p in enumerate(pats):
        w["n"][p] = rng.randint(1, 6)
        w["a"][p] = rng.uniform(0.3, 0.8)
        w["h"][p] = rng.betavariate(6, 4)
        w["crowd"][p] = None
        w["prior"][p] = int(math.exp(rng.uniform(math.log(HISTORY[0]), math.log(HISTORY[1]))))
        if kind != "healthy" and i >= P - N_RICH:
            w["h"][p] = RICH_H
            if kind == "crowded":
                w["crowd"][p] = 0.9
            else:
                w["prior"][p] = PRIOR_TRIALS
    for p in pats:
        w["prior_h"] = w.get("prior_h", {})
        w["prior_h"][p] = sum(rng.random() < w["h"][p] for _ in range(w["prior"][p]))
    for p in pats:  # pre-drawn so every policy reads the same world
        w["sent"][p] = [sum(rng.random() < w["a"][p] for _ in range(w["n"][p]))
                        for _ in range(T)]
        w["hit"][p] = [sum(rng.random() < w["h"][p] for _ in range(ATTEMPTS))
                       for _ in range(T)]
    return w


def _evidence(w, t, cum_a, cum_h):
    out = []
    for p in w["pats"]:
        looks = w["n"][p] + cum_a[p] + w["prior"][p]
        out.append(PatchEvidence(
            patch_id=p, looks=looks,
            finds=float(w["sent"][p][t] + cum_h[p] + w["prior_h"][p]),
            spend=float(looks), trials_in_cluster=cum_a[p] + w["prior"][p],
            crowding=w["crowd"][p],
            # CL-718 (ledger note 13089836, built f78a2f37): comparator d reads judged
            # passes per attempt; here a creation hit is the pass, an attempt the attempt
            passes=cum_h[p] + w["prior_h"][p], pass_attempts=cum_a[p] + w["prior"][p]))
    return out


def _yield(ev):
    return ev.finds / ev.spend if ev.spend > 0 else 0.0


def _mirror(policy, evidence, tick, pending, holders):
    """The allocator's steps 2-3 for one tick, under one tenure policy."""
    tf = sum(e.finds for e in evidence)
    ts = sum(e.spend for e in evidence)
    pool = tf / ts if ts > 0 else 0.0
    wl = max(2, sum(e.looks for e in evidence))
    idx = [(e, attention_index(e, pool_yield_per_cost=pool, window_looks=wl).value)
           for e in evidence]
    idx.sort(key=lambda t: -t[1])  # stable, as the allocator's sort
    by = {e.patch_id: (e, v) for e, v in idx}
    focus = idx[:K]
    index_only = {e.patch_id for e, _ in focus}
    applied = None
    if pending is not None and policy != "none":
        pr, dp = pending
        fid = [e.patch_id for e, _ in focus]
        if pr not in fid and pr in by:
            victim = dp if dp in fid else fid[-1]
            focus[fid.index(victim)] = by[pr]
            applied = pr
    new_holders = set()
    if policy in ("mvt_hold", "rechallenge_hold"):
        if applied:
            holders = set(holders) | {applied}
        weakest_index = min((by[p][0] for p in index_only),
                            key=lambda e: by[e.patch_id][1])
        for h in sorted(holders):
            if h not in by:
                continue
            e = by[h][0]
            keep = (not mvt_should_leave(patch_marginal_yield_per_cost=_yield(e),
                                         fabric_average_yield_per_cost=pool)
                    if policy == "mvt_hold" else
                    _yield(e) > _yield(weakest_index) * (1 + FA.SHADOW_MARGIN))
            if keep:
                new_holders.add(h)
        new_holders = set(sorted(new_holders)[:K - 1])  # keep one index slot
        fid = [e.patch_id for e, _ in focus]
        for h in sorted(new_holders):
            if h in fid:
                continue
            for j in range(len(focus) - 1, -1, -1):  # weakest non-holder slot
                if fid[j] not in new_holders:
                    focus[j] = by[h]
                    fid[j] = h
                    break
    rest = [t for t in idx if t[0].patch_id not in {e.patch_id for e, _ in focus}]
    promoted = None
    if rest:
        n_shadow = max(1, int(FA.SHADOW_SLICE * len(focus)))
        rs = sorted(rest, key=lambda t: t[0].patch_id)
        off = sum(ord(c) for c in tick) % len(rs)
        chosen = [rs[(off + i) % len(rs)] for i in range(min(n_shadow, len(rs)))]
        weakest = focus[-1][0]
        rates = FA.class_pass_rates(evidence)
        for e, _ in chosen:
            if FA._d_verdict(e, weakest, rates)[0]:  # CL-718: d decides, as shipped
                promoted = (e.patch_id, weakest.patch_id)
                break
    return [e.patch_id for e, _ in focus], promoted, applied, new_holders


def _run(kind, seed, wi, policy, shipped):
    rng = random.Random(f"{kind}|{seed}|{wi}")
    w = _world(kind, rng)
    cum_a = {p: 0 for p in w["pats"]}
    cum_h = {p: 0 for p in w["pats"]}
    pending, holders, prev = None, set(), None
    promos = applied_next = 0
    hits = oracle = churn = 0
    depl = slots = 0
    mismatch = 0
    led = gov = None
    tmp = None
    if shipped:
        from adaptive_apex.prospecting.budget_governor import BudgetGovernor, Envelope
        from adaptive_apex.prospecting.fabric_ledger import BUDGET_TYPES, FabricLedger
        tmp = tempfile.TemporaryDirectory()
        led = FabricLedger(pathlib.Path(tmp.name) / "fabric.jsonl")
        gov = BudgetGovernor(Envelope.load(REPO / "data" / "prospecting" / "envelope_phase1.json"))
        zero = {k: 0.0 for k in BUDGET_TYPES}
    top_true = sorted(w["pats"], key=lambda p: -w["h"][p])[:K]
    for t in range(T):
        tick = _tick_id(t)
        ev = _evidence(w, t, cum_a, cum_h)
        focus, promoted, applied, holders = _mirror(policy, ev, tick, pending, holders)
        if shipped:
            real_pending = FA.pending_promotion
            if policy == "none":
                FA.pending_promotion = lambda _p: None
            try:
                res = FA.allocate_attention(
                    evidence=ev, governor=gov, spend_so_far=dict(zero), ledger=led,
                    on=tick, tick_id=tick, top_k=K,
                    rotation_seed=sum(ord(c) for c in tick))
            finally:
                FA.pending_promotion = real_pending
            mismatch += (list(res.focus) != focus
                         or (res.promoted, res.displaced) != (promoted or (None, None)))
        if pending is not None:
            promos += 1  # a promotion with a later tick, as the live measure
            applied_next += pending[0] in focus
        pending = promoted
        if prev is not None:
            churn += len(set(focus) - set(prev))
        prev = focus
        for p in focus:
            cum_a[p] += ATTEMPTS
            cum_h[p] += w["hit"][p][t]
            hits += w["hit"][p][t]
            slots += 1
            depl += (cum_a[p] + w["prior"][p]) >= 24 * 19  # depletion <= 0.05
        oracle += sum(w["hit"][p][t] for p in top_true)
    if tmp is not None:
        tmp.cleanup()
    return {"promos": promos, "applied_next": applied_next, "hits": hits,
            "oracle": oracle, "churn": churn / (T - 1), "depleted_share": depl / slots,
            "mismatch": mismatch, "shipped": shipped}


def _job(a):
    return a, _run(*a)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--worlds", type=int, default=60)
    ap.add_argument("--shipped", type=int, default=2, help="shipped-path worlds per kind per seed")
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--out", default=str(ARTIFACT))
    args = ap.parse_args(argv)
    fresh = dt.date.fromisoformat(args.run_on).toordinal()
    seeds = args.seeds or [7, 11, fresh]
    jobs = [(k, s, wi, pol, wi < args.shipped and pol in ("none", "one_tick"))
            for k in KINDS for s in seeds for wi in range(args.worlds) for pol in POLICIES]
    with mp.Pool() as pool:
        out = pool.map(_job, jobs, chunksize=4)
    table = {}
    mism = shipped_ticks = 0
    for (k, s, wi, pol, sh), r in out:
        table.setdefault((k, s, pol), []).append(r)
        if sh:
            mism += r["mismatch"]
            shipped_ticks += T
    summary = {}
    for (k, s, pol), rs in sorted(table.items()):
        pr = sum(r["promos"] for r in rs)
        summary[f"{k}|{s}|{pol}"] = {
            "worlds": len(rs),
            "promotions": pr,
            "applied_share": round(sum(r["applied_next"] for r in rs) / pr, 3) if pr else None,
            "hits_over_oracle": round(sum(r["hits"] for r in rs) / sum(r["oracle"] for r in rs), 4),
            "churn_per_tick": round(statistics.mean(r["churn"] for r in rs), 3),
            "depleted_share": round(statistics.mean(r["depleted_share"] for r in rs), 3),
        }
    verdict = {}
    for k in KINDS:
        for s in seeds:
            g = lambda pol: summary[f"{k}|{s}|{pol}"]
            none, one = g("none"), g("one_tick")
            v = {
                "plant_none_red": none["applied_share"] is not None and none["applied_share"] < 1.0,
                "build_applies_all": one["applied_share"] in (1.0, None),
                "build_no_loss": one["hits_over_oracle"] >= none["hits_over_oracle"] - NO_LOSS
                if k == "healthy" else True,
                "tenure_material": {pol: round(g(pol)["hits_over_oracle"] - one["hits_over_oracle"], 4)
                                    for pol in ("mvt_hold", "rechallenge_hold")},
            }
            verdict[f"{k}|{s}"] = v
    green = (mism == 0 and all(v["plant_none_red"] and v["build_applies_all"] and v["build_no_loss"]
                               for v in verdict.values()))
    body = json.dumps({"gate": "mc_f170_promotion_tenure", "run_on": args.run_on,
                       "R24": R24, "seeds": seeds, "worlds_per_kind": args.worlds,
                       "constants": {"P": P, "K": K, "T": T, "ATTEMPTS": ATTEMPTS,
                                     "RICH_H": RICH_H, "N_RICH": N_RICH,
                                     "PRIOR_TRIALS": PRIOR_TRIALS, "MATERIAL": MATERIAL,
                                     "NO_LOSS": NO_LOSS},
                       "shipped_path": {"ticks": shipped_ticks, "mismatches": mism},
                       "summary": summary, "verdict": verdict,
                       "result": "GREEN" if green else "RED"}, indent=1, sort_keys=True)
    held = gate_report.write_record(body, args.out)
    print(f"shipped-path ticks {shipped_ticks}, mismatches {mism}")
    for key, row in summary.items():
        print(key, row)
    for key, v in verdict.items():
        print(key, v)
    print("RESULT", "GREEN" if green else "RED", "->", held)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
