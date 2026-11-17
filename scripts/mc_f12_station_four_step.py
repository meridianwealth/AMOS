"""CL-361 / CL-362 (F12-ENSEMBLE-STATION): the pre-registered simulation of
`research/R-F12-station-four-step.md` section 0 (committed 4c3cd391 before this
script first ran).

CL-361: the station's cost charge — (c) linear at the creation notional's
all-in rate, (a) per change of p at the order's own registry cost, (b) (a) plus
a no-trade band of width h — each against the units-held forward book
(R-F102-1) charged every order at its own size from the registry (R-F102-2),
on the IBKR cells at the estate's sizes.

CL-362: the station's return form — today's p ln(1+r) and the constant mix
ln(1 + p r) — against the units-held book's gross path, on every cell.

Read-only: the cache is read, nothing in the live tree is written; the record
goes through `gate_report.write_record`. No clock, no randomness.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import statistics
import sys
from typing import Dict, List

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.mc_fit_arms as mfa                                # noqa: E402
import scripts.mc_f102_averaged_trading as m102                  # noqa: E402
import scripts.run_specifications as rs                          # noqa: E402
from adaptive_apex.execution import cost_registry as cr          # noqa: E402
from adaptive_apex.research import station_doors as sd           # noqa: E402

R24 = {
    "red": [
        "--plant-cm-form: the constant mix carries a spurious term that is "
        "non-zero at p in {0,1}. I1 RED: the two forms leave each other on a "
        "0/1 path.",
        "--plant-skip-small: (a)'s judge drops orders below 0.30 (0.05 was vacuous: p-bar steps are coarser, section 1). I2 RED: "
        "its order count leaves the book's.",
        "--plant-band-lag: the band updates one bar late. I3 RED: h = 0 is "
        "not p-bar bar for bar.",
    ],
    "green": ["the same cells, no flag: I1-I4 OK, exit 0."],
    "same_path": "plants rebind one module-level function each and restore it.",
    "seeds": {"fixed": "none: the simulation has no randomness (section 0.4)",
              "fresh": "none"},
}

SIZES = (1_000.0, 2_500.0, 5_000.0, 12_500.0)          # section 0.1, each cited
CREATION = 5_000.0                                     # cell_cost.CREATION_NOTIONAL_USD
BANDS = (0.05, 0.10, 0.20)                             # section 0.2; 0.10 primary
PRIMARY_H = 0.10
PLANTS = {"skip_small": False, "band_lag": False, "cm_form": False}
RUIN = 1e-3            # a book at 0.1% of its start is ruined (section 1)
RUINED: List[float] = []


# ------------------------------------------------------------ the registry
class Charge:
    """Per-side registry cost of an order of value v USD, as a USD amount."""

    def __init__(self, label: str, run_on: str):
        self.inst, self.venue = mfa.VENUE_FOR[label]
        self.reg = cr.build_default_registry()
        self.on = _dt.date.fromisoformat(run_on)
        self.cache: Dict = {}

    def bps(self, v: float, side: str) -> float:
        key = (round(v, 2), side)
        if key not in self.cache:
            e = self.reg.resolve(instrument_id=self.inst, venue_id=self.venue,
                                 account_class=mfa.ACCOUNT_CLASS, side=side,
                                 size_usd=max(v, 0.01), as_of_timestamp=self.on,
                                 share_price_usd=mfa.LOOKUP_SHARE_PRICE_USD)
            self.cache[key] = e.total_bps
        return self.cache[key]

    def usd(self, v: float, buy: bool) -> float:
        return self.bps(v, "BUY" if buy else "SELL_TO_CLOSE") * 1e-4 * v


# ------------------------------------------------------------ the paths
def band(pbar: List[float], h: float) -> List[float]:
    out, cur = [], 0.0
    for p in pbar:
        if p in (0.0, 1.0) or abs(p - cur) >= h:
            nxt = p
        else:
            nxt = cur
        if PLANTS["band_lag"]:
            nxt, cur = cur, nxt
            out.append(nxt)
            continue
        cur = nxt
        out.append(cur)
    return out


def book(targets: List[float], closes: List[float], N: float, charge) -> tuple:
    """Units held between changes; target decided at close i traded at close
    i + 1; each order charged at its own value (None = free). Returns the
    per-bar log returns (bars 1..n-1) and the order count."""
    E, H = N, 0.0
    booked, pending = 0.0, None
    lr, orders = [], 0
    for i in range(1, len(closes)):
        E0 = E
        if H:
            cash = E - H
            H *= closes[i] / closes[i - 1]
            E = cash + H
        if pending is not None:
            g = pending * E - H
            if abs(g) > 1e-9 * N:
                H = 0.0 if pending == 0.0 else H + g
                if charge is not None:
                    E -= charge.usd(abs(g), g > 0)
                    if pending == 1.0:
                        H = E
                orders += 1
            booked, pending = pending, None
        if i < len(targets) and targets[i] != booked:
            pending = targets[i]
        if E <= RUIN * N:
            # RUIN (not foreseen in section 0, stated in section 1): the
            # minimums have eaten the book. The bar books the loss to the
            # floor and the book stops; later bars earn nothing.
            lr.append(math.log(RUIN * N / E0))
            lr.extend([0.0] * (len(closes) - 1 - len(lr)))
            RUINED.append(N)
            return lr, orders
        lr.append(math.log(E / E0))
    return lr, orders


def held(targets: List[float], n: int) -> List[float]:
    """The weight the judge holds over bar k (k = 1..n-1), matching `book`'s
    timing: the target decided at close k-2, first traded at close k-1."""
    w, booked = [], 0.0
    pend = None
    for k in range(1, n + 1):            # one past the end: the change
        w.append(booked)                 # held over bar k (closes k-1 -> k)
        if pend is not None:             # traded at close k
            booked, pend = pend, None
        if k < len(targets) and targets[k] != booked:
            pend = targets[k]
    return w


def judge(w: List[float], rets: List[float], form: str, kind: str,
          charge, N: float) -> tuple:
    """The station's net stream on held weights `w` (bars 1..n-1). The change
    after bar k is charged in bar k, as the book charges it at close k."""
    out, orders = [], 0
    for k in range(len(rets)):           # w carries one entry past the end
        r = rets[k]
        if form == "cm":
            g = math.log(1 + w[k] * r)
            if PLANTS["cm_form"]:
                g += w[k] * (1 - w[k]) * r * r + r * r * 1e-3
        else:
            g = w[k] * math.log(1 + r)
        nxt = w[k + 1] if k + 1 < len(w) else w[k]
        d = nxt - w[k]
        c = 0.0
        if abs(d) > 1e-15 and not (PLANTS["skip_small"] and kind == "a" and abs(d) < 0.30):
            orders += 1
            if kind == "c":
                c = abs(d) * charge.bps(CREATION, "BUY" if d > 0 else "SELL_TO_CLOSE") * 1e-4
            else:
                c = charge.usd(abs(d) * N, d > 0) / N
        out.append(g - c)
    return out, orders


def ann(xs, per):
    if len(xs) < 3:
        return 0.0, 0.0
    return (sum(xs) / len(xs)) * per, statistics.pstdev(xs) * math.sqrt(per)


# ------------------------------------------------------------ the run
def run(run_on: str, cache_dir: str) -> dict:
    cells, skipped, reg = m102._cells(run_on, cache_dir)
    rec = {"cells": len(cells), "skipped": skipped, "failed": []}
    bad = {"I1": 0, "I2": 0, "I3": 0}
    m1 = {}            # (size, option, form) -> counts
    m2 = {}
    m3 = {h: {"gain": [], "improved": 0, "to_positive": 0, "orders_saved": []} for h in BANDS}
    m5 = {"agree": 0, "n": 0}
    m6 = {"today": {"biased": 0, "bias": []}, "cm": {"biased": 0, "bias": []},
          "cm_closer": 0, "rows": []}
    diag = {}          # post-hoc: cost isolated on the book's gross path
    rows = []
    n_ib = 0
    ruin = {int(N): 0 for N in SIZES}
    for cell in cells:
        label, rule, series, labels, cost, grid, candidate = cell
        r = reg[label]
        per = 365 if r.get("venue_id") == "kraken" else 252
        b, spec = m102._build(cell)
        closes = [p for _, p in series[rs.WARMUP:]]
        pbar = list(b.station.positions)
        n = len(closes)
        rets = [closes[i] / closes[i - 1] - 1 for i in range(1, n)]
        w = held(pbar, n)

        # ---- CL-362 (M6): forms against the units-held GROSS path, all cells
        truth, _ = book(pbar, closes, 1.0, None)
        t_m, _ = ann(truth, per)
        bias = {}
        for form in ("today", "cm"):
            s = [(math.log(1 + w[k] * rets[k]) if form == "cm"
                  else w[k] * math.log(1 + rets[k])) for k in range(len(rets))]
            bm, _ = ann([x - y for x, y in zip(s, truth)], per)
            bias[form] = bm
            m6[form]["bias"].append(bm * 1e4)
            if abs(bm) > 0.05 * abs(t_m):
                m6[form]["biased"] += 1
        if abs(bias["cm"]) < abs(bias["today"]):
            m6["cm_closer"] += 1
        m6["rows"].append({"cell": f"{label}/{rule}", "truth_bp": round(t_m * 1e4, 2),
                           "today_bp": round(bias["today"] * 1e4, 2),
                           "cm_bp": round(bias["cm"] * 1e4, 2)})

        if r.get("venue_id") != "ibkr":
            continue
        n_ib += 1
        ch = Charge(label, run_on)

        # ---- I3: a band of zero is p-bar
        if band(pbar, 0.0) != pbar:
            bad["I3"] += 1
        # ---- I1: on the cited 0/1 path, (a) == (c) and the forms coincide
        cand = [float(bool(x)) for x in b.positions[sd.member_key(candidate)]]
        wc = held(cand, n)
        for form in ("today", "cm"):
            ja, _ = judge(wc, rets, form, "a", ch, CREATION)
            jc, _ = judge(wc, rets, form, "c", ch, CREATION)
            if max((abs(x - y) for x, y in zip(ja, jc)), default=0.0) > 1e-12:
                bad["I1"] += 1
        f1, _ = judge(wc, rets, "today", "a", ch, CREATION)
        f2, _ = judge(wc, rets, "cm", "a", ch, CREATION)
        if max((abs(x - y) for x, y in zip(f1, f2)), default=0.0) > 1e-12:
            bad["I1"] += 1

        # ---- M1 / M2 at each size (judge always at the creation notional)
        books = {N: book(pbar, closes, N, ch) for N in SIZES}
        for N in SIZES:
            blr, bord = books[N]
            bm, bs = ann(blr, per)
            for form in ("cm", "today"):
                for kind in ("c", "a"):
                    j, jord = judge(w, rets, form, kind, ch, CREATION)
                    if (kind == "a" and form == "cm" and N == CREATION
                            and jord != bord and N not in RUINED):
                        bad["I2"] += 1   # a ruined book stops trading (section 1)
                    d = [x - y for x, y in zip(j, blr)]
                    sm, te = ann(d, per)
                    jm, _ = ann(j, per)
                    key = f"{int(N)}|{kind}|{form}"
                    c1 = m1.setdefault(key, {"pass": 0, "short_bp": []})
                    c1["short_bp"].append(sm * 1e4)
                    if abs(sm) <= max(0.10 * abs(bm), 0.0025) and te <= 0.25 * bs:
                        c1["pass"] += 1
                    c2 = m2.setdefault(key, {"lenient": 0, "strict": 0})
                    if jm > 0 >= bm:
                        c2["lenient"] += 1
                    elif jm <= 0 < bm:
                        c2["strict"] += 1
            # post-hoc diagnostic: the cost formula alone, on the book's gross
            g_lr, _ = book(pbar, closes, N, None)
            for kind in ("c", "a"):
                j0, _ = judge(w, [0.0] * len(rets), "cm", kind, ch, CREATION)
                d = [g + c - y for g, c, y in zip(g_lr, j0, blr)]
                sm, _ = ann(d, per)
                diag.setdefault(f"{int(N)}|{kind}", []).append(sm * 1e4)

        # ---- (b): bands, at the creation notional, judge and book both banded
        blr5, bord5 = books[CREATION]
        bm5, _ = ann(blr5, per)
        mid = len(blr5) // 2
        for h in BANDS:
            pt = band(pbar, h)
            wt = held(pt, n)
            tlr, tord = book(pt, closes, CREATION, ch)
            tm, ts = ann(tlr, per)
            gain = tm - bm5
            m3[h]["gain"].append(gain * 1e4)
            m3[h]["orders_saved"].append(bord5 - tord)
            if gain > 0:
                m3[h]["improved"] += 1
            if bm5 <= 0 < tm:
                m3[h]["to_positive"] += 1
            jb, _ = judge(wt, rets, "cm", "a", ch, CREATION)
            d = [x - y for x, y in zip(jb, tlr)]
            sm, te = ann(d, per)
            key = f"5000|b{h}|cm"
            c1 = m1.setdefault(key, {"pass": 0, "short_bp": []})
            c1["short_bp"].append(sm * 1e4)
            if abs(sm) <= max(0.10 * abs(tm), 0.0025) and te <= 0.25 * ts:
                c1["pass"] += 1
            jm, _ = ann(jb, per)
            c2 = m2.setdefault(key, {"lenient": 0, "strict": 0})
            if jm > 0 >= tm:
                c2["lenient"] += 1
            elif jm <= 0 < tm:
                c2["strict"] += 1
            if h == PRIMARY_H:
                g1 = ann(tlr[:mid], per)[0] - ann(blr5[:mid], per)[0]
                g2 = ann(tlr[mid:], per)[0] - ann(blr5[mid:], per)[0]
                m5["n"] += 1
                if (g1 > 0) == (g2 > 0):
                    m5["agree"] += 1
        rows.append({"cell": f"{label}/{rule}", "book5000_bp": round(bm5 * 1e4, 2),
                     "orders5000": bord5})
        for N in SIZES:
            if N in RUINED:
                ruin[int(N)] += 1
        RUINED.clear()

    med = lambda xs: round(statistics.median(xs), 3) if xs else None   # noqa: E731
    rec["ibkr_cells"] = n_ib
    rec["ruined_unbanded_or_banded_by_size"] = ruin
    rec["M1"] = {k: {"pass": v["pass"], "median_shortfall_bp": med(v["short_bp"])}
                 for k, v in sorted(m1.items())}
    rec["M2"] = dict(sorted(m2.items()))
    rec["M3"] = {str(h): {"improved": v["improved"], "of": n_ib,
                          "median_gain_bp": med(v["gain"]),
                          "to_positive": v["to_positive"],
                          "median_orders_saved": med(v["orders_saved"])}
                 for h, v in m3.items()}
    rec["M4_majority_every_h"] = all(v["improved"] * 2 > n_ib for v in m3.values())
    rec["M5"] = {"agree": m5["agree"], "of": m5["n"],
                 "share": round(m5["agree"] / m5["n"], 3) if m5["n"] else None}
    rec["M6"] = {"cells": len(cells),
                 "today": {"biased": m6["today"]["biased"], "median_bias_bp": med(m6["today"]["bias"])},
                 "cm": {"biased": m6["cm"]["biased"], "median_bias_bp": med(m6["cm"]["bias"])},
                 "cm_closer": m6["cm_closer"], "rows": m6["rows"]}
    rec["diagnostic_cost_only"] = {k: med(v) for k, v in sorted(diag.items())}
    rec["rows"] = rows
    rec["invariants"] = bad
    rec["failed"] = [k for k, v in bad.items() if v]
    # ---- the pre-registered decision rules, applied
    p = lambda k: rec["M1"][k]["pass"]                                  # noqa: E731
    len_ = lambda k: rec["M2"][k]["lenient"]                            # noqa: E731
    a5, c5 = "5000|a|cm", "5000|c|cm"
    if p(a5) >= p(c5) + 5 and len_(a5) <= len_(c5):
        r361a = "a"
    elif p(a5) >= p(c5) + 5 or p(c5) >= p(a5) + 5:
        r361a = "a" if p(a5) > p(c5) else "c"
    else:
        r361a = ("tie -> " + ("a" if len_(a5) <= len_(c5) else "c"))
    m3p = rec["M3"][str(PRIMARY_H)]
    bkey = f"5000|b{PRIMARY_H}|cm"
    r361b = (rec["M4_majority_every_h"] and (m3p["median_gain_bp"] or 0) > 25
             and (rec["M5"]["share"] or 0) >= 2 / 3 and p(bkey) >= p(a5))
    m6r = rec["M6"]
    r362 = ("a" if (m6r["cm_closer"] * 2 > len(cells)
                    and m6r["cm"]["biased"] < m6r["today"]["biased"]) else "not a")
    rec["decisions"] = {"R361-a": r361a, "R361-b_band_recommended": r361b, "R362": r362}
    return rec


def main() -> int:
    a_ = argparse.ArgumentParser()
    a_.add_argument("--run-on", required=True)
    a_.add_argument("--cache-dir", default=os.path.join(REPO, "data", "cache"))
    a_.add_argument("--twice", action="store_true")
    a_.add_argument("--artifact", default=None)
    for k in PLANTS:
        a_.add_argument("--plant-" + k.replace("_", "-"), action="store_true")
    a = a_.parse_args()
    planted = [k for k in PLANTS if getattr(a, "plant_" + k)]
    for k in planted:
        PLANTS[k] = True
    rec = run(a.run_on, a.cache_dir)
    if a.twice:
        again = run(a.run_on, a.cache_dir)
        rec["twice_identical"] = json.dumps(again, sort_keys=True) == json.dumps(rec, sort_keys=True)
        if not rec["twice_identical"]:
            rec["failed"].append("I4")
    ok = not rec["failed"]
    payload = {"run_on": a.run_on, "planted": planted, "R24": R24, "record": rec,
               "verdict": "GREEN" if ok else "RED"}
    show = {k: v for k, v in rec.items() if k not in ("rows",)}
    show["M6"] = {k: v for k, v in rec["M6"].items() if k != "rows"}
    print(json.dumps(show, indent=1, default=str))
    print(f"\n{'GREEN' if ok else 'RED'}: {', '.join(rec['failed']) or 'I1-I4 OK'}"
          + (f"  [planted: {', '.join(planted)}]" if planted else ""))
    from adaptive_apex.governance import gate_report
    name = a.artifact or f"artifacts/mc_f12_station_four_step_{a.run_on}.json"
    if planted:
        name = name.replace(".json", ".planted-" + "-".join(planted) + ".json")
    gate_report.write_record(json.dumps(payload, indent=1, sort_keys=True, default=str), name)
    print(f"record {name}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
