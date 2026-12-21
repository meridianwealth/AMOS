"""CL-1192 step 1 (F68, session A2, 2026-12-21): each ADV window broken alone on the live
OHLCV caches. For every T2 instrument with a cache: over the last 250 decision days up to
AS_OF, the rolling median close x volume (account-unit-free ratios only) under W20, W63,
W250 and the whole history; reports per window the p90/p10 dispersion of the rolling
figure, its ratio to the trailing-20 figure on the last day, the zero-volume bars inside
each window, and the largest one-day jump. Read-only; AS_OF is an argument (no clock).
Usage: py -3.14 research/cl1192/break_cl1192_windows.py LIVE_ROOT AS_OF
"""
import csv, json, statistics, sys
from pathlib import Path
LIVE = Path(sys.argv[1]); AS_OF = sys.argv[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.testing.t0_parity import held_series
from adaptive_apex.testing.asset_access import legs_of
CACHE = LIVE / "data" / "cache"
st = json.loads((LIVE / "data/tester/t2_status.json").read_text(encoding="utf-8"))
reg = {}
for line in (LIVE / "data/tester/registry.jsonl").read_text(encoding="utf-8").splitlines():
    if line.strip():
        r = json.loads(line); reg[r["strategy_id"]] = r
seen, out = set(), []
for sid in sorted(st["status"]):
    s = reg.get(sid)
    if not s:
        continue
    sym, _ = held_series(legs_of(s)[0])
    if sym in seen:
        continue
    seen.add(sym)
    p = CACHE / f"{sym.replace('/', '-').replace('.', '_')}_ohlcv.csv"
    if not p.exists():
        continue
    crypto = sym.upper().endswith(".CC")
    raw = []
    for r in csv.DictReader(p.read_text(encoding="utf-8").splitlines()):
        if (r.get("date") or "")[:10] > AS_OF:
            continue
        try:
            c, v = float(r["close"]), float(r["volume"])
        except (KeyError, ValueError, TypeError):
            continue
        raw.append(v if crypto else c * v)
    if len(raw) < 300:
        continue
    rec = {"symbol": sym, "bars": len(raw)}
    for name, w in (("W20", 20), ("W63", 63), ("W250", 250), ("Wall", None)):
        roll, zeros = [], []
        for end in range(len(raw) - 250, len(raw)):
            seg = raw[: end + 1] if w is None else raw[end + 1 - w: end + 1]
            pos = [x for x in seg if x > 0]
            zeros.append(len(seg) - len(pos))
            roll.append(statistics.median_low(seg))
        srt = sorted(roll)
        p10, p90 = srt[len(srt) // 10], srt[(9 * len(srt)) // 10]
        jumps = [abs(b / a - 1) for a, b in zip(roll, roll[1:]) if a > 0]
        rec[name] = {"p90_over_p10": round(p90 / p10, 3) if p10 > 0 else None,
                     "last": roll[-1], "max_zero_bars_in_window": max(zeros),
                     "max_one_day_jump": round(max(jumps), 3) if jumps else None}
    t20 = rec["W20"]["last"]
    for name in ("W63", "W250", "Wall"):
        rec[name]["last_over_W20_last"] = round(rec[name]["last"] / t20, 4) if t20 else None
    out.append(rec)
print(json.dumps(out, indent=1))
