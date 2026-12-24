"""F345 / CL-1562 (session A13): the unsettled ledger provisionals that carry no R-ids (made by the older
'self-resolved' wording), the ids each DEFINES ('R-X-n:' or '**R-X-n**:' form, or the R-id the making
words govern), and whether rid_settled would settle each, with its own-body dated notes read or not."""
import re, sys
sys.path.insert(0, ".")
from adaptive_apex.health import governance_interval as G
t = open("MILESTONE_LEDGER.md", encoding="utf-8").read()
A = dict(G._addenda(t))
DEF = re.compile(r"(?<![\w-])\**(R-[A-Z][A-Z0-9]*-\d+[a-z]?)\**\s*(?::|\(|—|–)")
ps = G.ledger_provisionals(t)
rows = []
for p in ps:
    n = int(p.id.split("-")[1])
    if p.rids or G.confirmed_in_ledger(t, p):
        continue
    line = p.ruling_text
    d = sorted(set(DEF.findall(line)))
    allids = sorted(set(G._SRID.findall(line)))
    st = [(r, G.rid_settled(t, r, n)) for r in d]
    rows.append((p.id, d, allids, st))
print("unsettled ledger provisionals with no rids:", len(rows))
print("  with >=1 defined id:", sum(1 for r in rows if r[1]))
print("  every defined id settled after it:", sum(1 for r in rows if r[1] and all(s for _, s in r[3])))
for r in rows:
    print(r[0], "defined", r[1], "all", r[2], "settled", r[3])

# the second cause: a ruling written as a dated note INSIDE the provisional's own addendum, after its RULINGS line
NOTE = re.compile(r"^\W*Dated (?:note|correction|addition)\b", re.I)
def own_notes_ruled(body):
    m = G._RULINGS_LINE.search(body)
    tail = body[m.end():] if m else ""
    ruled, held = set(), set()
    for para in tail.split("\n"):
        if not NOTE.match(para):
            continue
        for s in re.split(r"(?<=[.;])\s+", para):
            if "R-" not in s:
                continue
            if G._WAITING.search(s) or G._NOT_RULED.search(s) or G._PARTIAL.search(s):
                held |= set(G._SRID.findall(s)); continue
            ruled |= G._ruled_in(s)
    return ruled - held
print("\nwith own-body dated notes read too:")
k = 0
for pid, d, allids, st in rows:
    if not d: continue
    n = int(pid.split("-")[1]); own = own_notes_ruled(A[n])
    later = {r for r, s in st if s}
    # a later open mention must still win: rid_settled from n covers later; own notes rule at n+
    ok = all(r in later or (r in own and not any(r in h for kk, _i, h in G._rid_confirm_hits(t) if kk > n)) for r in d)
    if ok: k += 1
    print(pid, d, "later", sorted(later), "own", sorted(own & set(d)), "SETTLES" if ok else "")
print("settle with both:", k)
