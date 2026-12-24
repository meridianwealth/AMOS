r"""The three §42 instruments Hussain ratified on 2026-11-16: S1-1, S1-5 and S1-6 (F53 / CL-746).

Research: `research/R-F53-cl740-745-746-747.md` §C. Read by `health/milestone_score.py` only.

THE GAP, NAMED BEFORE THE BUILD (R3)
====================================
`milestone_score` read measures 1, 5 and 6 NO_INSTRUMENT whatever the stores held, under a docstring
saying no §42 instrument exists. Since 2026-11-16 each has a ruled definition, comparator, threshold and
negative case (ledger notes 334496a8, e58697b6, 45e874a0, a3de973a, 3aba9aa8, 513b23c6). In their absence
Stage-1 exit could not be reached however the book performed.

THE RULED CRITERIA (verbatim basis in the notes named)
=====================================================
S1-1 value proposition (334496a8, e58697b6): the NET return of the estate-assisted paper book over a
    pre-registered window of 63 periods, against no-action (cash) and equal-weight buy-and-hold of the
    same instruments; MET when the lower 95% bound of net excess return over the better of the two is
    above 0. Negative case: a book identical to the baseline reads NOT_MET.
S1-5 user reliance (45e874a0, a3de973a): in each of his three decision classes (capital, adoption,
    rulings), at least 80% of the estate's recommendations acted on without override, and his median
    time to decide at most 2 days, over the same 63-period window as S1-1; it activates once S1-1 has one
    window. Negative case: every recommendation overridden reads NOT_MET.
S1-6 continuation economics (3aba9aa8, 513b23c6): monthly, the lower bound of S1-1's improvement over the
    better comparator, at the deployed capital, must exceed the full running cost: GBP 100 a month (EODHD),
    hours at rate 0, a DATED input (`config/s42_running_cost.yaml`), never a constant. Negative case: a
    zero-edge book reads NOT_MET at any cost.

ENGINEERING'S CHOICES, PROVISIONAL (note §C, P1-P5; for Hussain's confirm through amos-assistant)
==============================================================================================
P1  Windows are consecutive, non-overlapping blocks of 63 book dates, the first starting at the first book
    date AFTER `WINDOW_START_AFTER` (the ruling day), so no window holds an outcome seen before the
    criterion was set.
P2  lower = mean - Z_95 * sd / sqrt(n) over the per-date excess series, ZERO days kept (a tie is a
    measurement; `evidence_sizing` drops them because there a flat step is inactivity). Z_95 is
    `evidence_sizing`'s own G6-2 z. Its coverage at n=63 is simulated: `scripts/mc_cl746.py`.
P3  Hold legs stay in the book; the comparator is built PER LEG (each leg's own instruments, held), so a
    HOLD-* leg's excess is exactly zero and cannot move the bound's sign. Void legs are excluded through
    `testing/forward_holds.voided`, the void list's owner.
P4  S1-5 is per class and non-compensatory, read as a bound: LOW = ACCEPT / all, HIGH = (ACCEPT + UNREAD)
    / all (`earned_authority.answer_kind`). An UNREAD answer never counts as an accept for MET.
P5  S1-6 reads the VENUE book's GBP equity (money placed), never the sized `deployed_gbp`.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE
============================================
The better comparator is chosen over the WHOLE window (never per date, which would reward hindsight). A
window is reported with its dates and both comparators' means, so a NOT_MET says by how much. S1-5's
decision time is read only from a dated ASK record (`ASKS_REL`, written by `record_ask`): the register's
dates date a fault, not an ask, and are never used as a stand-in.

DETERMINISM: no clock (`run_on` and every date are threaded), no randomness. Pure except `record_ask` and
the two small file readers, whose paths are passed in.
"""
from __future__ import annotations

import json
import math
import os
import statistics
from dataclasses import dataclass
from datetime import date
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple
from adaptive_apex.governance.locked_append import open_append

#: 334496a8: "a pre-registered window of 63 periods (the g3 horizon S1-2 uses)". RULED.
WINDOW = 63
#: P1 (provisional): the ruling's own day; the first window starts after it.
WINDOW_START_AFTER = "2026-11-16"
#: a3de973a: "at least 80% ... acted on without override, and his median time to decide is at most 2
#: days". RULED.
RELIANCE_SHARE = 0.80
RELIANCE_MEDIAN_DAYS = 2.0
#: 45e874a0: his three decision classes. RULED.
CLASSES = ("capital", "adoption", "rulings")

COST_REL = os.path.join("config", "s42_running_cost.yaml")
ASKS_REL = os.path.join("data", "health", "s42_asks.jsonl")

MET, NOT_MET, UNMEASURED = "MET", "NOT_MET", "UNMEASURED"


def _z95() -> float:
    from adaptive_apex.testing.evidence_sizing import Z_95
    return Z_95


# ------------------------------------------------------------------ S1-1 --

@dataclass(frozen=True)
class Window:
    start: str
    end: str
    n: int
    book_mean: float
    cash_mean: float
    hold_mean: float
    better: str                  #: "cash" or "buy-and-hold": the higher mean over the WHOLE window
    excess_mean: float
    excess_sd: float
    lower: float                 #: P2's lower 95% bound on the mean excess per period
    months: float                #: calendar months the window's n returns cover: (end - start) x n / (n - 1) / 30.4375 days

    @property
    def met(self) -> bool:
        return self.lower > 0.0


def leg_comparator_returns(bar_dates: Sequence[str],
                           closes: Sequence[Mapping[str, float]]) -> Dict[str, float]:
    """Equal-weight buy-and-hold of the leg's own instruments, over EACH of the leg's own bar intervals.

    `bar_dates` is the leg's equity path's dates (`forward_exposure.bar_path`), so the return dated d whose
    previous bar was p is matched by each instrument's close(<= d) / close(<= p) - 1 on its own series. An
    instrument with no close on or before p, or on or before d, leaves that date out of the comparator for
    this leg (never a zero: R4 clause (c)).

    F357 / CL-1503 (R-CL1503-1, PROVISIONAL, research/R-F357-book-input-records.md, O3' with O4'): the close
    on or before d counts only when it is dated AFTER p, inside the leg's own bar interval. Before this a
    comparator whose feed stopped carried its last close forward with no age limit and read a measured 0 while
    the leg kept marking, so a hold leg's own drift read as excess (the gate's planted books: up to 0.00128 a
    period where a hold reads 0). A stale close now leaves the date out, as a missing one does, so `book_gaps`
    records it and the window is refused by name (CL-1337). The bound is the leg's own bar calendar: no age in
    days is introduced. The first bar has no previous bar, so its close is taken as dated (one interval per
    leg, a stated limit). `stale_comparator_dates` names the dates and the close each carried."""
    out: Dict[str, float] = {}
    if not closes:
        return out
    keys = [sorted(c) for c in closes]
    dates = list(bar_dates)
    prev = None
    for d in dates:
        if prev is not None:
            rs = []
            for c, ks in zip(closes, keys):
                a, b = _close_on_or_before(c, ks, prev), _close_on_or_before(c, ks, d)
                if a is None or b is None or a <= 0 or _close_date(ks, d) <= prev:
                    rs = None
                    break
                rs.append(b / a - 1.0)
            if rs:
                out[d] = sum(rs) / len(rs)
        prev = d
    return out


def stale_comparator_dates(bar_dates: Sequence[str],
                           closes: Sequence[Mapping[str, float]]) -> Dict[str, str]:
    """{bar date d: the date of the close it would have carried} for every leg return date whose comparator close
    on or before d is dated on or before the leg's previous bar (F357 / CL-1503, R-CL1503-1 PROVISIONAL). A
    date with NO close at all is not stale (it is missing, CL-1337) and is not listed here."""
    out: Dict[str, str] = {}
    keys = [sorted(c) for c in closes or ()]
    prev = None
    for d in bar_dates:
        if prev is not None:
            for ks in keys:
                kd = _close_date(ks, d)
                if kd and kd <= prev:
                    out[d] = kd
                    break
        prev = d
    return out


def _close_date(ks: Sequence[str], d: str) -> str:
    """The key of the newest close dated on or before d, '' when there is none."""
    import bisect
    i = bisect.bisect_right(ks, d)
    return ks[i - 1] if i else ""


def _close_on_or_before(c: Mapping[str, float], ks: Sequence[str], d: str) -> Optional[float]:
    import bisect
    i = bisect.bisect_right(ks, d)
    return float(c[ks[i - 1]]) if i else None


def book_series(legs: Mapping[str, Sequence[Tuple[str, float]]],
                comparators: Mapping[str, Mapping[str, float]],
                *, start_after: str = WINDOW_START_AFTER) -> List[Tuple[str, float, float]]:
    """(date, book return, buy-and-hold return), equal weight over the legs that have BOTH a return and a
    comparator return that date, dates strictly after `start_after`. A leg's date without a comparator (an
    instrument with no close) is not in the book on that date either: the two sides always hold the same
    legs."""
    by_date: Dict[str, List[Tuple[float, float]]] = {}
    for sid, rets in legs.items():
        comp = comparators.get(sid) or {}
        for d, r in rets:
            if d > start_after and d in comp:
                by_date.setdefault(d, []).append((r, comp[d]))
    return [(d, sum(a for a, _ in v) / len(v), sum(b for _, b in v) / len(v))
            for d, v in sorted(by_date.items())]


def book_gaps(legs: Mapping[str, Sequence[Tuple[str, float]]],
              comparators: Mapping[str, Mapping[str, float]],
              *, start_after: str = WINDOW_START_AFTER) -> Dict[str, List[str]]:
    """{date: [leg ids]} for every leg-date `book_series` leaves out: the leg carries a return that date and its
    comparator does not. F53 / CL-1337 (2026-12-22, A1): the drop was the design ("the two sides always hold the
    same legs") but nothing recorded it, so a losing leg whose comparator was missing left the book and the
    survivors were judged as the whole book. This is the record; the scorer refuses a window it touches."""
    out: Dict[str, List[str]] = {}
    for sid, rets in legs.items():
        comp = comparators.get(sid) or {}
        for d, _ in rets:
            if d > start_after and d not in comp:
                out.setdefault(d, []).append(sid)
    return {d: sorted(v) for d, v in sorted(out.items())}


def screen_leg(rets: Sequence[Tuple[str, float]], comp: Mapping[str, float],
               bad_dates) -> Tuple[List[Tuple[str, float]], Dict[str, float], List[str]]:
    """F18 / CL-1128, R-CL1112-1 (BUILT PROVISIONALLY under ledger note 0766b79b, Hussain reviews
    after): the leg's returns and comparator returns with every date whose return touches a screened
    bar removed from BOTH, and the dates removed. A bar d is touched by the return dated d and by the
    leg's NEXT return (which starts from d), so both leave; the comparator loses exactly the same dates,
    so the two sides always hold the same legs (P3). This removes data errors the policy's own
    `data_errors` section governs; it never trims P&L (`evaluation.winsorize_pnl` stays false) and the
    bound's ruled form is unchanged. `bad_dates` comes from `series/print_repair.screened_dates`."""
    bad = {str(d)[:10] for d in (bad_dates or ())}
    if not bad:
        return list(rets), dict(comp), []
    drop = set()
    dates = [d for d, _ in rets]
    for i, d in enumerate(dates):
        if d[:10] in bad:
            drop.add(d)
            if i + 1 < len(dates):
                drop.add(dates[i + 1])
    kept = [(d, r) for d, r in rets if d not in drop]
    return kept, {d: v for d, v in comp.items() if d not in drop}, sorted(drop)


def windows(series: Sequence[Tuple[str, float, float]], *, size: int = WINDOW) -> List[Window]:
    """Every COMPLETE window, oldest first (P1). A partial tail is not a window."""
    out = []
    for k in range(len(series) // size):
        blk = series[k * size:(k + 1) * size]
        book = [b for _, b, _ in blk]
        hold = [h for _, _, h in blk]
        bm, hm = statistics.fmean(book), statistics.fmean(hold)
        better = "buy-and-hold" if hm > 0.0 else "cash"
        comp = hold if better == "buy-and-hold" else [0.0] * len(blk)
        ex = [b - c for b, c in zip(book, comp)]
        mean = statistics.fmean(ex)
        sd = statistics.stdev(ex) if len(ex) > 1 else 0.0
        lower = mean - _z95() * sd / math.sqrt(len(ex))
        span = (date.fromisoformat(blk[-1][0][:10]) - date.fromisoformat(blk[0][0][:10])).days
        # F53 / CL-1160 (2026-12-21, A1): n returns span n - 1 date intervals, and each return covers one
        # interval, so the n returns cover span x n / (n - 1) days (was span: periods a month n/(n-1) high).
        cover = max(span, 1) * len(blk) / max(len(blk) - 1, 1)
        out.append(Window(blk[0][0], blk[-1][0], len(blk), bm, 0.0, hm, better, mean, sd, lower,
                          cover / 30.4375))
    return out


#: R-CL1159-1 (BUILT PROVISIONAL 2026-12-22, F53 hand #7 part 2, session A1; research/R-F53-7-stage1-asks.md
#: §3.3 and round 2, §7). OFF by default: S1-1's ruled rule (any complete window's lower 95% bound > 0) stays the
#: verdict until Hussain rules. ON, S1-1 reads the recommended O5h instead: a cumulative test at each of
#: `GS_LOOKS` looks (one per complete window), the t of the mean excess on ALL data so far with a Newey-West
#: long-run sd, MET at the first look whose t exceeds `GS_CRITICAL`, NOT_MET only at the last look.
#: ~~S11_GROUP_SEQUENTIAL = False~~ *(2026-12-22, F53 hand #8, session A10: RULED by Hussain, ledger addendum 1845
#: item (15), "yes": adopt O5h, switched on in place of O0. The window rule stays below as the OFF branch only.)*
S11_GROUP_SEQUENTIAL = True
#: chosen a priori with the recommendation (A10's O5, K = 12 windows of 63 periods: about three years).
GS_LOOKS = 12
#: derived from data: c_O5h, the 95th percentile of the max over 12 looks of the HAC t under the null, calibrated
#: by `scripts/mc_f53_7_round2.py` (artifacts/gate/mc_f53_7_round2_seed20261221.json and _seed7731.json, both
#: 2.3863155126879425); a Pocock-type constant boundary.
GS_CRITICAL = 2.3863155126879425


def nw_sd(xs: Sequence[float]) -> float:
    """The Newey-West long-run sd of `xs` (Bartlett kernel, lag floor(4 (n/100)^(2/9))), exactly the round-2
    gate's `nw_sd` (`scripts/mc_f53_7_round2.py`), so the shipped rule is the simulated one."""
    n = len(xs)
    m = statistics.fmean(xs)
    d = [v - m for v in xs]
    lag = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    s = sum(v * v for v in d) / n
    for j in range(1, lag + 1):
        gj = sum(d[i] * d[i - j] for i in range(j, n)) / n
        s += 2 * (1 - j / (lag + 1)) * gj
    return math.sqrt(max(s, 1e-30))


def group_sequential(series: Sequence[Tuple[str, float, float]], *, size: int = WINDOW, looks: int = GS_LOOKS,
                     critical: float = GS_CRITICAL) -> Tuple[str, str]:
    """(state, detail) under R-CL1159-1's O5h over the book series (date, book, buy-and-hold). At look k the data
    are the first k x `size` periods; the excess is over the better of cash and buy-and-hold on THOSE data (the
    window rule's choice, made cumulatively). MET at the first look whose HAC t exceeds `critical`; NOT_MET when
    look `looks` is reached without; otherwise UNMEASURED with the look and t named."""
    k_avail = min(len(series) // size, looks)
    if k_avail == 0:
        return UNMEASURED, f"O5h: {len(series)} of {size} book dates for its first look"
    t = 0.0
    for k in range(1, k_avail + 1):
        blk = series[:k * size]
        hold = [h for _, _, h in blk]
        comp = hold if statistics.fmean(hold) > 0.0 else [0.0] * len(blk)
        ex = [b - c for (_, b, _), c in zip(blk, comp)]
        t = statistics.fmean(ex) / (nw_sd(ex) / math.sqrt(len(ex)))
        if t > critical:
            return MET, (f"O5h (R-CL1159-1, RULED addendum 1845): look {k} of {looks} ({blk[0][0]}..{blk[-1][0]}), "
                         f"HAC t {t:.3f} > {critical:.4f}")
    st = NOT_MET if k_avail >= looks else UNMEASURED
    return st, (f"O5h (R-CL1159-1, RULED addendum 1845): look {k_avail} of {looks}, HAC t {t:.3f} not above "
                f"{critical:.4f}" + ("" if st == NOT_MET else "; the next look comes with the next window"))


# ------------------------------------------------------------------ S1-5 --

@dataclass(frozen=True)
class Decision:
    klass: str          #: one of CLASSES
    item: str
    decided_on: str
    kind: str           #: earned_authority ACCEPT / CHANGE / UNREAD


@dataclass(frozen=True)
class Reliance:
    state: str
    detail: str
    shares: Dict[str, Tuple[int, float, float]]     #: class -> (n, LOW, HIGH)
    median_days: Optional[float]
    n_timed: int


def reliance(decisions: Sequence[Decision], asks: Mapping[str, str], window: Window) -> Reliance:
    """S1-5 over S1-1's window (P4). MET: every class with decisions has LOW >= 80% AND the median days to
    decide, over decisions with a dated ask, is <= 2. NOT_MET: a class's HIGH < 80%, or a measured median
    > 2. Anything else is UNMEASURED, with what is missing said."""
    from adaptive_apex.governance.earned_authority import ACCEPT, UNREAD
    inside = [d for d in decisions if window.start <= d.decided_on[:10] <= window.end[:10]]
    shares: Dict[str, Tuple[int, float, float]] = {}
    for k in CLASSES:
        ds = [d for d in inside if d.klass == k]
        if ds:
            acc = sum(d.kind == ACCEPT for d in ds)
            unr = sum(d.kind == UNREAD for d in ds)
            shares[k] = (len(ds), acc / len(ds), (acc + unr) / len(ds))
    days = [(date.fromisoformat(d.decided_on[:10]) - date.fromisoformat(asks[d.item][:10])).days
            for d in inside if d.item in asks and asks[d.item][:10] <= d.decided_on[:10]]
    med = float(statistics.median(days)) if days else None
    txt = ", ".join(f"{k} {n} decided, without override {lo:.0%}..{hi:.0%}" for k, (n, lo, hi) in shares.items())
    if not shares:
        return Reliance(UNMEASURED, f"no decision in {window.start}..{window.end}", shares, med, len(days))
    if any(hi < RELIANCE_SHARE for _, _, hi in shares.values()):
        return Reliance(NOT_MET, f"{txt}: a class is below {RELIANCE_SHARE:.0%} however its unread "
                                 "answers read", shares, med, len(days))
    if med is not None and med > RELIANCE_MEDIAN_DAYS:
        return Reliance(NOT_MET, f"{txt}; median {med:g} days to decide over {len(days)} timed, above "
                                 f"{RELIANCE_MEDIAN_DAYS:g}", shares, med, len(days))
    if any(lo < RELIANCE_SHARE for _, lo, _ in shares.values()):
        return Reliance(UNMEASURED, f"{txt}: met only if the unread answers are accepts; a person reads "
                                    "them", shares, med, len(days))
    if med is None:
        return Reliance(UNMEASURED, f"{txt}; no decision carries a dated ask ({ASKS_REL}), so the time to "
                                    "decide is unmeasured", shares, med, 0)
    return Reliance(MET, f"{txt}; median {med:g} days to decide over {len(days)} timed",
                    shares, med, len(days))


def record_ask(root: str, *, item: str, klass: str, asked_on: str, recorded_on: str, by: str,
               witness: Optional[str] = None) -> dict:
    """Append one dated ask (an item put to Hussain with a recommendation) to `ASKS_REL`. Both days are passed
    in, never read from a clock. One record per open (F98).

    R-CL1227-1 (PROVISIONAL, research/R-F53-7-stage1-asks.md §3.6): the row carries the day it was RECORDED.
    An ask dated before its recording is a back-filled record; it is refused unless it names a `witness` (the
    git commit that first carried the ask), which bounds the ask from below, so its time to decide reads long,
    never short. Callers: `tools/record_ask.py` (CL-1124)."""
    if klass not in CLASSES:
        raise ValueError(f"class {klass!r} is not one of {CLASSES}")
    a, r = date.fromisoformat(asked_on[:10]), date.fromisoformat(recorded_on[:10])
    if a > r:
        raise ValueError(f"asked_on {asked_on[:10]} is after recorded_on {recorded_on[:10]}")
    if a < r and not (witness or "").strip():
        raise ValueError(f"ask {item} dated {asked_on[:10]} but recorded {recorded_on[:10]}: a back-filled ask "
                         "needs a witness commit (R-CL1227-1)")
    row = {"item": item, "class": klass, "asked_on": asked_on[:10], "recorded_on": recorded_on[:10], "by": by}
    if witness:
        row["witness"] = witness.strip()
    p = os.path.join(root, ASKS_REL)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    return row


def read_asks(root: str, run_on: str) -> Dict[str, str]:
    """item -> its EARLIEST dated ask on or before `run_on`."""
    p = os.path.join(root, ASKS_REL)
    out: Dict[str, str] = {}
    if not os.path.exists(p):
        return out
    from adaptive_apex.governance import jsonl_rows
    with open(p, encoding="utf-8") as fh:
        raw = list(jsonl_rows.lines(fh, p))
    for r in raw:
        if not str(r).strip():
            continue
        try:
            row = json.loads(r)
        except (ValueError, TypeError):
            continue
        d = str(row.get("asked_on", ""))[:10]
        rec = str(row.get("recorded_on", ""))[:10]
        # R-CL1227-1: a row without its recording day (or recorded after run_on) cannot time a decision.
        if not rec or rec > run_on[:10] or (d < rec and not row.get("witness")):
            continue
        if d and d <= run_on[:10] and row.get("item"):
            out[row["item"]] = min(out.get(row["item"], d), d)
    return out


# ------------------------------------------------------------------ S1-6 --

@dataclass(frozen=True)
class Cost:
    effective: str
    gbp_per_month: float
    hourly_rate_gbp: float
    basis: str


def read_costs(root: str) -> List[Cost]:
    """The dated running-cost rows, oldest first. A row without its basis is refused (R1)."""
    p = os.path.join(root, COST_REL)
    if not os.path.exists(p):
        return []
    import yaml
    doc = yaml.safe_load(open(p, encoding="utf-8")) or {}
    out = []
    for e in doc.get("costs") or []:
        if not e.get("basis"):
            raise ValueError(f"{COST_REL}: {e!r} carries no basis")
        out.append(Cost(str(e["effective"]), float(e["gbp_per_month"]), float(e.get("hourly_rate_gbp", 0.0)),
                        str(e["basis"])))
    return sorted(out, key=lambda c: c.effective)


def cost_on(costs: Sequence[Cost], day: str) -> Optional[Cost]:
    """The cost in force on `day`: the newest row effective on or before it. None before the first."""
    live = [c for c in costs if c.effective <= day[:10]]
    return live[-1] if live else None


@dataclass(frozen=True)
class Continuation:
    state: str
    detail: str
    improvement_low_gbp: Optional[float]
    cost_gbp: Optional[float]


def continuation(window: Window, *, equity_gbp: Optional[float], cost: Optional[Cost]) -> Continuation:
    """S1-6 on S1-1's window (P5). A window whose lower bound is <= 0 reads NOT_MET at ANY cost and ANY
    capital (the ruled negative case). Otherwise the monthly improvement LOW = lower x the window's own
    periods per month x the venue equity, against the month's cost."""
    if window.lower <= 0.0:
        return Continuation(NOT_MET, f"window {window.start}..{window.end}: the lower bound of the excess is "
                                     f"{window.lower:+.5f} per period, so no capital makes the improvement "
                                     "exceed a cost", None, cost.gbp_per_month if cost else None)
    if cost is None:
        return Continuation(UNMEASURED, f"no running cost in force on {window.end} ({COST_REL})", None, None)
    if equity_gbp is None:
        return Continuation(UNMEASURED, "the venue book's GBP equity is unmeasured, so the improvement in "
                                        "pounds at the deployed capital is unmeasured", None,
                            cost.gbp_per_month)
    # F53 / CL-1174 (2026-12-21, A1): an infinite, NaN or negative equity is not a reading.
    if not math.isfinite(equity_gbp) or equity_gbp < 0:
        return Continuation(UNMEASURED, f"the venue equity {equity_gbp!r} is not a usable reading", None,
                            cost.gbp_per_month)
    from adaptive_apex.testing.t1_paper import PAPER_WEIGHT
    per_month = window.n / window.months
    # R-CL1182-1 (PROVISIONAL, research/R-F53-7-stage1-asks.md §3.4): S1-1's window is PAPER, so its excess is
    # priced at T-R8's paper-to-live rate, read from its owner, until a pilot measures the ratio.
    low = window.lower * per_month * equity_gbp * PAPER_WEIGHT
    st = MET if low > cost.gbp_per_month else NOT_MET
    return Continuation(st, f"window {window.start}..{window.end}: improvement LOW GBP {low:,.2f} a month "
                            f"({per_month:.1f} periods a month at GBP {equity_gbp:,.2f}, paper at "
                            f"{PAPER_WEIGHT:g} of live, T-R8) against GBP {cost.gbp_per_month:,.2f} "
                            f"({cost.basis}; agent compute not included, R-CL1219-1)", low, cost.gbp_per_month)
