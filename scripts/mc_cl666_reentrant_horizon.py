"""CL-666 / F162: a TIME LIMIT on a CL-520 T1 re-entrant — the pre-registered run.

    py -3.14 scripts/mc_cl666_reentrant_horizon.py [--seeds 666 520 20261113] [--out PATH]

Hussain, note under ledger addendum 1148, item (4): *"a time limit for a
re-entrant that never reaches T2 is owed its own pre-registered run before it
is built"*. research/R-CL520-t1-reentry.md section 4 (c) named 504 forward
bars as "a natural candidate", grade E. This is that run. It IMPORTS the
parent world (`scripts/mc_cl520_t1_reentry.py`: the failed-row model, the
re-check bar, the ABSENT confidence sequence, the forward edge proxy) and
changes none of it; only the forward window is lengthened so a horizon can be
read against what would have happened after it.

THE CLOCK'S STOPPING EVENT (the premise this run is FOR; see
research/R-CL666-reentrant-time-limit.md section 4). The parent's "T2-eligible"
proxy is a forward EDGE test (t >= STOP_Z at n >= 252, monthly). The shipped
T1->T2 gate (`promotion_judge.py`, "No returns anywhere (T-R11)") asks no edge
question; the forward edge question is ARCH-06 section 43 G6-2 at the live-slot
allocator (`scheduler.eligibility_from_evidence`). This run therefore measures a
horizon whose clock stops on FORWARD EDGE EVIDENCE (the parent's proxy, renamed
EDGE-CONFIRMED and unchanged), which is the only reading under which the parent's
504-bar rationale applies. Whether the ruling's word "T2" means this is put to
Hussain; this run is the break-test of the recommendation, not the ruling.

R24 — PRE-REGISTERED 2026-11-13, before the first run (session A3, wt-A3).
World: the parent's, verbatim: N_FAIL = 10,000 failed-first rows per
replication; base rate b in {10%, 1%, 0.1%} real; w in {0.1, 0.3, 0.6};
REPS = 30 per (b, w) per seed; null net drag 0.25 annual Sharpe, sensitivity at 0.
Forward window H_SIM = 1,260 daily bars (five years; a priori, long enough that
the horizons below are read against at least 504 bars of after-the-fact path).
Candidate horizons H_LIM in {252, 378, 504, 756, 1008} forward bars counted
from T1 ENTRY (never from the failure date). A re-entrant leaves at H_LIM if by
then it has neither been retired (ABSENT) nor EDGE-CONFIRMED.

CRITERIA (each with its noise; ties go to the LONGER horizon)
K1 REAL KEPT: among real re-entrants EDGE-CONFIRMED within H_SIM, the share
   confirmed by H_LIM; Wilson 95% lower bound >= 0.80 at every (b, w) (a
   priori, grade E: a limit may cost at most a fifth of the edge confirmations
   that would ever come).
K2 CAPACITY: unconfirmed re-entrant occupancy (neither retired nor confirmed)
   at 12 and 24 months, per re-checked row, scaled to the PROJECTED population
   at the figure's arrival: P = 20 rows/day (measured: 18, 22, 19 bound-priced
   failures on 2026-11-11, -12, -13, `bg_failures.jsonl` `record.t_start`) x D
   days, D in {30, 90, 180}; reported, and held at D = 90 against the parent's
   C3 bar, 10% of the 49-row T1 book = 4.9 slots, at 24 months.
K3 NULL CLEAN-UP: share of re-entered nulls still unconfirmed in T1 at 24
   months, with and without the limit; reported.
K4 SAFETY, each held by a plant that must go RED:
   PL-C the limit applied to a PASSED holder (scope leak): caught by "no row
        that is not a re-entrant leaves by the horizon";
   PL-D the clock started at the FAILURE date, 60 bars before T1 entry: caught
        by "no re-entrant leaves by the horizon with fewer than H_LIM forward
        bars";
   TWIN the design as specified: both invariants hold.
RECOMMEND the SHORTEST H_LIM meeting K1 on every seed and K2 at D = 90; if none
meets both, recommend NO limit and say the population, not the horizon, must be
bounded.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location(
    "mc_cl520_t1_reentry", ROOT / "scripts" / "mc_cl520_t1_reentry.py")
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)

H_SIM = 1260
H_LIMS = (252, 378, 504, 756, 1008)
K1_FLOOR = 0.80
RATE_PER_DAY = 20
D_DAYS = (30, 90, 180)
D_HELD = 90
PRE_T1_LAG = 60
MONTHS = {12: 252, 24: 504}


def paths(rng, mu, h=H_SIM):
    """(retired_at, confirmed_at) per re-entrant, -1 for never; the parent's
    rules, the earlier event wins and the later one never happens."""
    k = len(mu)
    if k == 0:
        return np.zeros(0, int), np.zeros(0, int)
    r = rng.standard_normal((k, h)) + mu[:, None]
    s = np.cumsum(r, axis=1)
    n = np.arange(1, h + 1)
    bound = np.sqrt((n + P.RHO) * (np.log((n + P.RHO) / P.RHO) + 2 * math.log(1 / P.ALPHA)))
    retire = ((s + bound) / n < 0) & (n >= P.FLOOR)
    conf = (s / np.sqrt(n) >= P.STOP_Z) & (n >= 252) & ((n - 252) % 21 == 0)
    ret = np.where(retire.any(1), retire.argmax(1) + 1, -1)
    cf = np.where(conf.any(1), conf.argmax(1) + 1, -1)
    both = (ret > 0) & (cf > 0)
    cf = np.where(both & (ret < cf), -1, cf)
    ret = np.where(both & (cf > 0) & (cf < ret), -1, ret)
    return ret, cf


def unconfirmed(ret, cf, d, h_lim=None):
    gone = ((ret > 0) & (ret <= d)) | ((cf > 0) & (cf <= d))
    if h_lim is not None and d >= h_lim:
        return 0
    return int((~gone).sum())


def one_rep(rng, b, w, drag):
    n_real = int(round(P.N_FAIL * b))
    _, tn_r, true_r = P.failed_rows(rng, n_real, True, w)
    _, tn_n, _ = P.failed_rows(rng, P.N_FAIL - n_real, False, w)
    bar = max(P.T_SIDAK2, P.T_PASS * P.pdf.expected_bar_change(P.POOL_K, P.POOL_K + P.N_FAIL))
    in_r, in_n = tn_r > bar, tn_n > bar
    ret_r, cf_r = paths(rng, true_r[in_r] / math.sqrt(P.T))
    ret_n, cf_n = paths(rng, np.full(int(in_n.sum()), -drag))
    out = {"re_real": int(in_r.sum()), "re_null": int(in_n.sum()),
           "real_conf_ever": int((cf_r > 0).sum()),
           "null_conf_ever": int((cf_n > 0).sum()), "by_h": {}}
    for h in H_LIMS:
        out["by_h"][h] = {
            "real_conf_by_h": int(((cf_r > 0) & (cf_r <= h)).sum()),
            "null_conf_by_h": int(((cf_n > 0) & (cf_n <= h)).sum()),
            "occ": {mo: unconfirmed(ret_r, cf_r, d, h) + unconfirmed(ret_n, cf_n, d, h)
                    for mo, d in MONTHS.items()},
            "null_left_24m": unconfirmed(ret_n, cf_n, MONTHS[24], h),
        }
    out["occ_nolimit"] = {mo: unconfirmed(ret_r, cf_r, d) + unconfirmed(ret_n, cf_n, d)
                          for mo, d in MONTHS.items()}
    out["null_left_24m_nolimit"] = unconfirmed(ret_n, cf_n, MONTHS[24])
    return out, (ret_r, cf_r)


def apply_limit(book, h_lim, *, scope="reentrant", clock="t1_entry"):
    """The limit as a mechanism over a book of holders. Each holder carries
    `reentrant`, `failed_bar`, `t1_entry_bar`, `retired_at`, `confirmed_at`
    (forward bars from T1 entry, -1 never). Returns the holders it removes,
    each with the forward bars it had. `scope` and `clock` are the two things
    a wrong build could get wrong; the plants set them wrongly."""
    out = []
    for hd in book:
        if scope == "reentrant" and not hd["reentrant"]:
            continue
        start = hd["t1_entry_bar"] if clock == "t1_entry" else hd["failed_bar"]
        at = start + h_lim - hd["t1_entry_bar"]          # forward bars at removal
        done = [e for e in (hd["retired_at"], hd["confirmed_at"]) if 0 < e <= at]
        if not done:
            out.append({"id": hd["id"], "reentrant": hd["reentrant"], "forward_bars": at})
    return out


def plants(rng, drag):
    """TWIN, PL-C and PL-D on one (1%, 0.3) replication at H_LIM = 504, plus
    200 passed holders drawn from the same real-edge paths."""
    _, (ret, cf) = one_rep(rng, 0.01, 0.3, drag)
    h = 504
    book = [{"id": f"re{i}", "reentrant": True, "failed_bar": 0, "t1_entry_bar": PRE_T1_LAG,
             "retired_at": int(ret[i]), "confirmed_at": int(cf[i])} for i in range(len(ret))]
    book += [{"id": f"pa{i}", "reentrant": False, "failed_bar": 0, "t1_entry_bar": 0,
              "retired_at": -1, "confirmed_at": -1} for i in range(200)]

    def holds(removed):
        scope_ok = all(x["reentrant"] for x in removed)
        bars_ok = all(x["forward_bars"] >= h for x in removed)
        return bool(removed) and scope_ok and bars_ok
    return {"TWIN": holds(apply_limit(book, h)),
            "PL_C_red": not holds(apply_limit(book, h, scope="all")),
            "PL_D_red": not holds(apply_limit(book, h, clock="failure"))}


def run(seed, drag=P.C_DRAG):
    rng = np.random.default_rng([seed, 666])
    cells = {}
    k1_by_h = {h: True for h in H_LIMS}
    occ_held = {h: 0.0 for h in H_LIMS}
    for b in P.BASES:
        for w in P.W_WORLDS:
            agg = {"re_real": 0, "re_null": 0, "real_conf_ever": 0, "null_conf_ever": 0,
                   "by_h": {h: {"real_conf_by_h": 0, "null_conf_by_h": 0,
                                "occ": {12: 0, 24: 0}, "null_left_24m": 0} for h in H_LIMS},
                   "occ_nolimit": {12: 0, 24: 0}, "null_left_24m_nolimit": 0}
            for _ in range(P.REPS):
                r, _ = one_rep(rng, b, w, drag)
                for k in ("re_real", "re_null", "real_conf_ever", "null_conf_ever",
                          "null_left_24m_nolimit"):
                    agg[k] += r[k]
                for mo in MONTHS:
                    agg["occ_nolimit"][mo] += r["occ_nolimit"][mo]
                for h in H_LIMS:
                    a, x = agg["by_h"][h], r["by_h"][h]
                    a["real_conf_by_h"] += x["real_conf_by_h"]
                    a["null_conf_by_h"] += x["null_conf_by_h"]
                    a["null_left_24m"] += x["null_left_24m"]
                    for mo in MONTHS:
                        a["occ"][mo] += x["occ"][mo]
            per_row = lambda v: v / (P.REPS * P.N_FAIL)
            cell = {"readmitted_per_rep": (agg["re_real"] + agg["re_null"]) / P.REPS,
                    "real_conf_ever_share": round(agg["real_conf_ever"] / max(1, agg["re_real"]), 4),
                    "occ_per_row_nolimit": {mo: per_row(v) for mo, v in agg["occ_nolimit"].items()},
                    "null_left_24m_nolimit": round(agg["null_left_24m_nolimit"] / max(1, agg["re_null"]), 4),
                    "by_h": {}}
            for h in H_LIMS:
                a = agg["by_h"][h]
                lo, hi = P.wilson(a["real_conf_by_h"], agg["real_conf_ever"])
                kept = a["real_conf_by_h"] / agg["real_conf_ever"] if agg["real_conf_ever"] else None
                k1 = agg["real_conf_ever"] > 0 and lo >= K1_FLOOR
                k1_by_h[h] &= bool(k1)
                occ = {mo: per_row(v) for mo, v in a["occ"].items()}
                occ_held[h] = max(occ_held[h], occ[24] * RATE_PER_DAY * D_HELD)
                cell["by_h"][str(h)] = {
                    "real_kept": [None if kept is None else round(kept, 4), round(lo, 4), round(hi, 4)],
                    "K1": bool(k1),
                    "null_conf_by_h_share": round(a["null_conf_by_h"] / max(1, agg["re_null"]), 4),
                    "null_left_24m": round(a["null_left_24m"] / max(1, agg["re_null"]), 4),
                    "slots": {f"D{d}": {f"m{mo}": round(occ[mo] * RATE_PER_DAY * d, 2) for mo in MONTHS}
                              for d in D_DAYS},
                }
            cell["slots_nolimit"] = {f"D{d}": {f"m{mo}": round(cell["occ_per_row_nolimit"][mo] * RATE_PER_DAY * d, 2)
                                               for mo in MONTHS} for d in D_DAYS}
            cells[f"b{b}_w{w}"] = cell
    cap = P.BOOK * P.CAP_SHARE
    k2_by_h = {h: occ_held[h] <= cap for h in H_LIMS}
    pl = plants(rng, drag)
    res = {"seed": seed, "cells": cells,
           "K1_by_h": {str(h): v for h, v in k1_by_h.items()},
           "K2_by_h_D90_m24": {str(h): [round(occ_held[h], 2), k2_by_h[h]] for h in H_LIMS},
           **pl}
    res["K4"] = pl["TWIN"] and pl["PL_C_red"] and pl["PL_D_red"]
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="*", default=[666, 520, 20261113])
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rows = [run(s) for s in a.seeds]
    sens = run(a.seeds[0], drag=0.0)
    ok = [h for h in H_LIMS
          if all(r["K1_by_h"][str(h)] and r["K2_by_h_D90_m24"][str(h)][1] for r in rows)]
    gate_green = all(r["K4"] for r in rows)
    text = json.dumps({"gate": "mc_cl666_reentrant_horizon",
                       "gate_verdict": "GREEN" if gate_green else "RED",
                       "recommended_h_lim": ok[0] if ok else None,
                       "h_lims_meeting_K1_and_K2": ok,
                       "seeds": rows, "sensitivity_zero_drag_seed0": sens},
                      indent=1, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    print(text[:400])
    print("GREEN" if gate_green else "RED")
    return 0 if gate_green else 1


if __name__ == "__main__":
    sys.exit(main())
