"""F50 / CL-1239..CL-1363 measurement, read-only over the live stores.

Usage: py -3.14 research/cl1239/measure_f50.py LIVE_ROOT OUT_JSON
Every store is read through durable_replace.read_shared_bytes; nothing is written
except OUT_JSON.
"""
import json, sys, collections, hashlib
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_bytes

root, out_path = sys.argv[1], sys.argv[2]

def rows(rel):
    try:
        b = read_shared_bytes(f"{root}/{rel}")
    except FileNotFoundError:
        return None, None
    out = []
    for line in b.splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out, hashlib.sha256(b).hexdigest()[:16]

res = {"root": root, "stores": {}}
tel, h = rows("data/tester/telemetry.jsonl"); res["stores"]["data/tester/telemetry.jsonl"] = h
per = [r for r in tel if r.get("shape") == "period"]
se_ok = sum(1 for r in per if isinstance((r.get("running_score_basis") or {}).get("se"), (int, float)))
res["period_rows"] = len(per); res["period_rows_with_se"] = se_ok
# earliest 5 distinct period_ends per strategy: se present?
by = collections.defaultdict(dict)
for r in per:
    by[r["strategy_id"]][str(r.get("period_end"))] = r
early_missing = 0; strategies = 0
for sid, d in by.items():
    ends = sorted(d)
    if len(ends) < 10:
        continue
    strategies += 1
    if any(not isinstance((d[e].get("running_score_basis") or {}).get("se"), (int, float)) for e in ends[:5]):
        early_missing += 1
res["strategies_ge_10_periods"] = strategies
res["strategies_early_window_missing_se"] = early_missing
verd = [r for r in tel if "verdict" in r]
res["verdict_rows"] = len(verd)
res["verdicts"] = dict(collections.Counter(r["verdict"] for r in verd))
ec = collections.Counter()
for r in verd:
    e = ((r.get("evidence") or {}).get("edge_check") or {})
    if e:
        ec[str(e.get("state"))] += 1
res["edge_check_states"] = dict(ec)
na = sum(1 for r in verd if str(((r.get("evidence") or {}).get("asked") or {}).get("t_r14", "")).startswith("NOT ASKABLE"))
res["verdicts_t_r14_not_askable"] = na

les, h = rows("data/forward/lessons.jsonl"); res["stores"]["data/forward/lessons.jsonl"] = h
res["lesson_rows"] = len(les)
res["lesson_kinds"] = dict(collections.Counter(str(r.get("kind")) for r in les))
real = [r for r in les if r.get("kind") == "REAL"]
dm = [r for r in real if str(r.get("source", "")).startswith("decay_monitor:")]
res["decay_monitor_real_rows"] = len(dm)
res["decay_monitor_distinct_ids"] = len({r["lesson_id"] for r in dm})
res["decay_monitor_conditions"] = len({(r.get("strategy_id"), r.get("cause")) for r in dm})
res["decay_monitor_by_cause"] = dict(collections.Counter(r.get("cause") for r in dm))
# the SEEN-overwrite hazard: ids whose LAST row (non-RESOLUTION) is SEEN
last = {}
for r in les:
    if r.get("event") == "RESOLUTION" or "lesson_id" not in r:
        continue
    last[str(r["lesson_id"])] = r.get("kind")
res["ids_whose_last_row_is_SEEN"] = sum(1 for k in last.values() if k == "SEEN")
res["ids_with_a_REAL_row"] = len({str(r["lesson_id"]) for r in real})

proc, h = rows("data/forward/processed.jsonl"); res["stores"]["data/forward/processed.jsonl"] = h
res["processed_outcomes"] = dict(collections.Counter(r.get("outcome") for r in proc))
ftel, h = rows("data/forward/telemetry.jsonl"); res["stores"]["data/forward/telemetry.jsonl"] = h
held = {r["telemetry_id"] for r in proc if r.get("outcome") == "held: no profile"}
res["held_strategies"] = len({r["strategy_id"] for r in ftel if r.get("telemetry_id") in held})
res["forward_telemetry_rows"] = len(ftel)
res["regime_edge_faded_values"] = dict(collections.Counter(repr(r.get("regime_edge_faded")) for r in ftel))
res["running_score_fell_values"] = dict(collections.Counter(repr(r.get("running_score_fell")) for r in ftel))

passes, h = rows("data/loop_state/bg_passes.jsonl"); res["stores"]["data/loop_state/bg_passes.jsonl"] = h
hold = [r for r in passes if r.get("route") == "hold-premium"]
res["hold_pass_rows"] = len(hold)
res["hold_rows_with_limit_fields"] = sum(1 for r in hold if r.get("g1_retired_door_values") or r.get("g1_door_values") or r.get("f28"))
res["hold_drawdown_reason_sample"] = sorted({str((r.get("g1_door_reasons") or {}).get("drawdown_envelope", ""))[:120] for r in hold})[:3]
from adaptive_apex.governance import gate_report
gate_report.write_record(json.dumps(res, indent=1, sort_keys=True), out_path)
print(json.dumps(res, indent=1, sort_keys=True))
