"""The published-effect inventory — the known-knowns queue, with its citations.

**THE GAP, NAMED BEFORE THE BUILD (R3).** R-CL-22 added
`known_knowns_inventory` as a node — *"a maintained list of published,
replicated effects with citations"* feeding the KK tier, which takes HALF the
opening trial budget — and no list existed in code. The archived 244 v1.7
rows are an IDEA inventory, not this queue (they re-enter only as new spawns
citing their v1.7 id, R-CL-20); this is the queue.

EVERY EFFECT CARRIES ITS GRADE, AND ONE IS NOT GRADE A
=======================================================
The spec's list is carried verbatim — trend, carry, value, low-vol,
seasonality, short-term reversal, volatility risk premium, breakout — each
with a primary citation and the protocol's grade. **Seven are grade A
(peer-reviewed and replicated); `breakout` is grade B** — the Turtle rules
are practitioner-published, replicated informally and sold widely, and
carrying it as A would launder a practitioner source through a list that
claims better. A KK-tier spawn from a grade-B entry still spawns — the tier
is about PRIOR STRENGTH, not about journal pages — but the judge's g5 fade
priors and any reader of F17 see the grade, not an assumed one.

One estate-measured caveat rides where it is known: the estate's own `event`
family carries Greenwood & Sammon's replication showing the index effect
measured to zero — recorded on that family (addendum 95), not here, because
index events are not on this list.

THE SHAPE EACH EFFECT FEEDS
============================
Each entry names the SHAPE it screens as, in the shape-family map's closed
vocabulary — so a KK-tier lead flows `inventory -> edge_screen record ->
bind(shape) -> spawn` with no free text anywhere on the path. An entry whose
shape is not in the map would be a queue feeding SPEC SILENT forever;
asserted by test instead of discovered at the first spawn.

DETERMINISM
===========
A frozen tuple. Amending it is an edit with a citation, reviewed like one.

F04 (2026-10-13): THE TIER WAS NOMINALLY EIGHT AND EFFECTIVELY FIVE (CL-23)
==========================================================================
Three entries could never spawn: carry onto a refused two-leg ratio,
low volatility onto a basket family reachable only through the library, and
the volatility risk premium onto a family with no convention. Hussain ruled
all three 2026-10-12 (ledger addendum 665, "yes"): **VRP enters as a spot
timing rule on an index**, long only while the implied-minus-realised gap is
wide (its Sharia hold lifted the same day by the options-derived-signal
ruling); **low volatility enters as a long-only ranking over Sharia-PASS
instruments**; **carry is EXCLUDED**, its whole premium being the interest
leg addendum 137 forbids monetising (measured: spot leg -0.59% a year, t
-0.61; interest leg 2.69%, t 22.4 — `artifacts/f04_rulings_2026-10-09/`). Each
entry now names the FAMILY that carries it under `shape-family-map-2`, and an
excluded entry names why, so the tier's real width is read from the list
rather than from a count of its rows. Low volatility's shape moves from
`inverse_volatility` (vol-TARGETING, a different mechanism — the weighting
of one position) to `cross_sectional` (a RANKING), which is what the ruling
and its literature describe.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PublishedEffect:
    """One replicated effect: what it is, who showed it, how well."""

    name: str
    shape: str
    citation: str
    grade: str
    note: str = ""
    #: F04: the family (rule) that carries the effect under
    #: `shape-family-map-2`, or None where the effect is excluded.
    family: str = None
    #: F04: why the effect cannot be hunted, by ruling; "" where it can.
    excluded: str = ""


#: The queue, in the spec's own order. Grades per the protocol: A =
#: peer-reviewed and replicated; B = practitioner-measured, self-published.
INVENTORY = (
    PublishedEffect(
        name="trend", shape="trend", family="ts_momentum",
        citation="Moskowitz, Ooi & Pedersen (2012), 'Time Series Momentum', "
                 "JFE; replicated across 58 instruments and later out-of-sample",
        grade="A"),
    PublishedEffect(
        name="carry", shape="ratio",
        citation="Koijen, Moskowitz, Pedersen & Vrugt (2018), 'Carry', JFE; "
                 "defined across asset classes",
        grade="A",
        note="screens as a two-leg relative-value shape on this estate: the "
             "long-only mandate forbids the classic short leg, so what is "
             "testable is a rotation — the same limitation addendum 95 "
             "records for the ratio family",
        excluded="EXCLUDED by ruling 2026-10-12 (CL-23, ledger addendum "
                 "665): the premium is the interest leg addendum 137 forbids "
                 "monetising; the swap-free spot leg measured -0.59% a year "
                 "(t -0.61) on 11 USD pairs 1990-2026"),
    PublishedEffect(
        name="value", shape="stretch", family="stretch_reversion",
        citation="Fama & French (1992), 'The Cross-Section of Expected Stock "
                 "Returns', JF; Asness, Moskowitz & Pedersen (2013) across "
                 "classes",
        grade="A",
        note="screens as long-horizon overextension-fade at instrument level; "
             "the cross-sectional factor form needs shorting"),
    PublishedEffect(
        name="low_volatility", shape="cross_sectional", family="low_vol_rank",
        citation="Ang, Hodrick, Xing & Zhang (2006), JF; Frazzini & Pedersen "
                 "(2014), 'Betting Against Beta', JFE; long-only form: Blitz & "
                 "van Vliet (2007), JPM; Baker, Bradley & Wurgler (2011), FAJ",
        grade="A",
        note="a long-only RANKING over Sharia-PASS instruments of one class "
             "(CL-23, ruled 2026-10-12); ~~shape inverse_volatility~~ until "
             "2026-10-13, which is vol-targeting, not the anomaly. Against: "
             "Novy-Marx (2014) and Fama-French (2016) read it as profitability "
             "and value exposure; in crypto Liu, Tsyvinski & Wu (2022) find 1 "
             "of 10 volatility sorts significant — the bar decides"),
    PublishedEffect(
        name="seasonality", shape="calendar", family="seasonality",
        citation="Lakonishok & Smidt (1988), 'Are Seasonal Anomalies Real?', "
                 "RFS — ninety years of turn-of-month evidence",
        grade="A"),
    PublishedEffect(
        name="short_term_reversal", shape="oscillator_extreme",
        family="rsi_reversion",
        citation="Jegadeesh (1990), 'Evidence of Predictable Behavior of "
                 "Security Returns', JF",
        grade="A"),
    PublishedEffect(
        name="volatility_risk_premium", shape="threshold", family="vrp_timing",
        citation="Bakshi & Kapadia (2003), 'Delta-Hedged Gains and the "
                 "Negative Market Volatility Risk Premium', RFS",
        grade="A",
        note="screens as a macro-level threshold shape, which maps to "
             "threshold_macro — a family with NO convention, so a SHAPE-only "
             "binding still feeds SPEC SILENT. Since 2026-10-13 (F04, CL-23 "
             "ruled 2026-10-12) the effect is carried by the RULE vrp_timing, "
             "which declares its own convention and binds through "
             "shape_family_map.bind_rule: a spot timing rule on a US index, "
             "long while VIX^2/12 minus realised variance sits above its own "
             "trailing median. Against: Pyun (2019, JFE) — out-of-sample R2 "
             "-0.8% to 5.2%, not significant unless variance-beta scaled"),
    PublishedEffect(
        name="breakout", shape="breakout", family="breakout",
        citation="Dennis & Eckhardt (1983), the Turtle trading rules — "
                 "practitioner-published; the 20/10 and 55/20 pairs are "
                 "consistently reported across secondary sources, the "
                 "original private document unread",
        grade="B",
        note="the one non-A entry, and marked rather than laundered: "
             "practitioner-measured, informally replicated, widely sold. "
             "A KK spawn from it is still KK — the tier is prior strength, "
             "not journal pages — but F17 carries this grade"),
)


def by_name(name: str) -> PublishedEffect:
    for effect in INVENTORY:
        if effect.name == name:
            return effect
    raise KeyError(
        f"{name!r} is not in the published-effect inventory. The KK tier "
        "confirms KNOWN effects; an effect not on the list enters as "
        "known_unknown with its own stated mechanism, not by editing the "
        "list mid-screen.")


def huntable() -> tuple:
    """The effects the known-knowns tier can actually spawn: those carried
    by a family and not excluded by ruling. CL-23's finding was that this
    differed from the list's length and nobody had written it down."""
    return tuple(e for e in INVENTORY if e.family and not e.excluded)
