r"""How a venue charges COMMISSION — the interface, and what may never be dropped.

`G05 CP-FEE-ADAPTERS` (register row; ledger addendum 363 step 1, addendum 430
folded it). Mirrors `live_adapter_base.py`, which is the pattern this estate
already uses for the other per-venue thing it owns: order transport.

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing.** `CostSchedule` is a UNION of every venue's fee form. On
2026-09-22 IBKR's per-share pricing added **seven fields and a branch** to a
class every venue shares, and the class's own comment manages the coupling by
hand: *"Defaults of 0.0 leave every existing schedule byte-identical in
behaviour."* So a new venue whose fee has a shape nobody has met yet widens a
class that BTC-USD, ISUS and three fx crosses all resolve through.

**What the system does today in its absence.** `CostSchedule.price()` branches
on `needs_share_price` and prices both forms inline. It is correct, it is
bitemporal, and it works — the gap is not a defect in what it computes. The gap
is that the venue-shaped arithmetic has no boundary, so the next form widens
the shared class again.

**AND THE REGISTER ROW'S OWN FRAMING IS TOO WEAK, measured.** The row says a
new venue means editing the registry. It does not: a venue whose fee is a
percentage of notional enters today as a data row and needs no code at all —
`FX_*_IBKR` and `KRAKEN_*` are the same form at different rates. What needs
code is a new *structural form*. That is the gap, and it is narrower and more
real than "a new venue".

WHY THE ADAPTERS ARE KEYED BY FORM AND NOT BY VENUE
=====================================================
**Addendum 363 steps 2-4 name `venue_fee_kraken.py`, `venue_fee_ibkr.py` and
`build_fee_adapter(venue, config)`. This deviates, on measured grounds**, and
the deviation is recorded rather than quietly taken.

Dumped from `build_default_registry()` on 2026-09-26, the nine fee-bearing
fields across all twelve registered schedules partition **disjointly** into
exactly two forms:

      notional_bps_v1   8 schedules   commission_bps, commission_flat_usd
                                      non-zero; every per-share field ZERO
      per_share_v1      4 schedules   the per-share, minimum, maximum, venue
                                      and sell-regulatory fields non-zero;
                                      commission_bps and the flat fee ZERO

**IBKR uses BOTH forms** (per-share for US equities, notional-plus-minimum for
ISUS and the three fx crosses) **and Kraken shares one of them with IBKR.** So
a `venue_fee_ibkr.py` would have to branch on form internally — the union
defect moved one level down — and `venue_fee_kraken.py` would hold a second
copy of the notional formula. Keying by form gives two adapters with no
branching and no duplicated arithmetic.

363's PIN IS KEPT: `build_fee_adapter` still takes a venue and still raises on
an unregistered one. It now also refuses a venue/form pair the estate has never
declared, which is strictly stronger — a venue cannot be priced by a form it
does not use.

WHAT THIS DOES THAT THE PIN DOES NOT REQUIRE
==============================================
The pin is *"an adapter that omits a component raises rather than returning
zero"*. Satisfied by any raise. Two things here are not required by it:

  1. **NO FEE-BEARING FIELD MAY BE SILENTLY IGNORED.** Each adapter declares
     the fields it consumes, and `check_consumes` refuses a schedule carrying a
     non-zero fee field the chosen form does not read. That turns a
     mis-resolved form from a silent under-price into a raise — and it is what
     makes deriving the form from the fields safe rather than a guess.
  2. **THE FORM IS A PURE FUNCTION OF THE DATED ROW'S OWN FIELDS.** No form
     string is stored, so nothing undated enters the pricing path. See the
     bitemporal note below; this is the part the counter-source changed.

THE RESEARCH THIS RESTS ON, GRADED
====================================
**[A for the FORM, B for the LEVEL] Kraken's own published fee schedule**
(kraken.com/features/fee-schedule, read 2026-09-26). The form is
`notional x rate`, maker and taker separate, the rate keyed on a 30-day volume
tier ladder (12 standard + 5 Pro rungs) **and on the pair's category** —
standard crypto starts 0.40% maker / 0.80% taker, stablecoin and FX pairs at
0.20% both sides, some promotional pairs at 0%. Graded A for the form because
the document IS the contract; B for the level, because what a given account is
charged is tier-dependent and the venue is selling trading.

  **IT CORROBORATES OUR OWN MEASUREMENT AT THE CURRENT RUNG AND IS REFUTED AT
  THE NEXT.** Addendum 360 read the account's own TradeVolume endpoint on
  2026-09-23: taker 0.8000%, maker 0.4000% — the published Tier 1 exactly, two
  independent sources agreeing. But the next rung measured 0.6000% taker,
  against the retail schedule's own next tier, and that addendum struck its own
  a-priori sweep in terms: *"I guessed the next rung from Kraken's generally
  published retail schedule at 26 bps a side. It is 60. That public schedule
  does not apply to this account."*

  **CONSEQUENCE FOR THIS BUILD, and it is why step 2's wording was not taken
  literally.** 363 step 2 says the Kraken adapter owns the *"volume rung"*. An
  adapter holding a ladder is an adapter holding the figure that addendum 360
  struck. Here **no adapter holds any rate**: rates come from the dated
  schedule row, and the account's own measured ladder is `G07
  CP-FEE-STATE`'s job. The 360 error is structurally unavailable.

  **AND A CORRECTION IT FORCES.** CLAUDE.md's XRP-USD note reads that Kraken
  keys its tier *"on account volume and class rather than on the pair"*. The
  venue's own page says the rate depends on the pair's CATEGORY as well. The
  80bps figure for XRP-USD is unaffected — it is a standard crypto pair — but
  the stated basis is too strong, and it would be wrong for a stablecoin or FX
  pair. Our own measurement loop already reads the fee PER PAIR
  (`venue_fee_measure.kraken_trade_volume`, *"the account's own current fee per
  pair"*), so the measurement side was always right and only the sentence was
  loose.

**[A for the pattern] Fowler, "Patterns for Things That Change With Time"**
(martinfowler.com/eaaDev/timeNarrative.html, read 2026-09-26) — the source
read deliberately because it **argues the other way**. It is the case for
keeping derivation in dated data rather than in code, and it moved this design:

  > *"it's often better to store a detailed trace of the calculations when you
  > calculate the bill. That satisfies the requirement in a much simpler way
  > than a bitemporal object model."*

  > *"record-temporal information can only be updated with current updates.
  > Not just would a retroactive change to record-temporal information break
  > the integrity of the record..."*

  **THE RISK IT NAMES IS REAL AND THIS DESIGN WOULD HAVE HAD IT.** A fee *form*
  living in code has no `effective_from`. If the form changed, a re-price of a
  June decision would silently use the new shape — a retroactive change to what
  the estate believed it paid, which is exactly what the registry's
  bitemporality exists to forbid. Two answers, both taken:

    * the form is DERIVED from the dated row's fields, so a historical re-price
      uses the form implied by the row that applied then. Nothing undated is
      introduced, which is a better answer than a stored form string would be.
    * every quote carries a TRACE of its own inputs and intermediate terms,
      which is Fowler's own remedy, and the registry already has the place to
      put it (`RegistryCostEstimate.source_values`).

  **THE HONEST LIMIT, STATED:** if the arithmetic of `per_share_v1` itself is
  ever edited, history moves. The mitigation is the `_v1` suffix and a test that
  the field-to-form mapping may only ever GAIN entries, never change one. That
  is a ratchet, not a proof, and it is recorded as such.

**[NOT USED — C] Broker marketing comparisons of "lowest commission".** Read
none, cited none. They price a headline rung, not an account.

WHAT IS DELIBERATELY NOT IN SCOPE
===================================
**SPREAD, SLIPPAGE AND IMPACT STAY EXACTLY WHERE THEY ARE.** Ruling R2 charges
a HALF spread per side; it is ruled, its build is REVERTED, and it is `G22
CP-HALFSPREAD` behind the `CP-RESCORE` stage. Touching the spread leg here
would ship R2's build without its re-scoring stage, which R3 forbids in terms.
An adapter here reads two things and nothing else: COMMISSION and the
SELL-SIDE REGULATORY legs.

**`execution/fees.py` IS NOT WHAT THIS IS, and it is the nearest duplicate.**
That module is a deprecated per-venue `FeeEngine` with maker/taker rates. It is
unimported by design. It also has no dates, no per-pair key, and
`get_schedule` falls back to `paper_default` for an unknown venue — three of
the exact defects the registry exists to prevent. Nothing here imports it and
nothing here revives it.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import ClassVar, Optional


class VenueFeeAdapterAbsent(Exception):
    """No adapter is declared for this venue, or for this venue's form.

    Deliberately a raise and never a default: `fees.py`'s `paper_default`
    fallback is the shape this refuses.
    """


class VenueFeeFormAmbiguous(Exception):
    """A schedule carries fields from more than one form at once.

    Measured 2026-09-26: the two forms are DISJOINT across all twelve
    registered schedules. A row carrying both a notional commission and a
    per-share commission is a third form nobody has declared, and pricing it
    under either would drop half of what it charges.
    """


class FeeComponentDropped(Exception):
    """363 step 1's pin, in its strong form.

    The schedule carries a non-zero fee-bearing field that the resolved form
    does not read, so pricing it would silently under-charge. Raised rather
    than returning the part it happens to understand.
    """


#: The fields an adapter may read. **Everything else on a `CostSchedule` is
#: NOT an adapter's business** — spread and slippage are estimated rather than
#: scheduled, impact is a coefficient over size, and the BUY-side transaction
#: tax is a jurisdiction's, not a venue's.
FEE_BEARING_FIELDS: tuple = (
    "commission_bps",
    "commission_flat_usd",
    "commission_per_share_usd",
    "commission_min_usd",
    "commission_max_frac",
    "venue_per_share_usd",
    "sell_regulatory_bps",
    "sell_regulatory_per_share_usd",
    "sell_regulatory_cap_usd",
)

#: The two forms, and the fields each is allowed to read. Measured off
#: `build_default_registry()` rather than asserted.
NOTIONAL_FORM = "notional_bps_v1"
PER_SHARE_FORM = "per_share_v1"
#: `G37 CP-FEE-FLOOR` (2026-10-05, addendum 573). A rate on notional FLOORED
#: at a minimum — measured as IBKR's own arithmetic on ISUS, against which
#: `notional_bps_v1`'s flat ADD overstated commission 1.50x to 2.15x.
NOTIONAL_MIN_FORM = "notional_bps_min_v1"

NOTIONAL_FIELDS = frozenset({"commission_bps", "commission_flat_usd"})
PER_SHARE_FIELDS = frozenset(FEE_BEARING_FIELDS) - NOTIONAL_FIELDS
#: The third form reads exactly two fields and no others. **Deliberately NOT
#: the union of the two sets**: a row of this form carrying a cap, a per-share
#: rate or a regulatory term is a fourth shape and must be declared, so
#: `check_consumes` refuses it rather than silently ignoring the extra field.
NOTIONAL_MIN_FIELDS = frozenset({"commission_bps", "commission_min_usd"})


@dataclass(frozen=True)
class FeeQuote:
    """What a venue charges on one side of one trade, in bps of notional.

    Two numbers and nothing else, because `CostSchedule.price()` owns the rest
    of the estimate and must keep owning it.

    `trace` is Fowler's remedy made concrete: the inputs and the intermediate
    terms, recorded at the moment of pricing, so a figure can be audited
    without re-deriving it through whatever the code says today.
    """

    commission_bps: float
    sell_regulatory_bps: float
    form: str
    trace: dict = field(default_factory=dict)


class VenueFeeAdapter(ABC):
    """One fee FORM. Stateless, and it holds no rate of its own.

    Subclasses declare `form` and `consumes`. They receive the dated schedule
    row and read only their own fields from it, so every number they use
    carries the row's `effective_from` and `recorded_at`.
    """

    form: ClassVar[str] = ""
    consumes: ClassVar[frozenset] = frozenset()

    def check_consumes(self, schedule) -> None:
        """Refuse a schedule whose non-zero fee fields this form cannot read.

        The strong form of 363's pin. It fires on a MIS-RESOLVED form as well
        as on a mis-built adapter, which is what lets the form be derived from
        the fields rather than stored.
        """
        dropped = [n for n in FEE_BEARING_FIELDS
                   if n not in self.consumes and float(getattr(schedule, n)) != 0.0]
        if dropped:
            raise FeeComponentDropped(
                f"{schedule.schedule_id}@{schedule.version} carries non-zero "
                f"{', '.join(dropped)}, which form {self.form!r} does not read. "
                "Pricing it here would under-charge silently.")

    @abstractmethod
    def quote(self, schedule, *, side: str, size_usd: float,
              share_price_usd: Optional[float] = None) -> FeeQuote:
        """Commission and sell-side regulatory cost, in bps of notional."""
        raise NotImplementedError


def resolve_form(schedule) -> str:
    """Which form this dated row uses, from the row's OWN fields.

    **Nothing is stored and nothing is defaulted.** A stored form string would
    be undated state in code, which is the bitemporal hazard Fowler names; a
    default would be the silent fallback `fees.py` has and the registry
    forbids.

    THE ALL-ZERO CASE, AND WHY IT RESOLVES RATHER THAN RAISES. A schedule with
    every fee field zero is a genuine Kraken product — its own page lists
    promotional pairs at 0.0% maker — and it is also what a forgotten
    registration looks like. `CostSchedule.price()` returns 0.0 commission for
    such a row today without complaint, so raising here would be a NEW refusal
    and a behaviour change beyond this lift. It resolves to the notional form
    (notional times zero, which is what it charges) and the quote's trace
    carries `zero_commission`, so it is visible rather than merely correct.
    **Requiring a zero to be DECLARED belongs to `G06 CP-COST-CONFIG`**, where
    a YAML row can say so; recorded here as a stated gap rather than fixed by a
    raise that would break the pin.
    """
    notional = any(float(getattr(schedule, n)) != 0.0 for n in NOTIONAL_FIELDS)
    per_share = any(float(getattr(schedule, n)) != 0.0 for n in PER_SHARE_FIELDS)

    # `G37 CP-FEE-FLOOR` (2026-10-05, addendum 573). **THE THIRD FORM THIS
    # FUNCTION'S OWN RAISE PREDICTED** — "a row using both is a third form and
    # must be declared, not inferred". It is now declared, and this is the
    # declaration: a rate on notional FLOORED at a minimum, which is what
    # IBKR's own arithmetic was measured doing on ISUS.
    #
    # **Checked BEFORE the ambiguity raise and narrowly**, so the raise keeps
    # every other mixed row it was protecting: this branch requires the
    # notional side to be the RATE ALONE (no flat fee, which would be a
    # different shape again) and the per-share side to be the MINIMUM ALONE.
    # A row carrying a per-share rate, a cap, or a regulatory term alongside
    # `commission_bps` still raises, undeclared, exactly as before.
    if notional and per_share:
        only_rate = (float(schedule.commission_bps) != 0.0
                     and float(schedule.commission_flat_usd) == 0.0)
        only_min = (float(schedule.commission_min_usd) != 0.0
                    and not any(float(getattr(schedule, f)) != 0.0
                                for f in PER_SHARE_FIELDS
                                if f != "commission_min_usd"))
        if only_rate and only_min:
            return NOTIONAL_MIN_FORM
        raise VenueFeeFormAmbiguous(
            f"{schedule.schedule_id}@{schedule.version} carries both a notional "
            "commission and a per-share commission. The two forms are disjoint "
            "across every registered schedule; a row using both is a third form "
            "and must be declared, not inferred.")
    return PER_SHARE_FORM if per_share else NOTIONAL_FORM
