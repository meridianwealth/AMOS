"""R-CL1412 own measurement, v2: P-R40's two arms from the ONE judged-count
reader (judgement_record.reconcile), joined to spawn instrument and date
(handoff.spawned_strategies over the KC4 pool). Read-only.
Usage: py -3.14 measure_arms_jr.py <live root> <phase start> <phase end>"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.research import judgement_record as JR, loop_record as LR
from adaptive_apex.prospecting.handoff import spawned_strategies

R = Path(sys.argv[1]); START, END = sys.argv[2], sys.argv[3]
D = R / "data"; st = D / "loop_state"; pool = D / "trials" / "kc4_pool.jsonl"
rec = JR.reconcile(pool=pool, passes=st / "bg_passes.jsonl", failures=st / "bg_failures.jsonl",
                   events=st / LR.EVENTS_BASENAME)
spawn = {s["strategy_id"]: s for s in spawned_strategies(pool)}
bare = lambda s: s.rsplit(".", 1)[0] if "." in s else s
handed, shadow_on = {}, defaultdict(set)
with open(D / "prospecting" / "fabric_ledger.jsonl", encoding="utf-8") as fh:
    for line in fh:
        if '"hand_off"' not in line and '"SHADOW_CHALLENGE"' not in line:
            continue
        r = json.loads(line)
        if r.get("stage") == "hand_off" and r.get("strategy_id"):
            handed[r["strategy_id"]] = r.get("patch_id")
        elif r.get("event") == "SHADOW_CHALLENGE":
            shadow_on[r["occurred_at"]].add(r.get("patch_id"))
snap = sorted((D / "prospecting").glob("universe_u-*.json"))[-1]
patch_of = {}
for n in json.loads(snap.read_text(encoding="utf-8"))["nodes"]:
    p = f"{n['asset_class']}/{n['market']}/{n['segment']}"
    patch_of.setdefault(n["instrument"], p); patch_of.setdefault(bare(n["instrument"]), p)
arms = defaultdict(Counter); status = Counter(); open_in = Counter()
for b, r in rec.items():
    if r.get("judge") != JR.TIMING or not b.startswith(JR.PREFIX):
        continue
    sid = b[len(JR.PREFIX):]; s = spawn.get(sid)
    if not s or not (START <= s["date"] <= END):
        continue
    if r["status"] not in (JR.ROW, JR.SUMMARY_ONLY):
        open_in[r["status"]] += 1; continue
    ok = r.get("final_pass")
    if ok is None:
        status["verdict unreadable"] += 1; continue
    if sid in handed:
        arm = "table"
    else:
        p = patch_of.get(s["instrument"]) or patch_of.get(bare(s["instrument"]))
        arm = "shadow" if p in shadow_on.get(s["date"], ()) else ("no patch" if p is None else "neither")
    arms[arm][bool(ok)] += 1; status[s["date"][:7]] += 1
fmt = lambda c: f"{c[True]} passes / {c[True]+c[False]} answered = {c[True]/max(1,c[True]+c[False]):.4f}"
print(f"phase {START}..{END}: hand_offs {len(handed)}, shadow days {len(shadow_on)}, snapshot {snap.name}")
for a in ("table", "shadow", "neither", "no patch"):
    print(f"  {a:9s} {fmt(arms[a])}")
print(f"  open batches in the phase (not counted): {dict(open_in)}; by month {dict(status)}")
