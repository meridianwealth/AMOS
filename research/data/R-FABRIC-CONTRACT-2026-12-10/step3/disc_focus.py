# DISCIPLINE helper: print FOCUS_DECISION / SHADOW_* / BUDGET_REALLOCATION rows for given days (read-only)
import json,sys
p=sys.argv[1]; days=set(sys.argv[2].split(',')); kinds=set(sys.argv[3].split(','))
for l in open(p,encoding='utf-8'):
    r=json.loads(l)
    if r['event'] in kinds and (r['recorded_on'] in days or 'all' in days):
        r.pop('cost_vector',None)
        print(json.dumps(r)[:int(sys.argv[4]) if len(sys.argv)>4 else 1500])
