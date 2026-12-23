"""CL-1603 gate G2 diagnosis (not the gate): for seed 1603's SHIPPED worlds, record at the moment of each drop
whether the dropped session is in the reading's live names (a true false drop), and count drops whose session
is resumed later in the same tick (alive at the tick's end, the gate's G2 reading)."""
import sys
sys.path.insert(0, '.')
sys.path.insert(0, 'scripts')
import mc_cl1603_dead_waiter as G
from adaptive_apex.governance import fold_claims as FCL
orig = FCL._drop_gone_rows
stats = {"drops": 0, "dropped_while_in_live_names": 0}
def wrapped(ledger, st, reading, **kw):
    out = orig(ledger, st, reading, **kw)
    names = set((reading or {}).get("names") or ())
    stats["drops"] += len(out)
    stats["dropped_while_in_live_names"] += sum(1 for s, c in out if s in names)
    return out
FCL._drop_gone_rows = wrapped
fd = 0
for i in range(200):
    r = G.world(1603, i, True)
    fd += r["false_drop"]
print("seed 1603 SHIPPED, 200 worlds:", stats, "end-of-tick false_drop (gate G2 reading):", fd)
