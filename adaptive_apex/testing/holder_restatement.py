"""Can the forward stage SEE a restatement under a strategy it holds? — CL-480.

F16 `PAPER-AND-FORWARD-EVIDENCE`. Research: `research/R-F16-holder-restatement.md`;
the gate `scripts/mc_f16_holder_restatement.py`.

THE GAP, NAMED BEFORE THE BUILD (R3)
====================================
**What is missing.** F29 (addendum 761) gave the CREATION side an identity for
the bytes a verdict stood on and a vintage ledger that locates a later change.
The TESTER side has nothing: a holder's paper twin steps on whatever the cache
holds each cycle, T0 re-checks only the last `REVISION_WINDOW` recorded
signals, and nothing records the value of a bar as the forward stage first
consumed it. Measured 2026-11-02 (the note, station 1): ATEYY.US was
back-adjusted through every year on 2026-10-27 and again on 2026-10-31, and
S-BG-10924 read PARITY_OK throughout because no recorded signal flipped; a
read-only replay of T1 on today's cache does not reproduce the RECORDED forward
equity of six holders (up to 2.0% of log return in one interval); one of
CHFZAR's recorded signals flipped outside T0's 30-bar window.

**What the system does today in its absence.** It records nothing and decides
nothing: the forward evidence, the KC4 pass and today's paper state can stand
on three different vintages and no record can say which.

**Rulings this module honours and does not re-open.** 643 (1), Hussain
"adopt": *"a cell whose verdict of record is PASSED is not re-judged on
held-out data; its later life is the forward stage's monitoring"* — so a
restatement of a holder's judged history is RECORDED here and re-judges
nothing; this module is that monitoring's missing eye. 642: a re-read of the
same held-out data can never grant a pass. R-TB-4: the trusted prefix — this
module RECORDS whether a bar was trusted when first consumed and attributes a
divergence to it; enforcing R-TB-4 on the tester path is fault CL-482 (F43),
not this module.

WHAT THIS DOES THAT NO CHECK REQUIRES
====================================
1. It keeps the FIRST-CONSUMED value of every forward bar, with the previous
   bar of the SAME vintage, so the return the paper twin consumed is on the
   record — the forward stage's real-time vintage (Croushore & Stark), kept
   without keeping a cache (addendum 132 stands: one row per bar, never a
   series).
2. It compares RETURNS, never levels, so a dividend back-adjustment that
   re-scales a whole history reads as reproduced, and the bound it allows is
   the ROUNDING of the four prints at the series' own decimals — derived, not
   chosen.
3. It names the CAUSE of a divergence from the record: a bar first consumed
   while untrusted (INCOMPLETE_AT_CONSUMPTION) against a restatement of a
   bar that was complete (RESTATED).
4. It anchors a holder's history to the oldest identity the RECORDS carry,
   with the basis named (`ANCHOR_BASES`), and never writes onto a judged row.

DETERMINISM. No clock: every date is the caller's run day or the data's own.
No randomness. Nothing here decides: it records.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Dict, Iterable, List, Mapping, Optional, Sequence
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: The two stores (class E under `governance/live_stores.py`'s catch-all:
#: append-only `.jsonl` evidence ledgers under data/).
STORE_CONSUMED = "data/tester/consumed_bars.jsonl"
STORE_READINGS = "data/tester/holder_restatements.jsonl"

INTACT, REPRODUCED, DIVERGED, UNMEASURED = (
    "INTACT", "RESTATED_REPRODUCED", "DIVERGED", "UNMEASURED")
VERDICTS = (INTACT, REPRODUCED, DIVERGED, UNMEASURED)

#: Why a forward bar's consumed return is not reproduced.
INCOMPLETE = "INCOMPLETE_AT_CONSUMPTION"
RESTATED = "RESTATED"
CAUSE_UNKNOWN = "TRUST_UNRECORDED"

#: CL-501 (2026-11-03): a history `kind` that is not `fingerprint.locate`'s —
#: the judgement day held several vintages and today's file locates to
#: different kinds against them, so no history verdict is given.
AMBIGUOUS_ANCHOR = "AMBIGUOUS_ANCHOR"

#: How a holder's history anchor was found — the order is the order tried.
#: JUDGED: the judged row's own `data.source` digest (F29), exact.
#: VINTAGE_AT_JUDGEMENT: the cache vintage in force on the judgement day, by
#:   the vintage ledger, at DAY resolution (a same-day refetch is not told apart).
#: EARLIEST_RECORDED: the oldest vintage the ledger carries — NOT the judged
#:   bytes, which stay UNRECORDED (addendum 761): an anchor in time, named as such.
ANCHOR_BASES = ("JUDGED", "VINTAGE_AT_JUDGEMENT", "EARLIEST_RECORDED")

#: R1 — chosen a priori: how many trailing values fix a series' decimals. The
#: vendor prints a series at one precision; trailing zeros are dropped by the
#: float's shortest repr, so the max over a window recovers it. 60 bars is a
#: quarter of a year: long enough that every printed digit appears.
DECIMALS_WINDOW = 60
#: The decimals ceiling (a float carries ~17 significant digits).
MAX_DECIMALS = 12


# ---------------------------------------------------------------- precision

def decimals(v: float) -> int:
    """Decimal places in the shortest repr of `v`."""
    s = repr(float(v)).lower()
    if "e" in s:
        mant, exp = s.split("e")
        d = len(mant.split(".")[1]) if "." in mant else 0
        return max(0, min(MAX_DECIMALS, d - int(exp)))
    return min(MAX_DECIMALS, len(s.split(".")[1]) if "." in s else 0)


def series_decimals(values: Iterable[float]) -> int:
    vals = [v for v in values if v]
    if not vals:
        return MAX_DECIMALS
    return max(decimals(v) for v in vals[-DECIMALS_WINDOW:])


def return_tolerance(values: Sequence[float], dp: int) -> float:
    """First-order bound on |Δ ln(b/a)| between two vintages from ROUNDING
    alone: each of the four prints is off by at most half a unit in its last
    printed decimal, and ln moves by that over the value. Derived from the
    prints, never tuned."""
    half = 0.5 * 10.0 ** (-dp)
    return sum(half / abs(v) for v in values if v)


# ---------------------------------------------------------------- consumed bars

def series_key(symbol: str, interval: str) -> str:
    """One cache file per (symbol, interval) holds one field, so the pair is
    the key: the writer (the T1 runner) and the reader (`measure`) cannot
    disagree about a field."""
    return f"{symbol}|{interval}"


def new_consumed_rows(key: str, series: Sequence, *, start_after: str,
                      trusted: Optional[int], consumed_on: str,
                      known_dates: Iterable[str]) -> List[dict]:
    """One row per forward bar the record does not yet carry: its value AS
    FIRST CONSUMED, the previous bar of the same vintage (so the consumed
    RETURN is on the record), and whether the bar lay inside the trusted
    prefix (R-TB-4) at that moment — None where the prefix was not read."""
    known = set(known_dates)
    out = []
    for i, (d, v) in enumerate(series):
        if d <= start_after or d in known or i == 0:
            continue
        pd_, pv = series[i - 1]
        out.append({"series": key, "date": str(d), "value": float(v),
                    "prev_date": str(pd_), "prev_value": float(pv),
                    "trusted": None if trusted is None else bool(i < trusted),
                    "consumed_on": str(consumed_on)})
    return out


def compare_consumed(rows: Sequence[Mapping], series: Sequence) -> dict:
    """The consumed returns against the same returns on `series` (today's
    vintage). A pair whose dates are no longer both in the series is
    VANISHED; a difference beyond the rounding bound DIFFERS, with its cause."""
    now = {str(d): float(v) for d, v in series}
    dp = series_decimals([v for _, v in series])
    out = {"compared": 0, "reproduced": 0, "differs": [], "vanished": [],
           "decimals": dp}
    for r in rows:
        d, pd_ = r["date"], r["prev_date"]
        if d not in now or pd_ not in now:
            out["vanished"].append(d)
            continue
        a, b = float(r["prev_value"]), float(r["value"])
        c, e = now[pd_], now[d]
        if min(a, b, c, e) <= 0:
            out["vanished"].append(d)
            continue
        then, cur = math.log(b / a), math.log(e / c)
        tol = return_tolerance((a, b, c, e), dp)
        out["compared"] += 1
        diff = abs(then - cur)
        if diff > tol:
            t = r.get("trusted")
            cause = (INCOMPLETE if t is False else RESTATED if t is True
                     else CAUSE_UNKNOWN)
            out["differs"].append({"date": d, "consumed": round(then, 8),
                                   "now": round(cur, 8),
                                   "diff": round(diff, 8),
                                   "bound": round(tol, 8), "cause": cause})
        else:
            out["reproduced"] += 1
    return out


# ---------------------------------------------------------------- recorded signals

def recorded_flips(prior: Mapping[str, object], signals: Mapping[str, object],
                   dates: Optional[Iterable[str]] = None) -> List[dict]:
    """Recorded signals that today's recomputation contradicts. With `dates`
    None, EVERY recorded date is checked — the whole forward record."""
    ds = sorted(prior) if dates is None else list(dates)
    return [{"date": d, "recorded": prior[d], "recomputed": signals[d]}
            for d in ds if d in prior and d in signals and prior[d] != signals[d]]


# ---------------------------------------------------------------- the anchor

#: R1 — chosen a priori: a vintage whose last bar is more than this many days
#: before the holder's admission cannot be the series the holder was admitted
#: on. Measured 2026-11-02: DPLM_LSE_daily's first ledger row is a PRE-SAMPLE
#: block (1988-07-01..1989-12-29, `series/presample.py`, same file stem — fault
#: CL-483's second shape). A month spans any exchange holiday run and the
#: weekly cadence of a slow fetch; a block that ends years earlier is refused.
ANCHOR_SPAN_SLACK_DAYS = 31


def _admissible(v: Mapping, *, vendor, file, run_on: str,
                admitted_on: Optional[str]) -> bool:
    if not (v.get("blocks") and v.get("digest")):
        return False
    if file is not None and v.get("file") != file:
        return False
    if vendor is not None and v.get("vendor") != vendor:
        return False
    seen = str(v.get("observed_at") or "")[:10]
    if not seen or seen > run_on:         # unplaceable in time, or from the future
        return False
    if admitted_on:
        from datetime import date, timedelta
        floor = (date.fromisoformat(str(admitted_on)[:10])
                 - timedelta(days=ANCHOR_SPAN_SLACK_DAYS)).isoformat()
        if str(v.get("last") or "") < floor:
            return False
    return True


def anchor_for(pass_row: Optional[Mapping], vintages: Sequence[Mapping], *,
               vendor: Optional[str], file: Optional[str],
               judged_on: Optional[str], run_on: str,
               admitted_on: Optional[str] = None) -> Optional[dict]:
    """The oldest identity the RECORDS carry for a holder's series, with its
    basis (`ANCHOR_BASES`). A ledger row is admitted only when it describes
    THIS file from THIS vendor, was observed on a known day no later than the
    run day, and reaches the admission (`ANCHOR_SPAN_SLACK_DAYS`) — the
    ledger is known to carry planted rows and pre-sample blocks (CL-483)."""
    src = ((pass_row or {}).get("data") or {}).get("source") or {}
    ok = [v for v in vintages
          if _admissible(v, vendor=vendor, file=file, run_on=run_on,
                         admitted_on=admitted_on or judged_on)]
    if src.get("digest"):
        rec = next((v for v in ok if v["digest"] == src["digest"]), None)
        return {"basis": "JUDGED", "on": src.get("fetched_on"),
                "digest": src["digest"], "record": rec, "ambiguous": False}
    if not ok:
        return None
    if judged_on and str(ok[0].get("fetched_on") or "") <= judged_on:
        before = [v for v in ok if str(v.get("fetched_on") or "") <= judged_on]
        rec = before[-1]
        out = {"basis": "VINTAGE_AT_JUDGEMENT", "on": rec.get("fetched_on"),
               "digest": rec["digest"], "record": rec, "ambiguous": False}
        # CL-501 (F16, 2026-11-03): the ledger is at DAY resolution and the
        # judged row carries no time, so a judgement day that held several
        # distinct vintages names several candidates the judge may have read.
        # `rec` stays the day's last (so an unambiguous day reads exactly as
        # before); the candidates go on the anchor and `history_change` reads
        # today's file against every one of them. Never guessed.
        day = str(rec.get("fetched_on") or "")
        seen, same = set(), []
        for v in before:
            if str(v.get("fetched_on") or "") == day and v["digest"] not in seen:
                seen.add(v["digest"])
                same.append(v)
        if len(same) > 1:
            out["ambiguous"] = True
            out["candidates"] = same
        return out
    rec = ok[0]
    return {"basis": "EARLIEST_RECORDED", "on": rec.get("fetched_on"),
            "digest": rec["digest"], "record": rec, "ambiguous": False}


def history_change(anchor: Optional[Mapping], current_lines: Sequence[str]
                   ) -> Optional[dict]:
    """`fingerprint.locate` from the anchor's year blocks to today's file —
    one comparison, never a chain through intermediate ledger rows (which may
    be planted)."""
    from adaptive_apex.series import fingerprint as fp
    if not anchor or not anchor.get("record"):
        return None
    lines = list(current_lines)
    old = fp.Fingerprint.from_record(anchor["record"])
    chosen = fp.locate(old, lines).as_record()
    cands = anchor.get("candidates") or []
    if len(cands) < 2:
        return chosen
    # CL-501: an ambiguous judgement day. Where every candidate locates today's
    # file to the same kind, the choice made no difference and the row says
    # so; where they disagree, the history is AMBIGUOUS_ANCHOR — every
    # candidate's kind named, none chosen.
    per = [{"digest": c["digest"], "observed_at": c.get("observed_at"),
            **{k: v for k, v in fp.locate(fp.Fingerprint.from_record(c), lines)
               .as_record().items() if k in ("kind", "changed_years")}}
           for c in cands]
    kinds = {p["kind"] for p in per}
    if len(kinds) == 1:
        return dict(chosen, anchor_candidates=per, candidates_agree=True)
    return {"kind": AMBIGUOUS_ANCHOR, "changed_years": [],
            "old_bars": chosen.get("old_bars"), "new_bars": chosen.get("new_bars"),
            "anchor_candidates": per, "candidates_agree": False}


# ---------------------------------------------------------------- the reading

def flip_causes(flips: Sequence[Mapping], rows: Sequence[Mapping]) -> List[dict]:
    """Each recorded-signal flip with its cause, from the consumed record's
    trusted flag for that bar: a signal recorded while its bar was still being
    written is the incomplete bar's, not the vendor's (design 2: design 1 left
    flips uncaused and failed I4 on the fresh seed — note §Simulation)."""
    trust = {r.get("date"): r.get("trusted") for r in rows}
    out = []
    for f in flips:
        t = trust.get(f["date"])
        out.append(dict(f, cause=(INCOMPLETE if t is False else RESTATED
                                  if t is True else CAUSE_UNKNOWN)))
    return out


def reading(*, holder: str, instrument: str, admitted_on: str,
            anchor: Optional[Mapping], change: Optional[Mapping],
            flips: Sequence[Mapping], forward: Mapping, run_on: str) -> dict:
    """One holder leg's reading. RECORDS; decides nothing. `flips` carry a
    `cause` where `flip_causes` gave them one."""
    restated = bool(change and change.get("kind") in
                    ("BACK_ADJUSTED", "CORRECTED", "RESPANNED"))
    ambiguous = bool(change and change.get("kind") == AMBIGUOUS_ANCHOR)
    differs = list(forward.get("differs") or [])
    vanished = list(forward.get("vanished") or [])
    if anchor is None and not forward.get("compared") and not flips:
        verdict, why = UNMEASURED, ("no anchor on the records and no forward "
                                    "bar consumed since the record began")
    elif flips or differs or vanished:
        verdict, why = DIVERGED, "the forward record is not reproduced on today's bytes"
    elif ambiguous:
        # CL-501: the forward half reproduces, the history half cannot be read
        # without guessing which of the judgement day's vintages the judge saw.
        kinds = sorted({p["kind"] for p in change.get("anchor_candidates") or []})
        verdict, why = UNMEASURED, (
            "the forward record reproduces; whether the history moved since the "
            f"judgement is UNMEASURED: the judgement day held "
            f"{len(change.get('anchor_candidates') or [])} vintages and today's "
            f"file reads {' / '.join(kinds)} against them")
    elif restated:
        verdict, why = REPRODUCED, ("the history moved since the anchor; every "
                                    "recorded forward signal and consumed return reproduces")
    else:
        verdict, why = INTACT, "nothing moved since the anchor"
    # WHAT THE FORWARD HALF STOOD ON, said on every row: before the consumed
    # record began, only the recorded signals can be re-checked, and a
    # reproduced signal does NOT mean a reproduced return (station 1: ATEYY's
    # signals all reproduce and its recorded paper equity does not).
    basis = ("recorded signals and consumed returns"
             if forward.get("compared") else
             "recorded signals ONLY — no forward bar's consumed value is on the "
             "record yet, so returns are UNMEASURED, not reproduced")
    if verdict in (INTACT, REPRODUCED) and not forward.get("compared"):
        why += "; forward returns UNMEASURED (no consumed record yet)"
    years = [str(y) for y in (change or {}).get("changed_years") or []]
    adm_year = str(admitted_on or "")[:4]
    causes: Dict[str, int] = {}
    for d in list(differs) + [f for f in flips if f.get("cause")]:
        causes[d["cause"]] = causes.get(d["cause"], 0) + 1
    row = {
        "holder": holder, "instrument": instrument, "admitted_on": admitted_on,
        "run_on": run_on, "verdict": verdict, "why": why,
        "anchor": None if anchor is None else {
            "basis": anchor.get("basis"), "on": anchor.get("on"),
            "digest": anchor.get("digest"),
            "located": bool(anchor.get("record")),
            # CL-501: a judgement day with several vintages, named, never chosen.
            "ambiguous": bool(anchor.get("ambiguous")),
            "candidates": [c["digest"] for c in anchor.get("candidates") or []]},
        "judged_identity": ("RECORDED" if anchor and anchor.get("basis") == "JUDGED"
                            else "UNRECORDED"),
        "history": None if change is None else {
            "kind": change.get("kind"), "changed_years": years,
            "reaches_before_admission": any(y < adm_year for y in years),
            "reaches_forward_window": any(y >= adm_year for y in years),
            "old_bars": change.get("old_bars"), "new_bars": change.get("new_bars")},
        "forward": {"basis": basis, "signal_flips": len(flips),
                    "flip_dates": [f["date"] for f in flips][:20],
                    "returns_compared": int(forward.get("compared") or 0),
                    "returns_differ": len(differs), "vanished": len(vanished),
                    "causes": causes, "decimals": forward.get("decimals"),
                    "worst": sorted(differs, key=lambda x: -x["diff"])[:5]},
        "decides": "nothing — recorded for the forward stage's monitoring (ruling 643 (1))",
    }
    row["reading_key"] = reading_key(row)
    return row


def reading_key(row: Mapping) -> str:
    """What makes a reading NEW: everything but the run day."""
    core = {k: row.get(k) for k in ("holder", "verdict", "anchor", "history")}
    f = dict(row.get("forward") or {})
    core["forward"] = {k: f.get(k) for k in ("signal_flips", "returns_differ",
                                              "vanished", "causes")}
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16]


def fold(readings: Sequence[Mapping]) -> Dict[str, int]:
    out = {v: 0 for v in VERDICTS}
    for r in readings:
        out[r["verdict"]] = out.get(r["verdict"], 0) + 1
    return out


def line(readings: Sequence[Mapping], run_on: str) -> str:
    f = fold(readings)
    return (f"HOLDER RESTATEMENTS (CL-480) {run_on}: " +
            ", ".join(f"{k} {f[k]}" for k in VERDICTS))


# ---------------------------------------------------------------- the stores

def _jsonl(path) -> List[dict]:
    import os
    out = []
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for ln in _jsonl_rows.lines(fh):
            ln = ln.strip()
            if ln:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    continue
    return out


def consumed_index(path) -> Dict[str, set]:
    """series key -> the dates the record already carries. Read ONCE per run
    by the caller, never per leg."""
    idx: Dict[str, set] = {}
    for r in _jsonl(path):
        idx.setdefault(r.get("series"), set()).add(r.get("date"))
    return idx


def append_rows(path, rows: Sequence[Mapping]) -> int:
    """Append under the estate's line lock; one line per row."""
    from adaptive_apex.governance.locked_append import append_line
    for r in rows:
        append_line(path, json.dumps(r, ensure_ascii=False, sort_keys=True))
    return len(rows)


def record_consumed(path, index: Dict[str, set], key: str, series: Sequence, *,
                    start_after: str, trusted: Optional[int],
                    consumed_on: str) -> int:
    """The T1 runner's call: write the forward bars of `series` the record
    does not yet carry, and update `index` in place."""
    known = index.setdefault(key, set())
    rows = new_consumed_rows(key, series, start_after=start_after,
                             trusted=trusted, consumed_on=consumed_on,
                             known_dates=known)
    n = append_rows(path, rows)
    known.update(r["date"] for r in rows)
    return n


# ---------------------------------------------------------------- the live driver

def restated_returns(consumed_rows: Sequence[Mapping],
                     series_by_key: Mapping[str, Sequence]) -> List[dict]:
    """EVERY consumed return the vendor has since restated, one row each,
    joinable on (series, date): F43 / CL-1266.

    `compare_consumed` already decides what "restated" means (returns, never
    levels, beyond the four prints' own rounding), but its verdict reached
    only `holder_restatements.jsonl`, capped at five per holder, and nothing
    that USES T1's booked returns reads that store (route in
    `research/R-CL1266-restated-consumed-return-flag.md`). This is the
    reading a consumer joins on: every consumed series T1 stepped, not only
    registered holder legs, and every differing return, not the worst five.

    `series_by_key` maps `series_key(symbol, interval)` to today's series;
    a key it lacks is UNREAD and is reported as such, never as clean.
    It RECORDS. Whether a consumer excludes or discounts a restated return
    is judge question Q1, and re-marking a booked return waits on it.
    """
    by_series: Dict[str, List[Mapping]] = {}
    for r in consumed_rows:
        by_series.setdefault(str(r.get("series")), []).append(r)
    out: List[dict] = []
    for key in sorted(by_series):
        series = series_by_key.get(key)
        if series is None:
            out.append({"series": key, "date": None, "cause": "UNREAD"})
            continue
        cmp = compare_consumed(by_series[key], series)
        for d in cmp["differs"]:
            out.append({"series": key, **d})
    return out


def restated_line(rows: Sequence[Mapping], consumed: int, run_on: str) -> str:
    """One line for a consumer's own report. Counts, never a series list."""
    unread = sum(1 for r in rows if r.get("cause") == "UNREAD")
    hits = [r for r in rows if r.get("cause") not in (None, "UNREAD")]
    by: Dict[str, int] = {}
    for r in hits:
        by[r["cause"]] = by.get(r["cause"], 0) + 1
    causes = ", ".join(f"{k} {v}" for k, v in sorted(by.items())) or "none"
    return (f"RESTATED CONSUMED RETURNS (CL-1266) {run_on}: {len(hits)} of "
            f"{consumed} consumed return(s) differ from the vendor's series "
            f"today ({causes}); {unread} series unread. Booked returns are "
            "UNCHANGED (re-marking waits on Q1).")


#: F43 / CL-1500, R-CL1500-1 (PROVISIONAL, switch OFF): when True, a consumer
#: would read a leg's RE-MARKED equity (booked x exp(-drift)) in place of its
#: booked equity. Judge question Q1 decides whether booked returns are restated;
#: until it is ruled the re-marked figure is read and shown, and decides nothing.
REMARK_BOOKED = False


def leg_drift(consumed_rows: Sequence[Mapping], steps: Sequence[Mapping],
              series: Sequence) -> dict:
    """How far ONE T1 leg's booked equity stands from the vendor's closes as
    they are today, over the bars it was exposed to: F43 / CL-1500.

    A held step books `equity *= close / previous close` from the publish in
    hand, and never revisits a bar (`t1_paper.step_paper`). When the vendor
    restates a consumed close before the next step, the next step reads the
    restated previous close, and the restatement is lost from the booked chain
    (measured on HOLD-BTC-USD.CC-1d: its equity is the exact chain of the
    consumed returns, 39 of 39 steps; research/R-CL1500-1-booked-on-restated-closes.md).

    `drift` is the sum, over EXPOSED bars whose consumed return
    `compare_consumed` says DIFFERS from today's, of (consumed log return -
    today's log return). Returns, never levels, so a uniform back-adjustment
    of history is drift only at its ex-date. `re-marked equity = booked x
    exp(-drift)`.

    A bar is EXPOSED when the leg was held at the end of the step before it
    (an entry fills at the bar's close; an exit fills at it too, so the exit
    bar is exposed). A step over more than one bar that traded cannot be
    attributed bar by bar: its bars are UNATTRIBUTED and not charged. The
    newest consumed bar is named `provisional`: today's close of it may still
    move. A bar dated before the series' first `consumed_on` is
    `before_record`, not charged: its consumed row was not what was booked.
    It RECORDS; whether the re-mark is booked is Q1 (`REMARK_BOOKED`).
    """
    exposed: List[str] = []
    unattributed: List[str] = []
    prev_held = False
    for s in steps:
        bars = [str(b[0]) for b in (s.get("bar_equity") or [])]
        if len(bars) > 1 and int(s.get("trades_this_step") or 0) > 0:
            unattributed.extend(bars)
        elif prev_held:
            exposed.extend(bars)
        prev_held = bool(s.get("held"))
    first: Dict[str, Mapping] = {}
    for r in consumed_rows:
        first.setdefault(str(r.get("date")), r)
    # A bar dated before the record's first consumption was booked before the
    # record existed: a row written later is not what was booked (HOLD-BTC's
    # pre-CL-482 bars, consumed_on 2026-11-11 for dates from 2026-10-30).
    began = min((str(r.get("consumed_on")) for r in consumed_rows
                 if r.get("consumed_on")), default=None)
    before = sorted(d for d in exposed if began is not None and d < began)
    on = set(exposed) - set(before)
    mine = [first[d] for d in sorted(first) if d in on]
    cmp = compare_consumed(mine, series)
    now = {str(d): float(v) for d, v in series}
    drift, restated = 0.0, []
    for d in cmp["differs"]:
        r = first[d["date"]]
        then = math.log(float(r["value"]) / float(r["prev_value"]))
        cur = math.log(now[r["date"]] / now[r["prev_date"]])
        drift += then - cur
        restated.append(r["date"])
    return {"drift": drift, "exposed": sorted(on), "unattributed": unattributed,
            "before_record": before,
            "restated": restated, "compared": cmp["compared"],
            "vanished": cmp["vanished"],
            "provisional": max(first) if first else None}


def legs_drift(consumed_rows: Sequence[Mapping], state_rows: Sequence[Mapping],
               registry_rows: Sequence[Mapping],
               series_by_key: Mapping[str, Sequence]) -> List[dict]:
    """`leg_drift` for every registered single-instrument leg, largest
    absolute drift first. A leg whose series the caller could not read is
    UNREAD, never clean (CL-1266's rule), and sorts last."""
    steps: Dict[str, List[Mapping]] = {}
    for s in state_rows:
        steps.setdefault(str(s.get("strategy_id")), []).append(s)
    by_series: Dict[str, List[Mapping]] = {}
    for r in consumed_rows:
        by_series.setdefault(str(r.get("series")), []).append(r)
    out: List[dict] = []
    for reg in registry_rows:
        sid, sym = str(reg.get("strategy_id")), reg.get("instrument")
        if not sym or sid not in steps:
            continue
        key = f"{sym}|{reg.get('interval') or '1d'}"
        series = series_by_key.get(key)
        if series is None:
            out.append({"strategy_id": sid, "series": key, "cause": "UNREAD"})
            continue
        got = leg_drift(by_series.get(key, []), steps[sid], series)
        out.append({"strategy_id": sid, "series": key, **got})
    out.sort(key=lambda g: (g.get("cause") == "UNREAD", -abs(g.get("drift") or 0.0)))
    return out


def measure(repo, run_on: str, *, write: bool = True) -> dict:
    """Every registered holder leg's reading on today's cache. Called by the
    tester cycle (`scripts/loop_tester.py`), guarded there; reads the stores
    and the cache, writes only a reading whose key changed. Fetches nothing:
    `get_daily` without `refresh` serves the cache."""
    import os
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.runtime.durable_replace import read_shared_text
    from adaptive_apex.series import fingerprint as fp
    from adaptive_apex.testing.asset_access import leg_key, legs_of
    from adaptive_apex.testing.averaged_position import (
        forward_params, is_station, station_positions)
    from adaptive_apex.testing.forward_holds import voided
    from adaptive_apex.testing.t0_parity import _rule_signals, series_spec

    repo = str(repo)
    p = lambda rel: os.path.join(repo, *rel.split("/"))           # noqa: E731
    void = voided(repo)
    reg = [s for s in _jsonl(p("data/tester/registry.jsonl"))
           if s.get("strategy_id") not in void]
    passes = {}
    # F153 / CL-520: a T1 re-entrant's judged row is in the failures ledger;
    # the one reader adds it, so its consumed vintage is read like any holder's.
    from adaptive_apex.testing.reentry import creation_rows_at
    for r in creation_rows_at(repo):
        passes.setdefault(r.get("strategy_id"), r)
    parity: Dict[str, Dict[str, object]] = {}
    for r in _jsonl(p("data/tester/t0_parity.jsonl")):
        parity.setdefault(r["strategy_id"], {}).setdefault(r["data_date"], r["signal"])
    consumed: Dict[str, List[dict]] = {}
    for r in _jsonl(p(STORE_CONSUMED)):
        consumed.setdefault(r.get("series"), []).append(r)
    last_key: Dict[str, str] = {}
    for r in _jsonl(p(STORE_READINGS)):
        last_key[r.get("holder")] = r.get("reading_key")

    readings, errors, written = [], [], 0
    for s in reg:
        sid = s["strategy_id"]
        if (s.get("interval") or "1d") != "1d":
            continue
        try:
            params = forward_params(s)
        except Exception as exc:                                  # noqa: BLE001
            errors.append(f"{sid}: params: {str(exc)[:120]}")
            continue
        for inst in legs_of(s):
            key = leg_key(sid, inst, legs_of(s))
            try:
                spec = dict(series_spec(inst) or {"symbol": inst}, source="eodhd")
                series = md.get_daily(spec, fetched_on=run_on)
                path = md.cache_path(spec["symbol"], "1d")
                text = read_shared_text(str(path))
                side = md.read_sidecar(path) or {}
                signals = (station_positions(s["family"], params, series)
                           if is_station(params)
                           else _rule_signals(s["family"], params, series))
                anchor = anchor_for(passes.get(sid), md.read_vintages(path),
                                    vendor=side.get("vendor"), file=path.name,
                                    judged_on=(passes.get(sid) or {}).get("run_on"),
                                    run_on=run_on, admitted_on=s.get("verified_on"))
                change = history_change(anchor, fp.csv_body_lines(text))
                skey = series_key(spec["symbol"], "1d")
                rd = reading(holder=key, instrument=inst,
                             admitted_on=s.get("verified_on"), anchor=anchor,
                             change=change,
                             flips=flip_causes(recorded_flips(parity.get(key, {}), signals),
                                               consumed.get(skey, [])),
                             forward=compare_consumed(consumed.get(skey, []), series),
                             run_on=run_on)
            except Exception as exc:                              # noqa: BLE001
                errors.append(f"{key}: {type(exc).__name__}: {str(exc)[:120]}")
                continue
            readings.append(rd)
            if write and last_key.get(key) != rd["reading_key"]:
                written += append_rows(p(STORE_READINGS), [rd])
    return {"line": line(readings, run_on), "fold": fold(readings),
            "written": written, "errors": errors[:20],
            "diverged": [r["holder"] for r in readings if r["verdict"] == DIVERGED]}
