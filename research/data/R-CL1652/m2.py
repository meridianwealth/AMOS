"""R-CL1652-1 step 3 measurement (session A2, 2026-12-24): today's ratified slice from the daemon's own
throughput, read-only on the LIVE tree. Usage: py -3.14 research/data/R-CL1652/m2.py <live root>"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from adaptive_apex.prospecting import exploration_slice as es
root = pathlib.Path(sys.argv[1])
tp = es.measured_throughput(root / "data/loop_state/bg_progress.jsonl")
print("throughput", tp)
c = es.slice_fraction(visits_per_day=tp["visits_per_day"], phase_days=es.DEFAULT_PHASE_DAYS,
                      screen_reach=tp["screen_reach"])
print("slice_fraction at", es.DEFAULT_PHASE_DAYS, "phase days:", round(c, 5))
