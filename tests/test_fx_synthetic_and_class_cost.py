r"""`G18 CP-FX-CHFSGD` and `G19 CP-FX-CLASSCOST` — the synthetic, and the class
figure that follows the crosses instead of remembering them.

**WHY `G18` WAS STARTABLE AT ALL, since its own cell said otherwise.** It read
*"Measuring a spread for a pair the venue cannot trade is not worth doing"* —
true for LIVE purposes and false for PAPER ones. One paper strategy runs on
CHFSGD and was charged the registered 11.510 against a measured 0.5522, so its
evidence was 20.84x wrong; and `SIDE_COST_BY_CLASS['fx']` is defined as the
widest registered cross, which was CHFSGD's 11.510 — so that one figure
mis-priced every fx strategy in the book.

**THE RESEARCH, GRADED.**
  * **A — the synthetic spread is the SUM of its legs BY CONSTRUCTION**, not by
    estimate: the cross bid takes the leg combination giving the smallest result
    and the ask the largest, so both spreads are crossed (standard cross-rate
    construction; UMass FINOPMGT413 week 3).
  * **B — a synthetic is typically WIDER than a directly quoted cross**,
    practitioner-published, **and confirmed by our own measurement**: CHF.ZAR
    direct 1.3082 against its legs at 1.7162. So the leg sum is an upper bound
    where a direct quote exists and the EXACT cost where none does.
  * The source arguing the other way would claim a synthetic can beat the leg
    sum. The construction forbids it — you must cross both books — and only a
    dealer quoting the cross directly can be tighter, which is what CHFSGD
    lacks.

**RECONCILED:** the code said 11.510 (Corwin-Schultz on daily bars, inside
addendum 326's ~20 bps noise floor for that family — the same artefact `G17`
found in CHFZAR's 20.37); the vault's own DoD already said *"Roll reads
near-zero when the bounce is too small for 15-minute closes"*; the research says
the leg sum is the construction. All three agreed 11.510 was not a spread.

**EVIDENCE GRADE, stated:** ONE window, 10 and 9 realtime-graded samples,
European hours — WEAKER than CHFZAR's three windows and 152 samples. The band is
the legs' within-window ranges summed, NOT a between-window sd, which one window
cannot produce. PROVISIONAL.
"""
from __future__ import annotations

from datetime import date

import pytest

from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.testing.asset_access import (
    FxClassCostAbsent, SIDE_COST_BY_CLASS, widest_open_fx_side_cost_bps,
)

CHFSGD_SYNTH = 0.5522
CHFSGD_V1 = 11.510
CHFSGD_V2_EFFECTIVE = date(2026, 10, 1)


def _chfsgd(version):
    return next(s for s in build_default_registry().schedules
                if s.instrument_id == "CHFSGD.FOREX" and s.version == version)


# ----------------------------------------------------- G18: the synthetic

def test_the_synthetic_spread_is_the_SUM_of_the_measured_legs():
    """USD.CHF 0.2396 + USD.SGD 0.3126 = 0.5522, and the sum is the
    CONSTRUCTION rather than an estimate."""
    assert _chfsgd("2").spread_bps == pytest.approx(CHFSGD_SYNTH)
    assert pytest.approx(CHFSGD_SYNTH, abs=1e-4) == 0.2396 + 0.3126


def test_v1_is_CLOSED_AND_RETAINED_so_a_september_decision_is_unchanged():
    """The bitemporal split, the BTC-USD v1/v2 pattern. A decision dated before
    the measurement must still resolve to the figure it was actually charged —
    today's knowledge is never applied backwards."""
    v1 = _chfsgd("1")
    assert v1.spread_bps == CHFSGD_V1
    assert v1.effective_to == CHFSGD_V2_EFFECTIVE
    reg = build_default_registry()
    before = reg.resolve(instrument_id="CHFSGD.FOREX", venue_id="ibkr",
                         account_class="retail_spot", side="BUY",
                         size_usd=100_000.0,
                         as_of_timestamp=date(2026, 9, 20))
    # G22 charges HALF the registered spread per side
    assert before.spread_cost.bps == pytest.approx(CHFSGD_V1 / 2)


def test_the_COMMISSION_IS_DOUBLED_because_a_synthetic_side_is_TWO_orders():
    """**The part the schema almost hid.** A synthetic SIDE is two orders — buy
    one leg, sell the other — so a round trip is FOUR. The builder hardcoded a
    single-order commission, so any spread registered here would have
    understated commission by 2x whatever it was."""
    v2, v1 = _chfsgd("2"), _chfsgd("1")
    assert (v2.commission_bps, v2.commission_flat_usd) == (0.40, 4.00)
    assert (v1.commission_bps, v1.commission_flat_usd) == (0.20, 2.00), (
        "v1 must stay single-order: it described a period when the cross was "
        "believed directly tradeable")


def test_every_OTHER_cross_keeps_the_single_order_commission():
    """The parameterisation is additive. If this fails, a default changed and
    two crosses silently became synthetic."""
    for inst in ("CHFZAR.FOREX", "MXNZAR.FOREX"):
        for s in build_default_registry().schedules:
            if s.instrument_id == inst:
                assert s.commission_bps == 0.20, (inst, s.version)
                # F82 / CL-300 (2026-10-19, ledger addendum of this date): from v3 the single order's USD 2.00 is
                # carried as the MINIMUM, not the add - still ONE order's.
                usd = (s.commission_flat_usd, s.commission_min_usd)
                assert usd == ((2.00, 0.0) if s.version != "3" else (0.0, 2.00)), (
                    inst, s.version)


def test_the_stated_gaps_carry_the_SYNTHETIC_structure_and_its_WEAKER_grade():
    """A reader must not be able to take 0.5522 for a directly quoted spread,
    nor for evidence as strong as CHFZAR's."""
    gaps = " ".join(_chfsgd("2").stated_gaps)
    assert "SYNTHETIC" in gaps
    assert "COMMISSION IS DOUBLED" in gaps
    assert "RESEARCH-ONLY" in gaps
    assert "ONE window" in gaps and "WEAKER than CHFZAR" in gaps
    assert "PROVISIONAL" in gaps


def test_the_spread_leaves_the_unmeasured_set_but_slippage_and_impact_do_not():
    """A measured COMPONENT is not a measured BAND — the distinction three
    successive fx rows have now held."""
    um = set(_chfsgd("2").unmeasured_uncertainty)
    assert "spread_cost" not in um
    assert {"slippage", "market_impact"} <= um


# ------------------------------------------- G19: the class figure follows

def test_the_fx_class_cost_IS_the_widest_OPEN_cross():
    """Its own definition, now mechanical. ~~29.45 literal~~ — that froze on
    2026-09-11 while three re-registrations moved underneath it, overstating by
    4.75x by its own definition and charged to every fx strategy."""
    reg = build_default_registry()
    open_sides = [(s.spread_bps + s.commission_bps, s.instrument_id)
                  for s in reg.schedules
                  if s.asset_class == "fx" and s.effective_to is None]
    assert SIDE_COST_BY_CLASS["fx"] == pytest.approx(max(open_sides)[0] / 1e4)
    assert SIDE_COST_BY_CLASS["fx"] != pytest.approx((0.20 + 29.25) / 1e4)


def test_CLOSED_schedules_are_EXCLUDED_or_the_figure_never_falls():
    """A closed schedule describes a period the estate has LEFT. Counting it
    would hold the class cost at a superseded cross's width forever — which is
    precisely how the literal got stuck at MXNZAR's v1 for twenty days."""
    reg = build_default_registry()
    closed = [s.spread_bps + s.commission_bps for s in reg.schedules
              if s.asset_class == "fx" and s.effective_to is not None]
    assert closed, "no closed fx schedule: this test has nothing to prove"
    assert widest_open_fx_side_cost_bps() < max(closed), (
        "the widest OPEN cross is not tighter than the widest closed one, so "
        "this test cannot tell exclusion from inclusion")


def test_it_stays_CONSERVATIVE_the_widest_and_not_a_mean():
    """A class figure that understated the worst cross would admit cells the
    per-cross truth refuses. Deliberately the max."""
    reg = build_default_registry()
    sides = [s.spread_bps + s.commission_bps for s in reg.schedules
             if s.asset_class == "fx" and s.effective_to is None]
    assert widest_open_fx_side_cost_bps() == max(sides)
    assert widest_open_fx_side_cost_bps() > sum(sides) / len(sides)


def test_an_empty_registry_RAISES_rather_than_returning_zero():
    """The registry's no-silent-zero rule reaching paper: an fx class with
    nothing priced is a condition to report, never a cost of zero."""
    class _Empty:
        schedules = ()
    with pytest.raises(FxClassCostAbsent, match="not .*cost of zero|condition"):
        widest_open_fx_side_cost_bps(_Empty())


def test_crypto_and_equity_stay_LITERAL_on_purpose():
    """Their definitions cite ONE figure each — a registered Kraken rate and a
    measured paper constant — not a reduction over a set. Deriving them would
    change what they MEAN."""
    assert SIDE_COST_BY_CLASS["crypto"] == pytest.approx(80.0 / 1e4)
    assert SIDE_COST_BY_CLASS["equity"] == pytest.approx(5.51 / 1e4)
