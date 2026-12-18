r"""The venue charges a LADDER; the registry held one rung of it. This resolves which.

`G25 CP-TIER-LADDER` (register row, filed 2026-09-28 after Hussain read the XRP
registration and asked why a volume-keyed tier is stored as a fixed figure; the
dated note under ledger addendum 441 is the finding).

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing.** Kraken charges on a ladder keyed to the account's trailing
30-day volume. `CostSchedule.commission_bps` is one scalar. Nothing resolved WHICH
rung applied, so the registry held today's rung and kept holding it: if the account
crossed the 2,500 threshold the venue would charge 60 bps while the registry said
80, for as long as it took a human to notice and commit.

**What the system does in its absence.** `G07 CP-FEE-STATE`
(`execution/account_fee_state.py`) already answers *"which rung had we measured as
of date D"*, and `G08 CP-SURFACE` (`execution/cost_surface.py`) already prints the
measured rung beside the registered figure and says of itself *"reported, never
applied"*. So both halves existed and **neither was consumed for pricing.** The
only detector was the nightly `COST DRIFT` line, which had produced rows for two
days when this was filed (`G11`, addendum 433). A two-day-old detector is not a
control.

**What this does that the register row does not require.** The row asks for a rate
per rung resolved from the measured state. This additionally states **which
direction the error can run and how far**, and REFUSES past a bound derived from
the venue's own window rather than guessing on a stale volume. Both are below.

WHY THE MEASURED FEE IS NOT SIMPLY COPIED — THE RECONCILIATION, NOT A RANKING
==============================================================================
The ledger row already carries `fee_bps: 80.0`, the venue's own statement of what
it charges this account. Copying it into the price would be simpler. Two sources
disagree about whether that is allowed, and the reconciliation is the design:

  * **CLAUDE.md, in terms:** *"The registry changes only by a dated commit, never
    by the loop."* Copying makes the loop the author of a price.
  * **Against that:** the venue's own response is a better primary source than any
    table we could keep, and `rung_as_of` is a bitemporal read — append-only and
    dated — so a past decision re-prices identically forever. The rule's
    reproducibility purpose is already satisfied.

**Both are right about different purposes, so neither wins.** The rule protects
reproducibility AND governance: an 80 -> 60 move changes what every strategy's net
figure means, and that should not land without a dated human act.

**The synthesis: the LADDER is the dated human act, and it PRE-AUTHORISES the
moves.** Committing a ladder says *these are the rates this account may be charged,
and here is the rule for which one applies.* A measurement then moving us along a
pre-authorised ladder needs no new ruling, because the ruling was the ladder. **A
measured rate that is NOT on the committed ladder refuses and escalates** — see the
contradiction check below. So the loop supplies a POSITION and the commit supplies
every RATE, and no rate the estate can charge was ever authored by a loop.

THE LADDER'S PROVENANCE, AND A PUBLIC SOURCE THAT IS REFUTED FOR THIS ACCOUNT
==============================================================================
**Primary source, grade A: the venue's own private `TradeVolume` response**, on
the rows in `data/health/venue_fee_measurements.jsonl` dated 2026-09-26 onward.
Its `fees` block is a complete local description of the ladder around the current
rung:

      fee          the rung in force            0.8000%  ->  80 bps taker
      tiervolume   where that rung STARTS       0
      nextfee      the rung below it            0.6000%  ->  60 bps
      nextvolume   where THAT rung starts       2,500
      minfee       the best rung on the ladder  0.0500%  ->   5 bps
      maxfee       the worst rung               0.8000%  ->  80 bps

**Kraken's PUBLIC fee schedule is grade A as a primary source and REFUTED as a
source for this account.** Addendum 360 measured the next taker rung at 0.6000%
against a published retail schedule reading something else and recorded *"That
public schedule does not apply to this account."* So the ladder here is built from
the account's own response and the public page is not consulted — which is why the
ladder is **INCOMPLETE** and says so: the response names the current rung, the next
rung and the global floor and ceiling, and nothing about the rungs beyond next.
*Dated note, 2026-12-18 (F212 / CL-1110, session A3):* the refutation above is of
its date. Addendum 360 (2026-09-23) refuted a GUESSED public rung (26 bps). The
public page read 2026-12-09 (audit V-110) and 2026-12-18 lists Tier 1 0.40/0.80 and
Tier 2 (USD 2.5K+) 0.30/0.60, which agree with the account's rungs, and Tier 3
0.22/0.38, the rung addendum 379 ruled. So the page now corroborates the ladder. It
is still not the source, because it carries no effective date and is not this
account's own response, and every rate here stays the committed, measured one.
`complete=False` is a declared gap, not an oversight, and `resolve` never invents a
rung it was not told.

*Dated note, 2026-12-14 (F269 / CL-1454, session A8; research/R-CL1454-kraken-aop-rung.md):*
**a second ROUTE, the Assets-on-Platform rung.** Kraken sets the tier by the best
of the account's measures, and AoP is one of them (assessed point-in-time). The act
ruled in addenda 379 and 1596 (USD 20,000 of plain fiat, tier 3, 0.38% taker) would
have made every Kraken lookup raise, because the stated 38 sits on no VOLUME rung.
`FeeLadder.aop_rungs` now holds committed `AopRung`s. `resolve_rung` accepts a
stated rate that is one of them (taker and maker), known by the lookup's date and
cheaper than the volume rung, and names it `route=ROUTE_AOP`. Every other
off-ladder rate still refuses. Addendum 360's refutation of the public page is
NARROWED, not reversed: it was measured against an older schedule, and the page
read 2026-12-02 matches this account's own response at tiers 1-2, so it sources the
ruled AoP rung. The volume rungs keep the account's response as their only source.
The venue's stated rates (taker and maker) identify the rung. From 2026-12-14 the
writer also records the venue's own AoP value (`aop_usd`, CL-1456), which
cross-checks them: an AoP rate stated under the threshold refuses, and an AoP value
above the threshold while the venue still states the volume rate is priced at the
stated, dearer rate, with a NOTE. Kraken's reference does not say whether `fee`
reflects an AoP tier (R-CL778 D4), so that note is the measurement.

WHAT THE LITERATURE DOES AND DOES NOT SUPPORT, GRADED
======================================================
  * **Grade A, and it is why this matters at all:** Novy-Marx & Velikov, *"A
    Taxonomy of Anomalies and Their Trading Costs"* (Review of Financial Studies,
    2016) — peer-reviewed and much replicated: whether an anomaly survives is
    decided by the cost specification, not only by the signal. An over-stated cost
    kills real edge. That is exactly the failure direction below.
  * **Grade A, on the time axis:** Fowler's bitemporal patterns and Snodgrass's
    valid-time/transaction-time split, already the registry's design and already
    cited in addendum 431. They give the rule this module obeys: resolve on what
    was KNOWN by the lookup date, never on the newest row.
  * **Grade E, stated as such: there is no peer-reviewed treatment of a STALE
    volume-fee tier inside a backtest cost model.** The market-microstructure
    literature on maker-taker and volume-tiered pricing is about routing incentives
    and liquidity supply, not about the accounting staleness of one's own tier. So
    the mechanism below is engineering pre-registered as an experiment, and it is
    marked E rather than dressed in a citation that does not cover it.
  * **Grade C and not leaned on:** broker marketing pages describing tiers. Not
    used; the account's own response supersedes them, per addendum 360.

THE ERROR IS ONE-SIDED TODAY, AND THAT IS PROVEN FROM THE RESPONSE
===================================================================
`maxfee` is **0.8000%, equal to `fee`.** So the registered 80 bps IS the ladder's
worst rung, and for BTC-USD and XRP-USD the registry **cannot under-charge** — the
true rate is in `[minfee, maxfee]` = `[5, 80]` and sits at the top. This is not an
argument, it is the venue's own field.

That settles the direction the addendum-441 note asserted and gives both halves a
number:

      UNDER-charging  loses real money      IMPOSSIBLE while the rung is the ceiling
      OVER-charging   loses OPPORTUNITY     bounded at maxfee - minfee = 75 bps

and 75 bps of possible over-charge is what addendum 362's **32 false negatives**
were counted against. **A gate's worst case therefore does not widen at all while
the resolved rung is the ceiling** — the whole uncertainty lies below the point, on
the side a worst case does not read. The moment a measurement puts us BELOW the
ceiling that reverses: the volume could fall back, the rate could rise toward the
ceiling again, and the high side becomes live. `resolve` returns both bounds so a
caller can never read the one-sided case as if it were symmetric.

THE STALENESS BOUND IS THE VENUE'S OWN WINDOW, NOT A ROUND NUMBER
==================================================================
`MAX_STALENESS_DAYS = 30`, **derived**: Kraken's fee keys on the *trailing 30-day*
volume (the response's own `volume` field). A measurement more than 30 days before
the priced date describes a window sharing **no days** with the priced one, so it
constrains today's rate not weakly but not at all. Past that bound `resolve` stops
using the volume and falls back to the declared rung with the full ladder interval,
naming the staleness. Inside the bound the overlap shrinks day by day and the
module does NOT pretend to model that decay — stated as a gap rather than
interpolated, because the volume traded in the gap is not in this ledger.

**Why a fall-back and not a raise.** Every date before 2026-09-26 has no
measurement at all, so raising would make the registry unable to price its own
history — a regression, and the register row is not a licence to cause one. The
fall-back is declared, carries the interval, and says which basis it used, so a
reader can never mistake it for a measurement. That is the no-silent-default rule
honoured by NAMING the default, which is what it asks.

THE CONTRADICTION CHECK — R4 CLAUSE (a), AS CODE
==================================================
R4: *"a contradiction between two owners IS the finding, not a question about which
owner is right."* Two owners state the rate here: the committed ladder (via the
measured volume) and the measured `fee_bps`. If they disagree, `resolve` raises
`LadderContradiction` rather than picking one. **This is the check that would have
caught addendum 360 mechanically** — a published schedule that does not apply to
this account is exactly a ladder disagreeing with a measured fee, and it took a
human reading to find.

ONE QUALIFICATION THE BREAK-TESTING FORCED, STATED RATHER THAN BURIED
======================================================================
The synthesis above says *"no rate the estate can charge was ever authored by a
loop."* **On the measurement day itself that is too strong, and the code is the
honest version rather than the docstring's slogan.** At `staleness == 0` the venue
has stated the rate for the priced date, and `resolve_rung` returns
`rung.taker_bps` — the measured figure — as a point. It is admitted only inside
the committed `[floor, ceiling]`, and a measured rate outside that span raises
`LadderContradiction`. So the commit BOUNDS every rate rather than enumerating
every rate, which is weaker than the slogan and is what is actually true.

Why the weaker form is still the right one: the alternative found by break-testing
was worse. The first draft tested ladder-incompleteness before staleness, so a
response saying TODAY that the fee is 60 bps at a volume above the last named rung
was discarded and returned as the interval `[5, 60]` with no point — an
incompleteness eating a fact it does not bear on.

WHAT BREAK-TESTING THIS MODULE FOUND, BEFORE ANY TEST WAS WRITTEN
==================================================================
Three defects, all in the design rather than in the arithmetic, all recorded at
their sites:

  1. **The ladder was applied to dates before it was recorded.** A June-2026
     lookup widened to `[5, 80]` on knowledge nobody had. Fixed by the
     `recorded_at` gate, which now runs first and yields the **non-regression
     property worth having: every lookup dated before 2026-09-26 prices exactly
     as it did before this module existed.**
  2. **A same-day measurement was discarded above the last known rung**, as above.
  3. **The registration-on-the-ladder check ran before the date gate**, so a
     superseded schedule whose rate is off today's ladder — BTC-USD v1's 40 bps —
     would have refused to price at all. The registry losing the ability to price
     its own history is a worse defect than the one the check exists to catch.

None was found by reading the code. Each was found by asking what the function
returns for a date, a volume or a schedule version it was not written with in
mind, which is the routine the register row's own done-when does not require.

DETERMINISM
=============
No wall clock anywhere. `known_by` is required on every entry point, exactly as in
`account_fee_state`, and there is no default that would read a clock.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import List, Optional, Tuple

#: Kraken keys its fee on the TRAILING 30-DAY volume — the `volume` field of the
#: private TradeVolume response. A measurement older than the window describes a
#: period sharing no days with the priced date, so it constrains nothing.
#: DERIVED from the venue's own window definition; not a chosen round number.
MAX_STALENESS_DAYS = 30

#: What `basis` can say. A resolution always says which of the two it used.
BASIS_MEASURED = "measured"      # a volume from the ledger picked the rung
BASIS_DECLARED = "declared"      # no usable volume; the ladder's declared rung

#: F269 / CL-1454: the ROUTE a measured rung was reached by, where it was not the
#: volume ladder. `RungResolution.route` is None on every resolution the volume
#: ladder made, exactly as before this build, and `ROUTE_AOP` where the venue
#: stated a committed Assets-on-Platform rung cheaper than the volume rung.
ROUTE_AOP = "assets_on_platform"


class LadderContradiction(Exception):
    """The committed ladder and the measured fee disagree about the rate.

    R4 clause (a): the contradiction IS the finding. Deliberately not resolved in
    favour of either owner — a ladder that silently yielded to a measurement would
    be the loop authoring a price, and a ladder that silently overrode one would
    be a stale table beating the venue.
    """


class LadderMisuse(Exception):
    """A ladder that cannot be resolved against, or a lookup with no date."""


@dataclass(frozen=True)
class LadderRung:
    """One rung: the rate that applies from `from_volume` upward.

    `from_volume` is INCLUSIVE and denominated in the ladder's own
    `volume_currency`. Kraken's `tiervolume` and `nextvolume` are exactly this.
    """

    from_volume: float
    taker_bps: float
    maker_bps: Optional[float]
    basis: str

    def __post_init__(self):
        if self.from_volume < 0:
            raise LadderMisuse(f"a rung cannot start below zero volume: "
                               f"{self.from_volume}")
        if self.taker_bps < 0:
            raise LadderMisuse(f"a negative taker rate is not a rebate this "
                               f"estate models: {self.taker_bps}")
        if not self.basis:
            raise LadderMisuse(
                "R1: a rung carries its provenance in the same breath as its "
                "rate. A blank basis is the failure R1 exists to prevent.")


@dataclass(frozen=True)
class AopRung:
    """A rung the venue grants on the account's Assets on Platform, not its volume.

    F269 / CL-1454. Kraken Pro sets the tier by *"the best of three measures"*
    (its blog, 2026-07-09); in this account's region the two that count are 30-day
    spot volume and AoP, the *"current USD value of eligible holdings ... including
    fiat"*, assessed point-in-time. `from_aop_usd` is that USD value at which the
    rung starts (inclusive).

    **`recorded_at` is the rung's own commit date, and it gates like the ladder's**:
    a lookup known before it could not have known the rung, so a stated rate equal
    to it then is the contradiction it always was. Its own date and not the
    ladder's, because the volume rungs (2026-09-26) and an AoP rung are committed
    by different acts, and stamping the new rung with the old date would apply it
    to decisions taken before anyone committed it.
    """

    from_aop_usd: float
    taker_bps: float
    maker_bps: Optional[float]
    basis: str
    recorded_at: date

    def __post_init__(self):
        if not self.from_aop_usd > 0:
            raise LadderMisuse(
                f"an AoP rung must start above zero USD: {self.from_aop_usd}. A "
                "rung at zero would be every account's rung, which is the volume "
                "ladder's bottom rung, not an AoP route")
        if self.taker_bps < 0:
            raise LadderMisuse(f"a negative taker rate is not a rebate this "
                               f"estate models: {self.taker_bps}")
        if not self.basis:
            raise LadderMisuse(
                "R1: an AoP rung carries its provenance in the same breath as its "
                "rate. A blank basis is the failure R1 exists to prevent.")
        if not isinstance(self.recorded_at, date):
            raise LadderMisuse("an AoP rung needs the date it was committed")


@dataclass(frozen=True)
class FeeLadder:
    """The rates this account may be charged, and the rule for which applies.

    **Committing one is the governance act that pre-authorises every rate on it.**
    A measurement may move the estate between these rungs and may never introduce
    a rate that is not here.

    `complete=False` says the rungs above the last known one are NOT known — for
    Kraken the private response names the current rung, the next rung, and the
    global floor and ceiling, and nothing else. Resolution above the last known
    rung then returns an INTERVAL rather than a point, because naming a point
    would be inventing the rung.
    """

    venue: str
    account_class: str
    volume_currency: str
    rungs: Tuple[LadderRung, ...]
    floor_taker_bps: float          # the venue's `minfee` — the best rung
    ceiling_taker_bps: float        # the venue's `maxfee` — the worst rung
    complete: bool
    recorded_at: date
    basis: str
    max_staleness_days: int = MAX_STALENESS_DAYS
    #: F269 / CL-1454: the committed rungs reached through Assets on Platform.
    #: Empty means the ladder is keyed on volume alone, exactly as before.
    aop_rungs: Tuple[AopRung, ...] = ()

    def __post_init__(self):
        if not self.rungs:
            raise LadderMisuse("a ladder with no rungs cannot resolve anything")
        vols = [r.from_volume for r in self.rungs]
        if vols != sorted(vols):
            raise LadderMisuse(f"rungs must ascend by from_volume: {vols}")
        if len(set(vols)) != len(vols):
            raise LadderMisuse(f"two rungs starting at the same volume is a "
                               f"mis-registration, not a tie to break: {vols}")
        if vols[0] != 0.0:
            raise LadderMisuse(
                f"the ladder must cover volume 0 — a new account starts there "
                f"and a gap at the bottom would resolve to nothing. Lowest rung "
                f"starts at {vols[0]}.")
        if self.floor_taker_bps > self.ceiling_taker_bps:
            raise LadderMisuse(
                f"floor {self.floor_taker_bps} above ceiling "
                f"{self.ceiling_taker_bps}: the venue's minfee cannot exceed its "
                f"maxfee, so one of the two was read from the wrong field")
        for r in self.rungs:
            if not (self.floor_taker_bps <= r.taker_bps <= self.ceiling_taker_bps):
                raise LadderMisuse(
                    f"rung at {r.from_volume} charges {r.taker_bps} bps, outside "
                    f"the venue's own [{self.floor_taker_bps}, "
                    f"{self.ceiling_taker_bps}] — a rung off its own ladder")
        if not self.basis:
            raise LadderMisuse("R1: a ladder carries its provenance. Never blank.")
        # F269 / CL-1454. **The venue's stated rate is what identifies an AoP
        # rung**: TradeVolume reports a fee and a 30-day volume and no AoP figure
        # (research/R-CL1454-kraken-aop-rung.md), so two committed AoP rungs at
        # one taker rate could not be told apart, and that is refused here rather
        # than broken as a tie at resolution.
        aop_usd = [g.from_aop_usd for g in self.aop_rungs]
        if aop_usd != sorted(aop_usd) or len(set(aop_usd)) != len(aop_usd):
            raise LadderMisuse(f"AoP rungs must strictly ascend by from_aop_usd: "
                               f"{aop_usd}")
        aop_taker = [g.taker_bps for g in self.aop_rungs]
        if len(set(aop_taker)) != len(aop_taker):
            raise LadderMisuse(
                f"two AoP rungs at one taker rate {aop_taker}: the stated rate is "
                "the only thing that identifies an AoP rung, so they could not be "
                "told apart")
        # **No span check on the AoP rungs here, deliberately.** The first draft
        # refused an AoP rung outside [floor, ceiling] and broke
        # `test_a_contradiction_propagates_out_of_the_surface_rather_than_becoming_a_note`,
        # which derives a hypothetical ladder (ceiling 30) by `replace()` and
        # carries the committed 38 bps rung with it. Resolution already refuses
        # any stated rate outside [floor, ceiling] BEFORE it asks about AoP, so
        # an off-span AoP rung can never be matched; the committed rung's own
        # shape is pinned by `tests/test_cl1454_aop_rung.py`.

    # ------------------------------------------------------------------ reading
    def aop_rung_stated(self, taker_bps: float, maker_bps: Optional[float], *,
                        known_by: date) -> Optional[AopRung]:
        """The committed AoP rung the venue's stated rates name, as known by then.

        F269 / CL-1454. Matched on the TAKER rate and, where both sides carry
        one, the MAKER rate too: Kraken's tier 3 is 0.22% maker / 0.38% taker,
        and a stated pair that matches on one leg only is not that rung. A rung
        committed after `known_by` is not known then and is not matched. None
        means the stated rates name no committed AoP rung.
        """
        for g in self.aop_rungs:
            if g.recorded_at > known_by:
                continue
            if abs(g.taker_bps - taker_bps) > 1e-9:
                continue
            if (g.maker_bps is not None and maker_bps is not None
                    and abs(g.maker_bps - maker_bps) > 1e-9):
                continue
            return g
        return None

    def rung_for_volume(self, volume: float) -> LadderRung:
        """The highest KNOWN rung whose `from_volume` does not exceed `volume`."""
        if volume < 0:
            raise LadderMisuse(f"negative 30-day volume: {volume}")
        chosen = self.rungs[0]
        for r in self.rungs:
            if r.from_volume <= volume:
                chosen = r
            else:
                break
        return chosen

    def beyond_last_known(self, volume: float) -> bool:
        """Is this volume past the last rung the ladder actually knows?

        Only meaningful while `complete` is False. At or above the last known
        rung's start the true rate may be that rung's or any cheaper one, so the
        answer is an interval and `taker_bps` is None.
        """
        return (not self.complete) and volume >= self.rungs[-1].from_volume

    @property
    def span_bps(self) -> float:
        """How far a resolution can be wrong in the worst case, end to end."""
        return self.ceiling_taker_bps - self.floor_taker_bps


@dataclass(frozen=True)
class RungResolution:
    """Which rung applied, how sure we are, and which way the error runs.

    `taker_bps` is None exactly where the ladder cannot name a point — above its
    last known rung while incomplete. `low_bps` and `high_bps` always bound the
    true rate, and they are **NOT symmetric about the point**: see the module
    docstring on the one-sided case, which is today's case.
    """

    taker_bps: Optional[float]
    point_bps: float                  # the best single estimate, always present
    low_bps: float
    high_bps: float
    basis: str
    measured_on: Optional[date]
    staleness_days: Optional[int]
    volume_30d: Optional[float]
    ladder_span_bps: float
    note: str
    #: F269 / CL-1454: None where the volume ladder made the resolution (every
    #: resolution before this build), `ROUTE_AOP` where a committed AoP rung did.
    route: Optional[str] = None

    @property
    def is_point(self) -> bool:
        return self.low_bps == self.high_bps

    @property
    def opportunity_bps(self) -> float:
        """How much we may be OVER-charging: the room below the point.

        The false-negative exposure, as a number. This is what addendum 362's
        32 false negatives were counted against, and what was unbounded before.
        """
        return self.point_bps - self.low_bps

    @property
    def exposure_bps(self) -> float:
        """How much we may be UNDER-charging: the room above the point.

        **Zero is the claim that matters**, and while the resolved rung is the
        ladder's ceiling it is provably zero. A gate reads this side.
        """
        return self.high_bps - self.point_bps


def resolve_rung(ladder: FeeLadder, *, venue: str, instrument: str,
                 known_by: date, declared_taker_bps: float,
                 root: Optional[str] = None) -> RungResolution:
    """Which rung applied to `instrument`, as known by `known_by`.

    **A RECORD-TIME read, threaded not clocked.** `known_by` is required; there is
    no default, because a default would have to read a clock and CLAUDE.md's
    determinism rule forbids that inside a decision path.

    `declared_taker_bps` is the schedule's own registered figure — the rung that
    applies when no usable measurement exists. It is passed in rather than read
    from the ladder so that the caller's registered rate and the ladder are
    CHECKED against each other rather than assumed to agree.
    """
    if not isinstance(known_by, date):
        raise LadderMisuse(
            "known_by must be a date: this is a bitemporal read and there is no "
            "clock here to fall back on")
    # **THE LADDER IS ITSELF RECORDED-AT DATED, and that gate comes first.**
    # A decision taken before the ladder was measured could not have known it, so
    # applying it would be the retroactive change to record-time information
    # Fowler names in terms — the very thing `G16` opened a v2 to avoid. Found by
    # break-testing this module, not by reading it: the first draft happily
    # resolved a June-2026 lookup against a ladder recorded in September and
    # widened its interval to [5, 80] on knowledge nobody had.
    #
    # The consequence is the non-regression property worth stating: **every
    # lookup dated before 2026-09-26 prices EXACTLY as it did before this
    # module existed**, point and interval both.
    if known_by < ladder.recorded_at:
        return RungResolution(
            taker_bps=declared_taker_bps, point_bps=declared_taker_bps,
            low_bps=declared_taker_bps, high_bps=declared_taker_bps,
            basis=BASIS_DECLARED, measured_on=None, staleness_days=None,
            volume_30d=None, ladder_span_bps=ladder.span_bps,
            note=(f"the ladder was not recorded until {ladder.recorded_at}, after "
                  f"the priced date {known_by}. Nothing about it was known then, "
                  f"so neither its rungs nor its span is applied and the "
                  f"registered {declared_taker_bps} bps stands exactly as before."))

    # **AFTER the gate, deliberately.** A pre-ladder schedule's rate need not be a
    # rung on a ladder measured later — BTC-USD v1 charged 40 bps, which is not on
    # this ladder at all — and raising on it would be judging the past by an
    # artifact that did not exist then. The first draft checked this first and
    # would have refused to price any superseded schedule whose rate fell outside
    # today's span, which is the registry losing the ability to price its own
    # history. Found by break-testing.
    if not (ladder.floor_taker_bps <= declared_taker_bps
            <= ladder.ceiling_taker_bps):
        raise LadderContradiction(
            f"the registered rate {declared_taker_bps} bps for {venue}/"
            f"{instrument} is not on its own ladder "
            f"[{ladder.floor_taker_bps}, {ladder.ceiling_taker_bps}]. R4 clause "
            "(a): the contradiction is the finding — either the registration or "
            "the ladder is wrong, and this does not choose.")

    # **THE LEDGER READER IS IMPORTED HERE, NOT AT MODULE LEVEL**, and the reason
    # is structural rather than stylistic: `cost_registry` owns the ladder's rates
    # and so imports this module, while `account_fee_state` reads a ledger through
    # `venue_fee_measure`, which imports `cost_registry`. A module-level import
    # closes that ring and the whole execution package fails to load. Deferring it
    # to call time breaks the cycle at the only edge that is not load-bearing: this
    # module needs the reader when it RESOLVES, never when it is defined.
    from . import account_fee_state as afs
    kwargs = {} if root is None else {"root": root}
    try:
        rung = afs.rung_as_of(venue, instrument, known_by=known_by, **kwargs)
    except afs.FeeRungAbsent as exc:
        return _declared(ladder, declared_taker_bps,
                         why=f"no measured rung as of {known_by} "
                             f"({str(exc)[:90]})")

    stale = (known_by - rung.measured_on).days
    if rung.volume_30d is None:
        return _declared(
            ladder, declared_taker_bps,
            why=f"the rung measured {rung.measured_on} carries no 30-day volume, "
                "so it cannot pick a rung — the rate is not copied from it, "
                "deliberately")
    if stale > ladder.max_staleness_days:
        return _declared(
            ladder, declared_taker_bps,
            why=f"the newest rung as of {known_by} was measured "
                f"{rung.measured_on}, {stale} days earlier — past the venue's own "
                f"{ladder.max_staleness_days}-day fee window, so its volume and "
                f"the priced window share no days and it constrains nothing")

    if not (ladder.floor_taker_bps <= rung.taker_bps <= ladder.ceiling_taker_bps):
        raise LadderContradiction(
            f"{venue}/{instrument}: the venue measured {rung.taker_bps} bps on "
            f"{rung.measured_on}, which is not on the committed ladder "
            f"[{ladder.floor_taker_bps}, {ladder.ceiling_taker_bps}]. R4 clause "
            "(a) — a measured rate off its own ladder is the finding, and the "
            "ladder is what pre-authorises every rate the estate may charge, so "
            "this one is not authorised and is not substituted.")

    picked = ladder.rung_for_volume(rung.volume_30d)
    route = None

    # **R4 CLAUSE (a) RUNS BEFORE EVERY RESOLUTION BRANCH.** Both owners have
    # stated a rate; disagreement is the finding, not a question about which is
    # right. The first version put this AFTER the same-day branch, so a ladder
    # disagreeing with the venue on the measurement day itself — the single most
    # important case, and addendum 360's exact shape — was silently accepted.
    # `test_a_ladder_disagreeing_with_a_measured_fee_raises_addendum_360s_shape`
    # found it by running.
    #
    # F269 / CL-1454: **the ladder now has a second route, and the check asks
    # both before it raises.** Kraken sets the tier by the best of the account's
    # measures (its blog, 2026-07-09), so a stated rate below the volume rung is
    # NOT a contradiction when it is a committed AoP rung (taker AND maker),
    # known by this date, and cheaper than the volume rung (best-of, never
    # dearer). Anything else still raises: a rate on neither route is the finding
    # it always was. **Where the row carries the venue's own AoP value** (F269 /
    # CL-1456: the writer asks `fee_schedule` from 2026-12-14 and records
    # `inputs.domain_assets_on_platform` as `aop_usd`), an AoP rate stated with an
    # AoP value under the rung's threshold is a contradiction too. Rows written
    # before that carry None, and the stated rates alone identify the rung.
    if abs(picked.taker_bps - rung.taker_bps) > 1e-9 \
            and not ladder.beyond_last_known(rung.volume_30d):
        aop = ladder.aop_rung_stated(rung.taker_bps, rung.maker_bps,
                                     known_by=known_by)
        aop_seen = rung.aop_usd
        if aop is not None and aop.taker_bps < picked.taker_bps \
                and (aop_seen is None or aop_seen >= aop.from_aop_usd):
            picked = LadderRung(from_volume=picked.from_volume,
                                taker_bps=aop.taker_bps,
                                maker_bps=aop.maker_bps, basis=aop.basis)
            route = ROUTE_AOP
        else:
            why_not = ""
            if aop is not None and aop_seen is not None \
                    and aop_seen < aop.from_aop_usd:
                # F269 / CL-1456: two of the venue's own fields disagree. Its
                # stated rate is the AoP rung's, and its stated AoP is under
                # that rung's threshold. R4 (a): the finding, not a choice.
                why_not = (f" The rate is the committed AoP rung's, but the same "
                           f"row states Assets on Platform of USD {aop_seen}, "
                           f"under that rung's USD {aop.from_aop_usd}.")
            elif ladder.aop_rungs:
                why_not = (" Nor is it a committed Assets-on-Platform rung known "
                           f"by {known_by} (taker and maker both checked).")
            raise LadderContradiction(
                f"{venue}/{instrument}: the committed ladder puts a 30-day volume "
                f"of {rung.volume_30d} on the {picked.taker_bps} bps rung, and the "
                f"venue measured {rung.taker_bps} bps on {rung.measured_on}."
                f"{why_not} R4 clause (a) "
                "— this is the finding, not a question about which owner is right. "
                "Addendum 360 found exactly this shape by hand: a schedule that does "
                "not apply to this account.")
    aop_words = (
        f" through Assets on Platform: the venue's stated {picked.taker_bps} bps "
        f"is the committed AoP rung ({picked.basis[:120]}), cheaper than the "
        f"volume rung, which is the venue's best-of-the-measures rule"
        if route == ROUTE_AOP else "")
    # F269 / CL-1456: the venue's fee may not reflect an AoP tier (R-CL778 D4,
    # unanswered by Kraken's reference). Where the row's own AoP is at or above a
    # committed AoP rung cheaper than the rate stated, the stated, DEARER rate is
    # priced (an over-charge, never an under-charge) and the note says so, so the
    # first such row is the measurement R-CL778 D4 asked for. Not a raise: halting
    # every Kraken price on the venue's reporting would be the failure F269 fixed.
    if route is None and rung.aop_usd is not None:
        unsurfaced = [g for g in ladder.aop_rungs
                      if g.recorded_at <= known_by
                      and rung.aop_usd >= g.from_aop_usd
                      and g.taker_bps < rung.taker_bps]
        if unsurfaced:
            g = unsurfaced[-1]
            aop_words = (
                f". NOTE (R-CL778 D4): the same row states Assets on Platform of "
                f"USD {rung.aop_usd}, at or above the committed USD "
                f"{g.from_aop_usd} rung ({g.taker_bps} bps), and the venue still "
                f"states {rung.taker_bps} bps: its stated fee does not reflect the "
                f"AoP tier, so the stated, dearer rate is priced")

    # **STALE == 0 IS THE VENUE'S OWN WORD AND IT COMES FIRST.** The first draft
    # tested `beyond_last_known` before this, so a response saying TODAY that the
    # fee is 60 bps at a volume above the last named rung was thrown away and
    # returned as the interval [5, 60] with no point. Found by break-testing:
    # discarding a same-day measurement because the ladder is incomplete above it
    # is the incompleteness eating a fact it does not bear on.
    if stale == 0:
        agrees = (not ladder.beyond_last_known(rung.volume_30d)
                  and abs(picked.taker_bps - rung.taker_bps) <= 1e-9)
        return RungResolution(
            taker_bps=rung.taker_bps, point_bps=rung.taker_bps,
            low_bps=rung.taker_bps, high_bps=rung.taker_bps,
            basis=BASIS_MEASURED, measured_on=rung.measured_on,
            staleness_days=0, volume_30d=rung.volume_30d,
            ladder_span_bps=ladder.span_bps,
            note=(f"measured on the priced date itself: the venue states "
                  f"{rung.taker_bps} bps at a 30-day volume of "
                  f"{rung.volume_30d} {ladder.volume_currency}"
                  + (f", and the committed ladder's {picked.taker_bps} bps rung "
                     f"agrees{aop_words}" if agrees else
                     f" (above the last rung the ladder names, so the ladder does "
                     f"not speak; the rate is within its declared span and the "
                     f"venue's own word stands)")
                  + ". No staleness window, so this is a point."),
            route=route)

    if ladder.beyond_last_known(rung.volume_30d):
        # The response named no rung above this one, so the rate is this rung's
        # or cheaper. Naming a point here would be inventing the rung.
        return RungResolution(
            taker_bps=None, point_bps=picked.taker_bps,
            low_bps=ladder.floor_taker_bps, high_bps=picked.taker_bps,
            basis=BASIS_MEASURED, measured_on=rung.measured_on,
            staleness_days=stale, volume_30d=rung.volume_30d,
            ladder_span_bps=ladder.span_bps,
            note=(f"30-day volume {rung.volume_30d} {ladder.volume_currency} is at "
                  f"or above the last rung the venue's response named "
                  f"({picked.from_volume}), and the ladder is INCOMPLETE: the true "
                  f"rate is this rung's {picked.taker_bps} bps or cheaper, and no "
                  f"point is claimed. Measured {rung.measured_on}, {stale} day(s) "
                  f"before the priced date."))

    # Inside the window. The volume may have moved either way since, so the rate
    # is somewhere on the ladder — bounded by the venue's own floor and ceiling.
    # **The module docstring's one-sided case falls out here**: where the picked
    # rung IS the ceiling, `high` equals the point and a gate's worst case is
    # untouched.
    return RungResolution(
        taker_bps=None, point_bps=picked.taker_bps,
        low_bps=ladder.floor_taker_bps, high_bps=ladder.ceiling_taker_bps,
        basis=BASIS_MEASURED, measured_on=rung.measured_on,
        staleness_days=stale, volume_30d=rung.volume_30d,
        ladder_span_bps=ladder.span_bps,
        route=route,
        note=(f"30-day volume {rung.volume_30d} {ladder.volume_currency} measured "
              f"{rung.measured_on} puts this on the {picked.taker_bps} bps rung"
              f"{aop_words}; "
              + ("an AoP tier is assessed point-in-time and lapses the moment the "
                 "balance's USD value falls under its threshold (Kraken), so the "
                 "high side is the ladder's ceiling, not this rung; "
                 if route == ROUTE_AOP else "")
              + f"{stale} day(s) stale, inside the venue's "
              f"{ladder.max_staleness_days}-day window. The volume traded in "
              f"those days is not in this ledger, so the decay of that overlap is "
              f"NOT modelled — the bound is the ladder's own "
              f"[{ladder.floor_taker_bps}, {ladder.ceiling_taker_bps}]."))


def _declared(ladder: FeeLadder, declared_taker_bps: float, *,
              why: str) -> RungResolution:
    """The registered rung, named as such, and **a POINT rather than a span.**

    **Not a silent default:** the basis says `declared`, the note says why no
    measurement was used, and the note names the ladder's span so a reader sees
    the risk that is not quantified.

    WHY THE BAND DOES NOT WIDEN HERE, WHICH THE FIRST VERSION GOT WRONG
    ===================================================================
    The first version returned the ladder's full `[floor, ceiling]` on this path,
    reasoning that without a volume the rate could be anywhere. `mc_cost_band`'s
    I4 caught it, and running the failure down showed the reasoning was backwards
    in two ways.

      * **It lets the ladder override the registry.** A human committed the
        declared rate as the rate. Reporting it as possibly-the-ceiling substitutes
        the ladder's span for that commit, and the ladder is not senior to it.
      * **It punishes strategies for OUR failure to measure.** Widening the worst
        case toward the ceiling makes a cell fail for want of a measurement nobody
        took — manufacturing the false negatives `G25` exists to bound.

    With no usable measurement the registered figure is the estate's only evidence,
    and `G25`'s job is to CONSUME measurements, not to inflate bands where there
    are none. So this path is byte-identical to pre-`G25` behaviour, which is the
    non-regression property worth having: **the build moves a number only where a
    measurement moved it.** The span still bounds the measured-but-stale case,
    which is where an unbounded error actually lived.
    """
    return RungResolution(
        taker_bps=declared_taker_bps, point_bps=declared_taker_bps,
        low_bps=declared_taker_bps, high_bps=declared_taker_bps,
        basis=BASIS_DECLARED, measured_on=None, staleness_days=None,
        volume_30d=None, ladder_span_bps=ladder.span_bps,
        note=(f"DECLARED rung {declared_taker_bps} bps, not a measurement: {why}. "
              f"The committed ladder spans [{ladder.floor_taker_bps}, "
              f"{ladder.ceiling_taker_bps}] and the true rate is somewhere on it, "
              f"but with no volume there is nothing to place it — so the band is "
              f"NOT widened toward the ceiling and the registered figure stands "
              f"as a point, exactly as it did before G25. The unquantified risk is "
              f"this note."))


# ---------------------------------------------------------------- where it lives
# **THE LADDER ITSELF IS NOT HERE, AND THAT IS NOT TIDINESS.**
# `tests/test_cost_registry_conformance.py`
# `test_t1b_cost_rates_outside_the_registry_match_the_frozen_inventory` scans every
# module under `adaptive_apex/` for a written-down cost rate and holds the list as
# a RATCHET: it may shrink, never grow. The first draft of this module carried
# Kraken's 80 / 60 / 5 bps rungs and the check caught it on the first full run.
#
# It was right. A ladder is a set of RATES, and CLAUDE.md's cost section is
# unambiguous about where rates live: *"`execution/cost_registry.py` is the single
# source."* A second module holding rates is R-002's own shape, whatever it is
# called.
#
# So `KRAKEN_SPOT_RETAIL_LADDER`, `LADDERS`, `ladder_for` and `laddered_pairs` are
# in `cost_registry.py` beside every other registered rate, and this module holds
# the RULE for choosing among them and no rate of its own. The split is the point:
# **changing a rate is a registry commit; changing the rule is a change here.**
