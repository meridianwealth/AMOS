"""CL-1294 own-measurement leg (session A12, F01 hand #5). READ-ONLY.

Counts, on the live stores: judged rows and how many carry the F09/CL-827
`inputs` manifest (component 6's precondition), the KC5 / edge-decay /
implementation-shortfall verdicts that exist only in offline post_test rows
(components 1, 3, 5), and whether any live fill exists for T2's TCA (5).
    py -3.14 research/cl1294/measure_cl1294.py [LIVE_ROOT]
"""
import collections, glob, json, os, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"


def rows(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    yield json.loads(line)
                except ValueError:
                    pass


out = {}
for name in ("bg_passes", "bg_failures"):
    p = os.path.join(ROOT, "data/loop_state", name + ".jsonl")
    n = with_inputs = 0
    first = last = None
    for r in rows(p):
        n += 1
        if isinstance(r.get("inputs"), dict):
            with_inputs += 1
            d = r.get("recorded_on") or r.get("date") or r.get("run_on")
            first = first or d
            last = d
    out[name] = {"rows": n, "with_inputs_manifest": with_inputs,
                 "first_manifest_date": first, "last_manifest_date": last}

pt = collections.Counter()
for p in glob.glob(os.path.join(ROOT, "data/backtests/**/post_test.jsonl"), recursive=True):
    for r in rows(p):
        pt["rows"] += 1
        blob = json.dumps(r)
        for k in ("kc5", "edge_decay", "implementation_shortfall", "walk_forward"):
            if k in blob:
                pt[k] += 1
out["post_test_offline"] = dict(pt)
lo = os.path.join(ROOT, "data/tester/live_orders.jsonl")
out["live_orders_exists"] = os.path.exists(lo)
st = json.load(open(os.path.join(ROOT, "data/tester/t2_status.json"), encoding="utf-8"))
out["t2_status_as_of"] = st.get("as_of")
out["t2_states"] = dict(collections.Counter(
    (v.get("state") if isinstance(v, dict) else str(v)) for v in st.get("status", {}).values()))
out["live_rows_without_shortfall"] = st.get("live_rows_without_shortfall")
print(json.dumps(out, indent=1))
