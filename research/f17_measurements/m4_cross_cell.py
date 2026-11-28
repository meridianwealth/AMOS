"""M4 (F17 / CL-07): the summed-per-cell count treats cells as independent. How far
off is that? Screen keys beyond the sweep cells; and ONC over a seeded sample of
daily cells' book candidates against the sample's nominal size. Snapshot only."""
import collections
import json
import random
import re
import sys

sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, "C:/t/f17")
sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/scripts")
from m2_convention_persistence import load, member_returns  # noqa: E402
import run_specifications as rs  # noqa: E402
from adaptive_apex.research.trial_clustering import cluster_trials  # noqa: E402

POOL = "C:/t/f17/m/kc4_pool.jsonl"
screens, sweep = set(), set()
srx = re.compile(r"^SCREEN-(.+)-\d{4}-\d{2}-\d{2}")
for line in open(POOL, encoding="utf-8"):
    r = json.loads(line)
    if not r.get("event", "").startswith("REGISTERED"):
        continue
    if r.get("trial_type") == "episode":
        m = srx.match(r["trial_id"])
        if m:
            screens.add(m.group(1))
    elif r.get("trial_type") == "sweep variant":
        ibs = (r.get("instrument_bar_size") or "").split()
        if len(ibs) == 2:
            sweep.add((ibs[1], r.get("family"), ibs[0]))
print("distinct screen keys", len(screens), "sweep cells", len(sweep))

daily = sorted(c for c in sweep if c[0] == "1d" and c[1] in rs.SINGLE and c[1] in rs.GRIDS)
rng = random.Random(20261104)  # chosen a priori: the measurement's date
rng.shuffle(daily)
for size in (60, 150, 300):
    series = {}
    for _, fam, sym in daily:
        if len(series) >= size:
            break
        ser = load(sym)
        if not ser or len(ser) < 1500:
            continue
        try:
            series[f"{fam}|{sym}"] = member_returns(ser, fam, rs.GRIDS[fam][1], 0.002)
        except Exception:
            continue
    c = cluster_trials(series)
    print(f"sample {len(series)} cells: effective {c.effective_trials} "
          f"nominal {c.nominal_trials} method {c.method} reason {c.reason!r}")
    sys.stdout.flush()
