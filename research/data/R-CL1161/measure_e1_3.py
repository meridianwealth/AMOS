"""R-CL1161 own measurement: E1-3 on this tree, the engine's verdict beside reconsider's."""
import json, sys
from adaptive_apex.scenarios import apex_harness as h
from adaptive_apex.runtime import fee_change as fc

seen = []
_orig = fc.FeeChangeWatch.assess
def spy(self, **kw):
    out = _orig(self, **kw)
    alpha = kw["alpha"]
    for a in out:
        cur = self.cost_model.estimate(instrument_id=kw["instrument_id"], venue=kw["venue"],
            account_class=kw["account_class"], size_usd=kw["size_usd"], as_of=kw["as_of"])
        fut = self.cost_model.estimate(instrument_id=kw["instrument_id"], venue=kw["venue"],
            account_class=kw["account_class"], size_usd=kw["size_usd"], as_of=a.effective_from)
        e0 = self.economics_engine.evaluate(alpha, cur); e1 = self.economics_engine.evaluate(alpha, fut)
        r = fc.reconsider(a, kw["instrument_id"])
        seen.append(dict(gross=alpha.gross_edge_bps, cost=[a.current_cost_bps, a.upcoming_cost_bps],
            engine_before=[e0.pass_trade, e0.reason, round(e0.realistic_edge_to_cost,4), round(e0.realistic_net_edge_bps,2)],
            engine_after=[e1.pass_trade, e1.reason, round(e1.realistic_edge_to_cost,4), round(e1.realistic_net_edge_bps,2)],
            reconsider=r.summary(), newly_viable=r.newly_viable))
    return out
fc.FeeChangeWatch.assess = spy
rec = h.e1_3()
print(json.dumps(dict(assessments=seen, stressor=rec.stressor_params,
    events=[e.kind if hasattr(e,'kind') else str(e) for e in getattr(rec,'events',[])]), indent=1, default=str))
