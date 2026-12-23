# R-CL1540 step 1 (session A13, 2026-12-23): per-red localisation time on every close since the CL-878 build
# (2026-11-19), read-only over the live data/governance/close_runs/*run*.txt. Run with the live tree as cwd.
import glob, os, re, statistics, collections
RED = re.compile(r"red cause: (\S+) finished in (\d+) s, (\d+) probe\(s\): (\w+)")
TOTAL = re.compile(r"red cause.*?(?:all|total).*?in (\d+) s", re.I)
reds, per_close = [], {}
for f in sorted(glob.glob("data/governance/close_runs/*run*.txt")):
    m = re.search(r"-(\d{8})T", os.path.basename(f))
    if not m or m.group(1) < "20261119":
        continue
    txt = open(f, encoding="utf-8", errors="replace").read()
    rs = [(n, int(s), int(p), v) for n, s, p, v in RED.findall(txt)]
    if rs:
        reds += [(os.path.basename(f),) + r for r in rs]
        per_close[os.path.basename(f)] = sum(r[1] for r in rs)
secs = [r[2] for r in reds]
print("closes with localisation:", len(per_close), "reds:", len(reds))
if secs:
    q = sorted(secs)
    print("per red s: median", statistics.median(q), "p90", q[int(0.9 * (len(q) - 1))], "max", q[-1])
    pc = sorted(per_close.values())
    print("per close s: median", statistics.median(pc), "p90", pc[int(0.9 * (len(pc) - 1))], "max", pc[-1])
    v = collections.Counter(r[4] for r in reds); print("verdicts:", dict(v))
    unk = [r[2] for r in reds if r[4] == "UNKNOWN"]
    print("UNKNOWN reds: n", len(unk), "seconds total", sum(unk), "share of all localisation seconds", round(sum(unk) / sum(secs), 3))
    for b in (600, 1800, 3600, 7200):
        over = [r for r in reds if r[2] > b]
        print(f"reds over {b} s: {len(over)}; their verdicts {dict(collections.Counter(r[4] for r in over))}; seconds beyond {b}: {sum(r[2] - b for r in over)}")
    print("top 5:", sorted(reds, key=lambda r: -r[2])[:5])
