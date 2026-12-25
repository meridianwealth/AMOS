"""CL-1369 step-1 measurement (session A15, 2026-12-25). Read-only.

Runs the guard `cost_scalar_vs_registry` on the real config identity and the real
registry across dates and pairs, records what the pipeline actually passes it, and
reads the held Kraken fills (live tree data/forward/fills_unattributed.jsonl).
Usage: py -3.14 research/data/R-CL1369/measure_guard.py LIVE_TREE
"""
import json, sys, inspect
from datetime import date, datetime, timezone
from adaptive_apex.execution.cost_registry import build_default_registry, CostScheduleAbsent
from adaptive_apex.runtime.config_resolution import (
    ConfigResolver, cost_scalar_vs_registry, build_default_conflict_registry)
import adaptive_apex.runtime.pipeline as pl

live = sys.argv[1]
ident = ConfigResolver(f"{live}/config/system.yaml").resolve(computed_at="2026-12-25T00:00:00Z")
reg = build_default_registry()
print("scalar", ident.value_of("costs.round_trip_cost_bps"))
dates = [date(2026, 6, 1), date(2026, 7, 30), date(2026, 8, 5), date(2026, 9, 3),
         date(2026, 10, 25), date(2026, 10, 26), date(2026, 12, 10), date(2026, 12, 25)]
for inst in ("BTC-USD", "XRP-USD", "BTC-GBP"):
    for d in dates:
        legs = []
        for side in ("BUY", "SELL_TO_CLOSE"):
            try:
                e = reg.resolve(instrument_id=inst, venue_id="kraken", account_class="retail_spot",
                                side=side, size_usd=25.0, as_of_timestamp=d)
                legs.append(round(float(e.total_bps), 3))
            except CostScheduleAbsent as x:
                legs.append("ABSENT")
        c = cost_scalar_vs_registry(ident, {"as_of": d, "cost_registry": reg, "instrument_id": inst,
                                            "venue_id": "kraken", "account_class": "retail_spot",
                                            "size_usd": 25.0})
        print(inst, d, "legs", legs, "conflict", bool(c))
r = build_default_conflict_registry()
print("active", r.active_checks, "inactive", r.inactive_checks)
src = inspect.getsource(pl)
print("pipeline passes empty context:", "self.conflict_registry.detect(identity, {})" in src)
# An ACTIVE guard with the pipeline's own empty context:
r2 = build_default_conflict_registry()
r2._checks["cost_scalar_vs_registry"] = (r2.check("cost_scalar_vs_registry"), True)
print("active guard, pipeline context {} ->", [c.name for c in r2.detect(ident, {})])
rows = [json.loads(l) for l in open(f"{live}/data/forward/fills_unattributed.jsonl", encoding="utf-8") if l.strip()]
print("fills", len(rows))
for f in sorted(rows, key=lambda r: float(r["executed_at"])):
    t = datetime.fromtimestamp(float(f["executed_at"]), tz=timezone.utc).date()
    print(t, f["symbol"], f["side"], round(float(f["fee_bps"]), 1), "notional", f.get("notional"))
