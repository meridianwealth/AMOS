# DISCIPLINE helper: INDEX_VALUE rows for listed patches on listed days (read-only)
import json,sys
p=sys.argv[1]; days=set(sys.argv[2].split(',')); pats=set(sys.argv[3].split(','))
for l in open(p,encoding='utf-8'):
    r=json.loads(l)
    if r['event']=='INDEX_VALUE' and r['recorded_on'] in days and (r['patch_id'] in pats or 'all' in pats):
        print(r['recorded_on'], r['patch_id'], round(r['expected_value'] or 0,4), '|', (r['ev_basis'] or '')[:150], '|', (r['findings'] or '')[:250])
