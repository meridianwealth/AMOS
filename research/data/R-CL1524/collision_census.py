# R-CL1524 step 1: census of R24 collision days over scripts/mc_*.py (session A13, 2026-12-23). Run from the repo root.
import glob, sys, collections
sys.path.insert(0, ".")
from adaptive_apex.governance import r24_seeds as S
n=0; withc=0; after=[]; years=collections.Counter()
for p in sorted(glob.glob("scripts/mc_*.py")):
    d = S.r24_of_source(open(p, encoding="utf-8", errors="replace").read())
    if not isinstance(d, dict): continue
    n += 1; days = S.collision_days(d)
    if days: withc += 1
    for x in days:
        years[x[:7]] += 1
        if x >= "2026-12-01": after.append((p, x))
print("declarations", n, "with collision day", withc); print(sorted(years.items())); print("on/after 2026-12-01:", len(after)); [print(" ", a) for a in after]
