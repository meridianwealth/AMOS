"""R-CL1559-2 gate, run 3: does the volatility-capped opening-auction BUY, V4 = d x (1 + min(4 x
sigma_20, 0.20)), bind rarely and cost nothing measurable on the T2 strategies' ACTUAL entry days,
on a period k = 4 never saw? (F268 / CL-1559; Hussain's send-back, ledger addendum 2044;
pre-registered in research/R-CL1559-2-risk-bounded-open-entry.md section 8, committed at 8ca222ea
before this file existed.)

Sets: A, each T2 listed-equity strategy's frozen rule on its own instrument (gates pooled); B, each
of A's rules on every listed-equity series with opens (gates per family); P, the paper record's
entries (reported). Holdout: decision day before 2022-11-29, the first bar step 1 and runs 1-2 read.
Hypotheses on V4, holdout: H5 per-family miss rate in B <= 1.0%; H6 net cost <= +0.5 bp/entry at
h=5 and h=20 in B per family, B pooled and A pooled. V5 is the registered fallback.

Usage: py -3.14 scripts/mc_cl1559_2_entries.py --live-root PATH [--out PATH].
No clock (S8), no draw: every entry is enumerated. Nothing on the order path."""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import mc_cl1559_2_vol_cap as g  # noqa: E402  (the registered arms, fill rule, series and sigma)

R24 = {"plants": ["the T2 strategies' own entry days on the held-back period (set A)",
                  "each family's entry days on every listed-equity series (set B)"],
       "twin": "the every-day miss rate on the same instruments and held-back period (the baseline)",
       "red": ["a family whose entry-day miss rate exceeds 1.0% (H5)",
               "a net cost above +0.5 bp per entry at h=5 or h=20 (H6)"],
       "green": ["V4 holds H5 for every family in set B and H6 in B per family, B pooled and A pooled"],
       "same_path": "the registered limit-on-open fill rule of mc_cl1559_2_vol_cap (imported, unchanged) "
                    "on the entries of held_book._rule_signals, the replay the estate judges with",
       "seeds": {"fixed": "none: a deterministic replay; every entry is enumerated, nothing is drawn",
                 "fresh": "none: a deterministic replay; no sampling to refresh"}}

#: The held-back period's end: the first bar (sigma window included) that step 1 or runs 1-2 read,
#: AAPL.US. Derived from data and re-derived at the run (`cutoff`); a mismatch refuses the run.
CUT = "2022-11-29"
H5_BAR = 0.010          # a priori (note section 8): ~4-8x run 2's every-day rate of 0.13%-0.27%
H6_BAR_BP = g.H1_BAR_BP  # +0.5 bp, H1's bar unchanged
THIN = 300
ARMS = ("V4", "V5", "V3", "O1'", "O0")
OUT = os.path.join(os.path.dirname(HERE), "artifacts", "mc_cl1559_2_entries.json")


def cutoff(live) -> str:
    first = {}
    for s in g.ROSTER:
        rows = g.series(live, s)
        if not rows or len(rows) < g.N_W + g.N_SIG + 2:
            continue
        k = len(g.entries(rows)) - 2 * g.N_W
        first[s] = rows[max(0, k)][0]
    for s in g.DECLARED:
        rows = g.series(live, s)
        if rows:
            k = len(g.entries(rows)) - g.N_D
            first[s] = rows[max(0, k)][0]
    return min(first.values())


def rule_entries(family, params, rows):
    """{decision date} on which the frozen rule enters from flat (held_book's replay convention)."""
    from adaptive_apex.research.held_book import _rule_signals
    ser = [(d, a) for d, _o, a in rows]
    sig = _rule_signals(family, dict(params), ser)
    pos, out = 0, set()
    for d, _ in ser:
        v = sig.get(d)
        if v is None:
            continue
        if v and not pos:
            out.add(d)
        pos = 1 if v else 0
    return out


def by_decision(rows):
    """{decision date: (entry date, d, o, sigma_20, closes)} from the registered entries()."""
    e = g.entries(rows)
    return {rows[i + g.N_SIG][0]: e[i] for i in range(len(e))}


def cp_upper(k, n, a=0.05):
    """Clopper-Pearson one-sided-pair upper bound (two-sided 95%) on k of n, by bisection."""
    if n == 0:
        return None
    if k >= n:
        return 1.0

    def cdf(p):
        # in log space: the first attempt of run 3 overflowed on the every-day baseline (n ~ 10^5)
        lp, lq = math.log(p), math.log1p(-p)
        return sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                            + i * lp + (n - i) * lq) for i in range(k + 1))
    lo, hi = k / n, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if cdf(mid) > a / 2:
            lo = mid
        else:
            hi = mid
    return round(hi, 5)


def leg(arm, seq):
    r = g.cost_leg(arm, seq) if seq else {"entries": 0, "misses": 0, "net_bp": {h: None for h in g.HS}}
    n = r["entries"]
    r["miss_rate"] = round(r["misses"] / n, 5) if n else None
    r["miss_rate_cp95_upper"] = cp_upper(r["misses"], n)
    return r


def misses_listed(seq):
    out = []
    for date, d, o, sig, cl in seq:
        if g.buy_fills("V4", d, sig, o, g.TICKS[0]) == "miss":
            out.append({"entry": date, "gap": round(o / d - 1, 5), "sigma_20": round(sig, 5),
                        "cap": round(min(4 * sig, 0.20), 5),
                        "forgone_bp": {h: (round((cl[h] / o - 1) * 1e4, 1) if cl[h] else None)
                                       for h in g.HS}})
    return out


def run(live: str) -> dict:
    cut = cutoff(live)
    if cut != CUT:
        raise SystemExit(f"REFUSED: the held-back cutoff re-derives as {cut}, not the registered {CUT}")
    st = json.load(open(os.path.join(live, "data", "tester", "t2_status.json"), encoding="utf-8"))["status"]
    frozen = [json.loads(ln) for ln in open(os.path.join(live, "data", "tester", "t0_frozen.jsonl"),
                                           encoding="utf-8") if ln.strip()]
    A = []
    for r in frozen:
        if r["family"] == "buy_and_hold" or r["strategy_id"] not in st:
            continue
        if r["instrument"].endswith(".FOREX"):
            continue
        rows = g.series(live, r["instrument"])
        if rows:
            A.append((r, rows))
    universe = []
    for s in tuple(g.ROSTER) + tuple(g.DECLARED) + tuple(r["instrument"] for r, _ in A):
        if s not in universe:
            rows = g.series(live, s)
            if rows and len(rows) > g.N_SIG + 2:
                universe.append(s)
    cache = {s: g.series(live, s) for s in universe}
    bydec = {s: by_decision(rows) for s, rows in cache.items()}

    out = {"cutoff": cut, "set_A": {}, "set_B": {}, "baseline": {}, "set_P": {}, "arms": {}}
    A_hold, A_in = [], []
    for r, rows in A:
        ent = rule_entries(r["family"], r["params"], rows)
        bd = bydec[r["instrument"]]
        hold = [bd[d] for d in sorted(ent) if d in bd and d < cut]
        ins = [bd[d] for d in sorted(ent) if d in bd and d >= cut]
        A_hold += hold
        A_in += ins
        out["set_A"][r["strategy_id"]] = {
            "family": r["family"], "instrument": r["instrument"], "params": r["params"],
            "holdout": {a: leg(a, hold) for a in ARMS}, "in_sample": {a: leg(a, ins) for a in ARMS},
            "v4_misses_holdout": misses_listed(hold), "v4_misses_in_sample": misses_listed(ins)}
    fam_rules = {}
    for r, _ in A:
        fam_rules.setdefault(r["family"], []).append(r)
    B_all = []
    for fam, rules in fam_rules.items():
        seq = []
        for r in rules:
            for s in universe:
                ent = rule_entries(fam, r["params"], cache[s])
                seq += [bydec[s][d] for d in sorted(ent) if d in bydec[s] and d < cut]
        B_all += seq
        out["set_B"][fam] = {a: leg(a, seq) for a in ARMS}
        out["set_B"][fam]["thin"] = len(seq) < THIN
        out["set_B"][fam]["v4_misses"] = misses_listed(seq)
    every = [e for s in universe for d, e in bydec[s].items() if d < cut]
    out["baseline"] = {a: leg(a, every) for a in ("V4", "V5")}
    # Set P: the paper record (in-sample, reported only).
    held_prev, P = {}, {}
    ids = {r["strategy_id"]: r for r, _ in A}
    for ln in open(os.path.join(live, "data", "tester", "t1_state.jsonl"), encoding="utf-8"):
        if not ln.strip():
            continue
        row = json.loads(ln)
        sid = str(row.get("strategy_id"))
        base = sid.split("|")[0]
        if base not in ids:
            continue
        h = 1 if row.get("held") else 0
        if h and not held_prev.get(sid, 0):
            day = str(row.get("last_date"))[:10]
            e = bydec[ids[base]["instrument"]].get(day)
            P.setdefault(base, []).append(e if e else {"decision": day, "unreadable": "no bar"})
        held_prev[sid] = h
    for sid, es in P.items():
        rows_ok = [e for e in es if isinstance(e, tuple)]
        out["set_P"][sid] = {"entries": len(es), "readable": len(rows_ok),
                             "V4": leg("V4", rows_ok), "v4_misses": misses_listed(rows_ok)}
    for arm in ARMS:
        fam = {f: out["set_B"][f][arm] for f in out["set_B"]}
        bp = leg(arm, B_all)
        ap = leg(arm, A_hold)
        h5 = all(v["miss_rate"] is not None and v["miss_rate"] <= H5_BAR for v in fam.values())
        h6 = (all(v["net_bp"][h] is not None and v["net_bp"][h] <= H6_BAR_BP for v in fam.values() for h in g.HS)
              and all(x["net_bp"][h] <= H6_BAR_BP for x in (bp, ap) for h in g.HS))
        out["arms"][arm] = {"B_pooled": bp, "A_pooled_holdout": ap, "A_pooled_in_sample": leg(arm, A_in),
                            "holds": {"H5": h5, "H6": h6}}
    v4 = all(out["arms"]["V4"]["holds"].values())
    v5 = all(out["arms"]["V5"]["holds"].values())
    out["verdict"] = "GREEN" if v4 else ("GREEN_V5_FALLBACK" if v5 else "RED")
    out["legs"] = {"A_strategies": len(A), "A_holdout": len(A_hold), "A_in_sample": len(A_in),
                   "B_universe": len(universe), "B_holdout": len(B_all), "baseline_days": len(every)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", required=True)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    rec = run(a.live_root)
    rec["gate"] = "mc_cl1559_2_entries"
    text = json.dumps(rec, indent=2, sort_keys=True, default=str) + "\n"
    from adaptive_apex.governance.gate_report import write_record
    print(text, end="")
    print(f"record: {write_record(text, a.out)}")
    return 0 if rec["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
