r"""R-F94-1, step 1: what the Copenhagen over-charge does today, read on the live stores and this tree,
so each option (quote entitlement, declare the series, keep it stated, a delayed in-session quote
witness, a cap from the exchange's own daily range) can be broken on it. Read-only; prints, writes
nothing.

    py -3.14 research/measure_r_f94_1_options.py

READS (live root, read-only): data/cache/{GMAB,NOVO-B}_CO_{15m,ohlcv}.csv and every *_15m.csv with
a non-US suffix; data/loop_state/bg_progress.jsonl (the toll gate's outcomes on the two names);
data/trials/kc4_pool.jsonl (trials counted on the two names); data/health/ibkr_quote_spreads.jsonl
(what the account's quote sampler has recorded, by grade). And this tree's code: the charge
(`cell_cost.derive_non_us_equity`), the estimators (`execution/spread_estimate.py`).

LIMIT, STATED: the window is the derivation's own (365 days to TODAY). A toll-gate row's gross
figure is parsed from its outcome text ("<gross>bps/trip < <k>x cost <c>bps"), the only place the
store records it.
"""
from __future__ import annotations

import collections
import csv
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
D = LIVE / "data"
CACHE = D / "cache"
TODAY = date(2026, 11, 20)
NAMES = ("GMAB.CO", "NOVO-B.CO")
DEFAULT_COST = 2 * 5.51 / 1e4  # scripts/loop_background.py DEFAULT_COST, read 2026-11-20


def rows(p: Path):
    if not p.exists():
        return
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.strip():
            try:
                yield json.loads(ln)
            except ValueError:
                continue


def ohlcv(sym: str, start: date, end: date):
    p = CACHE / (sym.replace(".", "_") + "_ohlcv.csv")
    out = []
    with open(p, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d = date.fromisoformat(r["date"][:10])
            if start < d <= end:
                out.append((d, float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])))
    return out


def closes15(sym: str, start: date, end: date):
    p = CACHE / (sym.replace(".", "_") + "_15m.csv")
    out = []
    with open(p, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d = date.fromisoformat(r["date"][:10])
            if start < d <= end:
                out.append((r["date"], float(r["value"])))
    return out


def main() -> int:
    from adaptive_apex.research import cell_cost as CC
    from adaptive_apex.execution import spread_estimate as SE

    start = TODAY - timedelta(days=CC.DERIVE_WINDOW_DAYS)
    print(f"window {start}..{TODAY}; DEFAULT_COST {DEFAULT_COST * 1e4:.2f} bps rt")

    print("\n== 1. the charge today (cell_cost.derive_non_us_equity, live cache)")
    charge = {}
    for s in NAMES:
        d = CC.derive_non_us_equity(s, as_of=TODAY, equity_rt=DEFAULT_COST, cache_dir=str(CACHE))
        charge[s] = d.round_trip * 1e4
        print(f"  {s}: case {d.case}, round trip {d.round_trip * 1e4:.2f} bps, floor {d.floor * 1e4:.2f}, "
              f"roll {d.spread_bps}")
        fees = re.search(r"fees charged ([0-9.]+) bps", d.basis)
        print(f"     fees charged {fees.group(1) if fees else '?'} bps")

    print("\n== 2. Roll-15m across every non-US 15m series in the cache (rho1, identified)")
    table = []
    for p in sorted(CACHE.glob("*_15m.csv")):
        stem = p.name[:-8]
        if "_" not in stem:
            continue
        sym = stem.rsplit("_", 1)[0] + "." + stem.rsplit("_", 1)[1]
        if CC.non_us_exchange(sym) is None:
            continue
        cl = [v for _, v in closes15(sym, start, TODAY)]
        if len(cl) < CC.MIN_15M_CLOSES:
            continue
        r = [cl[i + 1] / cl[i] - 1.0 for i in range(len(cl) - 1) if cl[i] > 0]
        m = sum(r) / len(r)
        v = sum((x - m) ** 2 for x in r)
        c1 = sum((r[i] - m) * (r[i + 1] - m) for i in range(len(r) - 1))
        rho = c1 / v if v else 0.0
        ident = SE.roll_identification(cl)
        table.append((rho, sym, len(cl), ident.identified, ident.spread_bps))
    table.sort()
    ex = collections.Counter(s.rsplit(".", 1)[1] for _, s, *_ in table)
    print(f"  {len(table)} non-US series with >= {CC.MIN_15M_CLOSES} closes, by exchange {dict(ex)}")
    for rho, sym, n, idt, sp in table[:8]:
        print(f"  {sym:14s} n {n:5d} rho1 {rho:+.3f} identified {idt} spread {sp}")
    nid = [(s, sp) for _, s, _, idt, sp in table if idt]
    print(f"  IDENTIFIED (charged THIN_ROLL): {len(nid)}: " + ", ".join(f"{s} {sp:.1f}" for s, sp in nid))

    print("\n== 3. the exchange's own daily range (official OHLC) as a witness, same window")
    for s in NAMES + ("MSFT.US", "AAPL.US"):
        try:
            bars = ohlcv(s, start, TODAY)
        except FileNotFoundError:
            print(f"  {s}: no ohlcv cache")
            continue
        h = [b[2] for b in bars]
        lo = [b[3] for b in bars]
        o = [b[1] for b in bars]
        c = [b[4] for b in bars]
        cs, ncs = SE.cs_spread_bps(h, lo)
        ar, nar = SE.ar_spread_bps(h, lo, c)
        ed, ned = SE.edge_spread_bps(o, h, lo, c)
        print(f"  {s:10s} {len(bars)} days: Corwin-Schultz {cs:.1f} bps, Abdi-Ranaldo {ar:.1f}, EDGE {ed:.1f}")

    print("\n== 4. containment: 15m closes outside the session's official [low, high]")
    for s in NAMES:
        bars = {b[0]: b for b in ohlcv(s, start, TODAY)}
        cl = closes15(s, start, TODAY)
        out = [(t, v, bars[date.fromisoformat(t[:10])]) for t, v in cl if date.fromisoformat(t[:10]) in bars
               and not (bars[date.fromisoformat(t[:10])][3] <= v <= bars[date.fromisoformat(t[:10])][2])]
        days_out = len({t[:10] for t, _, _ in out})
        print(f"  {s}: {len(out)} of {len(cl)} closes ({100 * len(out) / max(1, len(cl)):.1f}%) on "
              f"{days_out} of {len(bars)} days")

    print("\n== 4b. containment across every non-US 15m series (share of closes outside the official range)")
    cont = []
    for _, sym, *_ in table:
        try:
            bars = {b[0]: b for b in ohlcv(sym, start, TODAY)}
        except FileNotFoundError:
            continue
        cl = [(t, v) for t, v in closes15(sym, start, TODAY) if date.fromisoformat(t[:10]) in bars]
        if not cl:
            continue
        n_out = sum(1 for t, v in cl if not (bars[date.fromisoformat(t[:10])][3] <= v
                                              <= bars[date.fromisoformat(t[:10])][2]))
        cont.append((n_out / len(cl), sym))
    cont.sort(reverse=True)
    print(f"  {len(cont)} series; top 10: " + ", ".join(f"{s} {100 * f:.1f}%" for f, s in cont[:10]))
    fs = sorted(f for f, _ in cont)
    print(f"  median {100 * fs[len(fs) // 2]:.2f}%, p90 {100 * fs[int(0.9 * (len(fs) - 1))]:.2f}%")

    print("\n== 5. creation: the toll gate on the two names (bg_progress), gross vs charge")
    gross = []
    pat = re.compile(r"toll gate: (-?[0-9.]+)bps/trip < ([0-9.]+)x cost ([0-9.]+)bps")
    outc = collections.Counter()
    for r in rows(D / "loop_state" / "bg_progress.jsonl"):
        cell = str(r.get("cell", ""))
        if not cell.startswith(NAMES):
            continue
        o = str(r.get("outcome", ""))
        outc[o.split(":")[0]] += 1
        m = pat.search(o)
        if m:
            gross.append((cell, float(m.group(1)), float(m.group(2)), float(m.group(3)), r.get("t", "")[:10]))
    print(f"  {sum(outc.values())} progress rows on the two names; by stage: {dict(outc.most_common(8))}")
    print(f"  toll-gate kills: {len(gross)}; dates {min(g[4] for g in gross)}..{max(g[4] for g in gross)}")
    gs = sorted(g[1] for g in gross)
    print(f"  gross bps/trip at the kill: min {gs[0]:.1f}, median {gs[len(gs) // 2]:.1f}, max {gs[-1]:.1f}")
    for lab, cost in (("C keep (today)", charge["GMAB.CO"]), ("B fees-or-constant", 11.02),
                      ("a 20 bps charge", 20.0), ("a 40 bps charge", 40.0), ("a 60 bps charge", 60.0)):
        n = sum(1 for g in gross if g[1] >= g[2] * cost)
        print(f"  would clear the toll gate at {lab} {cost:.1f} bps: {n} of {len(gross)}")

    print("\n== 6. trials counted on the two names (kc4_pool)")
    kc = [r for r in rows(D / "trials" / "kc4_pool.jsonl") if any(n in json.dumps(r) for n in NAMES)]
    print(f"  {len(kc)} kc4 rows name GMAB.CO or NOVO-B.CO")

    print("\n== 7. the account's quote sampler, by grade (ibkr_quote_spreads.jsonl)")
    for r in rows(D / "health" / "ibkr_quote_spreads.jsonl"):
        sym = r.get("symbol") or r.get("held") or r.get("instrument")
        if sym and "." in str(sym) and not str(sym).endswith((".US", ".FOREX")):
            two = [x for x in r.get("series", []) if x.get("two_sided")]
            sp = [round(x["spread_bps"], 2) for x in two if x.get("spread_bps") is not None]
            print(f"  {sym} {r.get('run_on')}: grades {r.get('grades')}, samples {r.get('samples')}, "
                  f"two-sided {len(two)}, counted {r.get('counted')}, spreads {sp[:5]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
