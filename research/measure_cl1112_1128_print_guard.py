"""F18 / CL-1112, CL-1128 (session A14, 2026-12-14): step-1 measurement for
research/R-CL1112-1128-forward-print-guard.md. READ-ONLY on the store root it is
given; writes nothing.

    py -3.14 research/measure_cl1112_1128_print_guard.py <store root>

What it measures, each on the stores named:
  M1  every FORWARD bar the paper stage consumed (`data/tester/consumed_bars.jsonl`,
      first-consumed value and its previous bar of the same vintage): how many
      the policy's neighbour band would flag if judged on its LEFT side only
      (the only side a forward step has), at the policy file's k, half_window,
      min_side and granularity (`config/outlier_policy.yaml`, never copied);
  M2  for each M1 flag, the instrument's cached 1h day return that day:
      confirms, refutes (print_repair.REFUTE, its one owner) or unread;
  M3  restatements: the consumed one-bar log return against today's cache's
      return for the same two dates (|diff| > 0.01, chosen a priori: 1% of log
      return, ten times a rounding residue);
  M4  the two-sided rule (print_repair.repair, CL-97's owner) on today's cache of
      each T1 instrument, restricted to the paper life (dates after verified_on);
  M5  S1-1: the book series as milestone_score builds it, its date count, and the
      comparator with and without print_repair on the instrument closes.
"""
from __future__ import annotations

import json
import math
import os
import sys
from collections import Counter, defaultdict

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.dirname(__file__))))

from adaptive_apex.research.outlier_policy import load_policy, _median, _tick  # noqa: E402
from adaptive_apex.series import print_repair as PR  # noqa: E402

POL = load_policy(ROOT)
RULE = POL["data_errors"]["rule"]
K, HW, MS, GT = float(RULE["k"]), int(RULE["half_window"]), int(RULE["min_side"]), float(RULE["granularity_ticks"])
RESTATE = 0.01


def rows(p):
    p = os.path.join(ROOT, p)
    if not os.path.exists(p):
        return []
    out = []
    with open(p, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            ln = ln.strip().strip("\x00")
            if ln:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    return out


def cache(sym, iv):
    from adaptive_apex.data_vendors.market_data import cache_path
    name = cache_path(sym, iv).name
    p = os.path.join(ROOT, "data", "cache", name)
    if not os.path.exists(p):
        return None
    out = []
    with open(p, encoding="utf-8", errors="replace") as fh:
        next(fh, None)
        for ln in fh:
            a = ln.strip().split(",")
            if len(a) >= 2:
                try:
                    out.append((a[0], float(a[1])))
                except ValueError:
                    pass
    return out


def left_band(prev_logs, x):
    """(flagged, dev/scale) judging log price x on its LEFT neighbours only."""
    left = prev_logs[-HW:]
    if len(left) < MS:
        return None, None
    med = _median(left)
    scale = sum(abs(v - med) for v in left) / len(left)
    if scale <= 0:
        return None, None
    t = _tick(left)
    dev = abs(x - med)
    return dev > K * scale + (GT * t if t > 0 else 0.0), dev / scale


def main():
    consumed = [r for r in rows("data/tester/consumed_bars.jsonl") if str(r.get("series", "")).endswith("|1d")]
    by_series = defaultdict(list)
    for r in consumed:
        by_series[r["series"].split("|")[0]].append(r)
    m1 = Counter()
    flags, restated = [], []
    h1_cache = {}
    for sym, rs in sorted(by_series.items()):
        daily = cache(sym, "1d") or []
        hist = {d[:10]: v for d, v in daily}
        if sym not in h1_cache:
            h1 = cache(sym, "1h") or []
            h1_cache[sym] = PR.day_returns(h1)
        seen = set()
        for r in rs:
            d = str(r["date"])[:10]
            if d in seen:
                continue
            seen.add(d)
            m1["bars"] += 1
            v, pv = float(r["value"]), float(r.get("prev_value") or 0)
            if v <= 0 or pv <= 0:
                m1["nonpositive"] += 1
                continue
            prev_logs = [math.log(x) for dd, x in sorted(hist.items()) if dd < d and x > 0]
            # the consumed vintage's previous bar replaces today's for that date
            if prev_logs:
                prev_logs[-1] = math.log(pv)
            f, z = left_band(prev_logs, math.log(v))
            if f is None:
                m1["unjudged"] += 1
                continue
            m1["judged"] += 1
            jump = math.log(v / pv)
            today_v, today_pv = hist.get(d), hist.get(str(r.get("prev_date"))[:10])
            if today_v and today_pv and today_v > 0 and today_pv > 0:
                diff = abs(jump - math.log(today_v / today_pv))
                if diff > RESTATE:
                    restated.append({"sym": sym, "date": d, "consumed_jump": round(jump, 5),
                                     "today_jump": round(math.log(today_v / today_pv), 5)})
            if f:
                x = h1_cache[sym].get(d)
                verdict = ("unread" if x is None else
                           "refutes" if (abs(x) < PR.REFUTE * abs(jump) or x * jump < 0) else "confirms")
                flags.append({"sym": sym, "date": d, "jump": round(jump, 5), "z": round(z, 2),
                              "h1": None if x is None else round(x, 5), "h1_verdict": verdict})
    print("M1 forward bars consumed (1d):", dict(m1), "series", len(by_series))
    print("M1 left-band flags:", len(flags))
    print("M2 by 1h verdict:", dict(Counter(f["h1_verdict"] for f in flags)))
    for f in flags:
        print("   ", f)
    print("M3 restated consumed returns (|diff|>%.2f):" % RESTATE, len(restated))
    for r in restated[:40]:
        print("   ", r)

    # M4: two-sided print_repair on today's cache, paper life only
    from adaptive_apex.testing.asset_access import legs_of
    from adaptive_apex.testing.forward_holds import voided
    from adaptive_apex.testing.t0_parity import research_symbol
    void = voided(ROOT)
    regs = [r for r in rows("data/tester/registry.jsonl") if r.get("strategy_id") not in void]
    m4 = Counter()
    m4_rows = []
    done = set()
    for reg in regs:
        for inst in legs_of(reg):
            sym = research_symbol(str(inst))[0]
            if sym in done:
                continue
            done.add(sym)
            daily = cache(sym, "1d")
            if not daily:
                m4["no_cache"] += 1
                continue
            _, rd = PR.repair(daily, POL, PR.day_returns(cache(sym, "1h") or []))
            start = str(reg.get("verified_on"))[:10]
            for e in rd.get("repaired", []):
                if str(e["date"])[:10] > start:
                    m4["repaired_in_paper_life"] += 1
                    m4_rows.append(("REPAIRED", sym, e["date"], round(e["jump"], 4)))
            for w in rd.get("watched", []):
                if str(w["date"])[:10] > start:
                    m4["watched_in_paper_life:" + w["why"]] += 1
                    m4_rows.append(("WATCHED", sym, w["date"], w["why"]))
    print("M4 two-sided rule on today's cache, paper life:", dict(m4))
    for r in m4_rows:
        print("   ", r)

    # M5: S1-1 book as milestone_score builds it
    from adaptive_apex.health import milestone_score as MS_
    run_on = max((str(r.get("date"))[:10] for r in consumed), default="2026-12-14")
    ws, n, left = MS_.s1_1_windows(ROOT, run_on)
    print("M5 S1-1 run_on", run_on, "book dates", n, "complete windows", len(ws), "left out", left)

    # M6: detection power of the LEFT band on the real forward bars: each consumed
    # bar's value multiplied by (1 + m), judged on its own left neighbours.
    sizes = (0.05, 0.10, 0.25, 0.50, 1.00, -0.20, -0.50)
    hit = {m: Counter() for m in sizes}
    for sym, rs in sorted(by_series.items()):
        daily = cache(sym, "1d") or []
        hist = sorted((d[:10], v) for d, v in daily if v > 0)
        klass = "crypto" if sym.endswith(".CC") else "fx" if sym.endswith(".FOREX") else "equity"
        seen = set()
        for r in rs:
            d = str(r["date"])[:10]
            if d in seen:
                continue
            seen.add(d)
            v, pv = float(r["value"]), float(r.get("prev_value") or 0)
            if v <= 0 or pv <= 0:
                continue
            prev_logs = [math.log(x) for dd, x in hist if dd < d]
            if prev_logs:
                prev_logs[-1] = math.log(pv)
            for m in sizes:
                f, _ = left_band(prev_logs, math.log(v * (1 + m)))
                if f is None:
                    continue
                hit[m][(klass, "n")] += 1
                hit[m][(klass, "hit")] += int(bool(f))
    print("M6 left-band detection of a planted print, by class (hit / n):")
    for m in sizes:
        cells = []
        for klass in ("equity", "fx", "crypto"):
            n_, h_ = hit[m][(klass, "n")], hit[m][(klass, "hit")]
            cells.append(f"{klass} {h_}/{n_}" + (f" ({h_ / n_:.0%})" if n_ else ""))
        print(f"   m={m:+.2f}: " + ", ".join(cells))

    # M7: the RETURN form of the left band: the bar's one-bar log return against
    # k mean absolute deviations of the previous half_window one-bar log returns
    # about their median (same k, window and min_side as the policy), unplanted
    # flags with their 1h verdict, and planted power as in M6.
    def ret_band(prev_logs, x):
        rets = [b - a for a, b in zip(prev_logs, prev_logs[1:])][-HW:]
        if len(rets) < MS or not prev_logs:
            return None
        med = _median(rets)
        scale = sum(abs(v - med) for v in rets) / len(rets)
        if scale <= 0:
            return None
        t = _tick(prev_logs[-HW:])
        return abs((x - prev_logs[-1]) - med) > K * scale + (GT * t if t > 0 else 0.0)
    hit7 = {m: Counter() for m in (0.0,) + sizes}
    flags7 = []
    for sym, rs in sorted(by_series.items()):
        daily = cache(sym, "1d") or []
        hist = sorted((d[:10], v) for d, v in daily if v > 0)
        klass = "crypto" if sym.endswith(".CC") else "fx" if sym.endswith(".FOREX") else "equity"
        seen = set()
        for r in rs:
            d = str(r["date"])[:10]
            if d in seen:
                continue
            seen.add(d)
            v, pv = float(r["value"]), float(r.get("prev_value") or 0)
            if v <= 0 or pv <= 0:
                continue
            prev_logs = [math.log(x) for dd, x in hist if dd < d]
            if prev_logs:
                prev_logs[-1] = math.log(pv)
            for m in (0.0,) + sizes:
                f = ret_band(prev_logs, math.log(v * (1 + m)))
                if f is None:
                    continue
                hit7[m][(klass, "n")] += 1
                hit7[m][(klass, "hit")] += int(bool(f))
                if m == 0.0 and f:
                    x = h1_cache[sym].get(d)
                    jump = math.log(v / pv)
                    flags7.append((sym, d, round(jump, 4), None if x is None else round(x, 4),
                                   "unread" if x is None else
                                   "refutes" if (abs(x) < PR.REFUTE * abs(jump) or x * jump < 0) else "confirms"))
    print("M7 return-form left band, unplanted flags:", len(flags7),
          dict(Counter(f[-1] for f in flags7)))
    for f in flags7:
        print("   ", f)
    for m in (0.0,) + sizes:
        cells = []
        for klass in ("equity", "fx", "crypto"):
            n_, h_ = hit7[m][(klass, "n")], hit7[m][(klass, "hit")]
            cells.append(f"{klass} {h_}/{n_}" + (f" ({h_ / n_:.0%})" if n_ else ""))
        print(f"   m={m:+.2f}: " + ", ".join(cells))

    # M8: the return form over the WHOLE cached daily history of the same series
    # (every bar from the policy's min_side onward): flags, whether each persists
    # (next bar undoes < SHAPE of it: a level, read as a real move) or reverts
    # (a one-bar spike, the print shape), and the 1h verdict where a 1h day exists.
    m8 = Counter()
    ex8 = []
    for sym in sorted(by_series):
        hist = sorted((d[:10], v) for d, v in (cache(sym, "1d") or []) if v > 0)
        logs = [math.log(v) for _, v in hist]
        for i in range(MS + 1, len(logs)):
            f = ret_band(logs[:i], logs[i])
            if f is None:
                continue
            m8["judged"] += 1
            if not f:
                continue
            up = logs[i] - logs[i - 1]
            back = (logs[i + 1] - logs[i]) if i + 1 < len(logs) else None
            shape = "last" if back is None else ("reverts" if up and -back / up >= PR.SHAPE else "persists")
            x = h1_cache[sym].get(hist[i][0])
            v1 = ("unread" if x is None else
                  "refutes" if (abs(x) < PR.REFUTE * abs(up) or x * up < 0) else "confirms")
            m8[("flag", shape, v1)] += 1
            if len(ex8) < 400:
                ex8.append((sym, hist[i][0], round(up, 4), shape, v1))
    print("M8 return-form band over full cached history:", m8["judged"], "bars judged")
    for k_, v_ in sorted(((k, v) for k, v in m8.items() if k != "judged"), key=str):
        print("   ", k_, v_)
    by_sym = Counter(e[0] for e in ex8)
    print("   flags by series:", dict(by_sym.most_common(12)))
    recent = [e for e in ex8 if e[1] >= "2025-01-01"]
    print("   flags since 2025-01-01:", len(recent))
    for e in recent[:30]:
        print("     ", e)

    # M9: the ingest gate's ruled plausibility rule (runtime/data_integrity.py,
    # open item #47): |close - mean| / pstdev over the previous WINDOW closes >
    # outlier_sigma, judged once MIN_OBSERVATIONS exist. Its constants are read
    # from their owners. Planted power on the forward bars and flags over history.
    import statistics as _st
    from adaptive_apex.runtime import data_integrity as DI
    import yaml
    with open(os.path.join(ROOT, "config", "system.yaml"), encoding="utf-8") as fh:
        SIG = float(yaml.safe_load(fh)["gates"]["data_integrity"]["outlier_sigma"])

    def lvl(prev, x):
        w = prev[-DI.WINDOW:]
        if len(w) < DI.MIN_OBSERVATIONS:
            return None
        sd = _st.pstdev(w)
        return None if sd == 0 else abs(x - _st.fmean(w)) / sd > SIG
    hit9 = {m: Counter() for m in (0.0,) + sizes}
    for sym, rs in sorted(by_series.items()):
        hist = sorted((d[:10], v) for d, v in (cache(sym, "1d") or []) if v > 0)
        klass = "crypto" if sym.endswith(".CC") else "fx" if sym.endswith(".FOREX") else "equity"
        seen = set()
        for r in rs:
            d = str(r["date"])[:10]
            if d in seen:
                continue
            seen.add(d)
            v, pv = float(r["value"]), float(r.get("prev_value") or 0)
            if v <= 0 or pv <= 0:
                continue
            prev = [x for dd, x in hist if dd < d]
            if prev:
                prev[-1] = pv
            for m in (0.0,) + sizes:
                f = lvl(prev, v * (1 + m))
                if f is None:
                    continue
                hit9[m][(klass, "n")] += 1
                hit9[m][(klass, "hit")] += int(bool(f))
    print("M9 ingest gate's level rule (sigma %.1f, window %d): planted power" % (SIG, DI.WINDOW))
    for m in (0.0,) + sizes:
        cells = []
        for klass in ("equity", "fx", "crypto"):
            n_, h_ = hit9[m][(klass, "n")], hit9[m][(klass, "hit")]
            cells.append(f"{klass} {h_}/{n_}" + (f" ({h_ / n_:.0%})" if n_ else ""))
        print(f"   m={m:+.2f}: " + ", ".join(cells))
    m9 = Counter()
    for sym in sorted(by_series):
        px = [v for _, v in sorted((d[:10], v) for d, v in (cache(sym, "1d") or []) if v > 0)]
        for i in range(DI.MIN_OBSERVATIONS, len(px)):
            f = lvl(px[:i], px[i])
            if f is None:
                continue
            m9["judged"] += 1
            m9["flag"] += int(f)
    print("M9 level rule over full cached history:", dict(m9))


if __name__ == "__main__":
    main()
