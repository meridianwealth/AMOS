"""F345 / CL-1562: for each newly settled provisional, its ids and the own-note sentence that rules each."""
import re, sys
sys.path.insert(0, ".")
from adaptive_apex.health import governance_interval as G
t = open("MILESTONE_LEDGER.md", encoding="utf-8").read(); A = dict(G._addenda(t))
ps = {p.id: p for p in G.ledger_provisionals(t)}
for pid in sys.argv[1:]:
    p = ps[pid]; n = int(pid[4:]); own = G.own_note_rulings(t, n)
    print("=" * 90); print(pid, "rids", p.rids, "own-note ruled", sorted(own & set(p.rids)))
    print("  RULINGS:", p.ruling_text[:300])
    m = G._RULINGS_LINE.search(A[n]); tail = A[n][m.end():]
    for para in tail.split("\n"):
        if G._OWN_NOTE.match(para) and any(r in para for r in p.rids):
            print("  NOTE:", para[:330])
