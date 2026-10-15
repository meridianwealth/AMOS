import re
p='r1_sim.py'; s=open(p).read()
s=s.replace('''def due_anchored(dates, day):
    st = bs.status([d.isoformat() for d in dates], day.isoformat())
    return st.state == bs.DUE
''','''_PCACHE = {}
def _period(day):
    v = _PCACHE.get(day)
    if v is None:
        v = _PCACHE[day] = bs.period_of(ANCHOR, day)
    return v

def due_anchored(dates, day, check=False):
    covered = {_period(d) for d in dates[-2:]} | {0}
    fast = _period(day) not in covered
    if check:
        st = bs.status([d.isoformat() for d in dates], day.isoformat())
        assert fast == (st.state == bs.DUE), (dates, day)
    return fast
''')
s=s.replace('due = due_anchored(recs, d) if','due = due_anchored(recs, d, check=(rng.random() < CHECK)) if')
s=s.replace('SD = 0.0807','SD = 0.0807\nCHECK = 0.002')
open(p,'w').write(s)
