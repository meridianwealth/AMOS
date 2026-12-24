"""R-CL1652-1 step 1 measurement (session A2, 2026-12-24): read-only on the LIVE tree's stores.
Usage: py -3.14 research/data/R-CL1652/m1.py <live tree root>"""
import collections, json, pathlib, sys

root = pathlib.Path(sys.argv[1])


def rows(p):
    out = []
    for line in open(root / p, encoding="utf-8"):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


plans = rows("data/loop_state/bg_hunt_allocation.jsonl")
print(f"plans {len(plans)} from {plans[0].get('run_on')} to {plans[-1].get('run_on')}")
n = plans[-1]
focus = set(n.get("focus") or [])
print("newest focus", sorted(focus), "shadow", n.get("shadow"))
fl = ff = sl = sf = 0
for a, v in (n.get("arms") or {}).items():
    lk, fd = int(v.get("looks") or 0), int(v.get("finds") or 0)
    if a in focus:
        fl, ff = fl + lk, ff + fd
    else:
        sl, sf = sl + lk, sf + fd
    print(f"  arm {a}: looks {lk} finds {fd} share {v.get('share'):.4f} focus={a in focus}")
print(f"focus arms: {ff} finds / {fl} looks = {ff / max(fl, 1):.2e}; other arms: {sf} / {sl} = {sf / max(sl, 1):.2e}")
fs = collections.Counter(tuple(sorted(p.get("focus") or [])) for p in plans)
print("distinct focus sets over all plans:", len(fs))
for k, c in fs.most_common(5):
    print("  ", c, k)
fab = rows("data/prospecting/fabric_ledger.jsonl")
ev = collections.Counter(x.get("event") for x in fab)
print("fabric events", dict(ev))
ho = {str(x.get("strategy_id")) for x in fab if x.get("event") == "LOOK" and x.get("stage") == "hand_off"
      and x.get("strategy_id")}
print("distinct strategies with a hand_off LOOK:", len(ho))
ek = collections.Counter((p.get("kind"), bool(p.get("focus"))) for p in plans)
print("plans by (kind, has focus):", dict(ek))
rc = root / "data/prospecting/router_credits.jsonl"
print("router_credits rows:", len(rows("data/prospecting/router_credits.jsonl")) if rc.exists() else "absent")
pl = [p for p in plans if p.get("kind") == "plan"]
tl = lambda r, k: sum(int(v.get(k) or 0) for v in (r.get("arms") or {}).values())
fa = lambda r, k: sum(int((r["arms"].get(a) or {}).get(k) or 0) for a in ("equity@1d", "forex@1d"))
print(f"growth {pl[0]['run_on']} -> {pl[-1]['run_on']}: looks {tl(pl[0],'looks')} -> {tl(pl[-1],'looks')}, "
      f"finds {tl(pl[0],'finds')} -> {tl(pl[-1],'finds')}; focus arms looks {fa(pl[0],'looks')} -> {fa(pl[-1],'looks')}, "
      f"finds {fa(pl[0],'finds')} -> {fa(pl[-1],'finds')}")
