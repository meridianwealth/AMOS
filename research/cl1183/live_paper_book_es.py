"""F101 / CL-1183 wiring: what budget_estimator.paper_book_es reads on the live stores today (read-only).
    py -3.14 research/cl1183/live_paper_book_es.py <live tree>"""
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.testing.budget_estimator import paper_book_es
from adaptive_apex.testing.series_seam import on_current
from adaptive_apex.testing.window_restart import windowed
st = json.loads((root / "data/tester/t2_status.json").read_text(encoding="utf-8"))
state = windowed(root, [json.loads(x) for x in (root / "data/tester/t1_state.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()])
tel = [json.loads(x) for x in (root / "data/tester/telemetry.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
trades = [r for r in on_current(tel) if r.get("shape") in ("trade", "bucket_fields", "series_rebase")]
sids = [k for k, r in st["status"].items() if r.get("budget")]
f, basis = paper_book_es(state, trades, sids, judge_day=st["as_of"][:10])
print(json.dumps({"as_of": st["as_of"], "budgeted": len(sids), "fraction": f, "basis": basis}, indent=1))
