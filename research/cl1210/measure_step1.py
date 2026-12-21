"""R-CL1210-1 step 1 (F193 / CL-1210, session A9): what H71 could classify today, on the live stores.
Read-only; prints to stdout only.

    py -3.14 research/cl1210/measure_step1.py [LIVE_ROOT] > research/cl1210/measure_step1.out.txt
"""
import collections
import json
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
LS = os.path.join(ROOT, "data", "loop_state")
TEL = os.path.join(ROOT, "data", "tester", "telemetry.jsonl")
FWD = os.path.join(ROOT, "data", "health", "forward_follow")


def jl(p):
    out = []
    if not os.path.exists(p):
        return out
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except Exception:
                continue
            if isinstance(r, dict):
                out.append(r)
    return out


judged = [dict(r, _src="F") for r in jl(os.path.join(LS, "bg_failures.jsonl"))] + \
         [dict(r, _src="P") for r in jl(os.path.join(LS, "bg_passes.jsonl"))]
print(f"judged rows {len(judged)}; final_pass True {sum(r.get('final_pass') is True for r in judged)}; "
      f"False {sum(r.get('final_pass') is False for r in judged)}")

DOOR_ORDER = ["sample_sufficiency", "parameter_plateau", "regime_lag", "cost_speed_limit",
              "kc1_risk_gate", "kc2_return_floor", "kc3_fragility"]


def first_refusal(r):
    """Where the row's own record says it was refused, in judge order (G1 doors, KC4, cross-rule, G3, G4)."""
    doors = r.get("g1_doors") or {}
    for d in DOOR_ORDER:
        if doors.get(d) not in (None, "PASSED"):
            return f"G1:{d}:{doors.get(d)}"
    if r.get("g1_state") not in ("PASSED", None):
        return f"G1:state:{r.get('g1_state')}"
    if r.get("kc4_pass") is False:
        return "KC4:own_grid"
    xr = r.get("kc4_cross_rule") or {}
    if isinstance(xr, dict) and xr.get("state") == "FAILED":
        return "KC4:cross_rule"
    g3 = r.get("g3")
    if isinstance(g3, str) and g3 not in ("PASSED",):
        return f"G3:{g3}"
    if r.get("g4_reason"):
        return "G4:correlation"
    if r.get("stage"):
        return f"stage:{r.get('stage')}"
    return "unattributed"


print("\n== refusals by first refusing door (the no-action census H71 would classify) ==")
fr = collections.Counter(first_refusal(r) for r in judged if r.get("final_pass") is False)
for k, v in fr.most_common():
    print(f"  {v:5d} {k}")

print("\n== the screen on judged rows (Sharia / eligibility reaches the judge?) ==")
sc = collections.Counter((r.get("screening_note") or "")[:60] for r in judged)
for k, v in sc.most_common(8):
    print(f"  {v:5d} {k!r}")

print("\n== PIT consistency: does each G1 door's recorded state follow from its own recorded value, threshold and comparison? ==")
agree = disagree = unreadable = 0
ex = []
OPS = {">=": lambda a, b: a >= b, ">": lambda a, b: a > b, "<=": lambda a, b: a <= b, "<": lambda a, b: a < b}
for r in judged:
    for d, v in (r.get("g1_door_values") or {}).items():
        if not isinstance(v, dict):
            unreadable += 1
            continue
        val, thr, cmp_, st = v.get("value"), v.get("threshold"), v.get("comparison"), v.get("state")
        if not isinstance(val, (int, float)) or not isinstance(thr, (int, float)) or cmp_ not in OPS or st not in ("PASSED", "FAILED"):
            unreadable += 1
            continue
        ok = OPS[cmp_](val, thr)
        if ok == (st == "PASSED"):
            agree += 1
        else:
            disagree += 1
            if len(ex) < 5:
                ex.append((r.get("strategy_id"), d, val, cmp_, thr, st))
print(f"  door readings: agree {agree}, disagree {disagree}, unreadable (no numeric value/threshold/comparison) {unreadable}")
for e in ex:
    print(f"    disagree: {e}")

print("\n== decisions with an outcome: the forward judge (tester telemetry) ==")
tel = jl(TEL)
verd = [r for r in tel if r.get("shape") == "verdict"]
per = collections.defaultdict(list)
for r in tel:
    if r.get("shape") == "period":
        per[r["strategy_id"]].append(r)
print(f"  verdict rows {len(verd)}: {collections.Counter(r.get('verdict') for r in verd).most_common()}")
print(f"  strategies with period rows {len(per)}: {collections.Counter(k.split('-')[0] for k in per).most_common()}")
passes = {r.get("strategy_id"): r for r in judged if r.get("final_pass") is True}
for sid in sorted(per):
    ps = sorted(per[sid], key=lambda x: x.get("period_end") or "")
    last = ps[-1]
    rec = passes.get(sid)
    print(f"  {sid}: periods {len(ps)}, last {last.get('period_end')} stage {last.get('stage')} running_score "
          f"{None if last.get('running_score') is None else round(last['running_score'], 4)}; "
          f"creation pass of record: {'yes, judged_on ' + str(rec.get('judged_on') or rec.get('run_on')) if rec else 'NONE'}")

print("\n== the counterfactual outcome store for refusals (forward record, F230) ==")
runs = sorted(os.listdir(FWD)) if os.path.isdir(FWD) else []
print(f"  {FWD}: {'absent' if not os.path.isdir(FWD) else str(len(runs)) + ' run file(s)'}")

print("\n== outcome axis options on the 49 paper strategies (running_score = forward Sharpe, its own IID se) ==")
sign = collections.Counter()
band = collections.Counter()
for sid in sorted(per):
    last = sorted(per[sid], key=lambda x: x.get("period_end") or "")[-1]
    s = last.get("running_score")
    se = (last.get("running_score_basis") or {}).get("se")
    n = (last.get("running_score_basis") or {}).get("n_returns")
    if not isinstance(s, (int, float)):
        sign["no score"] += 1
        band["no score"] += 1
        continue
    sign["good (score > 0)" if s > 0 else "adverse (score <= 0)"] += 1
    if not isinstance(se, (int, float)):
        band["no se"] += 1
    elif s - 1.96 * se > 0:
        band["GOOD (95% lower bound > 0)"] += 1
    elif s + 1.96 * se < 0:
        band["ADVERSE (95% upper bound < 0)"] += 1
    else:
        band["UNDETERMINED (interval spans 0)"] += 1
print(f"  by sign: {dict(sign)}")
print(f"  by its own 95% interval (section 43 G6-2's 95%): {dict(band)}")

print("\n== the sample_sufficiency refusals: is the edge short, or the history? ==")
ss = collections.Counter()
for r in judged:
    if r.get("final_pass") is not False:
        continue
    if (r.get("g1_doors") or {}).get("sample_sufficiency") in (None, "PASSED"):
        continue
    v = (r.get("g1_door_values") or {}).get("sample_sufficiency")
    if not isinstance(v, dict):
        ss["no door record"] += 1
        continue
    val, thr = v.get("value"), v.get("threshold")
    if not isinstance(thr, (int, float)) or thr != thr or thr == float("inf"):
        ss["threshold absent or infinite (no positive Sharpe to establish)"] += 1
    elif isinstance(val, (int, float)) and val >= 2520:
        ss["history >= 2520 bars (10y) yet short of MinTRL"] += 1
    else:
        ss["history < 2520 bars and short of MinTRL"] += 1
for k, v in ss.most_common():
    print(f"  {v:5d} {k}")
