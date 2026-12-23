r"""R-F358 gate (F358 / CL-1205, CL-1206, CL-1255, session A8, 2026-12-23): the three legs pre-registered in
research/R-F358-screening-kept-kinds.md section 9 (commit b8743eba), run as written.

    py -3.14 scripts/mc_r_f358_screening_validity.py [--fresh N]

Prints one JSON object to stdout and writes nothing. Exit 0 only when every criterion holds on every seed.

Leg A (R-CL1205-1): N synthetic instruments, each screened correctly on day 0, whose true status flips as a
Poisson process; policies NONE, V1 (lapse falls through to the undated day-0 answer), RUBBER (re-screen
restamps the old verdict), V6 (120-day window, held D days at lapse, then a TRUE re-screen) and W184.
Leg B (R-CL1255-1): S-E's answer order replayed on the frozen research/data/R-F358/member_dates.json and
stores_2026-12-23.json, with two plants. Leg C (R-CL1206-1): a planted order door over synthetic records.
No wall clock is read in any decision (S8): dates are literals; the fresh seed is drawn once and printed.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

R24 = {
    "red": ["V1: a 120-day window whose lapsed answer falls through to the undated day-0 answer: WRONG >= 0.95 x NONE",
            "RUBBER: a 120-day window whose re-screen restamps the old verdict: WRONG >= 0.95 x NONE",
            "P-RESCUE: a register PASS rescues BTC-USD/kraken's EXPIRED registry record for an order",
            "P-FALLTHROUGH: a lapsed screening answer falls through to the undated universe answer",
            "P-NOREADER: the order door does not read the status store",
            "P-LISTSTATUS: a clean list match sets the status, admitting an issuer owned over 50 percent by a designated person"],
    "green": ["V6: 120-day window, held D=14 days at lapse, then a true re-screen: WRONG <= 0.5 x NONE, HELD <= 45 d/yr",
              "S-E on the unplanted frozen state: BTC-USD/kraken order BLOCKED, exactly 1 member held on 2026-12-23",
              "E5's door: refuses every lapsed, missing or unreviewed status, admits every in-date reviewed one"],
    "same_path": "Leg A: one policy() call per policy on the same truth matrix per seed, V6 differing from V1 and "
                 "RUBBER only by a true re-screen at lapse; Leg B: one answer() over the same frozen rows, each "
                 "plant one changed input or rule; Leg C: one door() over the same records, each plant one guard removed",
    "seeds": {"fixed": [358, 20261224], "fresh": "a 32-bit integer drawn from the OS at run time"},
    "PREREG": "b8743eba",
}

N, T = 2000, 730
LAMBDAS = (0.08, 0.20, 0.40)
W, D, W184 = 120, 14, 184


def truth_matrix(rng, lam):
    flips = rng.random((N, T)) < (lam / 365.0)
    flips[:, 0] = False
    return (np.cumsum(flips, axis=1) % 2) == 0          # True = eligible


def policy(truth, window, hold, reads_truth, fallthrough):
    wrong = held = 0
    for i in range(truth.shape[0]):
        row = truth[i]
        s, verdict = 0, bool(row[0])
        while s < T:
            end = min(s + window, T) if not fallthrough else T
            if verdict:
                wrong += int((~row[s:end]).sum())
            if end >= T:
                break
            h_end = min(end + hold, T)
            held += h_end - end
            if h_end >= T:
                break
            if reads_truth:
                verdict = bool(row[h_end])
            s = h_end
    years = truth.shape[0] * T / 365.0
    return wrong / years, held / years


def leg_a(seed):
    out = {}
    for lam in LAMBDAS:
        rng = np.random.default_rng([seed, int(lam * 1000)])
        tr = truth_matrix(rng, lam)
        r = {"NONE": policy(tr, T, 0, False, True),
             "V1": policy(tr, W, 0, False, True),
             "RUBBER": policy(tr, W, 0, False, False),
             "V6": policy(tr, W, D, True, False),
             "W184": policy(tr, W184, D, True, False)}
        none = r["NONE"][0]
        k = {"K1": r["V6"][0] <= 0.5 * none,
             "K2_V1_red": r["V1"][0] >= 0.95 * none,
             "K2_RUBBER_red": r["RUBBER"][0] >= 0.95 * none,
             "K3": r["V6"][0] <= r["W184"][0],
             "K4": r["V6"][1] <= 45.0}
        out[str(lam)] = {"wrong_per_inst_yr": {p: round(v[0], 3) for p, v in r.items()},
                         "held_per_inst_yr": {p: round(v[1], 3) for p, v in r.items()},
                         "v6_over_none": round(r["V6"][0] / none, 4) if none else None,
                         "criteria": k}
    return out


def answer(member, on, rows, registry, *, rescue=False, fallthrough=False, for_order=False):
    """S-E: (1) a registry record covering the date governs and is never rescued; (2) else the newest in-date
    (120-day) screening answer, testing only; (3) else NO_RECORD."""
    sym = member.upper()
    keys = (sym, sym.rsplit(".", 1)[0]) if "." in sym else (sym,)
    rec = next((registry[k] for k in keys if k in registry), None)
    row = rows.get(member)
    if rec is not None and not rescue:
        ok = date.fromisoformat(rec["assessed_on"]) <= on < date.fromisoformat(rec["expires_on"]) \
            and rec["status"] in ("APPROVED", "CONDITIONAL")
        return "ALLOWED" if ok else "BLOCKED"
    if rec is not None and rescue and row is None:
        return "ALLOWED"                                  # the planted rescue: a screening PASS outranks the record
    if for_order:
        return "BLOCKED"                                  # an order needs a registry record
    if row and row.get("screened_on"):
        age = (on - date.fromisoformat(row["screened_on"])).days
        if age <= W:
            return "ALLOWED"
        return "ALLOWED" if fallthrough else "HELD"
    return "HELD"


def leg_b():
    md = json.loads((ROOT / "research/data/R-F358/member_dates.json").read_text(encoding="utf-8"))
    st = json.loads((ROOT / "research/data/R-F358/stores_2026-12-23.json").read_text(encoding="utf-8"))
    rows = {r["member"]: r for r in md["rows"]}
    registry = {r["asset"].upper(): r for r in st["registry"]}
    d23, d29 = date(2026, 12, 23), date(2026, 12, 29)
    twin_order = answer("BTC-USD", d23, {}, registry, for_order=True)
    plant_rescue = answer("BTC-USD", d23, {}, registry, rescue=True, for_order=True)
    held = {str(d): sorted(m for m in rows if answer(m, d, rows, registry) != "ALLOWED") for d in (d23, d29)}
    held_ft = sorted(m for m in rows if answer(m, d29, rows, registry, fallthrough=True) != "ALLOWED")
    crit = {"B1": twin_order == "BLOCKED",
            "B2_rescue_red": plant_rescue != twin_order,
            "B2_fallthrough_red": held_ft != held[str(d29)],
            "B3": held[str(d23)] == ["BTC-USD.CC"]}
    return {"twin_order_btc_usd_kraken": twin_order, "plant_rescue_order": plant_rescue,
            "held_twin": held, "held_fallthrough_2026-12-29": held_ft,
            "held_2026-12-29_in_predicted_range": 1 <= len(held[str(d29)]) <= 11,
            "limit": "member_dates.json carries one shelf per member (register first), so step (2)'s newest-across-"
                     "shelves order is exercised by the plants and leg A, not by this replay",
            "criteria": crit}


def door(rec, on, *, read_store=True, list_sets_status=False):
    if not read_store:
        return "PASS"
    if rec is None:
        return "REFUSED"
    if list_sets_status and rec.get("list_match") == "clean":
        return "PASS"
    if not rec.get("reviewed_by"):
        return "REFUSED"
    age = (on - rec["reviewed_on"]).days
    return "PASS" if 0 <= age <= 30 and rec.get("status") == "CLEAR" else "REFUSED"


def leg_c(seed):
    rng = np.random.default_rng([seed, 1206])
    on = date(2026, 12, 23)
    recs, expect = [], []
    for i in range(400):
        kind = int(rng.integers(0, 5))
        if kind == 0:
            r = None
        elif kind == 1:
            r = {"reviewed_by": "", "list_match": "clean", "status": "", "reviewed_on": on}
        elif kind == 2:
            r = {"reviewed_by": "reviewer", "status": "CLEAR", "list_match": "clean",
                 "reviewed_on": on - timedelta(days=int(rng.integers(31, 200)))}
        elif kind == 3:                                   # owned over 50 percent: clean list, review finds it
            r = {"reviewed_by": "", "list_match": "clean", "status": "", "reviewed_on": on, "owned_50": True}
        else:
            r = {"reviewed_by": "reviewer", "status": "CLEAR", "list_match": "clean",
                 "reviewed_on": on - timedelta(days=int(rng.integers(0, 31)))}
        recs.append(r)
        expect.append("PASS" if kind == 4 else "REFUSED")
    twin = [door(r, on) for r in recs]
    noreader = [door(r, on, read_store=False) for r in recs]
    liststatus = [door(r, on, list_sets_status=True) for r in recs]
    crit = {"C1_noreader_red": noreader != expect, "C1_liststatus_red": liststatus != expect,
            "C2": twin == expect}
    return {"records": len(recs), "twin_pass": twin.count("PASS"), "expected_pass": expect.count("PASS"),
            "noreader_wrong": sum(a != b for a, b in zip(noreader, expect)),
            "liststatus_wrong": sum(a != b for a, b in zip(liststatus, expect)), "criteria": crit}


def run_seed(seed):
    a, c = leg_a(seed), leg_c(seed)
    ok = all(all(v["criteria"].values()) for v in a.values()) and all(c["criteria"].values())
    return {"seed": seed, "leg_a": a, "leg_c": c, "ok": ok}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int)
    a = ap.parse_args(argv)
    fresh = a.fresh if a.fresh is not None else int.from_bytes(os.urandom(4), "little")
    seeds = list(R24["seeds"]["fixed"]) + [fresh]
    runs = [run_seed(s) for s in seeds]
    b = leg_b()
    ok = all(r["ok"] for r in runs) and all(b["criteria"].values())
    print(json.dumps({"gate": "mc_r_f358_screening_validity", "prereg": R24["PREREG"], "seeds": seeds,
                      "fresh_seed": fresh, "runs": runs, "leg_b": b,
                      "verdict": "GREEN" if ok else "RED"}, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
