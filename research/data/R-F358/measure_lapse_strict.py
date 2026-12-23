"""R-F358 step 1: forward strategies with a member whose register row is past W days at DATE
(a lapsed row read as LAPSED, never falling through to the undated universe string).

py -3.14 research/data/R-F358/measure_lapse_strict.py LIVE_ROOT DATE [DATE ...]
Read only; no clock (S8)."""
import json, sys
from datetime import date
from pathlib import Path
ROOT = str(Path(__file__).resolve().parents[3]); sys.path.insert(0, ROOT)
from adaptive_apex.testing import forward_holds as FH
from adaptive_apex.compliance import instrument_screening as IS
lv = Path(sys.argv[1])
strategies = [json.loads(l) for l in (lv/"data/tester/registry.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
st = IS.standing(str(lv/"data/compliance/screening_register.jsonl"))
uni = FH._universe(str(lv))
out = {"strategies": len(strategies)}
members_all = sorted({m for s in strategies for m in FH._members(s)})
src = {"register_exact": 0, "register_base": 0, "universe_only": 0}
for m in members_all:
    u = m.upper()
    if u in st: src["register_exact"] += 1
    elif "." in u and u.split(".")[0] in st: src["register_base"] += 1
    else: src["universe_only"] += 1
out["distinct_members"] = len(members_all); out["member_source"] = src
for d in sys.argv[2:]:
    d0 = date.fromisoformat(d)
    for w in (120, 184):
        held = 0
        for s in strategies:
            for m in FH._members(s):
                u = m.upper(); r = st.get(u) or (st.get(u.split(".")[0]) if "." in u else None)
                if r and (d0 - date.fromisoformat(r["screened_on"])).days > w:
                    held += 1; break
        out[f"{d} window={w}"] = held
print(json.dumps(out, indent=1))
