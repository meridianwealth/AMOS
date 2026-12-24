"""F305 / CL-1314 — the champion-challenger comparison: an incumbent and a
challenger read side by side over the SAME days, paired, on a fixed horizon.

THE GAP (R3, named before the build). Nothing compares a running strategy
with a candidate that would replace it under the same conditions. The T2
station pilots each strategy ALONE (`scripts/t2_live_run.py`); the deployment
scheduler's replacement contest is inactive by ruling (P5 fix 2, ratified
2026-08-30: *"incumbents are ABSOLUTELY protected — no replacement contest
occurs at all"*) and has no production caller (`scheduler.allocate`'s own
docstring); and the scheduler's slot score compares each candidate's OWN
running score, never the two strategies' returns on the same days. What the
system does in the gap's absence: a replacement, when one is ever made,
rests on two separately accumulated evidence piles over different windows,
which is the comparison the literature says is weakest (the row's Wiecki et
al. citation; research/R-CL1314-champion-challenger.md).

WHAT THIS DOES THAT THE ROW'S CHECK DOES NOT REQUIRE
====================================================
* **It pairs, it does not subtract two Sharpe ratios.** The two legs are
  joined on the days BOTH ran (never a return a day apart) and the
  difference of their Sharpe ratios is studentised with a HAC covariance of
  the paired moments (the delta method Ledoit & Wolf 2008 name; derived here,
  their full text NOT USED until read — research note s7), so the
  correlation between two strategies on one instrument narrows the interval
  instead of being ignored.
* **It refuses to compare across stages.** A live leg against a paper leg is
  MIXED_STAGE and carries no verdict: a paper leg is exactly the evidence the
  row says predicts live results least.
* **It is a FIXED-HORIZON comparison.** The verdict is formed once, on the
  first `HORIZON_DAYS` paired days, and every read before that is INTERIM
  with its interval and no verdict. The station re-reads the pair every
  cycle; a verdict that could flip on any read would be the repeated-looks
  error the controlled-experiments literature names (research note s2).
* **It says how many days a decision would need** (`days_needed`, Bailey &
  López de Prado 2012's minimum track record length on the paired
  difference series), so UNDECIDED says whether more data could help.
* **It states the live leg's absence instead of reading paper as live.** T2
  sends entries only (CL-174, CL-809 open: no exit, so no per-strategy live
  return series exists); the leg is labelled with its stage and the live
  series' absence is a stated reason, never a zero.

WHAT IT DOES NOT DO. It allocates nothing, moves no slot and gates nothing:
splitting live capital between strategies is the owner's (the envelope is
Hussain's, T-R18) and the replacement contest stays inactive by ruling. It
is a record the contest will read the day the owner turns it on.

DETERMINISM: pure; no clock is read, no randomness is used.
"""

from __future__ import annotations

import math
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

#: The fixed horizon, in PAIRED days, at which the one verdict is formed.
#: R1 — BASIS: chosen a priori, about half a trading year of daily bars; the
#: size and power at this horizon are MEASURED by
#: scripts/mc_cl1314_champion_challenger.py (research note s5), not assumed.
#: It gates nothing: no slot, order or allocation reads the verdict.
HORIZON_DAYS = 120

#: Two-sided 95% normal quantile. R1 — BASIS: chosen a priori, the estate's
#: standing 95% (G6-2's bound is a 95% bound, ARCH-06 s43).
Z_95 = 1.959963984540054

STAGES = ("live", "paper")

VERDICTS = ("CHALLENGER_AHEAD", "INCUMBENT_AHEAD", "UNDECIDED", "INTERIM",
            "MIXED_STAGE", "DEGENERATE", "NO_OVERLAP")

#: Why no live leg exists for a T2 pilot, carried on every record that has to
#: say so (R4 (c): an absence is stated, never read as a value).
LIVE_LEG_ABSENT = ("no per-strategy live return series exists: T2 sends entry "
                   "buys only and no exit (CL-174, CL-809 open), so a live "
                   "strategy's own live leg cannot be formed; its paper twin is "
                   "compared instead and labelled paper")


class ComparisonMisuse(Exception):
    pass


def daily_returns_from_equity(bar_equity: Sequence[Tuple[str, float]]) -> Dict[str, float]:
    """`[(date, equity)]` -> `{date: simple return from the previous row}`.
    Duplicate dates keep the LAST row (a restated bar); a non-positive or
    missing equity breaks the chain (no return is formed across it)."""
    by_day: Dict[str, float] = {}
    for d, e in bar_equity:
        try:
            by_day[str(d)] = float(e)
        except (TypeError, ValueError):
            by_day[str(d)] = float("nan")
    out: Dict[str, float] = {}
    prev = None
    for d in sorted(by_day):
        e = by_day[d]
        if prev is not None and prev > 0 and e > 0 and math.isfinite(prev) and math.isfinite(e):
            out[d] = e / prev - 1.0
        prev = e if (math.isfinite(e) and e > 0) else None
    return out


def _nw_lag(n: int) -> int:
    """Newey-West (1994) plug-in lag, floor(4 (n/100)^(2/9)). R1 — BASIS:
    primary source, the rule-of-thumb bandwidth of Newey & West (1994); a
    stated departure from Ledoit & Wolf's prewhitened QS kernel (note s4)."""
    return int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))


def sharpe_difference(a: Sequence[float], b: Sequence[float], *,
                      paired: bool = True) -> Optional[dict]:
    """Delta-method HAC test of SR(b) - SR(a) on PAIRED daily returns
    (the method of Ledoit & Wolf 2008; the formula is this module's own
    derivation, checked against Lo's iid variance by the tests — their full
    text is NOT USED until read). `a` is the incumbent, `b` the challenger.
    Returns None where a leg has no variance (no Sharpe ratio exists).
    `paired=False` zeroes the covariance between the two legs' moments, the
    interval two separately-judged Sharpe ratios would give; it exists for
    the gate's plant and the research note's comparison, and nothing in the
    estate calls it so."""
    n = len(a)
    if n != len(b):
        raise ComparisonMisuse("paired legs must be the same length")
    if n < 3:
        return None
    m1 = sum(a) / n
    m2 = sum(b) / n
    g1 = sum(x * x for x in a) / n
    g2 = sum(x * x for x in b) / n
    v1 = g1 - m1 * m1
    v2 = g2 - m2 * m2
    if v1 <= 1e-18 or v2 <= 1e-18:
        return None
    sr1 = m1 / math.sqrt(v1)
    sr2 = m2 / math.sqrt(v2)
    # gradient of f(m1, m2, g1, g2) = SR2 - SR1 (challenger minus incumbent)
    grad = (-g1 / v1 ** 1.5, g2 / v2 ** 1.5,
            m1 / (2.0 * v1 ** 1.5), -m2 / (2.0 * v2 ** 1.5))
    y = [(a[t] - m1, b[t] - m2, a[t] * a[t] - g1, b[t] * b[t] - g2) for t in range(n)]
    lag = _nw_lag(n)

    def gamma(j: int) -> List[List[float]]:
        G = [[0.0] * 4 for _ in range(4)]
        for t in range(j, n):
            yt, ys = y[t], y[t - j]
            for p in range(4):
                for q in range(4):
                    G[p][q] += yt[p] * ys[q]
        return [[G[p][q] / n for q in range(4)] for p in range(4)]

    psi = gamma(0)
    for j in range(1, lag + 1):
        w = 1.0 - j / (lag + 1.0)
        Gj = gamma(j)
        for p in range(4):
            for q in range(4):
                psi[p][q] += w * (Gj[p][q] + Gj[q][p])
    if not paired:
        for p in (0, 2):
            for q in (1, 3):
                psi[p][q] = psi[q][p] = 0.0
    var = sum(grad[p] * psi[p][q] * grad[q] for p in range(4) for q in range(4)) / n
    se = math.sqrt(var) if var > 0 else 0.0
    diff = sr2 - sr1
    return {"n": n, "sr_incumbent": sr1, "sr_challenger": sr2,
            "difference": diff, "se": se, "lag": lag,
            "lower_95": diff - Z_95 * se, "upper_95": diff + Z_95 * se,
            "basis": "delta method on paired moments (own derivation; Ledoit-Wolf "
                     "2008 NOT USED until read), Newey-West Bartlett kernel; "
                     "per-day Sharpe ratios, unannualised; measured size 6-8% "
                     "at a nominal 5% (scripts/mc_cl1314_champion_challenger.py)"}


def _moments(d: Sequence[float]) -> Tuple[float, float, float, float]:
    n = len(d)
    m = sum(d) / n
    v = sum((x - m) ** 2 for x in d) / n
    if v <= 0:
        return m, 0.0, 0.0, 3.0
    s = math.sqrt(v)
    skew = sum(((x - m) / s) ** 3 for x in d) / n
    kurt = sum(((x - m) / s) ** 4 for x in d) / n
    return m, s, skew, kurt


def days_needed(d: Sequence[float]) -> Optional[int]:
    """Bailey & López de Prado (2012) minimum track record length of the
    PAIRED difference series d = challenger - incumbent against zero, at the
    one-sided 97.5% (Z_95): 1 + (1 - g3 SR + (g4 - 1)/4 SR^2) (Z / SR)^2.
    None where the difference has no variance or a zero mean. An ESTIMATE
    from the observed moments, stated as one: it is not a power calculation."""
    if len(d) < 3:
        return None
    m, s, g3, g4 = _moments(d)
    if s <= 0 or m == 0:
        return None
    sr = abs(m) / s
    k = 1.0 - g3 * sr + (g4 - 1.0) / 4.0 * sr * sr
    return int(math.ceil(1.0 + max(k, 0.0) * (Z_95 / sr) ** 2))


def compare(incumbent: Mapping, challenger: Mapping, *,
            horizon_days: int = HORIZON_DAYS) -> dict:
    """One pair, one record. Each leg is `{"strategy_id", "stage" ("live" |
    "paper"), "returns": {date: daily net return}}`, and may carry
    `"stage_note"` (why it is the stage it is). The record's `verdict` is
    formed on the FIRST `horizon_days` paired days only; before that the
    interval is reported with verdict INTERIM."""
    for leg in (incumbent, challenger):
        if leg.get("stage") not in STAGES:
            raise ComparisonMisuse(f"a leg's stage must be one of {STAGES}, "
                                   f"got {leg.get('stage')!r}")
    if horizon_days < 3:
        raise ComparisonMisuse("a horizon under three paired days forms no interval")
    rec = {"incumbent": incumbent.get("strategy_id"),
           "challenger": challenger.get("strategy_id"),
           "stage": {"incumbent": incumbent["stage"], "challenger": challenger["stage"]},
           "horizon_days": horizon_days}
    for k in ("incumbent", "challenger"):
        note = (incumbent if k == "incumbent" else challenger).get("stage_note")
        if note:
            rec.setdefault("stage_note", {})[k] = note
    if incumbent["stage"] != challenger["stage"]:
        rec.update(verdict="MIXED_STAGE", paired_days=None,
                   why="a live leg against a paper leg is not a comparison under "
                       "the same conditions; no verdict is formed")
        return rec
    ra = incumbent.get("returns") or {}
    rb = challenger.get("returns") or {}
    days = sorted(set(ra) & set(rb))
    days = [d for d in days if math.isfinite(ra[d]) and math.isfinite(rb[d])]
    rec["paired_days"] = len(days)
    if not days:
        rec.update(verdict="NO_OVERLAP", why="the two legs share no day")
        return rec
    rec["first_day"] = days[0]
    window = days[:horizon_days]
    a = [ra[d] for d in window]
    b = [rb[d] for d in window]
    rec["window"] = {"from": window[0], "to": window[-1], "n": len(window)}
    test = sharpe_difference(a, b)
    if test is None:
        rec.update(verdict="DEGENERATE",
                   why="a leg has no variance over the window: no Sharpe ratio exists")
        return rec
    rec["test"] = test
    rec["days_needed"] = days_needed([y - x for x, y in zip(a, b)])
    if len(window) < horizon_days:
        rec.update(verdict="INTERIM",
                   why=f"{len(window)} of {horizon_days} paired days: the verdict is "
                       "formed once, at the horizon (fixed sample; no verdict on "
                       "an interim read)")
    elif test["lower_95"] > 0:
        rec["verdict"] = "CHALLENGER_AHEAD"
    elif test["upper_95"] < 0:
        rec["verdict"] = "INCUMBENT_AHEAD"
    else:
        rec["verdict"] = "UNDECIDED"
    return rec


def pairs_by_instrument(registry: Sequence[Mapping], incumbents: Sequence[str]
                        ) -> List[Tuple[str, str]]:
    """Each incumbent against every OTHER registered strategy on its
    instrument (a replacement trades what the incumbent trades). Sorted, so
    the record's order is deterministic. Multi-leg rows (`instruments`) pair
    on their first leg only — stated, never silent: they are recorded with
    their key so a reader sees which instrument made the pair."""
    inst = {}
    for r in registry:
        sid = r.get("strategy_id")
        if not sid:
            continue
        legs = r.get("instruments") or []
        inst[sid] = r.get("instrument") or (legs[0] if legs else None)
    out = []
    for inc in sorted(set(incumbents)):
        key = inst.get(inc)
        if key is None:
            continue
        for sid in sorted(inst):
            if sid != inc and inst[sid] == key:
                out.append((inc, sid))
    return out


def paper_returns(t1_rows: Sequence[Mapping]) -> Dict[str, Dict[str, float]]:
    """`t1_state.jsonl` rows -> `{strategy_id: {date: daily paper return}}`,
    from each row's `bar_equity` (the paper book, net of the paper charge)."""
    eq: Dict[str, List[Tuple[str, float]]] = {}
    for r in t1_rows:
        sid = r.get("strategy_id")
        for pair in r.get("bar_equity") or []:
            try:
                d, e = pair
            except (TypeError, ValueError):
                continue
            eq.setdefault(sid, []).append((str(d), e))
    return {sid: daily_returns_from_equity(rows) for sid, rows in eq.items()}


def station_record(*, registry: Sequence[Mapping], incumbents: Sequence[str],
                   t1_rows: Sequence[Mapping],
                   horizon_days: int = HORIZON_DAYS) -> dict:
    """What the T2 station records each cycle: every incumbent paired with
    each challenger on its instrument, both legs on PAPER (the live leg's
    absence stated on the record, LIVE_LEG_ABSENT), compared by `compare`."""
    rets = paper_returns(t1_rows)
    out = {"basis": "F305 / CL-1314 testing/champion_challenger.py; record only, "
                    "gates and allocates nothing",
           "horizon_days": horizon_days,
           "incumbents": sorted(set(incumbents)),
           "live_leg": LIVE_LEG_ABSENT, "pairs": []}
    if not incumbents:
        out["why"] = "no incumbent: no strategy holds or is ready for a live pilot this cycle"
    for inc, ch in pairs_by_instrument(registry, incumbents):
        out["pairs"].append(compare(
            {"strategy_id": inc, "stage": "paper", "returns": rets.get(inc, {}),
             "stage_note": "paper twin of a live pilot (live leg absent)"},
            {"strategy_id": ch, "stage": "paper", "returns": rets.get(ch, {})},
            horizon_days=horizon_days))
    tally: Dict[str, int] = {}
    for p in out["pairs"]:
        tally[p["verdict"]] = tally.get(p["verdict"], 0) + 1
    out["tally"] = dict(sorted(tally.items()))
    return out
