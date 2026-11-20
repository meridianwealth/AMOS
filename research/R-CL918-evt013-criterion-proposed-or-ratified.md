# R-CL918 — EVT-013's change criterion: proposed by its module, "ratified" by a ruling

Row CL-918, cluster F25-GOV-CITED-RULINGS, session A10, worktree wt-A10.
Research only until ruled. Logged by A8 while binding R-COV-12's 0.10 in
`adaptive_apex/health/ruled_figures.py`. This note follows the four steps in
strict order, one commit each. **This commit is STEP 1 only**: every option
broken alone, on our own stores. No recommendation is made here.

**Four-step: step 1 of 4**

## Route (R4)

**The claim, with its file and its quote.** Two owners disagree on whether
EVT-013's criterion (support-set change OR total variation >= 0.10) is ratified.

- `adaptive_apex/runtime/regime_events.py`, docstring: "THE CRITERION — PROPOSED
  2026-08-13, AWAITING RATIFICATION". Over the constant: "PROPOSED 2026-08-13,
  awaiting ratification". Provenance: "CHOSEN A PRIORI from the failure mode
  §21 names. Not derived from data; no external source is cited and none is
  claimed."
- `MILESTONE_LEDGER.md` addendum 46 (2026-08-13): "The EVT-013 change criterion
  and its threshold are **PROPOSED**, not ratified", and its section heading
  "THE EVT-013 CRITERION — PROPOSED, NOT RATIFIED".
- `adaptive_apex/governance/ruling_register.py`, R-COV-12 (IN_FORCE, ratified
  2026-08-14 by Hussain, `text_provenance="OPERATOR_VERBATIM"`): "...emitted by
  Apex's own machinery under EVT-013's ratified criterion (support-set change
  OR total variation >= 0.10) - never written by the builder."

**The steps, in order.**

1. Our own cached data: answers nothing about ratification. It is used below
   for what the criterion DOES.
2. The failing thing's own docstring: says PROPOSED. Answers against the ruling.
3. Provenance and scope: chosen a priori; scope is the event's firing rule.
4. Who consumes the value: `adaptive_apex/scenarios/family_regime.py` (the
   RG1-1 and RG2-3 oracles), `family_regime_builders.py` (the RG1-1, RG2-1 and
   RG2-3 builders) and `adaptive_apex/health/ruled_figures.py` (A8's binding).
   **No production decision reads it.** `regime_events.py` says so itself: "No
   consumer is required and none is wired." `scripts/regime_loop.py` records
   labels and does not call `detect`.
5. The store: `data/loop_state/cross_asset_regime_calls.jsonl` holds real
   distributions. No store holds an emitted EVT-013 event.
6. The ledger: 12 lines name EVT-013. Addendum 46 says PROPOSED twice.
   Addendum 69 (2026-08-14, "Ratified by: Hussain") says once, in its own
   prose: "which applies EVT-013's ratified criterion — support-set change
   **OR** total variation ≥ 0.10". No line ratifies the criterion. A
   whitespace-normalised search for "criterion is ratified", "ratify the
   criterion" and "ratifies the criterion" returns nothing.
7. External research: step 2 of this note, not yet done.

**The step that answered:** none. Steps 2 and 6 disagree with the register.
By R4 clause (a) the contradiction is the finding.

## What exists (drill step 3)

`tools/capability_inventory.py --check "total variation"` names one module,
`runtime/regime_events.py`. No second detector, and no measurement of the
threshold on record before this note.

## Differential

Two candidate gaps, and what separates them.

- **G1, a stale document.** Hussain adopted the criterion on 2026-08-14 when he
  ratified addendum 69, whose prose states it with its figure, and the module
  docstring and addendum 46 were never corrected.
- **G2, a word nobody ruled.** The session that wrote addendum 69 called the
  criterion "ratified" in passing. The ruling that day was about two builders.
  The backfill then copied the word into R-COV-12.

**Evidence that separates them, measured on this tree.**

- The estate's own form for ratifying a proposal, the same week: addendum 45's
  "ratification note, appended 2026-08-13" says "All three proposals in
  addendum 45 are RATIFIED by Hussain", names each one, and strikes the
  PROPOSED text. Addendum 46 carries no such note for the criterion.
- R-COV-12 is stored as `OPERATOR_VERBATIM`. Addendum 69 defines that label:
  "the ledger preserves the operator's words in quotation marks, and those
  words are stored." R-COV-12's distinctive phrases are not in the ledger at
  all: "drives a real distribution change", "never written by the builder" and
  "own machinery" each return 0 hits, whitespace-normalised. The only quoted
  operator words on this ruling in addendum 69 are: "drop the Apex-produced
  event → the oracle fails."
- So the word "ratified" has no quotable original, and the label that says it
  has one is wrong for this entry.

The evidence favours G2. It does not exclude G1: Hussain did ratify addendum
69 as a whole, and that addendum states the criterion and its figure.

## Gap (R3)

What is missing: a recorded act that settles the criterion's status, either
way. What the system does today in its absence: the module and addendum 46 say
PROPOSED; a ruling in force and `ruled_figures.py` treat 0.10 as a ruled
figure; three scenario builders and two oracles score against it. A reader of
the register is told a ratification happened that the ledger does not hold.

## Classification

A ruling question (the row's needs_ruling cell is YES). Ratifying a figure, or
correcting a ruling's text, is Hussain's. Nothing is built here.

## STEP 1 — every option broken alone, on our stores

**The measurement.** `research/measure_cl918_tv.py` (read-only, no random
draw), output `artifacts/measure_cl918_tv.json`, run 2026-11-20 on the live
store `data/loop_state/cross_asset_regime_calls.jsonl` (6,728 rows, 6,653 with
a distribution). It applies `regime_events.total_variation` and both limbs to
every pair of successive daily calls, one call per bar, within one estimator
version. The current version is CROSS-2 on PANEL-I2: 1,334 calls, 2021-07-22
to 2026-11-18, 1,333 pairs. All figures below are derived from data, that
store, that version, unless a version is named.

| Fact | CROSS-2, PANEL-I2 |
|---|---|
| Pairs | 1,333 |
| Day-to-day total variation, median | 0.037 |
| 75th, 90th, 99th percentile | 0.109, 0.247, 0.604 |
| Criterion fires | 370 (27.8% of days) |
| ...by the total-variation limb | 370 |
| ...by the support-set limb | 0 |
| Label changes | 137 |
| Label changes that did NOT fire (below 0.10) | 24, smallest 0.0087 |
| Fires with NO label change | 257 |

Fires of the total-variation limb at other thresholds (same 1,333 pairs):
0.01: 999 · 0.02: 840 · 0.05: 578 · **0.10: 370** · 0.15: 248 · 0.20: 174 ·
0.30: 93 · 0.50: 31.

The three other versions in the store agree in shape: 383 of 1,302 (CROSS-2,
PANEL-I1), 301 of 1,301 (unversioned, PANEL-I1), 933 of 1,695 (the first
sweep). The support limb fires 0 times in all four: every call has exactly
three states.

### Option A — ratify 0.10 as it stands, with its evidence

- **Break A1: the evidence it would be ratified with is partly untested and
  partly contradicted.** The module's reason is "0.10 is set high enough that
  estimator jitter and float noise cannot reach it". No measurement of jitter
  exists. On the store, a day-to-day move reaches 0.10 on 27.8% of days, and
  the 75th percentile is 0.109. Whether those moves are jitter or real
  movement, this store cannot say: the versioned data has no bar called twice,
  and the 1,018 same-bar recalls in the first sweep all have total variation
  0.0, which shows the estimator is deterministic and nothing about its noise.
- **Break A2: the event is not rare.** An event named "regime state changed"
  that fires on more than one day in four is a different thing from what a
  consumer would expect to act on. No consumer exists yet, so nothing has
  tested this.
- **Break A3: half of the criterion has never fired on real data.** The
  support-set limb fired 0 times in 5,631 pairs across four versions. It would
  be ratified on construction alone.
- **What holds.** The floor does the job §21 asks: 24 label changes below 0.10
  did not fire, the smallest at 0.0087. And 257 fires carried no label change,
  the converse case §21 names. Both claims of the docstring that can be
  checked on the store are true on it.

### Option B — re-derive the threshold

- **Break B1: the data names no threshold.** The fire count falls smoothly
  from 578 at 0.05 to 174 at 0.20. There is no gap or plateau that picks a
  value. A re-derivation needs an objective, and the objective needs a
  consumer. There is none.
- **Break B2: it moves scored scenarios.** RG1-1 scores "29 transitions fire"
  under 0.10 (addendum 69), and RG2-1 and RG2-3 read the same constant. A new
  value changes what those builders emit. R3: nothing about a check may change
  in the same act as a build.
- **Break B3: hindsight.** Any value fitted on this store is fitted on the
  whole history the scenarios replay. It would need a held-out span, and the
  store has one current estimator version with 1,333 days.
- **What holds.** B is the only option that would replace "chosen a priori"
  with "derived from data".

### Option C — strike R-COV-12's word "ratified" by dated note

- **Break C1: the entry is labelled the operator's own words.** Striking a
  word in an `OPERATOR_VERBATIM` text reads as editing Hussain. Measured
  above, the label is itself unsupported for this entry, so the correction
  has two parts, the word and the label, not one.
- **Break C2: it leaves the criterion with no status.** Three builders and two
  oracles go on scoring against a figure that is then, on every record,
  PROPOSED. `ruled_figures.py` binds 0.10 to R-COV-12 with the quote "total
  variation >= 0.10"; the figure stays in the ruling's text, so the binding's
  quote still matches, but what it asserts (a figure a ruling STATES) becomes
  a figure a ruling mentions.
- **Break C3: it may undo something Hussain meant.** G1 is not excluded. If he
  did mean to adopt the criterion on 2026-08-14, C records the opposite.
- **What holds.** C is the only option that changes no number and no scenario,
  and it makes the register agree with the module and with addendum 46.

## Limits of step 1

- One store, one estimator family (the cross-asset model). The per-asset
  loop's store holds labels only, so the criterion cannot be measured there.
- Successive DAILY calls. The criterion says nothing about the interval
  between calls, and a different cadence gives different counts.
- No emitted EVT-013 event exists in any store; every figure here is the
  criterion applied after the fact by the measurement script.
