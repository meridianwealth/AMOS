import sys
sys.path.insert(0, "tools"); sys.path.insert(0, ".")
import fold_clusters as fc
from adaptive_apex.governance.id_registry import CL_DISPOSITION
live = fc.open_rows(); idx = fc._index(None)
byid = {i.local: i for i in idx.issuances if i.prefix == "CL"}
todo = [c for c in fc.CLUSTERS if c.rows and fc.open_in(c, live)]
stat = [c for c in todo if any(fc.status_reads_open(byid[r]) for r in fc.open_in(c, live) if r in byid)]
print("to do", len(todo), "status-OPEN row", len(stat), "disposition-only", len(todo) - len(stat))
