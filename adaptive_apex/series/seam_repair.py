"""CL-40's record-driven repair of a splice seam — the five ruled steps.

F03 (CL-40; ledger addendum 665, dated notes of 2026-10-09). Hussain, *"yes"*,
to the revised design, put in five steps:

    1. One-off prints: the outlier policy's neighbour rule, in watch-only mode
       as ruled in sub-ruling 6. It records and does not alter until R-F18-2
       is ratified.
    2. Splits, swaps, redenominations: back-adjust by the published ratio from
       a dated record. Apply it only where the data show the predicted jump
       within plus or minus 3 bars and 25% (provisional, as ruled). Otherwise
       refuse.
    3. FX vendor errors: repair only where the USD-leg triangulation disagrees
       by more than 1.5 in log terms, on no day a leg has its own seam, and
       never on a segment where more than half the closes are unchanged.
    4. Identity breaks: refuse and refetch unless a dated launch record says
       where the asset starts.
    5. Anything else: refuse and refetch, through the fifth route ruled in
       CL-39 sub-ruling 3.

and two sub-rulings, *"yes for both"*: (i) a dated record fetched today
repairs history from the event's EFFECTIVE date; (ii) the 25% record-to-data
tolerance is provisional until measured on real split records.

THE GAP, NAMED (R3). A seam was detected (`research/data_gate.py`
`splice_seam`), recorded as a WAIVER whose own consequence reads *"every
statistic over the seam is false"*, and judged anyway; nothing could repair
one, so the only honest outcomes were "judge corrupted data" or "park
forever". This module turns a seam series into one of four verdicts with the
record that decided it, and never a fifth: CLEAN, REPAIRED, or REFUSED with
the reason, which routes to a refetch.

WHAT THE PORT DOES NOT CARRY FROM THE BREAK-TEST, DELIBERATELY:

* **The altering print revert.** `scripts/mc_cl40_attribution_breaktest.py`
  `revised_pipeline` ran `step1()`, which REPLACES a reverting print with the
  prior close. The ruled step 1 is watch-only, so here it only flags. Measured
  consequence: 18 of the census's 29 REPAIRED series were repaired by that
  altering step alone, so under the ruled design about 11 repair and the 18
  keep their seams and are refused for a refetch. The ruling's "29 of 85" is a
  figure of the unruled pipeline, recorded in the F03 addendum.
* **`edge_first`** (drop bar 0 when the first seam is at index 1). Not one of
  the five steps; a seam at the edge is "anything else" and is refused.

THE RECORD MUST MATCH THE DATA (the break-test's fix that earned the design):
a record is applied at the bar inside +-3 where the observed jump is closest
to the record's ratio, and only if that residual is under log(1.25); an
unguarded record corrupted every planted case, the guarded one none. A record
whose date precedes the series, or whose jump the data do not show, is
REFUSED with a note — never applied at its stated index.

ADJUSTED vs RAW (the contradiction the 665 note asks engineering to resolve).
`data_vendors/pit_reconstructor` expects RAW closes; the daily cache holds
ADJUSTED ones, on which a split is already absorbed. The match guard resolves
it without a mode: on an adjusted series the predicted jump is absent, so the
record is refused rather than applied twice (pit.json: GOOGL's split day went
from -0.025 to 2.97 under double adjustment; the matched rule refused it).

DETERMINISM. No clock, no randomness. Records and leg series arrive as
arguments; `load_records` reads one file.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import data_defects as dd

RECORDS = os.path.join("config", "series_records.yaml")

#: +-3 bars around a record's effective date. R1 — **ruled** (sub-ruling (ii)),
#: chosen a priori and break-tested on planted data only.
MATCH_WIN = 3
#: 25% of the ratio, as an absolute log residual. R1 — **ruled provisional**
#: (sub-ruling (ii)); grade E until measured on real split records.
MATCH_TOL = math.log(1.25)
#: Triangulation disagreement that marks a vendor error. R1 — **ruled**
#: (step 3); measured: 0 of 975,386 clean cross-days exceed it (fx.json, max
#: residual 0.30), a planted x1000 is caught 1.0.
FX_DISC = 1.5
#: CL-416 (F14; RULED by Hussain, "yes", ledger addendum 967): which DATES
#: step 3 compares the cross with its USD legs on. "reader": the cross's two
#: seam bars and each leg are put on the trading day each bar summarises by
#: their own CL-410 clock readings (`series/series_clock`); a seam whose cross
#: bar or leg value lies in a quarter its reader has not checked is NOT
#: triangulated, and falls to step 5 (refused for a refetch) — never repaired
#: on the stamps. "stamped": the vendor's dates as before CL-416, the one-word
#: revert.
FX_JOIN_POLICY = "reader"
FX_JOIN_POLICIES = ("reader", "stamped")
#: Plant hook for `scripts/mc_cl416_clock_joins.py`; None in every real run.
PLANT: Optional[str] = None

CLEAN = "CLEAN"
REPAIRED = "REPAIRED"
REFUSED_RESOLUTION = "REFUSED:resolution"
REFUSED_UNEXPLAINED = "REFUSED:unexplained"
VERDICTS = (CLEAN, REPAIRED, REFUSED_RESOLUTION, REFUSED_UNEXPLAINED)


@dataclass(frozen=True)
class Record:
    symbol: str
    effective_date: str
    recorded_at: str
    factor: float          # applied to bars BEFORE the event (CRSP form)
    kind: str
    source: str
    grade: str


@dataclass
class Result:
    symbol: str
    verdict: str
    series: Optional[List[Tuple[str, float]]]
    used: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    watch_flags: List[dict] = field(default_factory=list)
    seams_before: int = 0
    seams_after: Optional[int] = None

    @property
    def refused(self) -> bool:
        return self.verdict.startswith("REFUSED")

    def as_dict(self) -> dict:
        return {"verdict": self.verdict, "used": list(self.used),
                "notes": list(self.notes)[:6],
                "watch_flags": len(self.watch_flags),
                "watch_first": self.watch_flags[:3],
                "seams_before": self.seams_before,
                "seams_after": self.seams_after,
                "basis": "CL-40 five-step design (addendum 665); step 1 "
                         "watch-only; records applied only where the data "
                         "show the jump"}


def load_records(root: str = ".", text: Optional[str] = None) -> Dict[str, List[Record]]:
    """Dated records by symbol. Every record carries both dates (sub-ruling
    (i): the EFFECTIVE date governs a repair of history; `recorded_at` stays
    on the record)."""
    import yaml
    if text is None:
        p = os.path.join(root, RECORDS)
        if not os.path.exists(p):
            return {}
        with open(p, encoding="utf-8") as fh:
            text = fh.read()
    doc = yaml.safe_load(text) or {}
    out: Dict[str, List[Record]] = {}
    for r in doc.get("records") or []:
        for k in ("symbol", "effective_date", "recorded_at", "factor", "kind",
                  "source", "grade"):
            if r.get(k) in (None, ""):
                raise ValueError(f"{RECORDS}: record {r!r} lacks {k}")
        rec = Record(str(r["symbol"]), str(r["effective_date"]),
                     str(r["recorded_at"]), float(r["factor"]), str(r["kind"]),
                     str(r["source"]), str(r["grade"]))
        out.setdefault(rec.symbol, []).append(rec)
    return out


def apply_at(px: Sequence[float], i: int, f: float) -> List[float]:
    return [v * f if j < i else v for j, v in enumerate(px)]


def matched_index(px: Sequence[float], i: int, f: float) -> Tuple[Optional[int], float]:
    """The bar within +-MATCH_WIN of i whose observed jump is closest to the
    record's (first minimum, strict), and its log residual."""
    best, bj = math.inf, None
    for j in range(max(1, i - MATCH_WIN), min(len(px), i + MATCH_WIN + 1)):
        if px[j] > 0 and px[j - 1] > 0:
            res = abs(math.log(px[j] / px[j - 1]) - math.log(f))
            if res < best:
                best, bj = res, j
    return bj, best


def watch_prints(px: Sequence[float], policy: Optional[Mapping]) -> List[dict]:
    """Step 1, WATCH-ONLY: the neighbour rule's flags. Nothing is altered."""
    if not policy:
        return []
    from adaptive_apex.research.outlier_policy import scan_with_policy
    scan = scan_with_policy(list(px), policy)
    return [e.as_record() for e in scan.exclusions]


def repair(symbol: str, dated: Sequence[Tuple[str, float]], *,
           records: Sequence[Record] = (),
           launch_date: Optional[str] = None,
           usd_leg: Optional[Callable[[str], Optional[Tuple[Dict[str, float], set]]]] = None,
           interval: str = "1d",
           policy: Optional[Mapping] = None,
           clock_of: Optional[Callable[[str], object]] = None) -> Result:
    """One series through the five steps. `usd_leg(ccy)` returns
    ({date: usd per unit}, {dates the leg itself has a seam}) or None.
    `clock_of(symbol)` returns a `series_clock.ClockReading`; when omitted it
    is the one `usd_leg` carries (`cache_usd_leg` attaches it). Under
    `FX_JOIN_POLICY` "reader" step 3 runs only with a clock for the cross and
    both legs (CL-416)."""
    s = [(d, float(p)) for d, p in dated]
    px = [p for _, p in s]
    res = Result(symbol, CLEAN, None, seams_before=len(dd.seam_indices(px)))
    res.watch_flags = watch_prints(px, policy)                    # step 1
    if launch_date:                                               # step 4
        cut = next((k for k, (d, _) in enumerate(s) if d[:10] >= launch_date), None)
        if cut:
            s = s[cut:]
            px = px[cut:]
            res.used.append("launch_record")
    if not dd.seam_indices(px):
        res.verdict = REPAIRED if res.used else CLEAN
        res.series = s
        res.seams_after = 0
        return res
    dates = [d for d, _ in s]
    for rec in sorted(records, key=lambda r: r.effective_date):   # step 2
        i = next((k for k, d in enumerate(dates) if d[:10] >= rec.effective_date), None)
        if i is None or i == 0:
            res.notes.append(f"record {rec.effective_date} x{1 / rec.factor:g} "
                             "falls outside the series; not applied")
            continue
        bj, resid = matched_index(px, i, rec.factor)
        if bj is None or resid > MATCH_TOL:
            res.notes.append(f"record {rec.effective_date} x{1 / rec.factor:g} "
                             "disagrees with data")
            continue
        if dd.resolution_starved(px[:bj]):
            res.verdict, res.seams_after = REFUSED_RESOLUTION, len(dd.seam_indices(px))
            res.notes.append("pre-event segment resolution-starved")
            return res
        px = apply_at(px, bj, rec.factor)
        res.used.append("record")
    pair = symbol.split(".")[0]
    if (symbol.endswith(".FOREX") and interval in ("1d", "1d-ohlcv")
            and "USD" not in pair and len(pair) == 6 and usd_leg):  # step 3
        la, lb = usd_leg(pair[:3]), usd_leg(pair[3:])
        day_of = None
        if la and lb and FX_JOIN_POLICY == "reader" and PLANT != "seam_stamps":
            seam_stamps = [dates[i][:10] for i in dd.seam_indices(px)]
            got = _on_trading_days(symbol, pair, dates, la, lb, usd_leg, clock_of,
                                   seam_stamps)
            if isinstance(got, str):
                res.notes.append(got)
                la = lb = None
            else:
                day_of, la, lb = got
        elif FX_JOIN_POLICY not in FX_JOIN_POLICIES:
            raise ValueError(f"FX_JOIN_POLICY {FX_JOIN_POLICY!r} not in {FX_JOIN_POLICIES}")
        if la and lb:
            (ma, sa), (mb, sb) = la, lb
            for i in list(dd.seam_indices(px)):
                if day_of is None:
                    d0, d1 = dates[i - 1][:10], dates[i][:10]
                else:
                    d0, d1 = day_of[i - 1], day_of[i]
                    if d0 is None or d1 is None:
                        # step 3's resolution rule reads no date: a starved
                        # segment is refused for it whatever the clock says
                        if dd.resolution_starved(px[:i]):
                            res.verdict = REFUSED_RESOLUTION
                            res.seams_after = len(dd.seam_indices(px))
                            res.notes.append("pre-seam segment resolution-starved "
                                             f"(> {dd.RESOLUTION_MAX_ZERO_SHARE:.0%} "
                                             "unchanged closes)")
                            return res
                        res.notes.append(f"seam {dates[i][:10]}: a cross bar on a date "
                                         "its clock reader has not checked; not "
                                         "triangulated (CL-416)")
                        continue
                a0, a1, b0, b1 = ma.get(d0), ma.get(d1), mb.get(d0), mb.get(d1)
                if None in (a0, a1, b0, b1) or d1 in sa or d1 in sb:
                    continue
                rt = math.log((a1 / b1) / (a0 / b0))
                rc = math.log(px[i] / px[i - 1])
                if abs(rc - rt) > FX_DISC:
                    if dd.resolution_starved(px[:i]):
                        res.verdict = REFUSED_RESOLUTION
                        res.seams_after = len(dd.seam_indices(px))
                        res.notes.append("pre-seam segment resolution-starved "
                                         f"(> {dd.RESOLUTION_MAX_ZERO_SHARE:.0%} "
                                         "unchanged closes)")
                        return res
                    px = apply_at(px, i, math.exp(rc - rt))
                    res.used.append("fx_triangulation")
    left = dd.seam_indices(px)                                    # step 5
    res.seams_after = len(left)
    if left:
        res.verdict = REFUSED_UNEXPLAINED
        res.notes.append(f"{len(left)} seam(s) no dated record explains; "
                         "refetch (CL-39 sub-ruling 3)")
        return res
    res.verdict = REPAIRED
    res.series = list(zip(dates, px))
    return res


def _on_trading_days(symbol, pair, dates, la, lb, usd_leg, clock_of, seam_stamps=()):
    """Step 3's inputs on TRADING days (CL-416): ([cross day per index, None
    where held], (leg A on days, its seam days), (leg B ...)), or a note saying
    why step 3 does not run. Every series is placed by its OWN reading, so a
    cross a day late against aligned legs is compared on the day it means.

    The cross's clock is read with its seams' own returns LEFT OUT
    (R-CL416-3, self-resolved): a x1000 return is no clock's, and with it in
    the quarter's correlation collapses, so the quarter reads UNRELATED and no
    seam could ever be triangulated — the gate's first form of I6 failed on
    exactly that (research/R-CL416-clock-joins.md §4)."""
    from adaptive_apex.series import series_clock as sc
    clock_of = clock_of or getattr(usd_leg, "clock_of", None)
    leg_symbol = getattr(usd_leg, "leg_symbol", None)
    if clock_of is None or leg_symbol is None:
        return ("step 3 not run: no clock reading for the cross and its legs, "
                "and the vendor's stamps are not read (CL-416)")
    try:
        import inspect
        takes = "exclude" in inspect.signature(clock_of).parameters
        rx = (clock_of(symbol, exclude=tuple(seam_stamps)) if takes
              else clock_of(symbol))
        legs = []
        for ccy, (m, seams) in ((pair[:3], la), (pair[3:], lb)):
            sym = leg_symbol(ccy)
            if sym is None:
                return f"step 3 not run: no leg symbol for {ccy} (CL-416)"
            rd = clock_of(sym)
            on = dict(sc.align(sorted(m.items()), rd, kind="close").pairs)
            sd = set()
            for s in seams:
                lag = rd.lag_on(s)
                if lag is not None:
                    sd.add(sc._shift(s, lag))
            legs.append((on, sd))
    except Exception as exc:          # named, never silent (R4 (b))
        return f"step 3 not run: clock reading failed: {type(exc).__name__}: {exc}"[:200]
    day_of = []
    for d in dates:
        lag = rx.lag_on(d[:10])
        t = None if lag is None else sc._shift(d[:10], lag)
        if t is not None and rx.weekdays_only and sc._day(t).weekday() >= 5:
            t = None
        day_of.append(t)
    return day_of, legs[0], legs[1]


def cache_usd_leg(cache_dir: str) -> Callable[[str], Optional[Tuple[Dict[str, float], set]]]:
    """A `usd_leg` reading the daily fx cache (`{CCY}USD_FOREX_daily.csv`,
    else `USD{CCY}_FOREX_daily.csv` inverted). An explicit memo, never a
    process-global default argument (the break-test's `_usd_rate` hazard).

    F14 / CL-1674 (2026-12-24, session A5): where BOTH files are cached, the
    one whose newest bar is LATER is read (the direct one on a tie, as
    before). Until then the direct file was read whenever it existed, so a
    fresh `USDCAD` (2026-12-23) sat behind a stale `CADUSD` (2026-12-08) and
    every CAD conversion stood on a rate 15 days old. The two are separate
    vendor series of one rate: on the live cache their days in common agree
    to a median relative gap of 6e-5 to 3e-3 by currency
    (`research/data/R-CL1674/legs_2026-12-24.txt`), so reading the fresher
    one moves the date, not the level. One file is read whole, never a day
    of each (no seam is made at a switch). `leg_symbol` names the file read."""
    memo: Dict[str, Optional[Tuple[Dict[str, float], set]]] = {}
    chosen: Dict[str, Optional[str]] = {}

    def _read(path: str) -> List[Tuple[str, float]]:
        out = []
        with open(path, encoding="utf-8") as fh:
            head = fh.readline().strip().split(",")
            col = (head.index("value") if "value" in head else
                   head.index("close") if "close" in head else len(head) - 1)
            for line in fh:
                parts = line.strip().split(",")
                try:
                    v = float(parts[col])
                except (ValueError, IndexError):
                    continue
                if v > 0 and math.isfinite(v):
                    out.append((parts[0][:10], v))
        return out

    def leg(ccy: str):
        if ccy in memo:
            return memo[ccy]
        got, best, best_sym = None, None, None
        for name, inv, sym in ((f"{ccy}USD_FOREX_daily.csv", False, f"{ccy}USD.FOREX"),
                               (f"USD{ccy}_FOREX_daily.csv", True, f"USD{ccy}.FOREX")):
            p = os.path.join(cache_dir, name)
            if not os.path.exists(p):
                continue
            rows = _read(p)
            newest = max((d for d, _ in rows), default="")
            if best is not None and newest <= best:
                continue                          # CL-1674: the fresher leg; direct on a tie
            vals = [(d, (1.0 / v if inv else v)) for d, v in rows]
            seam_dates = {vals[i][0] for i in dd.seam_indices([v for _, v in vals])}
            got, best, best_sym = (dict(vals), seam_dates), newest, sym
        memo[ccy] = got
        chosen[ccy] = best_sym
        return got

    def leg_symbol(ccy: str) -> Optional[str]:
        """The vendor symbol of the file `leg(ccy)` reads, for its clock."""
        if ccy not in chosen:
            leg(ccy)
        return chosen.get(ccy)

    def clock_of(symbol: str, exclude=()):
        """CL-410's clock reading of `symbol` in this same cache (CL-416),
        `exclude` the return dates left out of the reading."""
        from adaptive_apex.series.series_clock import reading_for
        return reading_for(symbol, cache_dir=cache_dir, exclude=exclude)

    leg.leg_symbol = leg_symbol
    leg.clock_of = clock_of
    return leg
