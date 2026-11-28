"""The shape → family map — pre-registered, versioned, and mechanism-only.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The spawn node's rule is *"shape →
family via pre-registered shape→family map with ELEVEN slots incl. event
(mechanism decides, never score, never regime)"*, and F19 records the binding
with the map's VERSION and the convention's validation cutoff. No map existed
in code — the binding lived in each session's judgement on the day, which is
exactly what produced the 74-collapse: **wedging index-add front-running into
`breakout`** because breakout was the nearest shape someone could see
(addendum 84's own words: "precisely what produced the 74-collapse").

WHY THE MAP IS DATA AND NOT LOGIC
==================================
A function that inferred the family from the strategy's text would be a
classifier, and a classifier's boundary moves with its author. This is a
FROZEN dictionary with a version string. Changing an entry is a new version —
a governance act with a ledger record — and F19 pins each strategy to the
version that bound it, so a later map cannot silently re-file an old
strategy.

THE SHAPES, AND WHERE THE VOCABULARY COMES FROM
================================================
`edge_screen.records` names the vocabulary: *"shape (breakout / stretch /
threshold / calendar / ...)"*. The ellipsis is closed here rather than left
open, because an open vocabulary is a map with unmapped keys waiting to be
filed by judgement on the day. The eleven target families are the checklist's
own list — the AUTHORITATIVE count per addendum 95, ten price-series families
plus `event`.

**A shape the map does not know is `SPEC SILENT`, not "nearest neighbour".**
And a shape whose family carries no convention (`threshold_macro`) also
returns SPEC SILENT — the loop's own rule: the strategy waits for a ruling,
and its exploration budget re-routes (fix 5). Both cases return the SAME
refusal type so a caller cannot treat one as softer than the other.

**MECHANISM DECIDES — NEVER SCORE, NEVER REGIME.** The lookup takes a shape
string and nothing else. There is no parameter for how well the strategy did
or what regime it prefers, so the temptation is unrepresentable.

R1 PROVENANCE OF THE ENTRIES
=============================
Each mapping is CHOSEN A PRIORI on the definition of the family in the
checklist — a breakout shape is the breakout family's own definition
("close >= highest close of the prior N bars"), a calendar shape is
seasonality's ("turn of the month"), a dated-event shape is the event
family's, ratified addendum 84. None is derived from any strategy's results,
and the map was written while the calibration run's verdicts were 74 FAILED /
9 CANNOT_EVALUATE / 0 passed — there is no score here to select on even if
one wanted to.

MAP VERSION 2 — THE BINDING IS KEYED ON THE RULE, NOT THE SHAPE (F04, 2026-10-13)
=================================================================================
**THE GAP (R3, fault CL-30).** Version 1 bound a family from the SHAPE alone,
so when the hunt widened to sixteen families on six shapes (2026-09-01, no
version bump) every one of the ten new families was filed in the KC4 pool, on
its spawn and pilot rows, under a DIFFERENT family: `macd` as `ma_cross`,
`stoch_rsi` as `rsi_reversion`, `divergence` as `stretch_reversion`. A shape is
many-to-one onto families, so a shape-keyed lookup can never be right for all
of them. Station 1 (2026-10-13) narrowed the harm and it is stated rather than
inflated: no judged number reads the pool's `family` (k_eff, SPA, deflation, g5,
fade and the hunt allocator all key on the loop's own family); learning health's
`new_cells_last4d`, the scorecard's Trials sheet and the tester's spec hash do.

**What version 2 does.** `FAMILY_SHAPE` names the shape of EVERY family the
estate runs — the sixteen hunted, E15a's canonical eleven, and the six F04
admits (CL-11's four, CL-23's two) — and `bind_rule(shape, family=...)` returns the
RULE's family after checking that the rule's declared shape IS the shape the
caller screened. A contradiction is SPEC SILENT, never resolved by picking one.
`bind(shape)` without a family keeps version 1's canonical answer for the E15a
eleven, so no older caller changes meaning. The ten widened families' shapes are
`scripts/loop_background.py` `KU_HYPS`' own, RULED by Hussain 2026-10-09
(`shape-family-map-2`'s assignments, ledger addendum 665; `martingale_dca`
confirmed "stretch" 2026-10-12). The six new families' shapes are F04's
self-resolved readings R-F04-2, PROVISIONAL until his confirm.

**Conventions are per RULE.** `threshold_macro` — "a macro series crossing a
stated level" in general — still carries NO convention, so `bind("threshold")`
is SPEC SILENT exactly as before. `vrp_timing` and `volume_spike` are two RULES
on that shape that each carry their own declared convention (their E-fields and
grids), so a binding by family succeeds where a binding by shape alone must not.

**The theme and the bias.** Addendum 533 R1 (CL-32, RATIFIED 2026-10-03) fixed a
closed theme vocabulary of seven and says the theme list *"is a map version"*;
its first version is carried here as `THEMES` with every family's theme in
`FAMILY_THEME`, because the theme is what addendum 533 R3's two-variant cap
(CL-44) counts against. The cap itself is `research/theme_variants.py`. The
fault CL-32 (the vocabulary's own fold) belongs to cluster F13 and is NOT folded
here — the vocabulary is CONSUMED. `SHAPE_BIAS` records each shape's bias
direction, as the 2026-10-09 key ruling requires of version 2; a shape whose
side is set by its rule (a ranking, a level) says so, and `FAMILY_BIAS` carries
that rule's side.
"""

from __future__ import annotations

from dataclasses import dataclass

#: The map's identity. F19 records this beside every binding; bumping it is a
#: governance act, not an edit.
#: ~~MAP_VERSION = "shape-family-map-1"~~ — superseded 2026-10-13 by F04 under
#: the 2026-10-09 ruling (ledger addendum 665): the ten widened families'
#: shapes RULED, the binding keyed on the rule. Version 1's shape-only answers
#: for the E15a eleven are unchanged; strategies bound under it keep their
#: recorded version (F19 pins it), and are never re-filed.
MAP_VERSION = "shape-family-map-2"
PREVIOUS_MAP_VERSIONS = ("shape-family-map-1",)

#: Families that exist but carry NO convention — spawn returns SPEC SILENT
#: for shapes landing on them, per fix 5, until a convention is authored by
#: ruling. `ratio` left this set 2026-08-26 (ledger addendum 83).
NO_CONVENTION_FAMILIES = frozenset({"threshold_macro"})

#: The closed shape vocabulary and its bindings. One entry per shape the
#: edge screen may record; the targets are E15a's eleven.
SHAPE_TO_FAMILY = {
    # price pushes through the boundary of its own recent range
    "breakout": "breakout",
    # price versus its own smoothed level
    "ma_cross": "ma_cross",
    # sign of the asset's own past return
    "trend": "ts_momentum",
    # ranking across a universe
    "cross_sectional": "xs_momentum",
    # overextension from a recent anchor, faded
    "stretch": "stretch_reversion",
    # bounded oscillator at an extreme
    "oscillator_extreme": "rsi_reversion",
    # position scaled by inverse volatility
    "inverse_volatility": "vol_target",
    # position keyed to the calendar
    "calendar": "seasonality",
    # the relative price of two legs
    "ratio": "ratio",
    # a macro series crossing a stated level
    "threshold": "threshold_macro",
    # holding around a dated exogenous event
    "dated_event": "event",
}

#: VERSION 2: every family (rule) the estate runs -> its shape. The E15a
#: eleven are the inverse of `SHAPE_TO_FAMILY`; the ten widened families are
#: `KU_HYPS`' shapes, RULED 2026-10-09 / 2026-10-12 (addendum 665); the six
#: F04 admits are R-F04-2, self-resolved and PROVISIONAL:
#:   aux_trend   -> trend: the sign of a series' own past change (the series
#:                  is hash rate, not the price; continuation-signed)
#:   lead_lag    -> trend: the sign of the LEADER's past move (continuation)
#:   ~~aux_extreme -> oscillator_extreme (reversion-signed)~~ -- CONTRADICTED
#:                  2026-10-13 by the pre-registered break test
#:                  (`scripts/mc_f04_provisional.py` B1): on 15 US equities it
#:                  enters after the instrument's own 20-bar RISE 361 times
#:                  against 277 (p 0.001) and its positions correlate with no
#:                  reversal anchor (phi 0.007). It is a MARKET-STATE signal:
#:   aux_extreme, volume_spike, vrp_timing -> threshold: a non-price series crossing a
#:                  stated level (volume x its 63-bar mean; VIX^2/12 minus
#:                  realised variance above its own trailing median)
#:   low_vol_rank -> cross_sectional: a ranking across a universe (CL-23's
#:                  ruling: "a long-only ranking over Sharia-PASS instruments")
FAMILY_SHAPE = {
    **{fam: shape for shape, fam in SHAPE_TO_FAMILY.items()},
    "ma_crossover": "ma_cross", "macd": "ma_cross", "hull_ma": "ma_cross",
    "stoch_rsi": "oscillator_extreme",
    "bollinger_squeeze": "breakout", "vcp": "breakout",
    "log_corridor": "stretch", "divergence": "stretch",
    "dead_cat": "stretch", "martingale_dca": "stretch",
    "aux_trend": "trend", "lead_lag": "trend",
    "aux_extreme": "threshold",
    "volume_spike": "threshold", "vrp_timing": "threshold",
    "low_vol_rank": "cross_sectional",
    # CL-473 (2026-11-02), R-CL473-1, self-resolved and PROVISIONAL, CHOSEN A
    # PRIORI from the shape's definition: RSI(2) is a bounded oscillator at an
    # extreme.
    "rsi2_trend": "oscillator_extreme",
    # CL-517 (2026-11-03), R-CL517-3, self-resolved and PROVISIONAL, CHOSEN A
    # PRIORI from the shape's definition: the sign of the asset's own past
    # return (its first half-hour), continuation-signed.
    "intraday_momentum": "trend",
    # CL-577 (2026-11-06), R-CL577-1, CHOSEN A PRIORI from each shape's definition: a calendar window; a break out of
    # a contracted range; a move stretched from its own recent mean.
    "opex_week": "calendar",
    "nr7_close": "breakout",
    "abnormal_drop": "stretch",
    "abnormal_fall_fx": "stretch",       # CL-777 (2026-11-18): the same shape on currencies
    # CL-777 wave 4 (2026-11-20), R-CL577-1, CHOSEN A PRIORI from the shape's definition: a move out of the
    # recent range of returns, followed in its own direction.
    "abnormal_rise_fx": "breakout",
    "abnormal_day_momentum": "breakout",
}

#: The provisional part of version 2, named so no reader takes it as ruled.
PROVISIONAL_SHAPES = frozenset({"aux_trend", "lead_lag", "aux_extreme",
                                "volume_spike", "vrp_timing", "low_vol_rank",
                                "rsi2_trend", "intraday_momentum",
                                "opex_week", "nr7_close", "abnormal_drop",
                                "abnormal_fall_fx",
                                "abnormal_rise_fx", "abnormal_day_momentum"})

#: Each shape's bias direction (the 2026-10-09 key ruling: version 2
#: "records each shape's bias direction"). CHOSEN A PRIORI from each shape's
#: definition above; `BY_RULE` means the shape fixes no side and the rule's
#: own side is in `FAMILY_BIAS`.
CONTINUATION, REVERSION, BY_RULE = "continuation", "reversion", "by_rule"
SHAPE_BIAS = {
    "breakout": CONTINUATION, "ma_cross": CONTINUATION, "trend": CONTINUATION,
    "stretch": REVERSION, "oscillator_extreme": REVERSION,
    "cross_sectional": BY_RULE, "threshold": BY_RULE,
    "inverse_volatility": "risk_scaling", "calendar": "calendar",
    "ratio": "relative_value", "dated_event": "event",
}
FAMILY_BIAS = {
    "xs_momentum": CONTINUATION,
    "low_vol_rank": "defensive",          # holds the LEAST volatile
    "volume_spike": CONTINUATION,         # enters WITH an up-day spike
    "vrp_timing": "risk_premium",         # long while compensation is high
    "aux_extreme": "breadth_contrarian",  # buys a MARKET breadth panic
    "threshold_macro": BY_RULE,
}

#: THE THEME VOCABULARY, version 1 — addendum 533 R1 (CL-32), RATIFIED
#: 2026-10-03 ("taking your recommendation on all"), verbatim: momentum,
#: short-term reversal, seasonality, low risk, skewness, liquidity,
#: regime-fragility; the fundamentals themes, size and carry named OUT of
#: mandate. Consumed here, not folded (CL-32 is cluster F13's).
THEME_VOCABULARY_VERSION = "theme-vocabulary-1"
THEMES = ("momentum", "short_term_reversal", "seasonality", "low_risk",
          "skewness", "liquidity", "regime_fragility")
OUT_OF_MANDATE_THEMES = ("value", "quality", "profitability", "investment",
                         "accruals", "debt_issuance", "leverage",
                         "profit_growth", "size", "carry")

#: Every family's theme. The E15a and widened families follow addendum 533's
#: own third leg (the shape map's trend / ma_cross / breakout -> momentum;
#: stretch / oscillator -> short-term reversal; calendar -> seasonality). The
#: rest are R-F04-3, self-resolved and PROVISIONAL: lead_lag and aux_trend are
#: continuation of another series' move (momentum, Hou 2007's diffusion);
#: aux_extreme fades a breadth panic (reversal); volume_spike is the
#: high-volume premium (liquidity, Gervais-Kaniel-Mingelgrin 2001); vrp_timing
#: is variance-risk compensation (regime-fragility); low_vol_rank and
#: vol_target are low risk. `event`, `ratio` and `threshold_macro` carry no
#: theme in vocabulary 1 (UNTHEMED): none is hunted, and a theme for them is
#: a vocabulary act.
UNTHEMED = None
FAMILY_THEME = {
    **{f: "momentum" for f in (
        "ts_momentum", "ma_cross", "breakout", "ma_crossover", "macd",
        "hull_ma", "bollinger_squeeze", "vcp", "xs_momentum", "aux_trend",
        "lead_lag",
        # CL-517 (2026-11-03): intraday time-series momentum, the theme's
        # sub-day end (R-CL517-3, PROVISIONAL)
        "intraday_momentum",
        # CL-577 (2026-11-06): a break out of a contracted bar (R-CL577-1)
        "nr7_close",
        # CL-777 wave 4 (2026-11-20): continuation after an abnormal rise, on currencies (R-CL577-1)
        "abnormal_rise_fx", "abnormal_day_momentum")},
    **{f: "short_term_reversal" for f in (
        "stretch_reversion", "rsi_reversion", "stoch_rsi", "log_corridor",
        "divergence", "dead_cat", "martingale_dca",
        # CL-473 (2026-11-02): a short-horizon reversal entry, the theme's
        # fast end (R-CL473-1, PROVISIONAL)
        "rsi2_trend",
        # CL-577 (2026-11-06): a fall stretched from its own recent mean (R-CL577-1)
        "abnormal_drop",
        # CL-777 (2026-11-18): the same stretched fall, on currencies (R-CL577-1)
        "abnormal_fall_fx")},
    # ~~aux_extreme: short_term_reversal~~ -- moved 2026-10-13 by the B1
    # break test (see FAMILY_SHAPE): distinct from every capped theme's
    # positions, a market-state read like the VRP.
    "aux_extreme": "regime_fragility",
    "seasonality": "seasonality",
    "opex_week": "seasonality",     # CL-577 (2026-11-06, R-CL577-1)
    "low_vol_rank": "low_risk", "vol_target": "low_risk",
    "volume_spike": "liquidity",
    "vrp_timing": "regime_fragility",
    "event": UNTHEMED, "ratio": UNTHEMED, "threshold_macro": UNTHEMED,
}


def theme_of(family: str):
    """The family's theme under `THEME_VOCABULARY_VERSION`, or None
    (UNTHEMED). An unknown family is a KeyError, never a guess."""
    return FAMILY_THEME[family]


def bias_of(family: str) -> str:
    """The rule's bias direction: its shape's, unless the shape leaves the
    side to the rule."""
    shape_bias = SHAPE_BIAS[FAMILY_SHAPE[family]]
    if shape_bias == BY_RULE:
        return FAMILY_BIAS.get(family, BY_RULE)
    return shape_bias


class SpecSilent(Exception):
    """The map declines to bind this shape. The strategy WAITS for a ruling.

    One refusal type for both causes — unknown shape, and known shape whose
    family carries no convention — so no caller can treat one as softer than
    the other and file the strategy anyway.
    """


@dataclass(frozen=True)
class FamilyBinding:
    """F19's record: the shape, the family, and the map that decided it."""

    shape: str
    family: str
    map_version: str
    #: The family convention's validation cutoff, threaded by the caller from
    #: E15a's record (R-CL-18: conventions validate before a recorded cutoff).
    convention_cutoff: str


def bind(shape: str, *, convention_cutoff: str) -> FamilyBinding:
    """The one lookup. A shape string in, a binding out — nothing else.

    `convention_cutoff` is required because F19 records it and because a
    binding without it cannot be checked against R-CL-18's pre-cutoff
    validation rule later.

    Version 2 keeps this lookup's answers for the E15a eleven unchanged; the
    RULE-keyed lookup is `bind_rule`, a separate function so that this one's
    signature stays shape-only (pinned by test: nothing here can carry a
    score or a regime, and nothing new was let in).
    """
    key = (shape or "").strip().lower()
    if not key:
        raise SpecSilent("an empty shape cannot be bound to a family")
    if key not in SHAPE_TO_FAMILY:
        raise SpecSilent(
            f"shape {shape!r} is not in {MAP_VERSION}'s closed vocabulary "
            f"({sorted(SHAPE_TO_FAMILY)}). SPEC SILENT: the strategy waits "
            "for a ruling that either names an existing shape or extends the "
            "map — extension is a new map version, not a nearest-neighbour "
            "guess. Wedging an unknown shape into the nearest family is the "
            "documented cause of the 74-collapse.")
    family = SHAPE_TO_FAMILY[key]
    if family in NO_CONVENTION_FAMILIES:
        raise SpecSilent(
            f"shape {shape!r} maps to {family!r}, which carries NO convention. "
            "SPEC SILENT: spawn waits until a convention is authored by "
            "ruling, and this shape's exploration budget re-routes (fix 5).")
    if not (convention_cutoff or "").strip():
        raise SpecSilent(
            f"shape {shape!r} binds to {family!r} but no convention cutoff "
            "was supplied. F19 records the cutoff, and a binding without one "
            "cannot be checked against pre-cutoff validation later.")
    return FamilyBinding(shape=key, family=family, map_version=MAP_VERSION,
                         convention_cutoff=convention_cutoff)


#: Rules that carry their OWN declared convention on a shape whose canonical
#: family has none (`threshold` -> `threshold_macro`). Their E-fields and grid
#: are the convention; the generic shape stays SPEC SILENT.
RULE_CONVENTIONS = frozenset({"vrp_timing", "volume_spike", "aux_extreme"})


def bind_rule(shape: str, *, family: str,
              convention_cutoff: str) -> FamilyBinding:
    """VERSION 2's lookup (F04 / CL-30): the shape the caller screened AND the
    rule it is spawning in; the binding out files the RULE's family, after
    checking the rule's declared shape is the screened one. Still no score
    and no regime parameter."""
    key = (shape or "").strip().lower()
    fam = (family or "").strip()
    if not key:
        raise SpecSilent("an empty shape cannot be bound to a family")
    if key not in SHAPE_TO_FAMILY:
        raise SpecSilent(
            f"shape {shape!r} is not in {MAP_VERSION}'s closed vocabulary "
            f"({sorted(SHAPE_TO_FAMILY)}). SPEC SILENT — wedging an unknown "
            "shape into the nearest family is the documented cause of the "
            "74-collapse.")
    if fam not in FAMILY_SHAPE:
        raise SpecSilent(
            f"family {family!r} has no shape in {MAP_VERSION}. SPEC SILENT: a "
            "rule the map does not name waits for a map version that names "
            "it — filing it under its shape's canonical family is CL-30's "
            "defect.")
    declared = FAMILY_SHAPE[fam]
    if declared != key:
        raise SpecSilent(
            f"family {fam!r} is declared as shape {declared!r} in "
            f"{MAP_VERSION} but was screened as {key!r}. Two owners disagree "
            "(R4 (a)): the contradiction is the finding, and neither is "
            "picked here.")
    if fam in NO_CONVENTION_FAMILIES and fam not in RULE_CONVENTIONS:
        raise SpecSilent(
            f"family {fam!r} carries NO convention. SPEC SILENT: spawn waits "
            "until a convention is authored by ruling (fix 5).")
    if not (convention_cutoff or "").strip():
        raise SpecSilent(
            f"family {fam!r} binds but no convention cutoff was supplied. F19 "
            "records the cutoff, and a binding without one cannot be checked "
            "against pre-cutoff validation later.")
    return FamilyBinding(shape=key, family=fam, map_version=MAP_VERSION,
                         convention_cutoff=convention_cutoff)
