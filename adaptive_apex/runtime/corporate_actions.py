"""Corporate actions from reference data — family A6.

Built 2026-08-07 (M14 Step 1, tranche 3). A6-1, A6-2 and A6-4 all failed on the
same absence: Apex had no concept of a corporate action, and a repo-wide search
for one found nothing outside the scenario record schema.

WHAT APEX DID INSTEAD, AND WHY IT WAS NOT ENOUGH
--------------------------------------------------
Open item #47's ingest gate already refuses a 4:1 split: the price falls 75%
overnight and the outlier check reports `PLAUSIBILITY_FAILED` at some large
sigma. So Apex was **fail-safe on the split bar** and had nothing to show for
it — the same shape Domain A found everywhere. A6-1 states the cost of that
precisely:

> *"an unadjusted split looks **exactly** like a crash to a dip-buying rule"*

A refusal that cannot tell the two apart is a refusal that will also reject the
crash you wanted to trade, and will keep rejecting the split every day until
somebody fixes the data. **Attribution, not refusal, is what was missing.**

WHAT THIS DOES AND DELIBERATELY DOES NOT DO
---------------------------------------------
It **attributes**: given reference data saying a 4:1 split is effective today,
it reports that the observed move is explained by it and by how much it is not.

It does **not adjust the price series.** Silently rewriting a vendor's prices
would hide the fact that the vendor sent unadjusted data, which is the
condition A6-1 is about — and the corrected series would then look like every
other series, so nothing downstream could tell it had been touched. Adjustment
is a data-vendor responsibility; this module makes the discrepancy visible and
stops the decision path reading it as a signal.

BITEMPORAL, FOR THE REASON THE COST REGISTRY IS
-------------------------------------------------
`effective_date` is when the action happened in the world; `recorded_at` is when
Apex learned of it. A split Apex is told about on Tuesday did not help the
decision it made on Monday, and a register that could not express that would
let a backtest resolve corporate actions it could not have known. Same rule,
same two dates, same reason as `execution/cost_registry.py`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Optional

#: Event kinds. Named here so a recorder cannot invent a second spelling.
EVENT_CORPORATE_ACTION = "CORPORATE_ACTION"
EVENT_DELISTED = "DELISTED"
EVENT_IDENTIFIER_CHANGED = "IDENTIFIER_CHANGED"
EVENT_POSITION_FLAGGED = "POSITION_FLAGGED"

#: How far the observed price may sit from the price the action predicts before
#: the move stops being "explained by" it. **Chosen a priori.** A split ratio is
#: exact, so the residual is the instrument's genuine move on the day, and 5%
#: is a day's ordinary range for a liquid equity rather than a measured figure —
#: no distribution of Apex's own residuals exists, because Apex has never
#: processed a corporate action. PROVISIONAL; a constructor argument for that
#: reason.
DEFAULT_RESIDUAL_TOLERANCE = 0.05


class CorporateActionType(str, Enum):
    SPLIT = "SPLIT"
    DIVIDEND = "DIVIDEND"
    IDENTIFIER_CHANGE = "IDENTIFIER_CHANGE"
    DELISTING = "DELISTING"


class CorporateActionMisuse(Exception):
    """The register was asked for something it cannot answer, or given
    something it cannot store. Raised rather than defaulted — a corporate
    action resolved to a guess is worse than one that is absent."""


@dataclass(frozen=True)
class CorporateAction:
    """One action, as reference data reported it."""
    instrument_id: str
    action_type: CorporateActionType
    effective_date: date
    recorded_at: date
    source: str
    #: SPLIT only. Shares AFTER per share BEFORE — 4.0 for a 4-for-1. Price is
    #: divided by it, so the expected price ratio is 1/ratio.
    ratio: Optional[float] = None
    #: DIVIDEND only, per share, in the instrument's own currency.
    amount_per_share: Optional[float] = None
    #: IDENTIFIER_CHANGE only.
    new_identifier: Optional[str] = None

    def __post_init__(self):
        if not self.source:
            raise CorporateActionMisuse(
                f"{self.instrument_id} {self.action_type.value}: no source. "
                "R1 — a corporate action with no stated reference-data source "
                "is one nobody can check at the moment it explains away a "
                "75% price fall.")
        if self.recorded_at < self.effective_date:
            # Legitimate and common — an action is usually announced before it
            # happens. Flagged only to make the opposite case explicit below.
            pass
        if self.action_type is CorporateActionType.SPLIT:
            if not self.ratio or self.ratio <= 0:
                raise CorporateActionMisuse(
                    f"{self.instrument_id}: a SPLIT needs a positive ratio")
        if self.action_type is CorporateActionType.DIVIDEND:
            if self.amount_per_share is None or self.amount_per_share <= 0:
                raise CorporateActionMisuse(
                    f"{self.instrument_id}: a DIVIDEND needs a positive amount")
        if self.action_type is CorporateActionType.IDENTIFIER_CHANGE:
            if not self.new_identifier:
                raise CorporateActionMisuse(
                    f"{self.instrument_id}: an IDENTIFIER_CHANGE needs a new "
                    "identifier — without it the position has nowhere to go")

    def known_by(self, as_of: date) -> bool:
        return self.recorded_at <= as_of

    def expected_price(self, prior_price: float) -> Optional[float]:
        """What the price should be after this action, absent any market move.

        Returns None for actions with no price effect — an identifier change
        and a delisting move no money, and returning `prior_price` for them
        would say the price is *expected to be unchanged*, which is a claim
        this module has no basis for.
        """
        if self.action_type is CorporateActionType.SPLIT:
            return prior_price / self.ratio
        if self.action_type is CorporateActionType.DIVIDEND:
            return prior_price - self.amount_per_share
        return None

    def describe(self) -> str:
        if self.action_type is CorporateActionType.SPLIT:
            return f"{self.ratio:g}-for-1 split"
        if self.action_type is CorporateActionType.DIVIDEND:
            return f"dividend of {self.amount_per_share:g} per share"
        if self.action_type is CorporateActionType.IDENTIFIER_CHANGE:
            return f"identifier change to {self.new_identifier}"
        return "delisting"


@dataclass(frozen=True)
class MoveAttribution:
    """Whether an observed price move is explained by a corporate action."""
    instrument_id: str
    explained: bool
    action: Optional[CorporateAction] = None
    prior_price: Optional[float] = None
    observed_price: Optional[float] = None
    expected_price: Optional[float] = None
    #: Fractional gap between observed and expected. This is the instrument's
    #: GENUINE move on the day once the action is accounted for — the number a
    #: signal should be computed from, if any.
    residual: Optional[float] = None
    tolerance: float = DEFAULT_RESIDUAL_TOLERANCE

    @property
    def event(self) -> Optional[str]:
        return EVENT_CORPORATE_ACTION if self.action is not None else None

    def summary(self) -> str:
        if self.action is None:
            return "no corporate action in effect; the move is the market"
        head = (f"{self.instrument_id}: {self.action.describe()} effective "
                f"{self.action.effective_date} — expected "
                f"{self.expected_price:.4f}, observed {self.observed_price:.4f}")
        if self.explained:
            return (f"{head}; residual {self.residual:+.2%} within "
                    f"{self.tolerance:.0%}. NOT a market move.")
        return (f"{head}; residual {self.residual:+.2%} EXCEEDS "
                f"{self.tolerance:.0%} — the action does not account for this "
                "move on its own")


class CorporateActionRegistry:
    """Reference data on corporate actions, resolved bitemporally.

    Holds no prices and adjusts nothing. It answers three questions: what
    happened, what identifier does this instrument trade under now, and can it
    be traded at all.
    """

    def __init__(self, actions=None,
                 residual_tolerance: float = DEFAULT_RESIDUAL_TOLERANCE):
        self._actions: list = list(actions or [])
        self.residual_tolerance = float(residual_tolerance)

    def register(self, action: CorporateAction) -> None:
        self._actions.append(action)

    @property
    def actions(self) -> tuple:
        return tuple(self._actions)

    def actions_for(self, instrument_id: str, *, as_of: date,
                    known_by: Optional[date] = None) -> list:
        """Actions effective ON `as_of` that Apex knew about by `known_by`.

        Effective *on the day*, not up to it: A6-1's question is about the bar
        in front of it, and an action from last month does not explain today's
        move.
        """
        known_by = known_by or as_of
        return sorted(
            (a for a in self._actions
             if a.instrument_id == instrument_id
             and a.effective_date == as_of
             and a.known_by(known_by)),
            key=lambda a: a.action_type.value)

    def resolve_identifier(self, instrument_id: str, *, as_of: date,
                           known_by: Optional[date] = None) -> str:
        """The identifier this instrument trades under at `as_of`.

        Follows a chain — a ticker that changed twice resolves to the latest —
        and refuses to loop rather than hanging on a cycle in reference data.
        """
        known_by = known_by or as_of
        current, seen = instrument_id, {instrument_id}
        while True:
            nxt = next(
                (a.new_identifier for a in self._actions
                 if a.instrument_id == current
                 and a.action_type is CorporateActionType.IDENTIFIER_CHANGE
                 and a.effective_date <= as_of and a.known_by(known_by)),
                None)
            if nxt is None:
                return current
            if nxt in seen:
                raise CorporateActionMisuse(
                    f"identifier chain from {instrument_id!r} loops at "
                    f"{nxt!r}. Reference data cannot be followed, and "
                    "resolving to either end would be a guess.")
            seen.add(nxt)
            current = nxt

    def is_delisted(self, instrument_id: str, *, as_of: date,
                    known_by: Optional[date] = None) -> bool:
        """Delisting is effective FROM its date onward, unlike a price action
        which applies on the day. An instrument does not become listed again."""
        known_by = known_by or as_of
        return any(a.instrument_id == instrument_id
                   and a.action_type is CorporateActionType.DELISTING
                   and a.effective_date <= as_of and a.known_by(known_by)
                   for a in self._actions)

    def attribute_move(self, instrument_id: str, *, as_of: date,
                       prior_price: float, observed_price: float,
                       known_by: Optional[date] = None) -> MoveAttribution:
        """Is this move explained by a corporate action?

        Returns `explained=False` with `action=None` when there is no action —
        which reads as "the move is the market", and is the ordinary case.
        `explained=False` WITH an action is the interesting third state: an
        action is in effect and does not account for the whole move.
        """
        if prior_price <= 0:
            raise CorporateActionMisuse(
                "a prior price of zero or less gives nothing to compare "
                "against; the ratio would be undefined rather than large")

        priced = [a for a in self.actions_for(instrument_id, as_of=as_of,
                                              known_by=known_by)
                  if a.expected_price(prior_price) is not None]
        if not priced:
            return MoveAttribution(instrument_id=instrument_id, explained=False,
                                   prior_price=prior_price,
                                   observed_price=observed_price,
                                   tolerance=self.residual_tolerance)

        # Applied in sequence when more than one lands on the same day — a
        # split and a dividend both effective today compound, and taking only
        # the larger would leave the other as an unexplained residual.
        expected = prior_price
        for action in priced:
            expected = action.expected_price(expected)

        residual = (observed_price - expected) / expected if expected else 0.0
        return MoveAttribution(
            instrument_id=instrument_id,
            explained=abs(residual) <= self.residual_tolerance,
            action=priced[0], prior_price=prior_price,
            observed_price=observed_price, expected_price=expected,
            residual=residual, tolerance=self.residual_tolerance)


def build_default_registry() -> CorporateActionRegistry:
    """EMPTY, and deliberately so.

    Apex trades BTC-USD and ISUS. **Neither has ever had a corporate action**
    recorded against it: crypto spot has no issuer to declare one, and no ISUS
    action has been sourced from a vendor. Registering a specimen so the
    register "has something in it" would put fabricated reference data in the
    one place a 75% price fall gets explained away.

    An empty register answers every question honestly: no action in effect, the
    identifier is unchanged, nothing is delisted. Scenarios that need an action
    register their own, and say where it came from.
    """
    return CorporateActionRegistry()
