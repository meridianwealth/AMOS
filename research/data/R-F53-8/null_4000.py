"""F53 hand #8 break test, item 1 at a larger N (session A10, 2026-12-22): the SHIPPED O5h's false-MET rate under
the null (iid normal excess, sd 0.00992 a period, the audit's measured sd; 12 windows of 63), 4,000 worlds on each
of two fresh seeds chosen before the run. Run: py -3.14 research/data/R-F53-8/null_4000.py"""
import json, random, sys
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.health import s42_instruments as S
d0 = date(2026, 11, 17)
ds = [(d0 + timedelta(days=i)).isoformat() for i in range(S.WINDOW * 12)]
out = {}
for seed in (88123, 4417):
    rng = random.Random(seed); met = 0; N = 4000
    for _ in range(N):
        met += S.group_sequential([(d, rng.gauss(0.0, 0.00992), 0.0) for d in ds])[0] == S.MET
    out[str(seed)] = {"worlds": N, "false_met": met / N}
(Path(__file__).parent / "null_4000.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
print(out)
