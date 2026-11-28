import re, json, sys
from pathlib import Path
D = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\governance\promotion_runs")
H = re.compile(r"^PROMOTE ([0-9a-f]{12}) \(HEAD\) on (\d{4}-\d\d-\d\d)")
G = re.compile(r"^  gate (\S+): (\w+) rc \S+ in ([\d.]+) s")
out = []
for f in sorted(D.glob("*.log")):
    cur = None; n = 0
    for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
        m = H.match(line)
        if m: cur = (m.group(1), m.group(2)); n += 1; continue
        m = G.match(line)
        if m and cur:
            out.append({"commit": cur[0], "on": cur[1], "gate": m.group(1), "verdict": m.group(2),
                        "seconds": float(m.group(3)), "side": "promo", "file": f.name, "attempt": n})
json.dump(out, open(Path(sys.argv[1]) / "promo_rows.json", "w"))
import collections
print(len(out)); print(collections.Counter((r["file"], r["commit"][:8], r["attempt"]) for r in out))
print(round(sum(r["seconds"] for r in out)/3600, 1), "gate-hours in promotions")
