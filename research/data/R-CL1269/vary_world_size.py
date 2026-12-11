"""CL-1269 break test, 'vary the world size': visit_boundary over series of 40 to 40,000
rows, daily and 4h, grown by 0 to 300% after the reservation, and with 0 to 900 bars inserted
before the boundary. Invariants: LOCATED; development all dated before boundary_date; the
holdout begins on boundary_date; the holdout never shrinks below the first visit's."""
import datetime as dt
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.research import holdout as ho
from adaptive_apex.research import holdout_reservation as hr

rng = random.Random(1269)
checked = bad = 0
for n in (40, 120, 1000, 5000, 40000):
    for per_day in (1, 6):
        for grow in (0.0, 0.5, 3.0):
            for ins in (0, 37, 900):
                days = n // per_day + 2
                d0 = dt.date(2000, 1, 3)
                stamps = []
                for k in range(days):
                    d = (d0 + dt.timedelta(days=k)).isoformat()
                    stamps += ([d] if per_day == 1 else [f"{d}T{h:02d}:00" for h in range(0, 24, 4)])
                first = [(s, 0.0) for s in stamps[:n]]
                b = ho.boundary_for_dated(first)
                res = hr.Reservation("W", "1d", first[-1][0][:10], b.total, b.index,
                                     b.boundary_label[:10], "2026-12-11", "test")
                extra = int(n * grow)
                later = []
                d = dt.date.fromisoformat(first[-1][0][:10]) + dt.timedelta(days=1)
                while len(later) < extra:
                    later.append((d.isoformat(), 0.0)); d += dt.timedelta(days=1)
                inserted = sorted((f"{(d0 + dt.timedelta(days=rng.randrange(0, max(1, (n // per_day) // 2)))).isoformat()}T23:59:{j % 60:02d}", 0.0) for j in range(ins)) if per_day == 6 else []
                if per_day == 1 and ins:
                    inserted = [((d0 - dt.timedelta(days=ins - j)).isoformat(), 0.0) for j in range(ins)]
                rows = sorted(first + later + inserted)
                vb = ho.visit_boundary(rows, res)
                checked += 1
                ok = (vb.state == ho.VISIT_LOCATED
                      and all(r[0][:10] < res.boundary_date for r in rows[:vb.index])
                      and rows[vb.index][0][:10] == res.boundary_date
                      and (len(rows) - vb.index) >= (n - b.index) + extra)
                if not ok:
                    bad += 1
                    print("FAIL", n, per_day, grow, ins, vb.as_dict())
print(f"worlds checked {checked}, invariant broken {bad}")
