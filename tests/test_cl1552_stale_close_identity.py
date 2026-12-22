"""CL-1552 — `witness_step`'s round-5d stale-close skip reads the WIDE stale
identity that CL-1549 narrowed in `misplaced_prints`.

Round 5d (R-CL1114-1, RULED addendum 1845) skips a session's trailing print
that repeats "a price of the session before" - its comment names HEAD's
stale-repeat identity (`misplaced_prints`) as the source - and where it
skipped one, the session's close is unobserved and the step is not read across
it. A stale print is the last trade reported again (VWDRY.US 2021-05-07 19:30
repeats the day before's LAST print). Matching ANY price of the session before
also fires where an ordinary close revisits a MID-session price of the day
before, which on a tick grid is ordinary (Harris 1991; Brownlees & Gallo 2006,
"sequences of equal prices"); the step then refuses a record it can read.
Live, step on: 068270.KO 15m 2021-12-29 and AI.PA 1h/15m 2022-06-06 are read
under the narrow identity and refused under the wide one
(`research/cl1552/measure_live.out.json`).

Every world is built here; nothing reads the live cache.
"""

from __future__ import annotations

import math

from adaptive_apex.series import split_adjust as sa

BPD = 7
SESSIONS = 30
D = 20                          # the record's session
F = 0.5
E = math.log(F)


def _world():
    """Raw prints rising one tick per bar (no two sessions share a price),
    halved from session D; the witness is the adjusted daily close (the raw
    close x F before D, the raw close from D), so q is flat but for the step
    at D, which IS e."""
    dates = [f"2025-06-{1 + k // BPD:02d} {13 + k % BPD:02d}:30"
             for k in range(SESSIONS * BPD)]
    px = [round(100.0 + 0.01 * k, 2) if k < D * BPD else round((100.0 + 0.01 * k) * F, 2)
          for k in range(len(dates))]
    return dates, px


def _witness(dates, px):
    last = {}
    for d, p in zip(dates, px):
        last[d[:10]] = p
    days = sorted(last)
    return {d: (last[d] * F if k < D else last[d]) for k, d in enumerate(days)}


def _read(dates, px):
    w = _witness(dates, px)
    return sa.witness_step(dates, px, w, dates[D * BPD][:10], E)


def test_the_healthy_world_is_read_raw_at_the_records_first_bar():
    dates, px = _world()
    assert _read(dates, px) == ("RAW", D * BPD)


def test_an_ordinary_close_that_revisits_a_mid_session_price_is_read():
    """RED plant: the close of D-1 equals the THIRD print of D-2, not its
    last. It is not the last trade reported again, so the close is observed
    and the step reads the record (HEAD: (None, None))."""
    dates, px = _world()
    px[D * BPD - 1] = px[(D - 2) * BPD + 2]
    assert px[D * BPD - 1] != px[(D - 1) * BPD - 1]
    assert _read(dates, px) == ("RAW", D * BPD)


def test_a_close_that_repeats_the_session_befores_last_print_is_still_skipped():
    """GREEN twin: the close of D-1 IS D-2's last print reported again - a
    stale print by the rule's own definition. Its close is not observed and
    no step is read across it, as round 5d rules (both identities agree)."""
    dates, px = _world()
    px[D * BPD - 1] = px[(D - 1) * BPD - 1]
    assert _read(dates, px) == (None, None)
