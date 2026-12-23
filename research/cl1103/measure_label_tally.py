import re, sys, glob, json, os, collections
D = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\governance\close_runs"
pat = re.compile(r"red cause: (tests/\S+?)::\S+ finished in (\d+) s, (\d+) probe\(s\): (\w+)")
by = collections.defaultdict(collections.Counter); secs = collections.defaultdict(int)
for f in glob.glob(os.path.join(D, "*-run*.txt")):
    for line in open(f, encoding="utf-8", errors="replace"):
        m = pat.search(line)
        if m:
            t, s, p, lab = m.groups(); by[t][lab] += 1; secs[t] += int(s)
tot = collections.Counter()
for t, c in by.items(): tot.update(c)
print("ALL", dict(tot), "files", len(by))
watch = sys.argv[1:]
for t in sorted(by, key=lambda t: -sum(by[t].values()))[:25]:
    print(f"{sum(by[t].values()):4d} {dict(by[t])} {secs[t]}s {t}")
