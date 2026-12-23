"""CL-1603 measurement (read-only): wait episodes on the live claims ledger, which of them blocked others,
and whether the waiter's window made any tool call (heartbeat) after its wait hour before the episode ended.
Usage: py -3.14 research/data/R-CL1603/measure_dead_waits.py LIVE_ROOT"""
import datetime as dt, json, os, sys
sys.path.insert(0, os.getcwd())
from adaptive_apex.governance import fold_claims as FC, hook_liveness as HL
live = sys.argv[1]
rows = FC.load(os.path.join(live, FC.LEDGER_REL))
beats = {}
for l in open(os.path.join(live, HL.RECORD_REL), encoding="utf-8"):
    try:
        b = json.loads(l)
    except ValueError:
        continue
    beats.setdefault(b.get("session_id"), []).append(b.get("at", "")[:13])   # hour resolution
def T(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")) if s and len(s) >= 16 else None
open_w = {}       # key -> episode
eps = []
for i, r in enumerate(rows):
    k = (r["session"], r["cluster"]); v = r["verb"]
    if v == "wait":
        e = open_w.get(k)
        if e is None:
            e = open_w[k] = {"key": k, "i0": i, "at0": r.get("at", ""), "ctx": r.get("context", ""), "blocked": set()}
        if r.get("context"):
            e["ctx"] = r["context"]
        for h in r.get("holders", []):
            if tuple(h) in open_w and tuple(h) != k:
                open_w[tuple(h)]["blocked"].add(k)
    elif v in ("claim", "release", "yield") and k in open_w:
        e = open_w.pop(k); e["end"] = v; e["at1"] = r.get("at", ""); eps.append(e)
for e in open_w.values():
    e["end"] = "OPEN"; e["at1"] = ""; eps.append(e)
timed = [e for e in eps if T(e["at0"]) and T(e["at1"])]
print(f"wait episodes: {len(eps)}; with both ends timed (CL-1521 at): {len(timed)}; still open: {sum(e['end']=='OPEN' for e in eps)}")
blocking = [e for e in timed if e["blocked"]]
print(f"timed episodes that some later waiter waited behind: {len(blocking)}")
def quiet(e):
    """no heartbeat of the waiter's window in any hour after the wait's own hour, before the episode end hour"""
    t0, t1 = T(e["at0"]), T(e["at1"])
    hs = set(beats.get(e["ctx"], ()))
    h = (t0 + dt.timedelta(hours=1)).replace(minute=0, second=0)
    any_hour = False
    while h < t1.replace(minute=0, second=0):
        any_hour = True
        if h.strftime("%Y-%m-%dT%H") in hs:
            return False
        h += dt.timedelta(hours=1)
    return any_hour
for e in sorted(blocking, key=lambda e: e["at0"]):
    d = (T(e["at1"]) - T(e["at0"])).total_seconds() / 3600
    if d >= 1.0:
        print(f"  {e['key'][0]:6} {e['key'][1][:34]:34} {e['at0']} -> {e['at1']} {d:5.1f}h end={e['end']:7} "
              f"behind={len(e['blocked'])} ctx={'yes' if e['ctx'] else 'no'} quiet_window={quiet(e) if e['ctx'] else 'n/a'}")
