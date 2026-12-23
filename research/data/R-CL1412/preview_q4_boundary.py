"""F331 hand #3 (session A8, 2026-12-23): READ-ONLY preview of what the
2027-01-01 phase boundary would compute for P-R40, through the production
functions (vindication_arms.measure + boundary_learning.step_weights), on the
live stores. Writes nothing: arms and weights are held in memory.
Usage: py -3.14 preview_q4_boundary.py <live root> <phase start> <phase end>"""
import copy, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.prospecting import vindication_arms as VA
from adaptive_apex.prospecting import boundary_learning as BL
from adaptive_apex.prospecting.fabric_ledger import FabricLedger
from adaptive_apex.prospecting.creation_universe_sync import load_targeting_rows

R = Path(sys.argv[1]); START, END = sys.argv[2], sys.argv[3]
P = R / "data" / "prospecting"
entries = FabricLedger.read_all(P / "fabric_ledger.jsonl")
rows = load_targeting_rows(str(P / "targeting_table.json"))
arms = VA.measure(repo=R, phase_start=START, phase_end=END,
                  ledger_entries=entries, table_rows=rows)
print("ARMS", json.dumps(arms, default=str, sort_keys=True)[:3000])
slice_report = json.loads((P / "exploration_slice.json").read_text(encoding="utf-8"))
slice_report = {**slice_report, "arms": arms}
w = json.loads((P / "stamp_weights.json").read_text(encoding="utf-8")).get("weights", {})
w2, rep = BL.step_weights(copy.deepcopy(w), classes=BL.stamp_classes(rows),
                          slice_report=slice_report)
print("STEP", json.dumps(rep, default=str, sort_keys=True)[:3000])
print("WEIGHTS", json.dumps({k: v.get("weight") for k, v in w2.items()}, sort_keys=True))
