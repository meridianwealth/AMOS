"""Read-only: can a dominant-share threshold separate faults from design on
the estate's own stores? Inputs are the replay's per-field statistics and its
hand labels (scratchpad/replay). Nothing in the repo is read or written."""
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
REPLAY = os.path.join(os.path.dirname(HERE), "replay")
fields = json.load(open(os.path.join(REPLAY, "b4_fields.json"), encoding="utf-8"))
labelled = json.load(open(os.path.join(REPLAY, "b4_classified_union.json"), encoding="utf-8"))

FLOOR = 30          # the estate's ruled evidence floor, reused (not chosen here)
SENTINELS = {"None", "''", '""', "'UNMEASURED'", "[]", "{}", "'not evaluated'", "nan", "'unruled'"}

print("stores:", {k: len(v) for k, v in fields.items()})

# ---- 1. every single field, every store: top-value share ------------------
rows = []
for store, fs in fields.items():
    if store == "bg_passes.jsonl":
        continue                      # selected on its own verdict; 22 rows
    for name, st in fs.items():
        n = st.get("n") or 0
        top = st.get("top") or []
        if n < FLOOR or not top:
            continue
        val, cnt = top[0][0], top[0][1]
        rows.append({"store": store, "field": name, "n": n,
                     "distinct": st.get("distinct"), "top": val,
                     "share": cnt / n,
                     "sentinel": str(val) in SENTINELS or val is None})
print("fields at floor (n >= %d): %d" % (FLOOR, len(rows)))

print("\n-- volume: fields whose top value holds at least X of rows")
for t in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99, 0.999, 1.0):
    hit = [r for r in rows if r["share"] >= t]
    sen = sum(1 for r in hit if r["sentinel"])
    print("  >= %.3f : %3d fields (%4.1f%% of %d) | top value is an absence sentinel: %d"
          % (t, len(hit), 100 * len(hit) / len(rows), len(rows), sen))

# ---- 2. the labelled flags (single-field kinds only) ----------------------
single = [x for x in labelled if x["kind"] in ("CONSTANT", "DOMINANT", "VERDICT-CONSTANT")]


def cls(lab):
    lab = lab.upper()
    if lab.startswith("CLAIMED") or lab.startswith("NEW") or lab.startswith("OTHER"):
        return "fault"
    if "GAP" in lab:
        return "declared_gap"
    if "UNDET" in lab:
        return "undetermined"
    return "design"


for x in single:
    x["cls"] = cls(x["label"])
    x["sentinel"] = str(x.get("top")) in SENTINELS
by = {}
for x in single:
    by.setdefault(x["cls"], []).append(x)
print("\n-- labelled single-field flags (share >= 0.90):", {k: len(v) for k, v in by.items()})

print("\n-- by share band: fault / design / declared gap / undetermined")
bands = [(0.90, 0.95), (0.95, 0.99), (0.99, 0.9999), (0.9999, 1.01)]
for lo, hi in bands:
    b = [x for x in single if lo <= x["share"] < hi]
    c = {k: sum(1 for x in b if x["cls"] == k) for k in ("fault", "design", "declared_gap", "undetermined")}
    print("  [%.4f, %.4f): n=%2d  %s" % (lo, hi, len(b), c))

# AUC of share as a fault-vs-design discriminator (ties count half)
f = [x["share"] for x in single if x["cls"] == "fault"]
d = [x["share"] for x in single if x["cls"] == "design"]
if f and d:
    wins = sum((a > b) + 0.5 * (a == b) for a in f for b in d)
    auc = wins / (len(f) * len(d))
    print("\n-- AUC of SHARE as a discriminator, fault (n=%d) vs design (n=%d): %.3f  (0.5 = no information)"
          % (len(f), len(d), auc))
    # permutation interval for the AUC under exchangeability
    random.seed(20261002)
    allv = f + d
    sims = []
    for _ in range(4000):
        random.shuffle(allv)
        ff, dd = allv[:len(f)], allv[len(f):]
        w = sum((a > b) + 0.5 * (a == b) for a in ff for b in dd)
        sims.append(w / (len(f) * len(d)))
    sims.sort()
    print("   permutation 95%% band under 'share carries no information': [%.3f, %.3f]"
          % (sims[int(0.025 * len(sims))], sims[int(0.975 * len(sims))]))

# ---- 3. the alternative: is the dominant value an ABSENCE sentinel? -------
print("\n-- sentinel vs non-sentinel among the labelled flags")
for s in (True, False):
    b = [x for x in single if x["sentinel"] == s]
    c = {k: sum(1 for x in b if x["cls"] == k) for k in ("fault", "design", "declared_gap", "undetermined")}
    print("  top value is an absence sentinel = %-5s: n=%2d  %s" % (s, len(b), c))
print("\n-- every labelled flag whose top value is an absence sentinel")
for x in sorted(single, key=lambda z: -z["share"]):
    if x["sentinel"]:
        print("  %.4f  n=%-7d %-10s %-14s %s :: %s" % (x["share"], x["rows"], x["kind"], x["cls"], x["store"], x["field"]))
print("\n-- labelled FAULT flags whose top value is NOT a sentinel")
for x in single:
    if x["cls"] == "fault" and not x["sentinel"]:
        print("  %.4f  n=%-7d %-10s %s :: %s = %s" % (x["share"], x["rows"], x["kind"], x["store"], x["field"], x.get("top")))

# ---- 4. partial-absence: fields where a sentinel is the top value < 100% ---
print("\n-- fields whose TOP value is a sentinel but below 100% (the 'mostly blank' class)")
for r in sorted(rows, key=lambda z: -z["share"]):
    if r["sentinel"] and r["share"] < 0.99995 and r["share"] >= 0.5:
        print("  %.4f  n=%-7d %s :: %s = %s" % (r["share"], r["n"], r["store"], r["field"], r["top"]))
