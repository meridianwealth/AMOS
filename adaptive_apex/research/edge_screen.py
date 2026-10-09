"""The edge-screen record — what a screen asks, written down before it looks.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The spec's `edge_screen` node sits
between the entry stations and the trial registry — its graph edge is
`[edge_screen, trial_registry, episode]` — and no record shape existed. A
screen run without this module produces a finding nobody registered, which
is the uncounted-trial defect the whole KC4 apparatus prices.

This module is the CONTRACT, not the screen. The screening statistics
themselves (predictive regression, event study, anomaly search) consume
looks at the data — each one is a counted trial — and running them is the
loop's OPERATION. What is buildable without spending a look is the shape of
the question and the guarantee that it is registered before it is answered.

THE THREE TIERS ASK DIFFERENT QUESTIONS
========================================
* **known_known** — hypothesis-CONFIRMING. The effect must be on the
  published inventory (`known_knowns.by_name` refuses otherwise), and the
  record's shape must be the inventory entry's own shape: confirming
  Jegadeesh with a breakout screen confirms nothing.
* **known_unknown** — hypothesis-TESTING. The mechanism is REQUIRED, and it
  is written before the test structurally: `open_screen` registers the trial
  prospectively, and the registry refuses a registration arriving with a
  result. The hypothesis rides in the trial's basis, timestamped.
* **unknown_unknown** — hypothesis-FREE. Allowed to carry no mechanism —
  that is the tier's definition — but the record is marked a LEAD:
  `spawnable` is False, and the spec's words are the reason ("output is a
  lead, never a strategy"). A lead becomes a strategy by re-entering as a
  known_unknown with the mechanism stated, which costs a second screen —
  deliberately, because a mechanism reverse-fitted to an anomaly is a
  hypothesis written after its own test.

REGIME IS NOT AN INPUT — UNREPRESENTABLE
=========================================
The spec: *"detects edge unconditionally; regime label is NOT an input here
(joins later at trial_registry)."* No field of `ScreenRecord` can carry a
regime label, pinned by a field-name test — the same construction as the
tier budget's no-P&L signature: the temptation has nowhere to live.

DIRECTION
==========
R1 — BASIS: **chosen a priori.** The spec names `direction` as a field and
no vocabulary. It is the SIGN of the detected conditional return —
``positive`` or ``negative`` — not a position side: on a long-only estate a
negative edge becomes an exposure-avoidance rule, never a short, and a
vocabulary of long/short would have implied a position this mandate cannot
take.

DETERMINISM
===========
Validation is pure. `open_screen` appends one registration row via the
trial registry and reads no clock — the date arrives as a parameter.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from adaptive_apex.research import known_knowns
from adaptive_apex.research.shape_family_map import SHAPE_TO_FAMILY
from adaptive_apex.research.tier_budget import TIERS
from adaptive_apex.research.trial_registry import Trial, TrialType, register

#: The sign of the detected conditional return. Not a position side.
DIRECTIONS = ("positive", "negative")


class ScreenMisuse(Exception):
    """The screen was asked a question it must not record."""


@dataclass(frozen=True)
class ScreenRecord:
    """One screen's question: the spec's five fields, closed where it counts.

    There is deliberately no field for a regime label, a score, or a result —
    the label joins later at the registry, and the result arrives only
    through `trial_registry.resolve`.
    """

    instrument: str
    #: The position sketch in words — e.g. "hold while above the upper band".
    position: str
    #: Lookback, in bars of the strategy's one bar size.
    window_bars: int
    direction: str
    shape: str
    tier: str
    #: REQUIRED for known_unknown (the mechanism, written before the test);
    #: REQUIRED for known_known to name the inventory effect it confirms;
    #: permitted blank only for unknown_unknown, whose tier is defined by
    #: having none.
    hypothesis: str = ""
    #: known_known only: the inventory entry being confirmed.
    effect: Optional[str] = None
    #: I45 (2026-10-05): the development span in bars, where the caller
    #: states it. A lookback of L bars yields N − L evaluable bars on a span
    #: of N (Sullivan, Timmermann & White 1999); at L >= N the screen can
    #: compute only by reading past the span — into the holdout — or not at
    #: all, so it is refused. A BOUND, not a cap: any L < N is admitted (long
    #: lookbacks are legitimate — Moskowitz, Ooi & Pedersen 2012); a stricter
    #: rule would be a threshold nobody ruled. None = span not stated; the
    #: record says so in its basis and the bound is not applied.
    development_bars: Optional[int] = None
    #: CL-113 (2026-10-07): the RULE whose positions this screen measures —
    #: the sweep's effect name. Two rules of one shape are two different
    #: position series (faber_sma is `close > SMA(200)`, macd is not), so a
    #: verdict on one is not a measurement of the other. When stated it enters
    #: the trial id (`screen_trial_id`), and each rule spends its own trial.
    #: None keeps the shape-keyed id, for callers that screen exactly one rule
    #: per shape and probe that id (`loop_first_pass`, `loop_kk_queue`, ...).
    rule: Optional[str] = None

    def __post_init__(self):
        if self.rule is not None and not str(self.rule).strip():
            raise ScreenMisuse(
                "a blank rule names no position series; omit it (None) or "
                "name the rule the screen measures")
        if self.tier not in TIERS:
            raise ScreenMisuse(
                f"tier {self.tier!r} is not one of {TIERS} — the budget "
                "allocates across exactly three, so a fourth would be a "
                "try nothing funds and nothing counts")
        if self.shape not in SHAPE_TO_FAMILY:
            raise ScreenMisuse(
                f"shape {self.shape!r} is outside the map's closed "
                f"vocabulary ({sorted(SHAPE_TO_FAMILY)}). Free text here "
                "becomes SPEC SILENT at bind — refused at the screen, where "
                "the question is still cheap to restate.")
        if self.direction not in DIRECTIONS:
            raise ScreenMisuse(
                f"direction {self.direction!r} is not in {DIRECTIONS}: it is "
                "the SIGN of the detected conditional return, not a position "
                "side — a long-only estate turns a negative edge into "
                "avoidance, never a short")
        if int(self.window_bars) <= 0:
            raise ScreenMisuse("a non-positive window screens nothing")
        if not (self.instrument or "").strip() or not (self.position or "").strip():
            raise ScreenMisuse("instrument and position sketch are required")
        if self.development_bars is not None:
            if int(self.development_bars) <= 0:
                raise ScreenMisuse("a non-positive development span screens nothing")
            if int(self.window_bars) >= int(self.development_bars):
                raise ScreenMisuse(
                    f"a {self.window_bars}-bar window on a {self.development_bars}-bar development "
                    "span leaves no evaluable bar: the screen could compute only by reading past "
                    "the span — into the holdout (P3.1) — or not at all. Refused at the screen, "
                    "where the question is still cheap to restate.")

        if self.tier == "known_known":
            if not self.effect:
                raise ScreenMisuse(
                    "a known_known screen CONFIRMS a published effect; name "
                    "it, or the tier is known_unknown")
            entry = known_knowns.by_name(self.effect)  # KeyError if absent
            if entry.shape != self.shape:
                raise ScreenMisuse(
                    f"confirming {self.effect!r} with a {self.shape!r} screen "
                    f"confirms nothing — the inventory records it as "
                    f"{entry.shape!r}, and a different shape is a "
                    "known_unknown hypothesis about a known name")
        elif self.tier == "known_unknown":
            if len((self.hypothesis or "").strip()) < 20:
                raise ScreenMisuse(
                    "known_unknown is hypothesis-TESTING: the mechanism is "
                    "stated before the test, in enough words to be wrong")
        else:  # unknown_unknown
            if self.effect is not None:
                raise ScreenMisuse(
                    "an unknown_unknown screen citing an inventory effect is "
                    "a known_known wearing the exploratory tier's smaller "
                    "deflation face")

    @property
    def spawnable(self) -> bool:
        """False for the hypothesis-free tier: a lead, never a strategy."""
        return self.tier != "unknown_unknown"


def screen_trial_id(record: ScreenRecord, *, date: str,
                    sequence: int = 1) -> str:
    """The ONE spelling of a screen's trial id — the opener's and the probe's.

    CL-113 (2026-10-07). Before this function the id was spelled twice, here
    and again by the live loop's reuse probe, and both keyed it on
    (instrument, shape, date). The loop's 16 effects collapse onto 6 shapes,
    so 10 of 16 effects found the FIRST effect's id already in the pool and
    spawned or died on a verdict computed on a different rule's positions —
    registering no trial of their own. With `record.rule` stated, the rule is
    part of the key: a probe hits only the same rule's own earlier screen,
    which is genuine idempotency (same rule, same instrument, same date, so
    the same positions and the same answer).
    """
    rule = (f"-{record.rule}" if record.rule is not None else "")
    return (f"SCREEN-{record.instrument}-{record.shape}{rule}-"
            f"{date}-{int(sequence):02d}").upper()


def open_screen(pool_path, record: ScreenRecord, *, date: str,
                sequence: int = 1, regime_label: Optional[str] = None) -> Trial:
    """Register the screen as a prospective EPISODE trial — then look.

    The construction is the guarantee: there is no path to a counted screen
    result that does not pass through a registration row written while the
    result did not exist (the registry refuses a pre-filled result). Resolve
    with `trial_registry.resolve`, whatever the screen found — "no measurable
    edge" is an answer.
    """
    trial_id = screen_trial_id(record, date=date, sequence=sequence)
    basis = (f"edge screen, tier {record.tier}: {record.shape} on "
             f"{record.instrument}, window {record.window_bars} bars"
             + (f" of a {record.development_bars}-bar development span"
                if record.development_bars is not None else " (span not stated)")
             + f", direction {record.direction}. "
             + (f"Rule {record.rule}. " if record.rule is not None else "")
             + (f"Confirms inventory effect {record.effect!r} "
                f"({known_knowns.by_name(record.effect).grade}-grade). "
                if record.effect else "")
             + (f"Hypothesis: {record.hypothesis}" if record.hypothesis
                else "Hypothesis-free search; output is a lead, never a "
                     "strategy."))
    # F06 (CL-55): the regime label JOINS here, never as an input to the
    # screen (v21: "regime label is NOT an input here (joins later at
    # trial_registry)"). `regime_label` is `trial_registry.join_regime_label`
    # over the window the screen reads; None leaves the slot blank.
    return register(pool_path, Trial(
        trial_id=trial_id, date=date, trial_type=TrialType.EPISODE,
        basis=basis, instrument_bar_size=record.instrument,
        regime_label=regime_label))
