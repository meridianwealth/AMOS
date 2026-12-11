"""Read-only (F336 / CL-1416, step 1): what binding the creation loop to the
fabric's targeting table as its SOLE instrument source would remove, on our
stores. Writes nothing.

    py -3.14 research/data/R-CL1416/step1_measure.py <live root> <release root> <day>

Measures, for the table as shipped today (release r20261207, vol cut) and for
A3's F322 index cut (bb3a9cf9, reconstructed exactly as
research/data/R-CL1403/measure_cut.py does):
  M1 creation's merged universe (hand file of the RUNNING release + synced +
     discovered, merged by creation_universe_sync.merge_universes) and its
     cells (instrument x hunt interval), by class, kept vs lost;
  M2 the last 30 days of kc4_pool REGISTERED edge-screen and strategy trials,
     by class, family and interval, on vs off each table;
  M3 the Q20 watch floor: FX and commodity instruments screened+PASS by the
     sentinel today vs on each table;
  M4 the shadow promotions on record and whether their patch's instruments
     reach each table;
  M5 Group A spot-route crypto (the only §8 tradeable crypto route) on each
     table, and the strategies in testing standing on off-table instruments.
"""
import collections as C
import datetime as dt
import json
import re
import sys

import yaml

LIVE, REL, day = sys.argv[1], sys.argv[2], sys.argv[3]
D = f"{LIVE}/data/prospecting"
sys.path.insert(0, REL)
from adaptive_apex.prospecting.creation_universe_sync import merge_universes  # noqa: E402

# ---- the table, shipped and F322-cut (measure_cut.py's logic, verbatim) ----
uni = {(n["instrument"], n["venue"]): n
       for n in json.load(open(f"{D}/universe_u-{day}.json"))["nodes"]}
sb = {(v["instrument"], v["venue"]): v
      for v in json.load(open(f"{D}/screen_buckets.json"))["verdicts"]}
looks, focus, index, shadow = [], [], {}, []
pat = re.compile(r"bars=(\d+) vol=([0-9.eE-]+|None) quality=(PASS|\S.*?) anomaly")
with open(f"{D}/fabric_ledger.jsonl", encoding="utf-8") as f:
    for line in f:
        if '"SHADOW' in line or 'shadow_promot' in line.lower():
            try:
                r = json.loads(line)
                if "SHADOW" in r.get("event", "") or "shadow" in (r.get("entry_id") or ""):
                    shadow.append((r.get("recorded_on"), r.get("event"), r.get("patch_id")))
            except ValueError:
                pass
        if f'"recorded_on": "{day}"' not in line:
            continue
        r = json.loads(line)
        eid = r["entry_id"]
        if (r["event"] == "LOOK" and r.get("stage") == "sentinel"
                and eid.startswith(f"{day}-sentinel-")):
            inst, ven = eid[len(f"{day}-sentinel-"):].rsplit("@", 1)
            m = pat.search(r["findings"])
            vol = float(m.group(2)) if m and m.group(2) != "None" else None
            looks.append((inst, ven, r["patch_id"], vol, bool(m) and m.group(3) == "PASS"))
        elif r["event"] == "FOCUS_DECISION" and eid.startswith(f"{day}-"):
            focus.append(r["patch_id"])
        elif r["event"] == "INDEX_VALUE" and eid.startswith(f"{day}-idx-"):
            index[r["patch_id"]] = float(r["expected_value"])
cands = [(i, uni.get((i, v), {}).get("asset_class", "?"), p, vol or 0.0)
         for i, v, p, vol, q in looks
         if sb.get((i, v), {}).get("bucket") == "approved" and q]
tt = json.load(open(f"{D}/targeting_table.json"))
top_n = len(tt["rows"])
frank = {p: i for i, p in enumerate(focus)}
rest = sorted((p for p in index if p not in frank), key=lambda p: (-index[p], p))
brank = dict(frank)
brank.update({p: len(focus) + i for i, p in enumerate(rest)})
built = sorted(cands, key=lambda c: (brank.get(c[2], 10 ** 6), -c[3]))[:top_n]
tables = {
    "SHIPPED": {r["instrument"] for r in tt["rows"]},
    "F322": {c[0] for c in built},
}
print(f"day {day}: table generated_on {tt['generated_on']} mode {tt['mode']} "
      f"cutover_ref {tt['cutover_ref']} rows {top_n}; sentinel approved+PASS "
      f"candidates {len(cands)} by class {dict(C.Counter(c[1] for c in cands))}")
for k, s in tables.items():
    cls = C.Counter(uni.get((i, v), {}).get("asset_class") for (i, v) in uni if i in s)
    print(f"  {k}: {len(s)} instruments, by class {dict(cls)}")

# ---- the matcher ----
# A creation symbol is ON a table when its full spelling (equity "SONY.US",
# fx "EURUSD.FOREX") OR its base before the first "." (crypto "BTC-USD.CC" ->
# "BTC-USD") is a table instrument. attention_order uses the base ONLY, so it
# is reported separately as "attention_order matches".
def on(sym, s):
    return sym in s or sym.split(".", 1)[0] in s
def ao(sym, s):
    return sym.split(".", 1)[0] in s

# ---- M1 creation's merged universe and cells ----
hand = yaml.safe_load(open(f"{REL}/config/instrument_universe.yaml", encoding="utf-8"))
universe = dict(hand)
for name in ("instrument_universe_synced.yaml", "instrument_universe_discovered.yaml"):
    other = yaml.safe_load(open(f"{D}/{name}", encoding="utf-8")) or {}
    universe = merge_universes(universe, other)
hunt = yaml.safe_load(open(f"{REL}/config/hunt_config.yaml", encoding="utf-8"))
ivs = hunt.get("intervals", {})
hand_syms = {s.get("symbol") for v in hand.values() for s in (v or [])}
print("\nM1 creation universe (hand of the running release + synced + discovered):")
for k, s in tables.items():
    print(f"  against {k}:")
    tot_i = tot_c = keep_i = keep_c = 0
    for cls, specs in universe.items():
        syms = {sp.get("symbol") for sp in (specs or [])}
        n_iv = len(ivs.get(cls, ["1d"]))
        kept = {x for x in syms if on(x, s)}
        ao_kept = {x for x in syms if ao(x, s)}
        hand_lost = {x for x in syms if not on(x, s)} & hand_syms
        tot_i += len(syms); keep_i += len(kept)
        tot_c += len(syms) * n_iv; keep_c += len(kept) * n_iv
        print(f"    {cls:10s} instruments {len(syms):5d} kept {len(kept):4d} lost {len(syms)-len(kept):5d}"
              f" (hand-ruled lost {len(hand_lost)}; attention_order matches {len(ao_kept)})")
    print(f"    intervals hunted per class: {sorted({tuple(v) for v in ivs.values()})}")
    print(f"    TOTAL instruments {tot_i} kept {keep_i} ({keep_i/tot_i:.1%}); "
          f"cells {tot_c} kept {keep_c} ({keep_c/tot_c:.1%})")
cls_of = {}
for cls, specs in universe.items():
    for sp in (specs or []):
        cls_of[sp.get("symbol")] = cls
        cls_of.setdefault(sp.get("symbol", "").split(".", 1)[0], cls)

# ---- M2 the last 30 days of trials ----
d0 = (dt.date.fromisoformat(day) - dt.timedelta(days=30)).isoformat()
reg = []
with open(f"{LIVE}/data/trials/kc4_pool.jsonl", encoding="utf-8") as f:
    for line in f:
        if '"event": "REGISTERED"' not in line:
            continue
        r = json.loads(line)
        if (r.get("date") or "")[:10] < d0 or (r.get("date") or "")[:10] > day:
            continue
        ibs = r.get("instrument_bar_size") or ""
        if " " not in ibs:
            continue
        inst, iv = ibs.rsplit(" ", 1)
        tid = r["trial_id"]
        fam = tid.split("-")[2] if tid.startswith("SCREEN-") and len(tid.split("-")) > 2 else (
            "S-BG strategy" if tid.startswith("S-BG-") else "other")
        if tid.startswith("SCREEN-"):
            # SCREEN-<inst> <IV>-<FAMILY>-<RULE>-<date>: the instrument may hold '-'
            m = re.match(r"SCREEN-.+? \S+?-([A-Z0-9_]+)-", tid)
            fam = m.group(1) if m else "?"
        reg.append((inst, iv, fam, tid.startswith("S-BG-"), r["date"][:10]))
print(f"\nM2 REGISTERED trials {d0}..{day}: {len(reg)} "
      f"(S-BG strategies {sum(1 for x in reg if x[3])})")
for k, s in tables.items():
    on_ = [x for x in reg if on(x[0], s)]
    off = [x for x in reg if not on(x[0], s)]
    print(f"  {k}: on table {len(on_)} ({len(on_)/max(1,len(reg)):.1%}), off {len(off)}")
    bycls = C.Counter((cls_of.get(x[0], '?'), on(x[0], s)) for x in reg)
    print("    by class (on/off):", {c: (bycls[(c, True)], bycls[(c, False)])
                                    for c in sorted({c for c, _ in bycls})})
    fam_all = C.Counter(x[2] for x in reg)
    fam_on = C.Counter(x[2] for x in on_)
    lost_fams = sorted(f for f in fam_all if fam_on[f] == 0)
    print(f"    families tried {len(fam_all)}; families with NO on-table trial {len(lost_fams)}: {lost_fams}")
    iv_all = C.Counter(x[1] for x in reg); iv_on = C.Counter(x[1] for x in on_)
    print("    intervals (all/on):", {i: (iv_all[i], iv_on[i]) for i in sorted(iv_all)})
    sbg = [x for x in reg if x[3]]
    print(f"    S-BG strategies registered: {len(sbg)}, on table {sum(1 for x in sbg if on(x[0], s))}")
days = sorted({x[4] for x in reg})
print(f"  daily on-SHIPPED share, last 7 days with trials:")
for d in days[-7:]:
    dd = [x for x in reg if x[4] == d]
    print(f"    {d}: {len(dd)} trials, {sum(1 for x in dd if on(x[0], tables['SHIPPED']))} on today's table")

# ---- M3 the Q20 floor ----
print("\nM3 Q20 watch floor: screened (approved) + sentinel PASS today, vs on table")
for cls in ("forex", "commodity"):
    w = {c[0] for c in cands if c[1] == cls}
    print(f"  {cls}: watched+PASS {len(w)}; on SHIPPED {len(w & tables['SHIPPED'])}; "
          f"on F322 {len(w & tables['F322'])}; in creation universe "
          f"{sum(1 for x in w if x in cls_of or x.split('.',1)[0] in cls_of)}")

# ---- M4 shadow promotions ----
print(f"\nM4 shadow records in the fabric ledger: {len(shadow)}")
for k, v in C.Counter((e, p) for _, e, p in shadow).most_common(12):
    print(f"   {k} x{v}")

# ---- M5 Group A spot-route and testing ----
spot = {c[0] for c in cands if c[2] == "crypto/global/spot-route"}
print(f"\nM5 crypto/global/spot-route approved+PASS: {len(spot)}; on SHIPPED "
      f"{len(spot & tables['SHIPPED'])}; on F322 {len(spot & tables['F322'])}; "
      f"BTC-USD on SHIPPED {'BTC-USD' in tables['SHIPPED']}, on F322 {'BTC-USD' in tables['F322']}")
