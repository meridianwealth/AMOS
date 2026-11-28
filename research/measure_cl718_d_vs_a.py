"""CL-718 build-leg measurement (session A2, 2026-11-17): comparator d (the
ruled one) against the raw-yield comparator (a) that the re-ruling records
beside it, on the live record. Read-only; prints one JSON summary.

argv[1] = data/prospecting/fabric_ledger.jsonl
argv[2] = data/loop_state/bg_progress.jsonl
argv[3] = a universe snapshot (data/prospecting/universe_u-*.json)

Pass counts per patch use presence_seeding's OWN outcome vocabulary (_MISS,
_HIT_PREFIXES, _EXCLUDED_PREFIXES), so attempts here equal the recut's
n_attempts; a pass is an outcome starting "judged: PASSED".

HINDSIGHT, declared: the live store does not date most bg_progress rows, so
every past challenge is re-decided on TODAY's pass counts. This answers how
often d and (a) DISAGREE on the pairs the loop actually drew, and how many
passes the comparison stands on; it does not say what d would have decided on
the day. N0 = 500 and PROB = 0.80 are A8's pre-registered constants
(scripts/mc_f183_shadow_comparator.py), chosen a priori there.
"""
import json
import math
import re
import sys
from collections import defaultdict

sys.path.insert(0, ".")
from adaptive_apex.prospecting.presence_seeding import (  # noqa: E402
    _EXCLUDED_PREFIXES, _HIT_PREFIXES, _MISS)

MARGIN, N0, PROB, FLOOR = 0.20, 500.0, 0.80, 1e-4
CH = re.compile(r"shadow yield ([\d.]+) vs weakest focused ([\d.]+)")

nodes = json.load(open(sys.argv[3], encoding="utf-8"))["nodes"]
r2p = {str((n.get("catalogue") or {}).get("research_symbol") or n["instrument"]):
       f'{n["asset_class"]}/{n["market"]}/{n["segment"]}' for n in nodes}

att, hit, pas = defaultdict(int), defaultdict(int), defaultdict(int)
unmapped = 0
with open(sys.argv[2], encoding="utf-8", errors="replace") as f:
    for line in f:
        if '"outcome"' not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        o, cell = r.get("outcome") or "", r.get("cell") or ""
        parts = cell.split("|")
        if len(parts) < 2:
            continue
        if o in _MISS:
            h = False
        elif o.startswith(_HIT_PREFIXES):
            h = True
        elif o.startswith(_EXCLUDED_PREFIXES):
            continue
        else:
            continue
        p = r2p.get(parts[0])
        if p is None:
            unmapped += 1
            continue
        att[p] += 1
        hit[p] += h
        pas[p] += o.startswith("judged: PASSED")

cls = defaultdict(lambda: [0, 0])
for p in att:
    c = p.split("/")[0]
    cls[c][0] += att[p]
    cls[c][1] += pas[p]
crate = {c: (v[1] / v[0] if v[0] else 0.0) for c, v in cls.items()}


def post(p):
    m = max(crate.get(p.split("/")[0], 0.0), FLOOR)
    return m * N0 + pas[p], (1 - m) * N0 + att[p] - pas[p]


def d_beats(s, w):
    a1, b1 = post(s)
    a2, b2 = post(w)
    m1, m2 = a1 / (a1 + b1), a2 / (a2 + b2)
    v1 = a1 * b1 / ((a1 + b1) ** 2 * (a1 + b1 + 1))
    v2 = a2 * b2 / ((a2 + b2) ** 2 * (a2 + b2 + 1))
    z = (m1 - m2) / math.sqrt(v1 + v2) if v1 + v2 > 0 else 0.0
    return 0.5 * (1 + math.erf(z / math.sqrt(2))), m1, m2


def tick_of(eid, marker):
    i = eid.find(marker)
    return eid[:i] if i > 0 else None


ticks = defaultdict(lambda: {"focus": [], "ch": []})
with open(sys.argv[1], encoding="utf-8", errors="replace") as f:
    for line in f:
        if "FOCUS_DECISION" not in line and "SHADOW_CHALLENGE" not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("event") == "FOCUS_DECISION":
            t = tick_of(r["entry_id"], "-focus-")
            if t:
                ticks[t]["focus"].append(r["patch_id"])
        elif r.get("event") == "SHADOW_CHALLENGE":
            t = tick_of(r["entry_id"], "-shadow-")
            m = CH.search(r.get("findings") or "")
            if t and m:
                ticks[t]["ch"].append((r["patch_id"], float(m.group(1)),
                                       float(m.group(2))))

rows = []
for t in sorted(ticks):
    T = ticks[t]
    if not T["focus"] or not T["ch"]:
        continue
    w = T["focus"][-1]
    for s, ys, yw in T["ch"]:
        a = ys > yw * (1 + MARGIN)
        pr, ms, mw = d_beats(s, w)
        rows.append(dict(tick=t, shadow=s, weakest=w, a=a, d=pr >= PROB,
                         prob=round(pr, 3), post_s=round(ms, 5),
                         post_w=round(mw, 5), passes_s=pas[s], att_s=att[s],
                         passes_w=pas[w], att_w=att[w]))

pairs = defaultdict(int)
for r in rows:
    pairs[(r["shadow"], r["weakest"])] += 1
out = dict(
    hindsight="today's pass counts on every past pair (declared)",
    unmapped_attempts=unmapped,
    classes={c: dict(attempts=v[0], passes=v[1], rate=round(crate[c], 5))
             for c, v in sorted(cls.items())},
    challenges=len(rows), distinct_pairs=len(pairs),
    a_promotes=sum(r["a"] for r in rows), d_promotes=sum(r["d"] for r in rows),
    both=sum(r["a"] and r["d"] for r in rows),
    a_only=sum(r["a"] and not r["d"] for r in rows),
    d_only=sum(r["d"] and not r["a"] for r in rows),
    challenges_where_both_sides_have_zero_passes=sum(
        r["passes_s"] == 0 and r["passes_w"] == 0 for r in rows),
    d_promotions=[r for r in rows if r["d"]],
    disagreements_a_only_sample=[r for r in rows if r["a"] and not r["d"]][:8],
    patches_with_passes={p: dict(passes=pas[p], attempts=att[p],
                                 hits=hit[p]) for p in sorted(att) if pas[p]},
)
print(json.dumps(out, indent=1))
