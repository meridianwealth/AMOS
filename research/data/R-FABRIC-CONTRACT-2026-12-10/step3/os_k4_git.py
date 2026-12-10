"""Read-only: K4 from a past screen_buckets.json (git show to stdin) against that date's universe snapshot."""
import json, sys, collections as C
day, udir = sys.argv[1], sys.argv[2]
try: sb = json.load(sys.stdin)
except Exception as e: print(day, "unreadable", e); sys.exit()
vs = sb.get('verdicts') if isinstance(sb, dict) else sb
vs = {(v['instrument'], v['venue']): v for v in vs}
try: nodes = json.load(open(f"{udir}/universe_u-{day}.json"))['nodes']
except Exception as e: print(day, "no universe", e); sys.exit()
el = C.Counter(n['asset_class'] for n in nodes); sc = C.Counter(); pe = C.Counter()
for n in nodes:
    v = vs.get((n['instrument'], n['venue']))
    if v and v['bucket'] != 'pending_screen': sc[n['asset_class']] += 1
    elif v: pe[n['asset_class']] += 1
print(day, f"ALL {sum(sc.values())}/{sum(el.values())}", {c: f"{sc[c]}/{el[c]}" for c in sorted(el)}, "pending", dict(pe), "verdicts", len(vs))
