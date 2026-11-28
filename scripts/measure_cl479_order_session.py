"""CL-479: which session should a daily US equity signal's order fill in?

Read-only measurement (prints, writes nothing). Replays the five US passes'
frozen rules through the judge's own rule functions (`run_specifications.
SINGLE`) under three fill conventions and reports, per pass, the window
Sharpe, its standard error and how often a pre-close signal disagrees with
the close's:

  SAME       decided at close d on close d, earns close d -> close d+1
             (the judge's convention today, CL-476)
  MOC_PRE    decided on day d from the price of the last 15-minute bar ENDING
             at or before 15:45 ET, filled at close d by a market-on-close
             order, earns close d -> close d+1, on its own position path
  NEXT_OPEN  SAME's decisions filled at the next open, earning open to open

Costs are 30 bps a round trip on every turn for all three, chosen a priori
(CL-476's footing), so only the timing differs. The pre-registration and the
reading are `research/R-CL479-equity-order-session.md`.

Run: py -3.14 scripts/measure_cl479_order_session.py
"""
from __future__ import annotations

import csv
import json
import math
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import run_specifications as rs  # noqa: E402

CACHE = REPO / "data" / "cache"
NY, UTC = ZoneInfo("America/New_York"), ZoneInfo("UTC")
PASSES = ("S-BG-0238", "S-BG-0239", "S-BG-10696", "S-BG-10924", "S-BG-11265")
COST = 0.0030          # a round trip, a priori
CUTOFF_END = 15 * 60 + 45   # minutes after midnight ET: the bar must END here


def _frozen() -> dict:
    out = {}
    for line in (REPO / "data" / "tester" / "t0_frozen.jsonl").open(encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            if r.get("strategy_id") in PASSES:
                out[r["strategy_id"]] = r
    return out


def _daily(stem: str):
    rows = list(csv.DictReader((CACHE / f"{stem}_ohlcv.csv").open(encoding="utf-8")))
    out = []
    for r in rows:
        c, a, o = float(r["close"]), float(r["adjusted_close"]), float(r["open"])
        if c > 0 and o > 0:
            out.append((r["date"], a, o * a / c, a / c))
    return out


def _preclose(stem: str) -> dict:
    """Day -> the unadjusted value of the last 15m bar ending <= 15:45 ET."""
    best = {}
    for r in csv.DictReader((CACHE / f"{stem}_15m.csv").open(encoding="utf-8")):
        t = datetime.strptime(r["date"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC).astimezone(NY)
        end = t.hour * 60 + t.minute + 15
        if end <= CUTOFF_END:
            d = t.strftime("%Y-%m-%d")
            if d not in best or end > best[d][0]:
                best[d] = (end, float(r["value"]))
    return {d: v for d, (_, v) in best.items()}


def _sharpe(rets):
    n = len(rets)
    if n < 2:
        return None, None
    m = sum(rets) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in rets) / (n - 1))
    sr = (m / sd) * math.sqrt(252) if sd > 0 else 0.0
    years = n / 252
    return sr, math.sqrt((1 + sr * sr / 2) / years)


def measure(sid: str, row: dict) -> dict:
    fn, p = rs.SINGLE[row["family"]], row["params"]
    stem = row["instrument"].replace(".", "_")
    daily = _daily(stem)
    pre = _preclose(stem)
    s = [(d, a) for d, a, _, _ in daily]
    first = min(pre)
    pos_same, pos_pre = {}, {}
    ps = pp = 0
    disagree = days = 0
    for i in range(rs.WARMUP, len(s)):
        ps = fn(s, i, p, ps)
        pos_same[i] = ps
        d = s[i][0]
        if d >= first and d in pre:
            sub = s[:i] + [(d, pre[d] * daily[i][3])]
            pp = fn(sub, i, p, pp)
            days += 1
            disagree += int(pp != ps)
        else:
            pp = ps
        pos_pre[i] = pp
    win = [i for i in range(rs.WARMUP + 1, len(s) - 2) if s[i][0] >= first]
    out = {}
    for name, pos, px in (("SAME", pos_same, 1), ("MOC_PRE", pos_pre, 1), ("NEXT_OPEN", pos_same, 2)):
        rets = []
        for i in win:
            held, prev = pos.get(i - 1, 0), pos.get(i - 2, 0)
            if px == 1:
                r = math.log(daily[i][1] / daily[i - 1][1]) if held else 0.0
            else:  # decided at close i-1, filled at open i, earns open i -> open i+1
                r = math.log(daily[i + 1][2] / daily[i][2]) if held else 0.0
            if held != prev:
                r -= COST / 2
            rets.append(r)
        sr, se = _sharpe(rets)
        out[name] = (round(sr, 3), round(se, 3))
    return {"strategy": sid, "instrument": row["instrument"], "family": row["family"],
            "window": f"{first}..{s[win[-1]][0]}", "days": len(win),
            "disagree_days": disagree, "disagree_share": round(disagree / max(days, 1), 4),
            **out}


def main() -> int:
    for sid, row in sorted(_frozen().items()):
        print(json.dumps(measure(sid, row)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
