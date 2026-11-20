"""Family mechanism attribute — time_series | cross_sectional | event.
Gap-check D of the 2026-09-03 ratified set: ruled once per family,
versioned; R-CL-27's multi-spawn permission reads this flag and nothing
else.

**THE GAP, NAMED BEFORE THE BUILD (R3).** R-CL-27 permits a
multi-instrument spawn only for cross-sectional mechanisms, and no record
says which mechanism any family IS. What the system does in its absence:
the permission question has no input, so either every multi is refused by
accident or admitted by vibe.

THE v1 RULING TABLE (mech-v1, each entry ruled once; a change is a new
version, never an edit): every family the estate currently spawns is a
TIME-SERIES mechanism — each acts on one instrument's own history. The
event and cross-sectional shelves exist and are EMPTY, deliberately:
addendum 162 records the event-shaped family as "a SEPARATE design, not
smuggled in", and no cross-sectional convention has been authored. An
empty shelf refuses multis honestly; a guessed entry would open R-CL-27
by fiat.
"""

from __future__ import annotations

from typing import Tuple

MECHANISM_VERSION = "mech-v9"  # v9 2026-11-20 (CL-777 wave 4, R-CL577-1): abnormal_rise_fx and abnormal_day_momentum as time_series. v1-v8 unchanged.
# ~~MECHANISM_VERSION = "mech-v8"~~  v8 2026-11-18 (CL-777, R-CL577-1): abnormal_fall_fx as time_series. v1-v7 unchanged.
# ~~MECHANISM_VERSION = "mech-v7"~~  v7 2026-11-06 (CL-577, R-CL577-1): opex_week, nr7_close and abnormal_drop.
# ~~MECHANISM_VERSION = "mech-v6"~~  v6 2026-11-03 (CL-517, R-CL517-3, self-resolved
# and PROVISIONAL, IN FORCE, AWAITING PRESENTATION): intraday_momentum added as
# time_series. v1-v5 entries unchanged, byte for byte.
#
# ~~MECHANISM_VERSION = "mech-v5"~~  v5 2026-11-02 (CL-473, R-CL473-4, self-resolved
# and PROVISIONAL, IN FORCE, AWAITING PRESENTATION): rsi2_trend added as
# time_series. v1-v4 entries unchanged, byte for byte.
#
# ~~MECHANISM_VERSION = "mech-v4"~~  v4 2026-10-17 (ruled the same day, ledger
# addendum 779, Hussain "accepted"; fault CL-310): the table is keyed by the
# RULE's family, the key the judge reads (`G5Annotation(edge_class=family)`),
# so the five rule-named families whose EFFECT was ruled under its nickname
# gain their own entries, the four F04 aux families are ruled, and
# `low_vol_rank` is ruled cross_sectional. v1-v3 entries unchanged.
#
# ~~MECHANISM_VERSION = "mech-v3"~~  v3 2026-10-17 (ruled 2026-10-16, ledger
# addendum 759, Hussain "accept"; fault CL-143): stoch_rsi and vcp added
# as time_series — the two families the 2026-09-01 widening (8529976)
# spawned after the table was ruled. v1's seventeen and v2's cs_momentum
# entries unchanged, byte for byte.
#
# ~~MECHANISM_VERSION = "mech-v2"~~  v2 2026-09-04: cs_momentum added,
# ratified by Hussain ("ratified", on the stated one-line convention);
# the cross_sectional shelf is no longer empty. v1's seventeen
# time_series entries unchanged.
PREVIOUS_MECHANISM_VERSIONS = ("mech-v1", "mech-v2", "mech-v3", "mech-v4",
                               "mech-v5", "mech-v6", "mech-v7",
                               "mech-v8")

#: Ruled once per family (gap-check D). Unlisted family -> no mechanism
#: ruled -> multi refused, never guessed.
FAMILY_MECHANISM = {
    "trend": "time_series", "breakout": "time_series",
    "ma_cross": "time_series", "ma_crossover": "time_series",
    "faber_sma": "time_series", "macd": "time_series",
    "hull_ma": "time_series", "bollinger_squeeze": "time_series",
    "log_corridor": "time_series", "dead_cat": "time_series",
    "short_term_reversal": "time_series", "seasonality": "time_series",
    "value": "time_series", "low_volatility": "time_series",
    "martingale_dca": "time_series", "divergence": "time_series",
    "buy_and_hold": "time_series",
    #: Ratified 2026-09-04 — the first cross-sectional family. Pooled
    #: convention (frozen; a change is a new version): rank the bucket's
    #: members by trailing 12-BAR return skipping the most recent bar,
    #: hold the top third equal-weight, rebalance every 21 bars. The
    #: single-instrument version (R-CL-28's S(B) legs): long the member
    #: when its own 12-bar trailing return (same skip) is positive, same
    #: rebalance. FLAG on the record: the ratified 12-bar formation is
    #: far shorter than Jegadeesh-Titman's 12-month (grade A) and sits
    #: near reversal territory — run as ratified, judged by the gate.
    "cs_momentum": "cross_sectional",
    #: mech-v3, RULED by Hussain 2026-10-16 ("accept", ledger addendum 759;
    #: fault CL-143). Basis, read from each rule's own text in
    #: `scripts/loop_background.py`: stoch_rsi — "StochRSI(14) K < 0.2
    #: (oversold)", one instrument's own oscillator on its own history, the
    #: same mechanism as short_term_reversal and divergence; vcp — "3
    #: successively tighter 20-bar ranges then breakout", one instrument's own
    #: contraction and break. Neither rule reads another instrument, so
    #: baskets stay REFUSED for both under R-CL-27 (the behaviour before this
    #: entry, now ruled rather than an exception).
    "stoch_rsi": "time_series",
    "vcp": "time_series",
    #: mech-v4, RULED by Hussain 2026-10-17 ("accepted", ledger addendum 779;
    #: fault CL-310). The judge keys this table by the RULE's family, so:
    #: (i) the rule names of effects already ruled time_series under their
    #: nickname (trend -> ts_momentum, value -> stretch_reversion,
    #: short_term_reversal -> rsi_reversion, volatility_risk_premium ->
    #: vrp_timing) — each one instrument's own history or own exogenous
    #: conditioning;
    "ts_momentum": "time_series",
    "stretch_reversion": "time_series",
    "rsi_reversion": "time_series",
    "vrp_timing": "time_series",
    #: (ii) the four F04 aux families (addendum 694): aux_trend (Bitcoin hash
    #: rate on Bitcoin), lead_lag (a Bitcoin leader as a FEED for one crypto
    #: follower), aux_extreme (TRIN on one US equity), volume_spike (own
    #: volume) — each conditions ONE instrument on a feed and ranks nothing
    #: within a set;
    "aux_trend": "time_series",
    "lead_lag": "time_series",
    "aux_extreme": "time_series",
    "volume_spike": "time_series",
    #: (iii) low_vol_rank — "in the lowest quintile of 252-bar volatility" is
    #: selection by RANK within a set, R-CL-27's own definition of
    #: cross_sectional. A multi-instrument spawn of it is permitted only when
    #: pooled conventions are ALSO ruled for its bucket version (R-CL-27's
    #: second condition); none are, so nothing changes today.
    "low_vol_rank": "cross_sectional",
    #: mech-v5, 2026-11-02 (CL-473, R-CL473-4, self-resolved and PROVISIONAL):
    #: the swing-horizon rule. It reads ONE instrument's own closes (a Wilder
    #: RSI(2), its own 200-bar SMA as the trend filter) and ranks nothing
    #: within a set: the basis v3 used for stoch_rsi. Baskets stay REFUSED
    #: under R-CL-27.
    "rsi2_trend": "time_series",
    #: mech-v6, 2026-11-03 (CL-517, R-CL517-3, self-resolved and PROVISIONAL):
    #: the first sub-day rule. It reads ONE instrument's own prices (its first
    #: half-hour against its previous close) and ranks nothing within a set.
    #: Baskets stay REFUSED under R-CL-27.
    "intraday_momentum": "time_series",
    #: mech-v7, 2026-11-06 (CL-577, R-CL577-1): each reads ONE instrument's own prices or a calendar and ranks
    #: nothing within a set. Baskets stay REFUSED under R-CL-27.
    "opex_week": "time_series",
    "nr7_close": "time_series",
    "abnormal_drop": "time_series",
    #: mech-v8, 2026-11-18 (CL-777): one currency pair's own closes, ranking nothing.
    "abnormal_fall_fx": "time_series",
    #: mech-v9, 2026-11-20 (CL-777 wave 4): each reads one currency pair's own closes, ranking nothing.
    "abnormal_rise_fx": "time_series",
    "abnormal_day_momentum": "time_series",
}


class MechanismMisuse(Exception):
    pass


def mechanism_of(family: str) -> Tuple[str, str]:
    """(mechanism, version) or a refusal — never a default."""
    mech = FAMILY_MECHANISM.get(family)
    if mech is None:
        raise MechanismMisuse(
            f"{family!r}: no mechanism ruled ({MECHANISM_VERSION}) — "
            "ruling one is a versioned governance entry here, never a "
            "guess at a call site")
    return mech, MECHANISM_VERSION


def multi_spawn_permitted(family: str, *,
                          pooled_conventions_ruled: bool) -> Tuple[bool, str]:
    """R-CL-27, verbatim: multi permitted ONLY IF the family mechanism is
    cross_sectional AND pooled conventions are ruled for the bucket
    version. Everything else spawns single-first.

    *Check repair 2026-10-17 (F05, the engineering half of CL-143, its own
    act per R3).* An UNLISTED family is REFUSED here, as the module docstring
    has promised since v1 — *"Unlisted family -> no mechanism ruled -> multi
    refused, never guessed"* — instead of propagating `MechanismMisuse`. The
    refusal names the gap so the caller records it; `mechanism_of` itself
    still raises, because the judge's `_mechanism_for` reads that raise as
    the "NO MECHANISM RULED" note and a silent None there would hide a
    governance gap (F24, CL-99)."""
    try:
        mech, version = mechanism_of(family)
    except MechanismMisuse as exc:
        return False, (f"{family}: no mechanism ruled ({MECHANISM_VERSION}) "
                       f"— multi REFUSED, never guessed; ruling one is a "
                       f"versioned governance entry ({exc})")
    if mech != "cross_sectional":
        return False, (f"{family} is {mech} ({version}): single-first "
                       "(R-CL-27) — a multi of a time-series rule is a "
                       "basket wearing a strategy")
    if not pooled_conventions_ruled:
        return False, (f"{family} is cross_sectional but pooled "
                       "conventions are not ruled for this bucket "
                       "version — R-CL-27's second condition")
    return True, f"{family}: cross_sectional with pooled conventions ruled"
