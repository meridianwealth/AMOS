"""R-CL77-2, shorter phase (F08 / CL-77, A9, 2026-12-23): Hussain, "three months is too much time".
The same live pool step 3 read, cut into phases of a quarter, a month, a week and a 30-day rolling
window, keyed by the look's REGISTRATION (run) date. Per phase length: looks per phase (m), the
families per year, the draws a lone BHY discovery needs (`draws_needed`), the CPU a day of running
every floor look to it, the per-look p a lone discovery needs, and the BHY discoveries over each
phase's p vector with floor looks entered at the floor their topped-up stream reaches
(1 / (draws_needed + 1)) -- an upper bound, since a floor look's true p is unknown above that.
Read-only; no clock; deterministic.
"""
import collections, datetime as dt, json, math, sys
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A9")
from adaptive_apex.research import look_ledger as LL
POOL = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\trials\kc4_pool.jsonl"
US_PER_DRAW = 166e-6     # R-CL77-1's measured draw cost (as step 3)
reg, p = {}, {}
with open(POOL, encoding="utf-8") as fh:
    for line in fh:
        if '"SCREEN-' not in line:
            continue
        r = json.loads(line)
        tid = r.get("trial_id", "")
        if r.get("event") == "REGISTERED":
            reg[tid] = str(r.get("registered_at") or r.get("recorded_at") or r.get("date") or "")[:10]
        if r.get("result_summary"):
            v = LL.p_from_summary(r["result_summary"])
            if v is not None:
                p[tid] = v
looks = sorted((reg[t], t, v) for t, v in p.items() if reg.get(t))
d0 = dt.date.fromisoformat(looks[0][0]); d1 = dt.date.fromisoformat(looks[-1][0])
span = (d1 - d0).days + 1
print(f"q = {LL.PHASE_FDR_LEVEL}; {len(looks)} calibrated looks with a run date, {looks[0][0]} .. {looks[-1][0]} ({span} days)")
per_day = len(looks) / span

def key(day, length):
    d = dt.date.fromisoformat(day)
    if length == "quarter":
        return f"{d.year}-Q{(d.month - 1) // 3 + 1}"
    if length == "month":
        return f"{d.year}-{d.month:02d}"
    if length == "week":
        y, w, _ = d.isocalendar(); return f"{y}-W{w:02d}"

def bhy(ps, q):
    m = len(ps); cm = sum(1.0 / i for i in range(1, m + 1))
    s = sorted(ps); k = 0
    for i, v in enumerate(s, 1):
        if v <= i * q / (m * cm):
            k = i
    return k

print(f"{'length':8s} {'days':>5s} {'fam/yr':>6s} {'m/phase':>8s} {'draws_needed(1.5m)':>19s} {'min/floor-look':>14s} "
      f"{'floor CPU min/day':>17s} {'lone p needed':>13s} {'BHY disc/yr (ub)':>16s} {'readable after':>14s}")
for length, days in (("quarter", 91), ("month", 30.4), ("week", 7)):
    fam = collections.defaultdict(list)
    for d, t, v in looks:
        fam[key(d, length)].append(v)
    full = [k for k in fam]
    m = per_day * days
    need = LL.draws_needed(int(math.ceil(1.5 * m)))
    floor_p = 1.0 / (need + 1)
    disc = 0
    for k, vs in fam.items():
        vs2 = [floor_p if v <= 0.0011 else v for v in vs]
        disc += bhy(vs2, LL.PHASE_FDR_LEVEL)
    disc_yr = disc * 365.0 / span
    fl_day = sum(1 for _, _, v in looks if v <= 0.0011) / span
    cm = sum(1.0 / i for i in range(1, int(m) + 1))
    print(f"{length:8s} {days:5.0f} {365/days:6.1f} {m:8.0f} {need:19,d} {need*US_PER_DRAW/60:14.2f} "
          f"{fl_day*need*US_PER_DRAW/60:17.1f} {LL.PHASE_FDR_LEVEL/(m*cm):13.2e} {disc_yr:16.0f} {days:11.0f} d")
# rolling 30-day window: how many families each look belongs to
print(f"rolling 30-day window, closed daily: each look sits in 30 overlapping families; m per family {per_day*30:.0f}; "
      f"a look is tested 30 times against shifting neighbours, so no single family's BHY bounds the year's FDR")
