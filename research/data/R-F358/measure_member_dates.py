"""R-F358 step 3: for each forward member, the newest DATED screening answer any store holds
(register by exact key or base, prospecting buckets by instrument), and its age at DATE.

py -3.14 research/data/R-F358/measure_member_dates.py LIVE_ROOT DATE
Read only; no clock (S8)."""
import collections, json, sys
from datetime import date
from pathlib import Path
ROOT = str(Path(__file__).resolve().parents[3]); sys.path.insert(0, ROOT)
from adaptive_apex.testing import forward_holds as FH
from adaptive_apex.compliance import instrument_screening as IS
from adaptive_apex.prospecting.screening_gate import ScreeningBuckets
lv = Path(sys.argv[1]); d0 = date.fromisoformat(sys.argv[2])
strategies = [json.loads(l) for l in (lv/"data/tester/registry.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
st = IS.standing(str(lv/"data/compliance/screening_register.jsonl"))
bk = collections.defaultdict(list)
for v in ScreeningBuckets.load(lv/"data/prospecting/screen_buckets.json").all_verdicts():
    bk[str(v.instrument).strip().upper()].append(v)
members = sorted({m for s in strategies for m in FH._members(s)})
rows, tally = [], collections.Counter()
for m in members:
    u = m.upper()
    r = st.get(u) or (st.get(u.split(".")[0]) if "." in u else None)
    b = bk.get(u) or bk.get(u.replace(".", "/")) or []
    b = sorted(b, key=lambda v: v.screened_on)[-1] if b else None
    src = "register" if r else "buckets" if b else "universe only"
    on = r["screened_on"] if r else (b.screened_on[:10] if b else None)
    age = (d0 - date.fromisoformat(on)).days if on else None
    tally[(src, "in 120" if age is not None and age <= 120 else "past 120" if age is not None else "undated")] += 1
    rows.append({"member": m, "source": src, "screened_on": on, "age": age,
                 "bucket": getattr(b, "bucket", None), "valid_until": getattr(b, "valid_until", None)})
print(json.dumps({"date": sys.argv[2], "members": len(members),
                  "tally": {f"{a} {b}": n for (a, b), n in sorted(tally.items())}, "rows": rows}, indent=1))
