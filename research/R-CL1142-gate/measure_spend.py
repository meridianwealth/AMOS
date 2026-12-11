"""CL-1142 step 1 measurement: what the fabric ledger says each budget line
spent, per day and lifetime, and what the acquisition lane asked for.

Run: py -3.14 research/R-CL1142-gate/measure_spend.py <live repo root>
Read-only. Prints JSON.
"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path

root = Path(sys.argv[1])
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.prospecting.fabric_ledger import FabricLedger, BUDGET_TYPES

path = root / "data" / "prospecting" / "fabric_ledger.jsonl"
rows = 0
life = defaultdict(float)
per_day = defaultdict(lambda: defaultdict(float))
by_event = defaultdict(lambda: defaultdict(float))
acq = defaultdict(Counter)            # day -> {fetched, refused, failed}
reserve_banked = Counter()
focus_reasons = Counter()
ticks_per_day = defaultdict(set)
for e in FabricLedger.read_all(path):
    rows += 1
    ev = getattr(e.event, "value", str(e.event))
    if e.cost_vector:
        for k, v in e.cost_vector.items():
            v = float(v)
            if v:
                life[k] += v
                per_day[k][e.occurred_at] += v
                by_event[ev][k] += v
    if ev == "ACQUISITION_PROPOSAL":
        acq[e.occurred_at]["proposal_unfetched"] += 1
    elif ev == "ACQUISITION_FETCH":
        # metered = the entry carries a data_fetch_cost (a fetch that ran
        # and was charged); refused/failed carry a zero vector by design.
        charged = bool(e.cost_vector and float(e.cost_vector.get("data_fetch_cost", 0) or 0))
        tag = ("refused" if "-acqfetch-refused-" in e.entry_id else
               "failed" if "-acqfetch-failed-" in e.entry_id else
               "metered" if charged else "uncharged")
        acq[e.occurred_at][tag] += 1
    f = (e.findings or "") + " " + (e.reason or "")
    if "reserve:" in f:
        reserve_banked[e.occurred_at] += 1
    if ev.lower().startswith("focus"):
        focus_reasons["banked" if "banked" in (e.reason or "") else "authorised"] += 1
        ticks_per_day[e.occurred_at].add(e.entry_id.split("-focus-")[0])

uni = sorted((root / "data" / "prospecting").glob("universe_u-*.json"))
nodes = len(json.loads(uni[-1].read_text(encoding="utf-8"))["nodes"]) if uni else None
out = {
    "universe_latest": uni[-1].name if uni else None, "universe_nodes": nodes,
    "ledger": str(path), "rows": rows,
    "lifetime_spend": dict(life),
    "per_day_max": {k: max(d.items(), key=lambda t: t[1]) for k, d in per_day.items()},
    "per_day_days_with_spend": {k: len(d) for k, d in per_day.items()},
    "spend_by_event": {k: dict(v) for k, v in by_event.items()},
    "acquisition_by_day": {d: dict(c) for d, c in sorted(acq.items())},
    "acquisition_totals": dict(sum((c for c in acq.values()), Counter())),
    "reserve_banked_rows": sum(reserve_banked.values()),
    "focus_decisions": dict(focus_reasons),
    "focus_days": len(ticks_per_day),
    "max_allocating_ticks_in_a_day": max((len(s) for s in ticks_per_day.values()), default=0),
}
print(json.dumps(out, indent=1, default=str))
