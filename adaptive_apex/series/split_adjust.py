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
everything here only REFUSES more. R-F70-1, RATIFIED (Hussain, ledger
addendum 722: every self-resolved provisional of addendum 695).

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
The hold is R-CL243-1, RATIFIED (Hussain, ledger addendum 722: every
self-resolved provisional of addendum 711).

THE PRINT FROM THE OTHER SIDE (F70 follow-up, 2026-10-15). A split applied
at its bar can still leave ONE print from the other side of it standing in
the seam's first sessions: a stale pre-split price after the seam (VWDRY.US
2021-05-07 19:30, bit-identical to the day before), or a post-split price
before the chosen bar. Whichever bar the adjustment lands on, that print
sits a whole split factor off the bars beside it - two false returns of the
split's size (VWDRY.US: +1.54 then -1.60, served on every read). No bar
choice removes it, because either choice leaves one bar on the wrong side,
so it is DELETED from the served series (`misplaced_prints`), never
repaired: the same rule as the hold's cut, and the cleaning literature's
cited above. Measured: 1 of 192 applied real records (VWDRY.US, full series
and all 12 as-of days); planted, the round trips the break test counted
independent of `SEAM_MIN_BARS` (`artifacts/breaktest_provisionals_2026-10-14/
thresholds/seam_planted*`). `research/R-CL243-split-witness-window.md` §6.

THE WITNESS NOT YET RESCALED (CL-261). Every reading above trusts the daily
witness to be the vendor's ADJUSTED close already rescaled for the split.
EODHD recomputes it from its corporate-action table at an undocumented lag;
a witness fetched before then carries the split itself, both readings read
~0 and a raw split read ALREADY_ADJUSTED was served raw.
`witness_unrescaled` reads the witness's OWN move across the record; where
it is the split, the record is HELD while the primary could not read yet
(the vendor refetch is whole, so a rescale arrives by itself). It is never
decided on that witness - "raw with a lagging witness" and "adjusted with a
real move of the split's size" are the same data on the day - and after the
hold the witness is read as before.
`research/R-CL243-split-witness-window.md` §7.

R-F70-5 (the deletion) and R-CL261-1 (the hold) are RATIFIED (Hussain, ledger
addendum 735).

TWO STATED LIMITS, each re-opened by any real-cache instance (F70 close,
2026-10-15). CL-273 - RULED A (Hussain, addendum 737): the seam reading can
misread a thin or drifting first session both ways (an adjusted series
applied, a raw split read adjusted); a guard that holds what the series' own
jump does not confirm removed the second half at a cost in held adjusted
series and was not taken (`artifacts/cl273_ab_2026-10-15/`). CL-272 -
self-resolved, IN FORCE, AWAITING PRESENTATION (R-CL272-1): a split whose own
bar carries a market move against it, with a move of the split's size beside
it in the ruled window, can be placed one to three bars off; refusing when
the chosen bar's own move contradicts the split refused as many CORRECT
placements as wrong ones (`artifacts/f70_close_2026-10-15/prereg_cl272.md`).
Neither has been seen on the real cache.

DETERMINISM. Pure functions of their arguments.
"""

from __future__ import annotations

import bisect
import math
import statistics
from dataclasses import dataclass, field, replace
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
#: R-CL243-2, RATIFIED (Hussain, ledger addendum 715) on a RESTATED reason:
#: three is a TRADE against session drift, not a breakdown floor. Measured
#: (`artifacts/breaktest_provisionals_2026-10-14/thresholds/`, `seam_*`):
#: real-cache record-days served raw fall 28 / 22 / 13 / 3 / 0 for k = 1..5,
#: and in the ruling's words "higher k misreads more drifted sessions as
#: splits"; 5 was the alternative offered and not taken. The first reason
#: given (a median of three survives one bad print) is true and does not
#: decide k: a thin first session with two stale prints of three still reads
#: ALREADY_ADJUSTED at k = 3 - the cost the ruling accepted.
SEAM_MIN_BARS = 3
#: How far after an applied split's bar a print from the other side of it is
#: looked for, in sessions (the seam's own and the next). R1 - chosen a
#: priori: VWDRY.US's stale print sat on the seam session's last bar (six
#: hourly bars after the seam, outside the ruled +-3), and the bar the
#: adjustment lands on can be the NEXT session's first (planted, seed
#: 20261014), so one session would miss a print the choice put before it.
MISPLACED_SESSIONS = 2
#: How near the split's size each step into and out of such a print must be,
#: as a share of |log factor|. R1 - derived from planted data: a stale print
#: carries the split PLUS the market's move since it was printed, so its two
#: steps differ (seed 20261013, ratio 1.25 at 1% hourly: +0.174 in, -0.150
#: out on a split of 0.223 - outside `WITNESS_TOL`'s 25%). At one half both
#: steps are still at least half the split, opposite in sign and adjacent,
#: and the split must stand `WITNESS_PLACE_K` deviations, so each step is at
#: least four: the twin with nothing stale lost no bar (gate S8b).
MISPLACED_TOL = 0.5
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
#: CL-261: the witness moved with this series by the split's size while the
#: primary could not read yet; the record is HELD (never decided on it).
BY_WITNESS_UNRESCALED = "witness_unrescaled"
#: CL-1114 (R-CL1114-1, PROVISIONAL): the witness's one-session step at the
#: record's date decided a record HEAD's readings left raw (`witness_step`).
BY_WITNESS_STEP = "witness_step"
#: CL-1114 (R-CL1114-1, PROVISIONAL): whether `adjust` consults `witness_step` by default. OFF until
#: R-CL1114-1 AND the S4 §46.3 repair are ruled: S4 (`scripts/mc_f70_data_acts.py`) bars an intraday
#: split under the noise line from being applied, and the located step applies exactly those, every
#: one exact (research/R-CL1114-1-located-witness.md sections 22-29; results 9c84b49b). Turning it on
#: is that ruling's act, never a build's (R3). A caller may pass `located_step=True` to read it.
#: *Dated note, 2026-12-22 (session A7, F70): RULED by Hussain, ledger addendum 1845 (R-CL1114-1 and
#: the S4-B' §46.3 repair, "YES FOR 8"); S4-B' landed alone at 2ab99502. Landed 2026-12-23 after
#: the S9 re-plant (R-CL1520-1, addendum 1916, f6266ddf) and R-CL1522-1 (E0, addendum 1921). ON by default.
#: A caller may still pass `located_step=False` to read the series as before.*
LOCATED_STEP = True
#: the readings that decide by default. `BY_WITNESS_STEP` joined them with the ruling that turned
#: `LOCATED_STEP` on (ledger addendum 1845).
DECIDED_BY = (BY_NOISE, BY_WITNESS, BY_WITNESS_SEAM, BY_WITNESS_UNRESCALED, BY_WITNESS_STEP)

BASIS = ("F70 split adjustment: the ruled CL-40 match (+-3 bars, 25%), the "
         "likeliest bar in its own noise, then the adjusted-daily witness "
         "(dominant bar, >= 8 sd; refused where it carries the split itself) "
         "or the noise rule (>= 8 sd, >= log 1.5, residual <= 2 sd); a print "
         "from the other side of an applied split deleted; .US daily never "
         "adjusted (R-F70-1, ratified)")


@dataclass(frozen=True)
class RecordReading:
    effective_date: str
    ratio: float
    verdict: str
    bar: Optional[str]
    residual: Optional[float]
    z: Optional[float]
    by: str = BY_NOISE       # which reading decided: `DECIDED_BY`
    #: bars deleted from the served series as prints from the other side of
    #: this applied split (`misplaced_prints`)
    dropped: Tuple[str, ...] = ()

    def as_dict(self) -> dict:
        return {"date": self.effective_date, "ratio": round(self.ratio, 6),
                "verdict": self.verdict, "bar": self.bar, "by": self.by,
                "residual": None if self.residual is None else round(self.residual, 4),
                "z": None if self.z is None else round(self.z, 2),
                "dropped": list(self.dropped)}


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


def witness_unrescaled(witness: Mapping[str, float], effective_date: str,
                       e: float) -> bool:
    """CL-261: does the witness ITSELF carry the split? Its own log move from
    the last witnessed session before the record to the first at or after it
    is NEARER the record's log factor than zero - the midpoint, the boundary
    between the two hypotheses, which is where the noise guard below makes
    it safe. (Design 1 also required `WITNESS_TOL` of the factor; a day's
    market move on top of the split put a lagging witness outside it -
    planted seeds 20261531 and 20261533, 10 raw splits read ALREADY_ADJUSTED.)

    An adjusted close rescaled for the split has no jump there; one the
    vendor has not yet recomputed is the raw close and jumps by the factor,
    and then the witness and this series move together: both readings read
    ~0 and call a raw split ALREADY_ADJUSTED. A genuine one-session move of
    the split's size on the split's own day is the false positive; measured
    on every cached `.US` witness, 5 of 1,277 records read this way, all
    before 2020 (fault CL-261's row) - and a refusal only HOLDS the record
    while young, which serves nothing unconfirmed and corrupts nothing.
    So the split must also stand `WITNESS_PLACE_K` of the witness's own
    daily robust deviations (the `SIGMA_BARS` sessions before the record),
    the bar this series' own jump must clear to be placed: below it a split
    is an ordinary day's move and the witness's move says nothing (planted,
    seed 20261013: without it, 36 adjusted worlds at ratio 1.128 and 4%
    hourly noise were held on a witness that was rescaled)."""
    days = sorted(d for d, v in witness.items() if (v or 0) > 0)
    before = [d for d in days if d < effective_date]
    after = [d for d in days if d >= effective_date]
    if not before or not after:
        return False
    m = math.log(witness[after[0]] / witness[before[-1]])
    if not abs(m - e) < abs(m):
        return False
    hist = before[-(SIGMA_BARS + 1):]
    r = [math.log(witness[b] / witness[a]) for a, b in zip(hist, hist[1:])]
    if len(r) < MIN_RETURNS:
        return False
    med = statistics.median(r)
    sd = 1.4826 * statistics.median([abs(x - med) for x in r])
    return sd > 0 and abs(e) >= WITNESS_PLACE_K * sd


def misplaced_prints(dates: Sequence[str], px: Sequence[float], bj: int,
                     e: float) -> List[int]:
    """After a record is applied at bar `bj` (`px` ALREADY adjusted), the bars
    holding a print from the OTHER side of the split, to be deleted. Looked
    for from `MATCH_WIN` bars before `bj` to the end of the
    `MISPLACED_SESSIONS`-th session from `bj`, by two rules:

    * **a stale repeat** (after `bj`): a bar whose price IS a pre-split raw
      price from the `MISPLACED_SESSIONS` sessions before `bj` (to 1e-9 -
      what a stale print is: the last trade reported again; VWDRY.US 2021-05-07
      19:30 is bit-identical to the day before), and which sits nearer the
      median pre-split raw level than the median of the post-split bars kept
      before it (a level, not the last bar: a session can drift a third -
      planted seed 20261535 at 4% hourly noise). The
      identity is the evidence, so it needs no step back and holds at the
      series' end - where a tolerance alone deleted a real overnight gap
      (design 1, planted seed 20261540). *(Dated note, 2026-12-22, CL-1549,
      session A7, superseding "a pre-split raw price from the
      `MISPLACED_SESSIONS` sessions before `bj`" above: the identity now
      matches ONLY the raw price of the last pre-split bar, `bj - 1` - the
      last trade, which is what the text above says a stale print is. Matching
      any pre-split price deleted real bars: on a tick grid an equal price is
      ordinary (Harris 1991; Brownlees & Gallo 2006, "sequences of equal
      prices"), and where a 2-4% factor leaves the two levels side by side,
      prints that revisit a MID-session pre-split price were deleted - live,
      with the step on, 068270.KO 1h 3 bars and 15m 11, CNQ.TO 15m 4, all
      mid-session matches. Narrowed, those 18 stay and VWDRY.US's real stale
      print is still deleted; the pre-split LEVEL is still the median of
      those sessions (`research/R-CL1549-misplaced-prints-real-bars.md`).)*
    * **a closed round trip** (either side): a run stepping off the bar
      before it by the split's size (within `MISPLACED_TOL`) in the direction
      its side implies - stale after `bj` (-e), a post-split print the
      scaling took down before it (+e) - holding that level and stepping
      BACK by the split's size, the split standing `WITNESS_PLACE_K` of the
      run's first bar's own robust deviations - a round trip that size is
      not a market move. (Guarding on the placement bar's deviation instead
      deleted real round trips at 4% hourly noise - planted seed 20261013,
      14 rows - and was reverted; where the guard refuses, the print stays.)
      Never at the series' end: an unclosed step may be the market.
      *(Dated note, 2026-12-22, CL-1549, session A7, superseding "(either
      side)" and "stale after `bj` (-e)" above: the round trip is looked for
      BEFORE `bj` only. After `bj` a stale print is the last trade reported
      again, bit-identical, and the identity takes it; the round trip there
      added no catch in the F70 gate's stale worlds (S7, S8: stale bars
      deleted identical on seeds 20261013, 71, 739972, 20270303) and its only
      measured effect was real bars lost where its guard's robust deviation
      ran low on fat tails - 2 on seed 20270303 (part S, estimated 0.0117
      against a true 0.02, the split 0.095 clearing 8 x 0.0117 by 0.001) and
      24 on seed 739972 (part S9). `research/R-CL1549-misplaced-prints-real-bars.md`.)*

    Deleted, never repaired (CRSP; Barndorff-Nielsen et al. 2009). Either bar
    choice leaves such a print, so re-choosing the bar cannot fix it."""
    if not 0 < bj < len(px) or e == 0:
        return []
    days: List[str] = []
    hi = bj
    for k in range(bj, len(dates)):
        day = dates[k][:10]
        if day not in days:
            if len(days) >= MISPLACED_SESSIONS:
                break
            days.append(day)
        hi = k
    out: List[int] = []
    # the stale repeat: pre-split RAW prices are the adjusted ones over the factor
    pre_days = sorted({d[:10] for d in dates[:bj]})[-MISPLACED_SESSIONS:]
    lo_pre = next((k for k in range(bj) if dates[k][:10] in pre_days), bj)
    raw_pre = sorted(math.log(px[k]) - e for k in range(lo_pre, bj) if px[k] > 0)
    level_pre = statistics.median(raw_pre) if raw_pre else None
    # CL-1549: the stale print is the LAST trade reported again - bar bj-1's raw price
    last_raw = math.log(px[bj - 1]) - e if px[bj - 1] > 0 else None
    kept_post = [math.log(px[bj])] if px[bj] > 0 else []
    for j in range(bj + 1, hi + 1):
        if not px[j] > 0:
            continue
        lj = math.log(px[j])
        stale = last_raw is not None and abs(last_raw - lj) <= 1e-9
        if (stale and kept_post and abs(lj - level_pre)
                < abs(lj - statistics.median(kept_post))):
            out.append(j)
        else:
            kept_post.append(lj)
    tol = MISPLACED_TOL * abs(e)
    gone = set(out)
    j = max(1, bj - MATCH_WIN)
    # CL-1549: before bj only - after it the identity alone deletes (the docstring's dated note)
    while j < bj:
        s = e if j < bj else -e
        if (j == bj or j in gone or not (px[j] > 0 and px[j - 1] > 0)
                or abs(math.log(px[j] / px[j - 1]) - s) > tol):
            j += 1
            continue
        t = j + 1                       # first bar after the run
        while (t <= hi and t < len(px) and t != bj and t not in gone
               and px[t] > 0 and abs(math.log(px[t] / px[j])) <= tol):
            t += 1
        closes = (t < len(px) and t not in gone and px[t] > 0
                  and abs(math.log(px[t] / px[t - 1]) + s) <= tol)
        sig = robust_sigma(px, j, dates=dates)
        if closes and sig and abs(e) >= WITNESS_PLACE_K * sig:
            out.extend(range(j, t))
            j = t
        else:
            j += 1
    return sorted(set(out))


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
    if (witness and abs(e) >= WITNESS_MIN_LOG
            and witness_unrescaled(witness, rec.effective_date, e)
            and _primary_waits(dates, px, witness, rec.effective_date)):
        # CL-261: the witness moves with this series by the split's size, so
        # no reading of it tells "raw, the vendor not yet rescaled" from
        # "adjusted, a real move of that size" - the same data on the day.
        # Only a later refetch separates them (the vendor's rescale arrives;
        # a real move stays), so the record is HELD while the primary could
        # not read yet, and the noise rule may NOT apply it on this witness:
        # design 2 let it, and it applied a split to an ADJUSTED series
        # (planted seed 20261647). After that the witness is read as before.
        reading, _k = _noise_reading(px, dates, rec, bj, resid)
        return RecordReading(rec.effective_date, ratio, PENDING, dates[bj],
                             resid, reading.z, BY_WITNESS_UNRESCALED), None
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


#: the verdicts that serve a record's raw jump: what `witness_step` may
#: re-read (R-CL1114-1, research/R-CL1114-1-located-witness.md section 12 (a):
#: DISAGREES serves it too - the first design left it out and a 1.02 record
#: whose bar noise broke the ruled match stayed raw, section 10, C3)
_SERVED_RAW = (UNDISCRIMINATED, NOT_THE_RATIO, DISAGREES)


def _young_seam(r, dates, px, witness) -> bool:
    return (r.verdict == ALREADY_ADJUSTED and r.by == BY_WITNESS_SEAM
            and _primary_waits(dates, px, witness, r.effective_date))


def _consulted(r) -> bool:
    return r.verdict in _SERVED_RAW + (PENDING,) or (
        r.verdict == ALREADY_ADJUSTED and r.by == BY_NOISE)


def _series_adjusted(dates: Sequence[str], px: Sequence[float],
                     witness: Mapping[str, float], records: Sequence[Record]) -> bool:
    """R-CL1114-1's series guard (section 12 (b)): a record of at least
    `WITNESS_MIN_LOG` that `witness_step` reads ADJUSTED - an event neither
    this series nor the witness moved on - and the series may be
    split-adjusted, so no `witness_step` apply is made on it. Keyed on the
    step, not on HEAD's verdicts: on a split-adjusted series HEAD reads such a
    record DISAGREES, never ALREADY_ADJUSTED (section 10, C4). It also fires
    on a RAW series whose post-split print sits the session before (SMERY.US,
    VWDRY.US, section 11): those records are served as HEAD serves them."""
    return any(abs(math.log(r.factor)) >= WITNESS_MIN_LOG
               and not _primary_waits(dates, px, witness, r.effective_date)
               and witness_step(dates, px, witness, r.effective_date,
                                math.log(r.factor))[0] == "ADJUSTED"
               for r in records)


def witness_step(dates: Sequence[str], px: Sequence[float],
                 witness: Mapping[str, float], effective_date: str, e: float
                 ) -> Tuple[Optional[str], Optional[int]]:
    """CL-1114 (R-CL1114-1, PROVISIONAL): the witness's ONE-SESSION step at
    the record's date - ("RAW", bar), ("ADJUSTED", None) or (None, None).

    q_d = log(this series' last bar of day d / witness close d). Under the
    backward CRSP adjustment the vendor states, log(raw / adjusted) on day d
    is the sum of the log factors of every event after d, so the step
    q_D - q_(D-1) at D, the first witnessed session at or after the record,
    IS the whole event factor on D when this series is raw, and ~0 when it is
    adjusted (research/R-CL1114-1-located-witness.md section 6 item 1). It
    is read only where HEAD's readings serve the raw jump: below
    `WITNESS_MIN_LOG` the windowed `witness_shift` is not consulted, and a
    split smaller than `WITNESS_PLACE_K` of the bar's own deviations cannot
    be placed on a bar.

    RAW when |step - e| <= `WITNESS_TOL` x |e|, |step| stands
    `WITNESS_PLACE_K` robust deviations of the (up to `SIGMA_BARS`, at least
    `MIN_RETURNS`) steps before D, and it exceeds every other step within
    +-`MATCH_WIN` sessions; the record is placed by DATE, at D's first bar,
    or at D-1's last print where that print is bit-identical to D's first
    (already post-split: placing it at D would serve that print wrong by the
    split, section 21). ADJUSTED when |step| <= `WITNESS_TOL` x |e|.

    The session's close is its LAST print, skipping trailing prints that
    repeat to 1e-9 a price of the session before (`misplaced_prints`'s stale
    identity, VWDRY.US 2021-05-07 19:30); where one was skipped the close is
    not observed and no step is read across that session: (None, None), the
    record served as HEAD serves it (section 22). Every constant is HEAD's.
    *(Dated note, 2026-12-22, CL-1552, session A7, PROVISIONAL, superseding
    "a price of the session before" above: the skip follows its named source,
    `misplaced_prints`' identity, which CL-1549 (93fb4eea) narrowed to the
    LAST trade reported again - so a trailing print is skipped only where it
    repeats the session before's LAST print. An ordinary close that revisits a
    MID-session price of the day before is a real trade on a tick grid
    (Brownlees & Gallo 2006; Harris 1991), and skipping it refused records the
    step reads seam-free - live, step on, 068270.KO 15m 2021-12-29 and AI.PA
    1h/15m 2022-06-06. `research/R-CL1552-round5d-stale-identity.md`.)*

    Stated limit (R4 (c), carried to the ruling): a series split-adjusted but
    NOT dividend-adjusted, with a cash dividend of about |e| on D, gives the
    same step as a raw split. The vendor says its intraday is never adjusted
    and the live cache holds no such series (section 5, 7); `adjust`'s series
    guard refuses this reading where another record shows the series
    adjusted, and the gate reports the single-record rate (section 9, W3)."""
    by_day: Dict[str, List[float]] = {}
    for d, p in zip(dates, px):
        by_day.setdefault(d[:10], []).append(p)
    # round 5: the session's last print, skipping trailing prints that repeat (to 1e-9) a price of
    # the session before - HEAD's stale-repeat identity (misplaced_prints); since CL-1552 its
    # LAST print only, as misplaced_prints since CL-1549 (the last trade reported again)
    last: Dict[str, float] = {}
    stale_close: set = set()
    prev: List[float] = []
    for d in sorted(by_day):
        v = by_day[d]
        k = len(v) - 1
        while k > 0 and any(abs(v[k] - x) <= 1e-9 * abs(x) for x in prev[-1:]):
            k -= 1
        if k < len(v) - 1:
            # round 5d: the session's close is not observed (its last print is stale), and the
            # bar before it is not the close - the step is not read across this session
            stale_close.add(d)
        last[d] = v[k]
        prev = v
    days = sorted(x for x in last if (witness.get(x) or 0) > 0 and last[x] > 0)
    i = next((k for k, d in enumerate(days) if d >= effective_date), None)
    if i is not None and i >= 1 and (days[i] in stale_close or days[i - 1] in stale_close):
        return None, None
    if i is None or i < 1:
        return None, None
    q = [math.log(last[d] / witness[d]) for d in days]
    steps = [q[k] - q[k - 1] for k in range(max(1, i - SIGMA_BARS), i)]
    if len(steps) < MIN_RETURNS:
        return None, None
    med = statistics.median(steps)
    sd = 1.4826 * statistics.median(abs(x - med) for x in steps)
    st = q[i] - q[i - 1]
    others = [abs(q[k] - q[k - 1])
              for k in range(max(1, i - MATCH_WIN), min(len(q), i + MATCH_WIN + 1))
              if k != i]
    if (abs(st - e) <= WITNESS_TOL * abs(e) and abs(st) >= WITNESS_PLACE_K * sd
            and all(abs(st) > o for o in others)):
        j0 = next(k for k, d in enumerate(dates) if d[:10] == days[i])
        if j0 >= 2 and px[j0 - 1] > 0 and px[j0 - 2] > 0 and px[j0] > 0:
            # a print bit-identical to D's first (to 1e-9) is already post-split (round 5b,
            # R-CL1114-1 section 22: gate 1 W5 at 1.02, seen seed 20261213)
            if abs(px[j0] - px[j0 - 1]) <= 1e-9 * abs(px[j0]):
                j0 -= 1
        return "RAW", j0
    if abs(st) <= WITNESS_TOL * abs(e):
        return "ADJUSTED", None
    return None, None


def adjust(symbol: str, dated: Sequence[Tuple[str, float]],
           records: Sequence[Record],
           witness: Optional[Mapping[str, float]] = None,
           located_step: Optional[bool] = None) -> Adjustment:
    """The series with every confirmed record applied, oldest first. A record
    applied at bar j scales every earlier bar, so the jumps an older record
    is read against keep their log size.

    CL-1114 (R-CL1114-1, PROVISIONAL): where HEAD's readings serve a record
    raw (UNDISCRIMINATED, NOT_THE_RATIO, DISAGREES), a witness exists, and
    `_series_adjusted` does not fire, the series is read once more with
    `witness_step` consulted on exactly those records. A record HEAD decides
    cannot move: the step is read only after HEAD's verdict. Consulted only
    where `located_step` (default `LOCATED_STEP`, OFF until ruled) is true."""
    first = _adjust_pass(symbol, dated, records, witness, step=False)
    if not (LOCATED_STEP if located_step is None else located_step):
        return first
    _d = [d for d, _ in dated]
    _p = [float(p) for _, p in dated]
    if not witness or not any(_consulted(r) or _young_seam(r, _d, _p, witness)
                              for r in first.readings):
        return first
    if _series_adjusted([d for d, _ in dated], [float(p) for _, p in dated],
                        witness, records):
        return first
    return _adjust_pass(symbol, dated, records, witness, step=True)


def _adjust_pass(symbol: str, dated: Sequence[Tuple[str, float]],
                 records: Sequence[Record],
                 witness: Optional[Mapping[str, float]], *, step: bool
                 ) -> Adjustment:
    """One pass of `adjust`: HEAD's loop, with `witness_step` consulted on a
    record HEAD's readings would serve raw when `step` is set."""
    s = [(d, float(p)) for d, p in dated]
    dates = [d for d, _ in s]
    px = [p for _, p in s]
    out = Adjustment(symbol, s)
    for rec in sorted(records, key=lambda r: r.effective_date):
        reading, bj = read_record(px, dates, rec, witness)
        if step and bj is None and (_consulted(reading)
                                    or _young_seam(reading, dates, px, witness)):
            v, j = witness_step(dates, px, witness, rec.effective_date,
                                math.log(rec.factor))
            if v == "RAW":
                reading, bj = replace(reading, verdict=APPLIED, bar=dates[j],
                                      by=BY_WITNESS_STEP), j
            else:
                d0 = next((k for k, d in enumerate(dates)
                           if d[:10] >= rec.effective_date), None)
                young = _primary_waits(dates, px, witness, rec.effective_date)
                if d0 is not None and (reading.verdict == PENDING or (
                        young)):
                    # held: cut before the record's OWN date, never after it
                    cur = dates.index(reading.bar) if reading.bar in dates else d0
                    reading = replace(reading, verdict=PENDING,
                                      bar=dates[min(cur, d0)],
                                      by=reading.by if reading.verdict == PENDING
                                      else BY_WITNESS_STEP)
        if bj is not None:
            px = apply_at(px, bj, rec.factor)
            drop = set(misplaced_prints(dates, px, bj, math.log(rec.factor)))
            if drop:
                # a print from the other side of this split: deleted before
                # the next record is read, so no later reading sees it
                reading = replace(reading, dropped=tuple(dates[j] for j in sorted(drop)))
                dates = [d for j, d in enumerate(dates) if j not in drop]
                px = [p for j, p in enumerate(px) if j not in drop]
        out.readings.append(reading)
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
           "BY_WITNESS_SEAM", "BY_WITNESS_UNRESCALED", "MISPLACED_SESSIONS",
           "BY_WITNESS_STEP", "witness_step", "LOCATED_STEP",
           "MISPLACED_TOL",
           "misplaced_prints", "witness_unrescaled"]
