"""CL-1216 measurement (F35, session A2, 2026-12-11): governance_interval._addendum_date (first ISO date in the first
three lines) against the title's TRAILING date (`... 2026-12-03)` at the end of the heading), falling back to the old
rule when the title ends without one. Reads MILESTONE_LEDGER.md; writes nothing."""
import re, sys
sys.path.insert(0, ".")
from adaptive_apex.health import governance_interval as GI
from adaptive_apex.alerts import rulings as RL
TRAIL = re.compile(r"(\d{4}-\d{2}-\d{2})\)?\**\s*$")
t = open("MILESTONE_LEDGER.md", encoding="utf-8").read()
def trailing(body):
    first = body.strip().splitlines()[0] if body.strip() else ""
    m = TRAIL.search(first)
    return m.group(1) if m else GI._addendum_date(body)
diff = [(n, GI._addendum_date(b), trailing(b)) for n, b in GI._addenda(t) if GI._addendum_date(b) != trailing(b)]
later = [d for d in diff if d[2] > (d[1] or "")]
earlier = [d for d in diff if d[2] < (d[1] or "9")]
print("addenda", len(GI._addenda(t)), "re-dated", len(diff), "later", len(later), "earlier", len(earlier))
print("earlier:", earlier)
seq = [(n, trailing(b)) for n, b in GI._addenda(t)]
inv = sum(1 for (a, da), (b, db) in zip(seq, seq[1:]) if da and db and db < da)
seq0 = [(n, GI._addendum_date(b)) for n, b in GI._addenda(t)]
inv0 = sum(1 for (a, da), (b, db) in zip(seq0, seq0[1:]) if da and db and db < da)
print("date inversions between consecutive addenda: old rule", inv0, "trailing rule", inv)
