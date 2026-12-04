"""CL-1039 measurement: additive flat netting (HEAD) vs exact replay (flat folded into each fill's charge), live stores, read only."""
import json, sys, pathlib, math
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A4")
LIVE = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.testing import paper_rate as PR
from adaptive_apex.testing.evidence_sizing import evidence_sizing, fixed_fee_series
from adaptive_apex.testing.window_restart import windowed
from adaptive_apex.testing.series_seam import on_current
from adaptive_apex.testing.forward_exposure import _belongs
def rows(p):
    out=[]
    for ln in open(p, encoding="utf-8"):
        ln=ln.strip()
        if ln:
            try: out.append(json.loads(ln))
            except Exception: pass
    return out
judge = sys.argv[1] if len(sys.argv)>1 else "2026-12-04"
st = json.load(open(LIVE/"data/tester/t2_status.json", encoding="utf-8"))["status"]
state = windowed(LIVE, rows(LIVE/"data/tester/t1_state.jsonl"))
tel = rows(LIVE/"data/tester/telemetry.jsonl")
trades = [r for r in on_current(tel) if r.get("shape") in ("trade","bucket_fields","series_rebase")]
orig = PR.judge_side_rate
res=[]
for sid, v in sorted(st.items()):
    dial = ((v.get("deployment") or {}).get("dial_at_deployed") or {})
    if dial.get("flat_round_trip_bps") is None: continue
    flat = float(dial["flat_round_trip_bps"])/2/1e4
    inst = None
    p0 = PR.restated_bar_path(state, trades, sid, judge_day=judge, default_instrument=inst)
    if not isinstance(p0, list):
        res.append((sid, "UNMEASURED", p0.why[:80])); continue
    eq=[e for _,e in p0]; rets=[b/a-1 for a,b in zip(eq,eq[1:]) if a>0]
    keys = {r.get("strategy_id") for r in trades if r.get("shape")=="trade" and r.get("stage")=="T1" and (r.get("strategy_id")==sid or _belongs(str(r.get("strategy_id")), sid))}
    nlegs = max(1, len({k for k in keys}) )
    fills=[str(r.get("decided_on") or "")[:10] for r in on_current(tel) if r.get("shape")=="trade" and r.get("stage")=="T1" and r.get("strategy_id") in keys and r.get("fills")]
    allf = fixed_fee_series([d for d,_ in p0], fills, flat_per_side=flat, n_legs=nlegs)
    fees=[f for (a,_),f in zip(zip(eq,eq[1:]),allf) if a>0]
    add = evidence_sizing(rets, fixed_fees=fees)
    def plus(instrument, fill_day, judge_day, price, *, registry=None):
        r = orig(instrument, fill_day, judge_day, price, registry=registry)
        return PR.SideRate(r.rate+flat, r.record) if r.priced else r
    PR.judge_side_rate = plus
    try:
        p1 = PR.restated_bar_path(state, trades, sid, judge_day=judge, default_instrument=inst)
    finally:
        PR.judge_side_rate = orig
    eq1=[e for _,e in p1]; rets1=[b/a-1 for a,b in zip(eq1,eq1[1:]) if a>0]
    ex = evidence_sizing(rets1)
    net_add = [r-f for r,f in zip(rets,fees)]
    gap = max((abs(a-b) for a,b in zip(net_add, rets1)), default=0.0)*1e4
    endgap = (sum(net_add) - sum(rets1))*1e4
    res.append((sid, f"flat {flat*1e4:.2f} fills {len(fills)} legs {nlegs} steps {len(rets)}/{len(rets1)} maxstep {gap:.4f}bps sumgap {endgap:+.4f}bps",
                f"{add.status}->{ex.status} f {getattr(add,'sized_fraction',None)}->{getattr(ex,'sized_fraction',None)}"))
for r in res: print(*r)
