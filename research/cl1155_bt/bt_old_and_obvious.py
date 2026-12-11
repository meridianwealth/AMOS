import sys, importlib.util, json, collections
sys.path.insert(0, '.')
live = 'C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/loop_state/bg_progress.jsonl'
spec = importlib.util.spec_from_file_location('old_ps', sys.argv[1]); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
try:
    old.recut_from_bg_progress(live, recut_on='2026-12-11'); print('OLD: no raise')
except old.SeedingMisuse as e:
    print('OLD raises:', str(e)[:120])
# obvious fix: default every unnamed kind to EXCLUDED. Simulate a hit kind renamed ("judged:" -> "judged2:")
from adaptive_apex.prospecting import presence_seeding as P
hits = lost = 0
for line in open(live, encoding='utf-8'):
    try: r = json.loads(line)
    except Exception: continue
    o = r.get('outcome'); c = r.get('cell', '')
    if not isinstance(o, str) or '|' not in c: continue
    if P.classify(o) == 'hit':
        hits += 1
        renamed = o.replace('judged:', 'judged2:', 1)
        if P.classify(renamed) is None: lost += 1
print(f'catch-all fix: of {hits} cell hits, {lost} would be silently EXCLUDED under one renamed prefix (the strict refusal raises instead)')
