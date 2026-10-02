r"""`X18 / R7` — the creation hunt gate stops being INTERVAL-BLIND.

**THE RULING.** Hussain ratified 2026-10-02: R7's breaking change to the paper
engine is **DEFERRED and superseded** by re-targeting the intraday budget. The
research found the re-targeting needs no allocator change — it needs the gate
that admits a cell to stop being interval-blind.

**THE GAP, which the estate already named and reported.**
`loop_background.py` read a bare `len(series) < 504` at EVERY interval.
`health/data_need.py` declares it as *"a BARE LITERAL with no constant …
inherited from the data gate's 252 + 252 daily derivation and applied at every
interval the loop hunts, which is what makes it INTERVAL-BLIND away from
daily"*, and the nightly report prints *"504 bars is two years daily and five
days at 15m"*.

**WHAT THE SYSTEM DID IN ITS ABSENCE.** 504 bars at 15m is **5.25 days**, so the
gate admitted a long-tail coin with a working week of intraday history. Addendum
378 measured it: 23,058 intraday cells, **98.1% dying on DATA and ZERO ever
reaching a gate**, while BTC, ETH, SOL, XRP, ADA and LINK — holding 215,238 to
319,415 fifteen-minute bars each — had **never been tried at intraday**. The
budget was spent passing this gate and failing later.

**WHY NOT A BUDGET CHANGE.** The arm allocation is RULED (R-A, addendum 289) and
allocates across (asset class × interval) arms on measured yield. It is not
wrong — but an intraday arm's measured yield is depressed by cells that never had
the data, so changing the allocator would treat the symptom of a gate letting the
wrong cells in, and it would re-open a ruling.

**THE DURATION IS UNCHANGED, AND THAT IS WHAT MAKES THIS NOT A RELAXATION.** The
daily floor's own basis is 252 + 252 — one trading year plus the standard
warm-up, in equity trading days. What is carried to each interval is the SPAN
that 504 bars covered on the same series: 504 days. The evidential standard is
identical and only its expression in bars differs.

**MEASURED EFFECT** over the 946 cached 15-minute series: the old floor admitted
943 (essentially everything); the new one admits 382, **excluding 561 — 59.5% of
what used to be admitted** — and admitting all six majors.
"""
from __future__ import annotations

import csv
import glob
import importlib.util
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]


def _loop():
    spec = importlib.util.spec_from_file_location(
        "loop_background", REPO / "scripts" / "loop_background.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------- the floor itself

def test_the_DAILY_floor_is_unchanged_at_exactly_504():
    """**Nothing is relaxed and nothing daily moves.** If this changes, the
    evidential standard changed rather than its expression."""
    m = _loop()
    assert m.hunt_floor_bars("1d") == 504
    assert m.hunt_floor_bars("daily") == 504
    assert m.HUNT_FLOOR_DAILY_BARS == 504


@pytest.mark.parametrize("interval,bars", [
    ("1d", 504), ("8h", 1_512), ("4h", 3_024), ("1h", 12_096),
    ("15m", 48_384),
])
def test_every_interval_carries_the_SAME_DURATION(interval, bars):
    """**The same 504 DAYS of history at each interval.** The bars differ
    because the interval does; the standard does not.

    "504" is inherited from the data gate's 252 + 252 derivation, whose unit is
    the equity trading day. On a continuous venue 504 daily bars is 504
    CALENDAR days, so what is preserved here is 504 days of history — the same
    span the daily floor asked of the same crypto series, which is the only
    comparison that has to hold.
    """
    m = _loop()
    assert m.hunt_floor_bars(interval) == bars
    per_day = m.HUNT_BARS_PER_DAY[interval]
    assert bars / per_day == pytest.approx(504.0)


def test_the_duration_is_IDENTICAL_across_intervals_and_not_merely_similar():
    m = _loop()
    durations = {iv: m.hunt_floor_bars(iv) / per
                 for iv, per in m.HUNT_BARS_PER_DAY.items()}
    assert len(set(round(d, 6) for d in durations.values())) == 1, durations


def test_an_UNKNOWN_interval_falls_back_to_the_DAILY_floor_not_to_zero():
    """**The failure this replaced, facing the other way.** A gate that silently
    vanished for an un-mapped interval would admit everything — which is exactly
    what the bare 504 did at 15m, in effect."""
    m = _loop()
    assert m.hunt_floor_bars("3m") == 504
    assert m.hunt_floor_bars("") == 504
    assert m.hunt_floor_bars("not-an-interval") == 504


def test_15m_is_not_FIVE_DAYS_any_more():
    """The measured defect, pinned as arithmetic. 504 bars at 96 a day is 5.25
    days, so the bare floor accepted a working WEEK where the daily floor on
    the same instrument asked for 504 days."""
    m = _loop()
    assert 504 / m.HUNT_BARS_PER_DAY["15m"] == pytest.approx(5.25)
    assert m.hunt_floor_bars("15m") / m.HUNT_BARS_PER_DAY["15m"] == \
        pytest.approx(504.0)


# ------------------------------------------- the gate actually uses it

def test_the_GATE_uses_the_helper_and_the_bare_literal_is_GONE():
    """**Structural, because a behavioural test cannot see a literal return.**
    The defect was a bare `< 504` at the per-interval series check; if it comes
    back, the interval-blindness comes back with it."""
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "if len(series) < 504:" not in src, (
        "the bare interval-blind literal is back at the hunt gate")
    assert "floor = hunt_floor_bars(hunt_iv)" in src
    assert "if len(series) < floor:" in src


def test_the_refusal_NAMES_the_floor_and_its_interval():
    """A cell refused for history must say which floor refused it, or the next
    reader cannot tell a short series from a blind gate."""
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "{hunt_iv} floor, same duration as 504 daily" in src


# ------------------------------------------- the measured effect

@pytest.mark.parametrize("major", ["BTC", "ETH", "SOL", "XRP", "ADA", "LINK"])
def test_the_six_majors_are_ADMITTED_at_15m(major):
    """Addendum 378: these had NEVER been tried at intraday. Each holds
    215,238–319,415 bars, so the new floor admits every one — the fix must not
    exclude the instruments it exists to admit."""
    hits = glob.glob(str(REPO / "data" / "cache" / f"{major}-*_15m.csv"))
    if not hits:
        pytest.skip(f"no cached 15m series for {major} in this environment")
    with open(hits[0], newline="", encoding="utf-8") as fh:
        rd = csv.DictReader(fh)
        key = "value" if "value" in (rd.fieldnames or []) else "close"
        n = sum(1 for r in rd if r.get(key))
    assert n >= _loop().hunt_floor_bars("15m"), (major, n)


def test_the_fix_EXCLUDES_a_large_share_of_what_the_bare_floor_admitted():
    """**A fix that excluded nothing would not be a fix.** Measured 2026-10-02:
    943 of 946 cached 15m series passed the bare 504; 382 pass the new floor.
    Asserted as a BAND, because a figure here is the stale-count defect — what
    matters is that the gate now discriminates at all."""
    m = _loop()
    paths = glob.glob(str(REPO / "data" / "cache" / "*_15m.csv"))
    if len(paths) < 50:
        pytest.skip("too few cached 15m series in this environment")
    floor = m.hunt_floor_bars("15m")
    old_pass = new_pass = 0
    for p in paths:
        try:
            with open(p, newline="", encoding="utf-8") as fh:
                rd = csv.DictReader(fh)
                key = "value" if "value" in (rd.fieldnames or []) else "close"
                n = sum(1 for r in rd if r.get(key))
        except OSError:
            continue
        old_pass += n >= 504
        new_pass += n >= floor
    assert old_pass > new_pass, (
        "the new floor admits as many series as the bare 504 did, so it is not "
        "discriminating on history at all")
    assert new_pass > 0, "the new floor admits nothing — it is not a floor"
    excluded = (old_pass - new_pass) / old_pass
    assert 0.2 < excluded < 0.9, (
        f"{excluded:.1%} excluded; outside the band the measurement supports "
        "(59.5% on 2026-10-02) — re-measure and record rather than widening")
