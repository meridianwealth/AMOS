r"""`G05 CP-FEE-ADAPTERS` — the fee FORM has a boundary, and it drops nothing.

The row's pin: *"`venue_fee_adapter_base` + Kraken and IBKR adapters, pinned to
reproduce today's registry output IDENTICALLY so the lift provably changes no
number."*

WHAT IS PINNED HERE AND WHAT IS PINNED BY THE MC GATE
=======================================================
These tests hold the STRUCTURE — the two forms are disjoint, the factory refuses
what it has not been told, a dropped component raises, the mapping is a ratchet.
**The identity claim itself is the MC gate's** (`scripts/mc_venue_fee_adapters.py`):
twelve registered rows, four of them carrying identical rates, cannot sweep the
sizes at which the minimum, the maximum and the FINRA cap bind. A pass over the
registered rows alone would be an uncounted-trials pass, so it is asserted here
only as a floor and proven there over 4,000 worlds.

THE DEVIATION FROM ADDENDUM 363, ASSERTED SO IT CANNOT DRIFT BACK SILENTLY
===========================================================================
363 names `venue_fee_kraken.py` and `venue_fee_ibkr.py`. The adapters are keyed
by FORM instead, because IBKR uses both forms and Kraken shares one with IBKR —
so venue-keying yields one adapter that branches internally and one duplicated
formula. `test_the_two_venues_share_a_form_which_is_why_forms_are_the_unit`
measures that off the live registry rather than restating it.
"""
from __future__ import annotations

import pytest

from adaptive_apex.execution import venue_fee_adapter_base as base
from adaptive_apex.execution.cost_registry import (
    CostRegistryMisuse, CostSchedule, build_default_registry,
)
from adaptive_apex.execution.venue_fee_factory import (
    ADAPTERS, VENUE_FORMS, adapter_for, build_fee_adapter,
)


@pytest.fixture()
def registered():
    return list(build_default_registry().schedules)


def _by_form(rows):
    out = {}
    for s in rows:
        out.setdefault(base.resolve_form(s), []).append(s)
    return out


# ───────────────────────────────── the forms are a fact, not a design choice

def test_the_two_forms_are_disjoint_across_every_registered_schedule(registered):
    """**THE MEASUREMENT THE WHOLE FACTORING RESTS ON.**

    If a row ever carries both a notional commission and a per-share one, the
    forms are no longer disjoint, `resolve_form` cannot infer, and this build's
    central premise is gone. It would be a third form and must be declared.
    """
    # *Dated 2026-10-05 (`G37 CP-FEE-FLOOR`, addendum 573).* **THE THIRD FORM
    # THIS TEST PREDICTED NOW EXISTS**, and the prediction came with its own
    # instruction: *"It would be a third form and must be declared."* It is
    # declared — `notional_bps_min_v1`, a rate on notional FLOORED at a
    # minimum, measured as IBKR's own arithmetic on ISUS.
    #
    # **The invariant this test exists for is unchanged and is still asserted
    # below: `resolve_form` must INFER a single form for every row.** What
    # moves is only the means — a row carrying both field groups is no longer
    # impossible, it is the declared third form, and any OTHER such row still
    # raises. The both-carrying rows are named so a second one cannot appear
    # unnoticed.
    both = []
    for s in registered:
        notional = [n for n in base.NOTIONAL_FIELDS
                    if float(getattr(s, n)) != 0.0]
        per_share = [n for n in base.PER_SHARE_FIELDS
                     if float(getattr(s, n)) != 0.0]
        if notional and per_share:
            both.append((f"{s.schedule_id}@{s.version}",
                         base.resolve_form(s), notional, per_share))
            continue
        assert base.resolve_form(s) in (base.NOTIONAL_FORM,
                                        base.PER_SHARE_FORM)

    # *Dated 2026-10-16 (F12, addendum 772).* Two more rows DECLARE the third
    # form: EURUSD.FOREX v1 and XAUUSD.FOREX v1 carry IBKR's USD 2.00 per-order
    # minimum as `commission_min_usd` — a floor, G37's measured arithmetic —
    # rather than the flat ADD the three crosses still carry (fault CL-300).
    # Named here so a fourth cannot appear unnoticed; the invariant below
    # (every both-carrying row resolves to the DECLARED form) is unchanged.
    # *Dated 2026-10-19 (F82 / CL-300 (2026-10-19, ledger addendum of this date)).* Three more rows DECLARE the
    # third form: the crosses' v3, the fix of fault CL-300 named above - each v2's
    # USD figure moved to `commission_min_usd`. The invariant is unchanged.
    # *Dated 2026-11-04 (F128 / CL-504).* Three more rows DECLARE the third form:
    # the non-US equities of R-CL504-1, a rate floored at a minimum. Unchanged.
    assert sorted(b[0] for b in both) == sorted([
        "EQ_009150_KO_IBKR_TIERED_INTERIM_UNMEASURED@1",
        "EQ_ABBN_SW_IBKR_TIERED_INTERIM_UNMEASURED@1",
        "EQ_DPLM_LSE_IBKR_TIERED_INTERIM_UNMEASURED@1",
        "FX_CHFSGD_IBKR_INTERIM_UNMEASURED@3", "FX_CHFZAR_IBKR_INTERIM_UNMEASURED@3",
        "FX_EURUSD_IBKR_INTERIM_UNMEASURED@1", "FX_MXNZAR_IBKR_INTERIM_UNMEASURED@3",
        "ISUS_IBKR_MEASURED@3", "METAL_XAUUSD_IBKR_INTERIM_UNMEASURED@1",
        # *Dated 2026-11-16 (F128 / CL-694).* Six more rows DECLARE the third
        # form: R-CL694-1's non-US, non-Toronto rows. The invariant is unchanged.
        "EQ_005930_KO_IBKR_TIERED_INTERIM_UNMEASURED@1",
        "EQ_1308_HK_IBKR_TIERED_INTERIM_UNMEASURED@1",
        "EQ_AI_PA_IBKR_TIERED_INTERIM_UNMEASURED@1",
        "EQ_ASML_AS_IBKR_TIERED_INTERIM_UNMEASURED@1",
        "EQ_BHP_AU_IBKR_TIERED_INTERIM_UNMEASURED@1",
        "EQ_PME_AU_IBKR_TIERED_INTERIM_UNMEASURED@1"]), (
        f"a row other than the nine declared ones carries both field groups: {both}")
    for _name, form, _n, _p in both:
        assert form == base.NOTIONAL_MIN_FORM, (
            "a both-carrying row resolved to an inferred form, so the "
            "declaration is not what is deciding")


def test_every_registered_schedule_resolves_to_a_declared_form(registered):
    for s in registered:
        form = base.resolve_form(s)
        assert form in ADAPTERS, (s.schedule_id, form)
        assert form in VENUE_FORMS[s.venue], (s.schedule_id, s.venue, form)


def test_the_two_venues_share_a_form_which_is_why_forms_are_the_unit(registered):
    """The measured case against keying adapters by venue (363 steps 2-4).

    Not an argument: IBKR charges both forms and Kraken charges one of IBKR's.
    A venue-keyed `venue_fee_ibkr` would branch on form internally and a
    `venue_fee_kraken` would duplicate the notional arithmetic.
    """
    forms_by_venue = {}
    for s in registered:
        forms_by_venue.setdefault(s.venue, set()).add(base.resolve_form(s))
    # 2 -> 3 on 2026-10-05: ibkr gained `notional_bps_min_v1` (`G37`). The
    # claim this test makes is about the RELATIONSHIP, not the number — a
    # venue-keyed adapter would still have to branch internally, and more
    # forms at one venue strengthens that rather than weakening it.
    assert len(forms_by_venue["ibkr"]) == 3, forms_by_venue
    assert forms_by_venue["kraken"] < forms_by_venue["ibkr"], forms_by_venue
    assert base.NOTIONAL_FORM in forms_by_venue["kraken"] & forms_by_venue["ibkr"]


def test_the_counts_per_form_are_measured_not_assumed(registered):
    by = _by_form(registered)
    # NINE as of 2026-09-26: MXNZAR gained a dated v2 (addendum 441, `G16`).
    # A re-registration does not change the FORM — a percentage of notional is
    # still a percentage of notional — which is the factoring holding up.
    # TEN as of 2026-09-30: CHFZAR gained a dated v2 (addendum 452, `G17`),
    # its spread MEASURED from the venue's own realtime quotes rather than
    # estimated from bars. **The form is unchanged for the second time, and by
    # a bigger change of basis than G16's** — quotes rather than a different
    # bar estimator — which is the factoring holding up again. A count that
    # tracks registrations rather than forms is what this test exists to be:
    # if a future registration ever DID change the form split, this is where
    # it would show.
    # ELEVEN as of 2026-10-01: CHFSGD gained a dated v2 (addendum 490,
    # `G18`), its spread a measured SYNTHETIC of two legs and its
    # commission DOUBLED because a synthetic side is two orders. **The
    # form is unchanged for the THIRD time, and by the biggest change of
    # basis yet** - a two-leg construction rather than a single quote -
    # because a doubled percentage of notional plus a doubled flat
    # minimum is still a percentage of notional plus a flat minimum.
    # That is the factoring holding where it would be easiest to break.
    assert len(by[base.NOTIONAL_FORM]) == 11, sorted(
        s.schedule_id for s in by[base.NOTIONAL_FORM])
    # SIX per-share as of 2026-10-16: AMD.US and CHRW.US gained a dated v2
    # (`F81` / CL-281) - the spread point measured from the account's own
    # quotes with a LIVE one-tick floor. **The form is unchanged for the
    # fourth time**: a per-share commission with a minimum and a maximum is
    # still that, whatever the spread leg beside it reads.
    # SEVEN per-share as of 2026-10-16 (F12, addendum 772): SPY.US v1 on the
    # same per-share leg as the four 2026-09-22 names, with a bound for its
    # spread point. The form is unchanged for the fifth time. The eleven
    # notional rows are unchanged: EURUSD and XAUUSD went to the MINIMUM form,
    # which the test above names.
    # NINE per-share as of 2026-11-04 (F128 / CL-504): MCK.US and PSO.US v1 on the
    # same leg. The form is unchanged for the sixth time; the three non-US rows
    # went to the MINIMUM form, which the test above names.
    # THIRTY-FIVE as of 2026-11-16 (F128 / CL-694): the 22 US rows and the 4
    # Toronto rows of R-CL694-1 (CAD 0.008 a share). Unchanged form, seventh time.
    assert len(by[base.PER_SHARE_FORM]) == 35, sorted(
        s.schedule_id for s in by[base.PER_SHARE_FORM])


# ───────────────────────────────── 363 step 1's pin, in its strong form

def test_a_non_zero_fee_field_the_form_cannot_read_raises(registered):
    """The pin: *an adapter that omits a component raises rather than
    returning zero.*"""
    s = CostSchedule(**dict(_by_form(registered)[base.NOTIONAL_FORM][0].__dict__))
    s.sell_regulatory_bps = 0.206          # a leg the notional form never reads
    with pytest.raises(base.FeeComponentDropped) as exc:
        base.NOTIONAL_FORM  # noqa: B018 - readability of the case under test
        ADAPTERS[base.NOTIONAL_FORM].quote(s, side="SELL_TO_CLOSE",
                                           size_usd=1_000.0)
    assert "sell_regulatory_bps" in str(exc.value)


def test_a_row_carrying_both_forms_is_refused_rather_than_guessed(registered):
    s = CostSchedule(**dict(_by_form(registered)[base.PER_SHARE_FORM][0].__dict__))
    s.commission_bps = 5.0                 # now both forms at once
    with pytest.raises(base.VenueFeeFormAmbiguous):
        base.resolve_form(s)


def test_a_per_share_schedule_without_a_share_price_raises(registered):
    s = _by_form(registered)[base.PER_SHARE_FORM][0]
    with pytest.raises(CostRegistryMisuse) as exc:
        adapter_for(s).quote(s, side="BUY", size_usd=1_000.0)
    assert "share price" in str(exc.value)


def test_an_all_zero_commission_resolves_and_says_so_in_the_trace(registered):
    """A 0% pair is a real Kraken product and also what a forgotten
    registration looks like. It prices (notional times zero, which is what it
    charges) and the trace flags it; requiring the zero to be DECLARED is
    `G06 CP-COST-CONFIG`'s, recorded as a stated gap rather than fixed by a
    raise that would change behaviour beyond this lift.
    """
    s = CostSchedule(**dict(_by_form(registered)[base.NOTIONAL_FORM][0].__dict__))
    s.commission_bps = 0.0
    s.commission_flat_usd = 0.0
    assert base.resolve_form(s) == base.NOTIONAL_FORM
    q = adapter_for(s).quote(s, side="BUY", size_usd=1_000.0)
    assert q.commission_bps == 0.0
    assert q.trace["zero_commission"] is True


# ───────────────────────────────── 363 step 4's pin: the factory

def test_an_unregistered_venue_raises_and_adding_one_is_one_line():
    with pytest.raises(base.VenueFeeAdapterAbsent) as exc:
        build_fee_adapter("coinbase", base.NOTIONAL_FORM)
    assert "declares no fee forms" in str(exc.value)
    assert set(VENUE_FORMS) == {"kraken", "ibkr"}


def test_a_venue_priced_by_a_form_it_does_not_charge_raises():
    """Stronger than the pin. Kraken charges a percentage of notional and
    nothing else, so a Kraken row resolving to per-share is a
    mis-registration, and a number with no basis is worse than a refusal."""
    with pytest.raises(base.VenueFeeAdapterAbsent) as exc:
        build_fee_adapter("kraken", base.PER_SHARE_FORM)
    assert "not declared to charge form" in str(exc.value)


def test_an_undeclared_form_raises_rather_than_defaulting():
    with pytest.raises(base.VenueFeeAdapterAbsent):
        build_fee_adapter("ibkr", "per_contract_v1")


def test_the_form_mapping_is_a_ratchet_that_may_only_gain_entries():
    """A form id is versioned and its arithmetic is frozen.

    If `per_share_v1` is ever re-derived, a row dated before the change would
    re-price under the new shape — the retroactive change to record-time
    information Fowler names in terms. The remedy is a `_v2` id beside the
    `_v1` one, and this asserts the ids present today are still present.
    """
    assert {base.NOTIONAL_FORM, base.PER_SHARE_FORM} <= set(ADAPTERS)
    assert base.NOTIONAL_FORM.endswith("_v1")
    assert base.PER_SHARE_FORM.endswith("_v1")


# ───────────────────────────────── identity: the floor here, the proof in MC

def test_the_registered_rows_price_as_they_did_before_the_lift(registered):
    """The floor. Three sizes per row, against figures computed from the
    schedule's own fields by the pre-refactor expression.

    *Dated 2026-10-05 (`G37`).* **Scoped to the forms the LIFT refactored.**
    `notional_bps_min_v1` did not exist at the lift, so a row on it has no
    "before" to price as — `_legacy_commission` below is the pre-refactor
    expression and it has no floor branch for a notional row, by construction.
    Scoping by FORM rather than by schedule name, because the form is the
    property that decides it: any future row on either lifted form is swept
    automatically, and a row on the new form is covered by
    `tests/test_cost_registry_isus_measured.py` against the MEASUREMENT
    instead, which is a stronger check than identity with an old formula.
    """
    lifted = (base.NOTIONAL_FORM, base.PER_SHARE_FORM)
    swept = [s for s in registered if base.resolve_form(s) in lifted]
    assert len(swept) >= 12, (
        f"only {len(swept)} rows on the lifted forms; the identity floor has "
        "lost its population")
    for s in swept:
        px = 10.0 if s.needs_share_price else None
        for size in (1_000.0, 100_000.0, 5_000_000.0):
            for side in ("BUY", "SELL_TO_CLOSE"):
                parts = s.price(side, size, share_price_usd=px)
                expected = _legacy_commission(s, size, px)
                assert parts["commission"].bps == expected, (
                    s.schedule_id, side, size, parts["commission"].bps, expected)


def _legacy_commission(s, size_usd, px):
    """The pre-refactor expression, kept here so this test does not check the
    code under test against itself."""
    flat_bps = (s.commission_flat_usd / size_usd) * 10_000
    per_share_bps = 0.0
    if s.needs_share_price:
        shares = size_usd / px
        comm = s.commission_per_share_usd * shares
        if s.commission_min_usd > 0:
            comm = max(comm, s.commission_min_usd)
        if s.commission_max_frac > 0:
            comm = min(comm, s.commission_max_frac * size_usd)
        comm += s.venue_per_share_usd * shares
        per_share_bps = comm / size_usd * 1e4
    return s.commission_bps + flat_bps + per_share_bps


def test_spread_slippage_and_impact_are_untouched_by_the_lift(registered):
    """~~R2's build is `G22 CP-HALFSPREAD` behind `CP-RESCORE`. This asserts
    the lift did not quietly take it: the spread leg is still the schedule's
    own field, in full, not halved.~~

    **RE-POINTED 2026-10-01: `G22 CP-HALFSPREAD` SHIPPED, and this guard did
    its job.** It existed so the fee-form lift could not take R2's build by
    accident; the build has now been taken deliberately, with its own
    ruling, its own primary-source verification and its own re-scoring
    stage (addendum 455 scored this check MOVED AND CORRECT and said G22
    must update it as part of shipping).

    **The invariant is unchanged and is the part that matters: the spread
    leg still comes from THE SCHEDULE'S OWN FIELD** and not from a caller,
    a constant or a config scalar. Only the factor moved, from 1 to 1/2, so
    a lift that started sourcing spread from anywhere else still fails
    here."""
    for s in registered:
        px = 10.0 if s.needs_share_price else None
        parts = s.price("BUY", 100_000.0, share_price_usd=px)
        # `F81` (2026-10-16): the leg is still the schedule's OWN fields - the
        # registered point floored at the schedule's own tick at this price
        # (`spread_point_bps`), never a caller's, a constant's or a config
        # scalar's. At USD 10 the one-tick floor (10 bps) binds on the two v2
        # rows, which is the mechanism and not a leak.
        assert parts["spread_cost"].bps == s.spread_point_bps(px) / 2.0, s.schedule_id
        if not s.spread_floor_tick_usd:
            assert parts["spread_cost"].bps == s.spread_bps / 2.0, s.schedule_id
        assert parts["slippage"].bps == s.slippage_bps, s.schedule_id


# ───────────────────────────────── the MC gate's own plants, asserted here

@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-reorder-minimum"], True),
    (["--plant-drop-venue-leg"], True),
    (["--plant-tidy-flat"], True),
])
def test_the_mc_gate_plants_fire(flags, expect_red):
    """**A GATE WHOSE PLANTS ARE NEVER RUN IS A GATE NOBODY CHECKS.**

    Run in-process at a small world count. The full sweep is the script's own
    default; this asserts the plants still bite after any edit to the adapters.
    """
    import importlib
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_venue_fee_adapters.py",
         "--worlds", "600", "--seed", "20260926", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-900:]
    # the adapters are monkey-patched in that child process only
    importlib.import_module("adaptive_apex.execution.venue_fee_per_share")


def test_the_weakener_masks_a_real_defect_which_is_why_identity_is_exact():
    """`--plant-approx` is not a plant; it is the demonstration that comparing
    to 1e-9 hides a real reordering. Asserted as a PAIR, because the first
    draft asserted it as a plant and the gate correctly refused to fire."""
    import subprocess
    import sys

    def red(*flags):
        return subprocess.run(
            [sys.executable, "scripts/mc_venue_fee_adapters.py",
             "--worlds", "600", "--seed", "20260926", *flags],
            capture_output=True, text=True).returncode != 0

    assert red("--plant-tidy-flat"), "exact comparison must catch the tidy"
    assert not red("--plant-tidy-flat", "--plant-approx"), (
        "1e-9 must HIDE it — if this starts failing, the perturbation grew and "
        "the pair no longer demonstrates that exactness is load-bearing")
