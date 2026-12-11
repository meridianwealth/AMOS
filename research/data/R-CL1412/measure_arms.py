"""R-CL1412 own measurement: what P-R40's two arms read on the live stores.

Read-only. Usage: py -3.14 measure_arms.py <live data dir> <phase start> <phase end>
Table arm: judged creation rows whose strategy has a hand_off LOOK.
Shadow arm: judged rows NOT handed off, whose instrument's patch was in the
shadow slice (a SHADOW_CHALLENGE row) on the row's data_as_of date.
Yield = judged PASSED / judged (PASSED + FAILED)."""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path

D = Path(sys.argv[1]); START, END = sys.argv[2], sys.argv[3]
bare = lambda s: s.rsplit(".", 1)[0] if "." in s else s
handed, shadow_on = {}, defaultdict(set)
n_led = 0
with open(D / "prospecting" / "fabric_ledger.jsonl", encoding="utf-8") as fh:
    for line in fh:
        if '"hand_off"' not in line and '"SHADOW_CHALLENGE"' not in line:
            continue
        r = json.loads(line); n_led += 1
        if r.get("stage") == "hand_off" and r.get("strategy_id"):
            handed[r["strategy_id"]] = r.get("patch_id")
        elif r.get("event") == "SHADOW_CHALLENGE":
            shadow_on[r["occurred_at"]].add(r.get("patch_id"))
snap = sorted((D / "prospecting").glob("universe_u-*.json"))[-1]
patch_of = {}
for n in json.loads(snap.read_text(encoding="utf-8"))["nodes"]:
    p = f"{n['asset_class']}/{n['market']}/{n['segment']}"
    patch_of.setdefault(n["instrument"], p); patch_of.setdefault(bare(n["instrument"]), p)
table = json.loads((D / "prospecting" / "targeting_table.json").read_text(encoding="utf-8"))
cls_of = {bare(r["instrument"]): f"{r['stamps'].get('liquidity_tier','?')}|{r['stamps'].get('spread_tier','?')}"
          for r in table["rows"]}
arms = {"table": Counter(), "shadow": Counter(), "neither": Counter()}
by_cls = defaultdict(Counter); no_patch = 0; dates = Counter()
with open(D / "loop_state" / "bg_progress.jsonl", encoding="utf-8") as fh:
    for line in fh:
        if '"judged: ' not in line:
            continue
        try: r = json.loads(line)
        except ValueError: continue
        d = r.get("data_as_of") or ""
        if not (START <= d <= END): continue
        o = r["outcome"]
        if not o.startswith(("judged: PASSED", "judged: FAILED")): continue
        ok = o.startswith("judged: PASSED")
        sid = r.get("strategy_id"); inst = r["cell"].split("|")[0]
        if sid in handed:
            arm = "table"; by_cls[cls_of.get(bare(inst), "class unrecorded (off today's table)")][ok] += 1
        else:
            p = patch_of.get(inst) or patch_of.get(bare(inst))
            if p is None: no_patch += 1
            arm = "shadow" if p in shadow_on.get(d, ()) else "neither"
        arms[arm][ok] += 1; dates[d[:7]] += 1
fmt = lambda c: f"{c[True]} passes / {c[True]+c[False]} judged = {c[True]/max(1,c[True]+c[False]):.4f}"
print(f"phase {START}..{END}; ledger rows read {n_led}; hand_offs {len(handed)}; shadow days {len(shadow_on)}; snapshot {snap.name}")
for a, c in arms.items(): print(f"  {a:8s} {fmt(c)}")
print("  table arm by stamp class (TODAY's table stamps):")
for k, c in sorted(by_cls.items()): print(f"    {k}: {fmt(c)}")
print(f"  judged rows with no patch in the snapshot: {no_patch}; by month {dict(dates)}")
