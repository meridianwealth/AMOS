"""R-CL1161 own measurement: over a grid of gross edge x fee change, how often
the OLD net-edge-only verdict (pre-CL-1161) disagrees with the engine's own
pass/refuse transition, and how often the NEW verdict does. Real engine, real
Kraken v1/v2 schedules, the scenario's own dates. Deterministic: no seed."""
import json, sys
from dataclasses import replace
from datetime import date
sys.path.insert(0, ".")
from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.execution.cost_model import CostModel
from adaptive_apex.execution.cost_registry import (CostRegistry,
    kraken_btc_usd_spot_taker, kraken_btc_usd_spot_taker_v2)
from adaptive_apex.runtime.economics import EconomicsEngine
from adaptive_apex.runtime.fee_change import FeeChangeWatch, reconsider

D0, D1 = date(2026, 6, 15), date(2026, 9, 1)
def reg(m):
    v1 = kraken_btc_usd_spot_taker()
    v2 = replace(kraken_btc_usd_spot_taker_v2(), effective_to=D1)
    v3 = replace(v2, version="v3", effective_from=D1, effective_to=None,
                 recorded_at=date(2026, 6, 1), commission_bps=v2.commission_bps * m)
    r = CostRegistry(); [r.register(s) for s in (v1, v2, v3)]; return r
grosses = [10.0 * k for k in range(1, 161)]            # 10..1600bp
mults = [0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.25, 1.5, 2.0, 3.0, 4.0]
cells = old_wrong_nv = old_wrong_dm = new_wrong = 0
by_reason = {}
for m in mults:
    r = reg(m); cm = CostModel(registry=r); eng = EconomicsEngine()
    w = FeeChangeWatch(registry=r, cost_model=cm, economics_engine=eng)
    for g in grosses:
        a = AlphaForecast(direction="long", gross_edge_bps=g, confidence=0.9,
            horizon_days=5, stop_bps=100.0, target_bps=200.0,
            regime_alignment=1.0, model_name="grid")
        [x] = w.assess(instrument_id="BTC-USD", venue="kraken",
            account_class="retail_spot", size_usd=10_000.0, as_of=D0, alpha=a)
        p0 = eng.evaluate(a, cm.estimate(instrument_id="BTC-USD", venue="kraken",
            account_class="retail_spot", size_usd=10_000.0, as_of=D0))
        p1 = eng.evaluate(a, cm.estimate(instrument_id="BTC-USD", venue="kraken",
            account_class="retail_spot", size_usd=10_000.0, as_of=D1))
        truth_nv = (not p0.pass_trade) and p1.pass_trade
        truth_dm = p0.pass_trade and not p1.pass_trade
        t = x.threshold_bps
        old_nv = x.current_net_edge_bps < t <= x.upcoming_net_edge_bps
        old_dm = x.current_net_edge_bps >= t > x.upcoming_net_edge_bps
        new_nv = reconsider(x, "BTC-USD").newly_viable
        new_dm = x.would_demote
        cells += 1
        if old_nv != truth_nv:
            old_wrong_nv += 1
            k = f"newly_viable missed: before={p0.reason} after={p1.reason}"
            by_reason[k] = by_reason.get(k, 0) + 1
        if old_dm != truth_dm:
            old_wrong_dm += 1
            k = f"would_demote missed: before={p0.reason} after={p1.reason}"
            by_reason[k] = by_reason.get(k, 0) + 1
        new_wrong += (new_nv != truth_nv) + (new_dm != truth_dm)
print(json.dumps(dict(cells=cells, grosses="10..1600 step 10", multipliers=mults,
    old_newly_viable_wrong=old_wrong_nv, old_would_demote_wrong=old_wrong_dm,
    new_wrong=new_wrong, old_wrong_by_engine_reason=by_reason), indent=1))
