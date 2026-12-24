"""CL-1575 (F345, session A13, 2026-12-24): for every crypto daily series the data gate reads as a
collision (sibling_identity CONTRADICTED), its gate verdict, and the coin's real span from its venue 1h
file against the depth line (required_depth PARK_SPAN 4.81y). Read-only over the live stores.
Usage: py -3.14 research/cl1575/measure_collisions.py LIVE_ROOT AS_OF"""
import csv, datetime as dt, json, pathlib, sys
root = pathlib.Path(sys.argv[1]); as_of = dt.date.fromisoformat(sys.argv[2])
PARK_SPAN = 4.81  # adaptive_apex/research/required_depth.py line 121 (primary: the module's own constant)
recs = json.loads((root / "data/loop_state/bg_data_gate.json").read_text(encoding="utf-8"))["records"]
daily = [k for k in recs if ".CC@1d@" in k]
rows = []
for k in sorted(daily):
    dec = recs[k].get("decision") or {}
    fs = {f["check"]: f for f in dec.get("findings", [])}
    sib = str((fs.get("sibling_identity") or {}).get("measured", ""))
    if "different instruments" not in sib and "contradict the daily" not in sib:
        continue
    sym = k.split("@")[0]
    witnessed_daily = "daily WITNESSED" in sib
    refused = (dec.get("refused_by") or {}).get("check")
    gating = sorted(c for c, f in fs.items() if f.get("breach") and f.get("state") == "GATING")
    h1 = root / "data/cache" / (sym.replace(".", "_") + "_1h.csv")
    first = last = None
    if h1.exists():
        with h1.open(encoding="utf-8") as fh:
            r = list(csv.reader(fh))
        first, last = r[1][0][:10], r[-1][0][:10]
    span = round((as_of - dt.date.fromisoformat(first)).days / 365.25, 2) if first else None
    rows.append((sym, refused, ",".join(gating), witnessed_daily, first, last, span,
                 None if span is None else span >= PARK_SPAN))
print("symbol\trefused_by\tgating_breaches\tdaily_witnessed\tvenue_1h_first\tvenue_1h_last\tspan_y\tclears_depth_line")
for r in rows:
    print("\t".join(str(x) for x in r))
print(f"# {len(rows)} collision dailies of {len(daily)} crypto daily series; "
      f"refused {sum(1 for r in rows if r[1])}; daily witnessed {sum(1 for r in rows if r[3])}; "
      f"unrefused and not witnessed {sum(1 for r in rows if not r[1] and not r[3])}; "
      f"refused with span >= {PARK_SPAN}y {sum(1 for r in rows if r[1] and r[7])}")
