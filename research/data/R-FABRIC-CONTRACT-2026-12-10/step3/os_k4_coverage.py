"""Read-only K4: screened/eligible by class per universe snapshot, using the
CURRENT screen_buckets.json verdicts with screened_on <= snapshot date
(a lower bound for past dates: a later re-screen overwrites the earlier date)."""
import json, sys, glob, os, collections as C
D = sys.argv[1]
sb = {(v['instrument'], v['venue']): v for v in json.load(open(f"{D}/screen_buckets.json"))['verdicts']}
exp = C.Counter('none' if v.get('valid_until') is None else v['valid_until'] < '2026-12-10' for v in sb.values()); print("verdicts expired before 2026-12-10:", exp)
files = sorted(glob.glob(f"{D}/universe_u-*.json"))
pick = [f for f in files if os.path.basename(f)[11:21] in ('2026-09-01','2026-09-08','2026-09-09','2026-09-18','2026-10-01','2026-10-15','2026-11-01','2026-11-15','2026-11-20','2026-12-01','2026-12-10')]
for f in pick:
    day = os.path.basename(f)[11:21]
    nodes = json.load(open(f))['nodes']
    elig = C.Counter(); scr = C.Counter(); appr = C.Counter(); pend = C.Counter()
    for n in nodes:
        c = n['asset_class']; elig[c] += 1
        v = sb.get((n['instrument'], n['venue']))
        if v and v['screened_on'] <= day:
            if v['bucket'] in ('approved', 'rejected_permanent', 'rejected'): scr[c] += 1
            if v['bucket'] == 'approved': appr[c] += 1
            if v['bucket'] == 'pending_screen': pend[c] += 1
    tot_e = sum(elig.values()); tot_s = sum(scr.values())
    print(day, f"ALL {tot_s}/{tot_e}={tot_s/tot_e:.3f}", {c: f"{scr[c]}/{elig[c]}" for c in sorted(elig)}, "pending", dict(pend))
