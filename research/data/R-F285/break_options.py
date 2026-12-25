"""F285 / CL-1224 step 1: break each standing-P1 option on the LIVE outbox (read-only).
Each P1 key's life is [first send, resolved or now]; an ack ends its re-sends. For each
option count the re-sends it would add and the longest silence a standing, unacknowledged
P1 would have. Quiet hours and the flood budget are ignored here (the gate models them).
Usage: py -3.14 research/data/R-F285/break_options.py <live root> <now epoch>"""
import sys, collections, statistics
sys.path.insert(0, ".")
from adaptive_apex.alerts import outbox as ob
root, now = sys.argv[1], float(sys.argv[2])
rows = ob.read(root); D = 86400.0
by = collections.defaultdict(list)
for r in rows: by[str(r.get("key"))].append(r)
lives = []
for k, rs in by.items():
    if rs[0].get("tier") != "P1": continue
    sent = [r["at"] for r in rs if r["kind"] == "sent"]
    if not sent: continue
    t0 = sent[0]
    end = min([r["at"] for r in rs if r["kind"] in ("resolved", "ack") and r["at"] >= t0] or [now])
    lives.append((k, t0, end))
first_sends_per_day = len(lives) / ((now - min(l[1] for l in lives)) / D)
def schedule(opt, t0, end):
    """re-send instants after the first send at t0, while t < end"""
    out, t, gap = [], t0, D
    if opt == "O1":
        return [t0 + D] if t0 + D < end else []
    while True:
        t = t + gap
        if t >= end: return out
        out.append(t)
        if opt == "O4": gap = min(gap * 2, 7 * D)
def silence(opt, t0, end):
    pts = [t0] + schedule(opt, t0, end) + [end]
    return max(b - a for a, b in zip(pts, pts[1:])) / D
span = (now - min(l[1] for l in lives)) / D
print(f"P1 keys with a first send: {len(lives)} over {span:.1f} d; first sends/day {first_sends_per_day:.2f}")
for opt in ("O1", "O3", "O4"):
    rs = [t for _, t0, e in lives for t in schedule(opt, t0, e)]
    per_day = collections.Counter(int(t // D) for t in rs)
    days = [per_day.get(d, 0) for d in range(int(min(l[1] for l in lives) // D), int(now // D) + 1)]
    sil = [silence(opt, t0, e) for _, t0, e in lives if e - t0 > D]
    tail = [per_day.get(d, 0) for d in range(int(now // D) - 13, int(now // D) + 1)]
    print(f"{opt}: re-sends {len(rs)}; per day mean {statistics.mean(days):.2f} p95 {sorted(days)[int(0.95*len(days))]} max {max(days)}; "
          f"last 14 d mean {statistics.mean(tail):.2f}; longest silence of a standing P1 {max(sil):.1f} d")
# O2 / O5: no re-sends; the owner reads standing incidents in a list (daily / weekly)
standing = [(now - t0) / D for k, t0, e in lives if e >= now]
print(f"O2/O5: standing now {len(standing)}; a daily list names them every day (silence on the phone <= 1 d in the list); "
      f"a weekly roll-up <= 7 d; median age {statistics.median(standing):.1f} d")
