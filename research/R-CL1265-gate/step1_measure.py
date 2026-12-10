"""R-CL1265-1 step 1, read-only: how often and how long has the notifier been dead, and who was told?

Reads the LIVE tree's stores (path as argv 1): data/health/harness_ledger.jsonl (WATCH.alerts_notifier,
WATCH.alerts_digest, WATCH.heartbeat receipts), data/alerts/outbox.jsonl (digest days actually sent),
data/health/watcher_cadence* if present. Prints counts; writes nothing.
"""
import json, os, sys
from collections import Counter, defaultdict

root = sys.argv[1]
led = os.path.join(root, "data/health/harness_ledger.jsonl")
qs = ("WATCH.alerts_notifier", "WATCH.alerts_digest", "WATCH.heartbeat")
by_q_day = defaultdict(Counter)
details = defaultdict(list)
with open(led, encoding="utf-8", errors="replace") as fh:
    for ln in fh:
        if "WATCH." not in ln:
            continue
        try:
            r = json.loads(ln)
        except Exception:
            continue
        q = r.get("question_id")
        if q in qs:
            d = str(r.get("run_on"))[:10]
            by_q_day[q][(d, r.get("outcome"))] += 1
            if r.get("outcome") == "RED" and len(details[q]) < 400:
                details[q].append((d, str(r.get("detail"))[:90]))
for q in qs:
    days = sorted({d for d, _ in by_q_day[q]})
    red_days = sorted({d for (d, o) in by_q_day[q] if o == "RED"})
    print(f"{q}: receipts={sum(by_q_day[q].values())} days={len(days)} "
          f"first={days[0] if days else None} last={days[-1] if days else None} RED days={len(red_days)}")
    print("   RED days:", red_days)
    seen = set()
    for d, t in details[q]:
        if d not in seen:
            seen.add(d); print("   ", d, t)
ob = os.path.join(root, "data/alerts/outbox.jsonl")
dig = Counter(); kinds = Counter(); first = last = None
with open(ob, encoding="utf-8", errors="replace") as fh:
    for ln in fh:
        try:
            r = json.loads(ln)
        except Exception:
            continue
        kinds[r.get("kind")] += 1
        if r.get("kind") == "digest":
            dig[r.get("day")] += 1
print("outbox kinds:", dict(kinds))
ds = sorted(k for k in dig if k)
print("digest days sent:", len(ds), "first", ds[:1], "last", ds[-1:])
import datetime as dt
if ds:
    a = dt.date.fromisoformat(ds[0]); b = dt.date.fromisoformat(ds[-1])
    allD = [(a + dt.timedelta(n)).isoformat() for n in range((b - a).days + 1)]
    print("digest days MISSING between first and last:", [d for d in allD if d not in dig])
hb = os.path.join(root, "data/alerts/heartbeat.json")
if os.path.exists(hb):
    h = json.load(open(hb, encoding="utf-8"))
    print("alerts heartbeat keys:", sorted(h.keys()), "configured=", h.get("configured"))

# Part 2: whole-watcher dark spells (gaps between watcher cycles), the cases nothing on this machine reports.
import datetime as _dt
cad = os.path.join(root, "data/health/watcher_cadence.jsonl")
eps = []
with open(cad, encoding="utf-8", errors="replace") as fh:
    for ln in fh:
        try:
            e = json.loads(ln).get("epoch")
            if e:
                eps.append(float(e))
        except Exception:
            pass
eps.sort()
gaps = [(b - a, a, b) for a, b in zip(eps, eps[1:])]
print("watcher cycles:", len(eps), "from", _dt.datetime.fromtimestamp(eps[0], _dt.timezone.utc).isoformat(),
      "to", _dt.datetime.fromtimestamp(eps[-1], _dt.timezone.utc).isoformat())
for lim in (15 * 60, 30 * 60, 60 * 60, 4 * 3600):
    print(f"  gaps > {lim/60:.0f} min: {sum(1 for g, _, _ in gaps if g > lim)}")
for g, a, b in sorted(gaps, reverse=True)[:12]:
    print(f"  dark {g/3600:6.2f} h  {_dt.datetime.fromtimestamp(a, _dt.timezone.utc):%Y-%m-%d %H:%MZ} -> "
          f"{_dt.datetime.fromtimestamp(b, _dt.timezone.utc):%Y-%m-%d %H:%MZ}")
