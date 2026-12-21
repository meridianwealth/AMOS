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
here: `PROHIBITED_INSTRUMENT_TYPES = {option, cfd, perpetual, swap}`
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
implementation exists, there's no conflict at all — the candidate is redefined onto the
compliant instrument and proceeds at Level 0. If no such equivalent exists,
the candidate is rejected on this mechanism as specified — hardcoded,
applied uniformly, not negotiated case-by-case per strategy.

**options sit outside this hardcoded set, treated as pending,
not rejected.** Unlike the items above, options carry genuine,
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
cited by name; where nothing does, `SPEC SILENT`. Where the family convention states the exit in volatility units (k × recent volatility, plus a time barrier), the volatility estimator and its window are named alongside the multiplier. A fixed-bps exit is not wrong, but the basis must say why it is fixed. *(Amended 2026-08-27, R-EST-3i.)*

**11. Holding period or horizon.** Maximum bars held, or `none` where the exit
is purely conditional. S023's 90-day horizon is the worked example of this
field arriving undocumented.

**12. Lookback and warm-up.** Bars consumed before the first signal may fire.
Determines how much of the sample is spent and therefore how much evidence
remains — a 252-bar warm-up on a 500-bar series leaves half a test.

**13. Sizing / weighting.** For a single-instrument rule, `full` or the
fraction. For a portfolio rule, the weighting scheme. **Not a risk limit** —
those live elsewhere and are not a property of the mechanism. Sizing is the base fraction only; any regime-dependent scaling is NOT recorded here — it is recorded in F20. *(Amended 2026-08-27, R-EST-3i.)*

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

## E15a — Family conventions

**RATIFIED by Hussain, 2026-08-25. Amended twice since — read the count from
the section at the end of this file, not from here.** ~~Ten families~~
**Eleven** families, set out in full at the end of this file. ~~Two of the
ten — `ratio` and `threshold_macro` — carry NO convention~~ **One of the
eleven — `threshold_macro` — carries NO convention** and returns `SPEC SILENT`
by default, because the field has no published standard for it and inventing
one would be a specification act wearing a citation's clothes.

*(Amendments, both applied here 2026-08-27: `event` ratified as the eleventh
family 2026-08-26, ledger addendum 84; `ratio`'s convention ruled 2026-08-26,
ledger addendum 83, so it is no longer `SPEC SILENT`. Both were in force and
in code for a day while this paragraph said otherwise — which is the drift a
restated count always produces, and why the count now lives in one place.)*

The two rules governing their use are stated there and are load-bearing:
a convention supplies only what the spec OMITS, and it is CITED on the run
rather than absorbed into it.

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

# Section F — Provenance, judgement and running state

**Status: RATIFIED by Hussain, 2026-08-27 (R-EST-3i).** Companion to Sections A–E; record of ratification is the dated entry in `MILESTONE_LEDGER.md`. Sections A–D establish that a strategy *can be traded*; Section E establishes *what the rule is*. Section F records **where the strategy came from, how it was judged, and how it is doing now.** R1 provenance and `SPEC SILENT` apply exactly as in Section E.

---

**Instrument-scope amendment (R-EST-3t, 2026-08-27).** Futures are an eligible instrument class for the Apex trading model, subject to three conditions: fully funded notional with no margin leverage; physically deliverable or council-listed Shariah-compliant contract on a halal underlying; and contract-level confirmation by the appointed Sharia authority before real money. The Mandate gate's "no leverage" is read as *no borrowed exposure*, not *spot only*. The Sharia gate is instrument-agnostic (spot, sukuk, screened ETFs/funds, commodity-backed structures, futures). This departs from the AAOIFI majority default and is recorded as an Apex ruling. 
---

## F — Provenance, judgement and running state (required)

**17. Origin.** *(Required.)* Exactly one of:
- `mechanism-cited` — the edge is a published, replicated effect; cite it.
- `lab-found` — the edge was found by the loop; the trial registry id is
  cited instead of a paper.
Basis is always `derived from data` (the registry) or `primary source cited`.
Never blank; a strategy with no origin is a strategy nobody can defend.

**18. Tier.** *(Required.)* `known_known`, `known_unknown` or
`unknown_unknown`, assigned at Spawn from origin and mechanism status:
mechanism-cited → known_known; lab-found with a stated mechanism →
known_unknown; lab-found without one → unknown_unknown. Tier sets the
deflation hurdle at gate 2 and, later, the capital cap. It cannot be raised
after Spawn except by a ruling that cites new evidence.

**19. Shape → family binding.** *(Required.)* The observed shape of the edge
(breakout / stretch / threshold / calendar / ratio / …) and the family it was
mapped to, citing the pre-registered shape→family map by version, and the validation cutoff date of the family convention used (R-EST-3q). Where the
map has no entry for the shape, `SPEC SILENT` — the strategy waits for a
ruling, it is not assigned by judgement on the day.

**20. Regime-weight specification, w(regime).** *(Required.)* The formula
`position = signal × w(regime)`, written before any test:
- the regime label source and its version;
- the form of w: `flat` (default), `volatility-scaled`, `extremes-only`, or
  `{0,1}`;
- the numeric values of w per regime state;
- confirmation that the label is *filtered* (real-time), never smoothed.
Basis: `chosen a priori` with reasoning, or `primary source cited`. A w that
was tuned after seeing results voids the row.

**21. Cluster id and effective-trial group.** *(Required.)* The downside-correlation
cluster this strategy belongs to, as assigned in the trial registry, and the
effective number of trials used to deflate it. Two strategies in one cluster
are one bet for diversification and one trial for deflation, whatever their
names say.

**22. Pilot-test record.** The pilot window actually used (instrument, bar size, start, end, embargo gap
size, start, end), the family's minimum trade count it was sized to, the
number of regime labels it spanned, and the outcome. Adjustments made during
the pilot are listed and each is a counted trial. `not run` is a valid value
only for strategies that predate this section.

**23. Judge record.** *(Required.)* The held-out window used (start, end, and its roll-forward batch id — R-EST-3p), then one line per gate, in order, each with its
number and verdict:
- G1 Robustness health gate — `pass` / `fail: <reason>`
- G2 Deflated Sharpe ratio with clustered effective trials — the KC1 value, the deflation applied, the effective N
  it was deflated against, and the resulting **creation score**
- G3 Walk-forward efficiency (predicted vs realised retention) — the ratio and the threshold applied (the
  threshold is a ruling; until ruled, record the ratio and `threshold: unruled`)
- G4 Marginal diversification test — the **lower-tail (downside) correlation** to the held book (all passed strategies, weighted by running score), the tail count it rests on and whether shrinkage was applied, the line
  applied (ruling; until ruled, `line: unruled`), and the verdict
- G5 Alpha decay watch — the historical fade rate recorded for this edge class and
  the monitor it was handed to. **No haircut is applied here.**
Only G2 produces a number. G1, G3, G4 are doors. G5 annotates.

**24. Creation score.** *(Required.)* The G2 number, frozen at the time of
judgement. It is never recomputed on the same data. A change to this field is
a new strategy, not an edit.

**25. Running score.** Starts equal to the creation score. Updated only from
forward results, by two exchange rates — paper below live, both above backtest
(`unruled` until then). This is the field the decay
monitor watches and the only field on the row that is expected to move.

**26. Status and reason.** *(Required.)* Exactly one of:
- `shadow` (Incubation status) — spawned and paper-trading; no capital, no learning weight; awaits the next batch (R-EST-3r)
- `passed` — all doors passed; eligible for capital under the deployment spec
- `failed: G<n> — <reason>` — kept, never re-tested on the same data, usable
  as a placebo control
- `parked: <shortfall>` — turned away at the data gate; the remedy route taken
  (pool / source / rebar / park) and what would re-open it
- `retired: <date> — <decay evidence> — <F28 dial crossed | none>` — never reactivated; may return only as a new spawn citing this row (R-EST-3s); removed from the held book by the
  decay monitor; recipe untouched

---

**28. Stress-sensitivity break-point profile.** *(Required, R-EST-3k.)* Five values recorded at gate 1, each the setting at which the deflated score reaches zero: cost per trade (bps); execution delay (bars); parameter shift (± steps to sign flip, per parameter); regime-label lag (bars); and the 95th/99th-percentile drawdown from trade-order resampling. These are annotations, not scores. The decay monitor compares live cost, delay, lag and drawdown against them and names the first dial crossed as the cause of any fade; that attribution routes the lesson (cost → feasibility grade; lag → regime detection; parameter → family convention; regime → edge map; bad luck → none) and never edits the recipe.

---

## F27 — Duplicate detection, extended (consequence, not a field)

E16 treats two strategies with identical E9, E10 and E14 as one. Section F
adds: two strategies in the **same cluster (F21)** with the **same w(regime)
(F20)** are one *bet* even if their recipes differ. They may both exist in
the library; they are counted once for breadth, and the second must pass G4
against the first.

---

## What completing Section F does NOT establish

- **Not that the strategy is deployable.** Sizing caps, M14 and the Sharia
  authority govern that, in the deployment spec.
- **Not that the judge was right.** It records what each gate found, so a
  later reader can disagree with a specific gate rather than with a number.
- **Not that the origin is true.** A `mechanism-cited` origin cites a paper;
  whether the effect still exists is what G2–G5 and the running score say.

---

## Scope

Applies to strategies spawned by the loop from the date of ratification. The
existing 244 receive F17–F18 only where origin and tier are already knowable
from their record; every other F field is `not run` for them, which is
information, not a defect.

---
---

# E15a — Family conventions

**Status: RATIFIED by Hussain, 2026-08-25.** Companion ruling to Section E.
The record of ratification is the dated entry in `MILESTONE_LEDGER.md`.

---

## What this is, and the two rules that govern its use

Ten families. Each supplies the **entry form, the exit rule, the
pre-registered candidate and the sweep grid** for strategies whose own spec
omits them. Ratified once and cited, so the decision is made ten times rather
than 244.

**RULE 1 — A convention supplies ONLY what the spec omits.** Where the spec
states a value, the spec wins. 51 of 244 name their own indicator and periods;
S168 says "20-day high" and gets 20, not this table's number.

*Why this is stated first: on 2026-08-25 an automated pass applied family
defaults OVER values the specs already carried. 74 strategies produced 19
distinct results, 63 sharing an answer with another, and all 72 runs were
retracted under MAF05's ruling.*

**RULE 2 — A convention is CITED on the run, never absorbed into it.** A
strategy tested on its family's convention has been tested as *the canonical
form of its family* — a real test of the family and a weaker test of the
specific idea. Every run states which fields came from here.

---

## The eleven families

*(Read "ten" until 2026-08-27. `event` was ratified as the eleventh on
2026-08-26 and implemented the same day; this heading and the section it names
had not caught up. The count is now stated in one place only — here — because
two places is how it drifted.)*

Every entry carries its provenance under R1. **Where no published convention
exists, that is stated — a fabricated citation would be worse than an honest
a-priori.** Of the eleven, **one still declines to exist**: `threshold_macro`
returns `SPEC SILENT`. `ratio` did too until its convention was ruled on
2026-08-26.

### 1. `breakout` — channel breakout

| | |
|---|---|
| entry | close ≥ highest close of the prior **N** bars |
| exit | close ≤ lowest close of the prior **M** bars |
| candidate | **N=20, M=10** |
| sweep | N ∈ {20, 40, 55, 100} × M ∈ {10, 20, 40}, M ≤ N |

**R1 — primary source cited:** Donchian channels as operationalised by the
Turtle trading rules (Dennis & Eckhardt, 1983), System 1 = 20-day entry /
10-day exit, System 2 = 55/20. *Verification status: the 20/10 and 55/20 pairs
are consistently reported across secondary sources; the original private
training document has not been read directly.*

*Dated note, 2026-12-21 (F67 / CL-1133, session A11; R-CL1131-1, PROVISIONAL;
`research/R-CL1131-library-rule-fidelity.md` sections 1.4, 2 and 3b):* the entry
row's "≥" and the source this section cites disagree. The Turtle rules enter on
the price **exceeding** the channel high, so a close that only equals it is no
breakout. On the cache, 7,658 of 54,965 entries are exact ties, and 77% of those
are a stale repeated close. The text above is NOT changed: it is version 1 of the
convention, and the code runs it. The strict form exists in
`scripts/run_specifications.py` `r_breakout` as `tie: "strict"`. It reaches a
spawn only as a ruled convention version in `config/family_conventions.yaml`
(addendum 1075 (iv)). Until then the disagreement is recorded on every row as an
owner contradiction (`scripts/loop_background.py` `FORM_BASIS["breakout"]`).

### 2. `ma_cross` — price versus a moving average

| | |
|---|---|
| entry | close > SMA(**N**) |
| exit | close ≤ SMA(**N**) — the same line, no separate stop |
| candidate | **N=200** (daily) |
| sweep | N ∈ {50, 100, 150, 200, 250} |

**R1 — primary source cited:** Faber, *A Quantitative Approach to Tactical
Asset Allocation* (2007), which uses a **10-month** SMA on monthly data. The
200-day daily figure is the conventional daily analogue, **not Faber's own
parameter** — that substitution is `chosen a priori` and is stated wherever
this convention is cited.

### 3. `ts_momentum` — absolute / time-series momentum

| | |
|---|---|
| entry | trailing **N**-bar return > 0 |
| exit | trailing **N**-bar return ≤ 0 |
| candidate | **N=252** (12 months) |
| sweep | N ∈ {63, 126, 189, 252} |

**R1 — primary source cited:** Moskowitz, Ooi & Pedersen, *Time Series
Momentum*, Journal of Financial Economics (2012) — 12-month lookback.
Antonacci, *Dual Momentum Investing* (2014), uses the same horizon for
absolute momentum.

### 4. `xs_momentum` — cross-sectional momentum

| | |
|---|---|
| entry | rank the universe on trailing return **skipping the most recent month**; hold the top **K** |
| exit | rebalance monthly; fall out of the top K → out |
| candidate | **12-1 lookback, K = top third** |
| sweep | lookback ∈ {6-1, 12-1} × K ∈ {top 1, top 2, top third} |

**R1 — primary source cited:** Jegadeesh & Titman, *Returns to Buying Winners
and Selling Losers*, Journal of Finance (1993). **The one-month skip is part
of the convention, not an embellishment** — it exists to avoid the short-term
reversal that contaminates the most recent month, and omitting it tests a
different effect.

### 5. `stretch_reversion` — overextension fade

| | |
|---|---|
| entry | close < SMA(**N**) − **k**σ, σ over the same N |
| exit | close ≥ SMA(N) — revert to the mean, no separate target |
| candidate | **N=20, k=2.0** |
| sweep | N ∈ {20, 50, 100} × k ∈ {1.5, 2.0, 2.5} |

**R1 — primary source cited:** Bollinger Bands (John Bollinger), standard
parameterisation 20-period SMA ± 2σ. *Verification status: the 20/2 default is
universal across charting platforms and Bollinger's own writing; no page
citation held.*

### 6. `rsi_reversion` — RSI extreme

| | |
|---|---|
| entry | RSI(**n**) < **lower** |
| exit | RSI(n) > **upper** |
| candidate | **n=14, lower=30, upper=70** |
| sweep | n ∈ {7, 14, 21} × (lower, upper) ∈ {(20,80), (30,70), (35,65)} |

**R1 — primary source cited:** Wilder, *New Concepts in Technical Trading
Systems* (1978), which defines RSI with a 14-period default and the 30/70
lines. **Given its own family** because 34 of 244 specs name RSI explicitly —
folding it into `stretch_reversion` would apply a Bollinger parameterisation
to a Wilder indicator.

### 7. `vol_target` — inverse-volatility weighting

| | |
|---|---|
| weights | proportional to 1/σ over a trailing **N** bars, normalised |
| rebalance | monthly, on the month turn |
| candidate | **N=60** |
| sweep | N ∈ {20, 60, 120, 250} |

**R1 — chosen a priori.** Inverse-vol weighting is standard practice and the
60-day trailing window is common, but **there is no single canonical published
parameterisation** the way there is for Donchian or RSI. 60 bars is roughly a
quarter — long enough to be stable, short enough to respond to a volatility
regime change. Stated as a choice, not a citation.

### 8. `seasonality` — turn of the month

| | |
|---|---|
| entry | the last trading day of a month |
| exit | after **d** trading days of the new month |
| candidate | **d=3** |
| sweep | d ∈ {1, 3, 5} |

**R1 — primary source cited:** Ariel, *A Monthly Effect in Stock Returns*,
Journal of Financial Economics (1987); Lakonishok & Smidt, *Are Seasonal
Anomalies Real?*, Review of Financial Studies (1988). The last-day-plus-first-
three window is the form these report. *Verification status: the window is
consistently reported in secondary literature; original papers not read
directly.*

### 9. `ratio` — cross-asset ratio signal

*(This entry read **"NO CONVENTION. `SPEC SILENT` by default"** until
2026-08-27. That blank was the original ratification's deliberate decision,
not an oversight — four strategies name both legs and none names a
destination, and "rotate accordingly" was as specific as they got. A
convention was subsequently **ruled by Hussain 2026-08-26**, ledger addendum
83 "E15a `ratio` convention", and this section had not caught up. The
reasoning for the original blank is retained above because it is still why
the convention had to be ruled rather than assumed.)*

| | |
|---|---|
| entry | log ratio of the two legs, z-scored on a strictly trailing window of **L** bars, enter at **Z** standard deviations |
| exit | reversion of the z-score |
| candidate | **L=252, Z=2.0** |
| sweep | Z ∈ {1.5, 2.0, 2.5} × L ∈ {126, 252, 504} |

**R1 — primary source cited:** Gatev, Goetzmann & Rouwenhorst (2006), the
distance method. 1.5/2.0/2.5 sd is the conventional threshold grid across that
literature and 2.0 the most-cited default; 252 bars is Gatev's one-year
formation period.

Two implementation choices, both deliberate: the ratio is taken in **logs**,
because a raw price ratio is bounded below by zero and skewed, so "cheap" and
"rich" are not symmetric; and the window is **strictly backward**, the same
causality rule as `filtered_labels`.

**THREE LIMITATIONS SURFACED BEFORE THE RULING, NOT AFTER — carry them onto
every row in this family.** *(a)* Gatev's published Sharpes are for a
**long-short spread** and this estate is long-only; what is testable here is a
rotation carrying full directional exposure to whichever leg it holds, so the
return is dominated by the commodity's own trend rather than by convergence,
and **a result here is not evidence for or against pairs trading in these
assets.** *(b)* Recent evidence is far worse than the foundational paper —
2021–2024 out-of-sample is **−2.15%/yr with a −20.63% worst drawdown**; the
frequently-quoted ~11% spans 1962–2024. *(c)* **S115, S194 and S049 are one
shared trade, not three** — six-month correlations gold/silver 0.83,
silver/copper 0.72, gold/copper 0.61 — and the duplicate detector groups on
(family, tickers, params) so it cannot see economic equivalence.

### 10. `threshold_macro` — macro level trigger

**NO CONVENTION. `SPEC SILENT` by default.**

"VIX > 30" and "VIX > 40" are different strategies and neither is a published
standard. Where a spec names the level (S054's ruling names VIX > 40, HY OAS >
800bps), that level is `from spec` at precedence level 1. Where it does not,
there is nothing to inherit.

### 11. `event` — dated-event window

**RATIFIED by Hussain 2026-08-26** (ledger addendum 84, "E15a eleventh family,
`event`"); implemented as `run_specifications.event_window`. *(Added to this
section 2026-08-27. The section heading read "The ten families" and carried no
entry for this family for a day after the ruling — the code and the ledger had
it, the governing document did not.)*

**WHY IT IS A FAMILY AND NOT A VARIATION.** The other ten all read a
CONTINUOUS PRICE SERIES and derive a position per bar. Strategies that trade
around dated events — index additions and deletions, rebalance flows, new
listings — have no per-bar signal at all; the position is a function of
distance from an event date. **Wedging index-add front-running into `breakout`
is precisely what produced the 74-collapse**, which is why the amendment was
taken rather than worked around.

| | |
|---|---|
| entry | enter **O** bars from each event date of kind **K** |
| exit | exit after **H** bars held (time barrier only) |
| candidate | **K=add, O=−5, H=10** |
| sweep | K ∈ {add, remove} × O ∈ {−5, −1, 0} × H ∈ {5, 10, 21} |

**R1 — primary source cited:** Shleifer (1986), downward-sloping demand curves
for stocks. **O=−5 is not chosen here** — it is the front-run that S128 and
S129 name in their own titles, so the candidate is read from the specs rather
than set for them.

**THE FOUNDATIONAL EFFECT HAS BEEN MEASURED TO ZERO IN THE MODERN SAMPLE, AND
THIS FAMILY IS THEREFORE GRADE E — A PRE-REGISTERED EXPERIMENT, NOT A
CONFIRMATION.** Greenwood & Sammon, *"The Disappearing Index Effect"*, Journal
of Finance (2025): the abnormal return on S&P 500 addition falls **7.4% in the
1990s → 5.2% in the 2000s → 0.8% in the last decade, statistically
indistinguishable from zero**, while indexation continued to rise. Deletions
follow the same path, **−16.6% in the 1990s → −0.6% in 2010–2020**. Bennett,
Stulz & Wang (NBER w27593) find the positive announcement effect gone and the
long-run impact of inclusion negative. *Both peer-reviewed and replicated —
grade A, and they postdate Shleifer by four decades.*

**This is consistent with what the estate has already measured**: S210 was
tested 2026-08-24 on 261 events with a candidate pre-registered from Shleifer
and **died at KC4 (p=0.1453)** — at the criterion, not at the framework. The
literature predicts exactly that outcome, so the null is the expected result
here and a pass would be the surprising one.

**THREE LIMITATIONS, RECORDED ON EVERY ROW IN THIS FAMILY.** *(a)*
**Index-level proxy, and this is the central one** — the strategies are about
the ADDED NAME, the stock forced into index portfolios, and the estate prices
the INDEX. This measures whether SPY moves around membership changes, a weaker
and different claim. *(b)* **Effective dates, not announcement dates** —
front-running "T−5 ahead of forced demand" needs the ANNOUNCEMENT, which
precedes the effective date and is absent from the source. *(c)* **Add and
remove are nearly the same test here** — most index changes pair an addition
with a deletion on the same date, measured 47.2% vs 47.0% in-market, so
S128/S130 and S129/S131 land near-identically for reasons of construction and
the duplicate detector cannot see it because their params differ.

**A FOURTH, AND IT IS A SIGN ERROR NOT A LIMITATION.** S129 and S131 say
*"avoid"*, and being flat is the null position of a long-only estate. The rule
as implemented tests holding THROUGH the deletion window — the inverse of the
stated trade — so **any result on those two reads backwards.** They are not
runnable in this family as specified.

---

## What is deliberately NOT in this table

**Position sizing beyond E13's `full`.** Sizing is a capital decision and the
2026-08-19 regime-sizing ruling's multipliers remain unmade. A convention here
would take that decision by the back door.

**Stop-losses.** Only `breakout` and `rsi_reversion` carry an exit that is not
simply the entry condition ceasing. A stop multiplier is the most tunable knob
in systematic trading and there is no canonical value; where a spec names one
(S167's ATR stop), it is `from spec` with the multiplier stated separately.

**Any threshold that decides a pass.** These set what is TESTED, never what
counts as success. KC1–KC5 are untouched.

---

## Two families out of ten have no convention, and that is the point

`ratio` and `threshold_macro` return `SPEC SILENT`. That is not a gap in this
ruling — it is the ruling correctly declining to invent a standard where the
field has none, and it routes those strategies to a specification decision
instead of a silent default.

Eight families with a convention, two without, and every citation's
verification status stated.
