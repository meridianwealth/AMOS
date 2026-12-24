"""R-CL1137-2 step 1 (session A2, 2026-12-24): what the D1 credit would route at the next quarterly
boundary, 2027-01-01, on the LIVE tree's stores, through the wired code (370e13c5) and nothing else.
Read-only: it calls recorded_outcomes and route_and_apply (pure), never boundary_learning.run (which
writes). Run: py -3.14 research/data/R-CL1137-2/m1.py <live tree root> [on]"""
import json, statistics, sys
from pathlib import Path
sys.path.insert(0, ".")
from adaptive_apex.prospecting.boundary_learning import _jsonl, recorded_outcomes, route_and_apply
from adaptive_apex.prospecting.fabric_ledger import FabricLedger, FabricEvent
from adaptive_apex.prospecting.capped_credit import moment_tau2

LIVE = Path(sys.argv[1]); ON = sys.argv[2] if len(sys.argv) > 2 else "2027-01-01"
entries = FabricLedger.read_all(LIVE / "data/prospecting/fabric_ledger.jsonl")
handoffs = {e.strategy_id: e.patch_id for e in entries
            if e.event is FabricEvent.LOOK and e.stage == "hand_off"
            and e.strategy_id and e.patch_id}
state = _jsonl(LIVE / "data/tester/t1_state.jsonl")
outs, rep, rows = recorded_outcomes(LIVE, handoffs=handoffs, state=state, on=ON)
print(f"on {ON}: hand-offs {len(handoffs)} over {len(set(handoffs.values()))} patches")
print("report:", json.dumps({k: v for k, v in rep.items() if k != "d1_basis"}, default=str)[:900])
r_rep, credits = route_and_apply(outs, entries, boundary_on=ON)
print("routed:", r_rep)
for p, c in sorted(credits.items()):
    print(f"  patch {p}: n {c['n_outcomes']} raw {c['raw']:+.6f} shrunk {c['shrunk']:+.6f}")
contrib = [o.contribution for o in outs]
if contrib:
    print(f"credits: n {len(contrib)}, mean {statistics.fmean(contrib):+.6f}, "
          f"sd {statistics.pstdev(contrib):.6f}, min {min(contrib):+.6f}, max {max(contrib):+.6f}")
