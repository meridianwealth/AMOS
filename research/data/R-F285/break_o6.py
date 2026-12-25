"""F285 / CL-1224 step 1 (added option O6): the daily standing message, rendered from the LIVE
outbox's unresolved P1 keys (read-only): one line per key oldest-first inside a character budget,
the remainder grouped by key family. Usage: py -3.14 research/data/R-F285/break_o6.py <root> <now>"""
import sys, collections
sys.path.insert(0, ".")
from adaptive_apex.alerts import outbox as ob
root, now = sys.argv[1], float(sys.argv[2]); D = 86400.0
st = ob.fold(ob.read(root))
open_ = sorted((s for s in st.values() if s.tier == "P1" and s.sends > 0 and s.resolved_at is None),
               key=lambda s: s.first_at)
BUDGET = 3500
lines, used, rest = [], 0, []
for s in open_:
    ln = (f"{s.key[:60]} - open {(now - s.first_at)/D:.1f} d, last sent {(now - s.last_sent_at)/D:.1f} d ago, "
          f"sent {s.sends}x" + (", acknowledged" if s.acked_at else ""))
    if used + len(ln) + 1 <= BUDGET:
        lines.append(ln); used += len(ln) + 1
    else:
        rest.append(s)
fam = collections.Counter(s.key.split(":")[0] for s in rest)
tail = "and %d more: " % len(rest) + ", ".join(f"{k} x{v}" for k, v in fam.most_common())
text = "\n".join([f"standing incidents: {len(open_)} P1 unresolved"] + lines + ([tail] if rest else []))
print(f"unresolved P1 {len(open_)} (acked {sum(1 for s in open_ if s.acked_at)}); named {len(lines)}, "
      f"grouped {len(rest)}; message {len(text)} chars (limit 4096)")
print("oldest named:", lines[0][:100] if lines else None)
print("tail:", tail[:300])
# O6b: every key FAMILY first (count, unacknowledged, oldest age, newest start), then per-key lines,
# unacknowledged first and oldest first, inside what is left of the budget
fams = collections.OrderedDict()
for s in open_:
    fams.setdefault(s.key.split(":")[0], []).append(s)
head = [f"{f}: {len(v)} open ({sum(1 for s in v if not s.acked_at)} unacknowledged), oldest {(now - v[0].first_at)/D:.1f} d, "
        f"newest {(now - v[-1].first_at)/D:.1f} d" for f, v in sorted(fams.items(), key=lambda kv: kv[1][0].first_at)]
used = sum(len(h) + 1 for h in head); named = []
for s in sorted(open_, key=lambda s: (s.acked_at is not None, s.first_at)):
    ln = f"{s.key[:60]} - open {(now - s.first_at)/D:.1f} d, last sent {(now - s.last_sent_at)/D:.1f} d ago, sent {s.sends}x"
    if used + len(ln) + 1 <= BUDGET:
        named.append(ln); used += len(ln) + 1
text_b = "\n".join([f"standing incidents: {len(open_)} P1 unresolved"] + head + named)
print(f"O6b: families {len(head)} (every one named), keys named {len(named)} of {len(open_)}; message {len(text_b)} chars")
print("O6b ibkr family line:", [h for h in head if h.startswith("ibkr")])
