"""R-CL1111-1 step 1: the withholding drag each option puts on the T1 book's US legs, measured on the
live stores (read-only). Gross dividend yield y at an ex-date t is 1 - f(t-1)/f(t), f = adjusted_close /
close from data/cache/<SYM>_US_ohlcv.csv; a step of 10% or more, or one on a split date, is not a
dividend and is skipped. A leg books the dividend when its state row at or after the ex-date's previous
bar reads held. Net/gross per ex-date = (1 - y) / (1 - (1 - w) y)."""
import csv, json, sys, pathlib, math
LIVE = pathlib.Path(sys.argv[1])
legs = {}
for l in open(LIVE / "data/tester/registry.jsonl", encoding="utf-8"):
    r = json.loads(l); sid = r.get("strategy_id") or r.get("id")
    if sid: legs[sid] = r
rows = {}
for l in open(LIVE / "data/tester/t1_state.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r.get("last_date"): rows.setdefault(r["strategy_id"], []).append(r)
def divs(sym):
    p = LIVE / "data/cache" / (sym.replace(".", "_") + "_ohlcv.csv")
    out, prev = [], None
    for r in csv.DictReader(open(p)):
        try: c, a = float(r["close"]), float(r["adjusted_close"])
        except (ValueError, KeyError): continue
        if c <= 0 or a <= 0: continue
        f = a / c
        if prev is not None:
            y = 1 - prev[1] / f
            if 1e-5 < y < 0.10: out.append((r["date"], prev[0], y))
        prev = (r["date"], f)
    return out
tot = {0.15: [], 0.30: []}
print("leg family instrument first_paper ex_dates_held gross_yield drag15_bp drag30_bp")
for sid, rs in sorted(rows.items()):
    inst = str(legs.get(sid, {}).get("instrument", ""))
    if not inst.endswith(".US"): continue
    rs.sort(key=lambda r: r["last_date"]); first = rs[0]["last_date"]
    def held_on(d):
        h = None
        for r in rs:
            if r["last_date"] <= d: h = r["held"]
        return bool(h)
    ds = [(d, p, y) for d, p, y in divs(inst) if d > first and held_on(p)]
    g = sum(y for _, _, y in ds)
    drag = {w: -sum(math.log((1 - y) / (1 - (1 - w) * y)) for _, _, y in ds) * 1e4 for w in tot}
    for w in tot: tot[w].append(drag[w])
    print(sid, legs[sid]["family"], inst, first, len(ds), round(g, 5), round(drag[0.15], 2), round(drag[0.30], 2))
for w, v in tot.items():
    v = sorted(v); print(f"w={w}: legs {len(v)}, drag bp median {v[len(v)//2]:.2f}, max {v[-1]:.2f}, zero {sum(1 for x in v if x == 0)}")
