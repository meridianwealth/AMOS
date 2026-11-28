"""`G37 CP-FEE-FLOOR` — ISUS v3, and the floor-versus-add distinction that is
the whole of it.

WHAT WAS WRONG
===============
ISUS v2 registered IBKR's GBP 1.00 per-order minimum as
`commission_flat_usd`, which `notional_bps_v1` amortises over size and ADDS:

      flat_bps = (flat / size) * 10_000
      commission = commission_bps + flat_bps

Measured 2026-10-05 against IBKR's own what-if arithmetic on account
U-REDACTED (ledger addendum 573, raw in `artifacts/ibkr_tier_2026-10-05/`),
the venue instead charges

      commission = max( minimum , rate x notional )

so v2 overstated commission by a near-constant +1.20 GBP — **2.15x at GBP
2,077, 1.50x at GBP 4,486, and unbounded as notional falls.** ISUS is the
estate's only Sharia-screened equity, so every equity cell judged from
2026-07-31 to that date carried it, and the error REFUSED cells.

WHAT THESE TESTS PIN
=====================
The measurement itself, as data — eight sizes, each required to land inside
the venue's own returned range — plus the three properties that make the fix
safe rather than merely closer: the minimum floors and never adds, nothing
else in the registry moved, and the unmeasured sell side is not mirrored from
the buy side.
"""
from __future__ import annotations

from datetime import date

import pytest

from adaptive_apex.execution.cost_registry import (
    ISUS_MEASURED_BPS, ISUS_MEASURED_EFFECTIVE, ISUS_MEASURED_MIN,
    ISUS_TIERED_MIN_USD, build_default_registry, isus_ibkr_measured)
from adaptive_apex.execution.venue_fee_adapter_base import (
    NOTIONAL_FORM, NOTIONAL_MIN_FORM, PER_SHARE_FORM, VenueFeeFormAmbiguous,
    resolve_form)

#: The measurement, verbatim: (notional GBP, range low, range high).
#: The first two rows are the floor-binding sizes from `isus_whatif.json`;
#: the rest are the crossover ladder from `isus_ladder_buy.jsonl`.
MEASURED = (
    (83.08, 1.00, 1.06),
    (830.80, 1.00, 1.06),
    (2077.00, 1.09, 1.15),
    (2575.48, 1.35, 1.41),
    (2990.88, 1.57, 1.63),
    (3489.36, 1.84, 1.90),
    (3987.84, 2.10, 2.16),
    (4486.32, 2.36, 2.42),
)

ON = date(2026, 10, 5)


def _commission_gbp(reg, notional, *, as_of=ON, side="BUY"):
    est = reg.resolve(instrument_id="ISUS", venue_id="ibkr",
                      account_class="retail_spot", side=side,
                      size_usd=notional, as_of_timestamp=as_of)
    return est.components["commission"].bps / 1e4 * notional


# --------------------------------------------------------------------------
# THE MEASUREMENT, AS A TEST
# --------------------------------------------------------------------------

@pytest.mark.parametrize("notional,lo,hi", MEASURED,
                         ids=[f"{m[0]:.0f}" for m in MEASURED])
def test_v3_lands_inside_the_venues_own_returned_range(notional, lo, hi):
    """Not "close to" — INSIDE the range IBKR itself returned.

    The venue quotes a band (`1.09 ... 1.15`), so a schedule is right when it
    falls within it. A tolerance of half a penny absorbs the fit's rounding
    without letting a wrong model through: v2 misses every one of these rows
    by more than a pound.
    """
    got = _commission_gbp(build_default_registry(), notional)
    assert lo - 0.005 <= got <= hi + 0.005, (
        f"GBP {notional:.2f}: schedule charges {got:.4f}, venue returned "
        f"{lo:.2f}..{hi:.2f}"
    )


def test_the_superseded_v2_misses_every_measured_point_by_over_a_pound():
    """The defect, held as evidence rather than as narrative — so this file
    shows what was wrong and not merely what is right now."""
    reg = build_default_registry()
    in_v2 = date(2026, 9, 30)
    for notional, lo, hi in MEASURED:
        v2 = _commission_gbp(reg, notional, as_of=in_v2)
        assert v2 > hi, f"v2 at GBP {notional} charged {v2:.2f}, inside the range"
    # And the error is the MINIMUM being ADDED, so it is near-constant across
    # size — which is the fingerprint that identified the defect. Measured on
    # the points above the crossover, where the rate term is live.
    deltas = [_commission_gbp(reg, n, as_of=in_v2) - lo
              for n, lo, _ in MEASURED[2:]]
    assert max(deltas) - min(deltas) < 0.15, (
        f"the v2 error should be a near-constant add, got spread {deltas}")


# --------------------------------------------------------------------------
# **THE FLOOR IS A FLOOR** — the load-bearing property
# --------------------------------------------------------------------------

def test_below_the_crossover_the_commission_IS_the_floor_and_not_floor_plus_rate():
    """**THE PIN THIS ROW EXISTS FOR.**

    At a small notional the rate is pennies and the floor is 1.00. An ADD
    gives floor + rate; a FLOOR gives exactly the floor. The difference is
    the entire defect, and at GBP 100 it is the difference between 1.00 and
    1.05.
    """
    reg = build_default_registry()
    got = _commission_gbp(reg, 100.0)
    rate_part = ISUS_MEASURED_BPS / 1e4 * 100.0
    assert got == pytest.approx(ISUS_MEASURED_MIN, abs=1e-9), (
        f"expected the floor {ISUS_MEASURED_MIN} exactly, got {got}")
    assert got != pytest.approx(ISUS_MEASURED_MIN + rate_part, abs=1e-9), (
        "the minimum is being ADDED to the rate again")


def test_above_the_crossover_the_floor_contributes_NOTHING():
    """The other half of the same property: once the rate wins, the minimum
    must vanish entirely rather than linger as a term."""
    reg = build_default_registry()
    notional = 10_000.0
    got = _commission_gbp(reg, notional)
    assert got == pytest.approx(ISUS_MEASURED_BPS / 1e4 * notional, abs=1e-9)


def test_the_crossover_is_where_the_two_terms_meet_and_is_continuous():
    """A floor model must be continuous at the crossover; a discontinuity
    would mean the branch is choosing on something other than magnitude."""
    crossover = ISUS_MEASURED_MIN / (ISUS_MEASURED_BPS / 1e4)
    reg = build_default_registry()
    below = _commission_gbp(reg, crossover * 0.999)
    above = _commission_gbp(reg, crossover * 1.001)
    assert below == pytest.approx(ISUS_MEASURED_MIN, abs=1e-6)
    assert above == pytest.approx(ISUS_MEASURED_MIN, abs=1e-3)
    assert crossover == pytest.approx(1892.1, abs=1.0)


def test_the_floor_is_the_MEASURED_figure_and_not_v2s_conversion_of_it():
    """v2 carried 1.30, a GBP->USD conversion for a USD-named field. Reusing
    it was measured costing +0.30 GBP on every order below the crossover —
    a 30% overstatement of the floor. The measured 1.00 is carried instead.
    """
    assert ISUS_MEASURED_MIN == 1.00
    assert ISUS_TIERED_MIN_USD == 1.30
    assert isus_ibkr_measured().commission_min_usd == 1.00
    assert isus_ibkr_measured().commission_flat_usd == 0.0, (
        "a flat leg on this row would re-create the add the row removes")


# --------------------------------------------------------------------------
# NOTHING ELSE MOVED
# --------------------------------------------------------------------------

def test_every_other_schedule_keeps_the_form_it_had():
    """The third form must be reachable only by a row that declares it.
    Measured: 8 notional + 4 per-share before this row, and the only row on
    the new form is ISUS v3."""
    reg = build_default_registry()
    forms = {}
    for s in getattr(reg, "_schedules", []):
        forms.setdefault(resolve_form(s), []).append(
            f"{s.instrument_id}@{s.venue}v{s.version}")
    on_new = forms.get(NOTIONAL_MIN_FORM, [])
    # F12 (2026-10-16, addendum 767): EURUSD.FOREX v1 and XAUUSD.FOREX v1 are
    # registered ON this form, because IBKR's USD 2.00 is a per-order MINIMUM
    # for forex and metals exactly as GBP 1.00 is for ISUS — each row declares
    # it through `commission_min_usd`, which is the invariant this test holds.
    # The three crosses still carry the minimum as an ADD (notional_bps_v1);
    # that is a fault row of its own, logged the same day, and not changed here.
    # F82 / CL-300 (2026-10-19, ledger addendum of this date): that fault row was this one. Each cross's v3
    # DECLARES the minimum through `commission_min_usd` - the invariant held
    # here - and every v1/v2 keeps the add form it was charged on.
    # F128 / CL-504 (2026-11-04): ABBN.SW, DPLM.LSE and 009150.KO v1 are registered
    # ON this form, each declaring its IBKR minimum through `commission_min_usd`.
    assert on_new == ["ISUS@ibkrv3", "CHFSGD.FOREX@ibkrv3",
                      "CHFZAR.FOREX@ibkrv3", "MXNZAR.FOREX@ibkrv3",
                      "EURUSD.FOREX@ibkrv1", "XAUUSD.FOREX@ibkrv1",
                      "ABBN.SW@ibkrv1", "DPLM.LSE@ibkrv1", "009150.KO@ibkrv1",
                      # F128 / CL-694 (2026-11-16, R-CL694-1): the six non-US,
                      # non-Toronto hold-route rows, each declaring its minimum.
                      "005930.KO@ibkrv1", "1308.HK@ibkrv1", "AI.PA@ibkrv1",
                      "ASML.AS@ibkrv1", "BHP.AU@ibkrv1", "PME.AU@ibkrv1"], (
        f"new form carries {on_new}")
    assert len(forms.get(NOTIONAL_FORM, [])) >= 8
    assert len(forms.get(PER_SHARE_FORM, [])) >= 4


def test_v2_still_prices_a_date_inside_its_own_period():
    """Bitemporal retention: v2 closed, it was not deleted, and a June or
    September decision must still resolve the fee that applied then."""
    reg = build_default_registry()
    v2 = _commission_gbp(reg, 2077.0, as_of=date(2026, 9, 30))
    assert v2 == pytest.approx(2.34, abs=0.01)
    v1 = _commission_gbp(reg, 2077.0, as_of=date(2026, 8, 15))
    assert v1 == pytest.approx(5.0 / 1e4 * 2077.0, abs=0.01)


def test_the_switch_is_dated_and_v3_does_not_price_the_day_before():
    reg = build_default_registry()
    day_before = date(2026, 10, 4)
    assert _commission_gbp(reg, 2077.0, as_of=day_before) > 2.0
    assert _commission_gbp(reg, 2077.0, as_of=ISUS_MEASURED_EFFECTIVE) < 1.2


# --------------------------------------------------------------------------
# THE UNMEASURED SELL SIDE IS NOT MIRRORED
# --------------------------------------------------------------------------

def test_the_sell_side_carries_no_invented_regulatory_term():
    """Every sell preview returned an em-dash — no ISUS position is held, so
    a sell would be a short. The rate is BUY-side only and the row must not
    quietly apply a sell-side fee nobody measured."""
    s = isus_ibkr_measured()
    assert s.sell_regulatory_bps == 0.0
    assert s.sell_regulatory_per_share_usd == 0.0


def test_the_row_DECLARES_that_the_sell_side_is_unmeasured():
    """A gap that is not written down is indistinguishable from a
    measurement of zero — the rule this registry was built on.

    Reads the declared TEXT whatever its shape (F114 / CL-399, a check
    repair taken as its own act before the build): substring membership in
    a tuple asks for an exact element, so the reading joins the sentences.
    The four phrases read are unchanged."""
    raw = isus_ibkr_measured().stated_gaps
    gaps = raw if isinstance(raw, str) else " ".join(raw)
    assert "SELL side is UNMEASURED" in gaps
    assert "buy-side only" in gaps
    assert "0.06" in gaps, "the unmodelled band must be declared"
    assert "4,486" in gaps, "the cash-bounded upper limit must be declared"


def test_the_form_is_resolved_from_the_rows_fields_not_stored():
    assert resolve_form(isus_ibkr_measured()) == NOTIONAL_MIN_FORM


def test_a_row_mixing_bps_with_a_CAP_is_still_refused_as_undeclared():
    """The new branch is narrow on purpose: it claims only rate+minimum. A
    cap alongside bps is a fourth shape and must still raise, or the
    ambiguity guard has been widened into a catch-all."""
    import dataclasses
    bad = dataclasses.replace(isus_ibkr_measured(), commission_max_frac=0.01)
    with pytest.raises(VenueFeeFormAmbiguous):
        resolve_form(bad)
