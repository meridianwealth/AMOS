r"""Which adapter prices this venue — the one place a venue is declared.

`G05 CP-FEE-ADAPTERS` (ledger addendum 363 step 4: *"`build_fee_adapter(venue,
config)`. Pin: an unregistered venue raises; adding one is one line."*)

**363'S PIN IS KEPT AND MADE STRONGER.** An unregistered venue raises, and
adding one is one line of `VENUE_FORMS`. It additionally refuses a venue/form
pair the estate has never declared: today Kraken charges a percentage of
notional and nothing else, so a Kraken row that resolved to the per-share form
is a mis-registration, and pricing it would produce a number with no basis
rather than a refusal.

Mirrors `execution/live_factory.build_live_adapter`, which is the pattern this
estate already uses to pick a venue's order transport. Same shape, same reason:
one declaration site, and an unknown venue is a raise.

WHY A VENUE DECLARES ITS FORMS RATHER THAN JUST ITS ADAPTER
============================================================
Measured 2026-09-26: **IBKR uses both forms and Kraken shares one of them.** A
venue-to-adapter map would therefore be a venue-to-branching-adapter map. A
venue-to-forms map says the true thing — what shapes of fee this venue is known
to charge us — and the adapter is then chosen by the dated row itself.
"""
from __future__ import annotations

from .venue_fee_adapter_base import (
    NOTIONAL_FORM, NOTIONAL_MIN_FORM, PER_SHARE_FORM, VenueFeeAdapter,
    VenueFeeAdapterAbsent, resolve_form,
)
from .venue_fee_notional import NotionalBpsFeeAdapter
from .venue_fee_notional_min import NotionalBpsMinFeeAdapter
from .venue_fee_per_share import PerShareFeeAdapter

#: form id -> the adapter that implements it. **A form id is versioned and its
#: arithmetic is frozen**: if a formula shape ever changes it becomes `_v2` and
#: the `_v1` entry stays, because a schedule dated before the change must still
#: price the way it priced then. `tests/test_venue_fee_adapters.py` holds the
#: mapping as a ratchet that may only GAIN entries.
ADAPTERS: dict = {
    NOTIONAL_FORM: NotionalBpsFeeAdapter(),
    NOTIONAL_MIN_FORM: NotionalBpsMinFeeAdapter(),
    PER_SHARE_FORM: PerShareFeeAdapter(),
}

#: venue -> the fee forms that venue is declared to charge us. Adding a venue
#: is ONE line here; adding a venue with a genuinely new fee shape is that line
#: plus one adapter, which is 363's *"one adapter + one factory line"*.
#:
#: Read off `build_default_registry()` on 2026-09-26 rather than assumed:
#:   kraken  — 3 schedules, all notional (BTC-USD v1/v2, XRP-USD)
#:   ibkr    — 5 notional (ISUS v1/v2, three fx crosses) + 4 per-share (US eq)
#: `G37 CP-FEE-FLOOR` (2026-10-05): ibkr gains `notional_bps_min_v1` because
#: its own what-if arithmetic was MEASURED charging a floored rate on ISUS.
#: **Kraken does not gain it** — nothing has been measured charging Kraken a
#: minimum, and a venue priced by a form it does not use is this module's own
#: definition of "a number with no basis".
VENUE_FORMS: dict = {
    "kraken": frozenset({NOTIONAL_FORM}),
    "ibkr": frozenset({NOTIONAL_FORM, NOTIONAL_MIN_FORM, PER_SHARE_FORM}),
}


def build_fee_adapter(venue: str, form: str) -> VenueFeeAdapter:
    """The adapter for this venue and form, or a raise. Never a default."""
    declared = VENUE_FORMS.get((venue or "").lower())
    if declared is None:
        raise VenueFeeAdapterAbsent(
            f"venue {venue!r} declares no fee forms. Add it to VENUE_FORMS "
            "with the forms it charges; there is no default, because a venue "
            "priced by a form it does not use is a number with no basis.")
    if form not in declared:
        raise VenueFeeAdapterAbsent(
            f"venue {venue!r} is not declared to charge form {form!r} "
            f"(declared: {sorted(declared)}). Either the schedule is "
            "mis-registered, or this venue has started charging a shape the "
            "estate has not recorded.")
    adapter = ADAPTERS.get(form)
    if adapter is None:
        raise VenueFeeAdapterAbsent(
            f"form {form!r} has no adapter. A form id is versioned: add the "
            "new adapter, and leave the old one in place for rows dated "
            "before the change.")
    return adapter


def adapter_for(schedule) -> VenueFeeAdapter:
    """The adapter for a dated schedule row, resolved from the row's own fields.

    The one entry point `CostSchedule.price()` uses. The form is derived rather
    than stored, so a historical re-price uses the form implied by the row that
    applied then — see `venue_fee_adapter_base` on why a stored form string
    would be undated state in the pricing path.
    """
    return build_fee_adapter(schedule.venue, resolve_form(schedule))
