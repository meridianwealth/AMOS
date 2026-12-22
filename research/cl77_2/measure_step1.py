"""R-CL77-2 step 1 measurement (F08 / CL-77, session A9, 2026-12-22): the creation
sweep's SCREEN looks per calendar-quarter phase on the live pool, read-only.

Streams `data/trials/kc4_pool.jsonl` (an event log: REGISTERED, RESOLVED...)
by line, keeping SCREEN- trials only: the phase of each look (registration
date, calendar quarter: `prospecting/phase_calendar.PHASE_BASIS`), its last
resolution's p (`look_ledger.p_from_summary`), and the phase-end control BHY
would give at the 999-draw floor. Deterministic; no clock.
"""
import collections, json, sys
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A9")
from adaptive_apex.research import look_ledger as LL

POOL = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\trials\kc4_pool.jsonl"
date, summ, kinds = {}, {}, collections.Counter()
with open(POOL, encoding="utf-8") as fh:
    for line in fh:
        if '"SCREEN-' not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        tid = str(r.get("trial_id", ""))
        if not tid.startswith("SCREEN-"):
            continue
        kinds[r.get("event")] += 1
        if r.get("date") and tid not in date:
            date[tid] = str(r["date"])
        if r.get("result_summary"):
            summ[tid] = r["result_summary"]

def phase(d):
    y, m = d[:4], int(d[5:7]) if len(d) >= 7 and d[5:7].isdigit() else 0
    return f"{y}Q{(m - 1) // 3 + 1}" if m else "undated"

print("events", dict(kinds))
by = collections.defaultdict(list)
for tid, d in date.items():
    by[phase(d)].append(LL.Look(trial_id=tid, p_value=LL.p_from_summary(summ.get(tid))))
for ph in sorted(by):
    looks = by[ph]
    ps = [lk.p_value for lk in looks if lk.p_value is not None]
    floor = sum(1 for p in ps if p <= 0.0011)
    c = LL.phase_end_control(looks, phase=ph)
    print(f"{ph}: looks {c.m}, with p {c.m_measured}, p<=0.05 {c.per_look_passes}, at the 999-draw floor {floor}; "
          f"BHY discoveries {len(c.discoveries)}, BH {len(c.bh_discoveries)}; lone-discovery bar "
          f"{LL.bhy_power_floor(c.m):.2e}, draws needed {LL.draws_needed(c.m):,}")
