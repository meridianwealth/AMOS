import sys, os, time
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.governance import locked_append as LA
path, ready = sys.argv[1], sys.argv[2]
with LA.pair_lock(path, timeout=5):
    open(ready, "w").write(str(os.getpid()))
    time.sleep(100000)
