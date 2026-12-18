"""R-CL1468-1 step 3: summarise the busy-share samples: quantiles, share of samples at or under each ceiling, and
the wait from each sample to the first run of quiet long enough for J5's two arms (about 30 s = 3 samples)."""
import json, sys, statistics
rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
b = [r["busy_share"] for r in rows]
n = len(b); s = sorted(b)
q = lambda p: s[min(n - 1, int(p * n))]
print(f"samples {n} ({rows[0]['at']} .. {rows[-1]['at']}), every {rows[0]['interval_s']} s")
print("quantiles p05 %.3f p25 %.3f p50 %.3f p75 %.3f p95 %.3f min %.3f max %.3f" % (q(.05), q(.25), q(.5), q(.75), q(.95), s[0], s[-1]))
for ceil in (0.10, 0.15, 0.20, 0.25, 0.30, 0.40):
    under = sum(1 for x in b if x <= ceil) / n
    need = 3
    waits = []
    for i in range(n):
        j = i; found = None
        while j + need <= n:
            if all(x <= ceil for x in b[j:j + need]):
                found = j; break
            j += 1
        waits.append(None if found is None else (found - i) * rows[0]["interval_s"])
    got = [w for w in waits if w is not None]
    never = sum(1 for w in waits if w is None)
    med = statistics.median(got) if got else None
    p90 = sorted(got)[int(0.9 * len(got))] if got else None
    print(f"ceiling {ceil:.2f}: share of samples under {under:.3f}; wait to 30 s of quiet: median {med} s, p90 {p90} s, no quiet before the end {never}/{n}")
