"""R-CL616-7 step 1: the blind labellers' items, from the coordinator check record (read-only).
Prints the shuffled items as JSON on stdout and the record's hash on stderr; the caller redirects stdout.
    py -3.14 research/rcl616_7/extract_items.py > items.json
"""
import json, hashlib, random, sys

P = r'C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/governance/coordinator_checks.jsonl'
lines = open(P, 'rb').read().splitlines(keepends=True)
raw = b''.join(lines[:177])  # the record as labelled: its first 177 rows (it is append-only and grows)
print('sha256', hashlib.sha256(raw).hexdigest()[:16], 'bytes', len(raw), file=sys.stderr)
rows = [json.loads(l) for l in raw.decode('utf-8').splitlines() if l.strip()]
items = []
for i, r in enumerate(rows):
    if r['check'] == 'one_question':
        items.append({'id': f'Q{i:03d}', 'text': r['decision_end']})
    else:
        items.append({'id': f'Y{i:03d}', 'prompt': r['prompt'], 'open_asks': r['asks']})
rng = random.Random(20261204); rng.shuffle(items)  # order hides date/week membership
sys.stdout.reconfigure(encoding='utf-8')
sys.stdout.write(json.dumps(items, ensure_ascii=False, indent=1))
print(len(items), file=sys.stderr)
