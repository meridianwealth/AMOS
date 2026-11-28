"""F182 / CL-742: the live-disk watch after the four steps (research/R-CL742-disk-watch-four-step.md).

Each break the step-1 table found in CL-717's build has a RED plant here, which fails on the
build as it stood (624b1aa2), and a GREEN twin on the same path:
  B1  the 40 % gate held the page on a fast leak until 71 h from 3 % free;
  B2  the churn reserve read one day, so a burst two days ago was forgotten;
  B3  a write that stopped read as a fall and paged a healthy disk (CL-540's class)."""
from __future__ import annotations

import random

import pytest

from adaptive_apex.health import disk_watch as DW

GB = 10 ** 9
TOTAL = 4000 * GB
DAY = 86400.0
NOW = 1_800_000_000.0
STEP = DW.SAMPLE_EVERY_S


@pytest.fixture(autouse=True)
def refined(request, monkeypatch):
    """O4: the module's REFINED constants (off by default until R-CL742-1 is ruled)."""
    if "as_built" not in request.node.name:
        for k, v in DW.REFINED.items():
            monkeypatch.setattr(DW, k, v)


def test_the_as_built_defaults_stand_until_r_cl742_1_is_ruled():
    """The pre-registration's rule (c): O4 failed (a) on I5, so the build stays as it stood."""
    assert (DW.PERSIST_PARTS, DW.MIN_FALL_PER_DAY, DW.RESERVE_S, DW.RESERVE_FLOOR, DW.P1_GATE_PCT) ==         (1, 0.0, 0, False, 40.0)


def _rows(frees, *, end=NOW):
    n = len(frees)
    return [{"at": end - (n - 1 - i) * STEP, "volume": "C:", "roles": ["live", "temp"],
             "total": TOTAL, "free": int(f)} for i, f in enumerate(frees)]


def _series(hours, fn):
    n = int(hours * 3600 / STEP) + 1
    return [fn((i - (n - 1)) * STEP) for i in range(n)]     # t <= 0, t = 0 is NOW


def _assess(frees, *, end=NOW):
    return DW.assess(_rows(frees, end=end), now=end)["C:"]


def _step_world(at_h, size):
    """A 40 % disk that takes one write of `size` over 2 h, `at_h` hours before NOW, and keeps it."""
    def f(t):
        s = -at_h * 3600
        return 1600 * GB - (0 if t < s else size * min(1.0, (t - s) / 7200))
    return _series(8 * 24, f)


# ---- B3: a step that stopped ---------------------------------------------------------------

def test_plant_a_write_that_stopped_does_not_page_at_any_hour_after_it():
    pages = []
    for h in range(0, 50):                  # every hour from the step to 50 h after it
        frees = _step_world(at_h=50, size=800 * GB)
        r = DW.assess(_rows(frees[: len(frees) - 4 * h], end=NOW - h * 3600), now=NOW - h * 3600)["C:"]
        if r["tier"]:
            pages.append((h, r["reason"]))
    assert pages == [], pages


def test_twin_a_leak_of_the_same_size_a_day_does_page():
    # the step's 800 GB again, but as a leak of 200 GB a day over the last four days (1,600 -> 800)
    frees = _series(8 * 24, lambda t: 800 * GB - 200 * GB * max(t, -4 * DAY) / DAY)
    r = _assess(frees)
    assert r["tier"] in ("P1", "P0") and r.get("sustained", True) is True


def test_the_digest_says_a_step_is_not_a_leak():
    frees = _step_world(at_h=20, size=800 * GB)
    r = _assess(frees)
    assert r["tier"] is None and r["sustained"] is False
    assert "a step, not a leak" in DW.describe(r)


# ---- B1: the gate on a fast leak -------------------------------------------------------------

def test_plant_a_fast_leak_pages_above_forty_percent():
    # 2,600 GB free (65 %) after two days falling 500 GB/day: full in about five days
    frees = _series(48, lambda t: 2600 * GB - 500 * GB * t / DAY)
    r = _assess(frees)
    assert r["pct"] > 40 and r["tier"] == "P1", r


def test_twin_a_slow_leak_at_the_same_level_does_not():
    frees = _series(48, lambda t: 2600 * GB - 100 * GB * t / DAY)     # full in 26 days
    r = _assess(frees)
    assert r["tier"] is None and r.get("sustained", True) is True


# ---- B2: the week's reserve ------------------------------------------------------------------

def _near_floor(burst_days_ago, size=250 * GB, level=340 * GB):
    rng = random.Random(742)

    def f(t):
        s = None if burst_days_ago is None else -burst_days_ago * DAY
        dip = size if (s is not None and s <= t < s + 6 * 3600) else 0.0
        return level - dip + rng.uniform(-2, 2) * GB
    return _series(8 * 24, f)


def test_plant_a_burst_three_days_ago_is_still_in_the_reserve():
    # 8.5 % free, flat; three days ago a burst of copies took 250 GB and its run removed them
    r = _assess(_near_floor(3))
    assert r["tier"] == "P1" and "measured bursts" in r["reason"]
    assert r["reserve"] >= 240 * GB


def test_twin_the_same_disk_with_no_burst_does_not_page():
    r = _assess(_near_floor(None))
    assert r["tier"] is None and r.get("reserve", 0) < 20 * GB


def test_a_leak_is_not_counted_as_churn():
    frees = _series(8 * 24, lambda t: 3000 * GB - 100 * GB * t / DAY)
    pts = [(row["at"], row["free"]) for row in _rows(frees)]
    assert max(d for _, d in DW.recovered_dips(pts)) == 0


# ---- the cleanup and the as-built constants --------------------------------------------------

def test_freeing_space_resolves_at_once():
    frees = _series(48, lambda t: 1000 * GB - 234 * GB * t / DAY)
    frees[-1] = 2800 * GB
    r = _assess(frees)
    assert r["tier"] is None and r["sustained"] is False


def test_the_as_built_defaults_page_the_step_world():
    """The plant's own control: at the module's defaults (CL-717 as built) the step world DOES page."""
    paged = False
    for h in range(0, 50):                  # every hour from the step to 50 h after it
        frees = _step_world(at_h=50, size=800 * GB)
        r = DW.assess(_rows(frees[: len(frees) - 4 * h], end=NOW - h * 3600), now=NOW - h * 3600)["C:"]
        paged = paged or bool(r["tier"])
    assert paged
