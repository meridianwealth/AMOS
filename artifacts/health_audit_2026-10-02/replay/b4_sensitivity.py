import json, sys, io, os
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
fl = json.load(open(os.path.join(HERE, 'b4_classified_union.json'), encoding='utf-8'))
FOUR = ('EQUAL(value,threshold)', 'VERDICT-CONSTANT', 'CONSTANT', 'DOMINANT')
print('union view, all kinds:', len(fl))
for name, sel in (('the design\'s four stated kinds only', [r for r in fl if r['kind'] in FOUR]),
                  ('four kinds + never-rejects extension', [r for r in fl if r['kind'] in FOUR + ('VERDICT-NEVER-REJECTS',)]),
                  ('generic EQUAL(pair) only', [r for r in fl if r['kind'] == 'EQUAL(pair)'])):
    c = Counter(r['label'].split(':')[0] for r in sel)
    fa = c['DESIGN'] + c['DECLARED-GAP']
    print(f'{name}: flags {len(sel)} -> {dict(c)}; false alarms {fa}/{len(sel)} = {fa / len(sel):.3f}; '
          f'claimed-fault flags {c["CLAIMED"]}; distinct claimed faults {sorted(set(r["label"] for r in sel if r["label"].startswith("CLAIMED")))}')
for thr in (0.90, 0.95, 0.99, 1.0):
    sel = [r for r in fl if r['kind'] in FOUR + ('VERDICT-NEVER-REJECTS',) and (r['share'] >= thr or r['kind'] == 'VERDICT-NEVER-REJECTS')]
    c = Counter(r['label'].split(':')[0] for r in sel)
    print(f'share threshold {thr}: flags {len(sel)} {dict(c)} distinct claimed {sorted(set(r["label"][8:] for r in sel if r["label"].startswith("CLAIMED")))}')
for floor in (10, 20, 100, 1000):
    sel = [r for r in fl if r['rows'] >= floor]
    c = Counter(r['label'].split(':')[0] for r in sel)
    print(f'row floor {floor}: flags {len(sel)} {dict(c)} distinct claimed {sorted(set(r["label"][8:] for r in sel if r["label"].startswith("CLAIMED")))}')
und = [(r['store'], r['field']) for r in fl if r['label'] == 'UNDETERMINED']
print('undetermined:', und)
dg = [(r['store'], r['field']) for r in fl if r['label'] == 'DECLARED-GAP']
print('declared gaps:', dg)
