"""F183 / CL-718 measurement: how the pre-registered raw-yield comparator (a)
and a depletion-adjusted comparator (b) decide on every live shadow challenge.

Read-only over data/prospecting/fabric_ledger.jsonl (path given as argv[1]).
Per tick (entry-id prefix): INDEX_VALUE basis -> shrunk yield, w, pool,
depletion, exploration bonus; FOCUS_DECISION -> focus; SHADOW_CHALLENGE ->
the raw yields the live comparator used. Prints one JSON summary.
"""
import json, re, sys
from collections import defaultdict

MARGIN = 0.20
RX = re.compile(r"shrunk yield ([\d.]+) \(w=([\d.]+) toward pool ([\d.]+).*?"
                r"depletion ([\d.]+).*?exploration ([\d.]+)")
CH = re.compile(r"shadow yield ([\d.]+) vs weakest focused ([\d.]+)")

def tick_of(eid, marker):
    i = eid.find(marker)
    return eid[:i] if i > 0 else None

ticks = defaultdict(lambda: {"idx": {}, "focus": [], "ch": [], "promo": []})
with open(sys.argv[1], encoding="utf-8") as f:
    for line in f:
        if not any(k in line for k in ("INDEX_VALUE", "FOCUS_DECISION",
                                       "SHADOW_CHALLENGE", "SHADOW_PROMOTION")):
            continue
        r = json.loads(line)
        ev, eid = r["event"], r["entry_id"]
        if ev == "INDEX_VALUE":
            t = tick_of(eid, "-idx-"); m = RX.search(r["ev_basis"] or "")
            if t and m:
                s, w, pool, d, b = map(float, m.groups())
                ticks[t]["idx"][r["patch_id"]] = dict(
                    index=r["expected_value"], shrunk=s, w=w, pool=pool,
                    depl=d, bonus=b)
        elif ev == "FOCUS_DECISION":
            t = tick_of(eid, "-focus-")
            if t: ticks[t]["focus"].append(r["patch_id"])
        elif ev == "SHADOW_CHALLENGE":
            t = tick_of(eid, "-shadow-"); m = CH.search(r["findings"] or "")
            if t and m:
                ticks[t]["ch"].append((r["patch_id"], float(m.group(1)),
                                       float(m.group(2))))
        elif ev == "SHADOW_PROMOTION":
            t = tick_of(eid, "-promote-")
            if t: ticks[t]["promo"].append((r["patch_id"], r["displaced_patch_id"]))

rows = []
for t in sorted(ticks):
    T = ticks[t]
    if not T["focus"] or not T["ch"]:
        continue
    weakest = T["focus"][-1]
    order = sorted(T["idx"], key=lambda p: -T["idx"][p]["index"])
    for pid, ys, yw in T["ch"]:
        si, wi = T["idx"].get(pid), T["idx"].get(weakest)
        if not si or not wi:
            continue
        a = ys > yw * (1 + MARGIN)
        b = ys * si["depl"] > yw * wi["depl"] * (1 + MARGIN)
        # (b') index-consistent: shrunk*depl (the index's exploitation term)
        bp = si["shrunk"] * si["depl"] > wi["shrunk"] * wi["depl"] * (1 + MARGIN)
        rows.append(dict(
            tick=t, shadow=pid, weakest=weakest, ys=ys, yw=yw,
            ds=si["depl"], dw=wi["depl"], bs=si["bonus"], bw=wi["bonus"],
            idx_s=si["index"], idx_w=wi["index"],
            wshare_bonus=wi["bonus"] / wi["index"] if wi["index"] else None,
            rank_s=order.index(pid) + 1, n=len(order),
            a=a, b=b, bp=bp, promoted=any(p == pid for p, _ in T["promo"])))

def share(xs): return round(sum(xs) / len(xs), 3) if xs else None
A = [r for r in rows if r["a"]]
out = dict(
    challenges=len(rows), ticks=len({r["tick"] for r in rows}),
    a_beats=len(A), b_beats=sum(r["b"] for r in rows),
    bprime_beats=sum(r["bp"] for r in rows),
    a_and_b=sum(r["a"] and r["b"] for r in rows),
    b_not_a=sum(r["b"] and not r["a"] for r in rows),
    a_beats_shadow_depl_le_0_05=sum(r["ds"] <= 0.05 for r in A),
    a_beats_weakest_bonus_share_ge_half=sum(
        (r["wshare_bonus"] or 0) >= 0.5 for r in A),
    a_beats_weakest_depl_ge_0_5=sum(r["dw"] >= 0.5 for r in A),
    a_beats_median_rank=sorted(r["rank_s"] for r in A)[len(A) // 2] if A else None,
    a_beats_shadow_index_gt_weakest=sum(r["idx_s"] > r["idx_w"] for r in A),
    all_shadow_index_gt_weakest=sum(r["idx_s"] > r["idx_w"] for r in rows),
    b_beats_rows=[{k: r[k] for k in ("tick", "shadow", "weakest", "ys", "yw",
                                      "ds", "dw", "rank_s", "n")}
                  for r in rows if r["b"]],
    a_beats_rows=[{k: (round(r[k], 3) if isinstance(r[k], float) else r[k])
                   for k in ("tick", "shadow", "weakest", "ys", "yw", "ds",
                             "dw", "bw", "idx_w", "rank_s", "n")} for r in A],
)
print(json.dumps(out, indent=1))
