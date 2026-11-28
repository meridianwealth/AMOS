"""FOLLOW-UP, CHOSEN AFTER SEEING THE 30-NAME RESULT, so it carries no
pre-registered rule of its own: the same shipped streams and test on 150 names,
12-1 monthly only, null, mom_MID and mom_HIGH.  Question: does a wider bucket,
which cuts the top third's idiosyncratic noise, let R-CL-28's gate see the
premium?  Read against D3's 0.50 for comparison only.  No real return read."""
import sys, importlib.util
sys.path.insert(0, ".")
sp = importlib.util.spec_from_file_location("base", "artifacts/multi_conventions_2026-11-06/mc_pooled_conventions.py")
B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
B.N = 150
B.ARMS = {"12_1_monthly": (252, 21, 21)}
B.WORLDS = {"null": 0.0, "mom_MID": 4e-4, "mom_HIGH": 8e-4}
B.run(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
