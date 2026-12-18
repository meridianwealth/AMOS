"""CL-1440 step 1 (F321, session A5): what forward evidence of edge life exists
on our stores today, read-only.

For every admitted strategy (t0_frozen + tester registry), replay its frozen
rule GROSS (cost 0) through forward_edge_check's own arithmetic, cut at its
verdict of record (verdict_dates over bg_passes/bg_failures), and report:
dev bars, fresh bars, dev mean and fresh mean per bar (where the rule holds a
position: per IN-MARKET bar, so a rule mostly out of the market is not diluted),
and the fresh mean by age bucket since the verdict.

Usage: py -3.14 research/R-CL1440-gate/measure_forward_life.py LIVE_REPO
"""
from __future__ import annotations

import json
import statistics
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from adaptive_apex.research.forward_edge_check import (  # noqa: E402
    _jsonl, fresh_window, positions, verdict_dates)
from adaptive_apex.research.held_book import (  # noqa: E402
    load_research_series, replay_daily_returns)
from adaptive_apex.testing.averaged_position import (  # noqa: E402
    is_station, position_path)
from adaptive_apex.testing.t0_parity import _rule_signals  # noqa: E402


def main(repo: Path) -> None:
    frozen = {r["strategy_id"]: r for r in _jsonl(repo / "data/tester/t0_frozen.jsonl")}
    reg = {r["strategy_id"]: r for r in _jsonl(repo / "data/tester/registry.jsonl")}
    vd = verdict_dates(_jsonl(repo / "data/loop_state/bg_passes.jsonl"),
                       _jsonl(repo / "data/loop_state/bg_failures.jsonl"))
    cache = repo / "data" / "cache"
    rows = []
    for sid, fz in sorted(frozen.items()):
        inst = fz.get("instrument") or (reg.get(sid) or {}).get("instrument")
        v = vd.get(sid) or str((reg.get(sid) or {}).get("verified_on") or "")[:10]
        if not v:
            print(f"{sid}: no verdict day"); continue
        try:
            series = list(load_research_series(str(inst), cache).rows)
        except Exception as e:  # report, never hide
            print(f"{sid}: series unreadable ({type(e).__name__}: {e})"); continue
        if not series:
            print(f"{sid}: empty series"); continue
        fam, params = fz["family"], fz.get("params", {})
        sig = (position_path(fam, params, series) if is_station(params)
               else _rule_signals(fam, dict(params), series))
        rets, _ = replay_daily_returns(fam, params, series, 0.0)
        held = positions(sig, series)
        dates = [d for d, _ in series]
        dev = [d for d in dates if d <= v and d in rets]
        fresh, win = fresh_window(rets, held, dates, verdict_on=v)
        after = [d for d in dates if d > v and d in rets][win["purged_straddle"]:]
        dev_in = [rets[d] for d in dev if held.get(d)]
        fr_in = [(d, rets[d]) for d in after if held.get(d)]
        vday = date.fromisoformat(v)
        rows.append({
            "sid": sid, "family": fam, "inst": inst, "verdict_on": v,
            "last": dates[-1], "dev_bars": len(dev), "fresh_bars": len(fresh),
            "dev_in": len(dev_in), "fresh_in": len(fr_in),
            "dev_mean_in": statistics.fmean(dev_in) if dev_in else None,
            "dev_cv_in": (statistics.stdev(dev_in) / abs(statistics.fmean(dev_in))
                          if len(dev_in) > 1 and statistics.fmean(dev_in) else None),
            "fresh_mean_in": statistics.fmean([r for _, r in fr_in]) if fr_in else None,
            "fresh_age_days": [((date.fromisoformat(d) - vday).days, r) for d, r in fr_in],
        })
    print(f"admitted with frozen params: {len(frozen)}; read: {len(rows)}")
    fb = sorted(r["fresh_bars"] for r in rows)
    print(f"fresh bars per strategy: min {fb[0]} median {fb[len(fb)//2]} max {fb[-1]}")
    fi = sorted(r["fresh_in"] for r in rows)
    print(f"fresh IN-MARKET bars: min {fi[0]} median {fi[len(fi)//2]} max {fi[-1]}; total {sum(fi)}")
    vds = sorted(r["verdict_on"] for r in rows)
    print(f"verdict days: {vds[0]} .. {vds[-1]}; series last days: "
          f"{min(r['last'] for r in rows)} .. {max(r['last'] for r in rows)}")
    ratios = [r["fresh_mean_in"] / r["dev_mean_in"] for r in rows
              if r["fresh_mean_in"] is not None and r["dev_mean_in"] and r["dev_mean_in"] > 0]
    if ratios:
        print(f"fresh/dev mean ratio per strategy (dev>0): n {len(ratios)}, median "
              f"{statistics.median(ratios):.2f}, IQR {statistics.quantiles(ratios, n=4)[0]:.2f}"
              f"..{statistics.quantiles(ratios, n=4)[2]:.2f}")
    # pooled, normalised by each strategy's dev in-market sd: age buckets
    buckets = [(0, 30), (31, 60), (61, 90), (91, 120), (121, 400)]
    for lo, hi in buckets:
        z, n_s = [], set()
        for r in rows:
            if not r["dev_mean_in"] or r["dev_in"] < 30:
                continue
            for a, x in r["fresh_age_days"]:
                if lo <= a <= hi:
                    z.append(x / abs(r["dev_mean_in"]) if r["dev_mean_in"] else 0.0)
                    n_s.add(r["sid"])
        if z:
            se = statistics.stdev(z) / len(z) ** 0.5 if len(z) > 1 else float("nan")
            print(f"age {lo:>3}-{hi:<3} days: {len(z):>5} in-market bars from {len(n_s):>2} "
                  f"strategies; mean fresh/|dev mean| {statistics.fmean(z):+.2f} (se {se:.2f})")
        else:
            print(f"age {lo:>3}-{hi:<3} days: none")
    cvs = sorted(r["dev_cv_in"] for r in rows if r["dev_cv_in"])
    if cvs:
        cv = statistics.median(cvs)
        print(f"dev in-market sd/|mean| per bar: n {len(cvs)}, median {cv:.1f}, "
              f"IQR {statistics.quantiles(cvs, n=4)[0]:.1f}..{statistics.quantiles(cvs, n=4)[2]:.1f}")
        for hw in (0.12, 0.25):
            need = (1.96 * cv / hw) ** 2
            print(f"  in-market bars per age bucket for a +/-{hw} interval on the "
                  f"normalised edge (iid, median cv): {need:,.0f}")
    # option O4: pooled slope of the normalised fresh edge on age (days since
    # the verdict), OLS, with a strategy-cluster (CR1) standard error
    pts = [(r["sid"], a, x / abs(r["dev_mean_in"])) for r in rows
           if r["dev_mean_in"] and r["dev_in"] >= 30 for a, x in r["fresh_age_days"]]
    if len(pts) > 2:
        n = len(pts)
        am = statistics.fmean(a for _, a, _ in pts)
        ym = statistics.fmean(y for _, _, y in pts)
        sxx = sum((a - am) ** 2 for _, a, _ in pts)
        b = sum((a - am) * (y - ym) for _, a, y in pts) / sxx
        c0 = ym - b * am
        res = {}
        for s, a, y in pts:
            res.setdefault(s, 0.0)
            res[s] += (a - am) * (y - c0 - b * a)
        g = len(res)
        v_cl = (g / (g - 1)) * sum(u * u for u in res.values()) / sxx ** 2 if g > 1 else float("nan")
        sd_age = (sxx / n) ** 0.5
        print(f"O4 pooled slope: n {n} bars, {g} strategies, sd(age) {sd_age:.1f} days; "
              f"beta {b:+.4f}/day of the dev edge, cluster se {v_cl ** 0.5:.4f}")
        for L in (1, 2, 5, 10):
            print(f"  L={L:>2} days: life {max(0.0, min(1.0, 1 + b * L)):.3f}, "
                  f"95% half-width on beta*L {1.96 * v_cl ** 0.5 * L:.3f}")
    by_fam = {}
    for r in rows:
        by_fam.setdefault(r["family"], []).append(r["fresh_in"])
    print("by family (strategies, fresh in-market bars): " + ", ".join(
        f"{f} {len(v)}/{sum(v)}" for f, v in sorted(by_fam.items())))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
