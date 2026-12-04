"""mc_cl1057_subday_basket_cost — the gate pre-registered for R-CL1057 (F176 / CL-1057; session A3, 2026-12-04).

The pre-registration is section 5 of `research/R-CL1057-intraday-baskets.md`, committed at 42e18657, with its
amendment at 4dfb409e (US members priced at their last held daily close), both before this file existed. Nothing
here re-chooses a number: the lanes, the bars, the families' rule, the 1.0 line, the 1e-9 tolerance and the plants
are the pre-registration's.

  H1  the mediant: where every member's gross mean is > 0, the basket's corrected cost ratio lies within its
      members' range.
  H2  at 15m and 1h, per lane, the median basket ratio across families is > 1.0 (no gross edge counts +inf).
  Corrected cost ratio R = 3 * (cost per bar) / (gross mean per bar): the cost door with one annualisation (CL-1061).

Plants: PLANT_ZERO_COST (must fail H2 at every lane and bar), PLANT_DIVERSIFIED (must fail H1 on at least one
family). Deterministic: no seed is drawn. R24: "R-CL1057".

Read-only on the stores. Writes only its run record under research/cl1057/. Exit 0 PASS, 1 RED.
    py -3.14 scripts/mc_cl1057_subday_basket_cost.py [--live ROOT]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.governance import gate_report as GR  # noqa: E402
from adaptive_apex.research import basket_lane as BL  # noqa: E402
from adaptive_apex.series import clock_bars as CB  # noqa: E402

R24 = "R-CL1057"
PREREG = "42e18657"
AMENDMENT = "4dfb409e"
ON = date(2026, 12, 4)
LANES = {"us": ("us_equity", ["AMD.US", "LIN.US", "COST.US"]),
         "fx": ("fx", ["EURUSD.FOREX", "CHFZAR.FOREX"])}
BARS = ("15m", "1h", "4h")
JUDGED_BARS = ("15m", "1h")
LINE = 1.0
TOL = 1e-9
RHO = {"us": {"15m": 0.2292, "1h": 0.2353, "4h": 0.2508},      # section 3.1, measure_step1b.out.json
       "fx": {"15m": -0.0895, "1h": -0.0900, "4h": -0.0922}}
OUT_DIR = REPO / "research" / "cl1057"


def klass(inst: str) -> str:
    s = str(inst)
    if s.endswith(".CC"):
        return "crypto"
    if s.endswith(".FOREX"):
        return "commodity" if s.startswith(("XAU", "XAG", "XPT", "XPD")) else "fx"
    if s.endswith(".US"):
        return "us_equity"
    return "non_us_equity"


def judged_families(live: Path) -> dict:
    out = {}
    for line in (live / "data" / "loop_state" / "bg_failures.jsonl").read_text(encoding="utf-8",
                                                                              errors="replace").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("interval") and r.get("family"):
            out.setdefault((klass(r.get("instrument")), r["interval"]), set()).add(r["family"])
    return out


def read(live: Path, sym: str, iv: str):
    name = sym.replace(".", "_") + ("_daily.csv" if iv == "1d" else f"_{iv}.csv")
    with open(live / "data" / "cache" / name, encoding="utf-8") as fh:
        return [(r[0], float(r[1])) for r in csv.reader(fh) if r and r[0][:1].isdigit() and r[1]]


def series(live: Path, sym: str, iv: str):
    if iv in ("15m", "1h"):
        return read(live, sym, iv)
    return [(d, float(p)) for d, p in CB.cut_for(sym, read(live, sym, "1h"), span_minutes=240, step_minutes=60)]


def last_close(live: Path, sym: str) -> float:
    rows = [r for r in read(live, sym, "1d") if r[0] <= ON.isoformat()]
    return rows[-1][1]


def member_costs(live: Path, members) -> dict:
    out = {}
    for m in members:
        px = last_close(live, m) if m.endswith(".US") else None
        c = BL.member_cost(m, basket_size=len(members), on=ON, share_price_usd=px)
        c100 = (BL.member_cost(m, basket_size=len(members), on=ON, share_price_usd=BL.RANK_SHARE_PRICE_USD)
                if m.endswith(".US") else None)
        out[m] = {"priced": bool(c.priced), "round_trip": c.round_trip if c.priced else None,
                  "share_price_usd": px, "reason": "" if c.priced else str(getattr(c, "reason", "")),
                  "round_trip_at_usd100 (recorded, not judged)": (c100.round_trip if c100 is not None
                                                                   and c100.priced else None)}
    return out


def ratio(cost_per_bar: float, mu: float) -> float:
    return 3.0 * cost_per_bar / mu if mu > 0 else math.inf


def mean(v):
    return sum(v) / len(v) if v else 0.0


def measure(al: dict, family: str, params, costs: dict, lane: str) -> dict:
    """Member and basket ratios on the aligned members."""
    per = {}
    for m, s in al.items():
        g = rs.single_returns({m: s}, family, params, 0.0)
        n = rs.single_returns({m: s}, family, params, float(costs[m]))
        per[m] = {"cost": mean([a - b for a, b in zip(g, n)]), "mu": mean(g)}
        per[m]["R"] = ratio(per[m]["cost"], per[m]["mu"])
    if lane == "us":
        gb = [r for _, r in BL.basket_returns(al, family, params, {m: 0.0 for m in al})]
        nb = [r for _, r in BL.basket_returns(al, family, params, costs)]
    else:   # basket_returns refuses a plain FX mapping by design (CL-962); the same arithmetic, pre-registered
        gs = {m: rs.single_returns({m: s}, family, params, 0.0) for m, s in al.items()}
        ns = {m: rs.single_returns({m: s}, family, params, float(costs[m])) for m, s in al.items()}
        k = min(len(v) for v in gs.values())
        gb = [mean([gs[m][i] for m in gs]) for i in range(k)]
        nb = [mean([ns[m][i] for m in ns]) for i in range(k)]
    cb, mb = mean([a - b for a, b in zip(gb, nb)]), mean(gb)
    return {"members": per, "basket_cost": cb, "basket_mu": mb, "R_B": ratio(cb, mb)}


def h1_holds(rows) -> tuple:
    bad = []
    for r in rows:
        ms = r["members"].values()
        if all(m["mu"] > 0 for m in ms) and math.isfinite(r["R_B"]):
            lo, hi = min(m["R"] for m in ms), max(m["R"] for m in ms)
            if not (lo - TOL <= r["R_B"] <= hi + TOL):
                bad.append(r["family"])
    return (not bad, bad)


def med(rows, key="R_B"):
    v = sorted(r[key] for r in rows)
    return statistics.median(v) if v else None


def run(live: Path, zero_cost=False) -> dict:
    fams = judged_families(live)
    out = {}
    for lane, (cls, members) in LANES.items():
        costs = member_costs(live, members)
        if not all(c["priced"] for c in costs.values()):
            out[lane] = {"UNPRICED": costs}
            continue
        cmap = {m: (0.0 if zero_cost else float(c["round_trip"])) for m, c in costs.items()}
        lo = out[lane] = {"member_costs": costs}
        for iv in BARS:
            al = BL.align({m: series(live, m, iv) for m in members})
            rows, errors = [], {}
            for fam in sorted(fams.get((cls, iv), ())):
                if fam not in rs.SINGLE or fam not in rs.GRIDS:
                    errors[fam] = "not in SINGLE and GRIDS"
                    continue
                try:
                    r = measure(al, fam, rs.GRIDS[fam][1], cmap, lane)
                except Exception as exc:  # noqa: BLE001 - recorded, never hidden
                    errors[fam] = f"{type(exc).__name__}: {exc}"
                    continue
                r["family"] = fam
                rows.append(r)
            lo[iv] = {"bars": len(next(iter(al.values()))), "families": len(rows), "errors": errors,
                      "median_R_B": med(rows), "clearing_share": (sum(r["R_B"] <= LINE for r in rows) / len(rows))
                      if rows else None, "rows": rows}
    return out


def verdicts(res: dict) -> dict:
    h1_bad, h2 = [], {}
    for lane, lo in res.items():
        if "UNPRICED" in lo:
            h2[lane] = "UNMEASURED"
            continue
        for iv in BARS:
            ok, bad = h1_holds(lo[iv]["rows"])
            h1_bad += [f"{lane}|{iv}|{f}" for f in bad]
            if iv in JUDGED_BARS:
                m = lo[iv]["median_R_B"]
                h2[f"{lane}|{iv}"] = m is not None and m > LINE
    return {"H1": not h1_bad, "H1_breaks": h1_bad, "H2": h2,
            "H2_all": all(v is True for v in h2.values()) and bool(h2)}


def diversified(res: dict) -> dict:
    """PLANT_DIVERSIFIED: R_B replaced by the mean member ratio over the breadth factor."""
    import copy
    out = copy.deepcopy(res)
    for lane, lo in out.items():
        if "UNPRICED" in lo:
            continue
        B = len(LANES[lane][1])
        for iv in BARS:
            f = math.sqrt(B / (1 + (B - 1) * RHO[lane][iv]))
            for r in lo[iv]["rows"]:
                rr = [m["R"] for m in r["members"].values()]
                r["R_B"] = (mean(rr) / f) if all(math.isfinite(x) for x in rr) else math.inf
    return out


def slim(res):
    """The record keeps each row's figures, never the return series."""
    return json.loads(json.dumps(res, default=lambda x: str(x)))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    a = ap.parse_args(argv)
    live = Path(a.live)
    real = run(live)
    v = verdicts(real)
    zero = verdicts(run(live, zero_cost=True))
    div = verdicts(diversified(real))
    plants = {"PLANT_ZERO_COST": {"H2": zero["H2"],
                                  "fails_as_required": all(x is False for x in zero["H2"].values())},
              "PLANT_DIVERSIFIED": {"H1_breaks": div["H1_breaks"], "fails_as_required": not div["H1"]}}
    priced = all("UNPRICED" not in lo for lo in real.values())
    rec = {"r24": R24, "prereg_commit": PREREG, "amendment_commit": AMENDMENT, "live": str(live), "seeds": [],
           "on": ON.isoformat(), "results": slim(real), "verdicts": v, "plants": plants, "all_priced": priced}
    rec["verdict"] = ("PASS" if priced and v["H1"] and v["H2_all"]
                      and all(p["fails_as_required"] for p in plants.values()) else "RED")
    out = GR.write_record(json.dumps(rec, indent=1, default=str) + "\n", OUT_DIR / "gate_run_subday_cost.json")
    print(json.dumps({k: rec[k] for k in ("verdicts", "plants", "all_priced", "verdict")}, indent=1, default=str))
    print(f"{rec['verdict']}: record {out}")
    return 0 if rec["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
