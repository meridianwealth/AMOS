"""R-CL616-7 tracker, step 1 (session A3, 2026-12-04): after a two-ask turn end, which ask came NEXT?

Read-only over the live record data/governance/coordinator_checks.jsonl (its first 177 rows, the labelled
ones) and the coordinator transcripts it names. For every one_question row labelled TRUE
(research/rcl616_7/labels.json) the deferred asks are the row's asks after the first. The search starts at
Hussain's next message after the flagged end; the coordinator's later turn ends are read in time order across
every named session with the HEAD counter (coordinator_checks.asks). The first later end carrying an ask that
is not a re-ask of the FIRST ask is classed:
  BOTH  the pair asked again together (first and deferred);
  NEXT  the deferred ask comes next, alone;
  JUMP  a different ask comes next: the deferred one was jumped.
Match rule (stated, chosen a priori, and checked by a reader in the note): content-word Jaccard >= 0.5, or a
shared record id (R-..., CL-n, Fnn, B-...). Pairs go to stdout for the reader; counts to stderr.
    py -3.14 research/rcl616_7_tracker/measure_step1.py > research/rcl616_7_tracker/pairs.json
"""
import collections, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from adaptive_apex.governance import coordinator_checks as CC  # noqa: E402

LIVE = r'C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/governance/coordinator_checks.jsonl'
rows = [json.loads(l) for l in open(LIVE, encoding='utf-8') if l.strip()][:177]
labels = json.load(open(os.path.join(ROOT, 'research/rcl616_7/labels.json'), encoding='utf-8'))['labels']
assert len(labels) == 177 and all(l['at'] == r['at'] for l, r in zip(labels, rows))
ID = re.compile(r'\b(?:R-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d+|CL-\d+|F\d{2,3}|B-[\w-]+)\b')
WORD = re.compile(r'[a-z][a-z0-9-]{3,}')
STOP = set('that this with what which your from have will would should there their them they then than into '
           'only also each were been being does done more most some such when where whether here just about '
           'after before over'.split())


def words(s): return {w for w in WORD.findall(s.lower()) if w not in STOP}


def jac(a, b):
    A, B = words(a), words(b)
    return len(A & B) / len(A | B) if A | B else 0.0


def ids(s): return set(ID.findall(s))


sids = sorted({r['session_id'] for r in rows})
base = os.path.expanduser('~/.claude/projects')
events = []  # (ts, sid, kind, text)
for sid in sids:
    for f in glob.glob(os.path.join(base, '*', sid + '.jsonl')):
        for l in open(f, encoding='utf-8', errors='replace'):
            try:
                e = json.loads(l)
            except Exception:
                continue
            m = e.get('message') or {}
            ts = e.get('timestamp') or ''
            if e.get('type') == 'assistant' and m.get('stop_reason') == 'end_turn':
                t = '\n'.join(c.get('text', '') for c in (m.get('content') or [])
                              if isinstance(c, dict) and c.get('type') == 'text')
                if t.strip():
                    events.append((ts, sid, 'reply', t))
            elif e.get('type') == 'user' and not e.get('isMeta'):
                c = m.get('content')
                if isinstance(c, str) and c.strip() and not c.lstrip().startswith('<'):
                    events.append((ts, sid, 'prompt', c))
events.sort()
pairs = []
stats = collections.Counter()
for r, lab in zip(rows, labels):
    if r['check'] != 'one_question' or lab['final'] != 'TRUE':
        continue
    stats['flags_true'] += 1
    first, deferred = r['asks'][0], r['asks'][1:]
    stats['deferred_total'] += len(deferred)
    stats['deferred_with_id'] += sum(1 for d in deferred if ids(d))
    after = [e for e in events if e[0][:19] > r['at'][:19]]
    k0 = next((i for i, e in enumerate(after) if e[2] == 'prompt'), None)
    if k0 is None:
        stats['no_reply_from_him'] += 1
        continue
    dids = set().union(*[ids(d) for d in deferred])

    def is_first(q):
        return jac(q, first) >= 0.5 or bool(ids(q) & ids(first) and not ids(q) & dids)

    def is_def(q):
        return any(jac(q, d) >= 0.5 for d in deferred) or bool(ids(q) & dids)

    found, n = None, 0
    for ts, sid, k, txt in after[k0 + 1:]:
        if k != 'reply':
            continue
        n += 1
        if n > 12:
            break
        a = CC.asks(txt) or ([CC.tail(txt).strip()[-200:]] if '?' in CC.tail(txt) else [])
        if not a or all(is_first(q) for q in a):
            continue
        rest = [q for q in a if not is_first(q)]
        cls = ('BOTH' if any(is_first(q) for q in a) and any(is_def(q) for q in a)
               else 'NEXT' if is_def(rest[0]) else 'JUMP')
        found = {'sid': sid, 'asks': rest[:3], 'n': n, 'class': cls}
        break
    if not found:
        stats['no_later_ask'] += 1
        continue
    stats['session_changed'] += found['sid'] != r['session_id']
    pairs.append({'id': lab['id'], 'at': r['at'], 'first': first[-160:], 'deferred': deferred,
                  'his_reply': after[k0][3][:240], 'next_ask': found['asks'][0], 'class': found['class'],
                  'replies_after': found['n'], 'same_session': found['sid'] == r['session_id'],
                  'jaccard': round(max(jac(found['asks'][0], d) for d in deferred), 3),
                  'week': r['at'] < '2026-11-20T18:44'})
out = dict(stats)
out['pairs'] = len(pairs)
out['class'] = dict(collections.Counter(p['class'] for p in pairs))
out['class_week'] = dict(collections.Counter(p['class'] for p in pairs if p['week']))
print(json.dumps(out), file=sys.stderr)
sys.stdout.reconfigure(encoding='utf-8')
sys.stdout.write(json.dumps({'stats': out, 'pairs': pairs}, ensure_ascii=False, indent=1))
