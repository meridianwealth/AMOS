"""Routing probe (R4, outside CL-1569's scope): does ONC (cluster_trials default) invent blocs on
INDEPENDENT series of trial-like length? Read-only, synthetic. Seed 20261223."""
import datetime as dt, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.research.trial_clustering import cluster_trials
rng = random.Random(20261223)
for n_trials in (8, 20, 48):
    for n_days in (250, 750, 2600):
        days = []; d = dt.date(2020, 1, 6)
        while len(days) < n_days:
            if d.weekday() < 5: days.append(d.isoformat())
            d += dt.timedelta(days=1)
        effs = []
        for rep in range(5):
            s = {f"t{i}": {k: rng.gauss(0, 0.01) for k in days} for i in range(n_trials)}
            r = cluster_trials(s); effs.append(r.effective_trials)
        print(f"trials {n_trials:2d} days {n_days:4d}: ONC effective {effs} (nominal {n_trials})")
