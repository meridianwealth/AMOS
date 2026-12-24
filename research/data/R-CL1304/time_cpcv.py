"""F300 / CL-1304: wall time of the CPCV reading against the door's anchored refit, on the planted
station world of tests/test_cl697_fold_refit.py at n bars, with a pass-through selector (the
station rebuild and merge only; the live selector's screen is extra per call, x15 against x5)."""
import sys, time
sys.path.insert(0, ".")
from tests.test_cl697_fold_refit import _world
from adaptive_apex.research import fold_refit as fr
for n in (1200, 4000, 7000):
    _, sb = _world(n=n)
    sel = lambda t: (True, "")
    t0 = time.perf_counter(); a = fr.refit_reading(sb, sel, purge=64, embargo=64); t1 = time.perf_counter()
    c = fr.cpcv_reading(sb, sel, purge=64, embargo=64); t2 = time.perf_counter()
    d = c.record()["distribution"]
    print(f"n={n} dev_n={sb.dev_n} anchored {t1-t0:.3f}s cpcv {t2-t1:.3f}s ratio {(t2-t1)/max(t1-t0,1e-9):.1f} "
          f"paths {d['paths_formed']} positive {d.get('positive')} min {d.get('min'):.4f} max {d.get('max'):.4f} "
          f"wf {a.walk_forward_only()['sharpe_per_bar']:.4f}")
