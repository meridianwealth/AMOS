# R-F18 — the allocator's counterfactual: the scheduler records a CONSTANT, and most of the table was already in the record

*2026-10-01, eighth session. Charter build order addendum 25 row F18.
Research → break-test → MC → build.*

---

## 1. The row

> **F18 NEW** — a structured counterfactual allocation table beside each
> `ALLOC-` batch (the scheduler records prose) — needed before the allocator's
> `improving` can be measured; backend track

The row is right about the symptom and wrong about the cause, in three separate
ways. Each was measured.

## 2. What exists (measured, not recalled)

`tools/capability_inventory.py --check` was run first on `counterfactual`,
`allocation` and `allocator`: **14, 16 and 19 modules** respectively. Reading
them mattered — several counterfactual mechanisms already exist and none of them
is this one:

* `research/cost_sensitivity.py`, `scripts/cost_sensitivity_weekly.py`,
  `scripts/counterfactual_cost_rejudge.py` — counterfactuals at a different
  **cost**. `artifacts/counterfactual/` is theirs (`"kind":
  "cost_sensitivity"`).
* `health/remediation_v9.py` — H56–H59's counterfactual engine, for
  **remediation**.
* `health/decision_quality.py` — H71, *"decision quality apart from outcome"*,
  which is the closest in purpose. Its docstring says its vocabulary wires
  *"the EXISTING gate ledger and allocator counterfactuals"* under a
  *"no-new-machinery clause"*. **That is a document claim about the code, and
  checking it is what found F18's real shape.**

## 3. Break-test — three findings, all measured

### (a) There are ZERO `ALLOC-` batches

`data/tester/telemetry.jsonl` carries **13,446 rows and not one batch**. The
allocator has never run one — consistent with `health/allocator_learning.py`
grading its questions SKIPPED *"until the first batch exists"*. So this is built
against **planted** batches and proved on them, per the standing ruling that a
build is never blocked on evidence that does not exist yet.

### (b) The scheduler does not record prose. It records a CONSTANT

`testing/scheduler.py:180` is the **only** production call to
`telemetry_store.write_batch`, and it passes:

```
counterfactual_allocation=(
    "hysteresis inactive: with contests enabled the "
    "top remainder scores would have challenged the "
    "incumbents — recorded for the margin's future "
    "calibration"),
```

An unconditional string literal. It depends on no candidate, no score, no class
and no trigger, so **every batch ever written would carry the identical
sentence**. And `write_batch`'s own guard — `_require(row, (… ,
"counterfactual_allocation", …))` — checks only that the field is **non-empty**,
which a literal satisfies. The guard measures presence, not content, so nothing
in the estate can currently see this.

### (c) Most of the counterfactual was already in the record

The row reads as though the data is missing. It is not. `candidate_table`
carries **every scored candidate, winners and losers**, and `write_batch`
refuses an empty one for exactly this reason:

> "an allocator that records only its picks has hidden its own counterfactual"

And the losers carry their scores: `scheduler` appends `remainder_T1` rows with
`"score": round(s, 6)` and a `reason`. **So the structured table is a
DERIVATION, not a new measurement** — the third time this session a row's bind
turned out to be in a different place from where the row put it (F17's was
architectural, F14's was a decoy field, this one is unextracted data).

### (d) The one genuinely missing piece — and it explains the constant

The prose claims the top remainders *"would have challenged the incumbents"*.
**That contest cannot be evaluated from the record, even in principle.**
`schedule` receives

```
live = {cls: list(ids) for cls, ids in incumbents.items()}
```

— incumbents arrive as **strategy IDs only**, with no scoreable candidate behind
them, and the function scores only `candidates`. No incumbent is ever scored at
decision time. **The author could not compute the contest, so a sentence was
written in its place.** Closing it is a change to the scheduler's **caller
contract** (incumbents would have to arrive as scoreable candidates), not a line
in the scheduler, so it is recorded here rather than taken.

## 4. The split that makes the derivation honest

A `remainder_T1` row means one of two quite different things, and lumping them
would make a structured table as useless as the constant:

| state | what it means | counterfactual |
|---|---|---|
| **lost on score** | the batch filled ≥1 slot in that class, so this candidate was scored against the winners | **derivable**: the margin against the lowest filled score — *who was next, and by how much* |
| **never competed** | the class was already full, so no contest happened | **UNDERIVABLE**: it needs the incumbents' scores, which do not exist (§3d) |

An underivable row carries `margin: None` and the reason — **never a margin of
zero**, and never silently omitted.

## 5. A property of the scheduler found by running the gate, not by reading it

The MC gate's first spelling of its margin invariant asserted the margin is
**never negative**. It went **RED on the clean run** — and the module was right,
the invariant was wrong.

`schedule` recomputes every score through `rho_after_fill` after each addition,
so **a winner's score is the one it had when it was taken while a remainder's is
the one it had at the end.** A remainder can therefore end up ABOVE a candidate
already given a slot. That is a real and interesting statement about the fill
**order**, and clamping it to zero would have hidden it. The derivation now
keeps the negative margin and makes it **explain itself on the row**; the
invariant is that it does so.

This is the same lesson as the walker repair earlier in the session, arriving
from the other direction: there, the check's written claim about itself was
false; here, my own check's claim about the code was false. **In both cases
running it, rather than reading it, is what settled the matter.**

## 6. What was built

`adaptive_apex/testing/allocator_counterfactual.py`

* `derive(batch)` — per slot class: `filled` with scores, `lowest_filled_score`,
  `contested`, `near_misses` ordered by score with each one's `counterfactual`,
  `margin` and `why`, `closest_margin`, `underivable`, and the counts of
  pinned / parked / ineligible (which **did not lose a contest** and so never
  appear as near misses).
* `prose_variation(batches)` — the distinct-value count. **`constant` is true
  exactly when there are two or more batches and the field takes one value**;
  one batch alone is not evidence of a constant.
* `summarise(batches)` — every batch derived plus the prose finding. An empty
  sequence reads as an explicit absence: *"an absent batch is not an allocation
  that went well."*
* **The derivation never reads `counterfactual_allocation`** — deriving from the
  constant would import the defect — and a test proves the same table with two
  different prose values derives identically.
* `CounterfactualRefused` on a batch with no candidate table: `write_batch`
  refuses to write one, and this refuses to summarise one.

## 7. What the mechanism does that no check requires (R3)

It makes the allocator's own near-misses a readable table — *who was next in
each class and by how much* — and it makes **the constant prose detectable**,
which the field's own guard structurally cannot do because it checks only for
non-emptiness. Neither turns any check green: today both are invisible because
no batch exists.

## 8. Verification

* `tests/test_allocator_counterfactual.py` — **18 pins**, including one that
  asserts the live store **still** carries no batch (so if one ever appears,
  this build's planted proof is re-read against the real thing rather than
  trusted), and one that runs the derivation over a row produced by the **real**
  `telemetry_store.write_batch` rather than a shape the test invented.
* `scripts/mc_allocator_counterfactual.py` — 400 random worlds, six invariants
  (partition · the uncontested split · margin within its own class · no score no
  margin · constant prose · blindness to the prose). **MC GREEN**, with **1,416
  derivable and 1,476 underivable** near misses across the worlds, so both
  branches are heavily exercised rather than assumed.
* **Five plants, every one RED**: zero-margin 253/400, cross-class 248/400,
  unscored 160/400, prose-blind 1/400, prose-read 400/400.

## 9. Stated limitations

1. **Nothing is proved on a real batch, because there is none.** Every figure
   here is from planted worlds. The pin in §8 is what converts that from an
   assumption into a tripwire.
2. **The incumbent contest stays underivable** and is reported as such. It is a
   caller-contract change (§3d) and not this row's.
3. **The constant prose is NOT changed.** Detecting it and replacing it are two
   acts; replacing it means deciding what the scheduler should write instead,
   which is the same caller-contract question. The derivation stands beside the
   field rather than overwriting it.
4. **Nothing is emitted** — no `L.` key, no page change. The allocator has no
   batch to show, so a key would render an absence.

## 10. Recorded, not built

* `health/decision_quality.py`'s *"no-new-machinery clause"* names "allocator
  counterfactuals" as existing. After this build one exists; before it, the
  clause was pointing at the constant. Worth re-reading H71 against this module.
* `telemetry_store.write_batch`'s `_require` checks presence and not content for
  every field it names, not just this one. Whether any other required field is
  satisfied by a literal is a question for that store, measured the same way.
