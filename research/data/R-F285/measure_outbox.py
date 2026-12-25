"""F285 own-measurement leg: fold the LIVE outbox with this tree's outbox.fold (read-only).
Usage: py -3.14 research/data/R-F285/measure_outbox.py <live root> <now epoch>"""
import sys, json, statistics, collections, datetime as dt
sys.path.insert(0, ".")
from adaptive_apex.alerts import outbox as ob
root, now = sys.argv[1], float(sys.argv[2])
rows, torn = ob.read_with_torn(root)
st = ob.fold(rows)
iso = lambda e: dt.datetime.fromtimestamp(e, dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ") if e else None
print(f"rows {len(rows)} torn {torn} first {iso(rows[0]['at'])} last {iso(rows[-1]['at'])}")
# 1224: open keys
op = [s for s in st.values() if s.open]
print(f"open keys {len(op)} by tier {collections.Counter(s.tier for s in op)}")
p1 = [s for s in op if s.tier == "P1"]
age = sorted(((now - s.first_at) / 86400, (now - s.last_sent_at) / 86400, s.sends, s.repeats, s.key) for s in p1)
print("P1 open: sends/repeats", collections.Counter((s.sends, s.repeats) for s in p1))
print("P1 open silent >2d", sum(1 for a in age if a[1] > 2), ">7d", sum(1 for a in age if a[1] > 7))
for a in age[-8:]:
    print(f"  open {a[0]:.1f} d, last sent {a[1]:.1f} d ago, sends {a[2]} repeats {a[3]}: {a[4][:70]}")
# 1225: acked keys and rows after ack
by = collections.defaultdict(list)
for r in rows:
    by[str(r.get("key"))].append(r)
acked = [k for k, rs in by.items() if any(r.get("kind") == "ack" for r in rs)]
after = 0
for k in acked:
    rs = by[k]; i = max(j for j, r in enumerate(rs) if r.get("kind") == "ack")
    after += any(r.get("kind") in ("resolved", "sent") for r in rs[i + 1:])
print(f"acked keys {len(acked)} (P0 {sum(1 for k in acked if st[k].tier=='P0')}); with a resolved/sent row after the last ack: {after}")
print("  acked and unresolved now:", sum(1 for k in acked if st[k].acked_at and st[k].resolved_at is None))
# flap risk: keys that recurred after a resolved row (P0 does today), interval resolve->recur
gaps = []; rec_keys = collections.Counter()
for k, rs in by.items():
    last_res = None
    for r in rs:
        if r.get("kind") == "resolved": last_res = r["at"]
        elif r.get("kind") == "sent" and last_res is not None:
            gaps.append((r["at"] - last_res) / 3600); rec_keys[st[k].tier] += 1; last_res = None
print(f"recurrences after resolved: {len(gaps)} by tier {dict(rec_keys)}; resolve->recur hours median "
      f"{statistics.median(gaps) if gaps else None}, <1h {sum(1 for g in gaps if g < 1)}")
p1res = [k for k, rs in by.items() if st[k].tier == "P1" and any(r.get("kind") == "resolved" for r in rs)]
print(f"P1 keys with a resolved row: {len(p1res)}")
# 1280: ack row fields
af = collections.Counter(tuple(sorted(r)) for r in rows if r.get("kind") == "ack")
print("ack row field sets:", dict(af))
# 1356: addendum keys
ak = [k for k in by if k.startswith("addendum:")]
res = [k for k in ak if any(r.get("kind") == "resolved" for r in by[k])]
hw = max(int(k.split(":")[1]) for k in ak) if ak else None
print(f"addendum keys {len(ak)}, with resolved {len(res)}, high-water {hw}")
reasons = collections.Counter(r.get("reason") for k in ak for r in by[k] if r.get("kind") == "resolved")
print("  resolved reasons", dict(reasons))
