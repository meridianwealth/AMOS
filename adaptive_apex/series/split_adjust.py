"""Adjust a series for its vendor split records — where, and only where, the
data confirm the record and could not be read the other way.

F70 `DATA-GAP-OPEN-ITEMS` (CL-213; CL-40 sub-rulings (i) and (ii), ledger
addendum 665). The records come from `data_vendors/split_records.py`.

THE GAP, NAMED (R3). EODHD's intraday bars are unadjusted, the seam line is
e^3, and a real split is log 0.69 (2:1) to 2.30 (10:1): 97 of 98 raw split
jumps in the cached US 1h series passed station 1 untouched, on 87 of 431
series (20%), each a one-bar "return" of -50% to -90% that no market made.
CL-40's repair cannot reach them — it runs only where a seam above e^3 is
found — so the loop hunted, and judged, on them.

THE RULE. A record is APPLIED (every bar before the chosen bar scaled by
its CRSP factor, `seam_repair.apply_at`) only when the RULED MATCH admits it
— `seam_repair.matched_index` within +-3 bars and the provisional 25%
tolerance (`MATCH_WIN`, `MATCH_TOL`, sub-ruling (ii)), imported, never
re-derived — the bar is the likeliest within that window in its OWN noise
units (`_likeliest_bar`), and then ONE of two readings confirms it:

* **the witness** (intraday series whose daily field is the vendor's
  adjusted close, i.e. `.US`): the vendor's split-ADJUSTED daily series for
  the same instrument. Raw across the event, this series' ratio to it falls
  by the split factor; already adjusted, it stays flat (`witness_shift`).
  It may confirm only when |log factor| >= `WITNESS_MIN_LOG` (a dividend in
  the window cannot fake it), the chosen bar is the window's DOMINANT move in
  the split's direction, and the split stands `WITNESS_PLACE_K` of that
  bar's robust deviations (placing it is not a guess). A flat ratio reads
  ALREADY_ADJUSTED. CL-40's ruled step 3 triangulates the same way for FX.
* **the noise rule** (everything else — non-US daily, or no witness): the
  jump is nearer the record than zero; |log factor| is at least `NOISE_K`
  robust deviations of the comparable bars before it (session-opening bars
  where the event opens a session) and at least `NOISE_MIN_LOG`; and the jump
  lies within `RESID_K` deviations of the ratio.

A `.US` DAILY series is never adjusted at all (`market_data._split_adjusted`):
its field is the vendor's adjusted close, so a record can only corrupt it.

WHY, MEASURED. Sub-ruling (ii) owed this (*"provisional, measured once split
records are cached"*). On 104 real vendor records against series whose state
is read from the data (`research/R-F70-data-gap-acts.md` §2): the ruled match
ALONE applies all 104 raw splits and **writes a false jump into 26 of 104
already-adjusted series** (25%; 24 of them ratios under 1.25, where the 0.223
log tolerance cannot tell a split from no jump). This rule: **98 of 104 raw
applied (93 by the witness), 0 of 104 adjusted touched**; the 6 left raw are
refused by a stated reason and stay as the vendor served them. Planted
(`scripts/mc_f70_data_acts.py`): the ruled match alone touches 673 of 1,680
adjusted worlds; this rule touches none, on the two fixed seeds and on ten
seeds no design had seen. SEVEN DESIGNS were tried and are counted in the
note: the residual line on all-bar noise lost 61 real splits (session-aware
noise repaired it); a witness-path residual guard lost 18 real splits and was
REVERTED; two confirmations failed as pre-registered and were recorded, not
re-run. The ruled tolerance is unchanged and `seam_repair` is not edited:
everything here only REFUSES more. R-F70-1, self-resolved and PROVISIONAL.

WHAT IT DOES THAT A CHECK DOES NOT REQUIRE. It returns the series USABLE
rather than refusing it, says per record which reading decided and why, and
leaves a raw jump no record explains exactly where it was — station 1's
checks still read the adjusted series afterwards.

R1 for every constant is beside it. `NOISE_K` 8 and `RESID_K` 2: selected by
a criterion written before the sweep (zero planted corruption, zero real
corruption, then the most real raw splits applied, ties to the smaller K)
over K in 4..8 and R in 1..3; K 6 failed its unseen confirmation seed and the
pre-registered fallback took 8.

THE WINDOW (CL-243, ledger addendum of 2026-10-14). The witness skips
`WITNESS_GAP` days each side of the RECORDED date and needs three each side,
so for the first four trading days after a split it cannot read, the record
fell to the noise rule, and 45 of the 192 real records it eventually applies
were served RAW (log jump 0.118 to 2.303) - longer wherever the daily witness
lags the intraday cache, which it does (TELWY.US on 2026-10-14: 1h to 10-13,
daily to 10-09). Two additions, both consulted ONLY where the primary witness
returns None, so no record it decides can move:

* **the seam reading** (`witness_shift_at_seam`): the same shift, split at the
  MATCHED BAR rather than the recorded date, every bar measured against its
  own day's witness close and pooled by MEDIAN. Splitting at the bar removes
  the date drift the gap guarded against; pooling bars, not days, is what
  lets one session read, because the characteristic bad print beside a split
  is a STALE price from the other side of it (VWDRY.US 2021-05-07 19:30, bit-
  identical to the day before), whose error is the whole |log factor|, and a
  median of k bars survives floor((k-1)/2) of them (breakdown ~50%: Hubert,
  Rousseeuw and Van Aelst 2008).
* **the hold** (`PENDING`): where the primary witness cannot read YET (its
  before side full, its after side short of `WITNESS_GAP` + 3 witnessed
  sessions) and no seam reading decided - absent, thin, or inconclusive,
  because one session's median carries that session's drift against its
  close - and the noise rule does not apply the record, the series is served
  CUT before the matched bar: no value rather than a raw jump or an
  unconfirmed repair. It releases by itself once the primary reads. CRSP's
  rule for a gap it cannot read (*"all adjusted values are set to missing"*)
  and the high-frequency cleaning literature's (delete, never repair:
  Barndorff-Nielsen, Hansen, Lunde and Shephard 2009; Brownlees and Gallo
  2006). A first design held only where the witness LAGGED the series and
  failed its pre-registered planted gate on that drift (`artifacts/
  cl243_2026-10-14/preregistration_prod18.md` section 2); it was dropped.

Measured on the real cache (`scripts/measure_cl243_split_window.py`: every
1h and 15m `.US` series with records, each record read as of each of its
first 12 trading days, the witness lagging by 0, 1 and 2 days): record-days
served with the raw jump fall from 180 / 225 / 268 to 0 / 0 / 0, with no
verdict, bar or reading changed on any full series and no corruption at any
as-of day; the price is 0 / 45 / 90 held record-days on real splits, and
8 / 12 / 16 on two records that never apply, both intervals counted
(KAOOY.US 2026-06-30, a 1.2 the noise floor never decides; GSK.US
2022-07-22), each released once the primary reads. `research/R-CL243-split-witness-window.md`.

DETERMINISM. Pure functions of their arguments.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.series.seam_repair import (MATCH_TOL, MATCH_WIN, Record,
                                              apply_at, matched_index)

NOISE_K = 8.0
RESID_K = 2.0
#: The witness (condition W): days each side of the event, the gap left
#: around it, and the tolerance. R1 — chosen a priori: five trading days of
#: daily-aligned ratios each side give a median robust to one bad print; two
#: days are skipped each side so an after-hours bar carrying the post-split
#: price (SMERY, 2026-06-22 20:00) sits outside both windows; the tolerance is
#: the ruled 25% of the ratio (`MATCH_TOL`'s own fraction), as a share of
#: |log factor|.
WITNESS_DAYS = 5
WITNESS_GAP = 2
WITNESS_TOL = 0.25
#: The smallest |log factor| the witness may CONFIRM raw on. R1 — chosen a
#: priori: the vendor's adjusted daily series is also DIVIDEND-adjusted, so an
#: ex-dividend inside the windows shifts the ratio by its yield (a quarterly
#: dividend is well under 10%); below a 1.105 ratio the witness could read a
#: dividend as a split, and the record falls back to the noise rule.
WITNESS_MIN_LOG = 0.1
#: The witness proves the DAY; placing the adjustment on a BAR needs the split
#: to stand this many of that bar's own robust sd. R1 — chosen a priori: a
#: split smaller than three overnight deviations can be cancelled by one
#: opposite move, and the bar it lands on is then a guess (planted, seed 71).
WITNESS_PLACE_K = 8.0
#: The noise-only path (no witness: non-US daily) applies only splits of at
#: least this |log factor|. R1 — chosen a priori: below a 1.5 ratio one real
#: bar of that size beside the record fakes it on an already-adjusted series
#: (planted, seed 739539: a -9.5% day beside a 1.1 record); log 1.5 needs a
#: 50% one-bar move to fake.
NOISE_MIN_LOG = math.log(1.5)
#: CL-243: the fewest BARS either side of the seam the seam reading pools.
#: R1 - chosen a priori: three is the smallest sample whose median one bad
#: print cannot move (breakdown floor((k-1)/2) >= 1); one US session holds
#: 7 1h bars and 26 15m bars, so a single session already clears it.
SEAM_MIN_BARS = 3
SIGMA_BARS = 60
MIN_RETURNS = 10

APPLIED = "APPLIED"
OUTSIDE = "OUTSIDE_SPAN"
ALREADY_ADJUSTED = "ALREADY_ADJUSTED"
DISAGREES = "DISAGREES"
UNDISCRIMINATED = "UNDISCRIMINATED"
NOT_THE_RATIO = "NOT_THE_RATIO"
#: CL-243: not yet readable - the series is served cut before the record's
#: matched bar until the witness catches up (`adjust`).
PENDING = "PENDING"
RECORD_VERDICTS = (APPLIED, OUTSIDE, ALREADY_ADJUSTED, DISAGREES,
                   UNDISCRIMINATED, NOT_THE_RATIO, PENDING)
#: Which reading decided a record (`RecordReading.by`).
BY_NOISE = "noise"
BY_WITNESS = "witness"
BY_WITNESS_SEAM = "witness_seam"
DECIDED_BY = (BY_NOISE, BY_WITNESS, BY_WITNESS_SEAM)

BASIS = ("F70 split adjustment: the ruled CL-40 match (+-3 bars, 25%), the "
         "likeliest bar in its own noise, then the adjusted-daily witness "
         "(dominant bar, >= 8 sd) or the noise rule (>= 8 sd, >= log 1.5, "
         "residual <= 2 sd); .US daily never adjusted (R-F70-1, provisional)")


@dataclass(frozen=True)
class RecordReading:
    effective_date: str
    ratio: float
    verdict: str
    bar: Optional[str]
    residual: Optional[float]
    z: Optional[float]
    by: str = BY_NOISE       # which reading decided: `DECIDED_BY`

    def as_dict(self) -> dict:
        return {"date": self.effective_date, "ratio": round(self.ratio, 6),
                "verdict": self.verdict, "bar": self.bar, "by": self.by,
                "residual": None if self.residual is None else round(self.residual, 4),
                "z": None if self.z is None else round(self.z, 2)}


@dataclass
class Adjustment:
    symbol: str
    series: List[Tuple[str, float]]
    readings: List[RecordReading] = field(default_factory=list)

    @property
    def applied(self) -> int:
        return sum(1 for r in self.readings if r.verdict == APPLIED)

    @property
    def held(self) -> int:
        """Records read PENDING; the series is cut before the earliest."""
        return sum(1 for r in self.readings if r.verdict == PENDING)

    def as_dict(self) -> dict:
        return {"symbol": self.symbol, "applied": self.applied,
                "held": self.held,
                "records": [r.as_dict() for r in self.readings], "basis": BASIS}


def _opens_session(dates: Sequence[str], j: int) -> bool:
    return j > 0 and dates[j][:10] != dates[j - 1][:10]


def robust_sigma(px: Sequence[float], i: int, n: int = SIGMA_BARS,
                 dates: Optional[Sequence[str]] = None) -> Optional[float]:
    """1.4826 x MAD of the log returns of the `n` COMPARABLE bars before i.

    Comparable: where bar i OPENS a session (its date differs from the bar
    before — every daily bar, and the first intraday bar of a day), only
    session-opening bars are used, because that return carries the overnight
    move and a split lands there. Measured, not assumed: with all intraday
    bars as the yardstick, condition 4 refused 61 of 104 real raw splits (the
    split bar's overnight move is several hourly deviations), and the planted
    worlds had not modelled the gap (`research/R-F70-data-gap-acts.md` §2)."""
    if dates is not None and _opens_session(dates, i):
        idx = [j for j in range(i - 1, 0, -1) if _opens_session(dates, j)][:n]
    else:
        idx = list(range(max(1, i - n), i))
    r = [math.log(px[j] / px[j - 1]) for j in idx
         if px[j] > 0 and px[j - 1] > 0]
    if len(r) < MIN_RETURNS:
        return None
    m = statistics.median(r)
    s = 1.4826 * statistics.median([abs(x - m) for x in r])
    return s if s > 0 else None


def _likeliest_bar(px: Sequence[float], dates: Sequence[str], i: int,
                   factor: float, bj: int, resid: float) -> Tuple[int, float]:
    """Among the bars the RULED match admits (within +-MATCH_WIN of i and
    within MATCH_TOL of the record), the one whose residual is smallest in
    units of THAT bar's own noise (`robust_sigma`, session-aware). The ruled
    `matched_index` takes the closest jump in raw log units, which put an
    adjustment one bar off when the event landed on a session-opening bar
    with a large overnight move and a quiet in-session neighbour happened to
    sit nearer the ratio (planted, seed 71: intraday, ratio 1.25, sd 4%).
    The ruled window and tolerance are unchanged; only the choice WITHIN
    them is the likelihood one. Falls back to the ruled choice where no
    candidate's noise can be read."""
    lf = math.log(factor)
    best, best_bj, best_res = math.inf, bj, resid
    for j in range(max(1, i - MATCH_WIN), min(len(px), i + MATCH_WIN + 1)):
        if not (px[j] > 0 and px[j - 1] > 0):
            continue
        r = abs(math.log(px[j] / px[j - 1]) - lf)
        if r > MATCH_TOL:
            continue
        sig = robust_sigma(px, j, dates=dates)
        if not sig:
            return bj, resid
        if r / sig < best:
            best, best_bj, best_res = r / sig, j, r
    return best_bj, best_res


def _dominant(px: Sequence[float], i: int, bj: int, lf: float) -> bool:
    """Is bar bj the largest move in the record's direction within the ruled
    window around i? A split is the day's extraordinary bar; a candidate
    that is not the window's dominant move is a neighbour standing in for a
    true bar the tolerance excluded."""
    sgn = 1.0 if lf > 0 else -1.0
    best, arg = -math.inf, None
    for j in range(max(1, i - MATCH_WIN), min(len(px), i + MATCH_WIN + 1)):
        if px[j] > 0 and px[j - 1] > 0:
            v = sgn * math.log(px[j] / px[j - 1])
            if v > best:
                best, arg = v, j
    return arg == bj


def witness_shift(dates: Sequence[str], px: Sequence[float],
                  witness: Mapping[str, float], effective_date: str) -> Optional[float]:
    """Condition W's reading: log(median q after / median q before), where
    q is a day's last bar of THIS series over the witness's value that day.

    The witness is the vendor's split-ADJUSTED daily series for the same
    instrument. If this series is raw across the event, q falls by the split
    factor (the witness has no jump, this series does): the shift reads
    log(factor). If it is already adjusted, q is flat: the shift reads ~0.
    WITNESS_GAP days each side are skipped so a bar printed after hours with
    the post-split price cannot sit in the 'before' window."""
    last: Dict[str, float] = {}
    for d, p in zip(dates, px):
        last[d[:10]] = p
    days = sorted(x for x in last
                  if (witness.get(x) or 0) > 0 and last[x] > 0)
    before = [x for x in days if x < effective_date]
    after = [x for x in days if x >= effective_date]
    b = before[-(WITNESS_GAP + WITNESS_DAYS):len(before) - WITNESS_GAP]
    a = after[WITNESS_GAP:WITNESS_GAP + WITNESS_DAYS]
    if len(b) < 3 or len(a) < 3:
        return None
    qb = statistics.median(math.log(last[x] / witness[x]) for x in b)
    qa = statistics.median(math.log(last[x] / witness[x]) for x in a)
    return qa - qb


def witness_shift_at_seam(dates: Sequence[str], px: Sequence[float],
                          witness: Mapping[str, float], seam: int
                          ) -> Optional[Tuple[float, int, int]]:
    """CL-243's reading: (shift, bars before, bars after), or None where a
    side is empty. The caller requires `SEAM_MIN_BARS` each side.

    q per BAR is log(bar / the witness close of that bar's day). AFTER: every
    bar from the seam bar on, over at most `WITNESS_DAYS` witnessed days.
    BEFORE: every bar of the last `WITNESS_DAYS` witnessed days strictly
    before the seam bar's day - the seam day's own earlier bars sit on
    neither side. The shift is median(after) - median(before).

    * Split at the BAR, not the recorded date: the ruled match has already
      said where the jump is, so a vendor date a day out (Ince and Porter
      2006 report wrong-dated splits; SMERY.US's post-split price printed at
      20:00 the day before) cannot put a contaminated day in a window - no
      gap is needed to guard it.
    * After the seam the adjusted close and the traded price are the same
      quantity (the adjustment applies to prices BEFORE the ex-date - CRSP),
      so a raw series reads log(factor) and an adjusted one ~0.
    * A SHIFT, not a level: anything common to both windows cancels -
      dividends since, and a LATER split this series is still raw for.
    * Pooled over BARS: one session's bars are enough, and a stale print from
      the other side of the split is one bar of many, which the median
      absorbs; a per-day reading of the day's LAST bar reads exactly the bar
      a stale print takes (VWDRY.US 2021-05-07)."""
    if not 0 < seam < len(dates):
        return None
    seam_day = dates[seam][:10]
    after: List[float] = []
    after_days: List[str] = []
    before: List[Tuple[str, float]] = []
    for k, (d, p) in enumerate(zip(dates, px)):
        day = d[:10]
        w = witness.get(day) or 0
        if w <= 0 or p <= 0:
            continue
        if k >= seam:
            if day not in after_days:
                if len(after_days) >= WITNESS_DAYS:
                    break
                after_days.append(day)
            after.append(math.log(p / w))
        elif day < seam_day:
            before.append((day, math.log(p / w)))
    keep = set(sorted({d for d, _ in before})[-WITNESS_DAYS:])
    b = [q for d, q in before if d in keep]
    if not b or not after:
        return None
    return statistics.median(after) - statistics.median(b), len(b), len(after)


def _primary_waits(dates: Sequence[str], px: Sequence[float],
                   witness: Mapping[str, float], effective_date: str) -> bool:
    """Is `witness_shift` unable to read only because its AFTER side is not
    yet full - its before side full, so it WILL read once `WITNESS_GAP` + 3
    witnessed sessions at or after the record exist? The same day lists as
    `witness_shift`. False where the before side is short (it may never
    read) - a hold must end by itself."""
    last: Dict[str, float] = {}
    for d, p in zip(dates, px):
        last[d[:10]] = p
    days = [x for x in sorted(last) if (witness.get(x) or 0) > 0 and last[x] > 0]
    before = sum(1 for x in days if x < effective_date)
    after = sum(1 for x in days if x >= effective_date)
    need = WITNESS_GAP + 3
    return before >= need and after < need


def read_record(px: Sequence[float], dates: Sequence[str], rec: Record,
                witness: Optional[Mapping[str, float]] = None
                ) -> Tuple[RecordReading, Optional[int]]:
    """One record against one series: the verdict, and the bar to apply at."""
    ratio = 1.0 / rec.factor
    i = next((k for k, d in enumerate(dates) if d[:10] >= rec.effective_date), None)
    if i is None or i == 0:
        return RecordReading(rec.effective_date, ratio, OUTSIDE, None, None, None), None
    bj, resid = matched_index(px, i, rec.factor)
    if bj is None or resid > MATCH_TOL:
        return RecordReading(rec.effective_date, ratio, DISAGREES,
                             dates[bj] if bj else None,
                             None if bj is None else resid, None), None
    bj, resid = _likeliest_bar(px, dates, i, rec.factor, bj, resid)
    e = math.log(rec.factor)
    hold = False
    if witness and abs(e) >= WITNESS_MIN_LOG:     # condition W, first
        w = witness_shift(dates, px, witness, rec.effective_date)
        by = BY_WITNESS
        if w is None:
            # CL-243: consulted ONLY where the primary cannot read, so no
            # record the primary decides can move. If no reading decides
            # below and the primary will read once its after side fills, the
            # record is HELD rather than left to the noise rule.
            hold = _primary_waits(dates, px, witness, rec.effective_date)
            seam = witness_shift_at_seam(dates, px, witness, bj)
            if seam is not None and min(seam[1], seam[2]) >= SEAM_MIN_BARS:
                w, by = seam[0], BY_WITNESS_SEAM
        if w is not None:
            if abs(w - e) <= WITNESS_TOL * abs(e) and abs(w - e) < abs(w):
                # The witness proves the DAY is raw; the BAR must also be the
                # window's dominant move in the split's direction, or a quiet
                # neighbour inside the ruled tolerance takes the adjustment
                # when the true bar's overnight move put it outside (planted,
                # seeds 71 and 739538). Refused, the series stays raw.
                sig_b = robust_sigma(px, bj, dates=dates)
                if (not _dominant(px, i, bj, e) or not sig_b
                        or abs(e) < WITNESS_PLACE_K * sig_b):
                    return RecordReading(rec.effective_date, ratio, NOT_THE_RATIO,
                                         dates[bj], resid, None, by), None
                return RecordReading(rec.effective_date, ratio, APPLIED,
                                     dates[bj], resid, None, by), bj
            if abs(w) <= WITNESS_TOL * abs(e):
                return RecordReading(rec.effective_date, ratio, ALREADY_ADJUSTED,
                                     dates[bj], resid, None, by), None
    reading, k = _noise_reading(px, dates, rec, bj, resid)
    if hold and reading.verdict != APPLIED:
        # CL-243's hold: the primary witness cannot read YET and no seam
        # reading decided (absent, thin, or inconclusive - one session's
        # median carries that session's drift against its close; design C,
        # which held only where the witness lagged, served a planted 1.25
        # split raw on exactly that). The noise rule's verdict here would
        # serve the raw jump (NOT_THE_RATIO on a clean split, UNDISCRIMINATED
        # under log 1.5). Neither: the series is cut before this bar until the
        # primary reads, at most `WITNESS_GAP` + 3 witnessed sessions. A record
        # the noise rule APPLIES stays applied, as on HEAD.
        return RecordReading(rec.effective_date, ratio, PENDING, dates[bj],
                             resid, reading.z, BY_WITNESS), None
    return reading, k


def _noise_reading(px: Sequence[float], dates: Sequence[str], rec: Record,
                   bj: int, resid: float) -> Tuple[RecordReading, Optional[int]]:
    """The noise rule, conditions 2-4 - HEAD's code, moved here unchanged so
    the hold can read its verdict."""
    ratio = 1.0 / rec.factor
    e = math.log(rec.factor)
    jump = abs(math.log(px[bj] / px[bj - 1]))
    if not resid < jump:                         # condition 2
        return RecordReading(rec.effective_date, ratio, ALREADY_ADJUSTED,
                             dates[bj], resid, None), None
    sig = robust_sigma(px, bj, dates=dates)
    z = abs(math.log(rec.factor)) / sig if sig else None
    if z is None or z < NOISE_K or abs(e) < NOISE_MIN_LOG:   # condition 3
        return RecordReading(rec.effective_date, ratio, UNDISCRIMINATED,
                             dates[bj], resid, z), None
    if resid > RESID_K * sig:                    # condition 4
        return RecordReading(rec.effective_date, ratio, NOT_THE_RATIO,
                             dates[bj], resid, z), None
    return RecordReading(rec.effective_date, ratio, APPLIED, dates[bj], resid, z), bj


def adjust(symbol: str, dated: Sequence[Tuple[str, float]],
           records: Sequence[Record],
           witness: Optional[Mapping[str, float]] = None) -> Adjustment:
    """The series with every confirmed record applied, oldest first. A record
    applied at bar j scales every earlier bar, so the jumps an older record
    is read against keep their log size."""
    s = [(d, float(p)) for d, p in dated]
    dates = [d for d, _ in s]
    px = [p for _, p in s]
    out = Adjustment(symbol, s)
    for rec in sorted(records, key=lambda r: r.effective_date):
        reading, bj = read_record(px, dates, rec, witness)
        out.readings.append(reading)
        if bj is not None:
            px = apply_at(px, bj, rec.factor)
    cut = min((dates.index(r.bar) for r in out.readings if r.verdict == PENDING),
              default=None)
    if out.applied or cut is not None:
        # CL-243: a held record serves the series cut BEFORE its matched bar
        # - what is served is what is confirmed, and nothing after it.
        out.series = list(zip(dates, px))[:cut]
    return out


__all__ = ["adjust", "read_record", "robust_sigma", "Adjustment",
           "RecordReading", "RECORD_VERDICTS", "NOISE_K", "SIGMA_BARS",
           "MATCH_WIN", "MATCH_TOL", "witness_shift", "witness_shift_at_seam",
           "SEAM_MIN_BARS", "PENDING", "DECIDED_BY", "BY_NOISE", "BY_WITNESS",
           "BY_WITNESS_SEAM"]
