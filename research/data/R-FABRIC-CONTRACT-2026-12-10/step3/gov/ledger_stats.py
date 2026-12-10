"""Stream fabric_ledger.jsonl once; print event/stage counts and per-check figures (read-only)."""
import json, collections, sys
P = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\prospecting\fabric_ledger.jsonl"
ev = collections.Counter(); st = collections.Counter(); bad = 0
lag = collections.Counter()          # recorded_on vs occurred_at for decision events
dec_lag = collections.Counter()
focus_ev_missing = 0; focus_n = 0; focus_basis_missing = 0
look_cv_missing = collections.Counter(); look_n = collections.Counter()
l2plus = collections.Counter(); prescreen_rows = []
envelope_breach_rows = 0
pin = []; park = []
dates = collections.Counter()
acq = collections.Counter()
keys = collections.Counter()
samples = {}
DEC = {"LOOK","INDEX_VALUE","FOCUS_DECISION","SHADOW_CHALLENGE","SHADOW_PROMOTION","BUDGET_REALLOCATION"}
with open(P, encoding="utf-8", errors="replace") as fh:
    for line in fh:
        line = line.strip().strip("\x00")
        if not line: continue
        try: e = json.loads(line)
        except ValueError: bad += 1; continue
        k = e.get("event"); ev[k] += 1
        keys[tuple(sorted(e))] += 1
        if k not in samples: samples[k] = line[:700]
        s = e.get("stage"); 
        if k == "LOOK": st[s] += 1; look_n[s] += 1
        if k == "LOOK" and not e.get("cost_vector"): look_cv_missing[s] += 1
        if k in DEC:
            same = e.get("recorded_on") == e.get("occurred_at")
            dec_lag[(k, "same_day" if same else "differs")] += 1
        if k == "FOCUS_DECISION":
            focus_n += 1
            if e.get("expected_value") is None: focus_ev_missing += 1
            if not e.get("ev_basis"): focus_basis_missing += 1
        if k in ("PIN","PARK"): (pin if k=="PIN" else park).append((e.get("patch_id"), e.get("reason"), e.get("recorded_on")))
        if k == "LOOK" and s and s.startswith("pre"): prescreen_rows.append(line[:400])
        if k == "LOOK" and s == "acquisition_fetch": acq[e.get("recorded_on")] += 1
        dates[(e.get("recorded_on") or "")[:7]] += 1
print("bad lines", bad); print("events", dict(ev)); print("LOOK stages", dict(st))
print("keysets", dict(keys))
print("decision rows recorded_on vs occurred_at", dict(dec_lag))
print("FOCUS_DECISION n", focus_n, "missing EV", focus_ev_missing, "missing basis", focus_basis_missing)
print("LOOK without cost_vector by stage", dict(look_cv_missing))
print("PIN", pin[:20]); print("PARK", park[:20])
print("prescreen rows", len(prescreen_rows)); print("\n".join(prescreen_rows[:3]))
print("acq fetch looks by month", collections.Counter(d[:7] for d in acq.elements()))
print("months", sorted(dates.items()))
for k, v in samples.items(): print("SAMPLE", k, v)
