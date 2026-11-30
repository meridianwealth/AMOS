"""F265 / CL-1001: count the active closes whose cluster has OPEN rows now (certain to fail R). Reads the live close
queue, the board and the register; writes nothing."""
import sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.governance import close_queue as CQ, dispatcher as D, assignments as AS
from adaptive_apex.governance import live_root as LR
live = LR.live_root(None)
jobs = CQ.fold(CQ.read(CQ.record_path(live)))
fc = D._tools_module("fold_clusters")
with fc.one_read():
    rows = set(fc.open_rows())
table = {c.key: c for c in fc.CLUSTERS}
state = AS.fold(AS._rows(AS.ledger_path(None)))
q = [j for j in jobs.values() if j.state in CQ.ACTIVE]
print("active closes", len(q), collections.Counter(j.state for j in q))
stale = []
for j in q:
    c = table.get(j.cluster)
    op = list(fc.open_in(c, rows)) if c else None
    h = state.get(j.cluster); a = h[-1] if h else None
    if op:
        stale.append((j.id, j.cluster, j.session, a.state if a else None, a.session if a else None, op))
print("stale (open rows now)", len(stale), "clusters", len({s[1] for s in stale}))
for s in stale: print(" ", s[0], s[2], s[3], s[4], "rows", ",".join(s[5][:6]), "+%d" % max(0, len(s[5])-6))
dup = collections.Counter(j.cluster for j in q); print("clusters with >1 active close", {k:v for k,v in dup.items() if v>1})
