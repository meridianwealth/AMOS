"""CL-1406 own measurement: what the live fabric ledger carries in cost fields.
Run: py -3.14 research/data/R-CL1406/measure_store.py <fabric_ledger.jsonl>"""
import json, sys, collections
p = sys.argv[1]
looks = by_stage = collections.Counter()
c = collections.Counter(); st = collections.Counter(); zero_by_type = collections.Counter()
prop_days = collections.Counter(); last_day = None
for line in open(p, encoding="utf-8"):
    try: r = json.loads(line)
    except Exception: c["unparsed"] += 1; continue
    ev = r.get("event"); cv = r.get("cost_vector")
    c[ev] += 1
    if ev == "LOOK":
        st[r.get("stage")] += 1
        for k, v in (cv or {}).items():
            if v == 0: zero_by_type[k] += 1
        if "compute UNMETERED" in (r.get("findings") or ""): c["look_unmetered_sentence"] += 1
        if cv and any(v not in (0, 0.0) for v in cv.values()): c["look_any_nonzero"] += 1
    if ev == "ACQUISITION_PROPOSAL":
        c["prop_cost_null" if cv is None else "prop_cost_set"] += 1
        prop_days[str(r.get("occurred_at"))[:10]] += 1
    if ev == "ACQUISITION_FETCH":
        c["fetch_dfc_sum"] += float((cv or {}).get("data_fetch_cost", 0) or 0)
print(json.dumps({"counts": dict(c), "look_stages": dict(st), "look_zero_by_type": dict(zero_by_type),
                  "proposal_days": len(prop_days), "proposals_last_5_days": dict(sorted(prop_days.items())[-5:])}, indent=1))
