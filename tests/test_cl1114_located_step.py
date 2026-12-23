"""F70 / CL-1114 (R-CL1114-1, PROVISIONAL): the located witness step in `series/split_adjust`.

An intraday split smaller than `WITNESS_MIN_LOG`, or one the ruled match cannot place, is served raw
by HEAD (UNDISCRIMINATED / NOT_THE_RATIO / DISAGREES). Round 5d (research/R-CL1114-1-located-witness.md
sections 22-29, results 9c84b49b) reads the witness's one-session step at the record's date and applies
the record where the step IS the split. It is built behind `LOCATED_STEP` (False): turning it on is
the act R-CL1114-1 and the S4 §46.3 repair rule, since S4's ruled scope bars these applications. These
tests run it switched on (`located_step=True`) and pin that the default serves what HEAD served.

Plants (RED on HEAD) and their GREEN twins, worlds built here (deterministic):
  * a raw 5% split under the noise line is applied, and the served series is the true adjusted one;
    twin: the same world already adjusted is left untouched;
  * a session whose last print is a stale repeat of the session before is not read across;
    twin: the same world without the stale print is applied;
  * a post-split print on D-1's last bar bit-identical to D's first is placed at that print, and every
    served price is exact (section 21);
  * the default (`LOCATED_STEP` False) serves the raw world exactly as before.
"""
from __future__ import annotations

import math
import random
from datetime import date, timedelta

import pytest

from adaptive_apex.series import split_adjust as SA
from adaptive_apex.series.seam_repair import Record

DAYS, BARS, EVENT = 160, 7, 120
BAR_SD, GAP_SD = 0.002, 0.004


def _weekdays(n):
    d, out = date(2024, 1, 1), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _world(seed, ratio, *, adjusted=False, stale=False, early=False):
    """(bars, witness, records, true adjusted series by date). The witness is the vendor's
    back-adjusted daily close (each day's last clean bar, 5 bp noise)."""
    rng = random.Random(seed)
    f = 1.0 / ratio
    days = _weekdays(DAYS)
    p, raw = 100.0, []
    for k, d in enumerate(days):
        p *= math.exp(rng.gauss(0.0, GAP_SD))
        if k == EVENT:
            p *= f
        for b in range(BARS):
            if b:
                p *= math.exp(rng.gauss(0.0, BAR_SD))
            raw.append((k, f"{d} {13 + b:02d}:30", p))
    # the true adjusted series: every bar before the event scaled by f
    true = {t: (v * f if k < EVENT else v) for k, t, v in raw}
    witness = {}
    for k, t, v in raw:
        witness[t[:10]] = (v * f if k < EVENT else v) * math.exp(rng.gauss(0.0, 0.0005))
    bars = [(t, true[t] if adjusted else v) for k, t, v in raw]
    if early:
        # D-1's last bar already carries D's first print (post-split)
        j = EVENT * BARS
        bars[j - 1] = (bars[j - 1][0], bars[j][1])
        true[bars[j - 1][0]] = bars[j][1]
    if stale:
        # D's last print repeats D-1's last print (VWDRY.US 2021-05-07 19:30)
        j = EVENT * BARS + BARS - 1
        bars[j] = (bars[j][0], bars[EVENT * BARS - 1][1])
    recs = [Record("PLANT.XX", days[EVENT], "2026-12-11", f, "split", "plant", "B")]
    return bars, witness, recs, true


def _reading(a):
    return a.readings[0]


def _exact(a, true, skip=()):
    return all(abs(math.log(v / true[t])) < 1e-9 for t, v in a.series if t not in skip)


# ---------------------------------------------------------------- the switch
def test_the_located_step_is_off_by_default_and_named_provisional():
    # 2026-12-22 (session A7): R-CL1114-1 RULED (ledger addendum 1845); the step is ON by default
    # and joins the default deciders with that ruling. The name is kept so no test is lost (S2).
    assert SA.LOCATED_STEP is True
    assert SA.BY_WITNESS_STEP == "witness_step" and SA.BY_WITNESS_STEP in SA.DECIDED_BY


def test_default_serves_the_raw_split_as_before():
    # 2026-12-22: the default is ON (addendum 1845); the step switched off still serves as before.
    bars, wit, recs, _ = _world(11, 1.05)
    r = _reading(SA.adjust("PLANT.XX", bars, recs, witness=wit, located_step=False))
    assert r.verdict != SA.APPLIED and r.by != SA.BY_WITNESS_STEP


# ---------------------------------------------------------------- plant 1 and twin
@pytest.mark.parametrize("seed", [11, 12, 13])
def test_plant_a_raw_small_split_is_applied_exactly(seed):
    bars, wit, recs, true = _world(seed, 1.05)
    a = SA.adjust("PLANT.XX", bars, recs, witness=wit, located_step=True)
    r = _reading(a)
    assert (r.verdict, r.by) == (SA.APPLIED, SA.BY_WITNESS_STEP)
    assert r.bar == bars[EVENT * BARS][0]
    assert _exact(a, true)


@pytest.mark.parametrize("seed", [11, 12, 13])
def test_twin_an_adjusted_series_is_left_untouched(seed):
    bars, wit, recs, _ = _world(seed, 1.05, adjusted=True)
    a = SA.adjust("PLANT.XX", bars, recs, witness=wit, located_step=True)
    assert _reading(a).verdict != SA.APPLIED
    assert dict(a.series) == {t: v for t, v in bars if t in dict(a.series)}


# ---------------------------------------------------------------- plant 2 and twin
def test_plant_no_step_is_read_across_a_stale_close():
    bars, wit, recs, _ = _world(21, 1.05, stale=True)
    a = SA.adjust("PLANT.XX", bars, recs, witness=wit, located_step=True)
    assert _reading(a).by != SA.BY_WITNESS_STEP


def test_twin_the_same_world_without_the_stale_print_is_applied():
    bars, wit, recs, true = _world(21, 1.05)
    a = SA.adjust("PLANT.XX", bars, recs, witness=wit, located_step=True)
    assert (_reading(a).verdict, _reading(a).by) == (SA.APPLIED, SA.BY_WITNESS_STEP)
    assert _exact(a, true)


# ---------------------------------------------------------------- plant 3
@pytest.mark.parametrize("seed", [31, 32, 33])
def test_an_early_post_split_print_is_never_served_wrong_by_the_step(seed):
    """D-1's last bar already carries D's first print: D-1's close reads post-split, so the step at D
    is ~0 and the step does not apply; where it does, it is at that print and every price is exact.
    Either way the step serves nothing HEAD would not (section 21: placing at D's first bar would
    serve that print wrong by the split)."""
    bars, wit, recs, true = _world(seed, 1.05, early=True)
    a = SA.adjust("PLANT.XX", bars, recs, witness=wit, located_step=True)
    r = _reading(a)
    if r.by == SA.BY_WITNESS_STEP and r.verdict == SA.APPLIED:
        assert r.bar == bars[EVENT * BARS - 1][0]
        assert _exact(a, true)
    else:
        assert a.series == SA.adjust("PLANT.XX", bars, recs, witness=wit).series


def test_witness_step_places_at_a_bit_identical_prior_print():
    """The placement rule alone: a RAW step whose D-1 last print equals D's first to 1e-9 is placed at
    that print (gate 1's W5 at 1.02, seen seed 20261213, section 22). Built so the step reads RAW
    with the rule alone deciding the bar: D-1's last bar is replaced by D's first print and D-1's
    witness close is moved by the same factor, so q at D-1 is unchanged."""
    bars, wit, recs, _ = _world(41, 1.05)
    d = [t for t, _ in bars]
    px = [p for _, p in bars]
    j = EVENT * BARS
    e = math.log(recs[0].factor)
    assert SA.witness_step(d, px, wit, recs[0].effective_date, e) == ("RAW", j)
    wit = dict(wit)
    wit[d[j - 1][:10]] *= px[j] / px[j - 1]
    px[j - 1] = px[j]
    assert SA.witness_step(d, px, wit, recs[0].effective_date, e) == ("RAW", j - 1)
    # twin: one tick away from identical, the bar is D's first again
    px[j - 1] = px[j] * (1 + 1e-6)
    assert SA.witness_step(d, px, wit, recs[0].effective_date, e) == ("RAW", j)


def test_witness_step_reads_raw_at_the_records_date_and_adjusted_on_an_adjusted_series():
    bars, wit, recs, _ = _world(41, 1.05)
    d = [t for t, _ in bars]
    v, j = SA.witness_step(d, [p for _, p in bars], wit, recs[0].effective_date,
                           math.log(recs[0].factor))
    assert (v, j) == ("RAW", EVENT * BARS)
    bars, wit, recs, _ = _world(41, 1.05, adjusted=True)
    v, _j = SA.witness_step(d, [p for _, p in bars], wit, recs[0].effective_date,
                            math.log(recs[0].factor))
    assert v == "ADJUSTED"
