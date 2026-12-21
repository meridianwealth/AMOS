"""CL-1192 measurement (F68, session A2, 2026-12-21): for every T2 status row on the
live store, the capacity ceiling's ADV under the window and currency options of
R-CL1192-1. Read-only; no clock (AS_OF is an argument).
Usage: py -3.14 research/cl1192/measure_cl1192_adv.py LIVE_ROOT AS_OF > out.json
"""
import csv, json, statistics, sys
from pathlib import Path

LIVE = Path(sys.argv[1]); AS_OF = sys.argv[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.testing.t0_parity import held_series
from adaptive_apex.research.cell_cost import listing_currency
from adaptive_apex.testing.asset_access import legs_of

CACHE = LIVE / "data" / "cache"
st = json.loads((LIVE / "data/tester/t2_status.json").read_text(encoding="utf-8"))
reg = {}
for line in (LIVE / "data/tester/registry.jsonl").read_text(encoding="utf-8").splitlines():
    if line.strip():
        r = json.loads(line); reg[r["strategy_id"]] = r
WINDOWS = (20, 63, 250, None)

def fx_usd_per(ccy, on):
    if ccy == "USD":
        return 1.0, "USD"
    for name, inv in ((f"{ccy}USD_FOREX_daily.csv", False), (f"USD{ccy}_FOREX_daily.csv", True)):
        p = CACHE / name
        if p.exists():
            best = None
            for r in csv.DictReader(p.read_text(encoding="utf-8").splitlines()):
                d = (r.get("date") or "")[:10]
                try:
                    v = float(r.get("close") or r.get("value") or 0)
                except ValueError:
                    continue
                if d <= on and v > 0:
                    best = (d, 1 / v if inv else v)
            if best:
                return best[1], f"{name}@{best[0]}"
    return None, f"no {ccy} cross cached"

gbpusd, gbp_src = fx_usd_per("GBP", AS_OF)
out = {"as_of": AS_OF, "gbpusd": gbpusd, "gbpusd_source": gbp_src, "rows": []}
for sid, row in sorted(st["status"].items()):
    b = row.get("budget") or {}
    s = reg.get(sid)
    if s is None:
        out["rows"].append({"sid": sid, "absent": "not in registry"}); continue
    inst = legs_of(s)[0]
    symbol, to_acct = held_series(inst)
    safe = symbol.replace("/", "-").replace(".", "_")
    p = CACHE / f"{safe}_ohlcv.csv"
    rec = {"sid": sid, "inst": inst, "symbol": symbol, "to_account": to_acct,
           "ceiling_gbp": b.get("ceiling_gbp"), "floor_gbp": b.get("floor_gbp"),
           "viable": b.get("viable"), "capital_note": None}
    ccy, why = listing_currency(symbol)
    if to_acct != 1.0:
        ccy, why = "GBP", "held series in pence, to_account applied"
    rec["ccy"], rec["ccy_basis"] = ccy, why
    if not p.exists():
        rec["ohlcv"] = None; out["rows"].append(rec); continue
    rows = [r for r in csv.DictReader(p.read_text(encoding="utf-8").splitlines())
            if (r.get("date") or "")[:10] <= AS_OF]
    crypto = symbol.upper().endswith(".CC")
    dv = []
    for r in rows:
        try:
            c, v = float(r["close"]), float(r["volume"])
        except (KeyError, ValueError, TypeError):
            continue
        if c > 0 and v > 0:
            dv.append((r["date"][:10], (v if crypto else c * v) * to_acct, c * v * to_acct))
    rec["first"], rec["last"], rec["n"] = (dv[0][0], dv[-1][0], len(dv)) if dv else (None, None, 0)
    rec["zero_volume_bars"] = sum(1 for r in rows if (r.get("volume") or "0") in ("0", "0.0"))
    usd_per, src = fx_usd_per(ccy, AS_OF) if ccy else (None, "no ccy")
    rec["fx_source"] = src
    rec["status_quo_median_native"] = statistics.median_low([x[2] for x in dv]) if dv else None
    for w in WINDOWS:
        seg = dv if w is None else dv[-w:]
        med = statistics.median_low([x[1] for x in seg]) if seg else None
        key = "all" if w is None else str(w)
        rec[f"adv_native_{key}"] = med
        rec[f"adv_gbp_{key}"] = (med * usd_per / gbpusd) if (med and usd_per and gbpusd) else None
    out["rows"].append(rec)
print(json.dumps(out, indent=1))
