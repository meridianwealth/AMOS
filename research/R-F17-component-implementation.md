# R-F17 — the module ↔ spec-component map: the row's premise is REFUTED, and what was built instead

*2026-09-30, eighth session. Charter build order addendum 24 row F17.
Research → break-test → MC → build, and the break-test refuted the design
before it was built, which is the finding.*

---

## 1. The row, and what it assumed

> **F17 NEW** — a module ↔ spec-component map (the fifty component receipts
> cannot count as a coverage ladder until `COMPONENTS` names implementation
> refs) — the backend track's

It assumed the map is a small declaration job: put `implementation_refs` on
`question_bank.COMPONENTS` the way `capability_matrix.json` carries them, and
the fifty component receipts become `part_coverage`'s fourth ladder.

Every row this session was handed was smaller than what was actually there.
This one was **wrong**, not small.

## 2. What exists (measured, not recalled)

`tools/capability_inventory.py --check` was run first, per the standing rule,
on five terms (`component map`, `component_modules`, `implementation_refs`,
`module component`, `component coverage`). All five returned nothing — which
the tool itself says is not proof, so the search continued by reading, and
found three things that matter:

* **`health/question_bank.COMPONENTS`** — `component_no → (label, loop)` for
  all fifty. **No module path anywhere.** `WIRED_AT_BUILD` beside it looks like
  a map and is not: it names the **checker** for thirteen questions, is
  explicitly superseded, and its own comment says *"nothing should read it for
  coverage claims"*.
* **`health/monitors.WIRINGS`** — `component_no → the STORE its receipt is
  judged against` (plus the rows extractor, provenance fields and metric).
  Forty-two of the fifty carry an `artifact` path. This is load-bearing and
  exercised nightly by 200 monitors, so unlike a matrix it cannot rot in
  silence: a wrong path turns its component's A-lens receipt.
* **`health/spec_requirements.py`** — the closest existing mechanism, and the
  precedent that decided this build. It derives requirements from the three
  **loop** specs by ruling id, node and station, grades them
  ABSENT/PRESENT/WIRED/MEASURED, and states the estate's ruling in its own
  docstring: **"derive-never-hand-maintain, H35a's rule"**. It does not cover
  the fifty health components, so F17 is not a duplicate of it — but its rule
  governs F17.

`capability_matrix.json` carries `implementation_refs` on 77 rows and has no
generator: it is hand-maintained. So a declaration *is* an accepted form here —
which is exactly the tension §4 resolves.

## 3. The research, graded

**A — peer-reviewed and replicated.** Automated requirements-to-code trace link
recovery has been studied since Antoniol et al.'s IR-based method (IEEE TSE
28(10), 2002) and surveyed through feature location (Dit, Revelle, Gethers,
Poshyvanyk, *JSEP* 25(1), 2013). The settled finding is that it does not reach
precision sufficient for full automation: the best recent figures on a real
industrial specification are **P ≈ 0.73 / R ≈ 0.89**, and the field's own
conclusion is that *current precision and recall are not yet sufficient to
enable reliable full automation in industrial practice* — automated recovery is
a **candidate generator**, and human vetting is still owed.

**A — peer-reviewed.** Trace links **decay** as artefacts evolve independently,
and a stale link is not merely useless but actively harmful, because it misleads
about the system's actual structure (Mäder & Gotel on semi-automated trace
maintenance).

**B — practitioner-measured, self-published by someone selling the approach.**
80% of surveyed practitioners name cost as the primary barrier to traceability
adoption, manual maintenance being the dominant contributor (Ruiz et al. 2023,
cited by the ReqToCode preprint, which is advocating its own alternative — so
the figure shapes the decision and does not decide it).

**C — marketing and anecdote, not leaned on.** "The most common RTM failure mode
is abandonment; teams create beautiful matrices during planning, then never
touch them again." Directionally consistent with the A and B findings; used for
nothing load-bearing.

**E — worth pre-registering, explicitly unvalidated.** *ReqToCode: Embedding
Requirements Traceability as a Structural Property of the Codebase* (preprint,
Feb 2026, **no empirical validation** — no precision, no decay measurement, one
illustrative example). Its idea is the right one and is the source that argues
**against** F17 as written: reject the external matrix, generate language-native
artefacts so a broken trace is a **compile failure** rather than silent
degradation. And it states the limitation that turns out to be the hinge:

> "relies on developers consistently referencing the generated Traceables. If a
>  developer implements a requirement without adding a trace reference, the
>  system cannot detect the omission."

## 4. Break-test: both derivable channels MEASURED, before any design

Two channels the repo's own records support, measured against the live tree.

| channel | what it is | components reached | modules reached |
|---|---|---|---|
| STORE | `WIRINGS[no].artifact`, then every module whose path literals name it | 13 of 50 | 15 of 417 |
| LABEL | the component's canonical spec label cited in a module's text (`spec_requirements`' PRESENT grade) | 19 of 50 | 40 of 417 |
| union | | **32 of 50** | **75 of 496** |

**Three findings, each from running it rather than reasoning about it.**

**(a) The naive store channel maps the CHECKER, not the implementation.** Before
any exclusion, the store channel's worst module was `health/monitors.py` at
**41 of the 50 components** — because that module *is* the checker and therefore
names every store. Naming a store is **reading** it. `loop_stages.py` already
draws this distinction in its own docstring (*"Reads by reporting and health
modules inside a closure are OBSERVATION, not learning, and are listed apart"*),
so the convention was reused rather than invented.

**(b) A defect in my own first exclusion, found by reading the output.** Holding
`health/` and `reporting/` apart **globally** emptied components **48 (Shared
truth layer), 49 (Two-lane cadence) and 50 (Harness itself)** — and for a
CROSS-CUTTING component the harness *is* the implementation. The rule is
therefore **per component loop, not global**; with it, those three fill from
`health/ledger.py`, `health/graphs.py` and their neighbours. This is now the MC
gate's `--plant-observer`, and it is the plant that fires first.

**(c) The precision probe is the refutation.** Of the **6 components reached by
BOTH channels, only 2 share a single module.** The four that disagree disagree
instructively:

| component | store channel says | label channel says |
|---|---|---|
| 3 Background pre-screener | `prospecting/kraken_listing_feed.py`, `runtime/command_executor.py` | `prospecting/pre_screener.py` |
| 37 Shortfall decomposition | `prospecting/boundary_learning.py`, `research/creation_feedback.py`, `research/held_book.py`, … | `research/measurement_runner.py` |

For component 3 the label channel is plainly right and the store channel names
two modules that merely write `screen_buckets.json`. **2 of 6 agreement is far
below the ≈0.73 precision the literature calls insufficient for automation.**

**(d) The store channel structurally cannot claim exclusivity.** Ten stores serve
two to four components each — `fabric_ledger.jsonl` serves 4, 5, 15 and 16;
`telemetry.jsonl` serves 37, 38, 40 and 42 — and eight components carry no
`artifact` path at all.

## 5. Why the row's premise is refuted, and it is architectural

`WIRINGS` is the answer to a question nobody asked out loud: **a component is
graded from its RECORD.** Each component's receipt is judged against the store
that component writes, and a store is written by a handful of modules. The other
~400 parts are invisible to component grading **by construction, not by
omission.**

So the fifty component receipts **can never be a PART-coverage ladder**, however
the map is built. Making them one would require a hand-declared, hand-vetted map
of 50 components over 417 parts — the artefact the A-grade literature measures as
decaying, the B-grade survey prices at 80%-of-practitioners cost, and which
**re-opens a settled ruling in this estate**: H35a's derive-never-hand-maintain,
written into `spec_requirements.py`.

That is the check the user's own pre-adoption list asks for, and it fires:
**a settled ruling it re-opens.** The others were run too — no reused holdout and
no fit (there is no threshold to tune, and the channels were fixed a priori
rather than selected on their yield, so **no uncounted trials**); no hindsight
labels, with one near-miss caught and built against (§6, the source-not-disk
guard); small N per cell is real and is why the output carries **names and
counts, never a rate**; no cost figure; and the duplication check is §2, which
found the technique's owner (`loop_stages.path_literals`, reused) and the
nearest module (`spec_requirements.py`, different population).

## 6. What was built — and what it does that no check requires (R3)

`adaptive_apex/health/component_implementation.py`. Not a map claiming
precision: a **candidate-link set that carries its own disagreement rate**, plus
**the two omissions named in both directions**.

* per component: `by_store`, `by_label`, `observers`, `agreed`, the store and
  how many components share it, and one word — `CANDIDATE_AGREED`,
  `CANDIDATE_CONFLICT`, `CANDIDATE_WEAK`, `NONE`. **Every word begins
  `CANDIDATE_`**, and `not_a_claim` carries the measured 2-of-6 agreement beside
  the links as their own provenance (R1).
* **`unimplemented` — 18 of 50 components, BY NAME.** This is the gap. Today all
  fifty carry a graded receipt every night, so the nightly report reads *"fifty
  components, all graded"* while a component implemented by **nothing** would
  still be graded — SKIPPED or AMBER off an empty store — rather than reported as
  unimplemented. No check required this list; it is what the mechanism is for,
  and it is a work list rather than a percentage.
* **`unnamed_parts` — 421 of 496.** This is the reverse omission, and it is the
  one ReqToCode states it cannot detect. **This estate can, because it has a
  census of its own parts.** That is the one place this build is better than the
  research's own best answer, and it is better for a structural reason rather
  than a clever one.

**Guards, each earned rather than supposed.** MIRROR — this module names all
fifty labels in its docstring, so the label channel would name it fifty times;
excluded by resolved path and the exclusion is **counted**, because a silent
exclusion is how a census starts lying. OBSERVER, per loop (§4b). **SOURCE, NOT
DISK** — the store channel keys on the path literal in the source and never on
the store existing, so a module implementing a component whose store has never
been written is still found; keying on existence would have made the map a
function of what happened to have run, which is the hindsight-label trap in this
problem. NO EXCLUSIVITY (§4d). SILENT PASS — an empty derivation raises.
DETERMINISM — no clock, no randomness.

## 7. Verification

* `tests/test_component_implementation.py` — **16 pins**, none of them a figure:
  the headline numbers move with the tree, and a figure in a test is the
  stale-count defect this estate has been bitten by repeatedly, so the
  **properties** are asserted instead.
* `scripts/mc_component_implementation.py` — 300 random worlds, six invariants
  (partition · exact reference · source-not-disk · observer-per-loop ·
  no-exclusivity · word honesty). **MC GREEN**, 50 conflicting components seen
  across the worlds so the conflict path is exercised rather than assumed.
* **Five plants, every one RED**: `--plant-substring` 229/300,
  `--plant-disk` 295/300, `--plant-observer` 128/300 (first failure at world 10
  on **component 48** — the exact defect of §4b), `--plant-exclusive` 252/300,
  `--plant-agreed` 48/300.

## 8. NOT emitted, deliberately

No `L.` key is emitted and the charter page is untouched. A fourth ladder on
`L.partCoverage` changes a closed shape, and **CR-044 is itself still unsigned**
— stacking an unsigned change on an unsigned change is how a contract stops
meaning anything. `fourth_ladder(derived, registry)` is built and pinned so the
wiring is one call when the CR is signed, and it carries its own note saying the
ladder measures **record** coverage, so a thin count cannot read as a coverage
failure when it is the architecture.

**Proposed for Hussain, not decided here.** F17's real question is now a
governance one, and it has exactly two honest answers:

1. **Close F17 as refuted** and re-label the fifty component receipts as *record*
   coverage in the report's own words — which is what they have always measured.
   Costs nothing, and the `unimplemented` list stands on its own as the finding.
2. **Commission a hand-vetted declaration** of `component_no → implementation
   refs`, accepting the decay cost the literature measures, with the derivation
   above kept as the candidate generator and the disagreement report as the
   standing check on the declaration's staleness.

The **stated default implemented here is (1)**, because it re-opens no ruling.
(2) re-opens H35a and is not engineering's call.

## 9. Recorded, not built

* The eight components with no `artifact` path (22, 24, 25, 28, 29, 36, 43, 45)
  are invisible to the store channel entirely. Whether that is a wiring gap or
  correct for those components is `WIRINGS`' own question, not this module's.
* `WIRINGS.grounded_store` is **prose** (`"fabric_ledger LOOKs"`), not a path,
  and is deliberately not read as one. A second store per component would widen
  the channel if it were ever structured.
* The label channel's noisiest labels are ordinary English — `Data gate` names 12
  modules, `Trial registry` 6, `Edge map` 5. A label whose words are common is
  weak evidence in a way a rarer label is not, and the output does not currently
  distinguish them. It would be a per-label specificity weight, and it needs its
  own measurement before it is worth having.

---

## 11. RULED: closed as refuted, 2026-10-01

§8 put F17 to Hussain as two routes. He signed route (1), **verbatim**:

> "the useful half where the code for a component is missing is good. signing
>  that"

**What that ratifies, stated so nothing is read into the signature that is not
in it:**

1. The components-with-no-implementing-module finding is **ratified** and kept
   as a standing measurement.
2. **F17 is CLOSED as refuted.** The fifty component receipts are *record*
   coverage and are not a part-coverage ladder.
3. **Route (2) is not taken, and this is NOT a ruling against it** — a
   hand-vetted declaration was not put to him and he did not refuse it. It is
   simply not commissioned; re-opening it needs its own evidence and ruling, and
   H35a stays unamended.
4. **No CANDIDATE link becomes a verified one.** The agreement measured 2 of 6
   and travels with every count.

**Built on the signature.** The finding was derivable on demand and visible
nowhere, which for a standing measurement is the same as absent.
`report_line` now runs nightly inside `full_assurance`'s own guarded section and
**leads with the absence** — the one thing no other line in that report can say,
because all fifty components carry a graded receipt every night and a component
implemented by nothing still reads as graded. It **names** the components rather
than printing a share, so it is a work list; it carries the agreement so the
count is never a map; and it **files nothing**, because whether an unimplemented
component is a work order is the operator's call (the `spec_requirements`
precedent — eighteen against a WIP cap of eight would bury the ones that
matter).

**A regression of mine, found and fixed before committing.** The first wiring
let the derivation's silent-pass guard reach `guarded()`, so a root with no
`adaptive_apex/` surfaced as a *degraded-mode limitation* in every test that
runs assurance against a temporary tree — and cost the suite five minutes of AST
parsing nothing usable. `test_health_full_assurance` caught it, correctly. A
root with no modules is not a limitation of the run: the guard is right to
refuse, and the wiring is what must read that refusal as the honest "not
derived" line. Pins 18 → 20.

OneClick ledger addendum **465**.
