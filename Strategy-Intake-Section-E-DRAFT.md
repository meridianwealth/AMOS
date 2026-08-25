# Section E — Mechanism specification

**STATUS: DRAFT, NOT RATIFIED. Drafted 2026-08-25 for Hussain's ratification.**
Proposed as an addition to `Strategy-Intake-Feasibility-Checklist.md`,
alongside sections A–D. Nothing here is in force until ratified and recorded
in `MILESTONE_LEDGER.md`.

---

## The problem this closes

The existing checklist establishes whether a strategy **can be executed and
data-supported**. It never asks **what the rule is**.

That is not a hypothetical gap. Measured against the current library on
2026-08-25:

| | of 244 |
|---|---|
| carry a `Params:` field naming *which* parameters exist | 244 |
| name a concrete **value** anywhere | **14** |
| mention an **exit** at all | **48** |
| name a concrete indicator with its own periods | 51 |

So `Params: ROC(n); threshold` passes A1 cleanly with both values blank, and
196 strategies name no exit.

**The checklist already diagnoses this in its own worked example** and cannot
act on it. Item 0 justifies R1 with S023:

> *"its mechanism is published literature with exact parameters (Zweig;
> `WINDOW=10, LOW=0.40, HIGH=0.615`), while its exit parameters — 1200bps
> target, 800bps stop, 90-day horizon — are recorded in `MILESTONE_LEDGER.md`
> as an engineering choice with **no basis recorded at all**. That gap is
> invisible in the verdict."*

R1 governs the provenance of fields that exist. It cannot compel a field
nobody defined. Sections A–D define no field for the exit, so the exit
arrives at test time as an invention by whoever is running the test — which
is the person least able to be impartial about it.

**Why this is not a performance bar.** The checklist states it *"must never
include anything performance-related — that is a different mechanism
entirely."* Every field below is a fact about the rule, not a claim about how
well it does: a trigger, a threshold, an exit, a horizon. None can be tuned
toward a candidate's outcome because none refers to an outcome. Section E is
the same kind of object as A1's "exact instruments" — a description that must
exist before anything downstream means anything.

---

## Where this sits, and the one ordering rule that matters

Section E runs **at intake, with A–D, and before the five-blind-judge
scoring** — same position, same reasoning: a candidate whose mechanism cannot
be stated shouldn't consume judge effort on whether the mechanism is any good.

**And it must be completed before the strategy's data is examined.** This is
the only clause in this section that is not merely bookkeeping.

A specification written after seeing the results is an overfit wearing formal
clothes, and the effect is measurable rather than theoretical. On 2026-08-25,
S024 and S162 were run with pre-registered candidates:

| | pre-registered candidate | grid's best |
|---|---|---|
| S024 | 11.33 | 20.08 |
| S162 | 7.30 | 19.77 |

Both were killed. Had either specification been written after the sweep, the
reported figure would have been roughly double, and both would have looked
like near-misses rather than failures. **Pre-registration cost something
real, and that is the evidence it works.**

---

## E — Mechanism specification (required, R1-provenanced)

Every field carries its basis in the same breath as the value, in exactly one
of R1's three forms — **primary source cited**, **derived from data** (dataset
named), or **chosen a priori** (reasoning given). Never blank.

**A fourth disposition is added here and only here: `SPEC SILENT`.** Where the
strategy's own spec does not state the field and no literature supplies it,
that is recorded as `SPEC SILENT` with what would be needed to fill it — never
guessed, and never quietly defaulted. A `SPEC SILENT` on E1 or E2 is a
**specification gap**, which is a different object from a feasibility gap and
does not take a Level 0–4 grade.

**9. Entry trigger, with its values.** *(Required field.)* The computable
condition that opens a position — the indicator, its periods, and the
threshold. `Params: ROC(n); threshold` is **not** an answer; `ROC(20) > 5%` is.
Where the spec names the indicator but not the value, that is stated as such:
the indicator is `from spec`, the value is `chosen a priori` or
`primary source cited`.

**10. Exit rule, with its values.** *(Required field.)* What closes the
position — the condition, and its values. **The default must be stated, not
assumed.** Where a family convention supplies it (see E15), that convention is
cited by name; where nothing does, `SPEC SILENT`.

**11. Holding period or horizon.** Maximum bars held, or `none` where the exit
is purely conditional. S023's 90-day horizon is the worked example of this
field arriving undocumented.

**12. Lookback and warm-up.** Bars consumed before the first signal may fire.
Determines how much of the sample is spent and therefore how much evidence
remains — a 252-bar warm-up on a 500-bar series leaves half a test.

**13. Sizing / weighting.** For a single-instrument rule, `full` or the
fraction. For a portfolio rule, the weighting scheme. **Not a risk limit** —
those live elsewhere and are not a property of the mechanism.

**14. Benchmark.** What the strategy is measured against. **KC1 is a ratio and
a ratio needs a denominator**: buy-and-hold of the same instrument, an
equal-weight basket, cash, or a market-adjusted excess. Getting this wrong is
not a small error — S210's index-effect edge is +0.61% market-adjusted and
would have read very differently against cash.

**15. Pre-registered candidate configuration, and the sweep around it.**
*(Required field.)* The ONE configuration the strategy is judged on, fixed
before any data is examined, plus the grid swept around it for deflation.

The candidate is the **classic or cited** parameterisation of the rule, never
the grid's midpoint and never its best. Where a family convention supplies it,
name the convention. **Recording the sweep is not optional**: KC4 deflates
against the configurations actually compared, and a candidate reported without
its pool cannot be deflated at all.

---

## E15a — Family conventions (proposed companion ruling)

To be ratified once, separately, and cited by E10 and E15 rather than
re-decided per strategy. Roughly nine entries, each the published form of its
family — Donchian 20/10, the 200-day line, 12-month absolute momentum, RSI(14)
at 30/70, 2σ Bollinger, and so on.

**Two rules govern their use, and the second is the one that was learned the
hard way:**

1. **A convention supplies only what the spec OMITS.** Where the spec states a
   value, the spec wins. 51 of 244 name their own indicator and periods.
2. **A convention is cited on the run, never absorbed into it.** A strategy
   tested on its family's convention has been tested as *the canonical form of
   its family* — a real test of the family and a weaker test of the specific
   idea. Every such run states which fields came from the convention.

**Why rule 1 is stated explicitly.** On 2026-08-25 an automated pass applied
family defaults *over* values the specs had already written. S198 (`ROC(n)`),
S211 (`SPY vs 200dma`) and S168 (`20-day high`) were all mapped to one 252-bar
momentum rule; 74 strategies produced **19 distinct results**, 63 sharing an
answer with another. All 72 runs were retracted under MAF05's ruling — *a
strategy tested as something else is not a weak result, it is not a result.*

---

## E16 — Duplicate detection (consequence, not a field)

Where two strategies' completed Section E is identical in E9, E10 and E14,
they are **one strategy** and are recorded as such — not tested twice and not
counted twice in any coverage figure.

The library is mostly distinct at the idea level: 241 of 244 opening names
differ and only 4 self-flag as variants. So this is expected to fire rarely,
and firing often would mean the conventions in E15a are doing too much work —
which is itself the signal worth having.

---

## What completing Section E does NOT establish

- **Not that the strategy works.** That is KC1–KC5.
- **Not that it is tradeable.** Sections A–D, and Sharia screening, govern that.
- **Not that the specification is right.** A pre-registered exit can be a poor
  one. What Section E guarantees is that it was chosen *before* the data could
  influence it, and that its basis is recorded so a later reader can disagree
  with it specifically.

---

## Scope, and the 244 that predate this

The parent checklist applies *"to strategies populated from this point
forward"* (2026-07-31). The existing 244 predate it and predate this.

Retro-fitting Section E to them is a separate decision with a real cost:
roughly 244 × 7 fields, of which the conventions in E15a would supply the
majority. **It is not proposed here**, because how much of the library is
worth specifying is a judgement about where effort goes, not a fact about the
checklist.
