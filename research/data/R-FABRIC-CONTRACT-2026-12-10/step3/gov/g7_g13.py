"""C-G7 spend per type, C-G4 ev_basis screening term, C-G11 stages, C-G13 timing, hand_off lag. Read-only stream."""
import json, collections
P = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\prospecting\fabric_ledger.jsonl"
tot = collections.Counter(); perday = collections.Counter(); acq_kind = collections.Counter()
ev_screen = 0; iv_n = 0; ho_lag = collections.Counter(); budget_rows = []
with open(P, encoding="utf-8", errors="replace") as fh:
    for line in fh:
        e = json.loads(line.strip().strip("\x00"))
        cv = e.get("cost_vector") or {}
        for k, v in cv.items(): tot[k] += float(v)
        if cv.get("data_fetch_cost"): perday[e["recorded_on"]] += float(cv["data_fetch_cost"])
        if e["event"] == "ACQUISITION_FETCH":
            eid = e["entry_id"]; acq_kind["refused" if "-refused-" in eid else "failed" if "-failed-" in eid else "other"] += 1
        if e["event"] == "INDEX_VALUE":
            iv_n += 1; ev_screen += ("screen" in (e.get("ev_basis") or "").lower())
        if e["event"] == "LOOK" and e["stage"] == "hand_off":
            ho_lag[e["recorded_on"] > e["occurred_at"]] += 1
        if e["event"] == "BUDGET_REALLOCATION": budget_rows.append((e["entry_id"], e["recorded_on"]))
print("total spend by type", dict(tot))
print("max data_fetch_cost per day", max(perday.values()) if perday else 0, "days with any", len(perday), "top", perday.most_common(3))
print("ACQUISITION_FETCH kinds", dict(acq_kind))
print("INDEX_VALUE rows", iv_n, "with 'screen' in ev_basis", ev_screen)
print("hand_off LOOK recorded after occurred", dict(ho_lag))
print("BUDGET_REALLOCATION rows", budget_rows)
