"""F345 / CL-1562: print, for each of the 8 settles, the defined ids' RULINGS context and every sentence that
rules each id (later addenda, or the provisional's own dated notes), so each settle is read by hand."""
import re, sys
sys.path.insert(0, ".")
from adaptive_apex.health import governance_interval as G
t = open("MILESTONE_LEDGER.md", encoding="utf-8").read(); A = dict(G._addenda(t))
S = {"ADD-811": ["R-CL282-1", "R-CL282-2"], "ADD-1139": ["R-CL530-1"], "ADD-1140": ["R-CL638-1"],
     "ADD-1159": ["R-CL544-1"], "ADD-1182": ["R-CL381-1"], "ADD-1202": ["R-F87-1", "R-F87-2", "R-F87-3", "R-F87-4"],
     "ADD-1244": ["R-CL246-1"], "ADD-1659": ["R-CL100-1"]}
for pid, ids in S.items():
    n = int(pid[4:]); line = " ".join(G._RULINGS_LINE.search(A[n]).group(1).split())
    print("=" * 100); print(pid, "RULINGS:", line[:400])
    for r in ids:
        for k, body in G._addenda(t):
            if k < n: continue
            for s in re.split(r"(?<=[.;])\s+|\n", body):
                if r in G._ruled_in(s) and not (G._WAITING.search(s) or G._NOT_RULED.search(s) or G._PARTIAL.search(s)):
                    print(f"  {r} ruled at {k}: {s[:300]}")
                    break
