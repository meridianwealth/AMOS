# Strategy Intake & Feasibility Checklist

**Status: Ratified 2026-07-31. Sits alongside the existing library
methodology (the four pre-registration questions, KC1–KC5) — does not replace
either. Applies to strategies populated from this point forward.**

**AMENDED 2026-08-25 (Hussain): Section E — Mechanism specification added
at the end of this file.** Sections A–D establish whether a strategy CAN be
executed and data-supported; Section E establishes WHAT THE RULE IS, which
nothing here previously asked for.

---

## The problem this closes

None of the 20 current wave-1 candidates were ever specified past
asset-class category (Eq, Commodity, Multi) before entering the scorecard.
That's not a data-entry gap — it's a specification gap, discoverable only
once real backfill work is attempted, at the most expensive possible point
to discover it. Two concrete instances:

- **S049** (Copper/Gold Ratio Macro) was scored, ranked, and had a data
  vendor (CSI) selected for it before anyone checked whether its natural
  instrument — continuous futures contracts — is even executable under
  AMOS's long-only, spot-only, no-leverage constraints.
- **S209/S210** and six other candidates were scored and ranked without
  anyone checking whether they need point-in-time index-constituent data —
  a real adapter capability that had already been declared `False` on the
  assumption it wasn't needed.

`CostRegistry` and `EligibilityRegistry` are correct, trusted gates — the
problem isn't that they exist, it's that they're currently the *first* point
in the pipeline where feasibility gets checked at all, rather than the *last*
confirmation of something already designed to pass.

## Where this sits in the pipeline, and why the order matters

This runs **before** the five-blind-judge scoring, not alongside or after it.
A candidate that fails structural feasibility shouldn't consume judge effort
on mechanism quality, novelty, or counterparty behavior — those questions are
moot if the strategy can't be executed or can't be data-supported in the
first place. Filtering here is cheaper than filtering after scoring, which is
cheaper than filtering after backfill.

**Feasibility is derived through one careful, thorough pass, not scored by
five independent judges.** The five-blind-judge process exists for
mechanism quality, novelty, and counterparty behavior — questions where
independent, non-anchored opinions are the actual point, and disagreement
between them is itself useful signal. Feasibility questions don't have that
character: does this require leverage, does this data exist, is this venue
supported — these converge on one correct answer once properly researched,
not a distribution of legitimate opinions. Applying the five-judge
mechanism here would treat a fact-finding exercise as if it were a matter of
taste. Every field and level, once derived, is recorded directly as new
columns in the `Strategy scorecard` spreadsheet — the same file the rest of
the library process already uses, not a separate document.

**This is not a reintroduction of the withdrawn admissibility bars.** Those
were performance thresholds found to be calibrated so a specific candidate
(MAF01) would fail — fitting a threshold to a known answer. Everything below
is factual and objective — does this require leverage, does this data
exist, is this venue supported — even though, as laid out below, the
response to a "no" is graded rather than a flat pass/fail. None of it
depends on how well a candidate is expected to perform, and none of it
should ever be tuned with a specific candidate's outcome in mind. This
checklist must never include anything performance-related — that is a
different mechanism entirely and needs its own separate scrutiny, never
folded in here.

---

## Feasibility as a graded spectrum, not a binary block

Almost nothing here is actually unfixable. Architecture can be amended.
Vendor contracts can be added. Even cost feasibility has a lever worth
naming explicitly: if a strategy's edge doesn't survive costs at typical
position size, a larger capital allocation per trade might resolve that
entirely. The real question for almost every item isn't "can this ever be
fixed" — it's "what would fixing it cost, who controls that decision, and
is this specific strategy promising enough to justify it."

That replaces the two-tier model with a **graded feasibility level** per
gap, with two categories carved out as genuinely non-negotiable — not
gradable, not subject to architecture amendment, hardcoded to reject:

**Exclusion one — shorting, leverage, margin, CFDs, perpetuals, and
swaps.** These are hardcoded rejects, full stop, regardless of how
promising a strategy's thesis is — not something that becomes negotiable
if the candidate looks good enough. This isn't a new rule being invented
here: `PROHIBITED_INSTRUMENT_TYPES = {future, option, cfd, perpetual, swap}`
already exists as a runtime compliance gate, and shorting/leverage/margin
sit alongside it as the same category of hard boundary. This checklist item
enforces that exact same boundary at intake, before any backtesting effort
goes into a candidate that was always going to hit it later — which is the
whole reason this checklist exists.

**Exclusion two — instrument-level Sharia non-compliance.** Whether a
specific instrument is inherently permissible under AAOIFI Standard 21 is a
fact about that instrument (does it generate interest intrinsically, is the
underlying business activity itself prohibited) — not something AMOS's own
architecture can vote to change.

**Everything else — architecture beyond these two hardcoded exclusions,
vendor contracts, capital sizing, venue connections — gets a feasibility
level, not a verdict:**

- **Level 0 — Ready now.** No gap. Proceeds straight through.
- **Level 1 — Cheap, fast operational fix.** An existing vendor's higher
  tier, a venue AMOS already has infrastructure to connect to, a modest
  capital-sizing adjustment. Proceeds with a lightweight gap record —
  closing this is a near-term operational decision, not a governance event.
- **Level 2 — Real build effort, still within AMOS's own control.** A new
  adapter capability (point-in-time constituents, for example), onboarding
  a genuinely new vendor, a meaningful capital allocation change. Proceeds
  with a gap record naming what's needed and a rough cost/timeline
  estimate. Gap records at Level 1 and 2 close automatically once the
  underlying constraint resolves — a vendor gets purchased, a capability
  ships — triggered off whatever process records that purchase or build,
  not a manual review step.
- **Level 3 — Architecture-level decision required, excluding the two
  hardcoded items above.** Some other architectural constraint — not
  shorting/leverage, which is now settled — that would need a decision on
  par with an ARCH-06 amendment. Still not a permanent block: the candidate
  proceeds and gets recorded, but it shouldn't read as equally "close to
  ready" as a Level 1 gap just because both are technically revisable.
- **Level 4 — External, uncontrollable dependency.** Requires something
  outside AMOS's own decision-making entirely — the Sharia authority
  appointment (open item #1) is the standing example. Fixable in
  principle, but on no timeline AMOS controls.

### Hardcoded exclusions — checked first, not gradable

**0a. Shorting / leverage / margin / CFD / perpetual / swap.** Does the
natural instrument for this mechanism require shorting, margin, or a
prohibited instrument type (the exact set already coded in
`PROHIBITED_INSTRUMENT_TYPES`)? If a spot-equivalent, unlevered
implementation exists (e.g., a commodity ETF standing in for a futures
contract), there's no conflict at all — the candidate is redefined onto the
compliant instrument and proceeds at Level 0. If no such equivalent exists,
the candidate is rejected on this mechanism as specified — hardcoded,
applied uniformly, not negotiated case-by-case per strategy.

**Futures and options sit outside this hardcoded set, treated as pending,
not rejected.** Unlike the items above, futures and options carry genuine,
unresolved differences of opinion on permissibility rather than a settled
exclusion. A candidate requiring them proceeds into the scorecard normally,
carrying an explicit "instrument-type permissibility pending" flag —
structurally the same as a Level 4 dependency (external, awaiting the
Sharia authority's ruling on the instrument type itself, not just the
per-security screening in 0b), resolved before execution, not before
scoring.

**Amending the hardcoded-exclusion list itself — a separate mechanism from
Level 3.** The hardcoded items above are not frozen forever; they can be
revised, but only through the same formal ratification process already
governing everything else in this build (ARCH-06 amendments, DR rulings) —
never by an individual strategy arguing its way past the rule case-by-case.
This is deliberately distinct from Level 3 above: Level 3 is one strategy
triggering a one-off architecture reconsideration for itself; this is the
rule itself changing, through proper governance, after which the change
applies uniformly to every future candidate. Until such an amendment is
actually ratified, the reject applies exactly as stated, with no exceptions
carved out in the meantime.

None of these items require the Sharia authority's ruling to be revised —
they are AMOS's own architecture and risk-policy decisions, ratifiable
directly by Hussain, independent of that external, unscheduled
appointment.

**0b. Instrument-level Sharia screenability.** Not "is this asset class
broadly permissible" but a plausibility pass on the actual named
instrument(s) — obviously-disqualifying structural characteristics
(inherently interest-bearing, prohibited business activity) rejected
outright, the same way they would be under a future ruling from the Sharia
authority. Doesn't substitute for that eventual ruling (open item #1) — it
catches what doesn't need to wait for it.

### 0 — Provenance (required on every field below)

**Added 2026-08-05 under standing rule R1 (Hussain).** Every field, parameter,
threshold and figure recorded anywhere in this checklist carries its basis in
the same breath as the value. One of exactly three forms — **never blank**:

- **Primary source cited** — the document, section and, where it exists, the
  page or line. A named author and year is not a citation.
- **Derived from data** — the dataset named, with its date range and the
  derivation stated. "Backtested" is not a derivation.
- **Chosen a priori** — the reasoning given. This is a legitimate answer and
  is far better than a fabricated source; what it must never be is silent.

**Why this is item 0 and not an appendix.** A number whose basis arrives later
is a number nobody can check at the moment it is used to decide something. The
worked example is S023: its *mechanism* is published literature with exact
parameters (Zweig; `WINDOW=10, LOW=0.40, HIGH=0.615`), while its *exit*
parameters — 1200bps target, 800bps stop, 90-day horizon — are recorded in
`MILESTONE_LEDGER.md` as an engineering choice with **no basis recorded at
all**. That gap is invisible in the verdict and blocks the validator-selection
question in D2, because nobody can say whether the exits were fitted on data
that a proposed validator overlaps. R1 exists so that gap cannot recur.

### A — Instrument & venue feasibility

1. **Exact instrument(s), or an explicit, unambiguous selection rule.**
   *(Required field — nothing downstream can be assessed without this.)*
   Not an asset-class category. If cross-sectional, the selection rule
   itself must be stated, not just the category it draws from.
2. **Venue(s) the instrument trades on.** Level 1 if already-supported
   infrastructure just needs configuring; Level 2 if a genuinely new venue
   connection is required.

### B — Data feasibility

3. **What data type(s) does proving or running this mechanism actually
   require?** *(Required field.)* OHLCV only / fundamentals / point-in-time
   index constituents / alternative data — named explicitly.
4. **Is that data type covered by AMOS's current vendor contracts?**
   Level 1 if it's an existing vendor's higher tier; Level 2 if it needs a
   genuinely new vendor. Either way, the candidate proceeds with a gap
   record naming which vendor/tier and a rough cost/timeline estimate.
5. **Point-in-time universe construction need**, if cross-sectional — same
   treatment as item 4, typically Level 2 given it's a real adapter
   capability, not a subscription toggle.

### C — Cost feasibility

6. **Expected trading frequency / turnover.** *(Required field.)*
7. **Edge vs. realistic round-trip cost**, using `CostRegistry`'s real
   measured figures — now explicitly including capital-per-trade sizing as
   a lever, not just venue choice. A strategy whose edge doesn't clearly
   survive costs at typical position sizes isn't automatically unviable —
   check whether a larger capital allocation per trade would resolve it
   before treating this as a promise problem. If it would, that's a Level 1
   or 2 gap (a capital-allocation decision), not a reason to rank the
   strategy as weak.

### D — Compliance & governance fit

8. **Any gate or authority dependency.** Level 3 if it's an internal
   architecture/governance decision within AMOS's control; Level 4 if it
   depends on something external and unscheduled (the Sharia appointment
   is the standing example). Say which one explicitly — they're not the
   same kind of gap.

---

## Why the grading matters: this is what makes the library actually work

The entire reason a library-based, multi-candidate process replaced the old
single-candidate approach was to reach a working strategy faster — screen
broadly, rank by promise, find the winner without grinding through most of
the list. That only works if a candidate sitting near the top of the
priority order is actually ready to be tested when its turn comes. A
brilliant thesis sitting behind a Level 3 architecture amendment or a
Level 4 external dependency isn't going to produce a deployable strategy
this cycle, no matter how it ranks on promise — and if gaps like that
aren't surfaced before testing starts, the practical effect is exactly the
failure mode being described: grinding deep into the library before hitting
something actually usable.

So the testing queue itself should be constructed with this in mind, as an
explicit, stated rule rather than a blended score:

**Test order = highest-ranked candidates first, filtered to Level 0–1
feasibility.** Level 2+ candidates don't leave the library or lose their
rank — they wait, visibly, until their specific gap closes (a vendor gets
purchased, a capability gets built, an architecture amendment gets
ratified, an external dependency resolves), at which point they re-enter
the queue at their already-established rank, not at the back of the line.

This keeps rank (promise) and feasibility (readiness) as two separate,
auditable dimensions — avoiding a blended formula that could quietly repeat
the withdrawn admissibility bars' mistake — while still directly serving
the actual goal: the practical, executable queue should surface winners
quickly, because everything sitting at Level 0–1 is genuinely ready to
prove itself, not secretly blocked on something nobody checked yet.

---

## Handling the two hardcoded exclusions, and preserving the information

A candidate excluded on shorting/leverage (0a) is not necessarily gone for
good if a spot-equivalent instrument surfaces later that wasn't identified
at intake — that's not a policy exception, it's simply the same mechanism
re-specified onto a compliant instrument. A candidate excluded on
instrument-level Sharia grounds (0b) similarly isn't gone for good — a
different instrument implementing the same underlying mechanism might pass
where the original didn't. Following the same principle already established
for the ETH-related open items — expensive, independently-earned findings
shouldn't be discarded just because a candidate doesn't proceed in its
current form — both should be logged with the specific reason, not just
dropped. This preserves them as reject-sample controls or candidates for
revival if a compliant alternative instrument surfaces later.

## Where this lives, and what it doesn't do yet

This is a **procedure**, not new code. It deliberately does not propose new
code yet — building a coded gate for this ahead of real candidates going
through the procedure would repeat the mistake of building infrastructure
ahead of an agreed process. Once this has been run against a few real
candidates, it may be worth the same treatment as `CostRegistry`/
`EligibilityRegistry` — a coded gate a candidate can't be promoted past
without these fields populated, rather than a checklist someone has to
remember to run. That's a separate, follow-on decision.

---
---

# Section E — Mechanism specification

**Status: RATIFIED by Hussain, 2026-08-25.** Added to this checklist alongside
sections A–D. The record of ratification is the dated entry in
`MILESTONE_LEDGER.md`, not this line.

*Drafted 2026-08-25 as `Strategy-Intake-Section-E-DRAFT.md`; that file is
removed on ratification rather than kept beside this one, because two copies of
one rule is the defect (R-002) this programme exists to remove. Git history
holds the draft.*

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

## E15a — Family conventions (companion ruling — NOT YET MADE)

**STATUS: OUTSTANDING. Section E is ratified; E15a is not.** Until the
conventions exist, E10 and E15 fall through precedence level 3 and land on
`SPEC SILENT` for most strategies — which is the correct behaviour and is
the ruling list this section is meant to produce.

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
