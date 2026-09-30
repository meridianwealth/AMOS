r"""`G15 CP-BAND` — the crypto band is registered, and addendum 370's bound is refuted.

The row: *"Slippage and impact read a bare ZERO on all eleven schedules where they
are unmeasured, not a declared band"*, with *"nothing for crypto; the equity and
fx halves read ABSENT until CP-LOGIN"*.

**THE PAYOFF OF THE G05-G08 CHAIN.** With a band registered, `cost_surface` can
compute a worst case for the estate's two ratified `traded_universe` members for
the first time: BTC-USD and XRP-USD read 80.0000 point against 80.8986 worst at
USD 10,000. Every other schedule still reads UNRESOLVED, and **so does BTC-USD as
of June**, because its v1 schedule closed before this was measured.
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import math
import statistics

import pytest

from adaptive_apex.execution import cost_surface as cs
from adaptive_apex.execution.cost_registry import (
    CostRegistry, CostSchedule, build_default_registry,
)

TODAY = dt.date(2026, 9, 26)
JUNE = dt.date(2026, 6, 15)

#: What the builders registered, and what these tests re-derive from source.
SPREAD_SD_BPS = 0.0782
IMPACT_U_BPS = 0.8952


def band(inst, as_of=TODAY, size=10_000.0):
    return cs.surface(instrument_id=inst, venue_id="kraken",
                      account_class="retail_spot", side="BUY", size_usd=size,
                      as_of=as_of, fee_state_root="absent-for-tests")


# ───────────────────────────────── the figures re-derive from source

def test_the_spread_band_is_the_quote_distributions_own_standard_deviation():
    """51,044 two-sided BTC-USD quotes. **With the whole distribution in hand the
    uncertainty is its own sd** — GUM's rectangular is for a bounds-only case and
    would read 2.4118 here, discarding 51,044 observations."""
    files = sorted(glob.glob("legacy/data_root/market_events_*.jsonl"))
    if not files:
        pytest.skip("the quote store is not on this machine")
    sp = []
    for f in files:
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                b, a = r.get("bid"), r.get("ask")
                if b and a and a > b:
                    mid = (a + b) / 2.0
                    if mid:
                        sp.append((a - b) / mid * 1e4)
    assert len(sp) == 51_044, len(sp)
    assert statistics.stdev(sp) == pytest.approx(SPREAD_SD_BPS, abs=5e-5)
    # and the rectangular reading this deliberately does NOT use
    assert max(sp) / math.sqrt(3) == pytest.approx(2.4118, abs=1e-3)


def test_the_impact_band_is_GUM_rectangular_on_the_measured_maximum():
    """12 walk-the-book observations across 2 runs: bounds-only, so GUM
    (JCGM 100:2008) SS4.3.7's rectangular distribution applies, u = a/sqrt(3)."""
    rows = [json.loads(l) for l
            in open("data/health/impact_measurements.jsonl",
                    encoding="utf-8").read().splitlines() if l.strip()]
    vals = [p["walk_the_book"]["impact_beyond_touch_bps"]
            for r in rows if r.get("instrument", "").startswith("BTC")
            for p in r.get("profile", [])
            if "impact_beyond_touch_bps" in p.get("walk_the_book", {})]
    assert len(vals) == 12, len(vals)
    assert max(vals) == pytest.approx(1.5505, abs=1e-3)
    assert max(vals) / math.sqrt(3) == pytest.approx(IMPACT_U_BPS, abs=1e-3)


def test_addendum_370s_bound_is_refuted_on_its_own_figures_and_across_runs():
    """**THE CORRECTION.** *"the entire excluded set is bounded under 1 bps a
    side"* fails twice over."""
    # its own two numbers
    assert 0.18 + 0.978 > 1.0, "half-spread p99 plus impact at 500k already exceeds 1"
    # and across both runs
    rows = [json.loads(l) for l
            in open("data/health/impact_measurements.jsonl",
                    encoding="utf-8").read().splitlines() if l.strip()]
    by_size = {}
    for r in rows:
        if not r.get("instrument", "").startswith("BTC"):
            continue
        for p in r.get("profile", []):
            w = p.get("walk_the_book", {})
            if "impact_beyond_touch_bps" in w:
                by_size.setdefault(p["notional_usd"], []).append(
                    w["impact_beyond_touch_bps"])
    assert max(max(v) for v in by_size.values()) > 1.0
    lo, hi = min(by_size[1000.0]), max(by_size[1000.0])
    assert hi / lo > 4.5, (lo, hi, "the two same-day runs differ 4.9x at USD 1,000")


# ───────────────────────────────── what resolves and what does not

def test_the_two_open_kraken_schedules_resolve_and_a_worst_case_is_computable():
    for inst in ("BTC-USD", "XRP-USD"):
        b = band(inst)
        assert b.resolved, inst
        assert b.point_bps == 80.0
        assert b.width.bps == pytest.approx(
            math.sqrt(SPREAD_SD_BPS ** 2 + IMPACT_U_BPS ** 2), abs=1e-4)
        assert b.worst_case_bps == pytest.approx(80.8986, abs=1e-3)


def test_a_JUNE_lookup_is_still_UNRESOLVED_because_v1_closed_before_this(
        ):
    """**THE BITEMPORAL POINT, and it is the reason the band went on the OPEN
    schedules only.** BTC-USD v1 closed 2026-07-31. In June the estate had not
    measured this, so a June decision must read "we did not know how wrong this
    was" rather than be handed today's knowledge retroactively — which is exactly
    the hazard Fowler names and addendum 431 recorded."""
    b = band("BTC-USD", as_of=JUNE)
    assert b.estimate.schedule_version == "1"
    assert not b.resolved
    with pytest.raises(cs.CostSurfaceMisuse):
        b.worst_case_bps
    assert set(b.unmeasured) == {"spread_cost", "slippage", "market_impact"}


def test_every_other_schedule_is_still_unresolved():
    """The row's own scope: *"nothing for crypto; the equity and fx halves read
    ABSENT until CP-LOGIN"*.

    **UPDATED 2026-09-26 (addendum 441):** `G16 CP-FX-MXNZAR` registered a
    measured Roll-15m SPREAD band for MXNZAR v2 — and that row is **still
    UNRESOLVED**, because its slippage and impact are not measured and there is
    no fx depth feed to measure them with. **A measured component is not a
    measured band.** Only the crypto pair this row registered resolves.
    """
    reg = build_default_registry()
    resolved, unresolved = [], []
    for s in reg.schedules:
        (resolved if not s.unmeasured_uncertainty else unresolved).append(
            f"{s.instrument_id}@{s.version}")
    assert len(reg.schedules) == 14
    assert sorted(resolved) == ["BTC-USD@2", "XRP-USD@1"], resolved
    assert len(unresolved) == 12
    assert "MXNZAR.FOREX@2" in unresolved, (
        "G16 measured its spread, not its band")
    assert "CHFZAR.FOREX@2" in unresolved, (
        "G17 measured its spread FROM QUOTES, which is a better basis than "
        "G16's bars and still not a measured band — no fx depth feed exists")


def test_slippage_is_not_unmeasured_it_is_correctly_zero():
    """Almgren & Chriss (2000) eq. (7) puts the half-spread INSIDE the fixed
    cost, so there is no separate slippage term. Banding it would be the third
    count addendum 370 warns against."""
    v2 = next(s for s in build_default_registry().schedules
              if s.instrument_id == "BTC-USD" and s.version == "2")
    assert v2.slippage_bps == 0.0
    assert v2.slippage_spread_bps == 0.0
    assert "slippage" not in v2.unmeasured_uncertainty


# ───────────────────────────────── the schema defect, closed

def test_impact_band_is_now_independent_of_its_point():
    """Before `G15`, `price()` returned `Amount(impact, impact * 0.5)`, so a zero
    point FORCED a zero band and a bounded-but-not-zero component was
    inexpressible."""
    v2 = next(s for s in build_default_registry().schedules
              if s.instrument_id == "BTC-USD" and s.version == "2")
    assert v2.impact_coefficient == 0.0, "the point is still zero"
    parts = v2.price("BUY", 10_000.0)
    assert parts["market_impact"].bps == 0.0
    assert parts["market_impact"].spread_bps == pytest.approx(IMPACT_U_BPS)


def test_a_schedule_without_a_registered_band_keeps_the_old_arithmetic_exactly():
    base = next(s for s in build_default_registry().schedules
                if s.instrument_id == "ISUS" and s.version == "1")
    assert base.impact_spread_bps == 0.0
    for size in (100.0, 10_000.0, 1e6):
        parts = base.price("BUY", size)
        impact = base.impact_coefficient * math.sqrt(size / 1000.0)
        assert parts["market_impact"].bps == impact
        assert parts["market_impact"].spread_bps == impact * 0.5


def test_registering_a_band_changes_no_POINT():
    """A band is a statement about uncertainty. If it moved a point it would be
    a cost act of a different kind."""
    reg = CostRegistry()
    base = next(s for s in build_default_registry().schedules
                if s.instrument_id == "BTC-USD" and s.version == "2")
    without = CostSchedule(**dict(base.__dict__))
    without.instrument_id = "NOBAND-USD"
    without.impact_spread_bps = 0.0
    without.spread_spread_bps = 0.0
    reg.register(without)
    for size in (100.0, 10_000.0, 1e6):
        a = base.price("BUY", size)
        b = without.price("BUY", size)
        for k in a:
            assert a[k].bps == b[k].bps, (k, size)


# ───────────────────────────────── the gate's plants

@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-band-ignored"], True),
    (["--plant-band-into-point"], True),
    (["--plant-band-on-closed"], True),
])
def test_the_mc_gate_plants_fire(flags, expect_red):
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_cost_band.py",
         "--worlds", "400", "--seed", "20260926", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-900:]
