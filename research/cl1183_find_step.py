"""F101 / CL-1183 step 1 aside: which strategy's restated path carries the 1000x step of 2026-10-10 (read-only)."""
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from adaptive_apex.testing.paper_rate import restated_bar_path
from adaptive_apex.testing.series_seam import on_current
from adaptive_apex.testing.window_restart import windowed
st = json.loads((root / "data/tester/t2_status.json").read_text(encoding="utf-8"))
state = windowed(root, [json.loads(x) for x in (root / "data/tester/t1_state.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()])
tel = [json.loads(x) for x in (root / "data/tester/telemetry.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
trades = [r for r in on_current(tel) if r.get("shape") in ("trade", "bucket_fields", "series_rebase")]
for sid in sorted(st["status"]):
    p = restated_bar_path(state, trades, sid, judge_day=st["as_of"][:10])
    if not isinstance(p, list):
        continue
    for (d0, e0), (d1, e1) in zip(p, p[1:]):
        if e0 > 0 and abs(e1 / e0 - 1) > 0.5:
            b = st["status"][sid].get("budget") or {}
            print(sid, d0, e0, d1, e1, "| budget status:", (b.get("evidence") or {}).get("status"), "| rec", b.get("recommended_gbp"))
