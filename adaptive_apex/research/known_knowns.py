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


#: The queue, in the spec's own order. Grades per the protocol: A =
#: peer-reviewed and replicated; B = practitioner-measured, self-published.
INVENTORY = (
    PublishedEffect(
        name="trend", shape="trend",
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
             "records for the ratio family"),
    PublishedEffect(
        name="value", shape="stretch",
        citation="Fama & French (1992), 'The Cross-Section of Expected Stock "
                 "Returns', JF; Asness, Moskowitz & Pedersen (2013) across "
                 "classes",
        grade="A",
        note="screens as long-horizon overextension-fade at instrument level; "
             "the cross-sectional factor form needs shorting"),
    PublishedEffect(
        name="low_volatility", shape="inverse_volatility",
        citation="Ang, Hodrick, Xing & Zhang (2006), JF; Frazzini & Pedersen "
                 "(2014), 'Betting Against Beta', JFE",
        grade="A"),
    PublishedEffect(
        name="seasonality", shape="calendar",
        citation="Lakonishok & Smidt (1988), 'Are Seasonal Anomalies Real?', "
                 "RFS — ninety years of turn-of-month evidence",
        grade="A"),
    PublishedEffect(
        name="short_term_reversal", shape="oscillator_extreme",
        citation="Jegadeesh (1990), 'Evidence of Predictable Behavior of "
                 "Security Returns', JF",
        grade="A"),
    PublishedEffect(
        name="volatility_risk_premium", shape="threshold",
        citation="Bakshi & Kapadia (2003), 'Delta-Hedged Gains and the "
                 "Negative Market Volatility Risk Premium', RFS",
        grade="A",
        note="screens as a macro-level threshold shape, which maps to "
             "threshold_macro — a family with NO convention, so this entry "
             "feeds SPEC SILENT until that convention is authored. Listed "
             "anyway: the queue records what is KNOWN, and the re-route of "
             "its budget share is fix 5's business, not this list's"),
    PublishedEffect(
        name="breakout", shape="breakout",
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
