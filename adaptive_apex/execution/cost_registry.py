"""
Canonical cost registry — the single place a cost figure may come from.

Ported from the Meridian reference `cost_registry/cost_registry.py` (ARCH-06
Fix 2, closing R-002). Structure is unchanged; the adaptations to Apex are:

  * Size units are USD notional, not GBP — Apex is a USD-quoted crypto book.
    `size_gbp` -> `size_usd`, `commission_flat_gbp` -> `commission_flat_usd`.
  * The reference's `CostEstimate` is named `RegistryCostEstimate` here.
    `execution/cost_model.py` already owns a class called `CostEstimate` with
    a different shape; two same-named cost objects in adjacent modules is a
    wrong-import waiting to happen.
  * `CostSchedule` carries `liquidity_role`. In the reference the caller never
    states one. In Apex the caller used to (`liquidity_role="maker_like"`),
    and that caller-supplied default *was* R-002. The role is a property of
    the measured schedule, so the schedule owns it and no caller can override.
  * `CostSchedule` carries `stated_gaps` — Fix 2 §5.3: an unmeasured component
    is a gap that is recorded and reported, never interpolated and never a
    silent zero. The gaps surface on every estimate via `exclusions`.
  * `purification` is tri-state rather than the reference's present/absent.
    See `UnresolvedComponent` below.

Three rules, enforced in code rather than by convention:
  1. Asked for a cost it does not have, it raises. No default, no nearest
     match, no last-known value.
  2. Every lookup carries a date. It returns the fee that applied then, using
     only schedules that were known by then.
  3. Fields that do not apply are absent, not zero. There are no borrow or
     financing fields anywhere in this file.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Optional, Union

#: `G05 CP-FEE-ADAPTERS`. Safe at module scope in this direction only: the
#: factory and both adapters import nothing from here at module level, and
#: `venue_fee_per_share` takes `CostRegistryMisuse` inside the method that
#: needs it, deliberately, to keep this the one-way edge.
from . import fee_ladder
from .venue_fee_factory import adapter_for

REGISTRY_VERSION = "1.0"


class CostScheduleAbsent(Exception):
    """No schedule covers the request. Deliberately fatal — see rule 1."""


class CostRegistryMisuse(Exception):
    """Caller broke the contract, e.g. omitted a date."""


# --------------------------------------------------------------------- values

@dataclass(frozen=True)
class Amount:
    """A cost component: best estimate plus its spread, both in basis points.

    Spread is not decoration. A single number understates bad days, and the
    sizing logic that consumes this needs to see the tail.
    """
    bps: float
    spread_bps: float = 0.0

    def __post_init__(self):
        if self.bps < 0:
            raise CostRegistryMisuse("cost cannot be negative")
        if self.spread_bps < 0:
            raise CostRegistryMisuse("spread cannot be negative")


@dataclass(frozen=True)
class UnresolvedComponent:
    """A cost component that applies but whose rate is not yet knowable.

    Distinct from absent (`None`, the component does not apply to this
    instrument) and from `Amount(0.0)` (the component applies and has been
    measured at zero). Fix 2 §7 is explicit that the purification exclusion is
    "a gap disclosure, not a zero", and Apex can already tell the two apart:
    `InstrumentSpec.purification_required` says whether the component applies,
    while the rate awaits a Sharia ruling.

    An unresolved component contributes nothing to `total_bps` — there is no
    number to contribute — and always contributes a line to `exclusions`.
    """
    reason: str


Component = Union[Amount, UnresolvedComponent]


@dataclass(frozen=True)
class RegistryCostEstimate:
    """What a lookup returns. Every field populated or the lookup failed."""
    commission: Amount
    spread_cost: Amount
    slippage: Amount
    market_impact: Amount
    transaction_tax: Amount
    fx_conversion: Amount
    custody_platform: Amount
    purification: Optional[Component]   # None = N/A; Unresolved = awaiting ruling

    schedule_id: str
    schedule_version: str
    venue: str
    instrument_id: str
    account_class: str
    liquidity_role: str
    effective_from: date
    recorded_at: date
    as_of: date
    resolved_at: date
    side: str
    size_usd: float
    stated_gaps: tuple = ()
    #: `G25`: the `fee_ladder` resolution behind `commission`, or None where no
    #: ladder is committed for this account. The commission Amount already carries
    #: its point and its exposure; this is the basis, the staleness and the bound.
    tier: object = None
    #: `R-COST-CORRECTIONS`: the `(schedule_id, version)` rows the resolved row
    #: corrects, empty where it corrects nothing. Carried so a recorded lookup
    #: says it priced a RESTATED past and not a fee that was in force.
    corrects: tuple = ()
    #: `F93` / `CL-330` (2026-10-26): the `account_conversion.ConversionLeg`
    #: behind `fx_conversion` — its route, its note and its stated gap — or None
    #: on an estimate built without a lookup. `fx_conversion` already carries
    #: the point and the band; this is the basis.
    conversion: object = None

    # NOTE: there are deliberately no borrow_cost or financing_cost fields.
    # Adding one requires editing this class, which requires a review.

    @property
    def components(self) -> dict:
        d = {"commission": self.commission, "spread_cost": self.spread_cost,
             "slippage": self.slippage, "market_impact": self.market_impact,
             "transaction_tax": self.transaction_tax,
             "fx_conversion": self.fx_conversion,
             "custody_platform": self.custody_platform}
        if isinstance(self.purification, Amount):
            d["purification"] = self.purification
        return d

    @property
    def total_bps(self) -> float:
        return sum(a.bps for a in self.components.values())

    @property
    def total_spread_bps(self) -> float:
        """Independent components, so spreads combine in quadrature."""
        return math.sqrt(sum(a.spread_bps ** 2 for a in self.components.values()))

    @property
    def exclusions(self) -> list:
        out = list(self.stated_gaps)
        if isinstance(self.purification, UnresolvedComponent):
            out.append(self.purification.reason)
        return out

    @property
    def source_values(self) -> dict:
        """Itemised provenance, for the run record's `cost_source_values`.

        Every number the estimate is built from, keyed by component, so a
        recorded decision can be re-derived without the registry object.
        """
        out = {k: {"bps": v.bps, "spread_bps": v.spread_bps}
               for k, v in self.components.items()}
        if isinstance(self.purification, UnresolvedComponent):
            out["purification"] = {"status": "unresolved",
                                   "reason": self.purification.reason}
        elif self.purification is None:
            out["purification"] = {"status": "not_applicable"}
        return out

    def summary(self) -> str:
        lines = [f"{self.total_bps:.1f}bp total (spread {self.total_spread_bps:.1f}bp)"]
        for k, v in self.components.items():
            lines.append(f"    {k:<18}{v.bps:>7.1f}bp  +/-{v.spread_bps:.1f}")
        for e in self.exclusions:
            lines.append(f"    EXCLUDED: {e}")
        return "\n".join(lines)


# ------------------------------------------------------------------ schedules

#: `F114` / `CL-399`: every `CostSchedule` field annotated `tuple`. Each is read
#: by `tuple(...)` or `+` somewhere downstream, so a `str` in any of them is
#: split into characters there; pinned to the class's own annotations by
#: `tests/test_cost_schedule_gap_shape.py`.
SCHEDULE_TUPLE_FIELDS = ("stated_gaps", "unmeasured_uncertainty",
                         "impact_profile", "corrects")

#: `F85` / `CL-711`: the spread statistics a schedule may DECLARE. Each is a
#: field the quote samplers write as `<name>_spread_bps`
#: (`scripts/ibkr_quote_spread.py`, `venue_fee_measure.kraken_public_spread`),
#: so a declared statistic is one the drift reader can read like for like.
SPREAD_STATISTICS = ("median", "p90")


def schedule_shape_refusal(s) -> Optional[str]:
    """Why `s`'s declarations are the wrong SHAPE, or None: every tuple-typed
    field a tuple, every stated gap a sentence. The rule is
    `adaptive_apex/contracts/declared_gaps.py`'s, shared with the parameter
    store and the intraday spread profile (CL-688); this name is what
    `CostSchedule.__post_init__` calls, so one plant can replace it."""
    from adaptive_apex.contracts.declared_gaps import shape_refusal
    return shape_refusal(s, SCHEDULE_TUPLE_FIELDS)


@dataclass
class CostSchedule:
    """One fee arrangement, valid over a date range, known from a date.

    effective_from/to  — when this fee applied in the world.
    recorded_at        — when Apex learned of it. A schedule learned after a
                         decision was made was not available to that decision.
    """
    schedule_id: str
    version: str
    venue: str
    account_class: str
    instrument_id: str
    liquidity_role: str
    effective_from: date
    effective_to: Optional[date]
    recorded_at: date

    commission_bps: float
    commission_flat_usd: float
    spread_bps: float
    spread_spread_bps: float
    slippage_bps: float
    slippage_spread_bps: float
    #: ~~`impact_bps = coeff * sqrt(size_usd/1000)`~~ **RETIRED as the form
    #: 2026-10-02 (`G28 CP-IMPACT-FORM`).** The square-root law is an
    #: asymptotic form for metaorders at `Q/V >= 1e-4` (Toth et al. 2011); at
    #: this estate's participations (~1e-13) impact is linear then threshold
    #: (Bucci et al. 2019), which is what three days of walk-the-book measured.
    #:
    #: **It is kept as a FIELD and refused as a FORM.** A non-zero value with
    #: no `impact_profile` beside it now RAISES `ImpactFormRefused`, because
    #: `impact_estimate.registry_impact_bps` feeds this slot
    #: `impact_beyond_touch_bps` — **a bps figure measured AT A NOTIONAL** — and
    #: the old form multiplied it by `sqrt(size/1000)`, which equals 1.0 only
    #: at exactly USD 1,000 and 22.36x at USD 500,000. The two agreed at one
    #: size, which is why nothing caught it: the same shape as the ISUS flat
    #: fee modelled as bps, *"only correct at one notional"*.
    impact_coefficient: float
    transaction_tax_bps: float
    fx_conversion_bps: float
    custody_annual_bps: float
    typical_hold_days: float

    stated_gaps: tuple = ()

    #: PER-SHARE LEG (2026-09-22, the US-equity tiered registration): IBKR
    #: prices US stocks per SHARE with a per-order minimum and a maximum
    #: as a fraction of trade value, plus per-share venue and clearing
    #: fees; US regulators charge SELLS a rate (SEC Section 31) and a
    #: per-share fee with a cap (FINRA TAF). Defaults of 0.0 leave every
    #: existing schedule byte-identical in behaviour. A schedule with a
    #: per-share leg REQUIRES the share price at lookup (the registry's
    #: no-silent-zero rule: a per-share fee at an unknown price is not a
    #: number).
    commission_per_share_usd: float = 0.0
    commission_min_usd: float = 0.0
    commission_max_frac: float = 0.0        #: 0.0 = no maximum
    venue_per_share_usd: float = 0.0        #: exchange remove-liquidity + clearing
    sell_regulatory_bps: float = 0.0        #: SEC Section 31, sales only
    sell_regulatory_per_share_usd: float = 0.0   #: FINRA TAF, sales only
    sell_regulatory_cap_usd: float = 0.0    #: TAF cap per trade (0 = none)

    #: WHICH COMPONENTS' UNCERTAINTY IS UNMEASURED — the STRUCTURAL half of
    #: what `stated_gaps` says in prose. `G08 CP-SURFACE` (2026-09-26, ledger
    #: addendum 435).
    #:
    #: **Measured 2026-09-26: eight of the twelve registered schedules report a
    #: band of exactly 0.000 bps**, and every one of them is marked "interim,
    #: UNMEASURED". A zero band on an unmeasured figure reads as certainty, and
    #: `test_t7_unmeasured_components_are_declared_as_stated_gaps` already
    #: states the principle for the POINT — *"zero in the schedule because they
    #: were not measured ... required to be reported rather than read as a
    #: measurement of zero"*. This is that principle applied to the WIDTH.
    #:
    #: Declared rather than inferred from the prose: `REG-35e` break-tested a
    #: keyword gate over this estate's own sentences to 0 of 6, so a production
    #: mechanism reading `stated_gaps` for meaning is one that has already been
    #: refuted here. An empty tuple therefore means "every width on this
    #: schedule is a measurement", which is why each builder declares its own.
    unmeasured_uncertainty: tuple = ()

    #: WHAT CLASS OF ASSET THIS IS, declared by the schedule rather than parsed
    #: off the symbol. `G13 CP-ASSET-CLASS` (2026-09-26, ledger addendum 438).
    #:
    #: **Measured before building: the estate had TWO classifiers of different
    #: arity and they disagree on live paper instruments.**
    #:   `scripts/t1_paper_run.py` carried `"crypto" if inst.endswith(".CC")
    #:   else "equity"` — a TWO-way ternary, so the three registered fx crosses
    #:   in the paper book were charged EQUITY at 5.51 bps/side instead of fx at
    #:   29.45, a **5.34x under-charge across four strategy slots**.
    #:   `testing/asset_access.asset_class_of` is the four-way suffix parser and
    #:   is right about those — but returns None for `ISUS`, which has no
    #:   suffix at all, so it would BLOCK an instrument the registry has priced
    #:   since 2026-07-31.
    #:
    #: Neither classifier can be right, because **class is a property of the
    #: instrument and not of the spelling of its ticker.** Where a schedule
    #: exists it is the authority; the suffix parse remains for instruments the
    #: registry does not cover, which is 120 of 120 targeted rows (addendum
    #: 436). Empty means "this schedule has not declared one" and is never
    #: guessed from the id.
    asset_class: str = ""

    #: AN INDEPENDENT BAND FOR MARKET IMPACT. `G15 CP-BAND` (2026-09-26, ledger
    #: addendum 440).
    #:
    #: **THE SCHEMA DEFECT THIS CLOSES:** `price()` returned
    #: `Amount(impact, impact * 0.5)`, so impact's band was HARDCODED at half its
    #: own point. With `impact_coefficient` at 0.0 on every registered schedule
    #: that makes a component which is bounded-but-not-zero literally
    #: inexpressible -- a zero point forces a zero band. That is the
    #: no-silent-zero rule broken by the SCHEMA rather than by a caller.
    #:
    #: Left at zero it preserves the old arithmetic exactly, so every schedule
    #: that does not set it is byte-identical.
    impact_spread_bps: float = 0.0

    #: `G28 CP-IMPACT-FORM` (2026-10-02). The MEASURED impact shape, dated with
    #: the schedule like every other component.
    #:
    #: `impact_threshold_usd` is the notional resting at the touch when the
    #: profile was measured: at or below it, impact BEYOND the touch is exactly
    #: 0.0, because no second level is consumed. Measured 2026-10-02 on
    #: Kraken's public book: BTC USD 15,213, ETH USD 6,486.
    #:
    #: `impact_profile` is ascending `(notional_usd, bps_beyond_touch)` pairs.
    #: **Interpolated between measured points and REFUSED above the largest**,
    #: so the ladder is never extended by assumption.
    impact_threshold_usd: float = 0.0
    impact_profile: tuple = ()

    #: WHICH EARLIER ROWS THIS ONE CORRECTS — `R-COST-CORRECTIONS` (2026-10-09,
    #: delegated by Hussain under addendum 665: *"whichever is most optimal and
    #: best for the estate"*). A tuple of `(schedule_id, version)` on the same
    #: (instrument, venue, account_class).
    #:
    #: **A CORRECTION IS NOT A CHANGE, and before this field the registry could
    #: only say CHANGE.** A fee that changed in the world (Kraken BTC 40 -> 80 on
    #: 2026-07-31, verified on fills) is a new VALID-time range. A measurement
    #: found wrong (CHFZAR's Corwin-Schultz 20.37 inside its own estimator's
    #: noise floor, against 1.309 from the venue's own quotes) says nothing
    #: changed on 2026-09-29: the spread was never 20.37. Registered as a change,
    #: every as-of before that date resolved the refuted figure whatever was known.
    #:
    #: A row carrying `corrects` RESTATES the named rows over a PAST valid range
    #: with a LATER `recorded_at` — Snodgrass's transaction time against valid
    #: time; SQL:2011's system-versioned + application-time ("bitemporal")
    #: tables. A lookup whose `known_by` has reached the correction resolves it;
    #: one whose `known_by` has not still resolves the original, so "what did we
    #: believe on the day" stays answerable. Empty on every row that is not a
    #: correction, so every such row is byte-identical in behaviour.
    corrects: tuple = ()

    #: A LIVE ONE-TICK FLOOR UNDER THE SPREAD POINT — `F81` / `CL-281`
    #: (2026-10-16; research note `research/R-F81-us-equity-spread-point.md`,
    #: gate `scripts/mc_f81_us_equity_spread_point.py`).
    #:
    #: **THE DEFECT THIS CLOSES:** the first US-equity schedules wrote "one tick"
    #: as a FIXED bps figure at the derivation day's close (AMD 0.01 / 615.52 =
    #: 0.16). A tick is a dollar quantity and a spread in bps is tick / price, so
    #: every move in the share price moved the true floor while the registered
    #: figure stayed put — the undated-scalar shape the Cost section pins. And a
    #: floor is not a point: Rule 612 forbids a NARROWER quote, it says nothing
    #: about how wide the quote IS, and the account's own delayed quotes read AMD
    #: at ~7 bps against the 0.16 registered (R4 clause (c): a declared gap
    #: never bounds a value).
    #:
    #: The field is the venue's minimum pricing increment in USD for this
    #: instrument (17 CFR 242.612(b)(2): USD 0.01 at or above USD 1.00 today;
    #: USD 0.005 for a tick-constrained NMS stock from the first business day of
    #: November 2026, SEC release 2025-130, which is a DATED registration per
    #: instrument here and never a global constant). At lookup the spread POINT
    #: is `max(spread_bps, tick / share_price * 1e4)`; the BAND is untouched. It
    #: REQUIRES the share price (no silent zero, the per-share leg's own rule).
    #: Left at 0.0 it changes nothing: every schedule that does not set it is
    #: byte-identical in behaviour, which `tests/test_f81_us_equity_spread_point.py`
    #: pins over the whole default registry.
    spread_floor_tick_usd: float = 0.0

    #: THE CURRENCY THE INSTRUMENT IS BOUGHT IN, declared and never parsed off
    #: the ticker - `F93` / `CL-330` (2026-10-26). For an fx pair it is the
    #: QUOTE currency, which a buy of the base pays. Empty here means "read
    #: `LISTING_CURRENCY`"; empty there too means UNDECLARED, and the conversion
    #: leg is then not charged and says so as a stated gap (never a bare zero).
    #: `fx_conversion_bps` above is no longer a rate anyone sets: the leg is a
    #: property of the ACCOUNT and is computed at lookup by
    #: `account_conversion.leg`; a non-zero value there now raises.
    listing_currency: str = ""

    #: A JURISDICTION'S SELL-SIDE TAX, in bps of the sale's value — `F128` /
    #: `CL-504` (2026-11-04, R-CL504-1 (ii), ledger addendum 1044).
    #:
    #: **THE GAP THIS CLOSES:** `transaction_tax_bps` is charged on the BUY only
    #: (UK SDRT), and the only sell-only leg the registry had is the per-share
    #: form's `sell_regulatory_bps` (SEC Section 31). That is a VENUE-REGULATOR
    #: fee read by the per-share adapter, and `PER_SHARE_FIELDS` holds it. On a
    #: row priced on notional with a minimum (every non-US equity, the form
    #: `G37` measured) it resolves as `VenueFeeFormAmbiguous`, checked before
    #: building. So a tax a jurisdiction levies on the SELLER (Korea's
    #: securities transaction tax plus rural special tax, 0.20% of a KOSPI sale
    #: from 2026-01-01) could not be expressed at all. It is a tax, not a fee,
    #: so it sits beside the buy-side tax in `price()`, never in an adapter
    #: (`venue_fee_adapter_base`: "the BUY-side transaction tax is a
    #: jurisdiction's, not a venue's"; the sell-side one is the same kind).
    #: Left at 0.0 it changes nothing: every schedule that does not set it is
    #: byte-identical in behaviour.
    sell_transaction_tax_bps: float = 0.0

    #: WHICH SAMPLE STATISTIC `spread_bps` IS, declared by the schedule -
    #: `F85` / `CL-711` (2026-11-13, `research/R-F85-drift-statistic.md`).
    #:
    #: **THE GAP THIS CLOSES:** the registry holds spread points of different
    #: kinds (the US quote points are the sample's p90, `US_EQUITY_QUOTE_
    #: STATISTIC`; CHFZAR's 1.309 is a mean of window means; the Roll rows are
    #: one-sided bounds; the Kraken rows fold the spread into the taker fee),
    #: and no row said which. `venue_fee_measure.drift_vs_registry` therefore
    #: read the sampler's MEDIAN against all of them: a p90 point read a false
    #: DRIFT whenever a day's median fell below 0.75 of its p90, and MISSED a
    #: p90 that moved while the median did not.
    #:
    #: One of `SPREAD_STATISTICS`, the name of the sampler's own field
    #: (`<statistic>_spread_bps`); the reader compares like with like and calls
    #: a row that lacks it NOT_COMPARABLE. Empty means UNDECLARED and is never
    #: guessed: declaring "median" where a row's own basis does not say so
    #: would itself be a claim. An undeclared row keeps the reader's median
    #: comparison and its verdict says the statistic is UNDECLARED. Left empty
    #: it changes no figure and no lookup.
    spread_statistic: str = ""

    def __post_init__(self):
        """`F114` / `CL-399` (2026-11-12): refuse a declaration's SHAPE at the
        one place every schedule passes through — construction, which
        `dataclasses.replace` also runs. The annotation `tuple` checks nothing
        (PEP 557: *"none of the Data Class machinery examines the type
        specified in the annotation"*), and ISUS@3's gaps were one string, so
        every reader's `tuple()` made 1,025 characters of them. Read
        `research/R-CL399-stated-gaps-shape.md`."""
        why = schedule_shape_refusal(self)
        if why:
            raise CostRegistryMisuse(f"{self.instrument_id}@{self.version}: {why}")
        if self.spread_statistic and self.spread_statistic not in SPREAD_STATISTICS:
            raise CostRegistryMisuse(
                f"{self.instrument_id}@{self.version}: spread_statistic "
                f"{self.spread_statistic!r} is not one of {SPREAD_STATISTICS} "
                "(F85 / CL-711: the name of a statistic the quote sampler writes)")

    @property
    def needs_share_price(self) -> bool:
        return (self.commission_per_share_usd > 0 or self.venue_per_share_usd > 0
                or self.sell_regulatory_per_share_usd > 0
                or self.spread_floor_tick_usd > 0)

    def spread_point_bps(self, share_price_usd: Optional[float] = None) -> float:
        """The FULL spread point this schedule charges at `share_price_usd` —
        the registered figure, floored at one tick of this instrument at that
        price where a tick floor is registered (`F81`). `price()` charges half
        of it per side (`G22`); every other reader of the point calls this, so
        no consumer re-derives the floor. Without a floor it IS `spread_bps`,
        price or no price."""
        if self.spread_floor_tick_usd <= 0:
            return self.spread_bps
        if share_price_usd is None or share_price_usd <= 0:
            raise CostRegistryMisuse(
                f"{self.schedule_id}@{self.version} floors its spread at one tick "
                f"(USD {self.spread_floor_tick_usd}): a positive share price is "
                "required (no silent zero)")
        return max(self.spread_bps, self.spread_floor_tick_usd / share_price_usd * 1e4)

    def per_share_rate_bps(self, side: str, share_price_usd: Optional[float]) -> float:
        """The SIZE-INVARIANT part of the per-share leg at a given price —
        what the T2 dial reads as rate. The minimum, the maximum and the
        TAF cap are size terms and are not in it."""
        if not self.needs_share_price:
            return 0.0
        if share_price_usd is None or share_price_usd <= 0:
            raise CostRegistryMisuse(
                f"{self.schedule_id}@{self.version} prices per share: a positive "
                "share price is required (no silent zero)")
        rate = (self.commission_per_share_usd + self.venue_per_share_usd) / share_price_usd * 1e4
        if side == "SELL_TO_CLOSE":
            rate += self.sell_regulatory_bps
            rate += self.sell_regulatory_per_share_usd / share_price_usd * 1e4
        return rate

    def covers(self, as_of: date, known_by: date) -> bool:
        if as_of < self.effective_from:
            return False
        if self.effective_to is not None and as_of >= self.effective_to:
            return False
        return self.recorded_at <= known_by


    def impact_point_bps(self, size_usd: float) -> float:
        """Impact beyond the touch at `size_usd`. `G28 CP-IMPACT-FORM`.

        Three states, and the middle one is the whole repair:

          * a registered `impact_profile` prices the MEASURED shape;
          * a bare non-zero `impact_coefficient` with no profile **RAISES** —
            it is a bps figure at an unstated notional, and the retired form
            silently rescaled it by `sqrt(size/1000)`;
          * neither registered returns **0.0 exactly**, which is every
            schedule in `build_default_registry()` today, so nothing the
            estate prices changes.

        That last clause is load-bearing: the coefficient is 0.0 on all twelve
        schedules, so the refuted form was LATENT rather than wrong, and this
        repair must leave today's resolved costs byte-identical while making
        the latent error unreachable.
        """
        if self.impact_profile:
            return impact_beyond_touch_bps(
                size_usd, threshold_usd=self.impact_threshold_usd,
                profile=self.impact_profile)
        if self.impact_coefficient:
            raise ImpactFormRefused(
                f"{self.schedule_id}@{self.version}: impact_coefficient is "
                f"{self.impact_coefficient} with no impact_profile beside it. "
                f"The slot carries impact_beyond_touch_bps, a figure MEASURED "
                f"AT A NOTIONAL, and the retired sqrt form rescaled it by "
                f"sqrt(size/1000) — 1.0 at USD 1,000 and 22.36x at USD "
                f"500,000. Register a measured profile, or leave the "
                f"coefficient at 0.0 and state that as the ruled choice "
                f"(G28 CP-IMPACT-FORM).")
        return 0.0

    def price(self, side: str, size_usd: float,
              share_price_usd: Optional[float] = None) -> dict:
        """The estimate's components in bps. **COMMISSION IS THE ADAPTER'S.**

        `G05 CP-FEE-ADAPTERS` (2026-09-26, ledger addendum 431). The commission
        and sell-side regulatory arithmetic moved behind
        `execution/venue_fee_factory.adapter_for`, which resolves the fee FORM
        from this row's own fields. Everything else is unchanged and stays here:
        spread, slippage and impact are ESTIMATED rather than scheduled, and the
        BUY-side transaction tax is a jurisdiction's, not a venue's.

        ~~**Spread is untouched deliberately.** Ruling R2 charges a HALF
        spread per side and its build is `G22 CP-HALFSPREAD`, reverted behind
        the `CP-RESCORE` stage. Touching the spread leg here would ship that
        build without its re-scoring stage.~~

        **STRUCK 2026-10-03 — IT SAID THE OPPOSITE OF THE CODE 28 LINES
        BELOW IT.** `G21 CP-RESCORE` CLOSED on 2026-09-30 (ledger addendum
        455) and `G22 CP-HALFSPREAD` shipped on 2026-10-01 (addendum 466);
        the spread leg of the returned dict has read `self.spread_bps / 2.0`
        ever since, with its own Corwin & Schultz citation beside it. **The
        paragraph above was not updated when the leg it describes changed in
        this same method.** It is struck rather than deleted because `R4`
        step 2 routes a session with a spread question to *"the failing
        thing's OWN docstring"* FIRST, and until this date that step answered
        "the half spread is not shipped" — a wrong answer at the one step
        designed to stop a false defect claim. Found while measuring `X06
        CP-J13` (addendum 548), by reading the code against the docstring
        rather than either alone.

        BIT-IDENTICAL, AND PROVEN RATHER THAN ASSERTED. The legacy expression
        was `commission_bps + flat_bps + per_share_bps`; the two forms are
        DISJOINT, so on a notional row the third term is 0.0 and on a per-share
        row the first two are, and adding 0.0 is exact in IEEE-754.
        `scripts/mc_venue_fee_adapters.py` asserts equality against a frozen
        copy of the old arithmetic over 4,000 random worlds spanning nine orders
        of magnitude of size — the twelve registered rows sweep almost none of
        the input space, and three plants must go RED.

        **ONE BEHAVIOUR DIFFERENCE, AND IT IS THE POINT.** A row carrying a
        fee-bearing field its form does not read used to be priced silently
        without it; it now raises `FeeComponentDropped`. No registered schedule
        is in that state — verified field by field across all twelve on
        2026-09-26 — so nothing the estate prices today changes.
        """
        if size_usd <= 0:
            raise CostRegistryMisuse("size must be positive")
        quote = adapter_for(self).quote(
            self, side=side, size_usd=size_usd, share_price_usd=share_price_usd)
        # `G28 CP-IMPACT-FORM` (2026-10-02): the point follows the MEASURED
        # profile, never a power law. See `impact_beyond_touch_bps` for the
        # graded research and the reconciliation.
        impact = self.impact_point_bps(size_usd)
        custody = self.custody_annual_bps * (self.typical_hold_days / 365.0)
        # `CL-504` (2026-11-04): a jurisdiction's tax on the SELLER is charged
        # on the sell leg, as the buyer's is on the buy (both default 0.0).
        tax = (self.transaction_tax_bps if side == "BUY"
               else self.sell_transaction_tax_bps)
        tax += quote.sell_regulatory_bps
        return {
            "commission": Amount(quote.commission_bps),
            # `G22 CP-HALFSPREAD` (2026-10-01): HALF the spread per side.
            # Ruling R2 — one round trip crosses once each way and pays
            # ONE full spread. Corwin & Schultz (2012) Section 1, read at
            # source: buys sit above value by (S/2)%, sells below by
            # (S/2)%, so `spread_bps` is the FULL spread and one side
            # pays half of it. The band halves with it because it is the
            # uncertainty ON that same halved quantity.
            # `F81` (2026-10-16): the POINT is floored at one live tick where a
            # tick floor is registered (`spread_point_bps`); the band is not.
            "spread_cost": Amount(self.spread_point_bps(share_price_usd) / 2.0,
                                  self.spread_spread_bps / 2.0),
            "slippage": Amount(self.slippage_bps, self.slippage_spread_bps),
            "market_impact": Amount(
                impact,
                # `G15`: a registered band wins; without one the
                # historical half-of-point is preserved exactly.
                self.impact_spread_bps if self.impact_spread_bps
                else impact * 0.5),
            "transaction_tax": Amount(tax),
            "fx_conversion": Amount(self.fx_conversion_bps),
            "custody_platform": Amount(custody),
        }


# ------------------------------------------------------------------- registry

# ------------------------------------------------- `G25 CP-TIER-LADDER` ladders
# The venue charges a LADDER keyed to the account's trailing 30-day volume; the
# rows above each carry ONE rung of it. These are the rates this account may be
# charged, and committing them is the governance act that pre-authorises a move
# between them — see `execution/fee_ladder.py` for the rule and the full
# provenance, and the dated note under ledger addendum 441 for the finding.
#
# **PROVENANCE, grade A: the account's own private Kraken `TradeVolume` response**
# of 2026-09-26, rows in `data/health/venue_fee_measurements.jsonl`:
#   fee 0.8000% at tiervolume 0 · nextfee 0.6000% at nextvolume 2500 ·
#   minfee 0.0500% · maxfee 0.8000% (maker 0.4000 / 0.3000 / 0.0000 / 0.4000)
# Kraken's PUBLIC retail schedule is not a source here. Addendum 360 (2026-09-23)
# refuted the public rung it had guessed (26 bps) against this response. The
# public page read 2026-12-09 (audit V-110) and 2026-12-18 (F212 / CL-1110) lists
# Tier 1 0.40/0.80 and Tier 2 (USD 2.5K+) 0.30/0.60, which AGREE with these rungs,
# so it now corroborates them. It is still not the source, because it carries no
# effective date and is not this account's own response. INCOMPLETE above 2,500 by declaration: the
# response names no rung there, and `resolve_rung` returns an interval rather than
# inventing one.
KRAKEN_SPOT_LADDER_RECORDED = date(2026, 9, 26)

KRAKEN_SPOT_RETAIL_LADDER = fee_ladder.FeeLadder(
    venue="kraken",
    account_class="retail_spot",
    volume_currency="ZUSD",
    rungs=(
        fee_ladder.LadderRung(
            from_volume=0.0, taker_bps=80.0, maker_bps=40.0,
            basis="TradeVolume fee.fee 0.8000% at tiervolume 0, fees_maker.fee "
                  "0.4000%; measured 2026-09-26"),
        fee_ladder.LadderRung(
            from_volume=2500.0, taker_bps=60.0, maker_bps=30.0,
            basis="TradeVolume fee.nextfee 0.6000% at nextvolume 2500, "
                  "fees_maker.nextfee 0.3000%; measured 2026-09-26"),
    ),
    floor_taker_bps=5.0,        # fee.minfee 0.0500%
    ceiling_taker_bps=80.0,     # fee.maxfee 0.8000% — EQUAL to the current rung,
                                # which is what makes the error one-sided today
    complete=False,
    recorded_at=KRAKEN_SPOT_LADDER_RECORDED,
    basis="Kraken private TradeVolume response, 2026-09-26, this account's own "
          "fees block. The PUBLIC retail schedule is not a source: addendum 360 "
          "refuted a guessed public rung on 2026-09-23, and the public page read "
          "2026-12-09 and 2026-12-18 agrees with these rungs (Tier 1 0.40/0.80, "
          "Tier 2 USD 2.5K+ 0.30/0.60; F212 / CL-1110). INCOMPLETE above 2,500 by "
          "declaration.",
    # F269 / CL-1454 (2026-12-14): THE RULED ASSETS-ON-PLATFORM RUNG. Addendum 379
    # ruling 4 parks USD 20,000 of plain fiat on Kraken for tier 3 (taker 0.80% ->
    # 0.38%); addendum 1596 rules the currency USD; addendum 369 item 26 rules this
    # registration engineering. Grade A sources, read 2026-12-02 (R-CL778 section
    # 7, S1/S2): kraken.com/pro/fees, tier 3 "USD 10K or USD 20K AoP", 0.22% maker
    # / 0.38% taker; AoP is N/A at tiers 1-2. Addendum 360's "public schedule does
    # not apply" was measured against an OLDER public schedule; the page read
    # 2026-12-02 matches this account's own TradeVolume at tiers 1-2 exactly
    # (R-CL778 section 8), so it is a usable source for the rung the response
    # does not name. ONLY the ruled rung is registered: tier 4 and above are not
    # ruled, and a stated rate there still refuses (R-CL1454 section 4).
    aop_rungs=(
        fee_ladder.AopRung(
            from_aop_usd=20_000.0, taker_bps=38.0, maker_bps=22.0,
            basis="Kraken Pro tier 3 by Assets on Platform: USD 20K AoP, 0.22% "
                  "maker / 0.38% taker (https://www.kraken.com/pro/fees and "
                  "support article cross-platform-fee-tier-changes, read "
                  "2026-12-02); ruled addendum 379 ruling 4, currency USD by "
                  "addendum 1596; registered as engineering under addendum 369 "
                  "item 26 (F269 / CL-1454)",
            recorded_at=date(2026, 12, 14)),
    ),
)

#: Which (venue, account_class) has a committed ladder. Absent means the
#: registered scalar stands unladdered — stated, never inferred. IBKR's tiered
#: plans are per-share and per-order rather than a volume ladder of this shape, so
#: there is no ladder to commit and inventing one would be a fabrication.
LADDERS = {
    ("kraken", "retail_spot"): KRAKEN_SPOT_RETAIL_LADDER,
}


def ladder_for(venue: str, account_class: str):
    """The committed ladder for a venue and account class, or None.

    **None is a real answer, not a failure.** Those rows price on their registered
    scalar exactly as they did before `G25`.
    """
    return LADDERS.get((venue, account_class))


def laddered_pairs(*, root: Optional[str] = None):
    """Every measured pair whose venue has a committed ladder.

    Reads the measurement ledger for the pairs and `LADDERS` for the authority;
    neither list is restated here.
    """
    from . import account_fee_state as afs
    kwargs = {} if root is None else {"root": root}
    out = []
    for venue, instrument in afs.observed_pairs(**kwargs):
        for (lv, lac) in LADDERS:
            if lv == venue:
                out.append((venue, instrument, lac))
                break
    return out


PURIFICATION_UNRESOLVED = UnresolvedComponent(
    reason="purification cost not modelled — awaiting Sharia ruling (Fix 2 §7)"
)


#: THE CURRENCY EACH REGISTERED INSTRUMENT IS BOUGHT IN — `F93` / `CL-330`
#: (2026-10-26). Declared per instrument, never parsed off the ticker; a
#: schedule's own `listing_currency` overrides it. R1, per row:
#:   * ISUS — GBP: the account's own what-if, "10.03 GBP (0.1222 Shares)"
#:     (`data/health/ibkr_cost_previews.jsonl`, 2026-10-01);
#:   * the US names and SPY — USD: the same ledger, "999.38 USD (1.625 Shares)"
#:     for AMD.US; every .US listing trades in USD (the registry's own per-share
#:     schedules are in USD);
#:   * an fx pair — its QUOTE currency, the currency a buy of the base pays
#:     (IBKR IDEALPRO's BASE.QUOTE convention, as `CHFZAR` conid 208558349 is
#:     quoted): CHFSGD -> SGD, CHFZAR and MXNZAR -> ZAR, EURUSD -> USD;
#:   * spot gold XAUUSD — USD, its quote currency;
#:   * the two Kraken pairs — USD, their quote currency. ~~Kraken's ACCOUNT is
#:     unread (`account_conversion.ACCOUNTS`), so nothing is charged there yet.~~
#:     *(Struck 2026-10-26, F93 / CL-398, addendum 921: ruling 920 read the
#:     account as holding GBP, so a USD pair's buy is charged
#:     `KRAKEN_FX_PAIR_TAKER_BPS` below through `account_conversion.leg`.)*
#: Kraken's FX-pair taker rate, the price of the GBP/USD trade a USD-quoted
#: Kraken buy needs (F93 / CL-398, RULED in addendum 920). R1 - PRIMARY:
#: Kraken's fee schedule (kraken.com/features/fee-schedule, read 2026-10-26),
#: "Stablecoin, Pegged Token & FX Pairs", $0+ tier: "Maker 0.20%, Taker
#: 0.20%"; "trading stablecoin and FX pairs on our order books does not
#: contribute to the fee schedule 30-day volume", so the account pays the
#: starting tier. Taker: the conversion is taken at once. A FLOOR: the
#: GBP/USD book's spread is unpublished. Read by `account_conversion`, here
#: because the registry is the one place a cost rate is declared.
KRAKEN_FX_PAIR_TAKER_BPS = 20.0

LISTING_CURRENCY = {
    "ISUS": "GBP",
    "AMD.US": "USD", "CHRW.US": "USD", "AIQUY.US": "USD", "ATEYY.US": "USD",
    "SPY.US": "USD",
    "CHFSGD.FOREX": "SGD", "CHFZAR.FOREX": "ZAR", "MXNZAR.FOREX": "ZAR",
    "EURUSD.FOREX": "USD", "XAUUSD.FOREX": "USD",
    "BTC-USD": "USD", "XRP-USD": "USD",
    # `CL-504` (2026-11-04): the five R-CL504-1 registrations, each its
    # listing's own currency (MCK and the Pearson ADR trade in USD on NYSE).
    "MCK.US": "USD", "PSO.US": "USD", "ABBN.SW": "CHF", "DPLM.LSE": "GBP",
    "009150.KO": "KRW",
    # `CL-694` (2026-11-16): the 22 US-listed R-CL694-1 rows (the ten non-US
    # rows declare their currency on the schedule itself).
    **{f"{s}.US": "USD" for s in (
        "AAPL ADI AVGO AZO CAH CAT COR COST CTAS DE EXPD FAST GWW LIN LRCX "
        "MSFT ORLY RSG SCCO TJX TT WM").split()},
}

#: THE UNIT A VENUE PRICES EACH LISTING IN, against the money it charges
#: commission in — `CL-277` / `CL-713` (F79, 2026-11-13). Units of PRICE per
#: unit of the listing currency, per (venue, symbol as the order carries it).
#: A fee in money divided by a notional in price units is wrong by exactly
#: this factor (an LSE fill: 100x too cheap). Declared per listing, never
#: parsed off the ticker; an absent listing has NO factor, and its reader
#: withholds the fee with the reason. R1 — DERIVED FROM DATA, each from the
#: account's own IBKR what-ifs in `data/health/ibkr_cost_previews.jsonl`
#: (price x quantity / the venue's priced amount): ISUS 99.71..99.85 over
#: five rows and SGLN 99.81 over one (pence: 100), AMD.US 1.001 over four
#: (dollars: 1); STRATEGY_HISTORY §32's ISUS fill at 7681.00 on a GBP 76.81
#: trade agrees. `research/R-CL277-ibkr-fill-commission.md` §3.
PRICE_UNITS_PER_LISTING_UNIT = {
    ("ibkr", "ISUS"): 100.0, ("ibkr", "SGLN"): 100.0, ("ibkr", "SGLN.LSE"): 100.0,
    ("ibkr", "AMD.US"): 1.0,
}


def listing_currency_of(s) -> str:
    """The schedule's declared listing currency, else the instrument's row in
    `LISTING_CURRENCY`, else "" (UNDECLARED: the leg is not charged and says so)."""
    return s.listing_currency or LISTING_CURRENCY.get(s.instrument_id, "")


def _key(s) -> tuple:
    return (s.instrument_id, s.venue, s.account_class, s.schedule_id, s.version)


def _corrected_keys(s) -> set:
    """The full keys of the rows `s` declares it corrects (same instrument,
    venue and account class by construction — `correction_defects` checks it)."""
    return {(s.instrument_id, s.venue, s.account_class, sid, ver)
            for sid, ver in s.corrects}


def _ranges_overlap(a_from: date, a_to: Optional[date],
                    b_from: date, b_to: Optional[date]) -> bool:
    """Do two half-open `[from, to)` ranges share a date? `None` is open-ended.

    Half-open is what `CostSchedule.covers()` implements, so `a_to == b_from`
    is ADJACENT and not an overlap — which is the relationship BTC-USD v1 and
    v2 actually have, and ISUS v1 and v2 after it.
    """
    if a_to is not None and a_to <= b_from:
        return False
    if b_to is not None and b_to <= a_from:
        return False
    return True


class CostRegistry:
    def __init__(self):
        self._schedules: list = []
        #: `R-COST-CORRECTIONS`: rows that RESTATE a past range (`corrects` set).
        #: Kept apart from `schedules` because they are not fee versions — each is
        #: a later version's terms re-dated — and every reader of `schedules`
        #: counts, classifies or samples VERSIONS. `resolve`, `upcoming`,
        #: `overlaps` and `correction_defects` read both lists.
        self._corrections: list = []
        self._lookups: list = []          # provenance trail, used by T2

    def register(self, s: CostSchedule) -> None:
        """Add a schedule. **Deliberately a bare append — see `overlaps()`.**

        `G06`'s first draft put the overlap refusal HERE, and
        `test_t5_overlapping_schedules_are_a_defect_not_a_tie_to_break` went
        red: that test registers one schedule twice to prove `resolve()`
        refuses the overlap, and an earlier raise makes its setup unreachable.
        **The check was right and the placement was wrong.** R3 forbids changing
        a check to accommodate a build, and the risk config actually introduces
        arises when a FILE is loaded, not on every append — so the refusal lives
        in `assert_no_overlaps()`, which the config path calls explicitly.
        """
        (self._corrections if s.corrects else self._schedules).append(s)

    def _rows(self) -> list:
        return self._schedules + self._corrections

    @property
    def corrections(self) -> list:
        """The rows restating a past range (`R-COST-CORRECTIONS`)."""
        return list(self._corrections)

    def row_for(self, est: "RegistryCostEstimate") -> Optional[CostSchedule]:
        """The registered row an estimate was resolved from — a version OR a
        correction. A reader matching `est` against `schedules` alone would miss
        a correction row and read its declarations as absent."""
        return next((s for s in self._rows()
                     if s.schedule_id == est.schedule_id
                     and s.version == est.schedule_version
                     and s.instrument_id == est.instrument_id
                     and s.venue == est.venue
                     and s.account_class == est.account_class), None)

    def overlaps(self) -> list:
        """Every pair of schedules sharing a date for one instrument/venue/class.

        The EFFECTIVE range only, half-open `[from, to)` as `covers()`
        implements it, so BTC-USD v1 ending exactly where v2 begins is ADJACENT
        and not an overlap. `recorded_at` is not part of the test — see
        `cost_schedule_config` on why a retroactive correction cannot be
        expressed in this registry at all.
        """
        out = []
        rows = self._rows()
        for i, a in enumerate(rows):
            for b in rows[i + 1:]:
                if (a.instrument_id != b.instrument_id or a.venue != b.venue
                        or a.account_class != b.account_class):
                    continue
                # `R-COST-CORRECTIONS`: a DECLARED correction overlaps the row it
                # corrects by construction — that is what restating a past range
                # is. Only the declaration exempts it; whether the declaration is
                # well-formed is `correction_defects()`'s, which
                # `assert_no_overlaps()` and `resolve()` both enforce.
                if _key(b) in _corrected_keys(a) or _key(a) in _corrected_keys(b):
                    continue
                if _ranges_overlap(a.effective_from, a.effective_to,
                                   b.effective_from, b.effective_to):
                    out.append((a, b))
        return out

    def correction_defects(self, rows: Optional[list] = None) -> list:
        """Every declared correction that is not a well-formed one, as text.

        `R-COST-CORRECTIONS`. A correction must name a row that EXISTS on its own
        (instrument, venue, account_class); must be RECORDED AFTER it; must lie
        WITHIN the corrected row's valid range; and must restate a CLOSED past —
        `effective_to` set and `recorded_at >= effective_to`. The last clause is
        what keeps every point-in-time lookup (`known_by == as_of`, which is every
        caller that passes no `known_by`) byte-identical: such a lookup can never
        reach a row recorded after the range it covers. The current period gets a
        new version the ordinary way.
        """
        rows = self._corrections if rows is None else rows
        out = []
        for s in rows:
            for sid, ver in s.corrects:
                target = next((t for t in self._rows()
                               if (t.schedule_id, t.version) == (sid, ver)
                               and t.instrument_id == s.instrument_id
                               and t.venue == s.venue
                               and t.account_class == s.account_class), None)
                me = f"{s.schedule_id}@{s.version}"
                if target is None:
                    out.append(f"{me} corrects {sid}@{ver}, which is not registered "
                               f"for {s.instrument_id}/{s.venue}/{s.account_class}")
                    continue
                if not s.recorded_at > target.recorded_at:
                    out.append(f"{me} is recorded {s.recorded_at}, not after "
                               f"{sid}@{ver}'s {target.recorded_at}")
                if (s.effective_to is None or target.effective_to is None
                        or s.effective_from < target.effective_from
                        or s.effective_to > target.effective_to):
                    out.append(f"{me} [{s.effective_from} -> {s.effective_to}) does "
                               f"not lie within the closed range of {sid}@{ver} "
                               f"[{target.effective_from} -> {target.effective_to})")
                elif s.recorded_at < s.effective_to:
                    out.append(f"{me} is recorded {s.recorded_at}, inside the range "
                               f"it restates (to {s.effective_to}): a correction "
                               "restates a CLOSED past; the current period takes a "
                               "new version")
        return out

    def assert_no_overlaps(self) -> None:
        """Refuse a registry two schedules can both answer for.

        **WHY AT LOAD TIME AND NOT ONLY AT LOOKUP.** `resolve()` already refuses
        an overlap — *"Overlapping schedules are a registry defect, not a tie to
        break"* — but only for the one (instrument, date) actually queried, so a
        defect can sit until the first trade that happens to hit it. While every
        schedule was a hand-written builder in this file that was twelve
        functions a reader could check. **Once a schedule can arrive as a config
        row, a row colliding with a measured one is R-002 exactly** — two
        sources for one number — and it must fail when the file is loaded.
        """
        defects = self.correction_defects()
        if defects:
            raise CostRegistryMisuse(
                f"{len(defects)} malformed correction(s): {'; '.join(defects)}")
        bad = self.overlaps()
        if bad:
            detail = "; ".join(
                f"{a.schedule_id}@{a.version} [{a.effective_from} -> "
                f"{a.effective_to}) vs {b.schedule_id}@{b.version} "
                f"[{b.effective_from} -> {b.effective_to}) for "
                f"{a.instrument_id}/{a.venue}/{a.account_class}"
                for a, b in bad)
            raise CostRegistryMisuse(
                f"{len(bad)} overlapping schedule pair(s): {detail}. A lookup "
                "inside the overlap would raise. If a fee CHANGED, close the old "
                "range on the date the new one opens. If a past figure was "
                "MIS-MEASURED, the row restating it must declare `corrects` "
                "(R-COST-CORRECTIONS, 2026-10-09; before that date this message "
                "said a retroactive correction could not be expressed).")

    @property
    def schedules(self) -> list:
        return list(self._schedules)

    def resolve(self, *, instrument_id: str, venue_id: str, account_class: str,
                side: str, size_usd: float, as_of_timestamp: date,
                purification_required: bool = False,
                known_by: Optional[date] = None,
                share_price_usd: Optional[float] = None,
                held_listing_usd: Optional[float] = None) -> RegistryCostEstimate:
        """`held_listing_usd` (F93): a balance already held in the listing
        currency, in USD. None means UNKNOWN and a buy is charged its whole
        conversion - the upper bound, and what every caller without a live
        balance (creation, T2, a backtest) must read."""
        if side not in ("BUY", "SELL_TO_CLOSE"):
            raise CostRegistryMisuse(
                f"side must be BUY or SELL_TO_CLOSE, got {side!r}. "
                "Long-only spot: there is no short side.")
        if not isinstance(as_of_timestamp, date):
            raise CostRegistryMisuse(
                "as_of_timestamp date is required on every lookup")
        as_of = as_of_timestamp
        known_by = known_by or as_of

        mine = [s for s in self._rows()
                if s.instrument_id == instrument_id
                and s.venue == venue_id
                and s.account_class == account_class]
        # `R-COST-CORRECTIONS`: a malformed correction is a registry defect, raised
        # rather than resolved around — the same footing as an overlap.
        defects = self.correction_defects([s for s in mine if s.corrects])
        if defects:
            raise CostRegistryMisuse(
                f"malformed correction for {instrument_id}/{venue_id}: "
                f"{'; '.join(defects)}")
        # A row is SET ASIDE only by a correction already KNOWN by `known_by`.
        # Before it was recorded the original is what was believed, and it still
        # answers; there is no nearest match and no tie-break either way.
        gone = set()
        for s in mine:
            if s.corrects and s.recorded_at <= known_by:
                gone.update(s.corrects)
        matches = [s for s in mine
                   if (s.schedule_id, s.version) not in gone
                   and s.covers(as_of, known_by)]

        if not matches:
            # Rule 1. This is the whole point.
            raise CostScheduleAbsent(
                f"No cost schedule for {instrument_id}/{venue_id}/{account_class} "
                f"as of {as_of} known by {known_by}. "
                "No default is applied and no nearest match is substituted.")
        if len(matches) > 1:
            raise CostRegistryMisuse(
                f"{len(matches)} schedules overlap for {instrument_id}/{venue_id} "
                f"at {as_of}: {[m.schedule_id + '@' + m.version for m in matches]}. "
                "Overlapping schedules are a registry defect, not a tie to break.")

        sch = matches[0]
        parts = sch.price(side, size_usd, share_price_usd=share_price_usd)

        # `G25 CP-TIER-LADDER`: resolve WHICH rung of the ladder applied, as known
        # by this lookup's own date, and rebase the commission leg on it.
        #
        # **HERE AND NOT IN THE SURFACE.** The first build put this in
        # `cost_surface`, and `mc_cost_surface`'s I5 — *"`point_bps` is EXACTLY the
        # registry's `total_bps`; the surface invents no number"* — caught it. The
        # check was right: a surface that rebases a point is a second cost source,
        # which is R-002. The registry is the single source and already carries
        # both dates, so this is where a dated resolution belongs.
        #
        # Only the taker-rate part of the leg moves. Any flat or per-share
        # component the adapter added is preserved, because a volume ladder says
        # nothing about a per-order minimum.
        #
        # **The exposure goes into the commission's own WIDTH**, so the surface's
        # quadrature picks it up and `worst_case_bps` widens without anything
        # special-casing a tier. It is 0.0 today — the resolved rung is the
        # venue's `maxfee`, so the registry cannot under-charge — which is why
        # this lands numerically silent.
        tier = None
        ladder = ladder_for(sch.venue, sch.account_class)
        if ladder is not None:
            tier = fee_ladder.resolve_rung(
                ladder, venue=sch.venue, instrument=sch.instrument_id,
                known_by=known_by, declared_taker_bps=sch.commission_bps)
            # `R-COST-CORRECTIONS`, found by break-testing it: **a rung MEASURED on
            # one day is evidence about the schedule in force THAT day, not about
            # an earlier one.** `resolve_rung` keys on `known_by` alone, so a June
            # lookup known by October took October's measured 80 bps rung and
            # re-priced BTC v1 — a GENUINE change (40 -> 80, 2026-07-31) applied
            # backwards, the defect Kraken's two versions exist to prevent. No
            # caller reached it while every lookup had `known_by == as_of`; the
            # correction design is what makes a late `known_by` a normal call.
            m = tier.measured_on
            if m is not None and not (sch.effective_from <= m and (
                    sch.effective_to is None or m < sch.effective_to)):
                tier = fee_ladder.RungResolution(
                    taker_bps=sch.commission_bps, point_bps=sch.commission_bps,
                    low_bps=sch.commission_bps, high_bps=sch.commission_bps,
                    basis=fee_ladder.BASIS_DECLARED, measured_on=None,
                    staleness_days=None, volume_30d=None,
                    ladder_span_bps=ladder.span_bps,
                    note=(f"the rung was measured on {m}, outside "
                          f"{sch.schedule_id}@{sch.version}'s own range "
                          f"[{sch.effective_from} -> {sch.effective_to}); a "
                          "measurement of a later schedule is not applied to "
                          f"this one, so the registered {sch.commission_bps} bps "
                          "stands"))
            if tier.point_bps == sch.commission_bps:
                # **BIT-IDENTICAL BY CONSTRUCTION where the rung did not move.**
                # `a - b + b` is not guaranteed to return `a` in IEEE-754, and a
                # commission carrying a flat or per-share component is not a round
                # number. `G05` proved its own lift bit-identical over 4,000
                # worlds; this keeps that property instead of re-earning it.
                leg = parts["commission"].bps
            else:
                leg = parts["commission"].bps - sch.commission_bps + tier.point_bps
            parts["commission"] = Amount(leg, tier.exposure_bps)

        # `F93` / `CL-330` (2026-10-26): THE CONVERSION IS THE ACCOUNT'S, computed
        # here at the order's size by the one function that owns it - never a
        # rate on the schedule (a flat bps is right at one size only, and the
        # USD 2.00 minimum is most of it at GBP 1,000). A schedule still setting
        # the old field would be a second owner of one cost: refused (R-002).
        if sch.fx_conversion_bps:
            raise CostRegistryMisuse(
                f"{sch.schedule_id}@{sch.version} sets fx_conversion_bps="
                f"{sch.fx_conversion_bps}; the conversion is computed from the "
                "account (account_conversion.leg), and a schedule rate beside it "
                "would charge it twice (F93)")
        from adaptive_apex.execution import account_conversion
        conv = account_conversion.leg(
            venue=sch.venue, account_class=sch.account_class,
            listing_currency=listing_currency_of(sch), asset_class=sch.asset_class,
            side=side, size_usd=size_usd, known_by=known_by,
            held_listing_usd=held_listing_usd)
        parts["fx_conversion"] = Amount(conv.bps, conv.band_bps)
        gaps = tuple(sch.stated_gaps) + ((conv.gap,) if conv.gap else ())

        est = RegistryCostEstimate(
            **parts, tier=tier, conversion=conv,
            purification=PURIFICATION_UNRESOLVED if purification_required else None,
            schedule_id=sch.schedule_id, schedule_version=sch.version,
            venue=sch.venue, instrument_id=sch.instrument_id,
            account_class=sch.account_class, liquidity_role=sch.liquidity_role,
            effective_from=sch.effective_from, recorded_at=sch.recorded_at,
            as_of=as_of, resolved_at=known_by, side=side, size_usd=size_usd,
            stated_gaps=gaps, corrects=tuple(sch.corrects),
        )
        self._lookups.append({
            "schedule": f"{sch.schedule_id}@{sch.version}", "as_of": as_of,
            "known_by": known_by, "total_bps": est.total_bps,
            **({"corrects": [f"{i}@{v}" for i, v in sch.corrects]}
               if sch.corrects else {}),
        })
        return est

    def upcoming(self, *, instrument_id: str, venue_id: str,
                 account_class: str, as_of: date,
                 known_by: Optional[date] = None) -> list:
        """Schedules already KNOWN that take effect LATER. Family E1-1.

        A fee change *with notice* is exactly this in bitemporal terms: the
        venue has announced it (`recorded_at <= known_by`, so Apex knows) and
        it has not started (`effective_from > as_of`). The registry could
        always express it; nothing ever asked.

        **This is a lookahead, not a resolution.** It deliberately does not go
        through `resolve`, and no lookup is recorded on the trail: nothing here
        prices a decision, and a forward scan appearing in the trail beside
        real lookups would make an audit read as though a decision had been
        priced against a schedule that was not yet in force.

        Returned in effective order, so the first entry is the next change.

        Note what the shipped registry says when asked: **Kraken's v2 schedule
        was recorded on 2026-07-31, the day it took effect.** So Apex had no
        notice of its own fee doubling and this returns nothing for it — which
        is E1-1's hazard as a fact about the register rather than a scenario.
        """
        known_by = known_by or as_of
        mine = [s for s in self._rows()
                if s.instrument_id == instrument_id
                and s.venue == venue_id
                and s.account_class == account_class]
        # `R-COST-CORRECTIONS`: a row a known correction set aside is not "ahead"
        # either, and the correction itself restates a past, so neither is listed
        # as an announced change.
        gone = {k for s in mine if s.corrects and s.recorded_at <= known_by
                for k in s.corrects}
        ahead = [s for s in mine
                 if not s.corrects
                 and (s.schedule_id, s.version) not in gone
                 and s.effective_from > as_of
                 and s.recorded_at <= known_by]
        return sorted(ahead, key=lambda s: (s.effective_from, s.version))

    @property
    def lookup_trail(self) -> list:
        return list(self._lookups)


# ------------------------------------------------------------ date coercion

def as_of_date(ts) -> date:
    """Coerce a market event's `ts` into the `as_of_timestamp` a lookup needs.

    Accepts what Apex's event sources actually emit: an epoch float/int (live
    Kraken connector, CSV replay) or an ISO-8601 string (recorded fixtures and
    JSONL market-event files). Reads no clock — a missing `ts` raises rather
    than defaulting to today, which would silently make every historical
    lookup resolve against the newest schedule (Fix 2 §5.2, and the same
    wall-clock-fallback shape Milestone 3 closed elsewhere).
    """
    if ts is None:
        raise CostRegistryMisuse(
            "market event has no 'ts'; cost cannot be resolved point-in-time")
    if isinstance(ts, datetime):
        return ts.date()
    if isinstance(ts, date):
        return ts
    if isinstance(ts, (int, float)):
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).date()
    if isinstance(ts, str):
        text = ts.strip()
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
        except ValueError:
            pass
        try:
            return datetime.fromtimestamp(float(text), tz=timezone.utc).date()
        except ValueError as exc:
            raise CostRegistryMisuse(
                f"cannot interpret ts {ts!r} as a timestamp") from exc
    raise CostRegistryMisuse(f"cannot interpret ts {ts!r} as a timestamp")


# ----------------------------------------------------------------- schedules

# The one measured schedule Apex has. Everything else raises, by design —
# Fix 2 §4.1: absence of a schedule is a stated gap, not something to fill
# with a house default.
#
# 40 bps/side taker was measured 2026-05-31 against real Kraken spot fills
# (two 0.0001 BTC market orders, lowest volume tier) — the same measurement
# `execution/fees.py` and `config/system.yaml`'s `round_trip_cost_bps: 80.0`
# record. 40 x 2 legs = the canonical 80 bps round trip.
#
# PROVENANCE, confirmed 2026-07-31 (Hussain, directly — not inferred): this
# measurement was executed manually via a direct PowerShell action, entirely
# outside `RuntimePipeline`/`ShariaComplianceGate`/`EligibilityRegistry`. The
# figure itself is likely reliable (real fills, real capital) — the gap is
# that it was never derived through AMOS's own compliance pipeline, so it is
# not a governance-clean baseline. Open item #37 (vault, open-items.md) tracks
# a repeat measurement through the pipeline proper, using BTC-USD's existing
# CONDITIONAL eligibility record rather than bypassing it. Do not treat this
# schedule's existence as evidence that a CONDITIONAL-eligibility real trade
# has ever actually been exercised through the pipeline — it hasn't yet.
KRAKEN_BTC_USD_MEASURED_2026_05_31 = date(2026, 5, 31)

# SUPERSEDED 2026-08-05, NOT OVERWRITTEN. Kraken's taker fee for this
# account/pair genuinely DOUBLED between the two measurements — verified
# against the venue's own `TradesHistory`/`TradeVolume` endpoints, read-only
# (STRATEGY_HISTORY.md §29):
#
#   2026-06-01  buy+sell XXBTZUSD, both ordertype=market  -> 40.01 / 40.00 bps
#   2026-07-31  buy+sell XXBTZUSD, both ordertype=market  -> 80.00 / 80.00 bps
#   live schedule today: taker 0.8000, maker 0.4000, bottom tier
#
# Both measurements were CORRECT ON THEIR OWN DATE. Neither is an error, so
# neither is discarded: the 40bps schedule keeps its date range and a second
# schedule takes over from 2026-07-31. That is what this registry's
# bitemporality is for — rule 2, "every lookup carries a date... returns the
# fee that applied then". Overwriting 40 -> 80 in place would silently
# re-price every already-recorded June decision at a cost it did not pay,
# which is the same class of defect (a cost figure that does not match what
# actually happened) that R-002 exists to prevent.
#
# The tier hypothesis open item #37 proposed is ruled out on evidence: the
# account sits at the BOTTOM tier now (tiervolume 0.0, maxfee 0.8000 — 0.80%
# IS the worst available rate) and one tier up needs $2,500 of 30-day volume
# against a lifetime history under $100 notional. Tiers only improve with
# volume; they cannot explain a fee that doubled.
KRAKEN_BTC_USD_FEE_CHANGED_2026_07_31 = date(2026, 7, 31)

_KRAKEN_STATED_GAPS = (
    "spread_cost, slippage and market_impact are not separately measured for "
    "Kraken BTC-USD; the schedule prices exchange commission only. The "
    "measurement note in config/system.yaml estimates all-in market-order cost "
    "at ~85-95bps, so the resolved figure is a floor, not a central estimate.",
    "This schedule's measurement was executed manually, outside "
    "RuntimePipeline/ShariaComplianceGate/EligibilityRegistry entirely "
    "(confirmed 2026-07-31) — not a governance-clean baseline. Pending a "
    "properly-executed repeat measurement through the pipeline (open item "
    "#37, vault open-items.md).",
    "PROVENANCE DEFECT, recorded not silently corrected: this schedule is "
    "named and dated 2026-05-31, but no BTC-USD trade occurred on that date "
    "— the only 2026-05-31 fill was a USDT/USD limit sell. The actual "
    "measurement fills are both dated 2026-06-01 (verified against Kraken's "
    "TradesHistory, 2026-08-05). Immaterial to the figure; the date range is "
    "left as originally registered so no already-recorded lookup silently "
    "changes answer.",
)

_KRAKEN_STATED_GAPS_V2 = (
    "spread_cost, slippage and market_impact are not separately measured for "
    "Kraken BTC-USD; the schedule prices exchange commission only. The "
    "resolved figure is a floor, not an all-in central estimate.",
    "Measured 2026-07-31 through the real compliance pipeline "
    "(EligibilityRegistry -> ShariaComplianceGate -> submit_order), unlike "
    "the superseded v1 schedule which was executed manually outside it — so "
    "this figure IS governance-clean provenance, which the 40bps one was not "
    "(open item #37, STRATEGY_HISTORY.md §20/§22/§29).",
    "n=1 at minimum trade size ($13.48 notional). Confirmed against Kraken's "
    "own published rate for this account (TradeVolume: taker 0.8000 at the "
    "bottom tier), so it is not a small-size artifact — but a larger "
    "measurement has still never been taken.",
    "COST BAND GRADED 2026-10-01 (`X20 CP-BAND-GRADE`, ledger addendum "
    "463), and its two halves are graded SEPARATELY because the evidence "
    "differs in kind. SPREAD HALF RATIFIED: spread_spread_bps 0.0782 is "
    "the sample standard deviation of 51,044 two-sided BTC-USD quotes "
    "(GUM Type A), and it moves an 80 bps schedule by under 0.1 bps. "
    "IMPACT HALF: the two defects this gap recorded are REPAIRED as of "
    "2026-10-02, and the discharge condition it set for itself is MET. It "
    "read, and this is retained as the record: 'impact_spread_bps 0.8952 "
    "rests on 12 walk-the-book observations from just 2 runs, both on "
    "2026-09-22, which at the SAME order size disagree by 1.59x to 6.16x "
    "-- two reads cannot bound a quantity that moves that much in a day ... "
    "DISCHARGES ON: walk-the-book runs on at least two further SEPARATE "
    "days, and the threshold structure recorded against "
    "top_of_book_notional rather than fitted to a power law the data "
    "refutes.' BOTH HALVES ARE NOW MET. (1) Two further separate days were "
    "taken: 2026-10-01 (3 samples) and 2026-10-02 (12 samples each on "
    "BTC-USD, ETH-USD and XRP-USD). (2) G28 CP-IMPACT-FORM removed the "
    "power law from price(): the point now reads a MEASURED profile that is "
    "0.0 exactly while the order fits at the touch, refuses sizes above the "
    "measured ladder, and refuses a bare coefficient outright -- the slot is "
    "fed a bps figure measured AT A NOTIONAL and the old form rescaled it "
    "by sqrt(size/1000), 1.0x at USD 1,000 and 22.36x at USD 500,000. "
    "G27 CP-IMPACT-GUM then corrected what the band means and what it rests "
    "on. The 'neither GUM-s nor a worst case' claim is WITHDRAWN: GUM "
    "4.3.7 gives a PAIR and its u = a/sqrt(3) goes with an estimate at the "
    "MIDPOINT, whereas this point sits at the FLOOR, where the correct "
    "second moment is the RMS deviation about that point, m/sqrt(3) = "
    "0.8952 -- coherent, and reproduced by simulation. The real defect was "
    "the MISSING COVERAGE FACTOR: GUM 6.2.1 requires U = k*u_c for a "
    "coverage interval and worst_case_bps applied k = 1, covering 57.7% of "
    "the range while being named a worst case. cost_surface now carries "
    "GUM_K_RECTANGULAR = sqrt(3) and coverage_bound_bps(), which recovers "
    "the measured maximum exactly. STILL STATED, because the figure "
    "changed: the band is re-derived per instrument from each instrument-s "
    "OWN sampled measurement rather than from a single walk -- "
    f"2.2551 for BTC-USD from its worst of three measured days (3.9059 "
    "bps; the daily maxima are 3.9059, 0.2640 and 0.5203, a 15x spread, so "
    f"the bound takes the worst and not the newest) and 5.2335 for "
    "XRP-USD from ONE day (9.0647 bps, 12 samples). XRP had been wearing "
    "BTC-USD-s band since addendum 425, ~10x too narrow for an instrument "
    "measuring 8.1056 bps median at USD 500,000 against BTC-USD-s 0.5203 "
    "the same day. Both figures are PROVISIONAL (IMPACT BAND) pending confirmation, on "
    "the footing addenda 267 and 324 were registered on -- an IMPACT BAND "
    "PROVISIONAL marking, which is a different component from the FEE whose "
    "own marking X19 discharged on 2026-10-01 -- and XRP-USD-s "
    "single day is a weaker grade than BTC-USD-s three. REMAINS OPEN: no "
    "impact PROFILE is fitted to any schedule, so the point is still 0.0 "
    "at every size -- a profile is a cost act with its own dated "
    "provenance.",
)


def kraken_btc_usd_spot_taker() -> CostSchedule:
    """Kraken BTC-USD taker cost as it applied 2026-05-31 .. 2026-07-31.

    Superseded from 2026-07-31 by `kraken_btc_usd_spot_taker_v2()`. Retained,
    not deleted: a decision recorded in June must still resolve to the fee
    June actually charged.
    """
    return CostSchedule(
        schedule_id="KRAKEN_BTC_USD_SPOT_TAKER",
        version="1",
        venue="kraken",
        account_class="retail_spot",
        instrument_id="BTC-USD",
        liquidity_role="taker",
        effective_from=KRAKEN_BTC_USD_MEASURED_2026_05_31,
        # Closed 2026-08-05: the fee changed on this date, so this schedule
        # stops applying here rather than running open-ended.
        effective_to=KRAKEN_BTC_USD_FEE_CHANGED_2026_07_31,
        recorded_at=KRAKEN_BTC_USD_MEASURED_2026_05_31,
        commission_bps=40.0,
        commission_flat_usd=0.0,
        # Not zero because they were measured at zero — zero because they were
        # not measured. Declared in stated_gaps rather than guessed at.
        spread_bps=0.0,
        spread_spread_bps=0.0,
        slippage_bps=0.0,
        slippage_spread_bps=0.0,
        impact_coefficient=0.0,
        transaction_tax_bps=0.0,
        fx_conversion_bps=0.0,
        custody_annual_bps=0.0,
        typical_hold_days=0.0,
        stated_gaps=_KRAKEN_STATED_GAPS,
        #: Its own gaps: "spread_cost, slippage and market_impact are
        #: not separately measured ... prices exchange commission only".
        unmeasured_uncertainty=("spread_cost", "slippage", "market_impact"),
        asset_class="crypto",
    )


def kraken_btc_usd_spot_taker_v2() -> CostSchedule:
    """Kraken BTC-USD taker cost from 2026-07-31 onward — 80 bps/side.

    Measured against real fills routed through the real compliance pipeline
    (both legs `ordertype=market`, both charged exactly 80.00 bps), and
    independently confirmed against Kraken's own published rate for this
    account (`TradeVolume`: taker 0.8000, bottom tier). 80 x 2 legs = 160 bps
    round trip, which is what `config/system.yaml`'s `round_trip_cost_bps`
    now records.
    """
    return CostSchedule(
        schedule_id="KRAKEN_BTC_USD_SPOT_TAKER",
        version="2",
        venue="kraken",
        account_class="retail_spot",
        instrument_id="BTC-USD",
        liquidity_role="taker",
        effective_from=KRAKEN_BTC_USD_FEE_CHANGED_2026_07_31,
        effective_to=None,
        recorded_at=KRAKEN_BTC_USD_FEE_CHANGED_2026_07_31,
        commission_bps=80.0,
        commission_flat_usd=0.0,
        spread_bps=0.0,
        spread_spread_bps=0.0782,
        #: `G27 CP-IMPACT-GUM` (2026-10-02, PROVISIONAL pending confirmation).
        #: ~~0.8952~~ **2.2551**, re-derived from BTC-USD's OWN worst measured
        #: day rather than from a single day's figure.
        #:
        #: **The row's diagnosis is withdrawn, and the arithmetic is why.** It
        #: held that 0.8952 was "2x GUM's", a misreading of JCGM 100:2008
        #: SS4.3.7 whose `a` is the half-width. But SS4.3.7's `(midpoint,
        #: a/sqrt(3))` is a PAIR: the 0.4476 goes WITH an estimate at the
        #: midpoint. With the point at the FLOOR — which is where `G28` puts it,
        #: since impact beyond the touch is EXACTLY 0.0 inside the touch — the
        #: correct second moment is the RMS deviation about THAT point,
        #: `E[(X-0)^2] = m^2/3`, so `u = m/sqrt(3)`. **0.8952 was coherent, and
        #: simulation over 2e6 draws reproduces it to four places.**
        #:
        #: The row's remedy would not have fixed the row's complaint either:
        #: `0.7752 + 0.4476 = 1.2228` still understates a measured 1.5505, and
        #: it would have set a non-zero impact POINT, which `G28` refutes.
        #: **The real defect was the missing coverage factor** — see
        #: `cost_surface.GUM_K_RECTANGULAR`.
        #:
        #: What IS re-derived is the input. Three walk-the-book days measured
        #: maxima of 3.9059 (2026-09-22, 8 samples), 0.2640 (2026-10-01, 3) and
        #: 0.5203 (2026-10-02, 12) — a 15x spread across days — so the bound
        #: takes the WORST observed, 3.9059, giving `u = 2.2551`.
        #: Widening is the safe direction: it makes cost LESS certain and so
        #: admits fewer cells.
        impact_spread_bps=2.2551,
        slippage_bps=0.0,
        slippage_spread_bps=0.0,
        impact_coefficient=0.0,
        transaction_tax_bps=0.0,
        fx_conversion_bps=0.0,
        custody_annual_bps=0.0,
        typical_hold_days=0.0,
        stated_gaps=_KRAKEN_STATED_GAPS_V2,
        #: Its own gaps: "spread_cost, slippage and market_impact are
        #: not separately measured ... prices exchange commission only".
        #: `G15 CP-BAND` (2026-09-26, addendum 440). THE MEASURED BAND. The
        #: two banded components take DIFFERENT statistical treatments because
        #: the evidence differs in KIND:
        #:
        #:   spread  51,044 two-sided BTC-USD quotes in the estate's own quote
        #:           store, re-verified from source 2026-09-26: mean 0.0154,
        #:           median 0.0014, p99 0.3509, max 4.1773 bps FULL spread.
        #:           With the whole distribution in hand the uncertainty is its
        #:           own standard deviation, 0.0782 bps. GUM's rectangular is
        #:           for a BOUNDS-ONLY case and would read 2.4118 here, which
        #:           discards 51,044 observations.
        #:   impact  12 walk-the-book observations across 2 runs, max 1.5505 bps
        #:           BEYOND the touch. Bounds-only, so GUM (JCGM 100:2008)
        #:           SS4.3.7 applies -- a rectangular distribution,
        #:           u = a/sqrt(3) = 0.8952 bps.
        #:
        #: **ADDENDUM 370's "bounded under 1 bps a side" IS REFUTED, and this is
        #: the correction.** It fails on its own two figures (half-spread p99
        #: 0.18 + impact 0.978 = 1.16) and fails harder across both runs, whose
        #: USD 1,000 readings differ 4.9x -- 0.1834 against 0.8946. The bound
        #: was taken from one of two runs.
        #:
        #: slippage is NOT banded and NOT unmeasured. Almgren & Chriss (2000)
        #: eq. (7) puts the half-spread INSIDE the fixed cost, so there is no
        #: separate slippage term to measure and its zero is CORRECT. Banding it
        #: would be the third count addendum 370 warns against.
        #:
        #: ~~PROVISIONAL pending Hussain's confirm, on the footing the fx crosses
        #: and ISUS v2 were registered on.~~ GRADED 2026-10-01 (addendum 463):
        #: the SPREAD half is RATIFIED and the IMPACT half is KEPT
        #: PROVISIONAL on measured grounds. **The grading now lives in
        #: stated_gaps, not here** — a marking in a comment reaches no
        #: consumer, and this one never did.
        unmeasured_uncertainty=(),
        asset_class="crypto",
    )


#: CP-XRP (register F02), 2026-09-26. XRP-USD is the SECOND ratified member
#: of `traded_universe` (expanded 2026-08-20) and it resolved to
#: `CostScheduleAbsent` — correctly, by the no-silent-zero rule, and it
#: meant an instrument the estate has DECIDED TO TRADE could not produce a
#: net-of-cost number at all.
#:
#: **PROVENANCE (R1): the venue's published tier, NOT a reuse of BTC's
#: measurement.** Kraken's spot fee schedule is keyed on account volume
#: tier and account class, NOT on the pair, so the 80 bps taker figure that
#: applies to BTC-USD on this account applies to XRP-USD on the same
#: account by the venue's own structure. That is the same primary source
#: as v2's, and it is the ONLY part that carries over.
#:
#: **WHAT DOES NOT CARRY OVER, AND WHY THIS IS INTERIM.** BTC-USD v2's
#: 80 bps was additionally VERIFIED against the venue's own fill records.
#: XRP-USD has no fills, so the pair-specific components are unmeasured
#: exactly as BTC's are, and the stated gaps say so. The distinction
#: matters because the two schedules will look identical and only one of
#: them has been seen to be true in practice.
#:
#: ~~**PROVISIONAL pending Hussain's confirm**~~, on the same footing the fx
#: crosses were registered on (addendum 266, ratified 267): implement the
#: stated default, mark it provisional, surface it. The alternative to
#: registering is REMOVING a ratified member from the traded universe,
#: which is a governance act and not engineering's.
#:
#: **RATIFIED 2026-10-01 (Hussain's confirm, ledger addendum 460) — the
#: PROVISIONAL marking above is DISCHARGED.** The discharging evidence is
#: the account's own Kraken fee response for this pair, measured EQUAL at
#: 80.0000 bps on 2026-09-26 (addendum 433) once the symbol map carried
#: XRP's real key `XXRPZUSD` — the venue's own statement of the rate for
#: THIS account and THIS pair, not merely the published tier.
#: **The figure did not move and no cost act was needed: 80 = 80.** What
#: moved is the evidence grade. It stays INTERIM because a fee response
#: is not a fill, and the no-fill gap below is unchanged and still stated.
XRP_USD_REGISTERED_2026_09_26 = date(2026, 9, 26)

_KRAKEN_XRP_STATED_GAPS = (
    "spread_cost, slippage and market_impact are not separately measured "
    "for Kraken XRP-USD; the schedule prices exchange commission only. The "
    "resolved figure is a floor, not an all-in central estimate.",
    "INTERIM and UNMEASURED FOR THIS PAIR: the 80 bps taker rate is "
    "Kraken's published tier for this account class, which the venue keys "
    "on volume and account rather than on the pair. Unlike BTC-USD v2 it "
    "has NOT been verified against a fill on THIS pair, because there are "
    "none. Registered so a ratified traded-universe member can produce a "
    "net-of-cost number at all (CP-XRP, ledger addendum 425).",
    "RATIFIED 2026-10-01: the PROVISIONAL marking is DISCHARGED "
    "(Hussain's confirm, ledger addendum 460), on the footing the fx "
    "crosses were registered on (addendum 266). The discharging evidence "
    "is the account's own Kraken fee response for this pair, measured "
    "EQUAL at 80.0000 bps on 2026-09-26 (addendum 433). The figure did "
    "not move; the evidence grade did. STILL INTERIM by evidence grade: "
    "a fee response is the venue stating the rate, not a fill paying it.",
    "COST BAND GRADED 2026-10-01 (`X20 CP-BAND-GRADE`, ledger addendum "
    "463), and its two halves are graded SEPARATELY because the evidence "
    "differs in kind. SPREAD HALF RATIFIED: spread_spread_bps 0.0782 is "
    "the sample standard deviation of 51,044 two-sided BTC-USD quotes "
    "(GUM Type A), and it moves an 80 bps schedule by under 0.1 bps. "
    "IMPACT HALF: the two defects this gap recorded are REPAIRED as of "
    "2026-10-02, and the discharge condition it set for itself is MET. It "
    "read, and this is retained as the record: 'impact_spread_bps 0.8952 "
    "rests on 12 walk-the-book observations from just 2 runs, both on "
    "2026-09-22, which at the SAME order size disagree by 1.59x to 6.16x "
    "-- two reads cannot bound a quantity that moves that much in a day ... "
    "DISCHARGES ON: walk-the-book runs on at least two further SEPARATE "
    "days, and the threshold structure recorded against "
    "top_of_book_notional rather than fitted to a power law the data "
    "refutes.' BOTH HALVES ARE NOW MET. (1) Two further separate days were "
    "taken: 2026-10-01 (3 samples) and 2026-10-02 (12 samples each on "
    "BTC-USD, ETH-USD and XRP-USD). (2) G28 CP-IMPACT-FORM removed the "
    "power law from price(): the point now reads a MEASURED profile that is "
    "0.0 exactly while the order fits at the touch, refuses sizes above the "
    "measured ladder, and refuses a bare coefficient outright -- the slot is "
    "fed a bps figure measured AT A NOTIONAL and the old form rescaled it "
    "by sqrt(size/1000), 1.0x at USD 1,000 and 22.36x at USD 500,000. "
    "G27 CP-IMPACT-GUM then corrected what the band means and what it rests "
    "on. The 'neither GUM-s nor a worst case' claim is WITHDRAWN: GUM "
    "4.3.7 gives a PAIR and its u = a/sqrt(3) goes with an estimate at the "
    "MIDPOINT, whereas this point sits at the FLOOR, where the correct "
    "second moment is the RMS deviation about that point, m/sqrt(3) = "
    "0.8952 -- coherent, and reproduced by simulation. The real defect was "
    "the MISSING COVERAGE FACTOR: GUM 6.2.1 requires U = k*u_c for a "
    "coverage interval and worst_case_bps applied k = 1, covering 57.7% of "
    "the range while being named a worst case. cost_surface now carries "
    "GUM_K_RECTANGULAR = sqrt(3) and coverage_bound_bps(), which recovers "
    "the measured maximum exactly. STILL STATED, because the figure "
    "changed: the band is re-derived per instrument from each instrument-s "
    "OWN sampled measurement rather than from a single walk -- "
    f"2.2551 for BTC-USD from its worst of three measured days (3.9059 "
    "bps; the daily maxima are 3.9059, 0.2640 and 0.5203, a 15x spread, so "
    f"the bound takes the worst and not the newest) and 5.2335 for "
    "XRP-USD from ONE day (9.0647 bps, 12 samples). XRP had been wearing "
    "BTC-USD-s band since addendum 425, ~10x too narrow for an instrument "
    "measuring 8.1056 bps median at USD 500,000 against BTC-USD-s 0.5203 "
    "the same day. Both figures are PROVISIONAL (IMPACT BAND) pending confirmation, on "
    "the footing addenda 267 and 324 were registered on -- an IMPACT BAND "
    "PROVISIONAL marking, which is a different component from the FEE whose "
    "own marking X19 discharged on 2026-10-01 -- and XRP-USD-s "
    "single day is a weaker grade than BTC-USD-s three. REMAINS OPEN: no "
    "impact PROFILE is fitted to any schedule, so the point is still 0.0 "
    "at every size -- a profile is a cost act with its own dated "
    "provenance.",
)


def kraken_xrp_usd_spot_taker():
    """XRP-USD on kraken — the published tier, interim and unmeasured.

    Registered rather than the instrument removed: removing a ratified
    member of `traded_universe` is a governance act. A member that raises
    `CostScheduleAbsent` is a FINDING, never a silent hold.
    """
    return CostSchedule(
        schedule_id="KRAKEN_XRP_USD_SPOT_TAKER",
        version="1",
        venue="kraken",
        account_class="retail_spot",
        instrument_id="XRP-USD",
        liquidity_role="taker",
        effective_from=XRP_USD_REGISTERED_2026_09_26,
        effective_to=None,
        recorded_at=XRP_USD_REGISTERED_2026_09_26,
        commission_bps=80.0,
        commission_flat_usd=0.0,
        # Zero because UNMEASURED, never because measured at zero — the
        # same posture as every other schedule here, declared in
        # stated_gaps rather than implied by the number.
        spread_bps=0.0,
        spread_spread_bps=0.0782,
        #: `G27 CP-IMPACT-GUM` (2026-10-02, PROVISIONAL pending confirmation).
        #: ~~0.8952~~ **5.2335**. **THE MATERIAL DEFECT `G27` DID NOT NAME:
        #: this was BTC-USD's figure, worn by XRP-USD.**
        #:
        #: XRP was registered 2026-09-26 (addendum 425) on Kraken's PUBLISHED
        #: TIER, and the addendum said the fee was "the only part that carries
        #: over". The impact band carried over too, unexamined. Measured
        #: 2026-10-02 on XRP's own book, 12 samples: median **8.1056 bps** and
        #: max **9.0647** at USD 500,000, against BTC's 0.5203 the same day.
        #: **The registered band was ~10x too narrow for this instrument**, and
        #: XRP is one of only two schedules whose width RESOLVES, so it was in
        #: live use rather than latent.
        #:
        #: `u = 9.0647 / sqrt(3) = 5.2335`, on ONE day's evidence — stated,
        #: and weaker than BTC's three days.
        impact_spread_bps=5.2335,
        slippage_bps=0.0,
        slippage_spread_bps=0.0,
        impact_coefficient=0.0,
        transaction_tax_bps=0.0,
        fx_conversion_bps=0.0,
        custody_annual_bps=0.0,
        typical_hold_days=0.0,
        stated_gaps=_KRAKEN_XRP_STATED_GAPS,
        #: Its own gaps: "spread_cost, slippage and market_impact are
        #: not separately measured ... prices exchange commission only".
        #: `G15 CP-BAND` (2026-09-26, addendum 440). THE MEASURED BAND. The
        #: two banded components take DIFFERENT statistical treatments because
        #: the evidence differs in KIND:
        #:
        #:   spread  51,044 two-sided BTC-USD quotes in the estate's own quote
        #:           store, re-verified from source 2026-09-26: mean 0.0154,
        #:           median 0.0014, p99 0.3509, max 4.1773 bps FULL spread.
        #:           With the whole distribution in hand the uncertainty is its
        #:           own standard deviation, 0.0782 bps. GUM's rectangular is
        #:           for a BOUNDS-ONLY case and would read 2.4118 here, which
        #:           discards 51,044 observations.
        #:   impact  12 walk-the-book observations across 2 runs, max 1.5505 bps
        #:           BEYOND the touch. Bounds-only, so GUM (JCGM 100:2008)
        #:           SS4.3.7 applies -- a rectangular distribution,
        #:           u = a/sqrt(3) = 0.8952 bps.
        #:
        #: **ADDENDUM 370's "bounded under 1 bps a side" IS REFUTED, and this is
        #: the correction.** It fails on its own two figures (half-spread p99
        #: 0.18 + impact 0.978 = 1.16) and fails harder across both runs, whose
        #: USD 1,000 readings differ 4.9x -- 0.1834 against 0.8946. The bound
        #: was taken from one of two runs.
        #:
        #: slippage is NOT banded and NOT unmeasured. Almgren & Chriss (2000)
        #: eq. (7) puts the half-spread INSIDE the fixed cost, so there is no
        #: separate slippage term to measure and its zero is CORRECT. Banding it
        #: would be the third count addendum 370 warns against.
        #:
        #: ~~PROVISIONAL pending Hussain's confirm, on the footing the fx crosses
        #: and ISUS v2 were registered on.~~ GRADED 2026-10-01 (addendum 463):
        #: the SPREAD half is RATIFIED and the IMPACT half is KEPT
        #: PROVISIONAL on measured grounds. **The grading now lives in
        #: stated_gaps, not here** — a marking in a comment reaches no
        #: consumer, and this one never did.
        unmeasured_uncertainty=(),
        asset_class="crypto",
    )




# ISUS/ibkr: interim, explicitly UNMEASURED schedule registered 2026-07-31
# for S023's backtest (open item #36's IBKR probe never fired a confirmed
# trade — see STRATEGY_HISTORY.md §23/24 — so there is no real fill to
# derive this from, unlike Kraken's schedule above). NOT a reuse of
# Kraken's crypto figure — different market structure, not comparable
# (Hussain, 2026-07-31, explicit instruction).
#
# Componentized:
#   commission_bps=5.0   — IBKR's published Western European tiered
#                          schedule (GBP3 flat under GBP6,000 / 0.05%
#                          above), converges to ~5bps at realistic size.
#   spread_bps=20.0       — UNVERIFIED, a conservative PLACEHOLDER given
#                          ISUS's demonstrated thin liquidity this session
#                          (empty bid/ask observed live, orders that sat
#                          unfilled for minutes — STRATEGY_HISTORY.md §24),
#                          not a sourced figure.
#   transaction_tax_bps=0.0 — explicitly NOT UK stamp duty. ISUS is
#                          Ireland-domiciled (UCITS, ISIN IE00B296QM64),
#                          not a UK share, so the 0.5% UK stamp duty does
#                          not apply. Logged here explicitly so a future
#                          reader does not mistakenly add it.
#
# Total ~25bps/side, ~50bps round trip. Pending a real measurement from a
# properly-SIZED live trade — the £10-77 test trades already attempted
# (STRATEGY_HISTORY.md §24) are too small to validate this figure, the
# same fixed-commission-floor/minimum-size distortion already logged for
# Kraken's open item #37.
#
# account_class reuses "retail_spot" — the only account_class value
# RuntimePipeline's config currently carries (config/system.yaml's
# gates.costs.account_class is a single global setting, not per-instrument
# or per-asset-class). This does not assert ISUS is a spot/crypto
# instrument; it is the existing config key this lookup must match against
# without forking pipeline config-loading for one interim schedule.
ISUS_COST_SCHEDULE_RECORDED = date(2026, 7, 31)

_ISUS_STATED_GAPS = (
    "Interim, unmeasured schedule — no confirmed live fill exists for ISUS "
    "at any size (both the fractional and whole-share probe attempts "
    "self-cancelled with zero fill; see STRATEGY_HISTORY.md SS23/24). "
    "commission_bps is sourced from IBKR's published fee tier; spread_bps "
    "(20bps) is an unsourced conservative placeholder, not a measured "
    "figure. slippage, market_impact and custody are not modelled (0.0, "
    "not measured at zero).",
    "Pending a real measurement from a properly-sized live trade — small "
    "test trades already attempted are too small to validate this figure "
    "due to fixed-commission-floor distortion, the same lesson already "
    "logged for Kraken's open item #37.",
)


#: 2026-09-21 (Hussain, in session: "settings for ibkr has been changed to
#: tiered structure"): the account's pricing plan moved from FIXED (GBP 3.00
#: flat a side on UK/European stocks) to TIERED. IBKR applies a plan change
#: from the next trading day, so v2 is EFFECTIVE 2026-09-22 and RECORDED
#: 2026-09-21; v1 closes on the effective date, retained not deleted (a
#: decision dated before it must still resolve to the fee that applied).
ISUS_TIERED_RECORDED = date(2026, 9, 21)
ISUS_TIERED_EFFECTIVE = date(2026, 9, 22)

#: IBKR published TIERED commission for UK-listed stocks/ETFs (ibkr.com
#: pricing, read 2026-09-21): 0.05% of trade value, MINIMUM GBP 1.00 per
#: order, plus exchange, clearing and regulatory fees passed through. The
#: minimum is modelled as a flat add (the registry's convention, same as the
#: fx crosses' USD 2.00 minimum) — it OVERSTATES above ~GBP 2,000 notional
#: where the percentage exceeds the minimum, stated as a gap. GBP 1.00 is
#: carried at USD 1.30 — a priori, ROUNDED UP (conservative for a cost);
#: the runner's "GBP~USD 1:1" convention sizes NOTIONAL conservatively and
#: would understate a fee by ~30%, so it is deliberately not reused here.
ISUS_TIERED_MIN_USD = 1.30

_ISUS_TIERED_STATED_GAPS = (
    "Interim, unmeasured schedule (v2, tiered plan) — the account moved to "
    "IBKR's tiered pricing on 2026-09-21 (Hussain); no live fill on the "
    "tiered plan exists yet. commission_bps 5.0 is the published 0.05% UK "
    "tier; the GBP 1.00 per-order minimum is modelled as a flat add and "
    "dominates below ~GBP 2,000 notional (at the GBP 25 pilot it alone is "
    "~400 bps a side) — the same flat-fee distortion recorded for the fixed "
    "plan's GBP 3.00 (ledger SS32) and Kraken open item #37, at a third of "
    "the size.",
    "Exchange, clearing and regulatory pass-through fees on the tiered plan "
    "are NOT modelled (0.0, not measured at zero); spread_bps 20 remains the "
    "unsourced conservative placeholder; slippage, impact and custody not "
    "modelled. Pending a real measurement from a properly-sized tiered fill.",
)


def isus_ibkr_tiered_interim() -> CostSchedule:
    """v2: the tiered plan. Same 5 bps rate; the flat leg falls from the
    fixed plan's GBP 3.00 to the tiered GBP 1.00 minimum."""
    return CostSchedule(
        schedule_id="ISUS_IBKR_INTERIM_UNMEASURED",
        version="2",
        venue="ibkr",
        account_class="retail_spot",
        instrument_id="ISUS",
        liquidity_role="taker",
        effective_from=ISUS_TIERED_EFFECTIVE,
        #: CLOSED 2026-10-05 at v3's measured switch (`G37`), the same
        #: convention v1 used at the tiered switch. RETAINED, not deleted:
        #: ~~it was true of its own period and a date inside that period must
        #: still resolve it.~~
        #: *Struck 2026-10-15 (CL-229).* v2 to v3 is a CORRECTION, ruled by
        #: Hussain (dated note of 2026-10-12 under ledger addendum 665,
        #: verbatim "yes"; `VERSION_STEPS` below: "v2 MODELLED it wrong"). v2
        #: was NOT true of its period: the same tiered plan applied throughout
        #: and v2 added the GBP 1.00 minimum where the venue floors it. It is
        #: retained because a lookup KNOWN BY a date before the restatement
        #: (2026-10-09) must still read what the registry answered then; a
        #: lookup known on or after it resolves v3's terms over this range.
        effective_to=ISUS_MEASURED_EFFECTIVE,
        recorded_at=ISUS_TIERED_RECORDED,
        commission_bps=5.0,
        commission_flat_usd=ISUS_TIERED_MIN_USD,
        spread_bps=20.0,
        spread_spread_bps=0.0,
        slippage_bps=0.0,
        slippage_spread_bps=0.0,
        impact_coefficient=0.0,
        transaction_tax_bps=0.0,
        fx_conversion_bps=0.0,
        custody_annual_bps=0.0,
        typical_hold_days=0.0,
        stated_gaps=_ISUS_TIERED_STATED_GAPS,
        #: Its own gaps: "Interim, unmeasured schedule"; the 20bps spread
        #: is a placeholder and slippage and impact were never measured.
        unmeasured_uncertainty=("spread_cost", "slippage", "market_impact"),
        asset_class="equity",
    )


# --------------------------------------------- `G37 CP-FEE-FLOOR`, ISUS v3
#: **MEASURED, grade A: IBKR's own what-if arithmetic on account U24529019**,
#: 2026-10-05, ISUS conid 59731455 (ISHARES MSCI USA ISLAMIC [LSEETF]).
#: Raw responses in `artifacts/ibkr_tier_2026-10-05/`; ledger addendum 573.
#:
#:   qty  notional GBP   commission        implied bps/side
#:     1         83.08   1.00 ... 1.06     the FLOOR binds
#:    10        830.80   1.00 ... 1.06     the FLOOR binds
#:    25      2,077.00   1.09 ... 1.15     5.25 - 5.54
#:    36      2,990.88   1.57 ... 1.63     5.25 - 5.45
#:    48      3,987.84   2.10 ... 2.16     5.27 - 5.42
#:    54      4,486.32   2.36 ... 2.42     5.26 - 5.39
#:
#: Least squares over the six points above the floor fits **5.285 bps on BOTH
#: bounds** with a zero intercept (-0.0087 lower, +0.0513 upper) and a
#: constant 0.06 GBP band. So the venue charges `max(minimum, rate x
#: notional)` and v2's `rate + minimum/notional` was wrong by a near-constant
#: +1.20 GBP — 2.15x at GBP 2,077, 1.50x at GBP 4,486, unbounded below.
#:
#: **RATIFIED by Hussain, 2026-10-05 ("confirming"), BEFORE registration**,
#: because this correction makes ISUS CHEAPER and therefore ADMITS cells a
#: too-high cost had been refusing. ISUS is the estate's only Sharia-screened
#: equity, so every equity cell judged from 2026-07-31 to this date carried
#: the overstatement.
ISUS_MEASURED_RECORDED = date(2026, 10, 5)
ISUS_MEASURED_EFFECTIVE = date(2026, 10, 5)
#: The fitted rate, identical on both bounds of the venue's returned range.
ISUS_MEASURED_BPS = 5.285

#: **THE FLOOR, AT ITS MEASURED VALUE AND NOT v2's CONVERSION OF IT.**
#: The venue charged exactly **1.00** at qty 1 (notional 83.08) and qty 10
#: (notional 830.80), in the same unit the notional is expressed in — GBP,
#: this line being LSE-listed and GBP-denominated.
#:
#: v2 carried `ISUS_TIERED_MIN_USD = 1.30`, a GBP->USD conversion made for a
#: USD-named field. **Reusing it here was measured costing +0.30 GBP on every
#: order below the crossover** — v3 resolved 1.30 against a measured 1.00, a
#: 30% overstatement, which below GBP 2,000 is the DOMINANT error and not a
#: rounding detail. So the measured figure is carried and the conversion is
#: not.
#:
#: **THE UNIT AMBIGUITY IS INHERITED AND IS STATED, NOT FIXED.** The field is
#: `commission_min_usd` and `CostSchedule.price` takes `size_usd`, while this
#: row's figures are GBP throughout — rate, floor and the notionals the
#: measurement was taken at. That mismatch is estate-wide (`G06
#: CP-COST-CONFIG`'s territory) and predates this row; carrying a converted
#: number to honour a field NAME would make the figure wrong to make the
#: label right. A caller passing a genuine USD notional for ISUS would floor
#: at USD 1.00 rather than GBP 1.00 and so UNDER-charge by ~23% — recorded as
#: this row's one admitting-direction exposure, and bounded: it binds only
#: below the crossover, which is GBP 1,892 at 5.285 bps.
ISUS_MEASURED_MIN = 1.00

#: `F114` / `CL-399` (2026-11-12): six sentences, one per declaration. Until
#: then this was ONE string — adjacent literals in parentheses with no trailing
#: comma — and every `tuple()` over it gave 1,025 characters, which T2's dial
#: persisted for BH-ISUS-001. Joined by a space, these reproduce that string
#: byte for byte (pinned by digest in `tests/test_cost_schedule_gap_shape.py`).
_ISUS_MEASURED_STATED_GAPS = (
    "commission is MEASURED at grade A — IBKR's own what-if arithmetic on "
    "this account at eight sizes, BUY side. It is NOT a published rate. "
    "FOUR gaps, each stated rather than priced:",
    "(1) the SELL side is "
    "UNMEASURED — every sell preview returned an em-dash because no position "
    "is held, so a sell is a short; 5.285 bps is buy-side only and is not "
    "mirrored.",
    "(2) The venue returns a RANGE and a schedule carries one "
    "number: 5.285 is the LOWER bound's fit and a constant 0.06 GBP band "
    "sits above it, unmodelled.",
    "(3) The floor is GBP 1.00 and is carried in "
    "USD at 1.30, v2's own convention, so it is exact only at GBPUSD 1.30 — "
    "inherited, not introduced.",
    "(4) Nothing above GBP 4,486 is measured: "
    "qty 59 was refused for CASH ('Available settled cash converted to "
    "base: 4987.67 GBP'), never for size, so no cap was observed and none "
    "is modelled.",
    "spread_bps 20 remains the UNVERIFIED placeholder it has "
    "always been — bid and ask both read null, so no spread is obtainable "
    "from IBKR on this account (X23's ruling); EODHD is its only route.",
)


def isus_ibkr_measured() -> CostSchedule:
    """v3: the MEASURED schedule. The GBP 1.00 minimum becomes a FLOOR.

    Same instrument, same venue, same account class; the rate moves 5.0 ->
    5.285 and the minimum moves from `commission_flat_usd` (an addition) to
    `commission_min_usd` (a floor), which is what selects
    `notional_bps_min_v1` over `notional_bps_v1`. v2 closes on the effective
    date and is RETAINED — ~~it was true of its own period~~.

    *Struck 2026-10-15 (CL-229).* v2 was never the fee of its period: this
    step is a CORRECTION by Hussain's ruling (dated note of 2026-10-12 under
    ledger addendum 665, "yes"), classified in `VERSION_STEPS` and restated
    over v2's range by `_register_corrections`. v2 is retained so that a
    lookup known by a date before the restatement still reads what the
    registry answered then; it is never the cost of that period for a lookup
    that knows the correction.
    """
    return CostSchedule(
        schedule_id="ISUS_IBKR_MEASURED",
        version="3",
        venue="ibkr",
        account_class="retail_spot",
        instrument_id="ISUS",
        liquidity_role="taker",
        effective_from=ISUS_MEASURED_EFFECTIVE,
        effective_to=None,
        recorded_at=ISUS_MEASURED_RECORDED,
        commission_bps=ISUS_MEASURED_BPS,
        #: **ZERO, and DELIBERATELY so — this is the defect being closed.**
        #: v2 carried the GBP 1.00 here, where the arithmetic amortises it
        #: over size and ADDS it: `flat_bps = (flat/size) * 10_000`, then
        #: `commission = commission_bps + flat_bps`. The measurement showed
        #: the venue floors instead, so the flat leg is empty and the same
        #: 1.30 moves to `commission_min_usd` below. The field is required
        #: positionally, which is why the zero is written rather than
        #: omitted: a reader sees that it was considered.
        commission_flat_usd=0.0,
        #: THE FLOOR, not an addition. Carrying it in `commission_min_usd`
        #: rather than `commission_flat_usd` is the whole change: the field
        #: chosen IS the arithmetic, because `resolve_form` reads the row's
        #: own fields to pick the form.
        commission_min_usd=ISUS_MEASURED_MIN,
        spread_bps=20.0,
        spread_spread_bps=0.0,
        slippage_bps=0.0,
        slippage_spread_bps=0.0,
        impact_coefficient=0.0,
        transaction_tax_bps=0.0,
        fx_conversion_bps=0.0,
        custody_annual_bps=0.0,
        typical_hold_days=0.0,
        stated_gaps=_ISUS_MEASURED_STATED_GAPS,
        #: `spread_cost` stays unmeasured; `commission` LEAVES this tuple,
        #: because it is now the one component on this row that IS measured.
        unmeasured_uncertainty=("spread_cost", "slippage", "market_impact"),
        asset_class="equity",
    )


def isus_ibkr_interim() -> CostSchedule:
    """v1: the FIXED plan's period. Closed 2026-09-21 at the tiered
    switch (effective 2026-09-22); retained, not deleted. NOTE, dated
    2026-09-21: the componentization comment above calls the GBP 3.00
    flat 'tiered' — it is IBKR's FIXED plan; the wording is left as
    written and corrected here rather than rewritten."""
    return CostSchedule(
        schedule_id="ISUS_IBKR_INTERIM_UNMEASURED",
        version="1",
        venue="ibkr",
        account_class="retail_spot",
        instrument_id="ISUS",
        liquidity_role="taker",
        effective_from=ISUS_COST_SCHEDULE_RECORDED,
        effective_to=ISUS_TIERED_EFFECTIVE,
        recorded_at=ISUS_COST_SCHEDULE_RECORDED,
        commission_bps=5.0,
        commission_flat_usd=0.0,
        spread_bps=20.0,
        spread_spread_bps=0.0,
        slippage_bps=0.0,
        slippage_spread_bps=0.0,
        impact_coefficient=0.0,
        transaction_tax_bps=0.0,
        fx_conversion_bps=0.0,
        custody_annual_bps=0.0,
        typical_hold_days=0.0,
        stated_gaps=_ISUS_STATED_GAPS,
        #: Its own gaps: "Interim, unmeasured schedule"; the 20bps spread
        #: is a placeholder and slippage and impact were never measured.
        unmeasured_uncertainty=("spread_cost", "slippage", "market_impact"),
        asset_class="equity",
    )


# FX crosses / ibkr: interim schedules registered 2026-09-11 so the four
# admitted forex strategies (S-BG-7669/7685/7900/7903, ledger addendum 265)
# can enter T1 paper — the tester blocked them on this registry's own
# no-default rule, which is the correct route in: register, never default.
#
# Componentized, provenance per R1 stated in the same breath:
#   commission_bps=0.20, commission_flat_usd=2.00
#       — PRIMARY SOURCE: IBKR's published tiered forex commission
#         (0.20 bps of trade value at the <=USD 1bn monthly tier, USD 2.00
#         minimum per order; ibkr.com pricing, read 2026-09-11). The flat
#         minimum dominates below ~USD 100k notional — the same
#         flat-fee-vs-bps distortion recorded for ISUS and Kraken #37.
#   spread_bps (per cross)
#       — DERIVED FROM DATA: Corwin-Schultz (2012) high-low estimator over
#         each cross's own EODHD daily OHLC, 2024-09-11..2026-09-11
#         (~607-626 bars, negative two-day estimates floored at zero,
#         standard CS practice). Full estimated spread charged PER SIDE —
#         deliberately conservative, same convention as ISUS's entry.
#         Computed 2026-09-11: CHFSGD 11.51, CHFZAR 20.37, MXNZAR 29.25.
FX_CROSS_SCHEDULES_RECORDED = date(2026, 9, 11)

#: `G16 CP-FX-MXNZAR` (2026-09-26, ledger addendum 441). The date the v1
#: Corwin-Schultz figures stop applying and the Roll-15m ones begin.
#:
#: **IT IS A KNOWLEDGE BOUNDARY PRESENTED AS AN EFFECTIVE ONE, and that is
#: stated rather than glossed.** MXNZAR's spread did not change on 2026-09-24 --
#: five one-year windows put it at 6.00 bps throughout -- what changed is that
#: the estate measured it. **The registry cannot express a retroactive
#: correction**: `resolve()` raises on two schedules covering one date, so a
#: corrected figure must become a new NON-OVERLAPPING range (the limitation
#: recorded by `G06`, addendum 432). Rewriting v1 in place was the alternative
#: and it would destroy the record of what past decisions were actually charged,
#: which is worse.
#:
#: *Dated note, 2026-10-09 (R-COST-CORRECTIONS):* the registry CAN now express
#: it, and this step is classified a CORRECTION in `VERSION_STEPS`. v1 and v2
#: stay exactly as registered; a third row restates v2's terms over v1's range,
#: recorded 2026-10-09 (the day the registry carried the restatement), so a
#: lookup known by that date or later resolves 6.00 for v1's period and one
#: known earlier still resolves 29.25, as the registry answered then.
FX_ROLL15M_EFFECTIVE = date(2026, 9, 24)     # addendum 385 measured it
FX_ROLL15M_RECORDED = date(2026, 9, 26)      # the registry carried it

#: Roll-15m, re-derived from the estate's own cached 15-minute series on
#: 2026-09-26 rather than taken from the addendum: `data/cache/
#: MXNZAR_FOREX_15m.csv`, 141,156 rows spanning 2020-10-11 to 2026-09-25.
#:
#:   point 6.00 bps -- the year to 2026-09-24 reads 6.0014, reproducing
#:   addendum 385's headline exactly. The whole series reads 5.8109.
#:
#:   band 0.5662 bps -- THE WIDER OF TWO DISPERSION TESTS, deliberately.
#:   Addendum 385's own construction slides five one-year windows across ten
#:   months (ending 26-09, 26-08, 26-06, 26-03, 25-12) and reproduces almost
#:   exactly: 6.00 / 5.99 / 6.01 / 6.15 / 6.08 against its published 6.00 /
#:   6.04 / 5.97 / 6.14 / 5.96, swing 1.027x against its 1.03x, **sd 0.0675**.
#:   Stepping the window back a full YEAR each time instead is a harsher test
#:   and reads 6.00 / 6.17 / 5.41 / 4.79 / 5.96, swing 1.288x, **sd 0.5662** --
#:   the figure is regime-dependent across years even though it is stable
#:   month to month. **The band is registered at the larger, because a band
#:   that understates is the defect this whole row exists to close.**
FX_MXNZAR_ROLL15M_BPS = 6.00
FX_MXNZAR_ROLL15M_BAND_BPS = 0.5662

#: `G17 CP-FX-CHFZAR` (2026-09-30, ledger addendum 454). The date CHFZAR's
#: Corwin-Schultz v1 stops applying and the MEASURED figure begins.
#:
#: **THE SAME KNOWLEDGE-BOUNDARY CAVEAT AS G16's ABOVE APPLIES**, and here it
#: is sharper: CHFZAR's spread did not change on 2026-09-29, it was measured
#: for the first time. v1's 20.37 was never a spread — addendum 326 measured
#: the Corwin-Schultz family's noise floor at around 20 bps on volatile names,
#: so **20.37 is indistinguishable from the estimator's own noise.** It is an
#: artefact, not a badly-measured figure, which is why the correction is 15.6x
#: and not a refinement.
FX_CHFZAR_QUOTE_EFFECTIVE = date(2026, 9, 29)   # the first realtime window
FX_CHFZAR_QUOTE_RECORDED = date(2026, 9, 30)    # the registry carried it

#: PROVENANCE: **measured**, from the venue's own realtime quotes — IBKR
#: IDEALPRO, conid 208558349, field 6509 grading every counted sample
#: REALTIME. Three windows, 152 samples, computed by
#: `execution/quote_windows.band_for`:
#:
#:     2026-09-29 11:36-11:51 UTC   n=60   median 1.152   ESS 39.9
#:     2026-09-30 13:16-13:31 UTC   n=59   median 1.453   ESS  9.1
#:     2026-09-30 14:42-14:50 UTC   n=33   median 1.383   ESS 31.3   truncated
#:
#:   point 1.309 bps — the pooled mean of the three window means, each
#:   weighted equally because the thing averaged over is SESSIONS.
#:
#:   band 0.181 bps — the BETWEEN-WINDOW sd, not the within-window sampling
#:   error. Measured, between-window variation is about 3.5x the largest
#:   within-window SE (0.052), so a band from sampling error would read as
#:   precision the measurement does not have. Same principle as G16's choice
#:   of the wider dispersion test, reached from the other direction.
#:
#: **STATED GAPS, and they are why this stays interim by evidence grade.**
#: All three windows fall between 11:36 and 15:00 UTC — the European and US
#: sessions. **No Asian-hours window exists**, and a CHF cross is at its
#: tightest in European hours, so 1.309 is closer to a lower bound on the day
#: than to its average. The third window is TRUNCATED at 33 of 60 samples (the
#: gateway session dropped); its 33 samples are every one realtime and
#: two-sided, so it is a short window rather than a broken one, and the
#: truncation is carried rather than hidden. Top-of-book only, at sizes of
#: 500K to 2M, which suits this estate's notional and says nothing about depth.
FX_CHFZAR_QUOTE_BPS = 1.309
FX_CHFZAR_QUOTE_BAND_BPS = 0.181

#: (instrument_id, cs_spread_bps) — the CS figures above, pinned by
#: tests/test_cost_registry_fx_conformance.py.
FX_CROSS_SPREADS = (
    ("CHFSGD.FOREX", 11.51),
    ("CHFZAR.FOREX", 20.37),
    ("MXNZAR.FOREX", 29.25),
)

_FX_STATED_GAPS = (
    "Interim, unmeasured schedule — no live IBKR forex fill exists for any "
    "of these crosses. commission is IBKR's published tier (primary source); "
    "spread is a Corwin-Schultz estimate from daily OHLC (derived from "
    "data), not a quoted or filled spread; slippage, market_impact and "
    "custody are not modelled (0.0, not measured at zero).",
    # REG-35c, 2026-09-26 (ledger addendum 425). A DISCLOSURE, not a
    # re-measurement: the number is unchanged and what was missing is
    # that it rests on a configuration the estate has since refuted.
    "ESTIMATOR REFUTED AT THIS FREQUENCY. The spread above is "
    "Corwin-Schultz at DAILY inputs, and the 2026-09-22 break-test "
    "(addendum 405) measured Corwin-Schultz reading a planted 2-bps "
    "spread as 93 bps at 3% daily volatility. The grade is "
    "FREQUENCY-CONDITIONAL — the same estimator is sound at 15-minute "
    "inputs — so this is a statement about THIS figure's configuration "
    "and not about the method. The figure stands until a re-measurement "
    "replaces it; correcting the NUMBER is a cost act gated behind the "
    "re-scoring stage, and recording the gap is not.",
    "The USD 2.00 per-order commission minimum dominates below ~USD 100k "
    "notional, so the resolved bps understate small-ticket cost — the same "
    "flat-fee distortion recorded for ISUS and Kraken open item #37.",
    "Routing gap, stated not guessed: IBKR may execute an exotic cross "
    "synthetically as two USD legs, which would roughly double commission "
    "and change the effective spread. Modelled here as a single direct "
    "pair; a real fill's decomposition replaces this.",
)



#: `G18 CP-FX-CHFSGD` (2026-10-01, addendum 490). **CHFSGD's only real cost is a
#: SYNTHETIC one.** Positive enumeration on the authenticated gateway found no
#: CHF.SGD contract in any ordering (addendum 471), so the pair is reachable only
#: through USD.CHF and USD.SGD — and `G26`'s signed disposition makes it
#: RESEARCH-ONLY, never promotable to live.
#:
#: MEASURED 2026-10-01 from IBKR IDEALPRO realtime quotes, every counted sample
#: graded REALTIME by the venue's own field 6509:
#:
#:      USD.CHF   median 0.2396 bps   (min 0.1198  max 0.4791)   n=10
#:      USD.SGD   median 0.3126 bps   (min 0.1563  max 0.3907)   n=9
#:      SUM                   0.5522 bps  <- the synthetic spread
#:
#: The sum is the CONSTRUCTION, not an estimate: a synthetic bid takes the leg
#: combination giving the smallest result and the ask the largest, so both
#: spreads are crossed (standard cross-rate construction; UMass FINOPMGT413).
#: Our own CHF.ZAR measurement confirms the direction — direct 1.3082 against
#: legs 1.7162, so a direct quote can beat the sum and a synthetic cannot.
#:
#: **v1's 11.510 was never a spread.** Corwin-Schultz on daily bars, and
#: addendum 326 measured that family's noise floor at ~20 bps on volatile names —
#: the same artefact `G17` found in CHFZAR's 20.37. 20.84x too wide.
FX_CHFSGD_SYNTH_BPS = 0.5522
#: The legs' own within-window ranges SUMMED (0.2395 + 0.0781). **NOT a
#: between-window sd** — one window cannot produce one, which is why this is
#: weaker evidence than CHFZAR's 0.181 across three windows.
FX_CHFSGD_SYNTH_BAND_BPS = 0.3176
FX_CHFSGD_SYNTH_EFFECTIVE = date(2026, 10, 1)
FX_CHFSGD_SYNTH_RECORDED = date(2026, 10, 1)
#: A synthetic SIDE is TWO orders, so the per-side commission is doubled. A
#: round trip is FOUR orders, which is what made retention-as-tradeable
#: arithmetically impossible at this account's size (G26).
FX_CHFSGD_SYNTH_COMMISSION_BPS = 0.40
FX_CHFSGD_SYNTH_COMMISSION_FLAT_USD = 4.00

def fx_cross_ibkr_interim(instrument_id: str,
                          spread_bps: float,
                          *,
                          version: str = "1",
                          effective_from: Optional[date] = None,
                          effective_to: Optional[date] = None,
                          recorded_at: Optional[date] = None,
                          spread_band_bps: float = 0.0,
                          unmeasured: tuple = ("spread_cost", "slippage",
                                               "market_impact"),
                          #: `G18` (2026-10-01): a SYNTHETIC cross's side is TWO
                          #: orders, so its commission is DOUBLED. Defaulted to
                          #: the single-order figures so every existing cross is
                          #: byte-identical.
                          commission_bps: float = 0.20,
                          commission_flat_usd: float = 2.00,
                          extra_gaps: tuple = (),
                          #: `F12` (2026-10-16, addendum 767): the keywords
                          #: below exist so a NON-cross priced on IBKR's
                          #: notional form (EURUSD on the MINIMUM form, spot
                          #: gold with storage) is built by the same function
                          #: with no fee leg re-typed (R-002). Every default
                          #: reproduces the three crosses byte-for-byte.
                          commission_min_usd: float = 0.0,
                          custody_annual_bps: float = 0.0,
                          asset_class: str = "fx",
                          schedule_id: Optional[str] = None,
                          base_gaps: Optional[tuple] = None) -> CostSchedule:
    """One fx cross's interim IBKR schedule — see the block comment above
    for componentization and provenance. Registered per cross so each
    carries its own measured-from-data spread rather than a class blur.

    `commission_min_usd > 0` carries the per-order minimum as a FLOOR
    (`notional_bps_min_v1`, the form `G37` measured on ISUS: `resolve_form`
    reads the row's own fields), in which case the flat ADD must be zero —
    passing both is refused, because that would charge the minimum twice.
    `base_gaps=None` keeps the crosses' own `_FX_STATED_GAPS`; a non-cross
    passes its own tuple, since the crosses' first gap names a Corwin-Schultz
    daily estimate it does not carry."""
    if commission_min_usd > 0 and commission_flat_usd > 0:
        raise CostRegistryMisuse(
            f"{instrument_id}: a per-order MINIMUM (commission_min_usd) and a "
            "flat ADD (commission_flat_usd) on one row would charge the same "
            "USD twice; IBKR's published figure is one or the other")
    gaps = _FX_STATED_GAPS if base_gaps is None else tuple(base_gaps)
    return CostSchedule(
        schedule_id=(schedule_id if schedule_id is not None else
                     f"FX_{instrument_id.split('.')[0]}_IBKR_INTERIM_UNMEASURED"),
        version=version,
        venue="ibkr",
        account_class="retail_spot",
        instrument_id=instrument_id,
        liquidity_role="taker",
        effective_from=(effective_from if effective_from is not None
                        else FX_CROSS_SCHEDULES_RECORDED),
        effective_to=effective_to,
        recorded_at=(recorded_at if recorded_at is not None
                     else FX_CROSS_SCHEDULES_RECORDED),
        commission_bps=commission_bps,
        commission_flat_usd=commission_flat_usd,
        spread_bps=spread_bps,
        spread_spread_bps=spread_band_bps,
        slippage_bps=0.0,
        slippage_spread_bps=0.0,
        impact_coefficient=0.0,
        transaction_tax_bps=0.0,
        fx_conversion_bps=0.0,
        custody_annual_bps=custody_annual_bps,
        typical_hold_days=0.0,
        stated_gaps=gaps + tuple(extra_gaps),
        #: v1's gaps: the spread is Corwin-Schultz at DAILY inputs and that
        #: estimator is REFUTED at this frequency (addendum 405). A v2 that
        #: replaces it with Roll-15m passes a narrower set.
        unmeasured_uncertainty=unmeasured,
        asset_class=asset_class,
        commission_min_usd=commission_min_usd,
    )


# US-listed equities / ibkr, TIERED plan: registered 2026-09-22 under
# Hussain's ruling of that day ("you have my ruling with this": build the
# per-share rule into the registry first, then a properly sized sample
# trade measures it). Componentized, provenance per R1:
#   commission_per_share_usd=0.0035, commission_min_usd=0.35,
#   commission_max_frac=0.01
#       — IBKR Pro TIERED, US stocks/ETFs, lowest volume tier (<= 300,000
#         shares a month): USD 0.0035 a share, minimum USD 0.35 an order,
#         maximum 1% of trade value. PUBLISHED AS READ 2026-09-22 via
#         secondary quotations of ibkr.com (the primary page returned HTTP
#         403 to this environment) — VERIFY against the account's own
#         pricing page before the sample trade.
#   venue_per_share_usd=0.0032
#       — exchange remove-liquidity fee ~USD 0.0030 a share (NYSE/NASDAQ
#         taker, the registry's taker convention; add-liquidity rebates
#         NOT taken) + NSCC/DTC clearing USD 0.00020 a share (published,
#         as read). A PRIORI on the exchange figure: venue fee tables vary
#         by tape and order type; conservative (taker) chosen.
#   sell_regulatory_bps=0.206
#       — SEC Section 31 fee, USD 20.60 per million on SALES, effective
#         2026-04-04 (PRIMARY: SEC fee rate advisory FY2026 / FINRA
#         Information Notice 2026-03-17).
#   sell_regulatory_per_share_usd=0.000195, sell_regulatory_cap_usd=9.79
#       — FINRA Trading Activity Fee on SALES of covered equities,
#         effective 2026-01-01 (PRIMARY: FINRA fee schedule).
#   spread_bps / spread_spread_bps (per instrument)
#       — DERIVED FROM DATA with the estimator that survived the
#         2026-09-22 break-test (execution/spread_estimate.py): at DAILY
#         frequency Corwin-Schultz read a planted 2-bps spread as 93 bps
#         at 3% daily vol and Abdi-Ranaldo read it as zero — both refuted
#         for these names; Roll (1984) on 15-minute closes recovered
#         planted spreads within 0.3 bps. For LIQUID LISTED names Roll
#         still reads return reversal, not bounce (AMD 21.4 bps against a
#         one-tick quoted spread of 0.16), so the POINT is the one-tick
#         spread USD 0.01 / price (a priori, UNRULED) and Roll-15m is the
#         uncertainty BAND; for THIN / OTC names (ADR on OTC, median ADV
#         under 1M shares) Roll-15m is the point and the 15m-vs-1h
#         disagreement the band. Window 2025-09-22..2026-09-22.
#   pass-through fees (NYSE 0.000175 and FINRA 0.00056 x commission),
#   slippage, impact, custody: NOT modelled (stated gaps).
#   Fractional shares: IBKR fills US fractional orders on both plans; the
#   GBP 25 pilot buys 0.04 AMD — the USD 0.35 minimum then dominates
#   (~106 bps a side), the #37 distortion again, disclosed.
US_EQUITY_TIERED_RECORDED = date(2026, 9, 22)
IBKR_US_TIERED_PER_SHARE_USD = 0.0035
IBKR_US_TIERED_MIN_USD = 0.35
IBKR_US_TIERED_MAX_FRAC = 0.01
IBKR_US_VENUE_PER_SHARE_USD = 0.0032
SEC_SECTION_31_BPS = 0.206
FINRA_TAF_PER_SHARE_USD = 0.000195
FINRA_TAF_CAP_USD = 9.79

#: (instrument_id, spread_bps, spread_spread_bps, basis) — the 2026-09-22
#: derivations, pinned by tests/test_cost_registry_us_equity.py.
US_EQUITY_TIERED_SPREADS = (
    ("AMD.US", 0.16, 21.43, "liquid listed: one tick / USD 615.52; band Roll-15m 21.43 (6,534 pairs)"),
    ("CHRW.US", 0.65, 0.65, "liquid listed: one tick / USD 152.84; Roll-15m read 0 (no bounce visible), band = one tick"),
    ("AIQUY.US", 14.91, 1.48, "thin OTC ADR: Roll-15m 14.91 (2,246 pairs); band |Roll-1h 16.39 - 15m|"),
    ("ATEYY.US", 56.00, 4.18, "thin OTC ADR: Roll-15m 56.00 (2,997 pairs); band |Roll-1h 60.18 - 15m|"),
)

_US_EQUITY_STATED_GAPS = (
    "Interim, unmeasured schedule — no live IBKR US-stock fill exists on the "
    "tiered plan. Commission, minimum, maximum and venue fees are IBKR's "
    "published tiered figures AS READ via secondary quotation on 2026-09-22 "
    "(primary page unreachable from the build environment): verify before "
    "the sample trade. SEC Section 31 and FINRA TAF are primary-sourced and "
    "dated.",
    "Spread is an ESTIMATE, not a quote or a fill: one tick a priori for "
    "liquid listed names (Roll-15m recorded as the band), Roll-15m for thin "
    "OTC names; daily-bar estimators (Corwin-Schultz, Abdi-Ranaldo) were "
    "refuted on planted worlds and are not used. Exchange fee tables vary "
    "by tape and order type; the taker figure is chosen a priori.",
    "The USD 0.35 minimum dominates below ~USD 100 of notional (fractional "
    "shares) — the flat-fee distortion of ISUS (ledger SS32) and Kraken #37; "
    "pass-through fees on commission, slippage, market impact and custody "
    "are not modelled (0.0, not measured at zero).",
)


def us_equity_ibkr_tiered(instrument_id: str, spread_bps: float,
                          spread_spread_bps: float, *,
                          version: str = "1",
                          effective_from: Optional[date] = None,
                          effective_to: Optional[date] = None,
                          recorded_at: Optional[date] = None,
                          spread_floor_tick_usd: float = 0.0,
                          extra_gaps: tuple = (),
                          #: `F12` (2026-10-16): a row whose spread POINT is a
                          #: BOUND rather than a measurement names `spread_cost`
                          #: unmeasured; the default is the 2026-09-22 rows' set.
                          unmeasured: tuple = ("slippage", "market_impact"),
                          base_gaps: Optional[tuple] = None,
                          #: `F85` / `CL-711`: which sample statistic the
                          #: point is; "" (UNDECLARED) on every row whose
                          #: point is not a sample statistic.
                          spread_statistic: str = "") -> CostSchedule:
    """One US-listed equity's interim IBKR tiered schedule — see the
    block comment above for componentization and provenance. Registered
    per instrument (the registry applies no class default) so each
    carries its own derived spread and the share price the lookup needs.

    `F81` (2026-10-16): the keyword arguments exist so a LATER version of
    the same instrument's schedule (a quote-measured spread point with a
    live one-tick floor) is built by the same function, with the fee leg
    re-typed nowhere (R-002). Every default reproduces the 2026-09-22 rows
    byte-for-byte; `cell_cost._us_tiered_round_trip_bps` calls the
    positional form and is unchanged. `base_gaps=None` keeps
    `_US_EQUITY_STATED_GAPS`; SPY.US (`F12`) passes its own, since the
    2026-09-22 gaps describe a one-tick point it does not carry."""
    return CostSchedule(
        schedule_id=f"USEQ_{instrument_id.split('.')[0]}_IBKR_TIERED_INTERIM_UNMEASURED",
        version=version,
        venue="ibkr",
        account_class="retail_spot",
        instrument_id=instrument_id,
        liquidity_role="taker",
        effective_from=effective_from or US_EQUITY_TIERED_RECORDED,
        effective_to=effective_to,
        recorded_at=recorded_at or US_EQUITY_TIERED_RECORDED,
        commission_bps=0.0,
        commission_flat_usd=0.0,
        spread_bps=spread_bps,
        spread_spread_bps=spread_spread_bps,
        slippage_bps=0.0,
        slippage_spread_bps=0.0,
        impact_coefficient=0.0,
        transaction_tax_bps=0.0,
        fx_conversion_bps=0.0,
        custody_annual_bps=0.0,
        typical_hold_days=0.0,
        stated_gaps=((_US_EQUITY_STATED_GAPS if base_gaps is None
                      else tuple(base_gaps)) + tuple(extra_gaps)),
        #: spread_cost is NOT listed on the 2026-09-22 rows: Roll-15m is
        #: recorded as their band, measured. Slippage and impact are zero and
        #: never measured. (`F12`: a caller whose point is a bound adds it.)
        unmeasured_uncertainty=tuple(unmeasured),
        asset_class="equity",
        commission_per_share_usd=IBKR_US_TIERED_PER_SHARE_USD,
        commission_min_usd=IBKR_US_TIERED_MIN_USD,
        commission_max_frac=IBKR_US_TIERED_MAX_FRAC,
        venue_per_share_usd=IBKR_US_VENUE_PER_SHARE_USD,
        sell_regulatory_bps=SEC_SECTION_31_BPS,
        sell_regulatory_per_share_usd=FINRA_TAF_PER_SHARE_USD,
        sell_regulatory_cap_usd=FINRA_TAF_CAP_USD,
        spread_floor_tick_usd=spread_floor_tick_usd,
        spread_statistic=spread_statistic,
    )


# ------------------------------------------- `F81` / `CL-281`: the quote point
# The liquid-name POINT above ("one tick ... a priori, UNRULED") is SUPERSEDED
# for AMD.US and CHRW.US by version 2 on 2026-10-16, a measurement CORRECTION
# (R-COST-CORRECTIONS: the spread was never one tick; nothing changed in the
# world on this date). The v1 rows and the tuple above are kept verbatim as the
# record of what was registered, and v1 stays resolvable point-in-time.
#
# PROVENANCE (R1), the measurement: the account's OWN quote sampler
# (`scripts/ibkr_quote_spread.py`) on 2026-09-30, the gateway logged in, every
# US sample graded DELAYED by the venue's field 6509 — this account carries no
# US realtime entitlement, which is a fault of its own (logged this date) and
# not a reason to keep a figure the same record contradicts. The reader is
# `spread_estimate.quote_rth_summary`: delayed stamps shifted back by the
# venue's 15-minute delay, only two-sided samples inside regular hours
# (09:30–16:00 America/New_York) counted, so the 13:31 UTC pre-open run — where
# CHRW's locked 146.67/152.72 read 404 bps — is EXCLUDED by rule, not by eye.
# The statistic charged is the one the pre-registered Monte Carlo in
# `scripts/mc_f81_us_equity_spread_point.py` selected under a criterion fixed
# before it ran (research note §6); the band is the sample's p90 - min, which is
# the act `venue_fee_measure`'s own DRIFT verdict prescribes.
#
# WHAT THIS IS NOT: a realtime measurement (grade stays INTERIM, UNMEASURED by
# realtime quotes), a multi-day figure (one day, 10:26–11:14 ET, three short
# windows for AMD and ONE window of five samples for CHRW), or a claim about
# depth (top of book at 100–900 shares, which suits this estate's notional).
# What closes it: the realtime sampler on a stratified US subset, which needs
# the account's market-data entitlement — the fault row says so.
US_EQUITY_QUOTE_MEASURED_ON = date(2026, 9, 30)
US_EQUITY_QUOTE_RECORDED = date(2026, 10, 16)     # the registry carried it
US_EQUITY_QUOTE_EFFECTIVE = date(2026, 10, 16)    # v1 closes where v2 opens
#: 17 CFR 242.612(b)(2)(i): USD 0.01 for an NMS stock at or above USD 1.00
#: whose time-weighted average quoted spread exceeds USD 0.015 — both names'
#: quoted spreads measure 0.17 to 0.60 USD, far above that line, so the
#: half-penny tier (compliance deferred to November 2026, SEC 2025-130) does
#: not reach them. A per-schedule figure, re-registered by a dated act if it
#: ever does.
US_TICK_USD = 0.01
#: The statistic the pre-registered Monte Carlo selected (gate I6; research
#: note §6) — by its pre-registered FALLBACK: no candidate met all three
#: clauses, because clause (a) needs an upper statistic and clause (c)
#: forbids one once E/Q 0.624 and a narrowing close compress the truth;
#: p90 has the smallest worst-world permissive share (0.33 main, 0.64
#: stress), tied with max and preferred on error. For CHRW (n=5) p90 IS
#: the sample maximum. The registered figures below are that statistic of the committed
#: 2026-09-30 record, `tests/fixtures/ibkr_quote_spreads_us_2026-09-30.jsonl`,
#: and `tests/test_f81_us_equity_spread_point.py` recomputes them from it.
US_EQUITY_QUOTE_STATISTIC = "p90"
#: (instrument_id, spread_bps, spread_spread_bps, basis) — version 2.
US_EQUITY_QUOTE_SPREADS_V2 = (
    ("AMD.US", 9.14, 5.49,
     "delayed RTH quotes 2026-09-30, n=17 in 3 windows 10:26-11:14 ET: "
     "min 3.65, median 7.31, p75 8.95, p90 9.14, max 9.61 bps; band p90-min"),
    ("CHRW.US", 16.11, 4.68,
     "delayed RTH quotes 2026-09-30, n=5 in 1 window 10:26 ET: min 11.43, "
     "median 16.11, p75 16.11, p90 16.11, max 16.11 bps; band p90-min"),
)

_US_EQUITY_QUOTE_GAPS = (
    "SPREAD POINT MEASURED 2026-09-30 from the account's own IBKR quote "
    "snapshots, every sample graded DELAYED (field 6509 'D'): this account has "
    "no US realtime entitlement, so the sampler's own counted statistic is "
    "empty and the figure here is read by spread_estimate.quote_rth_summary "
    "(delayed stamps shifted by 15 minutes, regular hours only, two-sided "
    "only). A delayed NBBO is the NBBO of fifteen minutes earlier, not a "
    "closed-market indicative width; the pre-open run is excluded by rule.",
    "ONE DAY, MID-MORNING. McInish & Wood (1992) measure NYSE spreads higher at "
    "the open and close than in the interior, so an interior window reads "
    "nearer the day's low; between-day variation is unmeasured (one day). The "
    "pre-registered Monte Carlo (gate I6) chose the sample statistic under "
    "exactly those two gaps, and the band is one day's p90 - min, not a "
    "between-day sd.",
    "THE POINT IS THE QUOTED SPREAD; the account's EFFECTIVE spread at IBKR Pro "
    "measured 0.624 of the quoted (Barber, Huang, Jorion, Odean & Schwarz, "
    "SEC comment S7-29-22, Table 1). Charging the full quoted spread per round "
    "trip (ruling R2, G22) is therefore the conservative side for a marketable "
    "order at or below displayed size; it is not a measurement of what a "
    "sweep past the touch pays.",
    "INTERIM, UNMEASURED by realtime quotes: what closes it is the realtime "
    "sampler on a stratified US subset, which needs the account's US "
    "market-data entitlement (fault row logged 2026-10-16).",
)


def us_equity_ibkr_tiered_v2(instrument_id: str, spread_bps: float,
                             spread_spread_bps: float, basis: str) -> CostSchedule:
    """Version 2 of a liquid US name's schedule: the quote-measured POINT with
    a LIVE one-tick floor; the fee leg is the v1 builder's, untouched."""
    return us_equity_ibkr_tiered(
        instrument_id, spread_bps, spread_spread_bps,
        version="2",
        effective_from=US_EQUITY_QUOTE_EFFECTIVE,
        effective_to=None,
        recorded_at=US_EQUITY_QUOTE_RECORDED,
        spread_floor_tick_usd=US_TICK_USD,
        extra_gaps=_US_EQUITY_QUOTE_GAPS + (f"BASIS: {basis}.",),
        spread_statistic=US_EQUITY_QUOTE_STATISTIC)


# ------------------------------------------------ `F12` / addendum 767, option (D)
# Three schedules registered 2026-10-16 so the five fitting arms (CL-45 / CL-51,
# `scripts/mc_fit_arms.py`) can be re-run at REGISTERED costs on all five of
# CL-18's instruments before Hussain chooses the creation loop's pre-registered
# object. Until this act three of the five resolved `CostScheduleAbsent` and
# the arm ranking rested on two instruments 93x apart (addendum 640).
#
# ALL THREE ARE INTERIM, UNMEASURED and PROVISIONAL pending Hussain's confirm —
# the footing the fx crosses were registered on (addenda 266 / 267). Each
# figure's basis is stated here in the same breath (R1). None is a venue quote
# or a fill: the quote sampler needs the gateway login, deferred to the end of
# the cost order by Hussain on 2026-09-23. What closes each: one quote sample
# per name through `scripts/ibkr_quote_spread.py` (the delayed feed suffices
# for SPY — `spread_estimate.quote_rth_summary` reads it, F81).
#
# TWO OF THE THREE SPREADS ARE UPPER BOUNDS, NOT POINTS, and that is said on the
# row. Roll (1984) on 15-minute closes is UNIDENTIFIED on SPY.US over every
# one-year window since 2021 (|z| <= 0.97: the bounce is below the estimator's
# resolution on the most liquid ETF there is) and on the only intraday gold
# series the vendor serves. An unidentified estimate has no point to charge;
# what it has is the largest spread its gamma1 does not reject at the ruled
# one-sided 99% (`spread_estimate.roll_upper_bound_bps`, the gamma-scale form
# of the bound `cell_cost` charges on identified names — addendum 757). The
# daily-bar estimators were tried for gold and REFUTED on planted worlds at
# gold's own volatility (research/R-F12-registered-costs.md §4: EDGE reads
# ~12 bps whether the planted spread is 0, 1, 5 or 15), so no daily figure is
# a measurement of anything. A bound charged as the point is the CONSERVATIVE
# direction — it admits fewer cells and ranks a cost-sensitive arm lower —
# which the fit-arms reading must carry (and does: the sensitivity at the fee
# floor is in the same artifact).
F12_REGISTERED = date(2026, 10, 16)
F12_ROLL_WINDOW = ("2025-10-16", "2026-10-16")       # the registry's own one-year window

# SPY.US / ibkr — the per-share TIERED method of addendum 325, the fee leg
# untouched (`us_equity_ibkr_tiered`). Spread by the registry's path as
# addendum 765 has it: no quote record exists for SPY, so the THIN rule — the
# one-sided 99% upper bound of its own Roll-15m — with the live one-tick floor
# (R-F81-1) beneath it.
#   point 7.11 bps — DERIVED FROM DATA: `roll_upper_bound_bps` over the 6,564
#     15-minute closes of 2025-10-16..2026-10-15 (`tests/fixtures/
#     SPY_US_15m_roll_window.csv`, EODHD intraday, resampled from 5m);
#     UNIDENTIFIED (gamma1 -1.8e-8, se 4.7e-8, z -0.39); raw Roll 2.69.
#   band 5.09 bps — DERIVED FROM DATA: the sd of the same bound over five
#     year-stepped windows (7.11 / 18.71 / 6.35 / 8.86 / 7.79; the 2024-25
#     window carries the April 2025 volatility), the WIDER of G16's two
#     dispersion tests; the raw estimates' sd is 1.96.
#   floor: one tick, USD 0.01 (Rule 612), live at the lookup price — 0.13 bps
#     at the 2026-10-15 close of 771.79.
#   WHAT THIS OVERSTATES: SPY's quoted spread is one tick for most of the
#     regular session in every public venue statistic (grade C, uncited on
#     the row); 7.11 bps is ~55x that. Stated; the bound is what the data
#     allow and a floor published as the point is the defect F81 corrected.
SPY_US_ROLL_UPPER_BPS = 7.11
SPY_US_ROLL_UPPER_BAND_BPS = 5.09
SPY_US_ROLL_RAW_BPS = 2.69
_SPY_US_STATED_GAPS = (
    "Interim, unmeasured schedule — no live IBKR fill and no quote record "
    "exists for SPY.US. Commission, minimum, maximum and venue fees are IBKR's "
    "published tiered figures as the 2026-09-22 rows carry them (as read via "
    "secondary quotation; verify before any order); SEC Section 31 and FINRA "
    "TAF are primary-sourced and dated.",
    "THE SPREAD POINT IS A ONE-SIDED 99% UPPER BOUND, NOT A MEASUREMENT. Roll "
    "(1984) on the estate's own 15-minute closes is UNIDENTIFIED on SPY over "
    "every one-year window since 2021: the bid-ask bounce is below the "
    "estimator's resolution. 7.11 bps is the largest spread the 2025-10-16.."
    "2026-10-15 window does not reject (raw estimate 2.69); the true quoted "
    "spread is, by every public venue statistic, about one tick (0.13 bps at "
    "771.79), so this figure overstates by roughly fifty times, in the "
    "conservative direction. The live one-tick floor beneath it is the only "
    "part that is a true bound from below. What closes it: ONE regular-hours "
    "quote sample through scripts/ibkr_quote_spread.py (the delayed feed is "
    "enough — F81's reader), behind the gateway login deferred 2026-09-23.",
    "RESEARCH-ONLY: config/instrument_universe.yaml screens SPY.US "
    "FAIL-as-fund (a conventional unscreened S&P 500 fund; equivalent "
    "SPUS.US) and compliance/eligibility_registry.py records it as rejected. "
    "This schedule prices SPY as the RESEARCH OBJECT the fitting arms were "
    "measured on (CL-18, CL-45); it makes nothing tradeable, and the screens "
    "still decide. A schedule for the screened equivalent is a separate "
    "registration.",
    "Pass-through fees on commission, slippage, market impact and custody are "
    "not modelled (0.0, not measured at zero); the USD 0.35 minimum dominates "
    "below ~USD 100 of notional.",
)

# EURUSD.FOREX / ibkr — the fx-cross method of addendum 266 as G16 re-measured
# it: Roll on 15-minute closes, point and year-stepped band; IBKR's published
# forex tier for the fee leg — BUT carried on the MINIMUM form (`G37`), because
# IBKR's USD 2.00 is a per-order minimum, not an add. The three crosses still
# carry it as an add (`notional_bps_v1`); that is logged through the fault
# door on 2026-10-16 as its own row and NOT corrected here (a cost act on four
# live paper strategies is not this registration's to take).
#   commission 0.20 bps, min USD 2.00 — PRIMARY: IBKR's published tiered forex
#     commission (<= USD 1bn monthly tier), the same read as 2026-09-11.
#   point 1.40 bps — DERIVED FROM DATA: Roll-15m over the 23,739 closes of
#     2025-10-16..2026-10-16 (`tests/fixtures/EURUSD_FOREX_15m_roll_window.csv`),
#     IDENTIFIED (z -3.26, se 0.21, the se measured to cover). Charged at the
#     POINT, as every fx cross is (G16/G17/G18) — the fx method as assigned —
#     and not at the 99% bound (1.83), which addendum 757 ratified for US
#     equities only. Stated so the asymmetry against SPY is on the row.
#   band 0.57 bps — DERIVED FROM DATA: the sd of the raw Roll over five
#     year-stepped windows (1.40 / 1.27 / 1.03 / 1.92 / 2.45), the wider of
#     G16's two tests (the delta-method se is 0.21).
#   DIRECTION, carried from X21: on CHFZAR, the one cross with both feeds,
#     EODHD Roll-15m read 2.39x wider than IBKR IDEALPRO's realtime quotes.
#     EUR.USD at IDEALPRO quotes a fraction of a basis point in liquid hours,
#     so 1.40 most likely OVERSTATES — the conservative direction. No
#     correction applied; 2.39x is one cross and not a factor.
EURUSD_ROLL15M_BPS = 1.40
EURUSD_ROLL15M_BAND_BPS = 0.57
EURUSD_IBKR_COMMISSION_BPS = 0.20
EURUSD_IBKR_COMMISSION_MIN_USD = 2.00
_EURUSD_STATED_GAPS = (
    "Interim, unmeasured schedule — no live IBKR forex fill exists for EUR.USD "
    "on this account. Commission is IBKR's published tiered forex figure "
    "(primary source, read 2026-09-11 and again 2026-10-16), carried as the "
    "per-order MINIMUM it is (max(USD 2.00, 0.20 bps x notional)) rather than "
    "the add the three crosses still carry; the minimum dominates below ~USD "
    "100k of notional, so the resolved bps understate nothing at small size "
    "and the small-ticket distortion is the flat fee's, disclosed.",
    "SPREAD DERIVED FROM EODHD, NOT FROM IBKR: Roll (1984) on the estate's own "
    "15-minute closes over the year to 2026-10-16, IDENTIFIED, charged at the "
    "point (the fx method of G16/G17/G18), band the sd across year-stepped "
    "windows. On the one cross with both feeds EODHD read 2.39x wider than "
    "IDEALPRO's realtime quotes (X21), so this most likely overstates; no "
    "correction is applied. What closes it: one realtime quote window at "
    "IDEALPRO, behind the gateway login.",
    "slippage and market_impact are not modelled (0.0, not measured at zero); "
    "there is no fx depth feed.",
)

# XAUUSD.FOREX / ibkr — spot (London) gold. The assignment names the fx-cross
# method; the fee leg is NOT forex's, because the primary source for metals is
# IBKR's metals page, and the spread cannot be Roll-15m over a year, because
# the vendor serves no such series. Both deviations are stated, not glossed.
#   commission 1.50 bps, min USD 2.00 — IBKR's published London Gold tier 1
#     (trade value <= USD 500,000: 1.5 bps; 1.0 bps to USD 1m; 0.7 above; the
#     USD 2.00 minimum on tier 1 only), AS READ 2026-10-16 via search
#     excerpts of IBKR's own regional metals pricing pages — the pages return
#     HTTP 403 to this environment, the same gap the US rows recorded on
#     2026-09-22. VERIFY against the account's own pricing page. Tier 1 is
#     registered because every notional this estate trades sits inside it.
#   custody 10 bps a year — IBKR's published London Gold storage, 0.10% p.a.,
#     same read. `typical_hold_days` is 0.0 so it is CARRIED and not CHARGED:
#     the hold is the strategy's, not the schedule's, and no caller passes one.
#   point 6.48 bps — DERIVED FROM DATA, AND A BOUND: `roll_upper_bound_bps`
#     over the ONLY intraday gold series EODHD serves — 427 15-minute closes,
#     2023-01-29..2023-02-03 (`tests/fixtures/XAUUSD_FOREX_15m_roll_window.csv`;
#     a refetch over the vendor's whole 2020-10 .. 2026-10 span returned these
#     same 427 bars and the 1h endpoint served nothing). UNIDENTIFIED (z +1.54:
#     positive autocorrelation, no bounce visible). One stale week; stated.
#   band 0.0 and `spread_cost` UNMEASURED — one window can produce no
#     between-window dispersion, and the registry's convention for a width
#     that is not a measurement is the declared unmeasured set (G08), never a
#     zero that reads as precision.
#   WHY NOT A DAILY ESTIMATOR: EDGE / Corwin-Schultz / Abdi-Ranaldo on gold's
#     daily OHLCV read 6.6..16.7 / 22.9..45.9 / 0..61.8 bps across five years;
#     on planted worlds at gold's measured 1.6% daily volatility EDGE reads a
#     median ~12 bps whether the planted spread is 0, 1, 5 or 15 bps
#     (research note §4). Indistinguishable states: hold, never decide.
XAUUSD_ROLL_UPPER_BPS = 6.48
XAUUSD_IBKR_COMMISSION_BPS = 1.50
XAUUSD_IBKR_COMMISSION_MIN_USD = 2.00
XAUUSD_IBKR_STORAGE_ANNUAL_BPS = 10.0
_XAUUSD_STATED_GAPS = (
    "Interim, unmeasured schedule — no live IBKR metals fill exists on this "
    "account. Commission (1.5 bps, USD 2.00 minimum, London Gold tier 1 <= "
    "USD 500k) and storage (0.10% a year) are IBKR's published metals figures "
    "AS READ 2026-10-16 via search excerpts of its own regional pricing pages, "
    "which return HTTP 403 to this environment: verify before any order. "
    "Storage is carried on the row and charged by nothing, because no caller "
    "passes a hold.",
    "THE SPREAD POINT IS A ONE-SIDED 99% UPPER BOUND ON ONE STALE WEEK, NOT A "
    "MEASUREMENT. The vendor serves exactly 427 15-minute closes of gold "
    "(2023-01-29..2023-02-03) and no hourly bars; Roll is UNIDENTIFIED on "
    "them (z +1.54) and 6.48 bps is the largest spread that week does not "
    "reject. Every daily-bar estimator was refuted on planted worlds at "
    "gold's own volatility (EDGE ~12 bps whether the truth is 0 or 15). "
    "What closes it: one realtime quote window for XAUUSD at IBKR, behind "
    "the gateway login deferred 2026-09-23.",
    "THE INSTRUMENT PRICED IS THE RESEARCH OBJECT, NOT THE TRADE ROUTE. "
    "config/instrument_universe.yaml screens XAUUSD.FOREX PASS-physical-route "
    "with trade_via GLD.US / SGLN.L / PHYS.US: the account would hold an "
    "exchange-traded physical-gold product, each a separate per-share or LSE "
    "registration, not spot gold; and IBKR's London Gold is unallocated "
    "metal, whose standing under the physical-route screen is the screen's "
    "to say, not this registry's. This row prices the series the fitting "
    "arms were measured on.",
    "asset_class is declared COMMODITY (the universe's own word), not fx: the "
    "vendor suffix is a spelling. Declared so that spot gold cannot become "
    "the fx class's widest open cross (testing/asset_access.py), and so that "
    "paper's class fallback, which has no commodity entry, BLOCKS rather than "
    "charges a currency's fee. The suffix parse (testing/asset_access.py "
    "class_from_suffix) read all four of the universe's metals fx until this "
    "act; it now reads ISO 4217's metal codes XAU/XAG/XPT/XPD as commodity, "
    "so the two classifiers agree on this row (fault CL-301, logged the same "
    "day; its universe-read design and the commodity class cost stay open).",
    "slippage and market_impact are not modelled (0.0, not measured at zero).",
)


# ─────────────────────────────────── non-US listed equities (F82 / CL-282)
#
# IBKR's PUBLISHED TIERED commission per exchange, and the statutory levies and
# taxes each market charges, for the creation loop's DERIVED interim of an
# UNREGISTERED non-US equity (`research/cell_cost.derive_non_us_equity`). DATA
# ONLY: no schedule is registered from it, so it moves no lookup and no pin. It
# lives HERE so that the day a non-US name is registered, its schedule reads
# these figures instead of re-typing them (R-002).
#
# R1, PROVENANCE, per row in `source`, with the grade:
#   * every commission figure was READ FROM IBKR'S OWN PAGE on 2026-10-20
#     (R-CL282-1, RATIFIED by Hussain, ledger addendum 821): the European and
#     Asia-Pacific stock commission pages, the Tiered column at the lowest
#     volume tier, saved with their sha256 under
#     `artifacts/f82_non_us_equity_cost_2026-10-19/ibkr_pricing_2026-10-20/`,
#     so each row is grade-A primary and carries `verify=False`. (Until that
#     date each was a SECONDARY quotation, grade-secondary, `verify=True`,
#     because the IBKR host returned HTTP 403 to the fetch tool on 2026-10-19;
#     curl with a browser User-Agent reads it. Every figure matched.);
#   * LSE is the exception: its commission IS the registry's own MEASURED ISUS
#     v3 figure (IBKR's what-if at eight sizes, `G37`, ratified 2026-10-05),
#     read from the constants, not re-typed;
#   * taxes are statutory and cited to the authority's own instrument in
#     `research/R-F82-non-us-equity-cost.md` section 2.
#
# THE SPLIT THE DERIVATION RELIES ON: `levies_bps_side` are charged on EVERY
# trade on the exchange (they enter the FLOOR, a true lower bound); each
# `conditional` tax depends on what the security IS (an ETF, a REIT unit, a
# foreign issuer, a small cap is exempt), which no store records per instrument,
# so it enters the CHARGE - the conservative inclusion - with its condition
# stated, and never the floor.
#
# Omitted, all NON-NEGATIVE, so the floor stays a lower bound: exchange and
# clearing fees IBKR passes through on its tiered plan, settlement fees, and the
# tick (no per-exchange tick table is held). Each is a stated gap.
#
# Also omitted, in the OVER-charging direction: the page's FIXED per-order
# MAXIMUM on the tiered plan - "Maximum per order (shares) EUR 29.00" for
# Amsterdam, Paris and Xetra, "CHF 49.00" for Switzerland. `max_frac` holds a
# fraction of trade value only, so it cannot carry a fixed cap. At 5 bps the
# caps bind only above about EUR 58,000 and CHF 98,000 an order, never at the
# creation notional; a schedule registered at such a size must carry them.
# A stated gap (R-CL282-1, addendum 821).


@dataclass(frozen=True)
class NonUsEquityFees:
    exchange: str            #: the vendor suffix (`0005.HK` -> "HK")
    currency: str            #: the listing currency
    rate_bps: float          #: tiered commission, a side, of trade value
    min_local: float         #: per-order minimum, listing currency (0 = none)
    per_share_local: float   #: per-share commission (Canada), else 0.0
    max_frac: float          #: maximum, fraction of trade value (0 = none)
    levies_bps_side: float   #: charged on EVERY trade, each side
    conditional: tuple       #: (name, bps, side "BUY" | "SELL" | "BOTH", condition)
    source: str
    verify: bool = True


_IBKR_TIERED_PRIMARY = (
    "IBKR tiered commission READ FROM IBKR'S OWN PAGE (www.interactivebrokers"
    ".com/en/pricing/commissions-stocks-europe.php and -asia-pacific.php, "
    "2026-10-20T09:17Z, the Tiered column at the lowest volume tier; saved "
    "with sha256 under artifacts/f82_non_us_equity_cost_2026-10-19/"
    "ibkr_pricing_2026-10-20/); grade-A primary, R-CL282-1 ratified "
    "(addendum 821)")

_FIXED_CAP_GAP = (
    "; STATED GAP: the page's fixed tiered per-order maximum ({cap}) is not "
    "carried - max_frac holds a fraction only - so an order above about "
    "{bind} is over-charged, never at the creation notional")

NON_US_EQUITY_TIERED = {
    "HK": NonUsEquityFees(
        "HK", "HKD", 5.0, 18.0, 0.0, 0.0,
        #: HKEX trading fee 0.00565% + SFC levy 0.0027% + AFRC levy 0.00015%,
        #: each side, on every trade (ETFs included).
        0.565 + 0.27 + 0.015,
        (("HK stamp duty", 10.0, "BOTH",
          "a share; exchange-traded funds are exempt"),),
        _IBKR_TIERED_PRIMARY + "; levies and stamp duty: HKEX, SFC and IRD "
        "schedules (research note section 2)",
        verify=False),
    "TO": NonUsEquityFees(
        "TO", "CAD", 0.0, 1.00, 0.008, 0.005, 0.0, (),
        _IBKR_TIERED_PRIMARY + "; CAD 0.008 a share, minimum CAD 1.00, "
        "maximum 0.5% of trade value",
        verify=False),
    "TSE": NonUsEquityFees(
        "TSE", "JPY", 5.0, 80.0, 0.0, 0.0, 0.0, (), _IBKR_TIERED_PRIMARY,
        verify=False),
    "KO": NonUsEquityFees(
        "KO", "KRW", 6.0, 4000.0, 0.0, 0.0, 0.0,
        (("Korea securities transaction tax (STT 0.05% + rural special tax "
          "0.15%, 2026)", 20.0, "SELL",
          "a listed share; exchange-traded funds are exempt"),),
        _IBKR_TIERED_PRIMARY + "; STT: the 2026 KOSPI rate as reported "
        "(KOSDAQ reads the same 0.20%)",
        verify=False),
    "AU": NonUsEquityFees(
        "AU", "AUD", 8.0, 5.00, 0.0, 0.0, 0.0, (), _IBKR_TIERED_PRIMARY,
        verify=False),
    "SG": NonUsEquityFees(
        "SG", "SGD", 8.0, 2.50, 0.0, 0.0, 0.0, (), _IBKR_TIERED_PRIMARY,
        verify=False),
    "LSE": NonUsEquityFees(
        "LSE", "GBP", ISUS_MEASURED_BPS, ISUS_MEASURED_MIN, 0.0, 0.0, 0.0,
        (("UK stamp duty reserve tax", 50.0, "BUY",
          "a UK-incorporated share; ETFs and non-UK issuers are exempt"),),
        "the registry's own MEASURED ISUS v3 commission (IBKR what-if at eight "
        "sizes, G37, ratified 2026-10-05) - the same LSE tier; SDRT: HMRC",
        verify=False),
    "AS": NonUsEquityFees(
        "AS", "EUR", 5.0, 1.25, 0.0, 0.0, 0.0, (),
        _IBKR_TIERED_PRIMARY + _FIXED_CAP_GAP.format(
            cap="EUR 29.00", bind="EUR 58,000"),
        verify=False),
    "PA": NonUsEquityFees(
        "PA", "EUR", 5.0, 1.25, 0.0, 0.0, 0.0,
        (("French financial transaction tax", 40.0, "BUY",
          "a French issuer above EUR 1bn market capitalisation"),),
        _IBKR_TIERED_PRIMARY + "; FTT: 0.4% from 2025-04-01 (Loi de "
        "finances 2025)" + _FIXED_CAP_GAP.format(
            cap="EUR 29.00", bind="EUR 58,000"),
        verify=False),
    "XETRA": NonUsEquityFees(
        "XETRA", "EUR", 5.0, 1.25, 0.0, 0.0, 0.0, (),
        _IBKR_TIERED_PRIMARY + _FIXED_CAP_GAP.format(
            cap="EUR 29.00", bind="EUR 58,000"),
        verify=False),
    "CO": NonUsEquityFees(
        "CO", "DKK", 5.0, 10.0, 0.0, 0.0, 0.0, (), _IBKR_TIERED_PRIMARY,
        verify=False),
    #: SIX: the rate as for Europe. The CHF 1.50 minimum was CHOSEN A PRIORI
    #: on 2026-10-19 (not found then) and READ on IBKR's page on 2026-10-20 as
    #: "Minimum per order (shares) CHF 1.50": the a-priori figure was the
    #: published one. Swiss transfer stamp duty is a declared gap (whether it
    #: falls on this account's route was not established).
    "SW": NonUsEquityFees(
        "SW", "CHF", 5.0, 1.50, 0.0, 0.0, 0.0, (),
        _IBKR_TIERED_PRIMARY + _FIXED_CAP_GAP.format(
            cap="CHF 49.00", bind="CHF 98,000"),
        verify=False),
}


def spy_us_ibkr_tiered_interim() -> CostSchedule:
    """SPY.US v1 (`F12`): the US builder's fee leg, a bound for a point, a
    live tick floor, and `spread_cost` named unmeasured."""
    return us_equity_ibkr_tiered(
        "SPY.US", SPY_US_ROLL_UPPER_BPS, SPY_US_ROLL_UPPER_BAND_BPS,
        version="1", effective_from=F12_REGISTERED, recorded_at=F12_REGISTERED,
        spread_floor_tick_usd=US_TICK_USD,
        unmeasured=("spread_cost", "slippage", "market_impact"),
        base_gaps=_SPY_US_STATED_GAPS,
        extra_gaps=(f"BASIS: Roll-15m one-sided 99% upper bound, window "
                    f"{F12_ROLL_WINDOW[0]}..{F12_ROLL_WINDOW[1]}, 6,564 closes, "
                    f"UNIDENTIFIED, raw {SPY_US_ROLL_RAW_BPS} bps; band the sd of "
                    "the bound over five year-stepped windows.",))


def eurusd_ibkr_interim() -> CostSchedule:
    """EURUSD.FOREX v1 (`F12`): the fx builder on the MINIMUM fee form."""
    return fx_cross_ibkr_interim(
        "EURUSD.FOREX", EURUSD_ROLL15M_BPS, version="1",
        effective_from=F12_REGISTERED, recorded_at=F12_REGISTERED,
        spread_band_bps=EURUSD_ROLL15M_BAND_BPS,
        commission_bps=EURUSD_IBKR_COMMISSION_BPS, commission_flat_usd=0.0,
        commission_min_usd=EURUSD_IBKR_COMMISSION_MIN_USD,
        # the spread is Roll-15m IDENTIFIED with a measured band, so it leaves
        # the unmeasured set as MXNZAR v2's did; slippage and impact stay
        unmeasured=("slippage", "market_impact"),
        base_gaps=_EURUSD_STATED_GAPS,
        extra_gaps=(f"BASIS: Roll-15m point, window {F12_ROLL_WINDOW[0]}.."
                    f"{F12_ROLL_WINDOW[1]}, 23,739 closes, IDENTIFIED z -3.26; "
                    "band the sd of the raw estimate over five year-stepped "
                    "windows.",))


def xauusd_ibkr_interim() -> CostSchedule:
    """XAUUSD.FOREX v1 (`F12`): spot gold on the fx builder's notional form —
    metals tier for the fee, storage carried, a one-week bound for a point,
    class COMMODITY."""
    return fx_cross_ibkr_interim(
        "XAUUSD.FOREX", XAUUSD_ROLL_UPPER_BPS, version="1",
        effective_from=F12_REGISTERED, recorded_at=F12_REGISTERED,
        spread_band_bps=0.0,
        commission_bps=XAUUSD_IBKR_COMMISSION_BPS, commission_flat_usd=0.0,
        commission_min_usd=XAUUSD_IBKR_COMMISSION_MIN_USD,
        custody_annual_bps=XAUUSD_IBKR_STORAGE_ANNUAL_BPS,
        asset_class="commodity",
        schedule_id="METAL_XAUUSD_IBKR_INTERIM_UNMEASURED",
        unmeasured=("spread_cost", "slippage", "market_impact"),
        base_gaps=_XAUUSD_STATED_GAPS,
        extra_gaps=("BASIS: Roll-15m one-sided 99% upper bound over the only "
                    "427 15-minute closes the vendor serves (2023-01-29.."
                    "2023-02-03), UNIDENTIFIED z +1.54; no band exists.",))


#: The F12 rows in registration order, for the conformance guard and the
#: fit-arms lookup. (instrument_id, builder).
F12_SCHEDULES = (
    ("SPY.US", spy_us_ibkr_tiered_interim),
    ("EURUSD.FOREX", eurusd_ibkr_interim),
    ("XAUUSD.FOREX", xauusd_ibkr_interim),
)


# ------------------------------------- `F128` / `CL-504`: five T2 registrations
# R-CL504-1 (ledger addendum 1044, Hussain: "yes", option B): the instruments
# of five creation strategies that T2 refused for want of a schedule
# (S-BG-14325 MCK.US, S-BG-15164 PSO.US, S-BG-8878 ABBN.SW, S-BG-12567
# DPLM.LSE, S-BG-10385 009150.KO), registered on F12's footing (addendum 772):
# interim, UNMEASURED, PROVISIONAL pending a quote. Korea's sell-side tax is
# representable since `sell_transaction_tax_bps` (this act), so all five are
# registered together, as (ii) allows. Research, sources graded, and the Monte
# Carlo: `research/R-CL504-unpriced-t2-registrations.md`.
#
# PROVENANCE (R1), per component:
#   spread POINT — DERIVED FROM DATA: `spread_estimate.roll_upper_bound_bps`,
#     the one-sided 99% upper bound, on each name's own 15-minute closes over
#     `CL504_ROLL_WINDOW` (committed as `tests/fixtures/<STEM>_15m_roll_window
#     .csv`). Roll is UNIDENTIFIED on all five, so the point is a BOUND and not a
#     measurement, as SPY's and gold's are.
#   band — DERIVED FROM DATA: the sample sd of the same bound over five
#     year-stepped one-year windows ending 2026-11-03 (F12's wider test).
#   fee legs — PRIMARY: IBKR's published tiers already in this module and
#     never re-typed. The US per-share constants of 2026-09-22 with the live
#     one-tick floor (`US_TICK_USD`, Rule 612); `NON_US_EQUITY_TIERED` for SW,
#     LSE and KO (rate and minimum, R-CL282-1 ratified, addendum 821).
#   minimum, in USD — `commission_min_usd` is USD-named and `price()` takes
#     `size_usd`, so each listing-currency minimum is converted and ROUNDED UP:
#     CHF 1.50 at CHFUSD 1.2184 and GBP 1.00 at GBPUSD 1.34145 (DERIVED FROM
#     DATA: the estate's cached daily closes of 2026-11-03), giving USD 1.85 and
#     USD 1.35. KRW 4,000 at 1,400 KRW per USD gives USD 2.90. That rate is
#     CHOSEN A PRIORI: no KRW series is cached and no primary close for the
#     date was found. 1,400 is stronger for the won than every close reported
#     for Nov 2025 to Jun 2026 (1,443 to 1,525, grade C press reports), so the
#     USD minimum is overstated, not understated. A minimum moves only the
#     at-notional term, never the dial's rate (`testing/cost_dial.py`).
#   taxes — PRIMARY statute, read from the table's own `conditional` entries:
#     UK SDRT 50 bps on the DPLM buy (Diploma PLC is incorporated in England
#     and Wales, so the condition holds); Korea STT + rural special tax 20 bps
#     on the 009150 sell (a listed common share, not an ETF, so the condition
#     holds; 0.20% from 2026-01-01, PwC Worldwide Tax Summaries, last reviewed
#     2026-06-04). Swiss transfer stamp duty: a stated gap, as F82 left it.
CL504_REGISTERED = date(2026, 11, 4)
CL504_ROLL_WINDOW = ("2025-11-03", "2026-11-03")      # end exclusive
#: DERIVED FROM DATA (own simulation, grade D): `scripts/mc_cl504_bound_coverage.py`,
#: 2026-11-04, seed 20261104, 1,000 reps a gated cell. The within-session autocorrelations
#: and the momentum-allowed ceilings are derived from the committed fixtures and
#: pinned in `tests/test_cost_registry_cl504.py`.
CL504_COVERAGE_GAP = (
    "BOUND COVERAGE, MEASURED (scripts/mc_cl504_bound_coverage.py, worlds "
    "calibrated to each name's own 15m and overnight volatility): where "
    "15-minute momentum is zero or negative, the bound covers the true spread "
    "in at least 98.7% of worlds. At +0.02 momentum coverage is 0.92 to 0.97, so "
    "there it can sit below the true spread about one time in seventeen; at "
    "+0.05 it is 0.43 to 0.83. +0.02 IS NOT EXCLUDED: US mid-quote studies read this horizon "
    "negative, but the five names' own within-session readings are near zero "
    "within noise (DPLM.LSE alone is significantly negative). THE SIZE OF THAT "
    "MISS is small: allowing +0.02 raises the ceiling by 0.8 to 1.7 bps, 5.05 "
    "on 009150.KO. Not charged; the ruled figure is the plain bound.")
#: (instrument_id, bound, band, raw Roll, closes, z) — the committed windows.
CL504_ROLL_BOUNDS = (
    ("MCK.US", 18.93, 2.97, 9.38, 6582, -0.76),
    ("PSO.US", 18.86, 4.62, 11.96, 6491, -1.57),
    ("ABBN.SW", 12.22, 5.42, 0.0, 8399, 0.37),
    ("DPLM.LSE", 23.28, 4.91, 12.91, 8397, -1.03),
    ("009150.KO", 52.99, 13.46, 0.0, 5881, 0.23),
)
CL504_MIN_USD = {"SW": 1.85, "LSE": 1.35, "KO": 2.90}

_CL504_COMMON_GAPS = (
    "Interim, unmeasured schedule — no IBKR fill and no quote record exists "
    "for this instrument. The fee leg is IBKR's published tier as this module "
    "already carries it; verify before any order.",
    "THE SPREAD POINT IS A ONE-SIDED 99% UPPER BOUND, NOT A MEASUREMENT. Roll "
    "(1984) on the estate's own 15-minute closes is UNIDENTIFIED over "
    f"{CL504_ROLL_WINDOW[0]}..{CL504_ROLL_WINDOW[1]}: the bounce is below what "
    "15-minute returns can resolve at this volatility, so the figure is the "
    "largest spread the window does not reject and it overstates a quoted "
    "spread, in the conservative direction. What closes it: ONE regular-hours "
    "quote sample through scripts/ibkr_quote_spread.py, behind the gateway "
    "login deferred 2026-09-23.",
    CL504_COVERAGE_GAP,
    "Exchange and clearing pass-through fees, slippage, market impact and "
    "custody are not modelled (0.0, not measured at zero).",
)


def _cl504_bound(inst: str) -> tuple:
    return next(r for r in CL504_ROLL_BOUNDS if r[0] == inst)


def _cl504_basis(inst: str) -> str:
    _i, bound, _band, raw, n, z = _cl504_bound(inst)
    return (f"BASIS: Roll-15m one-sided 99% upper bound {bound} bps, window "
            f"{CL504_ROLL_WINDOW[0]}..{CL504_ROLL_WINDOW[1]}, {n:,} closes, "
            f"UNIDENTIFIED z {z:+.2f}, raw {raw} bps; band the sample sd of the "
            "bound over five year-stepped windows.")


def cl504_us_ibkr_interim(inst: str, extra_gaps: tuple = ()) -> CostSchedule:
    """A US-listed name of R-CL504-1: the US builder's fee leg (per share, SEC
    and FINRA on the sale), the bound for a point, a live one-tick floor."""
    _i, bound, band, _raw, _n, _z = _cl504_bound(inst)
    return us_equity_ibkr_tiered(
        inst, bound, band, version="1",
        effective_from=CL504_REGISTERED, recorded_at=CL504_REGISTERED,
        spread_floor_tick_usd=US_TICK_USD,
        unmeasured=("spread_cost", "slippage", "market_impact"),
        base_gaps=_CL504_COMMON_GAPS,
        extra_gaps=(_cl504_basis(inst),) + tuple(extra_gaps))


def cl504_non_us_ibkr_interim(inst: str, exchange: str,
                              extra_gaps: tuple = ()) -> CostSchedule:
    """A non-US name of R-CL504-1 on the notional-with-minimum form (`G37`),
    its rate from `NON_US_EQUITY_TIERED` and its taxes from that row's own
    `conditional` entries, never re-typed (R-002)."""
    _i, bound, band, _raw, _n, _z = _cl504_bound(inst)
    fees = NON_US_EQUITY_TIERED[exchange]
    if fees.per_share_local or fees.max_frac or fees.levies_bps_side:
        raise CostRegistryMisuse(
            f"{inst}: {exchange} carries a per-share rate, a maximum or a levy, "
            "which the notional-with-minimum form does not read")
    buy_tax = sum(bps for _n2, bps, side, _c in fees.conditional if side in ("BUY", "BOTH"))
    sell_tax = sum(bps for _n2, bps, side, _c in fees.conditional if side in ("SELL", "BOTH"))
    return CostSchedule(
        schedule_id=f"EQ_{inst.split('.')[0]}_{exchange}_IBKR_TIERED_INTERIM_UNMEASURED",
        version="1",
        venue="ibkr",
        account_class="retail_spot",
        instrument_id=inst,
        liquidity_role="taker",
        effective_from=CL504_REGISTERED,
        effective_to=None,
        recorded_at=CL504_REGISTERED,
        commission_bps=fees.rate_bps,
        commission_flat_usd=0.0,
        spread_bps=bound,
        spread_spread_bps=band,
        slippage_bps=0.0,
        slippage_spread_bps=0.0,
        impact_coefficient=0.0,
        transaction_tax_bps=buy_tax,
        fx_conversion_bps=0.0,
        custody_annual_bps=0.0,
        typical_hold_days=0.0,
        stated_gaps=_CL504_COMMON_GAPS + (
            _cl504_basis(inst),
            f"FEE LEG: {fees.source}. The {fees.currency} {fees.min_local:,g} "
            f"per-order minimum is carried as USD {CL504_MIN_USD[exchange]:.2f}, "
            "a FLOOR, converted and rounded up (see the block comment); it "
            "moves with the exchange rate and is exact only on the derivation "
            "day.") + tuple(extra_gaps),
        unmeasured_uncertainty=("spread_cost", "slippage", "market_impact"),
        asset_class="equity",
        commission_min_usd=CL504_MIN_USD[exchange],
        sell_transaction_tax_bps=sell_tax,
    )


def mck_us_ibkr_interim() -> CostSchedule:
    return cl504_us_ibkr_interim("MCK.US")


def pso_us_ibkr_interim() -> CostSchedule:
    return cl504_us_ibkr_interim("PSO.US", extra_gaps=(
        "AMERICAN DEPOSITARY SHARES (one Pearson plc share each, JPMorgan Chase "
        "Bank as depositary): the deposit agreement (SEC Form F-6, exhibit "
        "99(a), 2024) lets the depositary charge holders up to USD 0.05 per ADS "
        "a calendar year and up to USD 0.05 per ADS per cash distribution. A "
        "HOLDING cost, not a trade cost, and NOT charged here: at USD 17.31 the "
        "annual fee alone is up to about 29 bps a year of a held position.",))


def abbn_sw_ibkr_interim() -> CostSchedule:
    return cl504_non_us_ibkr_interim("ABBN.SW", "SW", extra_gaps=(
        "SWISS TRANSFER STAMP DUTY is not charged: it falls on a trade through "
        "a Swiss securities dealer, and whether one stands on this account's "
        "route was not established (F82's declared gap, unchanged). Secondary "
        "sources say IBKR charges none because it is not a Swiss dealer (grade "
        "C, not relied on). If it applies, the domestic half-rate is 7.5 bps a "
        "side.",))


def dplm_lse_ibkr_interim() -> CostSchedule:
    return cl504_non_us_ibkr_interim("DPLM.LSE", "LSE", extra_gaps=(
        "UK SDRT 50 bps is charged on the BUY: Diploma PLC is a UK-incorporated "
        "company, the table's condition.",))


def kr_009150_ibkr_interim() -> CostSchedule:
    return cl504_non_us_ibkr_interim("009150.KO", "KO", extra_gaps=(
        "KOREA STT + RURAL SPECIAL TAX 20 bps is charged on the SELL "
        "(`sell_transaction_tax_bps`): 0.05% securities transaction tax plus "
        "0.15% special tax for rural development on a KOSPI share sold on or "
        "after 2026-01-01 (PwC Worldwide Tax Summaries, Korea, last reviewed "
        "2026-06-04). Samsung Electro-Mechanics common stock is not an ETF, "
        "the table's condition. Whether a foreign holder is exempt was not "
        "established; the conservative inclusion stands.",))


#: The R-CL504-1 rows in registration order. (instrument_id, builder).
CL504_SCHEDULES = (
    ("MCK.US", mck_us_ibkr_interim),
    ("PSO.US", pso_us_ibkr_interim),
    ("ABBN.SW", abbn_sw_ibkr_interim),
    ("DPLM.LSE", dplm_lse_ibkr_interim),
    ("009150.KO", kr_009150_ibkr_interim),
)


# ---------------------------------------------- `F128` / `CL-694` (2026-11-16)
# THE 32 HOLD-ROUTE INSTRUMENTS T2 REFUSED, registered as R-CL694-1 ruled
# (Hussain, "yes", 2026-11-16; ledger note "CL-694 RULED", addendum 1250), on
# R-CL504-1's footing (addendum 1044). Research and derivation:
# `research/R-CL694-hold-route-registrations.md`, `research/R-CL694-derive.py`.
#
# PROVENANCE (R1), in the same breath as each figure:
#   * spread point: DERIVED FROM DATA, the one-sided 99% Roll-15m upper bound
#     (`spread_estimate.roll_upper_bound_bps`) of the name's own 15-minute
#     closes over CL694_ROLL_WINDOW, frozen as `tests/fixtures/
#     <STEM>_15m_roll_window.csv`. Two classes R-CL504-1 did not meet, ruled:
#     the 7 IDENTIFIED names are charged the BOUND, not the raw point, which is
#     stated on the row; FAST.US's window reads CONTRADICTED (z +2.08, "bound"
#     4.98, shrunk by momentum, the measured failure case of R-CL504 section 4)
#     and is charged 19.72, the largest 15m bound of its five year-stepped
#     windows (CHOSEN A PRIORI, ruled), the 2021-11-16..2022-11-16 window frozen
#     as `FAST_US_15m_roll_window_2022.csv`.
#   * band: DERIVED FROM DATA, the sample sd of the bound over five
#     year-stepped windows (COR.US: four).
#   * fee legs and taxes: `NON_US_EQUITY_TIERED` and the US constants, never
#     re-typed (R-002).
#   * USD minimums: the listing minimum converted and ROUNDED UP: AUD 5.00 at
#     the cached AUDUSD 0.67787 (2026-11-15); EUR 1.25 at the cached EURUSD
#     1.10216 (2026-11-14); KRW 4,000 at KRW 1,400 (CHOSEN A PRIORI, CL-504's);
#     HKD 18 at HKD 7.75 (CHOSEN A PRIORI, the strong edge of the HKMA's
#     7.75-7.85 band; no HKDUSD cache exists); CAD 1.00 at the cached CADUSD
#     0.7006 (2026-11-16).
CL694_REGISTERED = date(2026, 11, 16)
CL694_ROLL_WINDOW = ("2025-11-16", "2026-11-16")      # end exclusive
FAST_US_REGISTERED_BPS = 19.72
#: (instrument_id, charged point, band, raw Roll or None, closes, z, verdict).
CL694_ROLL_BOUNDS = (
    ("005930.KO", 49.52, 13.03, None, 6003, -1.5, "UNIDENTIFIED"),
    ("1308.HK", 36.87, 6.17, 29.53, 5342, -4.16, "IDENTIFIED"),
    ("AAPL.US", 13.07, 5.18, None, 6458, 0.14, "UNIDENTIFIED"),
    ("ADI.US", 27.47, 9.6, 18.85, 6458, -2.07, "IDENTIFIED"),
    ("AI.PA", 13.0, 1.14, None, 8846, -1.55, "UNIDENTIFIED"),
    ("ASML.AS", 20.75, 6.37, None, 8847, -1.11, "UNIDENTIFIED"),
    ("AVGO.US", 28.6, 10.21, None, 6476, -0.66, "UNIDENTIFIED"),
    ("AZO.US", 19.39, 3.63, None, 6459, -0.6, "UNIDENTIFIED"),
    ("BHP.AU", 11.34, 3.46, None, 6023, 0.63, "UNIDENTIFIED"),
    ("CAH.US", 26.7, 9.26, None, 6459, -1.34, "UNIDENTIFIED"),
    ("CAT.US", 29.14, 6.47, None, 6476, -0.82, "UNIDENTIFIED"),
    ("COR.US", 21.26, 4.77, None, 6459, 0.5, "UNIDENTIFIED"),
    ("COST.US", 11.61, 4.68, None, 6458, -0.25, "UNIDENTIFIED"),
    ("CTAS.US", 15.72, 12.72, None, 6458, -0.05, "UNIDENTIFIED"),
    ("DE.US", 11.87, 6.3, None, 6459, 1.01, "UNIDENTIFIED"),
    ("DOL.TO", 18.06, 3.18, 12.18, 6486, -1.94, "IDENTIFIED"),
    ("EXPD.US", 18.85, 2.37, None, 6476, 1.14, "UNIDENTIFIED"),
    ("FAST.US", FAST_US_REGISTERED_BPS, 5.68, None, 6476, 2.08, "CONTRADICTED"),
    ("GWW.US", 16.52, 4.75, None, 6407, -1.3, "UNIDENTIFIED"),
    ("IMO.TO", 22.13, 2.87, 14.83, 6468, -1.9, "IDENTIFIED"),
    ("LIN.US", 10.64, 2.98, None, 6458, -0.51, "UNIDENTIFIED"),
    ("LRCX.US", 51.15, 19.16, 35.11, 6458, -2.07, "IDENTIFIED"),
    ("MSFT.US", 12.52, 3.73, None, 6476, 1.03, "UNIDENTIFIED"),
    ("ORLY.US", 14.81, 7.27, None, 6478, 0.12, "UNIDENTIFIED"),
    ("PME.AU", 44.8, 12.42, 29.22, 6035, -1.72, "IDENTIFIED"),
    ("RSG.US", 13.65, 1.8, None, 6461, -0.43, "UNIDENTIFIED"),
    ("SCCO.US", 26.66, 3.59, None, 6478, 0.61, "UNIDENTIFIED"),
    ("STN.TO", 25.86, 4.73, 18.12, 6352, -2.24, "IDENTIFIED"),
    ("TIH.TO", 24.16, 5.31, None, 6022, -0.74, "UNIDENTIFIED"),
    ("TJX.US", 12.55, 3.64, None, 6459, -0.75, "UNIDENTIFIED"),
    ("TT.US", 14.86, 6.47, None, 6434, 0.56, "UNIDENTIFIED"),
    ("WM.US", 13.24, 2.37, None, 6435, -0.22, "UNIDENTIFIED"),
)
CL694_MIN_USD = {"AU": 3.39, "PA": 1.38, "AS": 1.38, "KO": 2.90, "HK": 2.33,
                 "TO": 0.71}

_CL694_COMMON_GAPS = (
    "Interim, unmeasured schedule — no IBKR fill and no quote record exists "
    "for this instrument. Registered by R-CL694-1 (a hold-route pass T2 "
    "refused for want of a schedule). The fee leg is IBKR's published tier as "
    "this module already carries it; verify before any order.",
    "THE SPREAD POINT IS A ONE-SIDED 99% UPPER BOUND, NOT A MEASUREMENT: Roll "
    f"(1984) on the estate's own 15-minute closes over {CL694_ROLL_WINDOW[0]}.."
    f"{CL694_ROLL_WINDOW[1]}, the largest spread the window does not reject. "
    "On a liquid large cap it likely overstates the quoted spread several-fold "
    "(the conservative direction). What closes it: ONE regular-hours quote "
    "sample through scripts/ibkr_quote_spread.py, behind the gateway login "
    "deferred 2026-09-23.",
    CL504_COVERAGE_GAP,
    "A HOLD PASS ROW CARRIES NO f28 BLOCK, so T2's cost margin for this "
    "strategy reads a gap, not a zero (CL-503's reach).",
    "Exchange and clearing pass-through fees, slippage, market impact and "
    "custody are not modelled (0.0, not measured at zero).",
)


def _cl694_bound(inst: str) -> tuple:
    return next(r for r in CL694_ROLL_BOUNDS if r[0] == inst)


def _cl694_basis(inst: str) -> str:
    _i, point, _band, raw, n, z, verdict = _cl694_bound(inst)
    if verdict == "CONTRADICTED":
        return (f"BASIS: FAST.US's window ({n:,} closes) reads CONTRADICTED, z "
                f"{z:+.2f}: lag-1 covariance significantly POSITIVE, so its "
                "plain bound 4.98 bps is shrunk by momentum and is not a bound. "
                f"Charged {point} bps, the largest 15m bound of its five "
                "year-stepped windows (2021-11-16..2022-11-16; the others read "
                "9.15, 12.65, 15.53), chosen a priori and ruled (R-CL694-1).")
    head = (f"BASIS: Roll-15m one-sided 99% upper bound {point} bps, window "
            f"{CL694_ROLL_WINDOW[0]}..{CL694_ROLL_WINDOW[1]}, {n:,} closes, "
            f"{verdict} z {z:+.2f}")
    if verdict == "IDENTIFIED":
        head += (f"; the window IDENTIFIES Roll, raw Roll {raw} bps, and the "
                 "BOUND is charged as ruled (R-CL694-1), the form whose "
                 "coverage was measured")
    return head + "; band the sample sd of the bound over five year-stepped windows."


def cl694_us_ibkr_interim(inst: str) -> CostSchedule:
    """A US-listed hold-route name of R-CL694-1: the US builder's fee leg, the
    bound for a point, a live one-tick floor."""
    _i, point, band, _raw, _n, _z, _v = _cl694_bound(inst)
    return us_equity_ibkr_tiered(
        inst, point, band, version="1",
        effective_from=CL694_REGISTERED, recorded_at=CL694_REGISTERED,
        spread_floor_tick_usd=US_TICK_USD,
        unmeasured=("spread_cost", "slippage", "market_impact"),
        base_gaps=_CL694_COMMON_GAPS,
        extra_gaps=(_cl694_basis(inst),))


def _cl694_schedule(inst: str, exchange: str, extra_gaps: tuple, **fee) -> CostSchedule:
    _i, point, band, _raw, _n, _z, _v = _cl694_bound(inst)
    fees = NON_US_EQUITY_TIERED[exchange]
    return CostSchedule(
        schedule_id=f"EQ_{inst.split('.')[0]}_{exchange}_IBKR_TIERED_INTERIM_UNMEASURED",
        version="1",
        venue="ibkr",
        account_class="retail_spot",
        instrument_id=inst,
        liquidity_role="taker",
        effective_from=CL694_REGISTERED,
        effective_to=None,
        recorded_at=CL694_REGISTERED,
        commission_flat_usd=0.0,
        spread_bps=point,
        spread_spread_bps=band,
        slippage_bps=0.0,
        slippage_spread_bps=0.0,
        impact_coefficient=0.0,
        fx_conversion_bps=0.0,
        custody_annual_bps=0.0,
        typical_hold_days=0.0,
        stated_gaps=_CL694_COMMON_GAPS + (
            _cl694_basis(inst),
            f"FEE LEG: {fees.source}. The {fees.currency} {fees.min_local:,g} "
            f"per-order minimum is carried as USD {CL694_MIN_USD[exchange]:.2f}, "
            "a FLOOR, converted and rounded up (see the block comment); it "
            "moves with the exchange rate and is exact only on the derivation "
            "day.") + tuple(extra_gaps),
        unmeasured_uncertainty=("spread_cost", "slippage", "market_impact"),
        asset_class="equity",
        commission_min_usd=CL694_MIN_USD[exchange],
        listing_currency=fees.currency,
        **fee,
    )


def cl694_non_us_ibkr_interim(inst: str, exchange: str,
                              extra_gaps: tuple = ()) -> CostSchedule:
    """A non-US name on the notional-with-minimum form (`G37`). Unlike the
    CL-504 builder it carries a row's per-trade LEVIES (HK): a levy is a pure
    rate with no minimum, so it is charged beside the jurisdiction's taxes on
    each side (`transaction_tax_bps` on the buy, `sell_transaction_tax_bps` on
    the sale) and prices exactly. A per-share rate or a maximum still refuses
    here; Toronto has its own builder."""
    fees = NON_US_EQUITY_TIERED[exchange]
    if fees.per_share_local or fees.max_frac:
        raise CostRegistryMisuse(
            f"{inst}: {exchange} carries a per-share rate or a maximum, which "
            "the notional-with-minimum form does not read; see "
            "cl694_toronto_ibkr_interim")
    buy_tax = sum(b for _n, b, side, _c in fees.conditional if side in ("BUY", "BOTH"))
    sell_tax = sum(b for _n, b, side, _c in fees.conditional if side in ("SELL", "BOTH"))
    levy_gap = ()
    if fees.levies_bps_side:
        levy_gap = (
            f"LEVIES {fees.levies_bps_side:g} bps a side (the table's per-trade "
            "exchange and regulator levies) are charged on each side through "
            "the tax fields, beside the jurisdiction's tax: a levy is a rate "
            "with no minimum, so the sum prices exactly.",)
    return _cl694_schedule(
        inst, exchange, levy_gap + tuple(extra_gaps),
        commission_bps=fees.rate_bps,
        transaction_tax_bps=buy_tax + fees.levies_bps_side,
        sell_transaction_tax_bps=sell_tax + fees.levies_bps_side)


def cl694_toronto_ibkr_interim(inst: str) -> CostSchedule:
    """A Toronto name: IBKR's per-share form (CAD 0.008 a share, minimum CAD
    1.00, maximum 0.5% of value) through the per-share adapter.

    THE UNIT, deliberately: the adapter reads shares = size_usd / share price,
    and the T2 dial's caller (`scripts/t2_live_run._price_of`) hands it the
    listing's own CAD close. Shares are then short by CADUSD, and a per-share
    rate of USD (0.008 x CADUSD) on them is exactly 0.008 per CAD-priced share,
    so the rate is entered as the CAD figure and the USD commission is exact on
    a CAD price. Handed a USD price instead, it over-charges by USDCAD (about
    1.43x), the conservative direction. The USD 0.71 minimum binds below about
    USD 19,500 of a CAD 220 share, i.e. at every size T2 sizes today (ceiling
    GBP 10,000)."""
    fees = NON_US_EQUITY_TIERED["TO"]
    return _cl694_schedule(
        inst, "TO",
        ("FEE FORM: per share, the rate entered as the CAD figure because the "
         "dial passes the CAD close (see the builder's docstring); exact on a "
         "CAD price, over-charging by USDCAD on a USD one.",),
        commission_bps=0.0,
        transaction_tax_bps=0.0,
        commission_per_share_usd=fees.per_share_local,
        commission_max_frac=fees.max_frac)


def _cl694_builder(inst: str):
    ex = inst.split(".")[1]
    extra = {
        "005930.KO": ("KOREA STT + RURAL SPECIAL TAX 20 bps is charged on the "
                      "SELL: Samsung Electronics common stock is not an ETF, the "
                      "table's condition. Whether a foreign holder is exempt was "
                      "not established; the conservative inclusion stands.",),
        "1308.HK": ("HONG KONG STAMP DUTY 10 bps is charged on BOTH sides: SITC "
                    "International is a share, not an ETF, the table's "
                    "condition.",),
        "AI.PA": ("FRENCH FTT 40 bps is charged on the BUY: Air Liquide is a "
                  "French issuer above EUR 1bn market capitalisation, the "
                  "table's condition.",),
    }.get(inst, ())
    if ex == "US":
        return lambda: cl694_us_ibkr_interim(inst)
    if ex == "TO":
        return lambda: cl694_toronto_ibkr_interim(inst)
    return lambda: cl694_non_us_ibkr_interim(inst, ex, extra)


#: The R-CL694-1 rows in registration order. (instrument_id, builder).
CL694_SCHEDULES = tuple((r[0], _cl694_builder(r[0])) for r in CL694_ROLL_BOUNDS)


# ------------------------------------------- `F128` / `CL-1461` (2026-12-21)
#: WHICH RULING REGISTERED A SCHEDULE. The three tables above are the
#: registrations a ruling made for instruments the creation hunt wanted, each
#: named with the ruling that made it. Before this, a reader that had to tell a
#: ruled registration from an unruled one (the DISJOINT pin of
#: `tests/test_cost_coverage.py`) kept its own hand list, which named SPY.US
#: alone and went red the day the fabric targeted seven ruled names (six of
#: R-CL504-1 / R-CL694-1 and AMD.US of addendum 325; measured on the live
#: targeting table 2026-12-18 and 2026-12-21). This
#: is the one copy; a new ruled table is added HERE, with its ruling.
#:
#: The four US equities of 2026-09-22 are a ruled table too (addendum 325,
#: Hussain: "you have my ruling with this"); AMD.US, one of the seven the
#: fabric targeted, is theirs and not R-CL694-1's. Their version-1 builders
#: are named here; a later version is ruled only through a step classified in
#: `VERSION_STEPS` (AMD.US and CHRW.US v2, F81 / CL-281, a CORRECTION).
#: Not covered, deliberately: the schedules registered before any ruling table
#: (BTC-USD, XRP-USD, ISUS, the fx crosses' own builders). A fabric prospect
#: meeting one of those is the finding the DISJOINT pin exists for.
US_EQUITY_TIERED_SCHEDULES = tuple(
    (r[0], (lambda r=r: us_equity_ibkr_tiered(r[0], r[1], r[2])))
    for r in US_EQUITY_TIERED_SPREADS)

RULED_REGISTRATIONS = (
    ("US equities on the tiered plan, ledger addendum 325",
     US_EQUITY_TIERED_SCHEDULES),
    ("F12 option (D), ledger addendum 767", F12_SCHEDULES),
    ("R-CL504-1, ledger addendum 1044", CL504_SCHEDULES),
    ("R-CL694-1, ledger addendum 1250", CL694_SCHEDULES),
)


def registering_ruling(schedule: "CostSchedule") -> Optional[str]:
    """The ruling that registered SCHEDULE, or None when no ruling holds it.

    A first version is matched on (instrument_id, venue, schedule_id, version)
    against what each ruled table's builder produces, so the same instrument
    registered some other way (another venue, another schedule) is NOT read as
    ruled. A later version is ruled when a `VERSION_STEPS` row classifies the
    step into it from a ruled version; the answer then names both."""
    return _ruling_of(schedule.instrument_id, schedule.venue,
                      schedule.schedule_id, schedule.version)


def _ruling_of(inst: str, venue: str, schedule_id: str,
               version: str) -> Optional[str]:
    key = (inst, venue, schedule_id, version)
    for ruling, table in RULED_REGISTRATIONS:
        for name, build in table:
            if name != inst:
                continue
            b = build()
            if (b.instrument_id, b.venue, b.schedule_id, b.version) == key:
                return ruling
    for step in VERSION_STEPS:
        if (step.instrument_id, step.venue, step.to_version) == (inst, venue, version) \
                and step.from_version != version:
            root = _ruling_of(inst, venue, schedule_id, step.from_version)
            if root is not None:
                return f"{root}; v{step.from_version}->v{version} {step.kind}"
    return None


#: MEASUREMENT TOLERANCES (2026-09-22, addendum 327) — how close a
#: venue's measured figure must be to a registered one to read EQUAL in
#: the daily drift check (execution/venue_fee_measure.py). They live HERE
#: because the T1b conformance guard permits no cost figure outside this
#: module, and a tolerance on a cost is a cost figure. A priori, UNRULED:
#: half a basis point covers rounding a percent string to bps; a quarter
#: of the registered spread is the same spread.
MEASUREMENT_FEE_TOLERANCE_BPS = 0.5
MEASUREMENT_SPREAD_TOLERANCE_REL = 0.25


# ------------------------------------------------- corrections against changes

#: `R-COST-CORRECTIONS` (2026-10-09; research note
#: `research/R-COST-CORRECTIONS.md`, break-test `scripts/mc_cost_corrections.py`).
#: The two kinds of version step, and they are NEVER inferred from the figures:
#: the break-test measured a genuine change misread as a correction falsely
#: killing 58% of true passes, and a correction read as a change falsely killing
#: 88%. Each step is classified here, once, with its record.
CHANGE = "CHANGE"            # the fee changed in the world on `effective_from`
CORRECTION = "CORRECTION"    # the earlier figure was mis-measured; nothing changed


@dataclass(frozen=True)
class VersionStep:
    """One version step on one (instrument, venue), classified with its record."""
    instrument_id: str
    venue: str
    from_version: str
    to_version: str
    kind: str
    provenance: str
    #: For a CORRECTION: the day the REGISTRY carried the restatement, which is
    #: its `recorded_at` — the registry's own convention (`FX_CHFZAR_QUOTE_
    #: RECORDED` is "the registry carried it", a day after the measurement).
    #: The measurement itself was known earlier, but until this date the
    #: registry answered the old figure for the old range, and a lookup known
    #: by an earlier date must keep reading what the registry said THEN.
    restated_on: Optional[date] = None


#: The day `R-COST-CORRECTIONS` restated the five correction steps below.
CORRECTIONS_RESTATED_2026_10_09 = date(2026, 10, 9)

#: `F82` / `CL-300` (2026-10-19, delegated under R-COST-CORRECTIONS, addendum
#: 665). The day the three fx crosses' version 3 opens on IBKR's MINIMUM form
#: and the day the registry carried the restatement of version 2 — one date,
#: because the correction was measured and registered in the same act. Nothing
#: changed in the world on it: it is a KNOWLEDGE boundary, which is why the step
#: is a CORRECTION and version 2's own range is restated.
FX_MINIMUM_FORM_EFFECTIVE = date(2026, 10, 19)
FX_MINIMUM_FORM_RECORDED = date(2026, 10, 19)

#: The provenance every fx minimum-form step carries, written once (R-002).
_FX_MINIMUM_FORM_PROVENANCE = (
    "Same published tier throughout; v2 MODELLED it wrong. IBKR's fx tier is "
    "max(USD 2.00, 0.20 bps x notional) an order - the cross's own block "
    "comment and its third stated gap both say MINIMUM - while v2 charged the "
    "rate PLUS USD 2.00 (`notional_bps_v1`), at USD 10,000 2.20 bps a side "
    "against 2.00 and at USD 100,000 0.40 against 0.20. EURUSD.FOREX v1, "
    "registered 2026-10-16 on the same published tier, already resolves the "
    "minimum form. The identical shape G37 CP-FEE-FLOOR corrected on ISUS v2 "
    "(addenda 573/574). F82 CL-300, research note "
    "research/R-F82-non-us-equity-cost.md.")

#: EVERY version step the default registry holds. A new version without a row
#: here fails `tests/test_cost_registry_corrections.py`, deliberately: the
#: classification is a statement someone makes, not a default.
VERSION_STEPS = (
    VersionStep("BTC-USD", "kraken", "1", "2", CHANGE,
                "Kraken's taker fee DOUBLED for this account: fills 40.01/40.00 "
                "bps on 2026-06-01 and 80.00/80.00 on 2026-07-31, the venue's own "
                "TradesHistory/TradeVolume (STRATEGY_HISTORY.md §29/§30). Both "
                "true of their own period."),
    VersionStep("ISUS", "ibkr", "1", "2", CHANGE,
                "The account moved from IBKR's FIXED plan to TIERED (Hussain, "
                "2026-09-21, in session); IBKR applies a plan change from the next "
                "trading day. Ledger addendum 324, ratified the next day."),
    VersionStep("ISUS", "ibkr", "2", "3", CORRECTION,
                "Same tiered plan throughout; v2 MODELLED it wrong. IBKR's own "
                "what-if arithmetic at eight sizes measured max(GBP 1.00, 5.285 "
                "bps x notional), where v2 charged 5.0 bps PLUS a 1.30 add — the "
                "published tier's minimum is a floor by definition. G37 "
                "CP-FEE-FLOOR, ledger addenda 573/574, ratified 2026-10-05.",
                restated_on=CORRECTIONS_RESTATED_2026_10_09),
    VersionStep("MXNZAR.FOREX", "ibkr", "1", "2", CORRECTION,
                "The spread did not change on 2026-09-24: Corwin-Schultz on daily "
                "bars (29.25) was replaced by Roll-15m (6.00), five one-year "
                "windows reading ~6.0 throughout; the registry's own comment calls "
                "the date 'A KNOWLEDGE BOUNDARY PRESENTED AS AN EFFECTIVE ONE'. "
                "G16 CP-FX-MXNZAR, ledger addendum 441. VOID as evidence (addendum "
                "665); research-only.",
                restated_on=CORRECTIONS_RESTATED_2026_10_09),
    VersionStep("CHFZAR.FOREX", "ibkr", "1", "2", CORRECTION,
                "v1's 20.37 'was never a spread' — inside the Corwin-Schultz "
                "family's ~20 bps noise floor (addendum 326); measured for the "
                "first time at 1.309 from IBKR IDEALPRO realtime quotes. G17 "
                "CP-FX-CHFZAR, ledger addenda 452/454; X22 (addendum 534).",
                restated_on=CORRECTIONS_RESTATED_2026_10_09),
    VersionStep("CHFSGD.FOREX", "ibkr", "1", "2", CORRECTION,
                "v1's 11.51 was the same daily-bar artefact (20.84x too wide), and "
                "CHF.SGD never existed at IBKR in any ordering (addendum 471), so "
                "the route was ALWAYS synthetic: the 0.5522 leg sum and the doubled "
                "commission are what the pair cost all along. G18 CP-FX-CHFSGD, "
                "ledger addendum 490; G26's signed disposition (research-only).",
                restated_on=CORRECTIONS_RESTATED_2026_10_09),
    VersionStep("AMD.US", "ibkr", "1", "2", CORRECTION,
                "v1's 0.16 was one tick at the 2026-09-22 close written as a fixed "
                "bps figure — a FLOOR (Rule 612) published as the point, and frozen "
                "at one day's price. The account's own delayed regular-hours quotes "
                "of 2026-09-30 read the spread at 3.65-9.61 bps (n=17); nothing "
                "changed in the world on 2026-10-16. F81 CL-281, research note "
                "research/R-F81-us-equity-spread-point.md.",
                restated_on=US_EQUITY_QUOTE_RECORDED),
    VersionStep("CHRW.US", "ibkr", "1", "2", CORRECTION,
                "v1's 0.65 was one tick at the 2026-09-22 close written as a fixed "
                "bps figure — the same floor-as-point; the account's own delayed "
                "regular-hours quotes of 2026-09-30 read 11.43-16.11 bps (n=5, one "
                "window). F81 CL-281.",
                restated_on=US_EQUITY_QUOTE_RECORDED),
    VersionStep("MXNZAR.FOREX", "ibkr", "2", "3", CORRECTION,
                _FX_MINIMUM_FORM_PROVENANCE,
                restated_on=FX_MINIMUM_FORM_RECORDED),
    VersionStep("CHFSGD.FOREX", "ibkr", "2", "3", CORRECTION,
                _FX_MINIMUM_FORM_PROVENANCE + " CHFSGD is SYNTHETIC (two orders "
                "a side, G18), so its side is max(USD 4.00, 0.40 bps x notional), "
                "each leg floored at its own USD 2.00.",
                restated_on=FX_MINIMUM_FORM_RECORDED),
    VersionStep("CHFZAR.FOREX", "ibkr", "2", "3", CORRECTION,
                _FX_MINIMUM_FORM_PROVENANCE,
                restated_on=FX_MINIMUM_FORM_RECORDED),
)


def restated(old: CostSchedule, new: CostSchedule, *, step: VersionStep) -> CostSchedule:
    """`new`'s terms over `old`'s CLOSED valid range, recorded on `step.restated_on`.

    The figures are not re-typed: every field is `new`'s, so the correction and
    the version it restates cannot drift apart (one source, R-002). Only the
    valid range, the version label and the declaration change, and one stated
    gap is added saying exactly that.
    """
    import dataclasses
    if step.kind != CORRECTION:
        raise CostRegistryMisuse(
            f"{step.instrument_id} {step.from_version}->{step.to_version} is a "
            f"{step.kind}: only a CORRECTION is restated over the past")
    if step.restated_on is None:
        raise CostRegistryMisuse(
            f"{step.instrument_id} {step.from_version}->{step.to_version}: a "
            "CORRECTION needs the date the registry carried it (restated_on)")
    gap = (f"RESTATED PAST (R-COST-CORRECTIONS): version {new.version}'s terms "
           f"(recorded {new.recorded_at}), restated over version {old.version}'s "
           f"valid range [{old.effective_from} -> {old.effective_to}) and carried "
           f"by the registry on {step.restated_on}, because {old.version} was "
           f"MIS-MEASURED, not a fee that applied: {step.provenance} A lookup "
           f"KNOWN BY a date before {step.restated_on} still resolves version "
           f"{old.version}, which is what the registry answered then. The restated figure is a later measurement applied to an "
           "earlier period; how the spread varied over time is NOT modelled — a "
           "per-year Roll-15m index was measured and not adopted (research note).")
    return dataclasses.replace(
        new, version=f"{old.version}c", effective_from=old.effective_from,
        effective_to=old.effective_to, recorded_at=step.restated_on,
        corrects=((old.schedule_id, old.version),),
        stated_gaps=tuple(new.stated_gaps) + (gap,))


def _register_corrections(reg: CostRegistry) -> None:
    """Restate every CORRECTION step in `VERSION_STEPS` over its old range."""
    rows = reg.schedules
    for step in VERSION_STEPS:
        if step.kind != CORRECTION:
            continue
        def one(v):
            got = [s for s in rows if s.instrument_id == step.instrument_id
                   and s.venue == step.venue and s.version == v and not s.corrects]
            if len(got) != 1:
                raise CostRegistryMisuse(
                    f"VERSION_STEPS names {step.instrument_id}@{v} on "
                    f"{step.venue}, which resolves to {len(got)} rows")
            return got[0]
        reg.register(restated(one(step.from_version), one(step.to_version),
                              step=step))


def minimum_form(s: CostSchedule) -> CostSchedule:
    """`s` with its per-order USD figure moved from the flat ADD
    (`commission_flat_usd`) to the FLOOR (`commission_min_usd`), every other
    field unchanged - the one move CL-300 makes. Owned here so a caller off the
    registry (creation's conversion leg) never re-types a fee field (R-002)."""
    import dataclasses
    if s.commission_min_usd or not s.commission_flat_usd:
        raise CostRegistryMisuse(
            f"{s.instrument_id}@{s.version}: the minimum form takes a schedule "
            "that carries its USD figure as a flat ADD")
    return dataclasses.replace(s, commission_min_usd=s.commission_flat_usd,
                               commission_flat_usd=0.0)


def _register_fx_v2_and_minimum_form(reg: CostRegistry, v2: CostSchedule) -> None:
    """Register an fx cross's version 2 CLOSED at `FX_MINIMUM_FORM_EFFECTIVE`
    and its version 3 opening there on IBKR's MINIMUM form (`F82` / `CL-300`).

    Version 3 is version 2 with ONE thing moved: the per-order USD figure leaves
    the flat ADD (`commission_flat_usd`) for the FLOOR (`commission_min_usd`),
    so `resolve_form` reads `notional_bps_min_v1`, the form ISUS v3 and
    EURUSD.FOREX v1 resolve by. Every other field is version 2's, so the two
    cannot drift apart (R-002); a synthetic cross keeps its doubled figures,
    which floor each of its two orders at USD 2.00. `_register_corrections`
    then restates version 3 over version 2's range for a lookup that KNOWS it.
    """
    import dataclasses
    if v2.version != "2" or v2.commission_min_usd or not v2.commission_flat_usd:
        raise CostRegistryMisuse(
            f"{v2.instrument_id}@{v2.version}: the minimum-form step takes a "
            "version 2 that carries its USD figure as a flat ADD")
    reg.register(dataclasses.replace(v2, effective_to=FX_MINIMUM_FORM_EFFECTIVE))
    reg.register(dataclasses.replace(
        minimum_form(v2), version="3", effective_from=FX_MINIMUM_FORM_EFFECTIVE,
        effective_to=None, recorded_at=FX_MINIMUM_FORM_RECORDED,
        stated_gaps=tuple(v2.stated_gaps) + (
            f"COMMISSION ON THE MINIMUM FORM from {FX_MINIMUM_FORM_EFFECTIVE} "
            f"(F82 CL-300): max(USD {v2.commission_flat_usd:.2f}, "
            f"{v2.commission_bps:.2f} bps x notional) a side, where version 2 "
            "charged the rate PLUS the USD figure. The earlier gap saying the "
            "minimum dominates below ~USD 100k still holds of the minimum; what "
            "changed is that it is no longer charged ON TOP of the rate.",)))


def build_default_registry() -> CostRegistry:
    """The production registry.

    Kraken BTC-USD carries TWO non-overlapping schedules, not one: v1 (40bps,
    2026-05-31 .. 2026-07-31) and v2 (80bps, 2026-07-31 onward). The fee
    genuinely changed; both are true of their own period, so a dated lookup
    resolves to whichever actually applied. Plus ISUS/ibkr's interim
    unmeasured schedule (2026-07-31, S023 build) and the three fx-cross
    interim schedules (2026-09-11, addendum 266).
    """
    reg = CostRegistry()
    reg.register(kraken_btc_usd_spot_taker())
    reg.register(kraken_btc_usd_spot_taker_v2())
    reg.register(kraken_xrp_usd_spot_taker())   # CP-XRP, 2026-09-26
    reg.register(isus_ibkr_interim())
    reg.register(isus_ibkr_tiered_interim())     # tiered plan from 2026-09-22
    reg.register(isus_ibkr_measured())           # MEASURED from 2026-10-05
    for inst, spread in FX_CROSS_SPREADS:
        # `G16 CP-FX-MXNZAR` (addendum 441): MXNZAR's v1 CLOSES where its
        # Roll-15m v2 opens. The other two crosses are `G17` and `G18` and are
        # deliberately untouched -- the build order's own words are "EACH CROSS
        # IS AN INDEPENDENT STEP. Do them one at a time, suite after each",
        # because each one's blast radius is measured alone.
        if inst == "MXNZAR.FOREX":
            reg.register(fx_cross_ibkr_interim(
                inst, spread, effective_to=FX_ROLL15M_EFFECTIVE))
            _register_fx_v2_and_minimum_form(reg, fx_cross_ibkr_interim(
                inst, FX_MXNZAR_ROLL15M_BPS, version="2",
                effective_from=FX_ROLL15M_EFFECTIVE,
                recorded_at=FX_ROLL15M_RECORDED,
                spread_band_bps=FX_MXNZAR_ROLL15M_BAND_BPS,
                # the spread is now MEASURED, so it leaves the unmeasured set;
                # slippage and impact stay, there being no fx depth feed
                unmeasured=("slippage", "market_impact"),
                extra_gaps=(
                    "SPREAD RE-MEASURED 2026-09-26 (G16, addendum 441): "
                    "Roll-15m over 141,156 rows of the estate's own 15-minute "
                    "series, 6.00 bps against v1's Corwin-Schultz 29.25 -- 4.9x "
                    "too wide. The estimator was VALIDATED at this frequency by "
                    "the same break-test that REFUTED Corwin-Schultz at daily. "
                    "Band 0.5662 bps is the sd across year-stepped windows, the "
                    "WIDER of two dispersion tests. Still interim: no live IBKR "
                    "forex fill exists. "
                    "**PROVISIONAL DISCHARGED 2026-10-03 (X21 CP-FX-MXNZAR-GRADE, "
                    "addendum 534) BY THE ONLY ROUTE LEFT OPEN -- THE FEED IS "
                    "NOW STATED.** X21 named two discharge routes: "
                    "re-registering with the feed stated, or measuring at IBKR "
                    "(Y06). **The IBKR route is PERMANENTLY CLOSED**: addendum "
                    "441 found no symbol for MXN.ZAR in either ordering, and "
                    "G26's signed disposition of 2026-10-01 made this cross "
                    "RESEARCH-ONLY, so no live IBKR fill will ever exist to "
                    "measure. "
                    "**THE FEED: this figure is derived from EODHD, not from "
                    "IBKR.** The series is data/cache/MXNZAR_FOREX_15m.csv and "
                    "its provenance sidecar reads vendor eodhd-intraday, native "
                    "interval 5m, ALL-IN-ONE plan purchased 2026-09-17 -- while "
                    "this schedule declares venue ibkr. That was the undeclared "
                    "thing, and declaring it is what discharges the marking: "
                    "ratifying silently would have blessed an IBKR figure "
                    "derived from another venue-s feed, which is the objection "
                    "X21 raised. "
                    "**DIRECTION, AND IT IS THE SAFE ONE**: on CHFZAR, the one "
                    "cross where both feeds exist, EODHD reads 3.122 bps "
                    "against 1.309 measured at IBKR IDEALPRO -- EODHD runs "
                    "about 2.39x WIDER. So an EODHD-derived 6.00 most likely "
                    "OVERSTATES what IBKR would quote, which makes cost look "
                    "worse rather than better and admits fewer cells. "
                    "**HONEST LIMIT, carried from X21 verbatim: 2.39x is ONE "
                    "cross and is NOT claimed as MXNZAR-s correction factor.** "
                    "No correction is applied; the figure stands as an "
                    "EODHD-derived Roll-15m estimate, stated as such, pricing "
                    "PAPER evidence only.",
                    "ROUTING UNRESOLVED, and it is not a cost question: IBKR's "
                    "contract search returns no symbol for MXN.ZAR in either "
                    "ordering, and this cross carries no `trade_via` route. A "
                    "measured spread on an instrument the estate may not be "
                    "able to trade is still a measured spread, and the routing "
                    "gap is CP-FX-IDENTITY (Y06), behind the login.")))
        elif inst == "CHFSGD.FOREX":
            # `G18 CP-FX-CHFSGD` (2026-10-01, addendum 490): v1 CLOSES where the
            # SYNTHETIC v2 opens. CHFSGD does not exist at IBKR in any ordering,
            # so the leg sum is not an estimate of its spread — it IS its spread,
            # because legging is the only route. RESEARCH-ONLY per `G26`.
            reg.register(fx_cross_ibkr_interim(
                inst, spread, effective_to=FX_CHFSGD_SYNTH_EFFECTIVE))
            _register_fx_v2_and_minimum_form(reg, fx_cross_ibkr_interim(
                inst, FX_CHFSGD_SYNTH_BPS, version="2",
                effective_from=FX_CHFSGD_SYNTH_EFFECTIVE,
                recorded_at=FX_CHFSGD_SYNTH_RECORDED,
                spread_band_bps=FX_CHFSGD_SYNTH_BAND_BPS,
                commission_bps=FX_CHFSGD_SYNTH_COMMISSION_BPS,
                commission_flat_usd=FX_CHFSGD_SYNTH_COMMISSION_FLAT_USD,
                unmeasured=("slippage", "market_impact"),
                extra_gaps=(
                    "SPREAD MEASURED 2026-10-01 (G18, addendum 490) as a "
                    "SYNTHETIC: USD.CHF 0.2396 + USD.SGD 0.3126 = 0.5522 bps, "
                    "IBKR IDEALPRO realtime quotes, 10 and 9 samples, every "
                    "counted sample graded REALTIME by field 6509. The sum is "
                    "the CONSTRUCTION and not an estimate -- a synthetic bid "
                    "takes the leg combination giving the smallest result and "
                    "the ask the largest, so both spreads are crossed. Against "
                    "v1's Corwin-Schultz 11.510, 20.84x too wide, which is the "
                    "same daily-bar artefact G17 found in CHFZAR's 20.37.",
                    "COMMISSION IS DOUBLED, DELIBERATELY: a synthetic SIDE is "
                    "TWO orders (buy one leg, sell the other), so 0.40 bps and "
                    "USD 4.00 per side, and a round trip is FOUR orders. A "
                    "single-order commission here would understate by 2x "
                    "whatever spread were registered.",
                    "RESEARCH-ONLY per G26's signed disposition of 2026-10-01: "
                    "no IBKR contract exists in any ordering, and at a USD 2.00 "
                    "per-order minimum across four orders a sane synthetic trade "
                    "needs ~USD 16,000 against a GBP 1,000 total pilot ceiling. "
                    "This schedule prices PAPER evidence; it is not a live route.",
                    "INTERIM by evidence grade and WEAKER than CHFZAR's: ONE "
                    "window, European hours, 10 and 9 samples. The band 0.3176 "
                    "is the legs' own within-window ranges summed and is NOT a "
                    "between-window sd, which one window cannot produce. "
                    "PROVISIONAL pending confirmation, on the footing addenda "
                    "267 and 324 were registered on.")))
        elif inst == "CHFZAR.FOREX":
            # `G17 CP-FX-CHFZAR` (addendum 454): v1 CLOSES where the MEASURED
            # v2 opens. CHFSGD stays untouched and is `G18`'s -- and is now
            # also `G26`'s, since positive enumeration on the authenticated
            # gateway found CHF.SGD does not exist at this venue at all.
            reg.register(fx_cross_ibkr_interim(
                inst, spread, effective_to=FX_CHFZAR_QUOTE_EFFECTIVE))
            _register_fx_v2_and_minimum_form(reg, fx_cross_ibkr_interim(
                inst, FX_CHFZAR_QUOTE_BPS, version="2",
                effective_from=FX_CHFZAR_QUOTE_EFFECTIVE,
                recorded_at=FX_CHFZAR_QUOTE_RECORDED,
                spread_band_bps=FX_CHFZAR_QUOTE_BAND_BPS,
                # the spread is MEASURED from the venue's own realtime quotes,
                # so it leaves the unmeasured set; slippage and impact stay,
                # there being no fx depth feed
                unmeasured=("slippage", "market_impact"),
                extra_gaps=(
                    "SPREAD MEASURED 2026-09-29/30 (G17, addendum 454): "
                    "IBKR IDEALPRO realtime quotes, conid 208558349, three "
                    "windows and 152 samples, every counted sample graded "
                    "REALTIME by the venue's own field 6509. Pooled 1.309 bps "
                    "against v1's Corwin-Schultz 20.37 -- 15.6x too wide. "
                    "**v1 WAS NEVER A SPREAD**: addendum 326 measured that "
                    "estimator family's noise floor at around 20 bps on "
                    "volatile names, so 20.37 is indistinguishable from the "
                    "estimator's own noise. Roll-15m's 3.58 is 2.7x too wide "
                    "and far closer. "
                    "**PROVISIONAL DISCHARGED 2026-10-03 (X22 CP-FX-CHFZAR-GRADE, "
                    "addendum 534) IN AUTHORITY; INTERIM KEPT IN EVIDENCE "
                    "GRADE** -- exactly the split addenda 267 and 324 were "
                    "registered on, which this row cites as its own footing: "
                    "*RATIFIED ... still interim / unmeasured by evidence grade; "
                    "no longer provisional in authority*. "
                    "**WHY THE AUTHORITY DISCHARGES**: the figure is not a "
                    "better estimator beating a worse one. v1-s 20.37 sat "
                    "INSIDE its own estimator-s measured noise floor -- "
                    "addendum 326 put that family at around 20 bps on volatile "
                    "names -- so v1 was an ARTEFACT and not a spread, while "
                    "1.309 is the venue-s own realtime quotes, conid 208558349, "
                    "three windows, 152 samples, every one graded REALTIME by "
                    "field 6509. There is no estimator dispute to hold open. "
                    "**AND THE FIGURE DOES NOT MOVE**: this is not a cost act, "
                    "so discharging changes no resolved cost. "
                    "**WHY THE EVIDENCE GRADE STAYS INTERIM**: no Asian-hours "
                    "window exists, as the next gap states, so 1.309 is nearer "
                    "a LOWER BOUND on the day than its average. Discharging the "
                    "authority marking must not be read as upgrading the "
                    "evidence -- that conflation is the error "
                    "tests/test_cost_registry_xrp.py already exists to catch.",
                    "NO ASIAN-HOURS WINDOW EXISTS. All three windows fall "
                    "between 11:36 and 15:00 UTC, the European and US "
                    "sessions, and a CHF cross is tightest in European hours. "
                    "So 1.309 is nearer a LOWER BOUND on the day than its "
                    "average, and the band's 0.181 bps is the spread across "
                    "three sessions that exclude the thinnest ones. Closing "
                    "this needs one Asian-hours window, not more samples: "
                    "between-window variation measured 3.5x the largest "
                    "within-window SE, so precision is not the binding limit.",
                    "ONE WINDOW IS TRUNCATED at 33 of 60 samples -- the "
                    "gateway session dropped mid-run, which it did four times "
                    "on 2026-09-30. Its 33 samples are every one realtime and "
                    "two-sided, so it is a short window and not a broken one, "
                    "and it is carried rather than dropped because the "
                    "sampler's partial-run write exists for exactly this.",
                    "TOP OF BOOK ONLY, at bid and ask sizes of 500K to 2M. "
                    "That suits this estate's notional and is not a claim "
                    "about depth; depth is CP-IMPACT-MEASURED (Y05).")))
        else:
            reg.register(fx_cross_ibkr_interim(inst, spread))
    v2 = {row[0]: row for row in US_EQUITY_QUOTE_SPREADS_V2}
    for inst, spread, band, _basis in US_EQUITY_TIERED_SPREADS:   # 2026-09-22
        if inst in v2:
            # `F81` (2026-10-16): v1 CLOSES where the quote-measured v2 opens
            # — the CHFZAR pattern. v1 is retained and resolves point-in-time;
            # `_register_corrections` restates v2 over v1's range for a lookup
            # that KNOWS the correction.
            reg.register(us_equity_ibkr_tiered(
                inst, spread, band, effective_to=US_EQUITY_QUOTE_EFFECTIVE))
            reg.register(us_equity_ibkr_tiered_v2(*v2[inst]))
        else:
            reg.register(us_equity_ibkr_tiered(inst, spread, band))
    # `F12` (2026-10-16, addendum 767 option (D)): SPY.US, EURUSD.FOREX and
    # XAUUSD.FOREX, each a first version — no `VERSION_STEPS` row, because a
    # first version is not a step; `tests/test_cost_registry_corrections.py`
    # proves the classification set is exactly the steps the registry holds.
    for _inst, build in F12_SCHEDULES:
        reg.register(build())
    # `F128` / `CL-504` (2026-11-04, R-CL504-1): five first versions, no step.
    for _inst, build in CL504_SCHEDULES:
        reg.register(build())
    # `F128` / `CL-694` (2026-11-16, R-CL694-1): 32 first versions, no step.
    for _inst, build in CL694_SCHEDULES:
        reg.register(build())
    # `R-COST-CORRECTIONS` (2026-10-09): each CORRECTION step restated over its
    # old range, recorded when the correction was. Point-in-time lookups
    # (`known_by == as_of`) are unchanged by construction.
    _register_corrections(reg)
    return reg


#: Where a schedule declared as DATA lives. Read by `registry_with_config()`
#: when no config is passed. Relative to the repo root, like every other path
#: `adaptive_apex/config.py` resolves.
COST_SCHEDULES_CONFIG = "config/cost_schedules.yaml"


def load_schedules(config: dict) -> CostRegistry:
    """A registry of the schedules declared in CONFIG, and nothing else.

    `G06 CP-COST-CONFIG` (2026-09-26, ledger addendum 432). **This used to be
    `CostSchedule(**row)` with zero callers** — a raw kwargs splat over
    untrusted rows. Every row is now validated by
    `execution/cost_schedule_config.schedules_from_config`: unknown keys raise
    (because eight fields default to 0.0, so a misspelled fee leg would load as
    one that charges nothing), the three dates are parsed rather than trusted,
    and `provenance` is required and non-empty because R1 applies to a figure
    in YAML exactly as it applies to one in code.

    The signature is unchanged, so this stays a drop-in for anything that finds
    it. It builds ONLY the config rows; `registry_with_config()` is what
    composes them with the measured ones.
    """
    from .cost_schedule_config import schedules_from_config
    reg = CostRegistry()
    for s in schedules_from_config(config):
        reg.register(s)
    reg.assert_no_overlaps()
    return reg


def registry_with_config(config: Optional[dict] = None) -> CostRegistry:
    """The measured schedules PLUS any declared as data. Overlaps refused.

    **THE PIN 363 STEP 5 ASKS FOR:** *"a new instrument enters by a data row
    alone, asserted by adding one in the test and resolving it with no code
    change."*

    **CONFIG EXTENDS AND MAY NEVER OVERRIDE.** There is no precedence rule to
    get wrong: a config row whose (instrument, venue, account_class) effective
    range overlaps a measured one is REFUSED at load. That is what keeps two
    entry points from becoming two sources of truth, which is R-002.

    `config=None` reads `COST_SCHEDULES_CONFIG` if that file exists, and an
    absent or empty file yields exactly `build_default_registry()` — asserted,
    not assumed. Passing a dict skips the file entirely, which is how the pin is
    exercised without touching the repo.
    """
    if config is None:
        from pathlib import Path
        import yaml
        root = Path(__file__).resolve().parents[2]
        path = root / COST_SCHEDULES_CONFIG
        if not path.is_file():
            return build_default_registry()
        config = yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    from .cost_schedule_config import schedules_from_config
    reg = build_default_registry()
    for s in schedules_from_config(config):
        reg.register(s)
    reg.assert_no_overlaps()
    return reg

class ImpactFormRefused(CostRegistryMisuse):
    """An impact figure was offered with no size basis to read it against."""


class ImpactOutsideMeasuredRange(CostRegistryMisuse):
    """A size above the largest measured notional. Never extrapolated."""


def impact_beyond_touch_bps(size_usd: float, *, threshold_usd: float,
                            profile: tuple) -> float:
    """Impact BEYOND THE TOUCH at `size_usd`, from a MEASURED profile.

    `G28 CP-IMPACT-FORM` (2026-10-02). **This replaces
    `impact_coefficient * sqrt(size_usd / 1000.0)`**, which was a power law
    applied ten orders of magnitude below its own validated domain.

    THE GRADED RESEARCH, PRIMARY SOURCES FIRST
    ===========================================
    **A — peer-reviewed and replicated.**

      * **Kyle (1985), *Econometrica* 53(6)** — impact LINEAR in order flow,
        `dP = lambda * Q`. Finite, constant marginal impact.
      * **Almgren, Thum, Hauptmann & Li (2005), *Risk* 18(7), "Direct
        estimation of equity market impact"** — fitted to real institutional
        order data: temporary impact goes as `(Q/VT)^0.6`, permanent as
        `Q^0.891`. **The exponent is NOT 0.5**, and the two components differ.
      * **Toth, Lemperiere, Deremble, de Lataillade, Kockelkoren & Bouchaud
        (2011), *Phys. Rev. X* 1, 021006** — the square-root law
        `I ~ Y sigma sqrt(Q/V)`, strikingly universal, **and established over
        `Q/V` of roughly 1e-4 to 1e-1.** Their own central claim is that it is
        NOT explained by visible book depth.
      * **Bucci, Benzaquen, Lillo & Bouchaud (2019), *Phys. Rev. Lett.* 122,
        108302, "Crossover from linear to square-root market impact"** — **the
        decisive source for THIS regime.** Impact is LINEAR in `Q` for small
        `Q` and crosses over to `sqrt(Q)` only above a characteristic size.
        A pure square-root law below the crossover is the wrong asymptote.
      * **Bouchaud, Bonart, Donier & Gould (2018), *Trades, Quotes and
        Prices*, CUP** — for an order smaller than the quantity resting at the
        best quote, the mechanical cost is the spread and nothing beyond it.

    **THE SOURCE THAT ARGUES THE OTHER WAY, and it is also A-grade:**
    **Zarinelli, Treccani, Farmer & Lillo (2015), *Market Microstructure and
    Liquidity* 1(2), "Beyond the square root: evidence for logarithmic
    dependence of market impact on size and participation rate"** — on a large
    metaorder database a LOGARITHMIC form fits better than any power law,
    especially at high participation. So the square-root law is contested from
    ABOVE as well as below, and adopting it as *the* form is not the settled
    reading its ubiquity suggests.

    **B — practitioner-measured, self-published by someone selling
    something.** Broker and vendor transaction-cost-analysis models (Kissell's
    I-Star; the TCA curves published by execution brokers). **What they are
    selling: execution algorithms and TCA subscriptions**, so a model making
    impact look predictable and reducible flatters the product. Calibrations
    are proprietary and not independently replicated. Allowed to SHAPE the
    choice — they agree impact is concave and size-dependent — never to decide
    it.

    **C — marketing and anecdote.** Venue claims of "deep liquidity". Not
    leaned on anywhere here.

    **E — worth pre-registering.** Whether this profile predicts NEXT month's
    measured impact out of sample. The literature cannot answer it for Kraken
    crypto at USD 33; only a forward test can, and it is not claimed here.

    THE RECONCILIATION — CODE, VAULT, RESEARCH
    ===========================================
    They do not actually disagree, and working out why mattered:

      * **CODE** applied `sqrt(size/1000)` at every size, while
        `impact_estimate.registry_impact_bps` ALREADY refused the `sqrt_law`
        measure as *"a power law the estate's own walk-the-book profile refutes
        at these participations"*. So the code already contained the verdict
        and the refuted form side by side.
      * **VAULT** (`G28`) asked for a threshold on `top_of_book_notional`.
      * **RESEARCH** says the square-root law is an asymptotic form for
        metaorders at `Q/V >= 1e-4`; below the crossover impact is linear
        (Bucci 2019), and below the resting quantity at the touch it is the
        spread alone (Bouchaud 2018).

    **The reconciled picture: the code was not using wrong physics, it was
    using the right asymptote ten orders of magnitude outside its domain.**
    The record's own rows say so — `within_validated_domain: false` at
    participation ~1e-13, basis *"established for Q/V >= 1e-3, an
    EXTRAPOLATION"*. The vault's threshold form IS the small-Q limit the
    literature predicts, so all three agree once the regime is stated.

    WHERE THIS IMPROVES ON THE RESEARCH, DELIBERATELY
    ==================================================
    Bucci et al. interpolate a smooth crossover because they are modelling
    across instruments and cannot see each book. **We can.** For an order
    inside the resting quantity at the touch, impact beyond the touch is not
    *approximately* zero — it is EXACTLY zero, because no second level is
    consumed. `impact_estimate.piecewise_impact_bps` measures mean absolute
    error **0.000 bps against the live book, against the square-root law's
    0.095**. So the improvement is not a better power law: it is **declining to
    use a functional form where the quantity is observable arithmetic.**

    **THE SCENARIO THE RESEARCH COVERS AND A PURE BOOK-WALK WOULD MISS**, which
    is why the band is not dropped: Toth et al.'s whole point is that visible
    depth UNDERSTATES the cost of a metaorder, because liquidity is latent and
    resting size is not firm. A walk of the visible book is therefore a LOWER
    bound at sizes approaching visible depth. That is what `impact_spread_bps`
    carries, and why this function prices the POINT only and refuses sizes
    beyond what was measured rather than extending the ladder.

    THE FORM
    =========
        size <= threshold_usd        ->  0.0, exactly. The order rests inside
                                         the touch; `price()` already charges
                                         the half-spread as `spread_cost`, and
                                         anything here would double-charge it.
        threshold < size <= max      ->  linear interpolation between the
                                         bracketing MEASURED points, anchored
                                         at (threshold, 0.0).
        size > max measured          ->  RAISES. No extrapolation, no nearest
                                         match, no silent zero - the registry's
                                         own three rules, applied to impact.

    Linear interpolation BETWEEN measured points, rather than a fitted curve,
    because a fit would re-introduce a functional form the measurements were
    taken to avoid. Pure and deterministic: no clock, no store, no network.
    """
    if size_usd <= 0:
        raise CostRegistryMisuse("size must be positive")
    if not profile:
        raise ImpactFormRefused(
            "no measured impact profile: an unmeasured impact is ABSENT, not "
            "zero, and not a power law either")
    pts = tuple((float(n), float(b)) for n, b in profile)
    if list(pts) != sorted(pts):
        raise ImpactFormRefused(
            f"the impact profile must ascend by notional, got {pts}")
    if any(b < 0.0 for _n, b in pts):
        raise ImpactFormRefused(
            "impact beyond the touch cannot be negative: walking further into "
            "a book cannot win price improvement")
    thr = float(threshold_usd)
    if thr < 0.0:
        raise ImpactFormRefused("the touch threshold cannot be negative")
    if pts[0][0] <= thr:
        raise ImpactFormRefused(
            f"the first measured notional {pts[0][0]} is at or below the touch "
            f"threshold {thr}: a point inside the touch cannot measure impact "
            f"BEYOND it")

    if size_usd <= thr:
        return 0.0
    if size_usd > pts[-1][0]:
        raise ImpactOutsideMeasuredRange(
            f"size {size_usd} is above the largest measured notional "
            f"{pts[-1][0]}: impact is not extrapolated. Measure at this size "
            f"or price without an impact term and say so.")

    lo_n, lo_b = thr, 0.0
    for n, b in pts:
        if size_usd <= n:
            if n == lo_n:
                return b
            w = (size_usd - lo_n) / (n - lo_n)
            return lo_b + w * (b - lo_b)
        lo_n, lo_b = n, b
    return pts[-1][1]                                    # pragma: no cover
