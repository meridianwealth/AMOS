"""F336 / CL-1416 G3 live measurement, READ-ONLY: what cutover_comparison.compare
reads on the live stores today (no tick is run, nothing is written).
Usage: py -3.14 research/data/R-CL1416/g3_live_measure.py --live <live root>"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.prospecting import cutover_comparison as cc

ap = argparse.ArgumentParser(); ap.add_argument("--live", required=True)
a = ap.parse_args(); live = Path(a.live)
tp = live / "data/prospecting/targeting_table.json"
print("stores present:", {n: (p.exists(), p.stat().st_size if p.exists() else None) for n, p in {
    "membership": cc.membership_store(tp), "gate_history": live / cc.GATE_HISTORY_REL,
    "comparisons": cc.record_store(tp)}.items()})
for phase, s, e in [("2026-Q3", "2026-07-01", "2026-09-30"), ("2026-Q4", "2026-10-01", "2026-12-31")]:
    rec = cc.compare(live, table_path=tp, phase=phase, start=s, end=e)
    rec.pop("signature")
    print(json.dumps(rec, indent=1, sort_keys=True))
