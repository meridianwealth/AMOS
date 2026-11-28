"""CL-361 / CL-362 / CL-559 (F12-ENSEMBLE-STATION): the REFINED set of
`research/R-F12-station-four-step.md` section 5, simulated as pre-registered in
its section 7 (committed 1883c458 BEFORE this script first ran).

J  = (a) per change, charged at the registry at each order's value, + the
     constant mix ln(1 + p r): the refined proposal, on one stream.
Jd = (a) with the DECOMPOSED per-side cost C(v) = F + k v (F, k from the
     registry at USD 1,000 and 12,500), + the constant mix: the build's form.
T  = today: (c) linear at the 5,000 all-in rate, + p ln(1 + r).

The harness (the units-held book, the held-weight path, the ruin floor) is the
first run's, imported unchanged from `scripts/mc_f12_station_four_step.py`;
section 7.2 declares its section-1 fixes before this run. Read-only: the cache
is read, the record goes through `gate_report.write_record`. No clock, no
randomness.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.mc_f12_station_four_step as m4                     # noqa: E402
import scripts.mc_f102_averaged_trading as m102                  # noqa: E402
import scripts.run_specifications as rs                          # noqa: E402
from adaptive_apex.research import station_doors as sd           # noqa: E402

R24 = {
    "red": [
        "--plant-cm-form: the constant mix carries a spurious term non-zero at "
        "p in {0,1}. I1 RED.",
        "--plant-skip-small: J drops orders below 0.30. I2 RED.",
        "--plant-double-min: the decomposed cost charges F twice. R8 reads FAIL.",
    ],
    "green": ["the same cells, no flag: I1, I2, I4 OK, exit 0; R8 as the data says."],
    "same_path": "plants set one module-level flag each.",
    "seeds": {"fixed": "none: no randomness (section 7.4)", "fresh": "none"},
}

SIZES = m4.SIZES
CREATION = m4.CREATION
LO, HI = 1_000.0, 12_500.0          # section 7.1: the two sizes F and k come from
CENT = 0.01                          # R8, a priori: a cent an order
PLANT_DOUBLE_MIN = False


class Decomposed:
    """C(v) = F + k v per side, from the registry at LO and HI (section 7.1)."""

    def __init__(self, ch: "m4.Charge"):
        self.ch = ch
        self.fk = {}
        for buy in (True, False):
            lo, hi = ch.usd(LO, buy), ch.usd(HI, buy)
            k = (hi - lo) / (HI - LO)
            self.fk[buy] = (lo - k * LO, k)

    def usd(self, v: float, buy: bool) -> float:
        F, k = self.fk[buy]
        return F * (2 if PLANT_DOUBLE_MIN else 1) + k * v

    def bps(self, v, side):                       # not used by kind "a"
        return self.ch.bps(v, side)


def ann(xs, per):
    return m4.ann(xs, per)


def score(j, blr, per):
    d = [x - y for x, y in zip(j, blr)]
    sm, te = ann(d, per)
    jm, _ = ann(j, per)
    bm, bs = ann(blr, per)
    ok = abs(sm) <= max(0.10 * abs(bm), 0.0025) and te <= 0.25 * bs
    flip = "lenient" if jm > 0 >= bm else ("strict" if jm <= 0 < bm else None)
    return ok, flip, sm * 1e4, jm


def run(run_on: str, cache_dir: str) -> dict:
    cells, skipped, reg = m102._cells(run_on, cache_dir)
    rec = {"cells": len(cells), "skipped": skipped}
    bad = {"I1": 0, "I2": 0}
    m1 = {k: {"pass": 0, "lenient": 0, "strict": 0, "short_bp": []} for k in ("J", "Jd", "T")}
    m7 = {f"{int(N)}|{k}": {"pass": 0, "of": 0, "abs_short_bp": []}
          for N in SIZES for k in ("J", "Jd")}
    m8 = {}
    m6 = {"today": {"biased": 0, "bias": []}, "cm": {"biased": 0, "bias": []}, "cm_closer": 0}
    m10 = []
    ruin = {int(N): 0 for N in SIZES}
    n_ib = 0
    for cell in cells:
        label, rule, series, labels, cost, grid, candidate = cell
        r = reg[label]
        per = 365 if r.get("venue_id") == "kraken" else 252
        b, _ = m102._build(cell)
        closes = [p for _, p in series[rs.WARMUP:]]
        pbar = list(b.station.positions)
        n = len(closes)
        rets = [closes[i] / closes[i - 1] - 1 for i in range(1, n)]
        w = m4.held(pbar, n)

        # ---- M6, unchanged from section 0.3, all cells
        truth, _ = m4.book(pbar, closes, 1.0, None)
        t_m, _ = ann(truth, per)
        bias = {}
        for form in ("today", "cm"):
            s = [(math.log(1 + w[k] * rets[k]) if form == "cm"
                  else w[k] * math.log(1 + rets[k])) for k in range(len(rets))]
            bias[form] = ann([x - y for x, y in zip(s, truth)], per)[0]
            m6[form]["bias"].append(bias[form] * 1e4)
            if abs(bias[form]) > 0.05 * abs(t_m):
                m6[form]["biased"] += 1
        if abs(bias["cm"]) < abs(bias["today"]):
            m6["cm_closer"] += 1

        if r.get("venue_id") != "ibkr":
            continue
        n_ib += 1
        ch = m4.Charge(label, run_on)
        dc = Decomposed(ch)

        # ---- I1: J == T on the cited 0/1 path, 5,000
        cand = [float(bool(x)) for x in b.positions[sd.member_key(candidate)]]
        wc = m4.held(cand, n)
        jj, _ = m4.judge(wc, rets, "cm", "a", ch, CREATION)
        tt, _ = m4.judge(wc, rets, "today", "c", ch, CREATION)
        if max((abs(x - y) for x, y in zip(jj, tt)), default=0.0) > 1e-12:
            bad["I1"] += 1

        books = {}
        for N in SIZES:
            m4.RUINED.clear()
            books[N] = m4.book(pbar, closes, N, ch) + (bool(m4.RUINED),)
            if books[N][2]:
                ruin[int(N)] += 1
        m4.RUINED.clear()

        # ---- M1-J at 5,000 (+ I2)
        blr, bord, ruined5 = books[CREATION]
        streams = {"J": m4.judge(w, rets, "cm", "a", ch, CREATION),
                   "Jd": m4.judge(w, rets, "cm", "a", dc, CREATION),
                   "T": m4.judge(w, rets, "today", "c", ch, CREATION)}
        if streams["J"][1] != bord and not ruined5:
            bad["I2"] += 1
        jm_ = {}
        for k, (j, _) in streams.items():
            ok, flip, sbp, jm = score(j, blr, per)
            jm_[k] = jm
            c = m1[k]
            c["pass"] += ok
            c["short_bp"].append(sbp)
            if flip:
                c[flip] += 1
        m10.append((jm_["J"] - jm_["T"]) * 1e4)

        # ---- M7: judged at the size it is told, against the book at that size
        for N in SIZES:
            blrN, _, ruinedN = books[N]
            if ruinedN:
                continue
            for k, chg in (("J", ch), ("Jd", dc)):
                j, _ = m4.judge(w, rets, "cm", "a", chg, N)
                ok, _, sbp, _ = score(j, blrN, per)
                c = m7[f"{int(N)}|{k}"]
                c["of"] += 1
                c["pass"] += ok
                c["abs_short_bp"].append(abs(sbp))

        # ---- M8: every order Jd places, at every size, against the registry
        g8 = m8.setdefault(label, {"orders": 0, "max_gap_usd": 0.0, "at_usd": None})
        for N in SIZES:
            for k in range(len(rets)):
                nxt = w[k + 1] if k + 1 < len(w) else w[k]
                d = nxt - w[k]
                if abs(d) <= 1e-15:
                    continue
                v = abs(d) * N
                gap = abs(dc.usd(v, d > 0) - ch.usd(v, d > 0))
                g8["orders"] += 1
                if gap > g8["max_gap_usd"]:
                    g8["max_gap_usd"], g8["at_usd"] = gap, round(v, 2)

    med = lambda xs: round(statistics.median(xs), 3) if xs else None    # noqa: E731

    def iqr(xs):
        if len(xs) < 4:
            return None
        q = statistics.quantiles(xs, n=4)
        return [round(q[0], 3), round(q[2], 3)]

    rec["ibkr_cells"] = n_ib
    rec["M1_J"] = {k: {"pass": v["pass"], "of": n_ib, "lenient": v["lenient"],
                       "strict": v["strict"], "median_shortfall_bp": med(v["short_bp"])}
                   for k, v in m1.items()}
    rec["M7"] = {k: {"pass": v["pass"], "of": v["of"],
                     "share": round(v["pass"] / v["of"], 3) if v["of"] else None,
                     "median_abs_shortfall_bp": med(v["abs_short_bp"])} for k, v in m7.items()}
    rec["M8"] = {k: {"orders": v["orders"], "max_gap_usd": round(v["max_gap_usd"], 6),
                     "at_order_usd": v["at_usd"]} for k, v in sorted(m8.items())}
    rec["M6"] = {"cells": len(cells),
                 "today": {"biased": m6["today"]["biased"], "median_bias_bp": med(m6["today"]["bias"])},
                 "cm": {"biased": m6["cm"]["biased"], "median_bias_bp": med(m6["cm"]["bias"])},
                 "cm_closer": m6["cm_closer"]}
    rec["M9_ruined_by_size"] = ruin
    rec["M10_J_minus_T_bp"] = {"median": med(m10), "iqr": iqr(m10), "n": len(m10)}
    rec["invariants"] = bad
    # ---- the pre-registered rules (section 7.3), applied
    J, T = rec["M1_J"]["J"], rec["M1_J"]["T"]
    rj = ("J" if J["pass"] >= T["pass"] + 5 and J["lenient"] <= T["lenient"]
          else "refined set does not clear today's")
    r7 = {int(N): (rec["M7"][f"{int(N)}|J"]["share"] or 0) >= 0.95
          and (rec["M7"][f"{int(N)}|J"]["median_abs_shortfall_bp"] or 0) <= 1.0 for N in SIZES}
    r8 = all(v["max_gap_usd"] <= CENT for v in rec["M8"].values())
    m6r = rec["M6"]
    r362 = ("a" if (m6r["cm_closer"] * 2 > len(cells)
                    and m6r["cm"]["biased"] < m6r["today"]["biased"]) else "not a")
    rec["decisions"] = {"RJ": rj, "R7_exact_at_told_size": r7,
                        "R8_decomposition_sound": r8, "R362": r362}
    rec["failed"] = [k for k, v in bad.items() if v]
    return rec


# ============================================================ section 9: (a+)
PLANT_PEEK = False


def judge_plus(w, rets, ch, N, frozen=False):
    """J+ (section 9): each change after bar k is an order of |d| x E_{k-1}, the judge's OWN equity at the
    start of bar k, charged registry(v) / E_{k-1}. `frozen` holds E at N (I6's twin). Returns the net
    stream, the order count, the per-bar charges, the change per bar, and how many bars ran before any
    ruin bar."""
    out, charges, ds, E, orders = [], [], [], N, 0
    for k in range(len(rets)):
        r = rets[k]
        g = math.log(1 + w[k] * r)
        if m4.PLANTS["cm_form"]:
            g += w[k] * (1 - w[k]) * r * r + r * r * 1e-3
        nxt = w[k + 1] if k + 1 < len(w) else w[k]
        d = nxt - w[k]
        c = 0.0
        if abs(d) > 1e-15 and not (m4.PLANTS["skip_small"] and abs(d) < 0.30):
            orders += 1
            base = N if frozen else E
            if PLANT_PEEK and not frozen:
                base = E * math.exp(g)             # the equity AFTER the bar: a peek
            c = ch.usd(abs(d) * base, d > 0) / base
        net = g - c
        nE = E * math.exp(net)
        if nE <= m4.RUIN * N and not frozen:
            ran = len(out)
            out.append(math.log(m4.RUIN * N / E))
            out.extend([0.0] * (len(rets) - len(out)))
            return out, orders, charges, ds, ran
        out.append(net)
        charges.append(c)
        ds.append(d)
        E = nE
    return out, orders, charges, ds, len(charges)


def run_aplus(run_on: str, cache_dir: str) -> dict:
    cells, skipped, reg = m102._cells(run_on, cache_dir)
    bad = {"I1": 0, "I2": 0, "I6": 0, "I7": 0}
    m1 = {k: {"pass": 0, "lenient": 0, "strict": 0} for k in ("J+", "J", "T")}
    m7 = {f"{int(N)}|{k}": {"pass": 0, "of": 0, "abs_short_bp": []} for N in SIZES for k in ("J+", "J")}
    n_ib = 0
    for cell in cells:
        label, rule, series, labels, cost, grid, candidate = cell
        if reg[label].get("venue_id") != "ibkr":
            continue
        n_ib += 1
        per = 252
        b, _ = m102._build(cell)
        closes = [p for _, p in series[rs.WARMUP:]]
        pbar = list(b.station.positions)
        n = len(closes)
        rets = [closes[i] / closes[i - 1] - 1 for i in range(1, n)]
        w = m4.held(pbar, n)
        ch = m4.Charge(label, run_on)
        # I1 (section 7's): J == T on the 0/1 path
        cand = [float(bool(x)) for x in b.positions[sd.member_key(candidate)]]
        wc = m4.held(cand, n)
        jj, _ = m4.judge(wc, rets, "cm", "a", ch, CREATION)
        tt, _ = m4.judge(wc, rets, "today", "c", ch, CREATION)
        if max((abs(x - y) for x, y in zip(jj, tt)), default=0.0) > 1e-12:
            bad["I1"] += 1
        books = {}
        for N in SIZES:
            m4.RUINED.clear()
            books[N] = m4.book(pbar, closes, N, ch) + (bool(m4.RUINED),)
        m4.RUINED.clear()
        for N in SIZES:
            blr, bord, ruined = books[N]
            jp, _, charges, ds, ran = judge_plus(w, rets, ch, N)
            j, j_orders = m4.judge(w, rets, "cm", "a", ch, N)
            # I6: frozen J+ equals J
            jf = judge_plus(w, rets, ch, N, frozen=True)[0]
            if max((abs(x - y) for x, y in zip(jf, j)), default=0.0) > 1e-12:
                bad["I6"] += 1
            # I7: every charge recomputed from J+'s own emitted stream, bars before any ruin bar
            E = N
            for k in range(ran):
                d = ds[k]
                exp_c = (ch.usd(abs(d) * E, d > 0) / E
                         if abs(d) > 1e-15 and not (m4.PLANTS["skip_small"] and abs(d) < 0.30) else 0.0)
                if abs(exp_c - charges[k]) > 1e-12:
                    bad["I7"] += 1
                    break
                E *= math.exp(jp[k])
            if N == CREATION:
                if j_orders != bord and not ruined:
                    bad["I2"] += 1
                t, _ = m4.judge(w, rets, "today", "c", ch, CREATION)
                for k_, s_ in (("J+", jp), ("J", j), ("T", t)):
                    ok, flip, _, _ = score(s_, blr, per)
                    m1[k_]["pass"] += ok
                    if flip:
                        m1[k_][flip] += 1
            if ruined:
                continue
            for k_, s_ in (("J+", jp), ("J", j)):
                ok, _, sbp, _ = score(s_, blr, per)
                c = m7[f"{int(N)}|{k_}"]
                c["of"] += 1
                c["pass"] += ok
                c["abs_short_bp"].append(abs(sbp))
    med = lambda xs: round(statistics.median(xs), 3) if xs else None     # noqa: E731
    rec = {"cells": len(cells), "ibkr_cells": n_ib, "skipped": skipped,
           "M1+": {k: dict(v, of=n_ib) for k, v in m1.items()},
           "M7+": {k: {"pass": v["pass"], "of": v["of"],
                       "share": round(v["pass"] / v["of"], 3) if v["of"] else None,
                       "median_abs_shortfall_bp": med(v["abs_short_bp"])} for k, v in m7.items()},
           "invariants": bad}
    a5, j5 = rec["M7+"]["5000|J+"], rec["M7+"]["5000|J"]
    r9 = (a5["pass"] >= j5["pass"] + 5
          and (a5["median_abs_shortfall_bp"] or 0) < (j5["median_abs_shortfall_bp"] or 0)
          and rec["M1+"]["J+"]["lenient"] <= rec["M1+"]["J"]["lenient"])
    P, T = rec["M1+"]["J+"], rec["M1+"]["T"]
    rec["decisions"] = {
        "R9": "a+" if r9 else "a",
        "RJ+": P["pass"] >= T["pass"] + 5 and P["lenient"] <= T["lenient"],
        "R7+_exact_at_running_size": {
            int(N): (rec["M7+"][f"{int(N)}|J+"]["share"] or 0) >= 0.95
            and (rec["M7+"][f"{int(N)}|J+"]["median_abs_shortfall_bp"] or 0) <= 1.0 for N in SIZES}}
    rec["failed"] = [k for k, v in bad.items() if v]
    return rec


def main() -> int:
    global PLANT_DOUBLE_MIN, PLANT_PEEK
    a_ = argparse.ArgumentParser()
    a_.add_argument("--run-on", required=True)
    a_.add_argument("--cache-dir", default=os.path.join(REPO, "data", "cache"))
    a_.add_argument("--twice", action="store_true")
    a_.add_argument("--plant-cm-form", action="store_true")
    a_.add_argument("--plant-skip-small", action="store_true")
    a_.add_argument("--plant-double-min", action="store_true")
    a_.add_argument("--aplus", action="store_true")
    a_.add_argument("--plant-peek", action="store_true")
    a = a_.parse_args()
    planted = []
    if a.plant_cm_form:
        m4.PLANTS["cm_form"] = True
        planted.append("cm_form")
    if a.plant_skip_small:
        m4.PLANTS["skip_small"] = True
        planted.append("skip_small")
    if a.plant_double_min:
        PLANT_DOUBLE_MIN = True
        planted.append("double_min")
    if a.plant_peek:
        PLANT_PEEK = True
        planted.append("peek")
    runner = run_aplus if a.aplus else run
    rec = runner(a.run_on, a.cache_dir)
    if a.twice:
        again = runner(a.run_on, a.cache_dir)
        rec["twice_identical"] = json.dumps(again, sort_keys=True) == json.dumps(rec, sort_keys=True)
        if not rec["twice_identical"]:
            rec["failed"].append("I4")
    ok = not rec["failed"]
    payload = {"run_on": a.run_on, "planted": planted, "R24": R24, "record": rec,
               "pre_registration": ("research/R-F12-station-four-step.md section 9 (48444b77, corrected c36fb1a4)"
                                    if a.aplus else "research/R-F12-station-four-step.md section 7 (1883c458)"),
               "verdict": "GREEN" if ok else "RED"}
    print(json.dumps(rec, indent=1, default=str))
    if a.aplus:
        print(f"\n{'GREEN' if ok else 'RED'}: {', '.join(rec['failed']) or 'I1, I2, I6, I7 OK'}"
              + (f"  [planted: {', '.join(planted)}]" if planted else ""))
    else:
        print(f"\n{'GREEN' if ok else 'RED'}: {', '.join(rec['failed']) or 'I1, I2 OK'}"
              f"; R8 {'sound' if rec['decisions']['R8_decomposition_sound'] else 'FAIL'}"
              + (f"  [planted: {', '.join(planted)}]" if planted else ""))
    from adaptive_apex.governance import gate_report
    stem = "aplus" if a.aplus else "refined"
    name = f"artifacts/mc_f12_station_{stem}_{a.run_on}.json"
    if planted:
        name = name.replace(".json", ".planted-" + "-".join(planted) + ".json")
    gate_report.write_record(json.dumps(payload, indent=1, sort_keys=True, default=str), name)
    print(f"record {name}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
