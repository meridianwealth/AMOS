"""BREAK-TEST of the T1 paper engine (2026-09-22, ledger addendum 329).
Hussain: "look into how the code for paper trading has been written and
break test it and tell me how it performs". Planted worlds with answers
computable by hand, run against the SHIPPED engine
(adaptive_apex.testing.t1_paper.step_paper) — never a copy of it.

ARMS, PRE-REGISTERED (written before the first run):
  A. THE ACCOUNTING, BY HAND. A buy-and-hold twin admitted at bar k on a
     planted price path: the entry decision is taken at bar k+1 and
     executed at bar k+2's close worsened by the side cost c, so
     equity at bar N must equal (1 / (1 + c)) x P_N / P_{k+2} exactly;
     the entry trade row must carry fill = P_{k+2} (1 + c) and a fill
     date after the decision date (no same-bar execution).
  B. THE ROUND-TRIP DRAG. A planted rule that flips every bar on a FLAT
     price path: each round trip must cost exactly (1 - c) / (1 + c)
     of equity, and after r trips equity = ((1 - c) / (1 + c))^r; on a
     flat path nothing else can move it. Also: enter and exit never
     land on the same bar; the hold is one bar per flip.
  C. THE GUARDS. No admission date -> refused; cost <= 0 -> refused; a
     second run over the same bars processes nothing (equity unchanged,
     no second trade row); bars on or before admission are never
     executed (a signal in the backtest window leaves no trade).
  D. LOOK-AHEAD, EVERY FAMILY. For each registered family rule at its
     canonical parameters, signals on the first n bars must be
     IDENTICAL whether the series is truncated at n or extended by k
     future bars. A family whose past signals change when the future
     arrives is non-causal: the twin would trade on information it did
     not have, and the T0 parity check would read it as a data
     revision. Pre-registered expectation: all families causal.
  E. THE SCORE. On a planted equity curve with known daily mean m and
     sd s the running score must equal 0.5 x (m / s) x sqrt(252); it
     must be None below 20 points and None at zero variance.
  F. SIZING. While held, the twin is 100% invested (equity ratio between
     consecutive marks equals the price ratio): there is no size axis.
  G. THE LIVE LAG (a measurement, not a pin): for each live twin, bars
     in the shared cache after admission vs bars the twin processed.
GREEN iff A-F hold. Artifact: artifacts/break_t1_paper.json.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.testing import t1_paper as tp                 # noqa: E402
import scripts.run_specifications as rs                          # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 20260916


def _dates(n, start=1):
    return [f"2026-{1 + (i // 28):02d}-{1 + (i % 28):02d}" for i in range(start, start + n)]


def _series(prices, start=1):
    return list(zip(_dates(len(prices), start), prices))


def _fresh(tmp, name):
    return os.path.join(tmp, f"{name}_state.jsonl"), os.path.join(tmp, f"{name}_tel.jsonl")


def _trades(tel_path):
    if not os.path.exists(tel_path):
        return []
    return [json.loads(l) for l in open(tel_path, encoding="utf-8") if l.strip()]


def arm_a(tmp) -> dict:
    c = 0.0005
    prices = [100.0, 101.0, 99.0, 102.0, 104.0, 103.0, 108.0, 110.0]
    s = _series(prices)
    st, tel = _fresh(tmp, "a")
    admit = s[1][0]                      # admitted at bar 2 (index 1)
    r = tp.step_paper(st, tel, strategy_id="A", family="buy_and_hold", instrument="X",
                      params={}, series=s, cost_side=c, start_after=admit)
    # decision at bar index 2 (first bar after admission), fill at index 3
    fill_expected = prices[3] * (1 + c)
    eq_expected = (1 / (1 + c)) * prices[-1] / prices[3]
    tr = _trades(tel)
    ok = (abs(r["equity"] - eq_expected) < 1e-12 and len(tr) == 1
          and abs(tr[0]["fills"][0]["px"] - fill_expected) < 1e-9
          and tr[0]["fills"][0]["date"] == s[3][0] and tr[0]["decided_on"] == s[3][0]
          and tr[0]["decision_price"] == prices[2])
    return {"ok": bool(ok), "equity": r["equity"], "expected": eq_expected,
            "fill": tr[0]["fills"][0]["px"] if tr else None, "fill_expected": fill_expected,
            "fill_date": tr[0]["fills"][0]["date"] if tr else None, "decision_bar": s[2][0]}


def arm_b(tmp) -> dict:
    c = 0.001
    n = 41
    s = _series([100.0] * n)
    st, tel = _fresh(tmp, "b")
    flip = {d: (1 if i % 2 == 0 else 0) for i, (d, _) in enumerate(s)}
    saved = tp._rule_signals
    tp._rule_signals = lambda fam, params, series: flip
    try:
        r = tp.step_paper(st, tel, strategy_id="B", family="planted", instrument="X",
                          params={}, series=s, cost_side=c, start_after=s[0][0])
    finally:
        tp._rule_signals = saved
    tr = _trades(tel)
    buys = [t for t in tr if t["fills"][0]["px"] > 100.0]
    sells = [t for t in tr if t["fills"][0]["px"] < 100.0]
    trips = len(sells)
    expected = ((1 - c) / (1 + c)) ** trips * (1 / (1 + c) if len(buys) > len(sells) else 1.0)
    dates = [t["fills"][0]["date"] for t in tr]
    same_bar = len(dates) != len(set(dates))
    ok = abs(r["equity"] - expected) < 1e-12 and not same_bar and trips >= 15
    return {"ok": bool(ok), "trips": trips, "buys": len(buys), "equity": r["equity"],
            "expected": expected, "same_bar_enter_exit": same_bar}


def arm_c(tmp) -> dict:
    s = _series([100.0, 101.0, 102.0, 103.0, 104.0, 105.0])
    st, tel = _fresh(tmp, "c")
    out = {}
    try:
        tp.step_paper(st, tel, strategy_id="C", family="buy_and_hold", instrument="X",
                      params={}, series=s, cost_side=0.001, start_after="")
        out["no_admission_refused"] = False
    except tp.PaperMisuse:
        out["no_admission_refused"] = True
    try:
        tp.step_paper(st, tel, strategy_id="C", family="buy_and_hold", instrument="X",
                      params={}, series=s, cost_side=0.0, start_after=s[0][0])
        out["zero_cost_refused"] = False
    except tp.PaperMisuse:
        out["zero_cost_refused"] = True
    r1 = tp.step_paper(st, tel, strategy_id="C", family="buy_and_hold", instrument="X",
                       params={}, series=s, cost_side=0.001, start_after=s[0][0])
    n1 = len(_trades(tel))
    r2 = tp.step_paper(st, tel, strategy_id="C", family="buy_and_hold", instrument="X",
                       params={}, series=s, cost_side=0.001, start_after=s[0][0])
    out["idempotent"] = (r1["equity"] == r2["equity"] and len(_trades(tel)) == n1
                         and r2["trades_this_step"] == 0)
    # admission at the LAST bar: nothing executes
    st2, tel2 = _fresh(tmp, "c2")
    r3 = tp.step_paper(st2, tel2, strategy_id="C2", family="buy_and_hold", instrument="X",
                       params={}, series=s, cost_side=0.001, start_after=s[-1][0])
    out["nothing_before_admission"] = (r3["equity"] == 1.0 and not _trades(tel2))
    out["ok"] = all(out.values())
    return out


def arm_d() -> dict:
    rng = random.Random(SEED)
    n, k = 400, 60
    px = [100.0]
    for _ in range(n + k - 1):
        px.append(px[-1] * (1 + rng.gauss(0.0003, 0.02)))
    full = _series(px)
    results = {}
    for fam in sorted(rs.SINGLE):
        params = rs.GRIDS[fam][1]
        a = tp._rule_signals(fam, params, full[:n])
        b = tp._rule_signals(fam, params, full)
        common = [d for d in a if d in b]
        changed = [d for d in common if a[d] != b[d]]
        results[fam] = {"causal": not changed, "signals_compared": len(common),
                        "changed": len(changed)}
    return {"ok": all(v["causal"] for v in results.values()), "families": results}


def arm_e() -> dict:
    rng = random.Random(SEED)
    rets = [0.001 + rng.gauss(0, 0.01) for _ in range(300)]
    eq, pts = 1.0, [{"equity": 1.0}]
    for r in rets:
        eq *= 1 + r
        pts.append({"equity": eq})
    got = tp.paper_running_score(pts)
    r2 = [pts[i]["equity"] / pts[i - 1]["equity"] - 1 for i in range(1, len(pts))]
    m = sum(r2) / len(r2)
    var = sum((x - m) ** 2 for x in r2) / (len(r2) - 1)
    exp = 0.5 * (m / math.sqrt(var)) * math.sqrt(252)
    return {"ok": abs(got - exp) < 1e-12 and tp.paper_running_score(pts[:19]) is None
            and tp.paper_running_score([{"equity": 1.0}] * 30) is None,
            "score": got, "expected": exp}


def arm_f(tmp) -> dict:
    c = 0.0005
    prices = [100.0, 100.0, 100.0, 104.0, 98.0, 103.0, 107.0]
    s = _series(prices)
    st, tel = _fresh(tmp, "f")
    tp.step_paper(st, tel, strategy_id="F", family="buy_and_hold", instrument="X",
                  params={}, series=s, cost_side=c, start_after=s[0][0])
    rows = [json.loads(l) for l in open(st, encoding="utf-8") if l.strip()]
    pts = tp.step_paper  # noqa: F841 — the engine returns equity_points; re-run reading the snapshot
    # recompute the marks from the engine's own equity_points via a fresh run
    st2, tel2 = _fresh(tmp, "f2")
    r = tp.step_paper(st2, tel2, strategy_id="F2", family="buy_and_hold", instrument="X",
                      params={}, series=s, cost_side=c, start_after=s[0][0])
    eq = [p["equity"] for p in r["equity_points"]]
    # entry at index 2 (decision at 1); from index 3 on, equity ratio == price ratio
    ratios = [(eq[i] / eq[i - 1], prices[i + 1] / prices[i]) for i in range(2, len(eq))]
    fully = all(abs(a - b) < 1e-12 for a, b in ratios)
    return {"ok": fully, "marks": ratios[:3], "note": "100% invested while held; no size axis"}


def arm_g() -> dict:
    import csv
    reg = [json.loads(l) for l in open(os.path.join(ROOT, "data/tester/registry.jsonl"), encoding="utf-8") if l.strip()]
    st = [json.loads(l) for l in open(os.path.join(ROOT, "data/tester/t1_state.jsonl"), encoding="utf-8") if l.strip()]
    out = {}
    for s in reg:
        sid, inst, admit = s["strategy_id"], s["instrument"], s["verified_on"]
        safe = inst.replace("/", "-").replace(".", "_")
        p = os.path.join(ROOT, "data/cache", f"{safe}_daily.csv")
        if not os.path.exists(p):
            out[sid] = {"instrument": inst, "cache": "absent"}
            continue
        bars = [r["date"] for r in csv.DictReader(open(p, encoding="utf-8")) if r["date"] > admit]
        processed = sorted({r["last_date"] for r in st if r["strategy_id"] == sid and r.get("last_date")})
        out[sid] = {"instrument": inst, "admitted": admit, "bars_in_cache_after_admission": len(bars),
                    "bars_processed": len(processed), "cache_last": bars[-1] if bars else None,
                    "twin_last": processed[-1] if processed else None}
    return out


def main() -> int:
    import tempfile
    tmp = tempfile.mkdtemp(prefix="t1break_")
    rep = {"seed": SEED}
    rep["A_accounting"] = arm_a(tmp)
    rep["B_round_trip_drag"] = arm_b(tmp)
    rep["C_guards"] = arm_c(tmp)
    rep["D_look_ahead"] = arm_d()
    rep["E_score"] = arm_e()
    rep["F_sizing"] = arm_f(tmp)
    rep["G_live_lag"] = arm_g()
    rep["verdict"] = "GREEN" if all(rep[k]["ok"] for k in
                                    ("A_accounting", "B_round_trip_drag", "C_guards",
                                     "D_look_ahead", "E_score", "F_sizing")) else "RED"
    with open(os.path.join(ROOT, "artifacts", "break_t1_paper.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, indent=1, default=float)
    print(json.dumps({k: (v if k != "D_look_ahead" else {"ok": v["ok"], "non_causal": [f for f, r in v["families"].items() if not r["causal"]]})
                      for k, v in rep.items()}, indent=1, default=float))
    return 0 if rep["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
