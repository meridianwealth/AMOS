"""Has the PAPER BOOK gone silent? (F195 / CL-761; sessions A12 then A5, 2026-11-19.)

THE GAP, NAMED BEFORE THE BUILD (R3). The forward engine writes a word for every
strategy on every cycle (`testing/forward_exposure.py`, CL-63): ACTIVE (it saw
bars and traded), QUIET (it saw bars, the rule gave no trade), WAITING, and three
engine FAULTS, STALE, BLOCKED and STUCK. Two things were read by nothing:

  (G1) the fault words. `Q32.C1` checks only that a strategy's newest row CARRIES
       an exposure field; it read GREEN on 2026-10-29 with 34 legs STALE.
  (G2) the book's trading against any rate. A book whose rules had stopped
       trading read QUIET, which is also the word of its normal day.

So a book whose legs were faulted, or whose rules had stopped, read healthy for
as long as the loop kept writing rows.

WHAT THE ROW ASKED, AND WHY THIS IS NOT IT LITERALLY. The row asked for a reading
on "a day with zero paper fills". Measured on the live store, a "no trade today"
alarm fires on 30 of 45 nights: the timing book trades on about two days in five.
The research note `research/R-CL761-silent-paper-book.md` carries the four steps:
every option broken alone on the stores, the sources, the recommendation, and the
pre-registered simulation (`scripts/mc_cl761_paper_book.py`).

WHAT IS NOT HERE, BECAUSE IT EXISTS. A strategy that stops being STEPPED (the
2026-10-15..18 incident, F97 / CL-334) is `Q32.A1`'s, in `health/forward_lane.py`.
This module counts such strategies and raises nothing on them.

TWO FACTS ABOUT THE STORE THE JUDGES STAND ON.
  * A period row is filed under the leg's LAST BAR date (`period_end`), and the
    cycle that wrote it is `exposure.as_of`. A leg whose bars stop keeps writing
    under its old `period_end`, where `forward_exposure.period_word` ranks the
    QUIET of the bar above the STALE that follows. So a fault is read from each
    strategy's LATEST word by cycle, never from a period's word.
  * ACTIVE and QUIET are filed under the bar they saw, so a period's exposure is
    read from the period.

THE JUDGES (pure functions of rows; no clock, no file):
  `judge_faults`   each strategy's latest word on the book's newest cycle. STALE,
                   BLOCKED or STUCK is RAISED with the engine's reason. One grace:
                   a STALE strategy that has never had an exposed period, within
                   the stale limit of its first row, is ADMITTING (measured: the
                   34 hold legs of 2026-10-29 read STALE for two nights before
                   their first bar). The grace ends on the first observed bar and
                   is bounded by the limit; it reads no text. No persistence rule:
                   it would have fired on that admission too, and it hides a
                   fault that comes and goes.
  `judge_drought`  the timing book's trailing run of exposed leg-days with no
                   trade, and the chance of that run. Three arms, scored against
                   each other by the pre-registered gate:
                     "own"     against the book's own pooled Laplace share (the
                               parked rule; it cannot judge a book that never
                               traded, and the run lowers the share it is judged
                               against);
                     "replay"  against each strategy's rate in the long replay
                               (`data/tester/strategy_metrics.json`), the book's
                               own share for a strategy with no replay rate;
                     and, on request, the chance of this few trades in the WHOLE
                     record under the replay rates (the cumulative leg).

R1 - BASES.
  * `GRACE_DAYS` is `forward_exposure.STALE_AFTER_DAYS["default"]` (5, chosen a
    priori there), reused, not new.
  * The bound is `loop_stages.QUIET_BOUND` (5%), the estate's existing quiet-run
    bound, reused.
  * `TRADE_BARS_PER_ROUND_TRIP` = 2 is derived from data: the replay counts
    CLOSED ROUND TRIPS (`scripts/measure_strategy_metrics.py`) and the forward
    word counts bars with a trade; a round trip has an entry bar and an exit bar.
    Checked on the live record of 2026-11-19: at 1 the replay expects 7.1 ACTIVE
    periods against 18 seen (chance of 18 or more 0.000); at 2 it expects 14.2
    (chance 0.19).
  * `RATE_CAP` (0.99) is chosen a priori so a rate is never a certainty.
  * Hold legs (`reporting/trading_headline.HOLD_LEG_PREFIXES`) trade once, at
    entry, so their silence is their design and they are not in the drought.

LIMITS, STATED. The drought is BOOK-level: one strategy whose rule broke while
its siblings trade is not seen, because one strategy's rate needs months of its
own silence. A leg admitted broken is graced for the stale limit before it is
raised. The replay rates are a store measured once (2026-10-17); a strategy
admitted since falls back to the book's own share until that store is refreshed.
"""
from __future__ import annotations

import datetime as _dt
import json
import math
import os
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.reporting.trading_headline import HOLD_LEG_PREFIXES
from adaptive_apex.testing.forward_exposure import (
    ACTIVE, EXPOSED, FAULTS, STALE, STALE_AFTER_DAYS, exposure_of)

from .loop_stages import QUIET_BOUND

TELEMETRY_REL = os.path.join("data", "tester", "telemetry.jsonl")
METRICS_REL = os.path.join("data", "tester", "strategy_metrics.json")

GRACE_DAYS = STALE_AFTER_DAYS["default"]
TRADE_BARS_PER_ROUND_TRIP = 2
RATE_CAP = 0.99
#: How many strategies a receipt names before it counts the rest.
NAMED_MAX = 6

OWN = "own"
REPLAY = "replay"
ARMS = (OWN, REPLAY)


def is_hold(strategy_id: str) -> bool:
    return str(strategy_id).startswith(HOLD_LEG_PREFIXES)


def _day(v) -> Optional[str]:
    s = str(v or "")[:10]
    try:
        _dt.date.fromisoformat(s)
    except ValueError:
        return None
    return s


def _days_between(a: str, b: str) -> int:
    return (_dt.date.fromisoformat(b) - _dt.date.fromisoformat(a)).days


# ------------------------------------------------------------------ readers

def read_rows(root: str) -> Optional[List[dict]]:
    """The telemetry's period rows in file order, or None when the store is
    absent. A line that does not parse is skipped by the estate's row reader
    (its integrity is HC.row.parse's question, not this one's)."""
    p = os.path.join(root, TELEMETRY_REL)
    if not os.path.exists(p):
        return None
    from adaptive_apex.governance import jsonl_rows as _jr
    with open(p, encoding="utf-8", errors="replace") as fh:
        lines = [line for line in fh if '"period"' in line]
    return [r for r in _jr.rows_from_lines(
                lines, f"{p} (lines carrying 'period')")
            if isinstance(r, dict) and r.get("shape") == "period"]


def replay_rates(root: str) -> Dict[str, float]:
    """{strategy_id: chance that an exposed leg-day carries a trade}, from the
    long replay's closed round trips per bar. Empty when the store is absent or
    unreadable: every strategy then falls back to the book's own share."""
    p = os.path.join(root, METRICS_REL)
    try:
        with open(p, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return {}
    return rates_from_metrics(doc.get("metrics") if isinstance(doc, dict) else None)


def rates_from_metrics(metrics) -> Dict[str, float]:
    out: Dict[str, float] = {}
    if not isinstance(metrics, Mapping):
        return out
    for sid, m in metrics.items():
        if not isinstance(m, Mapping):
            continue
        trades, bars = m.get("trades"), m.get("n_bars")
        if (isinstance(trades, (int, float)) and isinstance(bars, (int, float))
                and not isinstance(trades, bool) and bars > 0 and trades >= 0):
            out[str(sid)] = min(RATE_CAP, TRADE_BARS_PER_ROUND_TRIP * trades / bars)
    return out


# ------------------------------------------------------------------- faults

def latest_words(rows: Iterable[Mapping]) -> Dict[str, dict]:
    """Per strategy: its LATEST recorded word in file order (append-only, so
    time order), the cycle that wrote it, the fault reasons of its legs, the
    cycle of its first row, and whether any row of it was ever exposed."""
    out: Dict[str, dict] = {}
    for r in rows:
        if r.get("shape") != "period" or not r.get("strategy_id"):
            continue
        word = exposure_of(r)
        e = r.get("exposure")
        as_of = _day(e.get("as_of")) if isinstance(e, Mapping) else None
        if word is None or as_of is None:
            continue
        sid = str(r["strategy_id"])
        cur = out.get(sid)
        if cur is None:
            cur = out[sid] = {"first": as_of, "exposed_ever": False}
        cur["as_of"], cur["word"] = as_of, word
        cur["exposed_ever"] = cur["exposed_ever"] or word in EXPOSED
        legs = e.get("legs") if isinstance(e.get("legs"), Mapping) else {}
        cur["reasons"] = sorted({str(v.get("reason") or "")[:160]
                                 for v in legs.values()
                                 if isinstance(v, Mapping) and v.get("status") in FAULTS})
    return out


def judge_faults(rows: Iterable[Mapping]) -> dict:
    """The strategies whose latest word, on the book's newest cycle, is an
    engine fault; and those still admitting."""
    last = latest_words(rows)
    if not last:
        return {"state": "UNMEASURED", "why": "no period row carries an exposure word"}
    newest = max(v["as_of"] for v in last.values())
    raised: List[dict] = []
    admitting: List[str] = []
    words: Dict[str, int] = {}
    not_stepped = 0
    for sid in sorted(last):
        v = last[sid]
        if v["as_of"] != newest:
            not_stepped += 1          # Q32.A1's question, counted and not raised
            continue
        words[v["word"]] = words.get(v["word"], 0) + 1
        if v["word"] not in FAULTS:
            continue
        if (v["word"] == STALE and not v["exposed_ever"]
                and _days_between(v["first"], newest) <= GRACE_DAYS):
            admitting.append(sid)
            continue
        raised.append({"strategy_id": sid, "word": v["word"],
                       "reasons": v["reasons"], "first": v["first"]})
    return {"state": "AMBER" if raised else "GREEN", "newest": newest,
            "raised": raised, "admitting": admitting, "words": words,
            "not_stepped": not_stepped}


# ------------------------------------------------------------------ drought

def exposures(rows: Iterable[Mapping]) -> List[Tuple[str, str, bool]]:
    """[(period day, strategy, traded)] for every EXPOSED period of a timing
    strategy, in period order. A period is exposed when any of its rows read
    ACTIVE or QUIET, and traded when any read ACTIVE."""
    seen: Dict[Tuple[str, str], bool] = {}
    for r in rows:
        if r.get("shape") != "period" or not r.get("strategy_id"):
            continue
        word = exposure_of(r)
        if word not in EXPOSED:
            continue
        sid = str(r["strategy_id"])
        day = _day(r.get("period_end"))
        if day is None or is_hold(sid):
            continue
        seen[(day, sid)] = seen.get((day, sid), False) or word == ACTIVE
    return [(d, s, a) for (d, s), a in sorted(seen.items())]


def trailing_run(expo: Sequence[Tuple[str, str, bool]]) -> List[str]:
    """The strategies of every exposed leg-day AFTER the newest day with a
    trade (all of them when the book has never traded), one entry a leg-day."""
    newest_trade = None
    for day, _, traded in expo:
        if traded and (newest_trade is None or day > newest_trade):
            newest_trade = day
    return [s for day, s, _ in expo if newest_trade is None or day > newest_trade]


def poisson_at_most(x: int, mean: float) -> float:
    """P(X <= x) for a Poisson count with the given mean."""
    if mean <= 0:
        return 1.0
    return min(1.0, sum(math.exp(i * math.log(mean) - mean - math.lgamma(i + 1))
                        for i in range(x + 1)))


def judge_drought(expo: Sequence[Tuple[str, str, bool]],
                  rates: Mapping[str, float], *, arm: str = REPLAY,
                  cumulative: bool = False) -> dict:
    """The chance of the timing book's trailing no-trade run, by `arm`.

    `expo` is `exposures(rows)`. With `cumulative`, the reading is also AMBER
    when the chance of this few trades in the whole record under the replay
    rates is below the bound (strategies with no replay rate are left out of
    that count on both sides)."""
    if arm not in ARMS:
        raise ValueError(f"arm {arm!r} is not one of {ARMS}")
    exposed = len(expo)
    active = sum(1 for _, _, a in expo if a)
    own = (active + 1) / (exposed + 2)
    run = trailing_run(expo)
    fallback = 0
    log_chance = 0.0
    for s in run:
        if arm == REPLAY and s in rates:
            q = rates[s]
        else:
            q = own
            fallback += 1 if arm == REPLAY else 0
        log_chance += math.log(1.0 - min(RATE_CAP, q))
    chance = math.exp(log_chance) if run else 1.0
    rated = [(s, a) for _, s, a in expo if s in rates]
    expected = sum(rates[s] for s, _ in rated)
    seen = sum(1 for _, a in rated if a)
    cum_chance = poisson_at_most(seen, expected) if rated else 1.0
    if exposed == 0:
        state = "UNMEASURED"
    elif arm == OWN and active == 0:
        # A book that has never traded has no rate of its own to fall from.
        state = "UNMEASURED"
    else:
        state = "AMBER" if (run and chance < QUIET_BOUND) else "GREEN"
        if cumulative and rated and cum_chance < QUIET_BOUND:
            state = "AMBER"
    days = sorted({d for d, _, _ in expo})
    quiet_days = sorted({d for d, _, _ in expo[exposed - len(run):]}) if run else []
    return {"state": state, "arm": arm, "exposed": exposed, "active": active,
            "own_share": own, "run": len(run), "chance": chance,
            "fallback": fallback, "expected": expected, "seen_rated": seen,
            "cum_chance": cum_chance, "days": len(days),
            "newest": days[-1] if days else None,
            "since": quiet_days[0] if quiet_days else None,
            "run_days": len(quiet_days)}


# ----------------------------------------------------------------- receipts
#
# What the pre-registered simulation decided (research note, step 4c; gate
# `scripts/mc_cl761_paper_book.py`, record artifacts/mc_cl761_paper_book.json):
# rule 1, the drought is judged on the REPLAY arm; rule 4, the cumulative leg
# raises; rule 5, the fault reader is built. Both questions are AMBER only and
# born in shadow (H68). Whether either pages anyone is the alert rules', and
# nothing here reaches them.

QUESTION_FAULTS = "HC.paper_book.faults"
QUESTION_DROUGHT = "HC.paper_book.drought"
QUESTIONS = (QUESTION_FAULTS, QUESTION_DROUGHT)
DROUGHT_ARM = REPLAY
DROUGHT_CUMULATIVE = True


def faults_detail(f: Mapping) -> Tuple[str, str]:
    if f["state"] == "UNMEASURED":
        return "SKIPPED", "UNMEASURED - " + f["why"]
    words = ", ".join(f"{k} {v}" for k, v in sorted(f["words"].items()))
    tail = f". Latest words on the cycle of {f['newest']}: {words}"
    if f["admitting"]:
        tail += (f"; {len(f['admitting'])} admitting (STALE with no bar yet, within "
                 f"{GRACE_DAYS} days of the first row), not raised")
    if f["not_stepped"]:
        tail += (f"; {f['not_stepped']} with no row on that cycle, not judged here "
                 "(Q32.A1 reads lanes that fall behind)")
    if f["raised"]:
        shown = "; ".join(
            f"{x['strategy_id']} {x['word']}"
            + (f" ({x['reasons'][0]})" if x["reasons"] else "")
            for x in f["raised"][:NAMED_MAX])
        more = (f" (+{len(f['raised']) - NAMED_MAX} more)"
                if len(f["raised"]) > NAMED_MAX else "")
        return "AMBER", (f"{len(f['raised'])} strateg(ies) whose latest word is an "
                         f"engine fault: {shown}{more}" + tail)
    return "GREEN", "no strategy's latest word is an engine fault" + tail


def drought_detail(g: Mapping) -> Tuple[str, str]:
    if g["state"] == "UNMEASURED":
        return "SKIPPED", ("UNMEASURED - the timing book has no exposed period on "
                           "record")
    base = (f"timing book: {g['active']} trade-days in {g['exposed']} exposed "
            f"leg-days over {g['days']} period days; against the replay rates "
            f"{g['seen_rated']} seen where {g['expected']:.1f} were expected "
            f"(chance of so few {g['cum_chance']:.3f})")
    if g["fallback"]:
        base += (f"; {g['fallback']} leg-day(s) of the run judged on the book's own "
                 f"share {g['own_share']:.3f}, their strategy having no replay rate")
    if g["run"] == 0:
        run, quiet = f"it traded on its newest exposed day, {g['newest']}", False
    else:
        run = (f"no trade in the last {g['run']} exposed leg-days ({g['run_days']} "
               f"period days since {g['since']}); chance of that {g['chance']:.3f}, "
               f"bound {QUIET_BOUND:.0%}")
        quiet = g["chance"] < QUIET_BOUND
    if g["state"] != "AMBER":
        return "GREEN", run + (": within chance. " if g["run"] else ". ") + base
    why = []
    if quiet:
        why.append("quiet beyond chance - the rules may have stopped trading")
    if DROUGHT_CUMULATIVE and g["cum_chance"] < QUIET_BOUND:
        why.append("the whole record holds fewer trades than its replay rates allow "
                   "- the book trades below its replay, or the replay rates are stale")
    return "AMBER", run + ": " + "; ".join(why) + ". " + base


def _receipt(run_on, qid, outcome, detail, note, shadow):
    from .ledger import CheckReceipt
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", (
            "SHADOW - not adopted by the detector gate, so not raised; it "
            "would read AMBER: " + detail)
    return CheckReceipt(
        run_on=run_on, checker="ALIVE", component_no=50,
        component_label="Harness itself", question_id=qid, outcome=outcome,
        seed=None, inputs_note=note + ("; shadow" if shadow else ""),
        detail=detail)


def paper_book_receipts(run_on: str, root: str = ".",
                        shadow: Sequence[str] = (),
                        rows: Optional[List[Mapping]] = None,
                        rates: Optional[Mapping[str, float]] = None) -> list:
    """The two receipts. `rows` and `rates` let a test hand its own; otherwise
    the live telemetry and the replay metrics are read. `shadow` names the
    questions the detector gate has not adopted. `run_on` only dates the
    receipt: the judges read the records' own dates."""
    note = f"{TELEMETRY_REL} period rows".replace(os.sep, "/")
    if rows is None:
        rows = read_rows(root)
    if rows is None:
        why = f"UNMEASURED - {TELEMETRY_REL} is absent".replace(os.sep, "/")
        return [_receipt(run_on, q, "SKIPPED", why, note, q in shadow)
                for q in QUESTIONS]
    if rates is None:
        rates = replay_rates(root)
    o, d = faults_detail(judge_faults(rows))
    out = [_receipt(run_on, QUESTION_FAULTS, o, d, note, QUESTION_FAULTS in shadow)]
    o, d = drought_detail(judge_drought(exposures(rows), rates, arm=DROUGHT_ARM,
                                        cumulative=DROUGHT_CUMULATIVE))
    out.append(_receipt(
        run_on, QUESTION_DROUGHT, o, d,
        note + f"; {METRICS_REL} replay rates for {len(rates)} strategies; holds "
               "excluded".replace(os.sep, "/"),
        QUESTION_DROUGHT in shadow))
    return out
