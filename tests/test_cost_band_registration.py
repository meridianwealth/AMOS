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
import os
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
    # Scoped to BAND_EVIDENCE_RUN_ON 2026-10-01 (addendum 467): a third
    # walk-the-book day was added, and this pin is about the 12 observations the
    # REGISTERED u was derived from, not about every run that will ever exist.
    # Unscoped it read 18 and would break on every new day of evidence.
    vals = [p["walk_the_book"]["impact_beyond_touch_bps"]
            for r in rows if r.get("instrument", "").startswith("BTC")
            and str(r.get("run_on", ""))[:10] == BAND_EVIDENCE_RUN_ON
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
    # Scoped to the band's own date for the same reason as above, and because
    # this check's own message says "the two SAME-DAY runs". Today's run pays
    # 0.0 at USD 1,000 -- the order fits at the touch -- which divided by zero.
    by_size = {}
    for r in rows:
        if not r.get("instrument", "").startswith("BTC"):
            continue
        if str(r.get("run_on", ""))[:10] != BAND_EVIDENCE_RUN_ON:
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
        # `G22 CP-HALFSPREAD` (2026-10-01): the spread leg's BAND halves
        # with its point, so the quadrature moves SUB-LINEARLY — the impact
        # term is untouched and dominates. 0.8986 -> 0.8961, which is
        # correct rather than a halving, and is why this is computed here
        # from the constants rather than written as a literal.
        assert b.width.bps == pytest.approx(
            math.sqrt((SPREAD_SD_BPS / 2) ** 2 + IMPACT_U_BPS ** 2),
            abs=1e-4)
        assert b.worst_case_bps == pytest.approx(80.8961, abs=1e-3)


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
    # 15 as of 2026-10-01: CHFSGD v2, the synthetic (G18, addendum 490),
    # which measured a SPREAD and is still UNRESOLVED - the third row running
    # to do so, for the same reason: no fx depth feed.
    assert len(reg.schedules) == 15
    assert sorted(resolved) == ["BTC-USD@2", "XRP-USD@1"], resolved
    assert len(unresolved) == 13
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
    """**NOTED 2026-10-02 (`G28`): this test is weaker than its name claims.**

    It multiplied `impact_coefficient` by `sqrt(size/1000)` and compared — but
    the coefficient is 0.0 on every registered schedule, so the product was
    `0.0 * anything` and the assertion pinned NOTHING about the form. It passed
    unchanged when the sqrt law was retired, which is the proof.

    Left asserting what it can actually see — a zero point and a zero band,
    exactly — with the form's own pins in
    `tests/test_impact_form_measured.py`. Recorded rather than quietly
    strengthened, because a test whose name overstates its reach is worth
    knowing about.
    """
    base = next(s for s in build_default_registry().schedules
                if s.instrument_id == "ISUS" and s.version == "1")
    assert base.impact_spread_bps == 0.0
    assert base.impact_coefficient == 0.0
    assert base.impact_profile == ()
    for size in (100.0, 10_000.0, 1e6):
        parts = base.price("BUY", size)
        assert parts["market_impact"].bps == 0.0
        assert parts["market_impact"].spread_bps == 0.0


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

# ---------------------------------------------------------------------------
# `X20 CP-BAND-GRADE`, 2026-10-01 — the two halves graded SEPARATELY.
#
# Resolved by Claude on Hussain's explicit delegation, and marked a
# SELF-RESOLVED ruling rather than his. The grading is a DISCLOSURE act: no
# registered figure moves, and these pins exist so neither half can change
# grade silently and so the impact half's discharge condition stays stated.
# ---------------------------------------------------------------------------

IMPACT_MEASUREMENTS = "data/health/impact_measurements.jsonl"


def _open_kraken_schedules():
    return [s for s in build_default_registry().schedules
            if s.venue == "kraken" and s.effective_to is None]


#: The band registered by `G15` was derived from the runs of THIS date, and
#: these pins are about that evidence. Filtering on it deliberately: `G28
#: CP-IMPACT-FORM` discharges by ADDING runs on later days, and a pin that
#: counted every run in the file would break on the first one added — a check
#: that punishes the evidence it is waiting for.
BAND_EVIDENCE_RUN_ON = "2026-09-22"


def _walk_runs(run_on=BAND_EVIDENCE_RUN_ON):
    """The walk-the-book runs behind the impact band, as (size -> bps) dicts.

    `run_on=None` returns every run in the file, which is how a later row can
    ask what evidence now exists rather than what the band was built on.
    """
    rows = []
    with open(IMPACT_MEASUREMENTS, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            if "walk-the-book" not in row.get("basis", ""):
                continue
            if run_on is not None and str(row.get("run_on", ""))[:10] != run_on:
                continue
            rows.append({p["notional_usd"]:
                         p["walk_the_book"]["impact_beyond_touch_bps"]
                         for p in row["profile"]})
    return rows


def test_the_band_grading_reaches_stated_gaps_and_not_only_a_comment():
    """**The defect this act repairs.** The band's PROVISIONAL marking lived
    in a `#:` comment, which no consumer reads — and this file's own sibling
    pin in `test_cost_registry_xrp.py` states the principle: a gap declared on
    a schedule nobody reads is not a disclosure. It is now a stated gap."""
    for s in _open_kraken_schedules():
        gaps = " ".join(s.stated_gaps)
        assert "COST BAND GRADED 2026-10-01" in gaps, s.schedule_id


def test_the_two_halves_carry_DIFFERENT_grades_and_the_spread_half_is_ratified():
    """Grading them as one would have ratified 12 observations on the strength
    of 51,044 unrelated ones."""
    for s in _open_kraken_schedules():
        gaps = " ".join(s.stated_gaps)
        assert "SPREAD HALF RATIFIED" in gaps, s.schedule_id
        assert "IMPACT HALF KEPT PROVISIONAL" in gaps, s.schedule_id


def test_the_impact_half_is_not_discharged_and_names_what_would_discharge_it():
    """A kept marking without a discharge condition is a stall, not a ruling."""
    for s in _open_kraken_schedules():
        gaps = " ".join(s.stated_gaps)
        assert "DISCHARGES ON" in gaps, s.schedule_id
        assert "two further SEPARATE days" in gaps, s.schedule_id


def test_NEITHER_registered_figure_moved_because_this_was_not_a_cost_act():
    """The whole grading changes disclosure and nothing else."""
    for s in _open_kraken_schedules():
        assert s.spread_spread_bps == 0.0782, s.schedule_id
        assert s.impact_spread_bps == 0.8952, s.schedule_id


# --- the break-test: the measured facts that REFUTE a scalar impact band ----

def test_the_registered_u_is_max_over_root_three_not_GUMs_half_width():
    """**The arithmetic finding, pinned in BOTH directions so neither number
    can drift in silence.**

    Addendum 440 cites GUM JCGM 100:2008 SS4.3.7 and sets `a` to 1.5505, the
    maximum observed. SS4.3.7's `a` is the HALF-WIDTH, `(a+ - a-)/2`. Impact
    beyond the touch is non-negative by construction — walking further into a
    book cannot win price improvement — so the interval is [0, 1.5505], its
    half-width is 0.7752, and GUM reads u = 0.4476 with the estimate at the
    MIDPOINT rather than at the floor.

    This test asserts the discrepancy EXISTS; it does not assert either value
    is the one to ship. Narrowing 0.8952 to 0.4476 while the point stays at
    0.0 would make the pair understate further, which is why the repair is
    recorded and deliberately not taken here."""
    observed_max = 1.5505
    registered = 0.8952
    assert round(observed_max / math.sqrt(3), 4) == registered
    gum_half_width = observed_max / 2.0
    assert round(gum_half_width / math.sqrt(3), 4) == 0.4476
    assert registered > gum_half_width / math.sqrt(3)


def test_impact_is_SIZE_STRUCTURED_in_the_record_so_a_scalar_cannot_carry_it():
    """Impact rises monotonically with order size in BOTH runs, from exactly
    0.0 while the order fits at the touch. A scalar band is charged equally to
    a USD 33 order that provably pays nothing and a USD 500,000 order that
    pays up to 1.55 bps."""
    if not os.path.exists(IMPACT_MEASUREMENTS):
        pytest.skip("no impact measurements in this environment")
    runs = _walk_runs()
    assert len(runs) == 2, (
        f"expected the 2 runs of {BAND_EVIDENCE_RUN_ON} that the band was "
        f"derived from, got {len(runs)}")
    for run in runs:
        sizes = sorted(run)
        vals = [run[s] for s in sizes]
        assert vals == sorted(vals), vals          # monotone non-decreasing
        assert vals[0] == 0.0, vals                # fits at the touch, pays 0
        assert vals[-1] > 0.9, vals


def test_the_two_runs_disagree_at_the_SAME_size_which_is_why_it_stays_provisional():
    """**The load-bearing measurement of this grading.** Both runs are from
    2026-09-22. At a fixed order size they disagree by 1.59x to 6.16x, so the
    spread between them is not sampling noise around a stable quantity — the
    book moved materially between two reads on one day. Two reads cannot bound
    that, however the bound is computed, and THAT is the reason the impact half
    is kept rather than the thinness of twelve."""
    if not os.path.exists(IMPACT_MEASUREMENTS):
        pytest.skip("no impact measurements in this environment")
    a, b = _walk_runs()
    ratios = [max(a[s], b[s]) / min(a[s], b[s])
              for s in sorted(a) if min(a[s], b[s]) > 0]
    assert ratios, "no comparable non-zero sizes"
    assert round(min(ratios), 2) >= 1.59, ratios
    assert round(max(ratios), 2) >= 4.0, ratios


def test_the_sqrt_law_the_point_uses_is_outside_its_validated_domain_here():
    """The record's own rows mark the square-root form unvalidated here.

    **This test asserts the RECORD, not the code, which is why it survived
    `G28`.** ~~`price()` computes impact as
    `impact_coefficient * sqrt(size/1000)`.~~ **Retired 2026-10-02 (`G28
    CP-IMPACT-FORM`, addendum 504): `price()` now reads a MEASURED profile**,
    and a bare coefficient with no profile raises. What this still pins is the
    reason that had to happen — every `sqrt_law` row in the record carries
    `within_validated_domain: false`, so fitting the coefficient to this data
    would have propagated a refuted form. Kept because the record's own verdict
    is the evidence the repair rests on."""
    if not os.path.exists(IMPACT_MEASUREMENTS):
        pytest.skip("no impact measurements in this environment")
    with open(IMPACT_MEASUREMENTS, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            if "walk-the-book" not in row.get("basis", ""):
                continue
            if str(row.get("run_on", ""))[:10] != BAND_EVIDENCE_RUN_ON:
                continue
            for p in row["profile"]:
                assert p["sqrt_law"]["within_validated_domain"] is False
