"""CL-1452 measurement: every path a close run's estate copy lost to a vanish ([WinError 2])."""
import os, re, sys, collections
d = sys.argv[1]
pat = re.compile(r"\('([^']+)', '[^']+', '\[WinError 2\]")
runs, kinds = collections.Counter(), collections.Counter()
for n in sorted(os.listdir(d)):
    t = open(os.path.join(d, n), encoding="utf-8", errors="replace").read()
    hits = pat.findall(t)
    if not hits:
        continue
    runs[n] = len(hits)
    for h in hits:
        b = os.path.basename(h.replace("\\\\", "\\"))
        k = ("pid.tmp" if re.search(r"\.\d+\.tmp$", b) else ".pending" if b.endswith(".pending")
             else "_handoff_head__" if b.startswith("_handoff_head__") else "other:" + b)
        kinds[k] += 1
        print(n, "|", h.replace("\\\\", "\\")[-110:])
print("runs:", len(runs), dict(runs)); print("kinds:", dict(kinds))
