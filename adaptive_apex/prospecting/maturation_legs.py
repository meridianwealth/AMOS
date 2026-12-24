"""The return router's two maturation legs, recorded per strategy (F283 / CL-1401, CL-1134;
PROVISIONAL R-CL1134-1, research/R-CL1134-router-maturation-legs.md).

**THE GAP, NAMED (R3).** The design rules maturation = max(triple-penance horizon, family MinTRL
forward count) (`amos_edge_prospecting_v4.yaml` `return_router.what`; M-R1; Q13 "yes",
2026-12-10). No store recorded either leg, so `boundary_learning` matured on a 63-period /
30-fill proxy no buy-and-hold leg can reach, and stubbed both legs with the maturation date, which
made `MaturedOutcome`'s guard unable to refuse anything. This module records both legs, from
records only, and the maturity they imply.

**WHAT IT DOES (R-CL1134-1, PROVISIONAL; option O5 with F1 of the note):**
* **Triple-penance leg** — the verdict-of-record pass row's (EARLIEST pass row, the rule of
  `forward_judge.creation_limits`) `performance.drawdown_limit.time_under_water_limit_bars`
  (R-CL-16, `drawdown_limit.py`), never the forward re-fit: a leg read from the outcome moves the
  window with the outcome (O4; the gate measured +21 bp/day of bias).
* **Family MinTRL leg** — `holdout_discipline.mintrl_at_target` (Bailey and Lopez de Prado 2012
  eq. 13, 95%) at the ratified `RETRY_TARGET_SHARPE_ANNUAL` (R-CL774-1, ledger addendum 1542),
  on the MEDIAN holdout skewness and raw kurtosis of the family's judged rows at the same interval
  dated ON OR BEFORE the strategy's pass: fixed before any forward outcome exists. Carrying the
  retry block's target here is a SCOPE extension, which is why this is PROVISIONAL.
* **Maturity, intention to treat** — the window W = max(legs) paper periods from the strategy's
  first paper period, fixed at hand-off. A strategy that left the tester keeps its window
  (counted in weekdays, a stated approximation of periods it can no longer produce) and its
  days after leaving count 0. Contribution = the window's paper returns summed / W. Unbiased in
  the gate (`scripts/mc_r_cl1134_1b_maturation.py`, records `artifacts/R-CL1134-1/`): within
  0.054 bp/day of the truth in a mixed and a zero-edge world on three seeds; the 63/30 proxy
  read +1.8..+3.1.
* **UNRECORDED is a state, never a zero (Q13, R4 clause c):** a missing leg names itself and why;
  such a strategy gives no credit.

**LIMITS, stated.**
* Only 1d pass rows convert: a paper period is a day and a 1d bar is a day. An intraday row's
  bars have no recorded bars-per-paper-period conversion here, so its legs read UNRECORDED and say
  so (the 2026-12-11 measurement: 677 of 799 performance-bearing judged rows are 1d).
* Pass rows written before F09 / CL-49 (2026-10-12) carry no performance block: every one of the
  47 strategies live on 2026-12-11 is UNRECORDED on the triple-penance leg.

*(Dated note, 2026-12-24, F283 / CL-1651, session A2: R-CL1651-1 RULED by Hussain, ledger
addendum 2037. What ROUTES is now D1 (`d1_read`, below): own-bars, confidence-weighted, opened two
calendar months after the first paper period and re-stated at every boundary. Everything above
(the two legs, `maturity`, W0) is still recorded on every row, as a SHADOW that routes nothing.
D1 needs neither leg, so an UNRECORDED leg no longer withholds credit. Addendum 1994 superseded
Q13's "no credit while a leg is unrecorded" in direction, and 2037 ruled the design.)*

DETERMINISM: no clock; `on` is supplied. No randomness.
"""

from __future__ import annotations

import datetime as _dt
import math
import statistics
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research.holdout_discipline import (
    RETRY_TARGET_SHARPE_ANNUAL, mintrl_at_target)

MATURED, IMMATURE, UNRECORDED, NO_PAPER = "MATURED", "IMMATURE", "UNRECORDED", "NO_PAPER_RECORD"

BASIS = ("R-CL1134-1, PROVISIONAL: maturation = max(triple-penance horizon, family MinTRL "
         "forward count) (design return_router.what; Q13); triple-penance leg = the verdict-of-"
         "record pass row's R-CL-16 time_under_water_limit_bars; family MinTRL leg = eq. 13 at "
         f"the ratified {RETRY_TARGET_SHARPE_ANNUAL} annual target on the family's pre-pass 1d "
         "judged-row holdout moments (medians); window fixed at hand-off, intention to treat "
         "(a strategy that left keeps its window, days after it left count 0); a leg not on "
         "record is UNRECORDED and gives no credit")


def _num(v) -> Optional[float]:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return None
    return float(v)


def _perf(row: Mapping) -> Mapping:
    p = row.get("performance")
    return p if isinstance(p, Mapping) else {}


def verdict_of_record(pass_rows: Sequence[Mapping]) -> Dict[str, Mapping]:
    """strategy id -> its EARLIEST pass row (addendum 642's verdict of record)."""
    out: Dict[str, Mapping] = {}
    for r in pass_rows:
        sid = r.get("strategy_id")
        if sid and str(sid) not in out:
            out[str(sid)] = r
    return out


def triple_penance_leg(row: Optional[Mapping]) -> dict:
    """The leg in paper periods, or UNRECORDED with why."""
    if row is None:
        return {"state": UNRECORDED, "periods": None,
                "reason": "no pass row on record for this strategy"}
    if str(row.get("interval") or "") != "1d":
        return {"state": UNRECORDED, "periods": None,
                "reason": (f"interval {row.get('interval')!r}: only a 1d bar converts to a paper "
                           "period here (no recorded bars-per-paper-period conversion)")}
    dd = _perf(row).get("drawdown_limit")
    bars = _num(dd.get("time_under_water_limit_bars")) if isinstance(dd, Mapping) else None
    if bars is None or bars <= 0:
        return {"state": UNRECORDED, "periods": None,
                "reason": ("pass row carries no R-CL-16 time bound (performance.drawdown_limit; "
                           "rows written before F09 / CL-49, 2026-10-12, have none)")}
    return {"state": "RECORDED", "periods": int(math.ceil(bars)),
            "source": f"pass row {row.get('run_on')} performance.drawdown_limit."
                      "time_under_water_limit_bars", "bars": bars}


def family_mintrl_leg(row: Optional[Mapping], judged_rows: Sequence[Mapping]) -> dict:
    """Eq. 13 at the ratified target on the family's pre-pass 1d holdout moments."""
    if row is None:
        return {"state": UNRECORDED, "periods": None,
                "reason": "no pass row on record for this strategy"}
    fam, cut = row.get("family"), str(row.get("run_on") or "")
    if str(row.get("interval") or "") != "1d":
        return {"state": UNRECORDED, "periods": None,
                "reason": f"interval {row.get('interval')!r}: only 1d converts to paper periods"}
    sk, ku, bpy = [], [], []
    for r in judged_rows:
        if r.get("family") != fam or str(r.get("interval") or "") != "1d":
            continue
        if not cut or str(r.get("run_on") or "") > cut:
            continue
        h = _perf(r).get("holdout")
        if not isinstance(h, Mapping) or h.get("kurtosis_convention", "raw") != "raw":
            continue
        s, k, b = _num(h.get("skewness")), _num(h.get("kurtosis")), _num(h.get("bars_per_year"))
        if s is None or k is None or b is None or b <= 0:
            continue
        sk.append(s)
        ku.append(k)
        bpy.append(b)
    if not sk:
        return {"state": UNRECORDED, "periods": None,
                "reason": (f"family {fam!r} has no 1d judged row with holdout moments on or "
                           f"before the pass ({cut})")}
    s, k, b = statistics.median(sk), statistics.median(ku), statistics.median(bpy)
    n = mintrl_at_target(b, s, k, RETRY_TARGET_SHARPE_ANNUAL)
    if n is None or not math.isfinite(n) or n <= 0:
        return {"state": UNRECORDED, "periods": None,
                "reason": f"eq. 13 gave no finite count on the family's moments ({s}, {k}, {b})"}
    return {"state": "RECORDED", "periods": int(math.ceil(n)),
            "source": (f"eq. 13 at {RETRY_TARGET_SHARPE_ANNUAL} annual, 95%, on {len(sk)} "
                       f"family 1d judged row(s) to {cut}: median skew {s:.4f}, raw kurtosis "
                       f"{k:.4f}, bars/year {b:g}"),
            "n_rows": len(sk)}


def _weekdays_after(start: str, n: int) -> str:
    d = _dt.date.fromisoformat(start[:10])
    k = 0
    while k < n:
        d += _dt.timedelta(days=1)
        if d.weekday() < 5:
            k += 1
    return d.isoformat()


def maturity(*, legs: Tuple[dict, dict], returns: Sequence[Tuple[str, float]],
             live: bool, on: str) -> dict:
    """One strategy's maturity under the two legs, intention to treat."""
    tp, mt = legs
    if not returns:
        return {"state": NO_PAPER, "reason": ("never produced a paper period: no live "
                                              "contribution to credit (a barren hand-off is "
                                              "the deep-dive debit, not this router's)")}
    missing = [n for n, leg in (("triple-penance", tp), ("family MinTRL", mt))
               if leg.get("state") != "RECORDED"]
    if missing:
        return {"state": UNRECORDED, "reason": "; ".join(
            f"{n} leg unrecorded: {leg['reason']}" for n, leg in
            (("triple-penance", tp), ("family MinTRL", mt)) if leg.get("state") != "RECORDED")}
    w = max(tp["periods"], mt["periods"])
    first = str(returns[0][0])[:10]

    def end_of(k: int) -> str:
        if k <= len(returns):
            return str(returns[k - 1][0])[:10]
        return _weekdays_after(first, k - 1)
    tp_end, mt_end, m_on = end_of(tp["periods"]), end_of(mt["periods"]), end_of(w)
    base = {"window_periods": w, "first_period": first, "triple_penance_end": tp_end,
            "min_trl_forward_end": mt_end, "periods_seen": len(returns)}
    if len(returns) >= w or (not live and m_on <= on):
        if m_on > on:
            return {**base, "state": IMMATURE, "matures_on": m_on,
                    "reason": f"window ends {m_on}, after {on}"}
        inside = [x for d, x in returns[:w]]
        return {**base, "state": MATURED, "matured_on": m_on,
                "contribution": sum(inside) / w,
                "left_tester": not live}
    return {**base, "state": IMMATURE, "matures_on": m_on,
            "reason": (f"{len(returns)} of {w} paper periods; matures ~{m_on}"
                       + ("" if live else " (left the tester: the window runs on, "
                                          "intention to treat)"))}


# --------------------------------------------------------------------------
# D1, RULED (F283 / CL-1651, R-CL1651-1, ledger addendum 2037, Hussain 2026-12-24:
# "yes. now weighting and time on paper is fine"). What ROUTES since then is D1;
# the two legs and `maturity` above (W0) stay recorded on every row as a SHADOW.
# --------------------------------------------------------------------------

D1_OPEN, D1_NOT_YET = "OPEN", "NOT_YET"

D1_BASIS = ("R-CL1651-1, RULED (addendum 2037): D1 = first credit at the first phase boundary on or "
            "after the first paper period + 2 calendar months (capped_credit.CAP_MONTHS); credit = "
            "n_eff/(n_eff + q/1.0^2) x mean of ALL the strategy's own paper returns to the boundary "
            "(n_eff by quote_windows.effective_samples; prior at Sharpe 1.0 a year, chosen a priori); "
            "RE-STATED at every boundary, so a row is a SNAPSHOT superseding the strategy's earlier "
            "credit, never a sum with it; a strategy that left the tester counts its later periods as "
            "0 and keeps being re-stated (intention to treat). The no-floor variant was tested and did "
            "not replace the floor (research/R-CL1651-1-two-month-credit.md section 7). The W0 legs "
            "are recorded beside it as a shadow and route nothing")


def paper_calendar(returns: Sequence[Tuple[str, float]]) -> Tuple[int, str]:
    """q, the series' own periods per year, DERIVED FROM DATA: 365 when the strategy's own paper
    record holds a weekend period (a 7-day market), else 252 (weekdays). Two months of paper, the
    cap, hold at least eight weekends, so a 7-day record cannot read as a weekday one once open."""
    for d, _x in returns:
        if _dt.date.fromisoformat(str(d)[:10]).weekday() >= 5:
            return 365, "derived from data: the paper record holds a weekend period (7-day calendar)"
    return 252, "derived from data: no weekend period in the paper record (weekday calendar)"


def _periods_after(last: str, on: str, seven_day: bool) -> int:
    d, end, k = _dt.date.fromisoformat(last[:10]), _dt.date.fromisoformat(on[:10]), 0
    while d < end:
        d += _dt.timedelta(days=1)
        if seven_day or d.weekday() < 5:
            k += 1
    return k


def d1_read(*, returns: Sequence[Tuple[str, float]], live: bool, on: str) -> dict:
    """One strategy's D1 credit at the boundary `on` (RULED, addendum 2037)."""
    from adaptive_apex.prospecting import capped_credit as _cc
    rets = [(str(d)[:10], float(x)) for d, x in returns if str(d)[:10] <= on[:10]]
    if not rets:
        return {"state": NO_PAPER, "reason": "no paper period on or before the boundary"}
    first = rets[0][0]
    opens = _cc.cap_date(_dt.date.fromisoformat(first)).isoformat()
    base = {"first_period": first, "opens_on": opens, "periods_seen": len(rets)}
    if on[:10] < opens:
        return {**base, "state": D1_NOT_YET,
                "reason": f"opens at the first boundary on or after {opens} (two calendar months)"}
    q, q_basis = paper_calendar(rets)
    zeros = 0 if live else _periods_after(rets[-1][0], on, q == 365)
    xs = [x for _d, x in rets] + [0.0] * zeros
    c = _cc.credit(xs, q, "D1")
    if c is None:
        return {**base, "state": D1_NOT_YET, "reason": "fewer than two returns: no credit is a number"}
    return {**base, "state": D1_OPEN, "credit": c.credit, "weight": c.weight, "mean": c.mean,
            "n": c.n, "n_eff": c.n_eff, "q": q, "q_basis": q_basis, "restated": True,
            "left_tester": not live, "itt_zero_periods": zeros}


def record(*, handoffs: Mapping[str, str], pass_rows: Sequence[Mapping],
           judged_rows: Sequence[Mapping], returns_of, live_ids, on: str
           ) -> Tuple[Dict[str, dict], dict]:
    """Per handed-off strategy: both legs and the maturity (W0, a shadow since addendum 2037),
    and its D1 read under `d1` (what routes). `returns_of(sid)` is the paper (date, return)
    path; `live_ids` the live registry's ids."""
    vor = verdict_of_record(pass_rows)
    rows: Dict[str, dict] = {}
    counts: Dict[str, int] = {}
    d1_counts: Dict[str, int] = {}
    for sid, patch in sorted(handoffs.items()):
        row = vor.get(sid)
        legs = (triple_penance_leg(row), family_mintrl_leg(row, judged_rows))
        rets = returns_of(sid)
        live = sid in live_ids
        m = maturity(legs=legs, returns=rets, live=live, on=on)
        d1 = d1_read(returns=rets, live=live, on=on)
        rows[sid] = {"patch": patch, "instrument": (row or {}).get("instrument"),
                     "triple_penance": legs[0], "family_min_trl": legs[1], **m, "d1": d1}
        counts[m["state"]] = counts.get(m["state"], 0) + 1
        d1_counts[d1["state"]] = d1_counts.get(d1["state"], 0) + 1
    return rows, {"on": on, "counts": counts, "d1_counts": d1_counts, "basis": BASIS,
                  "d1_basis": D1_BASIS}


#: Hussain, 2026-12-11 (C-L6 vs C-L10, relayed by amos-assistant, confirmed "yes"): "it should
#: give the stock's credit to the stock and group performance's credit to the group
#: performance". Two records, no splitting of a stock's profit across its groups.
CREDIT_SPLIT_BASIS = ("Hussain 2026-12-11 (C-L6 vs C-L10): the stock's own matured performance is "
                      "credited to the stock (stock_credits); the group's performance, measured "
                      "across its members, to the group (credits, per patch); nothing is split")


def stock_credits(rows: Mapping[str, Mapping]) -> Dict[str, List[dict]]:
    """instrument -> each of its credited strategies' own contribution, unsplit and not shrunk
    by the router's n/(n+K): the stock's record, beside the group's (the router's per-patch
    credits).

    *(Dated correction, 2026-12-24, F283 / CL-1651, R-CL1651-1 RULED, addendum 2037: the stock's
    record follows what routes. A row carrying a `d1` read reads ONLY that: an OPEN read is the
    stock's credit, re-stated (a snapshot, `restated: true`), and a not-yet-open one gives none,
    whatever its W0 shadow says. A row with no `d1` read, written before the wiring, keeps the
    W0 reading it had.)*"""
    out: Dict[str, List[dict]] = {}
    for sid, r in sorted(rows.items()):
        key = str(r.get("instrument") or f"unplaced:{sid}")
        d1 = r.get("d1")
        if isinstance(d1, Mapping):
            if d1.get("state") != D1_OPEN:
                continue
            out.setdefault(key, []).append({
                "strategy_id": sid, "contribution": d1["credit"], "weight": d1["weight"],
                "opens_on": d1["opens_on"], "restated": True, "group": r.get("patch")})
            continue
        if r.get("state") != MATURED:
            continue
        out.setdefault(key, []).append({
            "strategy_id": sid, "contribution": r["contribution"],
            "matured_on": r["matured_on"], "window_periods": r["window_periods"],
            "group": r.get("patch")})
    return out
