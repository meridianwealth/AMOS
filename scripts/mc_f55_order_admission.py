"""F55 / CL-158 — does ONE LIVE ORDER PER CONDITION hold as a property of
admission, night after night, and does it keep a condition's history whole?

    py -3.14 scripts/mc_f55_order_admission.py                 # fixed seed
    py -3.14 scripts/mc_f55_order_admission.py --seed 20261009 # a fresh seed
    py -3.14 scripts/mc_f55_order_admission.py --plant-open-only-act

A simulated store, written by the REAL `WorkOrderQueue` each night: a dated
pile like the one I25 found (some orders BLOCKED), locators flipping between
STALE and FRESH (I24's rule re-opens a BLOCKED order), a construction site
that still files a condition again under a new id, new conditions arriving,
closed conditions filed again, and the fix loop's own rule — a row attaches to
the OLDEST open order of its condition (`fix_loop.checker_step` walks orders
ascending) and its close lands on that one order only.

Four properties, every night, every world:
  P1  at most one LIVE order per condition after each run;
  P2  no fix-loop close lands on a dead order while a twin stays live (the
      split history CL-158 names: "a fix applied to one leaves its twins open");
  P3  the store is append-only — every earlier row byte-identical;
  P4  a condition whose order CLOSED is filed again and the new order STANDS
      (PagerDuty's resolved-then-new-incident; nothing live absorbs it).

Each plant breaks one thing on the same path and must go RED on its property.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import random
import sys
from collections import defaultdict
from typing import Dict, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import work_orders as wo          # noqa: E402

R24 = {
    "red": ["--plant-open-only-act: I25 as built — one act, OPEN predicate, no admission -> RED on P1 (blocked twins re-open)",
            "--plant-live-act-once: one act over the LIVE set, no admission -> RED on P1 (a dated re-filing regrows)",
            "--plant-newest-wins: admission without the standing-absorbs keeper -> RED on P2 (the fix loop's order is superseded under it)",
            "--plant-delete: duplicates dropped from the store instead of superseded -> RED on P3"],
    "green": ["the unplanted run: P1-P4 hold on every night of every world, and the live-store leg supersedes exactly the measured duplicates with no fix-loop row orphaned; exit 0"],
    "same_path": "every arm and plant runs the identical generated worlds through work_orders.WorkOrderQueue and the same simulated fix loop",
    "seeds": {"fixed": [20261008], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_f55_order_admission.json")
#: World sizes and rates — CHOSEN A PRIORI to cover the live shapes, not fitted:
#: up to 9 orders per condition (the live maximum, 2026-10-08), 15% of the pile
#: BLOCKED (90 of 745 at the I25 act = 12%, rounded up), and a re-filing rate of
#: 2% per live condition per night so a 30-night world sees ~0.6 per condition.
WORLDS, NIGHTS, CONDITIONS = 200, 30, 25
P_BLOCKED0, P_BLOCK, P_UNBLOCK = 0.15, 0.05, 0.25
P_REFILE, P_NEW, P_CLOSE, P_REFILE_CLOSED = 0.02, 0.5, 0.08, 0.3
ACT_NIGHT = 0


def _order(oid: str, cond: int, status: str = "OPEN") -> wo.WorkOrder:
    return wo.WorkOrder(order_id=oid, origin_component_no=50,
                        finding_ids=[f"F-{oid[3:13]}-CAP-c{cond}"],
                        lenses=["CAPABILITY"], severity=2.0, money_path=False,
                        locator_commit="h", status=status)


def _row(o: wo.WorkOrder) -> str:
    from dataclasses import asdict
    return json.dumps(asdict(o), sort_keys=True)


def _latest(store: List[str]) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    for line in store:
        r = json.loads(line)
        out[r["order_id"]] = r
    return out


def _old_open_only_plan(latest: Dict[str, dict]):
    """I25's plan as committed (2026-10-03), verbatim in its predicate."""
    by: Dict[tuple, list] = {}
    for r in latest.values():
        if r.get("status") == "OPEN":
            by.setdefault(wo.order_condition(r), []).append(r)
    out = []
    for rows in by.values():
        if len(rows) > 1:
            rows.sort(key=lambda r: r["order_id"])
            out.extend((r, rows[-1]["order_id"]) for r in rows[:-1])
    return out


def world(seed: int, plant: str) -> dict:
    rng = random.Random(seed)
    store: List[str] = []
    stale: Dict[str, bool] = {}
    cond_of: Dict[str, int] = {}
    counter = defaultdict(int)

    def oid_for(day: int) -> str:
        counter[day] += 1
        return f"WO-2026-09-{day + 1:02d}-{counter[day]:04d}"

    # the dated pile I25 met
    for c in range(CONDITIONS):
        for k in range(rng.randint(1, 9)):
            o = _order(oid_for(k), c)
            if rng.random() < P_BLOCKED0:
                o.status = "BLOCKED_STALE_LOCATOR"
                stale[o.order_id] = True
            cond_of[o.order_id] = c
            store.append(_row(o))
    next_cond = CONDITIONS
    rows_fix: Dict[int, str] = {}          # condition -> attached order id
    viol = {"P1": 0, "P2": 0, "P3": 0, "P4": 0}
    p4_checked = 0
    seen = {"superseded": 0, "closes": 0, "keeper_not_attached": 0}
    for night in range(NIGHTS):
        day = 10 + night
        prefix = list(store)
        latest = _latest(store)
        live = {o: r for o, r in latest.items() if r["status"] in wo.LIVE_STATUSES}
        live_conds = {cond_of[o] for o in live}
        closed_conds = {cond_of[o] for o, r in latest.items()
                        if r["status"] == "CLOSED"} - live_conds
        if plant in ("open-only-act", "live-act-once") and night == ACT_NIGHT:
            plan = (_old_open_only_plan(latest) if plant == "open-only-act"
                    else wo.admit_one_per_condition(latest.values()))
            for r, keep in plan:
                store.append(json.dumps({**r, "status": "SUPERSEDED",
                                         "closed_by": wo.superseded_by(keep, "act")},
                                        sort_keys=True))
            latest = _latest(store)
            live = {o: r for o, r in latest.items() if r["status"] in wo.LIVE_STATUSES}
        # locators flip
        for o in live:
            if stale.get(o):
                if rng.random() < P_UNBLOCK:
                    stale[o] = False
            elif rng.random() < P_BLOCK:
                stale[o] = True
        # tonight's filings
        new: List[wo.WorkOrder] = []
        for c in sorted(live_conds):
            if rng.random() < P_REFILE:
                new.append(_order(oid_for(day), c))
        refiled_closed = []
        for c in sorted(closed_conds):
            if rng.random() < P_REFILE_CLOSED:
                new.append(_order(oid_for(day), c))
                refiled_closed.append(new[-1].order_id)
        if rng.random() < P_NEW:
            new.append(_order(oid_for(day), next_cond))
            next_cond += 1
        for o in new:
            cond_of[o.order_id] = int(o.finding_ids[0].rsplit("c", 1)[1])
        new_ids = {o.order_id for o in new}
        standing = [wo.WorkOrder(**{k: v for k, v in r.items()
                                    if k in wo.WorkOrder.__dataclass_fields__})
                    for r in live.values()]
        before = {o.order_id: o.status for o in standing}
        orig_admit = wo.admit_one_per_condition
        if plant in ("open-only-act", "live-act-once", "delete"):
            wo.admit_one_per_condition = lambda *a, **k: []
        try:
            q = wo.WorkOrderQueue(new + standing, head_commit="h",
                                  freshness=lambda o: "STALE" if stale.get(o.order_id) else "FRESH",
                                  filed_tonight=() if plant == "newest-wins" else new_ids)
        finally:
            wo.admit_one_per_condition = orig_admit
        changed = [o for o in q.orders
                   if o.order_id in new_ids or before.get(o.order_id) != o.status]
        seen["superseded"] += len(q.superseded)
        # Bettenburg's progress rule (E): would the order further along — the
        # one a fix-loop row is attached to — have been superseded?
        seen["keeper_not_attached"] += sum(1 for o, _ in q.superseded
                                           if o.order_id in rows_fix.values())
        if plant == "delete":
            dup = {o.order_id for o, _ in orig_admit(q.orders, new_ids)}
            store[:] = [s for s in store if json.loads(s)["order_id"] not in dup]
            changed = [o for o in changed if o.order_id not in dup]
        store.extend(_row(o) for o in changed)
        if store[:len(prefix)] != prefix:
            viol["P3"] += 1
        latest = _latest(store)
        per = defaultdict(int)
        for o, r in latest.items():
            if r["status"] in wo.LIVE_STATUSES:
                per[cond_of[o]] += 1
        if any(v > 1 for v in per.values()):
            viol["P1"] += 1
        for oid in refiled_closed:
            p4_checked += 1
            if latest[oid]["status"] not in wo.LIVE_STATUSES:
                viol["P4"] += 1
        # the fix loop: attach to the OLDEST open order, close onto that one only
        for c in sorted({cond_of[o] for o, r in latest.items() if r["status"] == "OPEN"}):
            if c not in rows_fix:
                rows_fix[c] = sorted(o for o, r in latest.items()
                                     if cond_of[o] == c and r["status"] == "OPEN")[0]
        for c in sorted(rows_fix):
            if rng.random() < P_CLOSE:
                oid = rows_fix.pop(c)
                seen["closes"] += 1
                r = latest[oid]
                twins = [o for o, x in latest.items() if cond_of[o] == c and o != oid
                         and x["status"] in wo.LIVE_STATUSES]
                if r["status"] not in wo.LIVE_STATUSES and twins:
                    viol["P2"] += 1
                store.append(json.dumps({**r, "status": "CLOSED", "closed_by": "fix loop"},
                                        sort_keys=True))
    return {"viol": viol, "p4_checked": p4_checked, "seen": seen}


def live_store_leg(path: str) -> dict:
    """The real store, read only: what admission would supersede, and whether
    any fix-loop row is attached to an order it would supersede."""
    from adaptive_apex.health import fix_loop as fl
    latest: Dict[str, dict] = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    r = json.loads(line)
                    latest[str(r.get("order_id"))] = r
    plan = wo.admit_one_per_condition(latest.values())
    sup = {r["order_id"] for r, _ in plan}
    health = os.path.dirname(path)
    cp, ap = fl.loop_paths(health)
    rows = fl.fold(fl._rows(cp), fl._rows(ap))
    attached = {(r.get("meta") or {}).get("order_id") for r in rows.values()
                if r.get("state") in ("OPEN", "TAKEN", "PROVED_AWAITING_CHECKER")}
    live_after = defaultdict(int)
    for o, r in latest.items():
        if r.get("status") in wo.LIVE_STATUSES and o not in sup:
            live_after[wo.order_condition(r)] += 1
    keep_of = {r["order_id"]: k for r, k in plan}
    sup_rows = {o: r for o, r in latest.items() if r.get("status") == "SUPERSEDED"}
    named = {}
    for o, r in sup_rows.items():
        m = str(r.get("closed_by") or "")
        named[o] = m.split("superseded by ", 1)[1].split()[0] if "superseded by " in m else None
    named.update(keep_of)
    dead = set(sup_rows) | sup
    chains = sorted(o for o, k in named.items() if k in dead)
    return {"chains_after": len(chains), "chain_examples": chains[:5],
            "live_before": sum(1 for r in latest.values() if r.get("status") in wo.LIVE_STATUSES),
            "to_supersede": len(sup), "conditions": len(live_after),
            "max_live_after": max(live_after.values(), default=0),
            "fix_rows_orphaned": len(sup & attached)}


def run(seed: int, plant: str) -> dict:
    rng = random.Random(seed)
    tot = {"P1": 0, "P2": 0, "P3": 0, "P4": 0}
    p4 = 0
    seen = defaultdict(int)
    for _ in range(WORLDS):
        w = world(rng.randrange(1 << 30), plant)
        for k in tot:
            tot[k] += w["viol"][k]
        p4 += w["p4_checked"]
        for k, v in w["seen"].items():
            seen[k] += v
    return {"seed": seed, "plant": plant or "none", "worlds": WORLDS, "nights": NIGHTS,
            "violation_nights": tot, "p4_refilings_checked": p4, "exercised": dict(seen)}


EXPECT = {"open-only-act": "P1", "live-act-once": "P1", "newest-wins": "P2", "delete": "P3"}


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    for p in EXPECT:
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()
    chosen = [p for p in EXPECT if getattr(args, f"plant_{p.replace('-', '_')}")]
    if chosen:
        res = run(args.seed, chosen[0])
        red = res["violation_nights"][EXPECT[chosen[0]]] > 0
        print(json.dumps(res), "->", "RED (as it must)" if red else "GREEN — THE PLANT DID NOT FIRE")
        return 1 if red else 0
    base = run(args.seed, "")
    plants = {p: run(args.seed, p) for p in EXPECT}
    plants_red = {p: plants[p]["violation_nights"][EXPECT[p]] > 0 for p in EXPECT}
    leg = live_store_leg(os.path.join("data", "health", "work_orders.jsonl"))
    green = (all(v == 0 for v in base["violation_nights"].values())
             and base["p4_refilings_checked"] > 0
             and base["exercised"]["superseded"] > 0 and base["exercised"]["closes"] > 0
             and leg["chains_after"] == 0
             and leg["max_live_after"] <= 1 and leg["fix_rows_orphaned"] == 0)
    verdict = ("GREEN" if green and all(plants_red.values()) else "RED") + \
        f" — {len(plants)} plants ran, {sum(plants_red.values())} RED; " \
        f"{base['worlds']} worlds x {base['nights']} nights"
    out = {"verdict": verdict, "base": base, "plants": plants, "plants_red": plants_red,
           "live_store_leg": leg, "R24": R24}
    print(json.dumps(out, indent=1))
    if not args.no_write and args.seed == R24["seeds"]["fixed"][0]:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, sort_keys=True)
    return 0 if verdict.startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
