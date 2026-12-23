"""R-CL1137-1 step 1, measurement m1 (session A2, 2026-12-23). Read-only on the live tree's stores.

For each 1d judged row carrying a performance block (bg_failures + bg_passes), the two maturation legs
as maturation_legs computes them, and the window under each candidate option:
  W0 max(TP, MinTRL at 1.0 annual, 95%)      (the ratified rule, R-CL1134-1)
  W1 max(TP, MinTRL at 2.0 annual, 95%)      (a higher target)
  W2 max(TP, MinTRL at 1.0 annual, 80%)      (a lower confidence)
  W3 TP only                                 (drop the MinTRL leg)
MinTRL uses the ROW's own holdout moments (the family median is a pooling of these).
Bands by the row's own DEV Sharpe (drawdown_limit mean / innovation_sd, annualised), the TP leg's input.
Usage: py -3.14 research/data/R-CL1137-1/m1.py <live repo root>
"""
import json, math, statistics, sys
from pathlib import Path

root = Path(sys.argv[1])
ls = root / "data" / "loop_state"
rows = []
for f in ("bg_passes.jsonl", "bg_failures.jsonl"):
    for line in (ls / f).read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and isinstance(r.get("performance"), dict):
            rows.append((f, r))

def mintrl(b, s, k, target, z):
    sr = target / math.sqrt(b)
    return 1 + (1 - s * sr + (k - 1) / 4 * sr ** 2) * (z / sr) ** 2

Z95, Z80 = 1.6448536269514722, 0.8416212335729143
out = []
for f, r in rows:
    if str(r.get("interval")) != "1d":
        continue
    p = r["performance"]
    dd, h = p.get("drawdown_limit"), p.get("holdout")
    if not isinstance(dd, dict) or not isinstance(h, dict):
        continue
    tp = dd.get("time_under_water_limit_bars")
    s, k, b = h.get("skewness"), h.get("kurtosis"), h.get("bars_per_year")
    if None in (tp, s, k, b) or not b or tp <= 0:
        continue
    m_, sd_ = dd.get("mean"), dd.get("innovation_sd")
    sh = (m_ / sd_ * math.sqrt(b)) if (m_ is not None and sd_) else None   # dev Sharpe, annualised (the TP leg's own input)
    hsh = h.get("sharpe_annualised")
    w0 = max(tp, mintrl(b, s, k, 1.0, Z95)); w1 = max(tp, mintrl(b, s, k, 2.0, Z95))
    w2 = max(tp, mintrl(b, s, k, 1.0, Z80)); w3 = tp
    out.append({"store": f, "family": r.get("family"), "sh": sh, "hsh": hsh, "tp": tp,
                "mt10": mintrl(b, s, k, 1.0, Z95), "w0": w0, "w1": w1, "w2": w2, "w3": w3})

print("1d judged rows with both legs computable:", len(out),
      "of", len(rows), "performance-bearing rows; from passes:", sum(o["store"] == "bg_passes.jsonl" for o in out))
print("dev sharpe computable:", sum(o["sh"] is not None for o in out), "| holdout sharpe_annualised >= 1.0:", sum((o["hsh"] or -9) >= 1.0 for o in out))

def q(v):
    v = sorted(v)
    return (round(v[len(v) // 4]), round(statistics.median(v)), round(v[3 * len(v) // 4])) if v else None

bands = [("SR<0.5", lambda x: x is not None and x < 0.5), ("0.5<=SR<1", lambda x: x is not None and 0.5 <= x < 1),
         ("SR>=1", lambda x: x is not None and x >= 1), ("all", lambda x: True)]
print("band | n | TP leg q25/med/q75 | MinTRL@1.0 med | W0 med | W1 med | W2 med | W3 med | share of W0 set by TP")
for name, fn in bands:
    sel = [o for o in out if fn(o["sh"])]
    if not sel:
        print(name, "| 0"); continue
    tpshare = sum(o["tp"] >= o["mt10"] for o in sel) / len(sel)
    print(f"{name} | {len(sel)} | {q([o['tp'] for o in sel])} | {round(statistics.median(o['mt10'] for o in sel))} | "
          f"{round(statistics.median(o['w0'] for o in sel))} | {round(statistics.median(o['w1'] for o in sel))} | "
          f"{round(statistics.median(o['w2'] for o in sel))} | {round(statistics.median(o['w3'] for o in sel))} | {tpshare:.2f}")
