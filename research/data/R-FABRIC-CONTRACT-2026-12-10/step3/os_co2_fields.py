"""Read-only C-O2 / C-O3 / C-O4: per-field non-blank share over today's table rows."""
import json, sys, re, collections as C
t = json.load(open(sys.argv[1])); rows = t['rows']; n = len(rows)
print("table keys:", sorted(k for k in t if k != 'rows'), {k: t[k] for k in t if k != 'rows'})
keys = C.Counter(k for r in rows for k in r); print("row keys:", dict(keys))
def nb(v): return v is not None and v != '' and v != {} and v != []
for k in sorted(keys): print(f"  {k}: {sum(nb(r.get(k)) for r in rows)}/{n}")
sk = C.Counter(k for r in rows for k in (r.get('stamps') or {})); print("stamp keys:", dict(sk))
for k in ['vol_regime_label','liquidity_tier','movement','spread_tier','timeframe_labels','stamped_on']:
    vals = [r['stamps'].get(k) for r in rows]
    unm = sum(1 for v in vals if isinstance(v, str) and v.startswith('unmeasured'))
    print(f"  stamps.{k}: present {sum(nb(v) for v in vals)}/{n}, declared unmeasured {unm}")
print("stamped_on values", C.Counter(r['stamps'].get('stamped_on') for r in rows))
print("screen_ref has a (date):", sum(bool(re.search(r'\(\d{4}-\d{2}-\d{2}\)$', r['screen_ref'] or '')) for r in rows), "/", n)
print("screen_status", C.Counter(r['screen_status'] for r in rows))
print("rank_basis has rank i/n:", sum(bool(re.search(r'rank \d+/\d+', r['rank_basis'] or '')) for r in rows))
print("rank_basis has bars count:", sum(bool(re.search(r'over \d+ bars', r['rank_basis'] or '')) for r in rows))
lab = C.Counter(); bad = []
for r in rows:
    for bar, L in (r['stamps'].get('timeframe_labels') or {}).items():
        lab[(r['asset_class'], bar, L['label'])] += 1
        m = re.search(r'median range ([0-9.]+) >= 1.0x toll ([0-9.]+)', L['basis']) or re.search(r'median range ([0-9.]+) < 1.0x toll ([0-9.]+)', L['basis'])
        if m:
            ok = (float(m.group(1)) >= float(m.group(2))) == (L['label'] == 'SUITABLE')
            if not ok: bad.append((r['instrument'], L))
print("timeframe labels", dict(lab), "label disagrees with own basis:", len(bad))
print("index_value == daily vol in rank_basis:", sum(abs(r['index_value'] - float(re.search(r'daily vol ([0-9.]+)', r['rank_basis']).group(1))) < 1e-5 for r in rows), "/", n)
print("bucket_id null:", sum(r['bucket_id'] is None for r in rows), "by class", C.Counter(r['asset_class'] for r in rows if r['bucket_id'] is None))
