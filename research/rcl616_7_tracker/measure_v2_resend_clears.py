"""R-CL616-7 tracker, after gate v2's RED (A3, 2026-12-04): how many of the clean run's clears happen before any
message from Hussain after the deferral, i.e. on the history's re-send of the pair (impossible under a block)?
Read-only; replays scripts/mc_rcl616_7_tracker_v2.py's clean reference (5bfffd59). Prints one line."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'scripts')); sys.path.insert(0, os.path.join(HERE, '..', '..'))
import mc_rcl616_7_tracker_v2 as G
from adaptive_apex.governance import coordinator_checks as CC, session_state as S
rows, labels, _ = G.load(); ev = G.events_for(rows)
flags = [(r['at'][:19], r, l['id']) for r, l in zip(rows, labels) if r['check'] == 'one_question' and l['final'] == 'TRUE']
tl = sorted([(t, 0, 'flag', r, f) for t, r, f in flags] + [(t, 1, k, (sid, x), None) for t, sid, k, x in ev],
            key=lambda x: (x[0], x[1]))
tr = G.Tracker(''); rem = None; hq = False; since = {}
for t, _, k, p, f in tl:
    if k == 'flag':
        tr.defer(p['asks'][1:], at=t, sid=p['session_id'], src=f); continue
    sid, x = p
    if k == 'prompt':
        for w in tr.waiting(): since[w['key']] = since.get(w['key'], 0) + 1
        rem = tr.on_prompt(x, at=t, sid=sid); hq = '?' in x
    elif tr.on_reply(x, rem, hq, at=t, CC=CC, S=S):
        rem = None
cl = [r for r in tr.rows if r['act'] == 'cleared']
print({'clears': len(cl), 'before_any_message_from_him': sum(1 for r in cl if since.get(r['key'], 0) == 0)})
