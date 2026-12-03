import sys, os
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A15")
from adaptive_apex.governance import handoff_check as HC, provisional_build as PB, ask_readiness as AR
from adaptive_apex.governance.citation_check import live_text
from adaptive_apex.governance.live_root import live_root
live = str(live_root(r"C:\dev\AdaptiveApex\wt-A15"))
led = open(os.path.join(live, "MILESTONE_LEDGER.md"), encoding="utf-8", errors="replace").read()
ready = PB.readiness_of(live)
cache = {}
def rd(n):
    if n not in cache: cache[n] = ready(n)
    return cache[n]
def tx(n):
    try: return open(os.path.join(live, n), encoding="utf-8", errors="replace").read()
    except OSError: return None
tot = decl = fail = 0
for n, d, text in HC.addendum_blocks(led):
    if n < 1480: continue
    d = HC.heading_date(n, d, text, lambda k: HC.git_landed(k, HC.Path(live)))
    if d < "2026-12-02": continue
    tot += 1
    t = live_text(text)
    ids = PB.self_resolved_ids(t)
    if not ids: continue
    decl += 1
    ok, bad = PB.readiness_owed(ids, AR.cited_notes(t), text_of=tx, ready=rd)
    fail += not ok
    print(n, d, ids, "PASS" if ok else "FAIL: " + " | ".join(b[:140] for b in bad))
print(f"addenda {tot}, declaring self-resolved {decl}, failing {fail}")
