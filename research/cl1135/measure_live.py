"""CL-1135 step 1, own measurement: the live T1 paper book's edge read three ways.

Reads (read-only) the LIVE stores of the main tree: data/tester/t1_state.jsonl (each strategy's
equity per bar, windowed at its newest restart exactly as the sizer reads it), data/tester/registry.jsonl
(each strategy's legs) and data/tester/consumed_bars.jsonl (the closes the engine consumed, per series:
the strategy's OWN instrument held, its natural buy-and-hold benchmark over the same bars). A date can be
consumed more than once with a revised value; each date's NEWEST consumption is used and prev_value never,
so one return cannot mix two vintages.

Per strategy, over the same consecutive bar-date pairs:
  Z  = evidence_sizing over the strategy's returns (production code, as sized today: informative steps,
       against zero): status, mean, edge_lower_95
  X  = mean(r - b) over ALL bars, lower 95% (excess over the own-instrument buy-and-hold)
  J  = OLS r = a + beta*b over ALL bars: a (Jensen's alpha per bar), its lower 95%, beta
The bars are NOT the restated path (paper_rate.restated_bar_path): restatement moves costs by bps a step and
cannot move beta, which is the question here; stated, not hidden.
Usage: py -3.14 research/cl1135/measure_live.py [--live ROOT] [--json OUT]
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from adaptive_apex.testing.asset_access import legs_of  # noqa: E402
from adaptive_apex.testing.evidence_sizing import Z_95, evidence_sizing  # noqa: E402
from adaptive_apex.testing.forward_exposure import bar_path  # noqa: E402
from adaptive_apex.testing.window_restart import windowed  # noqa: E402


def rows(p):
    got = []
    for line in open(p, encoding="utf-8"):
        try:
            got.append(json.loads(line))
        except ValueError:
            pass
    return got


def lb(xs):
    n = len(xs)
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / (n - 1)
    return m, m - Z_95 * math.sqrt(v / n)


def ols(r, b):
    n = len(r)
    mb, mr = sum(b) / n, sum(r) / n
    sbb = sum((x - mb) ** 2 for x in b)
    if sbb <= 0 or n < 3:
        return None
    beta = sum((x - mb) * (y - mr) for x, y in zip(b, r)) / sbb
    a = mr - beta * mb
    res = [y - a - beta * x for x, y in zip(b, r)]
    s2 = sum(e * e for e in res) / (n - 2)
    se_a = math.sqrt(s2 * (1.0 / n + mb * mb / sbb))
    return a, a - Z_95 * se_a, beta


def closes_of(path):
    newest = {}
    for r in rows(path):
        s = str(r.get("series", ""))
        if s.endswith("|1d") and r.get("value") is not None:
            k = (s[:-3], str(r["date"])[:10])
            c = str(r.get("consumed_on") or "")
            if k not in newest or c >= newest[k][0]:
                newest[k] = (c, float(r["value"]))
    closes = {}
    for (inst, d), (_, v) in newest.items():
        closes.setdefault(inst, {})[d] = v
    return closes


def measure(live):
    t = live / "data" / "tester"
    state = windowed(live, rows(t / "t1_state.jsonl"))
    reg = {r["strategy_id"]: r for r in rows(t / "registry.jsonl")}
    closes = closes_of(t / "consumed_bars.jsonl")
    out = []
    for sid in sorted({r.get("strategy_id") for r in state if r.get("strategy_id")}):
        rec = {"strategy_id": sid}
        legs = legs_of(reg[sid]) if sid in reg else ()
        rec["legs"] = list(legs)
        path = bar_path(state, sid)
        if len(legs) != 1 or legs[0] not in closes or len(path) < 3:
            rec["why_skipped"] = "not one leg with consumed closes, or under 3 bars"
            out.append(rec)
            continue
        cl = closes[legs[0]]
        r_all, b_all = [], []
        for (d0, e0), (d1, e1) in zip(path, path[1:]):
            if e0 > 0 and d0 in cl and d1 in cl:
                r_all.append(e1 / e0 - 1.0)
                b_all.append(cl[d1] / cl[d0] - 1.0)
        rec["n_pairs"] = len(r_all)
        if len(r_all) < 3:
            rec["why_skipped"] = "under 3 bar pairs with a close"
            out.append(rec)
            continue
        rets = [e1 / e0 - 1 for (_, e0), (_, e1) in zip(path, path[1:]) if e0 > 0]
        es = evidence_sizing(rets)
        rec.update(Z_status=es.status, Z_n_inf=es.n_informative, Z_mean=es.mean, Z_lb=es.edge_lower_95,
                   exposure=sum(1 for x in r_all if x != 0.0) / len(r_all))
        rec["X_mean"], rec["X_lb"] = lb([x - y for x, y in zip(r_all, b_all)])
        j = ols(r_all, b_all)
        if j:
            rec["J_alpha"], rec["J_lb"], rec["beta"] = j
        rec["B_mean"], rec["B_lb"] = lb(b_all)
        out.append(rec)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--json")
    a = ap.parse_args()
    out = measure(pathlib.Path(a.live))
    print(f"{'strategy':22} {'n':>4} {'expo':>5} {'Z':>20} {'Zmean':>9} {'Zlb':>9} {'Xlb':>9} "
          f"{'alpha':>9} {'Jlb':>9} {'beta':>6}")
    for r in out:
        if "why_skipped" in r:
            print(f"{r['strategy_id']:22} skipped: {r['why_skipped']}")
            continue
        print(f"{r['strategy_id']:22} {r['n_pairs']:>4} {r['exposure']:>5.2f} {r['Z_status']:>20} "
              f"{r['Z_mean']:>9.5f} {r['Z_lb']:>9.5f} {r['X_lb']:>9.5f} {r.get('J_alpha', float('nan')):>9.5f} "
              f"{r.get('J_lb', float('nan')):>9.5f} {r.get('beta', float('nan')):>6.2f}")
    m = [r for r in out if "Z_lb" in r]
    zpos = [r for r in m if r["Z_mean"] > 0]
    print(f"\nmeasured {len(m)} of {len(out)}; SIZED against zero: {sum(1 for r in m if r['Z_status'] == 'SIZED')}"
          f" (HOLD: {sum(1 for r in m if r['Z_status'] == 'SIZED' and r['strategy_id'].startswith('HOLD-'))});"
          f" mean>0 against zero: {len(zpos)}; of those alpha<=0: {sum(1 for r in zpos if r.get('J_alpha', 0) <= 0)};"
          f" Z_lb>0: {sum(1 for r in m if r['Z_lb'] > 0)}; J_lb>0: {sum(1 for r in m if r.get('J_lb', -1) > 0)};"
          f" X_lb>0: {sum(1 for r in m if r['X_lb'] > 0)}")
    if a.json:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=1), a.json)


if __name__ == "__main__":
    main()
