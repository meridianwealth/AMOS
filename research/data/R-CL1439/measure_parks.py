"""R-CL1439 measurement (prints only): every park event on the live board, its recorded rows, the writer's
reading today (tools/assignments._open_rows at HEAD) and the dispatcher's reading (live_open_of + noted)."""
import json, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from adaptive_apex.governance import dispatcher as D, handoff_check as HC, live_root as LR
from adaptive_apex.governance import assignments as AS
import importlib.util
spec = importlib.util.spec_from_file_location("tools_assignments", REPO / "tools" / "assignments.py")
TA = importlib.util.module_from_spec(spec); spec.loader.exec_module(TA)
live = Path(LR.live_root(REPO))
events = [json.loads(l) for l in (live / "data/governance/assignments/assignments.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
parks = [(i, e) for i, e in enumerate(events) if e.get("parked")]
print(f"board events {len(events)}; release events carrying a park {len(parks)}")
reader = D.live_open_of(noted=HC.noted_reader())
seen = {}
for i, e in parks:
    seen[e["cluster"]] = (i, e)
agree = differ = 0
for k, (i, e) in sorted(seen.items()):
    rec = sorted(e["parked"]["rows"])
    try:
        w = sorted(TA._open_rows(k))
    except Exception as exc:
        w = f"unread {exc}"
    r = reader(k)
    r = None if r is None else sorted(f"CL-{x}" for x in r)
    same = (w == r)
    agree += same; differ += (not same)
    print(f"{k:42s} line {i+1:5d} recorded {rec}\n{'':42s} writer   {w}\n{'':42s} reader   {r}  {'AGREE' if same else 'DIFFER'}")
print(f"latest park per cluster: {len(seen)}; writer==reader {agree}; differ {differ}")
