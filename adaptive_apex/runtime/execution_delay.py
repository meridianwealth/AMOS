"""How long the estate takes to trade — bar close to fill, per venue, per leg (CL-197).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
Hussain ratified the declared-horizon rule on 2026-10-09 (the dated note under
ledger addendum 665): *"keep 60 minutes provisionally, applied only at bar
sizes of an hour or less and only once the measured bar-close-to-fill delay is
under about 5 minutes; at 15 minutes or more such a cell waits on faster
execution"*. Nothing in the estate computes that delay:

* `runtime/latency_monitor.py` judges round trips HANDED to it, and nothing
  hands it one;
* `runtime/order_event_log.py` declares `ORDER_STATUS` and no code writes it,
  and it has no fill kind at all — so a fill never reached the journal;
* the live path stamps a decision with the ticker poll's own time
  (`live_kraken_adapter.get_latest_market_event`, `"ts": time.time()`), and no
  record anywhere names the BAR a decision acted on.

**What the estate does today in its absence:** the paper engine fills every
decision one bar later (`testing/t1_paper.py`, `execution_delay_bars=1.0`, a
constant nobody measured), and the ratified rule's condition can be evaluated
by nothing, so every sub-hour cell waits on an answer no code can give.

WHAT THIS DOES
--------------
`legs_from_journal(rows, as_of=...)` joins the journal's rows into one `Leg`
per order (intent, acknowledgement, fill or end) by the ids the journal
already carries; `summarise(legs)` gives, per (venue, path), the delay's
distribution and a DISTRIBUTION-FREE bound on it; `within(...)` and
`horizon_rule_state(...)` answer the ratified rule's two thresholds.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE (R3)
---------------------------------------------------
The row asks for the delay to be computed. Three things are built that no
reading of the row requires, each because the research or a measurement said
the plain computation would mislead:

1. **A BOUND, not a point estimate, decides.** "Measured under about 5
   minutes" is read as: the distribution-free 95% UPPER bound on the 90th
   percentile is under 300 s (Wilks 1941, by order statistics — valid for any
   continuous distribution). A point median from four fills would call the
   estate fast on luck; `scripts/mc_f63_execution_delay.py` measures how often.
2. **An order that did not fill is evidence, not a dropped row.** Lo,
   MacKinlay & Zhang (2002) show that executions read only from orders that
   completed are "very poor proxies" for real execution times. An unfilled or
   still-open order is RIGHT-CENSORED here: it counts as infinitely slow for
   the upper bound and at its censoring time for the lower bound. Both bounds
   stay valid; neither flatters the estate.
3. **The delay's PRICE is read beside its DURATION.** Perold (1988) prices a
   delay by the move between the decision price and the fill; Frazzini, Israel
   & Moskowitz assume that move averages to zero. Which is true for these
   strategies is measured (`drift_bps`), and decides nothing yet.

PROVENANCE (R1)
---------------
* `FAST_S = 300`, `SLOW_S = 900` — the ratified rule's own words, "about 5
  minutes" and "15 minutes or more" (addendum 665, 2026-10-09).
* `FAST_QUANTILE = 0.90`, `SLOW_QUANTILE = 0.50` — the threshold derivation
  named "median and p90 per venue" (`artifacts/data_thresholds_2026-10-09/
  data_thresholds.md` §3.3). Which quantile gates which claim was chosen a
  priori by the harm of each error: calling the estate FAST when it is not
  judges a sub-hour edge it cannot catch, so FAST needs nearly every fill fast
  (p90); calling it SLOW only parks a cell, so SLOW needs the typical fill
  slow (median). Break-tested in `scripts/mc_f63_execution_delay.py`.
* `CONFIDENCE = 0.95` — chosen a priori, the estate's usual one-sided 5%.
* Order-statistic bounds — Wilks (1941), via Pál & Makai (2004), grade A.
  With no censoring the upper bound on p90 needs n >= 29 fills (0.9^29 <
  0.05), and the lower bound on the median needs n >= 5 (0.5^5 < 0.05).

CLOCKS — STATED, NOT ASSUMED
----------------------------
The headline delay is BAR CLOSE to FILL. On Kraken both ends are the venue's
own clock (the OHLC bar's stamp and the order's `closetm`), so no skew enters
it. Every segment that mixes OUR clock with the venue's (decision to fill) is
corrected by the skew `venue_guard.ClockCheck` measured at the intent, and is
flagged `skew_unmeasured` when none was. A decision with no bar-close stamp
(the live tick path today) still gives decision-to-fill, which is a LOWER
bound on bar-close-to-fill, so it may help prove the estate SLOW and can never
help prove it FAST.

DETERMINISM: nothing here reads a clock. `as_of` is threaded by the caller.
Related, not duplicated: `connectors/venue_telemetry.delay_bars` measures the
same quantity in BARS from a venue fill history the journal never saw, through
the AMOS1 tag's second-resolution signal time.
"""
from __future__ import annotations

import math
from functools import lru_cache
from dataclasses import dataclass, field
from statistics import median
from typing import Dict, Iterable, List, Mapping, Optional, Tuple

ENTRY = "ENTRY"
EXIT = "EXIT"
PATHS = (ENTRY, EXIT)

#: The ratified rule's "about 5 minutes" (addendum 665, 2026-10-09).
FAST_S = 300.0
#: The ratified rule's "15 minutes or more" (addendum 665, 2026-10-09).
SLOW_S = 900.0
#: See PROVENANCE: p90 gates FAST, the median gates SLOW.
FAST_QUANTILE = 0.90
SLOW_QUANTILE = 0.50
#: One-sided, chosen a priori.
CONFIDENCE = 0.95

# ---- per-threshold answers ---------------------------------------------------
YES = "YES"                  # the bound proves the delay is under the line
NO = "NO"                    # the bound proves the delay is at or over it
UNDECIDED = "UNDECIDED"      # enough data for a bound, neither proven
UNMEASURED = "UNMEASURED"    # too few observations for any bound

# ---- per-venue states for the ratified rule ------------------------------------
FAST = "FAST"
SLOW = "SLOW"
BETWEEN = "BETWEEN"
HORIZON_RULE_APPLIES = "HORIZON_RULE_APPLIES"
WAITS_ON_EXECUTION = "WAITS_ON_EXECUTION"
#: Self-resolved (R-F63-2), RATIFIED 2026-10-12 (addendum 683): between 5 and
#: 15 minutes the ruled text
#: is silent. The threshold derivation's pre-registered sweep found finer data
#: helps no cell once the delay is 5 minutes or more ("λ >= 5: never", §3.2),
#: so such a cell neither waits on finer data nor on execution: it is judged at
#: the measured delay, which is the retention ruling's own fallback wording.
JUDGED_AT_MEASURED_DELAY = "JUDGED_AT_MEASURED_DELAY"


class ExecutionDelayMisuse(Exception):
    pass


# ---------------------------------------------------------------------- bounds

#: Up to this n the CDF is summed exactly as before (bit-identical results);
#: above it `math.comb(n, i) * p ** i` overflows a float (found 2026-11-10 by
#: F131's scheduler gate at n of a few thousand ticks), so terms are summed in
#: log space. R1: 1000 is chosen a priori, below the first n (about 1,030 at
#: p = 0.9) where the exact form raises.
EXACT_MAX_N = 1000


def _log_term(i: int, n: int, lp: float, lq: float) -> float:
    return (math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
            + i * lp + (n - i) * lq)


def _binom_cdf(k: int, n: int, p: float) -> float:
    """P(Binomial(n, p) <= k): exactly for n <= EXACT_MAX_N, in log space above."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if n <= EXACT_MAX_N:
        return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
    lp, lq = math.log(p), math.log1p(-p)
    return min(1.0, math.fsum(math.exp(_log_term(i, n, lp, lq)) for i in range(k + 1)))


def _first_rank(n: int, p: float, test) -> Optional[int]:
    """Walk k = 1..n with the running P(Bin(n, p) <= k-1), O(n), for large n;
    the first k for which `test(cdf)` holds."""
    lp, lq = math.log(p), math.log1p(-p)
    acc = 0.0
    for k in range(1, n + 1):
        acc = min(1.0, acc + math.exp(_log_term(k - 1, n, lp, lq)))
        if test(acc):
            return k
    return None


@lru_cache(maxsize=4096)
def upper_bound_rank(n: int, q: float, confidence: float = CONFIDENCE) -> Optional[int]:
    """The smallest rank k (1-based) whose order statistic is a one-sided
    `confidence` UPPER bound on the q-quantile: P(Bin(n, q) <= k-1) >=
    confidence. None when even the sample maximum is not enough."""
    _check_q(q, confidence)
    if n > EXACT_MAX_N:
        return _first_rank(n, q, lambda cdf: cdf >= confidence)
    for k in range(1, n + 1):
        if _binom_cdf(k - 1, n, q) >= confidence:
            return k
    return None


@lru_cache(maxsize=4096)
def lower_bound_rank(n: int, q: float, confidence: float = CONFIDENCE) -> Optional[int]:
    """The largest rank k (1-based) whose order statistic is a one-sided
    `confidence` LOWER bound on the q-quantile: P(Bin(n, q) >= k) >=
    confidence. None when even the sample minimum is not enough."""
    _check_q(q, confidence)
    if n > EXACT_MAX_N:
        # the largest k with 1 - P(<= k-1) >= c is one below the first k with
        # 1 - P(<= k-1) < c, the CDF being non-decreasing in k
        first = _first_rank(n, q, lambda cdf: 1.0 - cdf < confidence)
        if first is None:
            return n
        return first - 1 if first > 1 else None
    for k in range(n, 0, -1):
        if 1.0 - _binom_cdf(k - 1, n, q) >= confidence:
            return k
    return None


def _check_q(q: float, confidence: float) -> None:
    if not 0.0 < q < 1.0 or not 0.5 <= confidence < 1.0:
        raise ExecutionDelayMisuse(f"quantile {q} / confidence {confidence} out of range")


def quantile_upper_bound(sample: Iterable[float], q: float,
                         confidence: float = CONFIDENCE) -> Optional[float]:
    xs = sorted(sample)
    k = upper_bound_rank(len(xs), q, confidence)
    return None if k is None else xs[k - 1]


def quantile_lower_bound(sample: Iterable[float], q: float,
                         confidence: float = CONFIDENCE) -> Optional[float]:
    xs = sorted(sample)
    k = lower_bound_rank(len(xs), q, confidence)
    return None if k is None else xs[k - 1]


# ------------------------------------------------------------------------ legs

@dataclass
class Leg:
    """One order's timeline. Times are epoch seconds; `fill_s` is on the
    venue's clock, every other stamp on ours unless named."""

    client_order_id: str
    venue: str
    path: str
    bar_close_s: Optional[float] = None       # the bar the decision acted on
    decision_s: Optional[float] = None        # the decision's origin time
    intent_s: Optional[float] = None          # our clock, written before the send
    ack_s: Optional[float] = None             # our clock, the venue's answer
    fill_s: Optional[float] = None            # the venue's own fill stamp
    end_s: Optional[float] = None             # ended unfilled, our clock
    skew_s: Optional[float] = None            # local minus venue, at the intent
    decision_price: Optional[float] = None
    fill_price: Optional[float] = None
    side: str = "BUY"
    venue_order_id: Optional[str] = None
    #: A fill the journal holds with no usable venue time (IBKR's sync status
    #: carries none). FILLED, so never censored; UNTIMED, so it can only ever
    #: count as slow for the upper bound and adds nothing to the lower.
    fill_untimed: bool = False
    notes: List[str] = field(default_factory=list)

    @property
    def filled(self) -> bool:
        return self.fill_s is not None or self.fill_untimed

    def fill_local_s(self) -> Optional[float]:
        """The fill on OUR clock: venue time plus the measured skew."""
        if self.fill_s is None:
            return None
        return self.fill_s + (self.skew_s or 0.0)

    def bar_close_to_fill_s(self) -> Optional[float]:
        """The ratified quantity. Both ends on the venue's clock."""
        if self.fill_s is None or self.bar_close_s is None:
            return None
        return self.fill_s - self.bar_close_s

    def decision_to_fill_s(self) -> Optional[float]:
        if self.fill_s is None or self.decision_s is None:
            return None
        return self.fill_local_s() - self.decision_s

    def round_trip_ms(self) -> Optional[float]:
        if self.intent_s is None or self.ack_s is None:
            return None
        return 1000.0 * (self.ack_s - self.intent_s)

    def drift_bps(self) -> Optional[float]:
        """Perold's delay component: the fill against the decision price, in
        bps, signed so that a positive figure is a COST to the order."""
        if not self.decision_price or not self.fill_price:
            return None
        sign = 1.0 if self.side.upper() == "BUY" else -1.0
        return sign * (self.fill_price / self.decision_price - 1.0) * 1e4


def _num(v) -> Optional[float]:
    try:
        return None if v is None or v == "" else float(v)
    except (TypeError, ValueError):
        return None


def _bar_start(r: Mapping) -> Optional[float]:
    """Where the delay starts: the time the decision price is FROM where the
    intent records one (F14 / CL-979, R-CL979-1 (o1r): `price_from`, None when
    its clock is unmeasured, which counts the order as decision-to-fill only),
    else the ruled close it is filed under (`bar_close`), as before."""
    if "price_from" in r:
        return _num(r.get("price_from"))
    return _num(r.get("bar_close"))


def legs_from_journal(rows: Iterable[Mapping]) -> List[Leg]:
    """One Leg per SUBMIT_INTENT, joined by client id and venue order id.

    A FILL joins by `venue_order_id` (what the venue's status carries) or by
    `client_order_id`; the FIRST fill for an order is its fill — a later
    re-read of the same order is not a second fill.
    """
    legs: Dict[str, Leg] = {}
    by_venue_id: Dict[str, str] = {}
    pending: List[Mapping] = []
    for r in rows:
        kind = r.get("kind")
        cid = r.get("client_order_id")
        if kind == "SUBMIT_INTENT" and cid:
            if cid in legs:
                legs[cid].notes.append("duplicate intent row ignored")
                continue
            legs[cid] = Leg(
                client_order_id=str(cid), venue=str(r.get("venue") or "UNSTATED"),
                path=str(r.get("path") or ENTRY), side=str(r.get("side") or "BUY"),
                bar_close_s=_bar_start(r), decision_s=_num(r.get("ts_origin")),
                intent_s=_num(r.get("ts_observed")), skew_s=_num(r.get("clock_skew_s")),
                decision_price=_num(r.get("decision_price")))
            if legs[cid].skew_s is None:
                legs[cid].notes.append("skew_unmeasured")
            if "price_from" in r and _num(r.get("price_from")) is None:
                legs[cid].notes.append(f"price_clock {r.get('price_clock')}: "
                                       "decision-to-fill only")
        elif kind in ("SUBMIT_ACK", "RESOLVED_ADOPTED") and cid in legs:
            vid = r.get("venue_order_id")
            if vid:
                legs[cid].venue_order_id = str(vid)
                by_venue_id[str(vid)] = cid
            if kind == "SUBMIT_ACK" and legs[cid].ack_s is None:
                legs[cid].ack_s = _num(r.get("ts_observed"))
        elif kind in ("FILL", "ORDER_STATUS"):
            pending.append(r)
        elif kind in ("SUBMIT_REFUSED", "RESOLVED_ABSENT") and cid in legs:
            # Nothing exists at the venue: not an execution, not a delay.
            legs[cid].notes.append(f"no order ({kind})")
            legs[cid].end_s = legs[cid].end_s or _num(r.get("ts_observed"))
    for r in pending:
        cid = r.get("client_order_id") or by_venue_id.get(str(r.get("venue_order_id")))
        leg = legs.get(cid) if cid else None
        if leg is None:
            continue
        if r.get("kind") == "FILL":
            if not leg.filled:
                leg.fill_s = _num(r.get("ts_origin"))
                leg.fill_untimed = leg.fill_s is None
                leg.fill_price = _num(r.get("price"))
                if leg.fill_untimed:
                    leg.notes.append("fill time not on record")
            else:
                leg.notes.append("later fill row ignored (first fill is the fill)")
        elif not leg.filled and leg.end_s is None:
            leg.end_s = _num(r.get("ts_observed"))
    return [l for l in legs.values() if not any(n.startswith("no order") for n in l.notes)]


# ------------------------------------------------------------------- summaries

@dataclass(frozen=True)
class DelaySummary:
    venue: str
    path: str
    n_orders: int
    n_filled: int
    n_censored: int           # ended unfilled, or still open at as_of
    n_lower_only: int         # filled, no bar close: decision-to-fill only
    median_s: Optional[float]
    p90_s: Optional[float]
    p90_upper_s: Optional[float]     # 95% upper bound, censored counted slow
    median_lower_s: Optional[float]  # 95% lower bound, censored at censor time
    round_trip_p50_ms: Optional[float]
    drift_bps_median: Optional[float]
    drift_n: int
    fast: str                 # within(FAST_S)
    slow: str                 # at-or-over(SLOW_S)
    state: str                # FAST / SLOW / BETWEEN / UNMEASURED

    def as_dict(self) -> dict:
        return dict(self.__dict__)


def _point_quantile(xs: List[float], q: float) -> Optional[float]:
    if not xs:
        return None
    s = sorted(xs)
    return s[min(len(s) - 1, max(0, math.ceil(q * len(s)) - 1))]


#: The window `report` reads by default. R1 — chosen a priori, and the reason
#: is measured: Wilks' bound assumes the delays are drawn from ONE
#: distribution, so a venue or loop that got slower recently is averaged away
#: by its own fast history (`scripts/mc_f63_execution_delay.py`, world
#: J_degrade). Thirty days is long enough to hold the 29 orders a FAST reading
#: needs at one order a day, short enough that a month-old cadence change
#: leaves it. A shorter window is never wrong, only slower to prove FAST.
WINDOW_DAYS = 30


def summarise(legs: Iterable[Leg], *, as_of_s: float,
              since_s: Optional[float] = None) -> Dict[Tuple[str, str], DelaySummary]:
    """Per (venue, path). `as_of_s` censors an order still open at that time;
    it is the caller's, never a clock read here. `since_s` keeps only orders
    decided at or after it (see WINDOW_DAYS)."""
    groups: Dict[Tuple[str, str], List[Leg]] = {}
    for leg in legs:
        if since_s is not None:
            t = leg.decision_s if leg.decision_s is not None else leg.intent_s
            if t is None or t < since_s:
                continue
        groups.setdefault((leg.venue, leg.path), []).append(leg)
    out = {}
    for key, ls in sorted(groups.items()):
        exact, upper_side, lower_side = [], [], []
        n_cens = n_lower = 0
        for leg in ls:
            d = leg.bar_close_to_fill_s()
            if d is not None:
                exact.append(d)
                upper_side.append(d)
                lower_side.append(d)
                continue
            start = leg.bar_close_s if leg.bar_close_s is not None else leg.decision_s
            if leg.filled:
                # No bar close: decision-to-fill is a LOWER bound on the delay.
                n_lower += 1
                low = leg.decision_to_fill_s()
                upper_side.append(math.inf)
                if low is not None:
                    lower_side.append(max(0.0, low))
                continue
            # Unfilled: right-censored at its end (or at as_of if still open).
            n_cens += 1
            upper_side.append(math.inf)
            stop = leg.end_s if leg.end_s is not None else as_of_s
            if start is not None and stop is not None:
                lower_side.append(max(0.0, stop - start))
        p90_up = quantile_upper_bound(upper_side, FAST_QUANTILE) if upper_side else None
        med_lo = quantile_lower_bound(lower_side, SLOW_QUANTILE) if lower_side else None
        fast = _within(p90_up, med_lo, FAST_S, len(upper_side))
        slow = _over(med_lo, p90_up, SLOW_S, len(lower_side))
        rts = [r for r in (l.round_trip_ms() for l in ls) if r is not None]
        drifts = [d for d in (l.drift_bps() for l in ls if l.filled) if d is not None]
        out[key] = DelaySummary(
            venue=key[0], path=key[1], n_orders=len(ls), n_filled=len(exact) + n_lower,
            n_censored=n_cens, n_lower_only=n_lower,
            median_s=_point_quantile(exact, 0.5), p90_s=_point_quantile(exact, 0.9),
            p90_upper_s=None if p90_up in (None, math.inf) else p90_up,
            median_lower_s=med_lo,
            round_trip_p50_ms=median(rts) if rts else None,
            drift_bps_median=median(drifts) if drifts else None, drift_n=len(drifts),
            fast=fast, slow=slow, state=_state(fast, slow))
    return out


def _within(p90_up, med_lo, line, n) -> str:
    if p90_up is not None and p90_up < line:
        return YES
    if med_lo is not None and med_lo >= line:
        return NO
    return UNMEASURED if p90_up is None else UNDECIDED


def _over(med_lo, p90_up, line, n) -> str:
    if med_lo is not None and med_lo >= line:
        return YES
    if p90_up is not None and p90_up < line:
        return NO
    return UNMEASURED if med_lo is None else UNDECIDED


def _state(fast: str, slow: str) -> str:
    if fast == YES:
        return FAST
    if slow == YES:
        return SLOW
    if fast == UNMEASURED and slow == UNMEASURED:
        return UNMEASURED
    return BETWEEN


def horizon_rule_state(summaries: Mapping[Tuple[str, str], DelaySummary],
                       venue: str) -> dict:
    """The ratified rule, for one venue. A sub-hour edge needs BOTH legs in
    time — the derivation's d/H cost applies to each execution (§3.1) — so the
    slower leg decides, and an unmeasured leg is not a fast one.

    Self-resolved (R-F63-3), RATIFIED 2026-10-12 (addendum 683): both legs
    are required. Today the
    live path sends no exit (`live_bot.sync_order_into_lifecycle`: *"it cannot
    arise while LiveBot submits no exit"*), so EXIT is UNMEASURED by
    construction and the rule reads WAITS_ON_EXECUTION until an exit path
    exists — stated, never hidden.
    """
    states = {p: (summaries[(venue, p)].state if (venue, p) in summaries else UNMEASURED)
              for p in PATHS}
    if any(s in (SLOW, UNMEASURED) for s in states.values()):
        verdict = WAITS_ON_EXECUTION
    elif all(s == FAST for s in states.values()):
        verdict = HORIZON_RULE_APPLIES
    else:
        verdict = JUDGED_AT_MEASURED_DELAY
    return {"venue": venue, "legs": states, "verdict": verdict,
            "reason": {p: (f"no {p.lower()} order on the journal" if (venue, p) not in summaries
                           else f"{summaries[(venue, p)].n_filled} filled, "
                                f"{summaries[(venue, p)].n_censored} censored")
                       for p in PATHS}}


def report(rows: Iterable[Mapping], *, as_of_s: float,
           venues: Iterable[str] = ("kraken", "ibkr"),
           window_days: Optional[float] = WINDOW_DAYS) -> dict:
    """The whole reading, for a script or a nightly receipt."""
    legs = legs_from_journal(rows)
    since = None if window_days is None else as_of_s - 86400.0 * window_days
    summ = summarise(legs, as_of_s=as_of_s, since_s=since)
    return {
        "as_of_s": as_of_s, "n_legs": len(legs), "window_days": window_days,
        "summaries": {f"{v}/{p}": s.as_dict() for (v, p), s in summ.items()},
        "horizon_rule": {v: horizon_rule_state(summ, v)
                         for v in sorted(set(venues) | {v for v, _ in summ})},
        "thresholds": {"fast_s": FAST_S, "slow_s": SLOW_S,
                       "fast_quantile": FAST_QUANTILE, "slow_quantile": SLOW_QUANTILE,
                       "confidence": CONFIDENCE},
    }


# --------------------------------------------------------- the reading, on read
#
# F235 / CL-869. THE GAP: `data/live/execution_delay.json` was written only by
# `scripts/measure_execution_delay.py` run by hand, and every decision reader
# (the creation judge, T2's (f) and (g), the paper twin, the convention
# re-check, the bound re-judge) trusted it with no age check, so the first
# measured delay would reach none of them until a session ran the script.
#
# WHAT THIS DOES: `reading` derives the record from the order-event journal AT
# READ TIME, through `report`, the one computation the script also runs. No
# stored snapshot is decided on, so there is nothing to go stale and no loop
# whose death would freeze it (design B of research/R-CL869-delay-on-read.md;
# a refresh loop, design A, fails silently when the loop stops, and a maximum
# age, design C, would be a new number no source grounds). It is memoised on
# the journal's (size, mtime_ns) and the reading day, so a new journal row is
# seen at the next read and an unchanged journal costs one stat.
#
# WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE (R3): every reader agrees with
# every other reader reading the same journal on the same day, because they
# share one computation; the stored file stays a hand-run RECEIPT that decides
# nothing; and a reader handed no day still reads the journal as it stands,
# dated by the journal's own newest stamp, never by a clock.

JOURNAL_NAME = "order_events.jsonl"
#: The operator's Kraken probe records (venue side only), relative to the repo.
PROBES = ("data/tester/probe_sell_leg.json", "data/tester/probe2_sell_leg.json")
DERIVED_BASIS = ("derived on read from the order-event journal "
                 "(runtime/execution_delay.reading, CL-869)")

_READING_MEMO: Dict[tuple, dict] = {}


def venue_side_probes(repo_root) -> list:
    """Kraken's own `opentm` (placed) and `closetm` (closed) for each probe
    order on record: the VENUE's accept-to-fill time. Our send time is on no
    record for these orders, so this is not our delay."""
    import json
    import os
    out = []
    for rel in PROBES:
        p = os.path.join(str(repo_root), rel)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as fh:
            doc = json.load(fh)
        for v in doc.values():
            if isinstance(v, dict) and "opentm" in v and "closetm" in v:
                out.append({"file": rel, "ordertype": (v.get("descr") or {}).get("ordertype"),
                            "accept_to_fill_s": round(float(v["closetm"]) - float(v["opentm"]), 6)})
    return out


def day_end_s(day: str) -> float:
    """The end of UTC day `day` ('YYYY-MM-DD'): the script's censoring instant."""
    import calendar
    import time
    return calendar.timegm(time.strptime(str(day), "%Y-%m-%d")) + 86400.0


def _newest_day(rows) -> Optional[str]:
    import datetime as _dt
    ts = [t for t in (_num(r.get("ts_observed")) for r in rows) if t is not None]
    if not ts:
        return None
    return _dt.datetime.fromtimestamp(max(ts), _dt.timezone.utc).strftime("%Y-%m-%d")


def _stat(path) -> Optional[tuple]:
    import os
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_size, st.st_mtime_ns)


def reading(live_dir, *, as_of: Optional[str] = None,
            window_days: Optional[float] = WINDOW_DAYS, journal=None) -> dict:
    """The execution-delay record as of `as_of` ('YYYY-MM-DD', the reader's
    day, threaded: no clock is read), derived from the journal now.

    `live_dir` is the folder holding the live stores (`<root>/data/live`); the
    journal is `live_dir/order_events.jsonl` unless `journal` names another.
    With `as_of` None the reading is dated by the journal's newest stamp, so a
    reader that has no day still reads every row on the journal. The shape is
    the script's record (`report` plus as_of, journal and venue_side_probes),
    plus `source`. A fresh copy every call: a reader may not alter another's."""
    import copy
    import os
    from adaptive_apex.runtime import order_event_log as oel
    live_dir = os.path.abspath(str(live_dir))
    jpath = os.path.abspath(str(journal)) if journal is not None else os.path.join(
        live_dir, JOURNAL_NAME)
    repo_root = os.path.dirname(os.path.dirname(live_dir))
    probe_stats = tuple(_stat(os.path.join(repo_root, p)) for p in PROBES)
    key = (jpath, _stat(jpath), as_of, window_days, repo_root, probe_stats)
    hit = _READING_MEMO.get(key)
    if hit is not None:
        return copy.deepcopy(hit)
    read = oel.read(jpath)
    day = as_of if as_of is not None else _newest_day(read.rows)
    if day is not None:
        rep = report(read.rows, as_of_s=day_end_s(day), window_days=window_days)
    else:
        # no day and no stamped row: nothing to censor and no window to place
        rep = report(read.rows, as_of_s=math.inf, window_days=None)
    rep["as_of"] = day if day is not None else "journal holds no stamped row"
    rep["journal"] = {"path": os.path.relpath(jpath, repo_root) if os.path.splitdrive(jpath)[0]
                      == os.path.splitdrive(repo_root)[0] else jpath,
                      "exists": os.path.exists(jpath), "rows": len(read.rows),
                      "torn_tail": read.torn_tail, "corrupt_lines": read.corrupt_lines}
    rep["venue_side_probes"] = venue_side_probes(repo_root)
    rep["source"] = DERIVED_BASIS
    if len(_READING_MEMO) > 256:
        _READING_MEMO.clear()
    _READING_MEMO[key] = rep
    return copy.deepcopy(rep)
