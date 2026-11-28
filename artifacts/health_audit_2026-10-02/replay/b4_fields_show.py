import json, sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, 'b4_fields.json'), encoding='utf-8'))
for store in sys.argv[1:]:
    filt = None
    if '~' in store:
        store, filt = store.split('~', 1)
    for name, fields in d.items():
        if store not in name:
            continue
        print('=====', name)
        for p, v in fields.items():
            if filt and filt not in p:
                continue
            tops = '; '.join(f"{t[0][:70]!r}x{t[1]}" for t in v['top'][:5])
            print(f"  {p:<60} n={v['n']} distinct={v['distinct']} :: {tops}")
