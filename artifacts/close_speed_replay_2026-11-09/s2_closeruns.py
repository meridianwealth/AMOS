import re, json, sys
from pathlib import Path
D = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\governance\close_runs")
G = re.compile(r"^  gate (\S+): (\w+) rc \S+ in ([\d.]+) s")
E = re.compile(r"export ([0-9a-f]{12})")
W = re.compile(r"gate-slot WAIT (\S+): (\d+) s waited")
for f in sorted(D.glob("*.txt")):
    secs = []; cur = None; waits = {}; nexp = 0
    for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
        m = E.search(line)
        if m:
            nexp += 1; cur = ("head" if nexp == 1 else "base" if nexp == 2 else "attr", m.group(1)); secs.append([cur, 0.0, 0, {}]); continue
        m = G.match(line)
        if m and secs:
            secs[-1][1] += float(m.group(3)); secs[-1][2] += 1
            secs[-1][3][m.group(2)] = secs[-1][3].get(m.group(2), 0) + 1
        m = W.search(line)
        if m: waits[m.group(1)] = max(waits.get(m.group(1), 0), int(m.group(2)))
    tot = {}
    for (k, c), s, n, v in secs:
        tot.setdefault(k, [0, 0]); tot[k][0] += s; tot[k][1] += n
    print(f.name, {k: (round(v[0]/3600, 2), v[1]) for k, v in tot.items()}, "exports", nexp, "max-slot-wait-h", round(sum(waits.values())/3600, 2))
