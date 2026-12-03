"""The DEFECT detectors — one implementation, read by both loops.

F03 `DATA-GATE-GATES-NOTHING` (fault rows CL-39, CL-40; ledger addendum 665,
CL-39 sub-ruling 1, Hussain "yes", 2026-10-09):

    *"DEFECT checks (seams, stale, frozen or quantised data, gaps in bars,
    phase, identity) are kept apart from SHORTFALL checks (history, fields,
    MinTRL). The fabric's sentinel (`adaptive_apex/prospecting/sentinel.py`)
    shares the same defect checks, so a series cannot be bad in one loop and
    good in the other."*

THE GAP, NAMED (R3). Before this module the defect measurements lived in
three places with three behaviours: the sentinel HARD-failed a splice seam,
`research/data_gate.py` measured the same seam and WAIVED it, and the creation
loop re-implemented stale and identity inline and never looked for a seam at
all (`artifacts/cl39_data_gate_2026-10-09/cl39_gate_breaktest.md` §0 and §2:
the loop refused 0 of 19 planted x1000 seams, 0 of 19 frozen tails and 0 of 19
quantised series). One function per defect now MEASURES; whether a measurement
REFUSES is decided once, by `research/gate_authority.py`, never here.

WHAT EACH DETECTOR RETURNS. A measurement and nothing else: a count, a share,
a ratio, the indices. No detector reads a threshold from a caller it could
silently disagree with — the lines are module constants with their basis
(R1), and the gate compares. A detector that cannot measure returns None and
says why, never a pass (R4 clause (b): silence is not an answer).

DETERMINISM. No clock, no randomness, no I/O. Everything arrives as
arguments.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple

#: A single-bar |log return| above this is a data error, not a market move.
#: R1 — BASIS: **chosen a priori** at e^3 (~20x), first by the sentinel
#: (2026-09-02, `prospecting/sentinel.SPLICE_LOG_RETURN`, which now READS
#: this), reused unchanged by the CL-39 break-test, which measured the cliff:
#: at 2.0 a real move (MCK 1.89) starts dying, and 2.0 to 4.0 refuse the same
#: two passes (`artifacts/cl39_data_gate_2026-10-09/`, part D).
SEAM_LOG_RETURN = 3.0

#: Venue reference against our last cached close; beyond this the series
#: tracks another asset. R1 — BASIS: **chosen a priori** by the sentinel
#: (addendum 226); the CL-40 identity census measured that two DISTINCT assets
#: sit inside 3x of each other 20.1% of the time over 638 pairs
#: (`artifacts/splice_seam_2026-10-09/identity.json`), so a match here never
#: ATTRIBUTES a break — only a mismatch is evidence.
IDENTITY_MAX_RATIO = 3.0

#: A contiguous run of identical closes longer than this, inside the window
#: the cell will use, is a frozen feed (vendor fill-forward under fresh dates).
#: R1 — BASIS: the CL-39 break-test's sensitivity (part D): on the last 504
#: daily bars, 3 bars flags 108 of 1,336 series, **5 flags 75**, 10 flags 35;
#: 5 caught 19 of 19 planted frozen tails with 0 of 19 false alarms. Grade E,
#: pre-registered in `config/data_gate_checks.yaml` before any check gates.
FLAT_RUN_MAX = 5

#: Share of exactly-zero bar returns inside the window above which the series
#: is QUANTISED (MXNZAR's pre-2025 history: 11 distinct values, 95.5% zero).
#: R1 — BASIS: the same break-test: on the last 504 daily bars 0.1 flags 71,
#: **0.2 flags 38**; 0.2 caught 19 of 19 planted quantisations, 0 of 19 false.
ZERO_SHARE_MAX = 0.2

#: CL-40's resolution guard: a pre-seam segment where more than this share of
#: closes are unchanged carries no information a repair could restore.
#: R1 — BASIS: **chosen a priori** after MXNZAR (CL-40 break-test,
#: `scripts/mc_cl40_attribution_breaktest.py` `RESOLUTION_MAX_ZERO_SHARE`),
#: ruled as part of the five-step design (addendum 665).
RESOLUTION_MAX_ZERO_SHARE = 0.5

#: Phase consistency below which a resampled intraday series has bars on more
#: than one clock phase. R1 — BASIS: the break-test's census line (0.95); it
#: RECORDS only: 146 of 199 real 4h caches fall under 0.5 because
#: `market_data.py` resamples by stride, so the honest fix is the resampler.
PHASE_MIN = 0.95


@dataclass(frozen=True)
class Reading:
    """One defect measurement. `value` None means NOT MEASURED, and `why`
    says what was missing; it is never read as clean."""

    name: str
    value: Optional[float]
    detail: str
    why: str = ""

    @property
    def measured(self) -> bool:
        return self.value is not None

    def as_dict(self) -> dict:
        return {"name": self.name, "value": self.value, "detail": self.detail,
                **({"why": self.why} if self.why else {})}


def _log_returns(closes: Sequence[float]) -> list:
    out = []
    for a, b in zip(closes, closes[1:]):
        if a and b and a > 0 and b > 0:
            out.append(math.log(b / a))
        else:
            out.append(None)
    return out


def seam_indices(closes: Sequence[float],
                 bound: float = SEAM_LOG_RETURN) -> Tuple[int, ...]:
    """Every index i where |log(c[i]/c[i-1])| exceeds the bound (strict).
    The CL-40 break-test's `seams_of`, byte for byte in behaviour."""
    out = []
    for i in range(1, len(closes)):
        a, b = closes[i - 1], closes[i]
        if a and b and a > 0 and b > 0 and abs(math.log(b / a)) > bound:
            out.append(i)
    return tuple(out)


def worst_jump(closes: Sequence[float]) -> Reading:
    r = [abs(x) for x in _log_returns(closes) if x is not None]
    if not r:
        return Reading("splice_seam", None, "no positive pair of closes",
                       why="fewer than two positive closes")
    seams = seam_indices(closes)
    return Reading("splice_seam", round(max(r), 6),
                   f"largest single-bar |log return| {max(r):.2f}; "
                   f"{len(seams)} seam(s) above {SEAM_LOG_RETURN}")


def zero_return_share(closes: Sequence[float]) -> Optional[float]:
    if len(closes) < 3:
        return None
    z = sum(1 for a, b in zip(closes, closes[1:]) if a == b)
    return z / (len(closes) - 1)


def longest_flat_run(closes: Sequence[float]) -> int:
    """Longest run of consecutive identical closes, counted in BARS (a run
    of k identical closes is k bars, k-1 zero returns)."""
    best = cur = 1 if closes else 0
    for a, b in zip(closes, closes[1:]):
        cur = cur + 1 if a == b else 1
        best = max(best, cur)
    return best


def window(closes: Sequence[float], bars: int) -> Sequence[float]:
    """The most recent `bars` closes — the window a check is registered on."""
    return closes[-bars:] if bars and bars > 0 else closes


def frozen(closes: Sequence[float], window_bars: int) -> Reading:
    w = window(closes, window_bars)
    if len(w) < 3:
        return Reading("frozen_feed", None, "", why="window under 3 bars")
    run = longest_flat_run(w)
    return Reading("frozen_feed", float(run),
                   f"longest flat run {run} bars in the last {len(w)}")


def quantised(closes: Sequence[float], window_bars: int) -> Reading:
    w = window(closes, window_bars)
    share = zero_return_share(w)
    if share is None:
        return Reading("quantised", None, "", why="window under 3 bars")
    return Reading("quantised", round(share, 6),
                   f"zero-return share {share:.3f} in the last {len(w)} bars; "
                   f"{len(set(w))} distinct closes")


def resolution_starved(segment: Sequence[float]) -> bool:
    """CL-40's guard, the break-test's own function: whole-segment share of
    unchanged closes above `RESOLUTION_MAX_ZERO_SHARE`."""
    share = zero_return_share(segment)
    return share is not None and share > RESOLUTION_MAX_ZERO_SHARE


def identity(last_close: Optional[float],
             reference: Optional[float], reference_note: str = "") -> Reading:
    """Our last close against the venue's reference. Without a reference the
    identity half is a NAMED gap (addendum 226), never a pass."""
    if not reference or not last_close or reference <= 0 or last_close <= 0:
        return Reading("identity", None, "",
                       why="no venue reference price for this instrument")
    ratio = math.exp(abs(math.log(last_close / reference)))
    return Reading("identity", round(ratio, 6),
                   f"cached {last_close:.6g} vs venue {reference:.6g} "
                   f"({ratio:.2f}x apart" + (f", {reference_note})" if reference_note else ")"))


def staleness(sidecar: Optional[Mapping], as_of=None) -> Reading:
    """Missing newest bars against the venue's calendar, by
    `data_vendors/freshness.py` — the estate's one staleness rule, which no
    gate read until now (break-test §0). The value is the excess over the
    rule's own tolerance (0 = fresh); None where freshness cannot measure.

    `as_of` (F103 / CL-807 (c), session A9, 2026-12-03): the JUDGING day,
    threaded by the caller (S8, never the wall clock). Without it the count
    is taken at the sidecar's own `fetched_on`, so a cache that is never
    refetched reads 0 forever (research/R-CL807-cache-readers-and-staleness.md
    section 5, O4's break). With it, a series is judged on what is missing
    on the day it is judged. The tolerance is unchanged: one venue session,
    the same at every interval (section 10). A judging day before the
    sidecar's fetch is UNMEASURABLE (freshness.assess), never fresh."""
    if not sidecar:
        return Reading("stale_missing_bars", None, "",
                       why="no provenance sidecar beside the series")
    from adaptive_apex.data_vendors import freshness as _fr
    f = _fr.assess(dict(sidecar), as_of=as_of)
    if f.missing_bars is None:
        return Reading("stale_missing_bars", None, "", why=f.reason)
    secs = _fr.INTERVAL_SECONDS.get(f.interval or "1d", 86400)
    tol = max(_fr.IN_PROGRESS_BARS, max(1, 86400 // secs))
    excess = max(0, int(f.missing_bars) - tol)
    return Reading("stale_missing_bars", float(excess),
                   f"{f.missing_bars} newest bar(s) missing "
                   + (f"at {as_of} " if as_of is not None else "at fetch ")
                   + f"(tolerance {tol}); last {f.last_bar}, fetched {f.fetched_on}")


def _parse(ts: str):
    from datetime import datetime
    s = str(ts).strip().replace("T", " ")
    for fmt, n in (("%Y-%m-%d %H:%M:%S", 19), ("%Y-%m-%d %H:%M", 16),
                   ("%Y-%m-%d", 10)):
        try:
            return datetime.strptime(s[:n], fmt)
        except ValueError:
            continue
    return None


def interior_gap(dates: Sequence[str]) -> Reading:
    """The largest interior gap in units of the series' own MEDIAN spacing
    (calendar-blind: a weekend reads as a 3x gap on a daily series, which is
    why this only records)."""
    ts = [_parse(d) for d in dates]
    if len(ts) < 3 or any(t is None for t in ts):
        return Reading("interior_gap", None, "", why="dates unparseable or < 3")
    gaps = sorted((b - a).total_seconds() for a, b in zip(ts, ts[1:]))
    med = gaps[len(gaps) // 2]
    if med <= 0:
        return Reading("interior_gap", None, "", why="non-increasing dates")
    worst = gaps[-1] / med
    return Reading("interior_gap", round(worst, 3),
                   f"largest gap {worst:.1f}x the median bar spacing")


def phase_consistency(dates: Sequence[str], interval_seconds: int) -> Reading:
    """Share of bars on the MODAL clock phase (timestamp mod interval). The
    break-test's corrected detector: UTC alignment misfired on
    session-anchored US bars, the modal share does not."""
    if interval_seconds >= 86400:
        return Reading("phase", None, "", why="daily bars carry no phase")
    ts = [_parse(d) for d in dates]
    if not ts or any(t is None for t in ts):
        return Reading("phase", None, "", why="dates unparseable")
    from collections import Counter
    ph = Counter(int(t.timestamp()) % interval_seconds for t in ts)
    share = ph.most_common(1)[0][1] / len(ts)
    return Reading("phase", round(share, 6),
                   f"{share:.3f} of bars on the modal phase")


def measure(*, dated_closes: Sequence[Tuple[str, float]],
            window_bars: int,
            interval_seconds: int,
            sidecar: Optional[Mapping] = None,
            reference_price: Optional[float] = None) -> Tuple[Reading, ...]:
    """Every defect reading for one series, in a fixed order."""
    dates = [d for d, _ in dated_closes]
    closes = [float(p) for _, p in dated_closes]
    return (worst_jump(closes),
            frozen(closes, window_bars),
            quantised(closes, window_bars),
            staleness(sidecar),
            identity(closes[-1] if closes else None, reference_price),
            interior_gap(dates),
            phase_consistency(dates, interval_seconds))
