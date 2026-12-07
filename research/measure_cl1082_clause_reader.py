"""CL-1082 step 1 measurement (session A2): which live sitting items does a CLAUSE-level "ruled later" reader retire?

A raise ADD-N names its question by ruling id(s). It is read as answered when a LATER addendum's ruled RULINGS
segment holds a SENTENCE that (a) carries an affirmed ruled/ratified-by-Hussain verb (ruling_record's own tests,
CL-394), (b) names that id, (c) carries no partial or still-open word (`_PARTIAL`) and no deferral (`_DEFERRED`).
Compared with the segment-level match measured under CL-1007 (89 of 183). Reads the ledger; writes nothing.

    py -3.14 research/measure_cl1082_clause_reader.py
"""
import re
import sys
sys.path.insert(0, ".")
from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import ruling_record as RR

RID = re.compile(r"\bR-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-\d+\b")
led = open("MILESTONE_LEDGER.md", encoding="utf-8").read()
ruled_in = {}                       # rid -> [(addendum, sentence)]
for m in RR._ADDENDUM.finditer(led):
    n, b = int(m.group(1)), m.group(0)
    for seg in RR.ruled_segments(b):
        for s in RR.sentences(seg):
            if not RR.is_ruled_segment(s) or RR._PARTIAL.search(s) or RR._DEFERRED.search(s):
                continue
            for rid in set(RID.findall(s)):
                ruled_in.setdefault(rid, []).append((n, s.strip()[:160]))
items = RL._ledger_items(".")
hits = []
for it in items:
    mm = re.match(r"ADD-(\d+)", it.id)
    if not mm:
        continue
    n = int(mm.group(1))
    rids = set(RID.findall(it.waits_on + " " + it.title))
    later = sorted({(a, s) for r in rids for (a, s) in ruled_in.get(r, []) if a > n})
    if rids and later:
        hits.append((it.id, sorted(rids), later[:2]))
print("live items", len(items), "clause-level retirements", len(hits))
for h in hits:
    print(" ", h[0], h[1][:3], "|", h[2][0][0], h[2][0][1][:140])

print("--- ALL question ids ruled later (the stricter rule)")
strict = []
for it in items:
    mm = re.match(r"ADD-(\d+)", it.id)
    if not mm:
        continue
    n = int(mm.group(1))
    rids = set(RID.findall(it.waits_on + " " + it.title))
    if rids and all(any(a > n for (a, _s) in ruled_in.get(r, [])) for r in rids):
        strict.append((it.id, sorted(rids)))
print("strict retirements", len(strict))
for s in strict:
    print(" ", s[0], s[1])
