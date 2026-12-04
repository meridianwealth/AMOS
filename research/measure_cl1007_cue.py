"""CL-1007 / R-CL1007-1 step 1 measurement (session A2): the live sitting's ledger items with and without a
negation-aware provisional cue, and two candidate "ruled later" retirement rules. Reads the ledger; writes nothing.

    py -3.14 research/measure_cl1007_cue.py
"""
import sys, re
sys.path.insert(0,'.')
from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import ruling_record as RR
led=open('MILESTONE_LEDGER.md',encoding='utf-8').read()
ID=re.compile(r"(?<![\w-])CL-\d+\b|\bR-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-\d+\b")
# ids ruled by Hussain per addendum: whole ruled RULINGS segments + structured note heads
ruled_at={}
for m in RR._ADDENDUM.finditer(led):
    n,b=int(m.group(1)),m.group(0)
    txt=" ".join(RR.ruled_segments(b)+[r.segment for r in RR.note_rulings(b,n) if not getattr(r,'partial',False)])
    for i in set(ID.findall(txt)): ruled_at.setdefault(i,[]).append(n)
old=RL._LEDGER_PROVISIONAL_CUE
neg=re.compile(r'\b(?:not|never|nor)\s+(?:been\s+|was\s+|were\s+)?self[- ](?:resolved|ruled)\b',re.I)
class Cue:
    def search(self,s): return old.search(neg.sub(' ',s))
def items(): return {i.id:i for i in RL._ledger_items('.')}
before=items(); RL._LEDGER_PROVISIONAL_CUE=Cue(); after=items(); RL._LEDGER_PROVISIONAL_CUE=old
def later_ruled(it):
    n=int(re.match(r'ADD-(\d+)',it.id).group(1)) if re.match(r'ADD-\d+',it.id) else None
    if n is None: return []
    ids=set(ID.findall(it.waits_on+' '+it.title))
    return sorted((i,a) for i in ids for a in ruled_at.get(i,[]) if a>n)
for label,s in (('ADDED by cue',sorted(set(after)-set(before))),('ALL after',sorted(after))):
    hit=[(k,later_ruled(after[k])) for k in s]
    hit=[h for h in hit if h[1]]
    print(label, len(s), 'retired-by-later-ruling', len(hit))
    for k,v in hit[:40]: print('  ',k,v[:3])
RID=re.compile(r"\bR-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-\d+\b")
def later_ruled2(it):
    m=re.match(r'ADD-(\d+)',it.id)
    if not m: return []
    n=int(m.group(1)); txt=it.waits_on+' '+it.title
    rids=set(RID.findall(txt)); ids=rids or set(re.findall(r"(?<![\w-])CL-\d+\b",txt))
    return sorted((i,a) for i in ids for a in ruled_at.get(i,[]) if a>n)
print('--- A-prime: own R-id first')
for label,s in (('ADDED by cue',sorted(set(after)-set(before))),('ALL after',sorted(after))):
    hit=[(k,later_ruled2(after[k])) for k in s]; hit=[h for h in hit if h[1]]
    print(label, len(s), 'retired', len(hit))
    for k,v in hit[:60]: print('  ',k,v[:2])
print('ADDED ids:', sorted(set(after)-set(before)))
