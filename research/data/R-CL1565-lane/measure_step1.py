"""Step-1 measurement for the exploratory paper lane note (R-CL1565-7): how many
judged creation rows each candidate entry rule would admit, read from the live
stores (read-only). Usage: py -3.14 measure_step1.py <live data dir>"""
import collections, json, sys, pathlib
D = pathlib.Path(sys.argv[1])
rows = []
with (D / "loop_state" / "bg_failures.jsonl").open(encoding="utf-8") as fh:
    for line in fh:
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
def g1_only_luck(r):
    d = r.get("g1_doors") or {}
    return bool(d) and all(v in ("PASSED", "CANNOT_EVALUATE") for k, v in d.items())
n = len(rows)
judged = [r for r in rows if r.get("kc4_spa_p") is not None]
c = collections.Counter()
for r in judged:
    p = r["kc4_spa_p"]; g1 = g1_only_luck(r)
    c["judged"] += 1
    c["g1_all_doors_pass"] += g1
    c["g1_pass_and_kc4_fail"] += g1 and not r.get("kc4_pass")
    for a in (0.10, 0.20, 0.50):
        c[f"g1_pass_and_p<={a}"] += g1 and p <= a
    c[f"any_p<=0.10"] += p <= 0.10
    c["final_pass_in_failures (BHY-refused or other)"] += bool(r.get("final_pass"))
weeks = collections.Counter(r.get("run_on", "")[:7] for r in judged)
pend = sum(1 for _ in (D / "loop_state" / "bg_pending.jsonl").open(encoding="utf-8"))
passes = sum(1 for _ in (D / "loop_state" / "bg_passes.jsonl").open(encoding="utf-8"))
reg = [json.loads(l) for l in (D / "tester" / "registry.jsonl").open(encoding="utf-8") if l.strip()]
t1 = set()
last_day = ""
with (D / "tester" / "t1_state.jsonl").open(encoding="utf-8") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        t1.add(r.get("strategy_id")); last_day = max(last_day, str(r.get("as_of") or r.get("date") or ""))
out = {"failure_rows": n, "counts": dict(c), "judged_by_month": dict(sorted(weeks.items())),
       "pending_rows": pend, "pass_rows": passes, "tester_registry_rows": len(reg),
       "registry_status": dict(collections.Counter(str(r.get("status")) for r in reg)),
       "t1_distinct_strategies": len(t1), "t1_last_day": last_day}
print(json.dumps(out, indent=1))

# which G1 doors block rows the luck test alone would let through (p <= 0.10)
door_fail = collections.Counter(); only = collections.Counter(); ss = []
for r in judged:
    if r["kc4_spa_p"] > 0.10:
        continue
    d = r.get("g1_doors") or {}
    f = [k for k, v in d.items() if v == "FAILED"]
    for k in f:
        door_fail[k] += 1
    if len(f) == 1:
        only[f[0]] += 1
    v = (r.get("g1_door_values") or {}).get("sample_sufficiency") or {}
    if v.get("value") and v.get("threshold"):
        ss.append(v["value"] / v["threshold"])
ss.sort()
print(json.dumps({"p<=0.10_rows_door_failed": dict(door_fail.most_common()),
                  "p<=0.10_rows_failing_exactly_one_door": dict(only.most_common()),
                  "sample_sufficiency_value_over_threshold_quartiles":
                      [ss[int(q * (len(ss) - 1))] for q in (0, .25, .5, .75, 1)] if ss else None,
                  "n_with_ss_values": len(ss)}, indent=1))
