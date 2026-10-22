import json, sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, 'b4_flags.json'), encoding='utf-8'))
sel = sys.argv[1] if len(sys.argv) > 1 else None
for r in d['flags']:
    if sel and sel not in r['store'] and sel != r['kind'] and sel != 'ALL':
        continue
    extra = ''
    if r.get('dist'):
        extra = ' dist=' + json.dumps(r['dist'], ensure_ascii=False)[:150]
    print(f"{r['rank']:>3} {r['score']:>6} {r['kind']:<22} {r['store'][:26]:<26} {r['field'][:95]:<95} n={r['rows']} top_n={r['top_n']} share={r['share']} top={str(r['top'])[:60]}{extra}")
