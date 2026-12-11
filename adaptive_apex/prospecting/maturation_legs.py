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


def record(*, handoffs: Mapping[str, str], pass_rows: Sequence[Mapping],
           judged_rows: Sequence[Mapping], returns_of, live_ids, on: str
           ) -> Tuple[Dict[str, dict], dict]:
    """Per handed-off strategy: both legs and the maturity. `returns_of(sid)` is
    the paper (date, return) path; `live_ids` the live registry's ids."""
    vor = verdict_of_record(pass_rows)
    rows: Dict[str, dict] = {}
    counts: Dict[str, int] = {}
    for sid, patch in sorted(handoffs.items()):
        row = vor.get(sid)
        legs = (triple_penance_leg(row), family_mintrl_leg(row, judged_rows))
        m = maturity(legs=legs, returns=returns_of(sid), live=sid in live_ids, on=on)
        rows[sid] = {"patch": patch, "instrument": (row or {}).get("instrument"),
                     "triple_penance": legs[0], "family_min_trl": legs[1], **m}
        counts[m["state"]] = counts.get(m["state"], 0) + 1
    return rows, {"on": on, "counts": counts, "basis": BASIS}


#: Hussain, 2026-12-11 (C-L6 vs C-L10, relayed by amos-assistant, confirmed "yes"): "it should
#: give the stock's credit to the stock and group performance's credit to the group
#: performance". Two records, no splitting of a stock's profit across its groups.
CREDIT_SPLIT_BASIS = ("Hussain 2026-12-11 (C-L6 vs C-L10): the stock's own matured performance is "
                      "credited to the stock (stock_credits); the group's performance, measured "
                      "across its members, to the group (credits, per patch); nothing is split")


def stock_credits(rows: Mapping[str, Mapping]) -> Dict[str, List[dict]]:
    """instrument -> each of its MATURED strategies' own contribution, unsplit and unshrunk:
    the stock's record, beside the group's (the router's per-patch credits)."""
    out: Dict[str, List[dict]] = {}
    for sid, r in sorted(rows.items()):
        if r.get("state") != MATURED:
            continue
        key = str(r.get("instrument") or f"unplaced:{sid}")
        out.setdefault(key, []).append({
            "strategy_id": sid, "contribution": r["contribution"],
            "matured_on": r["matured_on"], "window_periods": r["window_periods"],
            "group": r.get("patch")})
    return out
