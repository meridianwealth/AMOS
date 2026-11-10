# Adaptive Apex → AMOS — Claude Code orientation

**Sharia-screened** crypto trading system being brought up to the ARCH-06 v1.6
architecture. *Screened*, not *compliant* — see Standing rules.

> **This file carries rules, pointers, and state that has earned its place.**
>
> Restructured 2026-08-05, after repeated failures of one kind: the file
> restated state that lives elsewhere, and every restatement is a copy that
> drifts. That is R-002's shape applied to the orientation document. The full
> diagnosis, the error count, and what was and was not fixed are in
> `MILESTONE_LEDGER.md` — deliberately there and not here, because a tally of
> past errors is itself state.
>
> Counts, suite status and open-defect lists have been removed and replaced by
> pointers naming the question each answers. The cost section stayed: see
> **Earned state** below for what that required.
>
> **This was the last wholesale rewrite.** From here, corrections are
> strike-with-dated-note. `tests/test_claude_md_makes_no_stale_claims.py`
> enforces the mechanical part — read its docstring before trusting a pass.

---

## Where things live

Each row names the **question** it answers, not the answer. A pointer that
survives any change to its target is a pointer that tells you nothing.

| Question | Where the answer lives |
|---|---|
| What to build, in what order, to what Definition of Done | vault `05-build/milestone-plan.md` |
| What is blocking, and what is not mine to decide | vault `05-build/open-items.md` |
| What the architecture requires, by section | vault `01-architecture/` |
| Which scenarios exist, by domain, and how many | vault `02-scenarios/` |
| Why a rule exists — the ruling and its grounds | vault `03-decisions/` (DR/FIX records) |
| What defects are known | vault `04-findings/00-findings-register.md` |
| What a term means | vault `06-reference/glossary.md` |
| What was built, when, and what it was verified against | `MILESTONE_LEDGER.md` |
| What each strategy did, and what each measurement showed | `STRATEGY_HISTORY.md` |
| Whether the suite passes, and how many tests there are | run `python -m pytest tests/ -q` |
| Which milestone is in progress, and what is open on it | `MILESTONE_LEDGER.md`, read bottom-up |
| Whether a Sharia decision is ratified | the dated `MILESTONE_LEDGER.md` entry — never a vault note, never a draft |
| Which milestone ports which reference file | `meridian-reference/README.md` |
| **Does this capability already exist?** | **`tools/capability_inventory.py`** — run it with `--check <term>` BEFORE building |
| What must be true before backtest, paper or live | vault `06-reference/strategy-run-order.md` |
| What IS a strategy's rule, and what fills the gaps | `Strategy-Intake-Feasibility-Checklist.md` §E and §E15a |
| **How do I run the library backtest?** | `scripts/run_specifications.py` — pass a `--recorded-on` date; add `--dry-run` to group without executing |
| **What did a strategy measure, and when?** | the `post_test.jsonl` under that strategy's folder in `data/backtests/`, **last row**. Append-only, so earlier rows are history |
| **What regime is it, right now?** | `scripts/regime_loop.py` (per-asset, live) and `scripts/cross_asset_loop.py` (one joint view) |
| **Is a crypto asset tradeable under §8?** | `compliance/crypto_screening.py` — Group A is spot-route, Group B is research-only |
| **What could this strategy have DONE?** | `research/monte_carlo.py` — drawdown distribution, not the one realised drawdown |
| **Why did KC4 kill it?** | `adaptive_apex/research/hansen_spa.py`, its `spa_decompose` — which model won, and how far short the bar was |
| **What IS edge, formally?** | ARCH-06 **§43 G6-2**: lower 95% bound on realised NET Sharpe, after registry costs and modelled impact, over a **pre-registered** window |

The vault is granted to the session via `--add-dir` at `~/Documents/AMOS-vault/`;
the reference implementations at `C:\dev\AdaptiveApex\meridian-reference\`.


## What governs

**ARCH-06 v1.6.** Where the code and the architecture disagree, the code
changes. Where the architecture is silent, existing behaviour stands.

*Orientation, not a standing rule, and the version pin stays.* A version pin is
**identity** state, not decaying state: a bump is a deliberate governance act,
so it cannot drift silently — which is the failure mode the four-way split
exists to prevent. It is also not timeless, so the rules shelf is the wrong
one for it.

---

## Standing rules

Rules only. Where a rule once carried an illustrative fact, the fact has been
removed: the facts went stale while the rules stayed true, every time.

- **Never regress a passing test.** Breaking one stops the milestone — fix or
  revert before continuing. Never ship a known regression "to fix later."
- **A pass count cannot detect a deleted test.** Report tests collected
  alongside tests passed, always, and record both before and after any edit to
  a test file. Never edit a test file by range or span replacement — edit by
  function identity.
- **CHECK WHAT EXISTS BEFORE YOU BUILD.** Run `tools/capability_inventory.py`
  with `--check <term>` first, every time.
  *Why, specifically:* on 2026-08-25 one session built **four** things that
  were already in this repo — a regime estimator (SVC-024 had shipped twelve
  days earlier, with a fitted HMM beside it), a prose asset-class classifier
  (a structured `asset_class` column sat on every row), an escalation of 25
  instrument decisions (checklist item A1 already assigned that field), and
  regime scoring (`runtime/call_store.py`, a ruled call ledger, already
  existed). None was a process failure; all four were not knowing what was
  there. The inventory is GENERATED, so unlike a written list it cannot go
  stale and tell you the opposite.
  *Extended 2026-08-26:* it now scans **`scripts/` and `tools/` as well as
  `adaptive_apex/`**. It did not before, so every RUNNER and PIPELINE was
  invisible to it — `scripts/run_specifications.py`, both regime loops, the breadth
  builder, the vendor fetchers. A session asking "do we have a regime loop?"
  got no hits and would have built a second one, which is this tool's own
  failure mode reappearing inside the tool. **A library module says a
  capability exists; a script says how it is INVOKED, with what inputs, and
  what it writes.** Both matter before building.
- **A self-declared placeholder is a SEAM, not an absence.**
  `PlaceholderEstimator` says of itself *"not fitted, not calibrated, not an
  HMM"* — that module is where the implementation goes, not something to
  route around. The inventory flags these.
- **Never touch `legend/`.** Archived, verified dead, not a reference.
- **`artifacts/`, `MILESTONE_LEDGER.md`, `STRATEGY_HISTORY.md` and this file
  are append-only.** Correct in place, never rewrite wholesale: strike the
  wrong text, leave it struck, append a dated note saying what was checked and
  how.
  *Why, specifically:* every error found in this file was diagnosable only
  because the wrong text was still there to compare against. A silent rewrite
  leaves the same file looking correct and destroys the evidence that it once
  was not. **Mark retractions unambiguously** — strike them, or wrap them in a
  dated parenthetical. A retraction that merely quotes the wrong claim reads as
  the claim itself, both to a human and to the checking test; that misreading
  has already happened once and cost a section that was struck as stale when it
  was accurate.
- **Determinism:** never read the wall clock inside a decision path — thread it
  as a parameter. Never introduce unseeded randomness.
- **No strategy work that outruns its own evidence.**
- **Governance decisions aren't yours.** Where the plan flags something as an
  operator or governance call, implement the stated default, mark it
  provisional in the report, and surface it — don't resolve it and move on.
  **A blank ruling bracket means HALT.** A stated default does not override a
  blank bracket.
- **Never log credentials.**
- **The vault is reference. This repo is code and evidence.** Never write the
  ledger, strategy history or artifacts into the vault — duplicating a source
  of truth is the exact defect (R-002) this programme exists to fix.
- **Never edit `meridian-reference/` in place, and never import from it.**
  Porting adapts code into `adaptive_apex/`; importing it directly would create
  a second implementation of things Apex is meant to own.
- **Sharia eligibility status — read the ledger first** (ARCH-06 amendment §8,
  ratified 2026-07-30). Before consulting or asserting anything about Sharia
  status: (a) read the `MILESTONE_LEDGER.md` governance addendum for the
  screened/compliant claim split; (b) treat vault notes as narrative and
  sourcing detail, **not** as the record of whether a decision is ratified —
  the dated, git-tracked ledger entry is that record; (c) never treat an
  unsigned draft as governing, in the vault or in chat, however complete it
  reads. AMOS is **Sharia-screened**, not Sharia-compliant, and asserting
  "compliant" to anyone outside engineering is what G1-CERT gates
  (`adaptive_apex/compliance/g1_cert.py`).
- **Before treating a document claim as fact about the code, check the code.**
  Several pack documents describe a *target* state, not the current one. This
  has already bitten once.
- **R1 — PROVENANCE AT THE MOMENT OF PROPOSING.** State the basis for any
  field, parameter, threshold or figure in the same breath as the figure
  itself: **primary source cited**, OR **"derived from data"** with the data
  named, OR **"chosen a priori"** with the reasoning. **Never blank.** A
  number whose basis arrives later is a number nobody can check at the moment
  it is used to decide something.
  *(Ruled by Hussain, 2026-08-05. Carry verbatim into every handover
  document. `Strategy-Intake-Feasibility-Checklist.md` carries a provenance
  field for the same reason.)*
- **R2 — CLOSE WHEN THE EVIDENCE IS COMPLETE.** Propose the close in the
  same response the evidence completes — not in a later summary. Every
  closed item carries a **dated disposition**. **Check the record for an
  existing disposition before raising a ruling; if one exists, do not
  re-ask.**
  *(Ruled by Hussain, 2026-08-05. Carry verbatim into every handover
  document.)*
- **R3 — BUILD THE GAP, NOT THE CHECK.** Applies whenever the system is found
  to lack a mechanism it should have, **however the gap was found** — a
  scenario failure, a reading of the code, a measurement, a review. The route
  is the same; the trigger is not part of it.
  **Name the gap before starting**: what is missing, and what the system does
  today in its absence. A build that cannot name the gap it closes is a
  change, not a fix.
  **Build what the gap needs, not the narrowest thing that turns a check
  green.** Where a scenario found the gap, its expected behaviour is evidence
  of what the mechanism is *for*; it is not the specification of the
  mechanism. The test: **state what the mechanism does that the check does not
  require.** If there is nothing, the build is scoped to the check and the gap
  is still open.
  **Re-scoring does not gate the build** — once the mechanism is built and its
  own tests pass, work continues. **Re-scoring gates the STAGE**: every
  scenario bearing on a mechanism built during a stage is re-scored before
  that stage is declared finished, and the result recorded whichever way it
  goes. A mechanism built and never re-scored is an assertion that the gap is
  closed, not evidence of it.
  **Where a build does not move the verdict, that is the finding** — the gap
  was misidentified or is larger than the build. Record it rather than
  building again on the same reading.
  **Nothing about the check may be changed to accommodate the build.** Not the
  scenario, not the threshold, not the criterion. Where the check appears
  wrong, that is §46.3's repair route or §51's amendment route, each with its
  own evidence and its own ruling, and **never taken in the same act as a
  build.**
  *(Ruled by Hussain, 2026-08-11. Carry verbatim into every handover
  document. Companion to §46.3, which governs scenarios, and §51, which
  governs the architecture.)*
- **R4 — ROUTE BEFORE DECLARING BROKEN.** This file already governs a BUILD
  claim, an ABSENCE claim, a DOCUMENT claim and a RULING claim. **None
  governed a DEFECT claim — "this is wrong"** — which is why diligence did
  not help: no rule was being broken, because none existed.

  **THE ROUTING — read in order, stop at the step that answers:**

        1  our own cached data, before any literature
        2  the failing thing's OWN docstring
        3  the provenance AND ITS SCOPE
        4  who CONSUMES the value
        5  the store that records what actually happened
        6  the ledger
        7  only then external research

  **THE THREE CLAUSES** — each found by running the routing against real
  defects, not by reasoning about it, because **a routing rule that always
  finds an explanation becomes a rule that explains away real bugs:**

        (a) a contradiction between two owners IS the finding, not a
            question about which owner is right
        (b) silence is not an explanation — the steps returning nothing is
            a defect claim SURVIVING, not one answered
        (c) **THE LOAD-BEARING ONE: a declared gap explains the ABSENCE of
            a measurement, NEVER THE VALUE of one.** "interim, UNMEASURED"
            says no measurement exists and places no bound on the error

  **Clause (c) is the one that was PAID FOR.** The fx-cross figures were
  declared *"interim, UNMEASURED"*, which read as known-not-broken at step
  3 — and they were roughly five times too wide, carrying four live paper
  strategies. Without (c) the routing would have LOST them.

  **THE FORM: A DEFECT CLAIM IS MALFORMED WITHOUT ITS FILE AND ITS QUOTE**,
  in the same breath as the claim. R1's form requirement, extended from
  figures to defect claims: a claim whose basis arrives later is one nobody
  can check at the moment it is used to STOP work.

  **THE HONEST LIMIT, CARRIED WITH THE RULE:** the routing was validated on
  the alarms that produced it, which cannot prove it. Its real test is the
  next false alarm, and the measure is whether that addendum can name which
  step was skipped. Recorded so a future session holds it to that rather
  than to the confidence of the session that wrote it.

  *(Routing and clauses ratified by Hussain, 2026-09-25; the form
  requirement blessed the same day — `MILESTONE_LEDGER.md` addendum 408
  carries the authorised text, and addendum 414 is the transcription.
  Carry verbatim into every handover document. The tools the first six
  steps route to are `scripts/check_claim.py`,
  `tools/capability_inventory.py` and `tools/id_namespace.py`.)*

---

## Earned state

State normally leaves this file. **One section stays**, and the bar it had to
clear is written down here so that "earned" does not become an escape hatch
that re-admits everything the restructure removed.

A section may carry state only if **all five** hold. Four is a fail.

1. **Every clause is verifiable against code or a dated record**, and has been
   verified — not by the author's recollection, by running or reading the thing.
2. **Every claim names its source** — the file that owns it, or the ledger or
   history entry that recorded it.
3. **Its limitations are stated in the section itself**, each pinned by a named
   test, and the names are checked before they are written.
4. **It carries its own dated correction history**, so a reader can see what it
   used to say and why that changed.
5. **The state is load-bearing for a decision someone makes without reading
   further.** Cost is: a wrong figure silently changes whether a strategy looks
   viable. A test count is not — nobody decides anything on it.

Adding a second member is a change to this list, not an application of it. If
a section nearly qualifies, it does not qualify.

## Cost — R-002 is CLOSED; here is what governs now

*(This section previously described R-002 as a live defect: two disconnected
cost sources, `liquidity_role="maker_like"` resolving Kraken to 25bps/side.
That is fixed. Rewritten 2026-08-05 to describe the current state.)*

`execution/cost_registry.py` is the single source. `CostModel` computes nothing
— it resolves the buy and sell legs against the registry and adds them.
`liquidity_role` is a property of the resolved schedule and can no longer be
supplied by a caller, which is the mechanism R-002 travelled by.

**Resolution is bitemporal and every lookup carries a date.** It returns the fee
that applied *then*, not the newest one. Three rules are enforced in code: no
default, no nearest match, no silent zero — an unregistered (instrument, venue,
account_class) raises `CostScheduleAbsent`, deliberately.

Registered schedules (`build_default_registry()`):

| Instrument / venue | Version | Effective | Cost |
|---|---|---|---|
| BTC-USD / kraken | 1 | 2026-05-31 → 2026-07-31 | 40 bps/side taker |
| BTC-USD / kraken | 2 | 2026-07-31 → open | **80 bps/side taker** |
| ISUS / ibkr | 1 | 2026-07-31 → open | ~25 bps/side, **interim, UNMEASURED** |

Kraken carries two schedules because its taker fee genuinely doubled — verified
against the venue's own fill records. Both are true of their own period, so
neither was overwritten (STRATEGY_HISTORY.md §29/§30).

**Two known limitations, both deliberate and both pinned by named tests.**
*(The tests were named 2026-08-05. This paragraph previously said "pinned by
named tests" and named none — a claim that reads as verified without being
checkable, which is the failure mode this file keeps producing.)*

- `config/system.yaml`'s `round_trip_cost_bps` (now **160.0**) is a single
  *undated* scalar and structurally cannot express a schedule that changed. It
  matches the current schedule only. That is the scalar being date-blind, not
  R-002 returning.
  Pinned by `tests/test_cost_registry_pipeline_integration.py`
  `test_the_undated_config_scalar_cannot_match_a_superseded_schedule`, which
  asserts a June-dated decision resolves to the 80bps that applied then while
  the scalar reads 160, and says in its own docstring that it should start
  failing and be retired deliberately if the scalar is ever made date-aware.
- ISUS's schedule is interim and unmeasured. One real fill exists (2026-08-05)
  but at £77 notional, where a flat £3/side commission dominates — see §32.
  Commission is really a **flat fee**, not a rate; the schedule models it as
  fixed bps, which is only correct at one notional.
  Pinned by `tests/test_cost_registry_conformance.py`
  `test_isus_ibkr_interim_resolves_to_25bps_per_side_with_stated_gaps`, which
  locks the 5bps commission + 20bps spread componentization and states it is
  not a claim the figure is accurate, and
  `test_t7_unmeasured_components_are_declared_as_stated_gaps`, which asserts
  the unmeasured components are reported as exclusions rather than read as a
  measurement of zero.

---

## How work proceeds

**One milestone at a time. Stop and report after each.** The full protocol and
the verification report template are in vault `05-build/milestone-plan.md`
under "How this plan is executed". Summary:

1. Re-read the milestone's spec from the plan — don't work from memory.
2. Run `python -m pytest tests/ -q` and record collected and passed.
3. Work the build steps in order, running the **full suite after each file
   changed** — not batched.
4. Write the tests named in that milestone's Definition of Done.
5. Final full-suite run; the only delta should be the tests you added.
6. Fill the verification report and append it to `MILESTONE_LEDGER.md`.
7. **Stop.** Wait for confirmation before the next milestone.

Resuming a session: run the suite, report collected and passed, then read
`MILESTONE_LEDGER.md` bottom-up for the last `READY FOR NEXT MILESTONE` entry.
If the last entry is `BLOCKED`, resolve it with me before writing code.

---

## Model selection

Sonnet 5: M0, M1, M2, M3, M5, M7, M8, M10, M12 — mechanical, fully specified.
Opus 5: M4, M6, M9, M11, M13, M14 — architectural judgment or gate scoring.
Switch at milestone boundaries only. Mid-milestone switching invalidates the
prompt cache and re-processes the whole session.

---

## Vault cross-references — MANDATORY TOOL

Any question of the form "what references X", "what cites §N", "is §N used",
"what depends on X", or "is X an orphan" MUST be answered by running:

    python tools/sectiongraph.py "$HOME/Documents/AMOS-vault" backlinks <N>

Bash here is Git Bash, so use forward slashes.

Do not answer these questions from Grep, Read, or the Obsidian link graph.
Grep gives wrong answers on this vault: § references appear in table rows,
wrapped continuation lines, and bold clause declarations, and distinguishing a
citation from a note's own clause numbering requires the parser. A grep-based
answer will under-report and will report referenced sections as orphans.

If the tool errors, say so and stop. Do not fall back to Grep silently.

Context: ~~784 §-reference edges vs ~204 [[wikilinks]].~~ The §-reference
graph is several times larger than the wikilink graph, and **the wikilink
graph is not the dependency graph.** For the current sizes, run the same tool
with `report` in place of `backlinks <N>` — the figures are deliberately not
written down here. §43 resolves to
S43-governance-gates (canonical); S43-G1-redefinition-and-G1-CERT is a
companion note.

*(The struck figure was corrected 2026-08-14 under R-TOOL-2. It was wrong
twice over: it was measured by a parser that could not see architecture
bodies — R-TOOL-1's defect, addendum 59 — and it had drifted besides. On the
day it was struck the tool reported 1007 edges against the stated 784. It is
replaced by a property and a pointer rather than a fresh number, on this
file's own rules: **"Counts... have been removed and replaced by pointers
naming the question each answers"**, and the Earned-state bar's criterion 5 —
state may stay only where it is load-bearing for a decision someone makes
without reading further. Nobody decides anything on 784 versus 1007; the
sentence's whole job is the RELATIONSHIP, which no longer needs a number to
carry it. Why it survived the restructure: `test_claude_md_makes_no_stale_
claims.py`'s bare-count check matches counted nouns, and "edges" was not one
of them — the identical miss as "The 176 scenarios by domain", which was also
found by reading rather than by the check. "edges" and its siblings are now in
that list.)*




---

*Dated addition, 2026-09-03 (append, not a table edit):* two pointers the
2026-09-01..03 session paid for by their absence, added under this file's
own rules (a pointer naming the question, not the answer's contents):

| Question | Where the answer lives |
|---|---|
| **Which runner is CURRENT for each loop, and is it alive?** | the three standing loops — `scripts/loop_background.py` (creation), `scripts/loop_tester.py` (testing: intake → T0 → T1 → T2), `scripts/loop_fabric.py` (prospecting) — and their own progress ledgers under `data/loop_state/`, `data/tester/`, `data/prospecting/`. A file named like an old runner is not evidence about the current one; the NEWEST mtimes in those directories are. |
| **Before claiming anything is MISSING or NOT RUNNING** | the same inventory rule that governs building: `tools/capability_inventory.py` with `--check`, then Glob across `adaptive_apex/`, `scripts/`, and the data dirs by newest mtime. This session asserted two absences that were presences (paper trading "not running"; the broker transport "not built" — ledger addendum 184, 190); an absence claim without the search on record is not ready to be said. |

*Dated addition, 2026-09-09 (append, not a table edit): pointers the
health-checker-v8 and universe-expansion session created — questions and
their owners, per this file's rules; state lives in the ledger addenda
219–233, deliberately not here:*

| Question | Where the answer lives |
|---|---|
| **What governs the health checker, and how is it built?** | `amos_health_checker_v8.yaml` (v7 superseded, marked, kept on disk); the build MD is DERIVED — regenerate via `tools/gen_health_build_md.py`, never hand-edit |
| **Is the estate healthy right now, one touch?** | run `scripts/run_full_assurance.py` (flag --acceptance also runs the planted acceptance cases); words-on-top report under `data/health/`; no overall number exists anywhere, by ruling |
| **Which ruled opportunities did the pipeline miss, and at which stage?** | `data/health/opportunity_list.json` (fix class I — Hussain's list, never self-scraped) replayed by `adaptive_apex/health/stage_probers.py`; REPLAY receipts in the ATTESTED ledger |
| **May the checker fix things itself?** | H38a/H38b in the v8 spec: orchestrate-only; the shadow ledger earns future D/R-only authority; C and I diagnostic-only in perpetuity |
| **How do instruments enter the universe now?** | delegated admissions (ledger addendum 229 — screens still decide, fail-closed) + `adaptive_apex/prospecting/catalogue_discovery.py` (machine file merges UNDER `config/instrument_universe.yaml`; the hand file is senior everywhere) |
| **How big is the targeting table, and why?** | `data/prospecting/table_k.json` — dynamic, re-ruled weekly from measured creation consumption, basis persisted with the value (tablesim revs 1–2) |
| **Is a cached series about the RIGHT asset, and current?** | the sentinel's staleness + identity checks (`adaptive_apex/prospecting/sentinel.py`; venue reference snapshot via `scripts/fetch_kraken_reference.py`) — a failed series parks, it is never silently ranked |

*Dated correction, 2026-09-09 (append, not a table edit):* the pointer above
reading "`amos_health_checker_v8.yaml` (v7 superseded, marked, kept on
disk)" is superseded the same day it was written: the governing file is now
**`amos_health_checker_v9.yaml`** (v8 marked superseded on disk, v9 fold-in
landing act — carried amendment H35a, rulings H46–H65, build steps 23–30;
ledger addendum of this date). The build MD remains DERIVED via
`tools/gen_health_build_md.py`, which now reads the v9 master. Everything
else in that table stands.

*Dated clarification, 2026-09-10 (append; addendum 244, contradiction C4):*
the Standing-rules bullet "Sharia eligibility status — read the ledger
first (ARCH-06 amendment §8, ratified 2026-07-30)" means **§8 of the
screened/compliant AMENDMENT DOCUMENT**
(`03-decisions/ARCH06-Amendment-Sharia-Screened-Compliant-Split.md`),
never ARCH-06's own §8 — which is "Rejected and Deferred Components" and
governs nothing about Sharia. Compliance is governed by §6, §11, §12,
§29, §43-G1 + G1-CERT and §46.8. The ambiguity produced a real
misattribution once (addendum 243, C4).

*Dated addition, 2026-09-10 (append; addendum 250):* the two
reconstructed standards at repo root cite their own sections as
**ACS-§NN** (Architectural Control Standard) and **SAS-§NN** (Sovereign
Assurance Standard) — never bare `§NN`, which in this estate always
means ARCH-06 (the §43 note above stays true). Legacy `v2.1 sNN` tokens
in code and the v9 master resolve via the ACS concordance, pinned by
`tests/test_standards_reconstruction.py`.

*Dated correction, 2026-09-11 (append):* the 2026-09-10 note above is
superseded in turn — the governing health-checker file is now
**`amos_health_checker_v10.yaml`** (v9 marked superseded on disk; v10
fold-in + b-revision, ledger addenda 252/254; steps 31–35 built). The
goal contract is RATIFIED at v5 (addendum 262; current milestone:
Stage-1 exit per §41). Resume protocol unchanged: suite first, then the
ledger bottom-up.

*Dated addition, 2026-09-11 (append, not a table edit — the Cost
section's schedule table lists three rows and is now three short):*
`build_default_registry()` additionally carries three fx-cross interim
schedules — CHFSGD.FOREX / CHFZAR.FOREX / MXNZAR.FOREX at ibkr, v1,
effective 2026-09-11 → open, ~0.2bps + USD2 min commission (IBKR
published tier) + per-cross Corwin-Schultz spread (11.51 / 20.37 /
29.25 bps, derived from each cross's own daily OHLC), interim,
UNMEASURED, PROVISIONAL pending Hussain's confirm. Stated gaps and
pins: `tests/test_cost_registry_fx_conformance.py`; ledger addendum
266 is the record.

*Dated note, 2026-09-11, same day:* the fx-cross schedules above are
RATIFIED (Hussain, "confirm" — ledger addendum 267). Still interim/
unmeasured by evidence grade; no longer provisional in authority.

*Dated addition, 2026-09-17 (append, not a table edit; ledger addendum
287, R-HC-VIS):* three pointers the health-visibility session paid for
by their absence — the checker was measuring and hiding it.

| Question | Where the answer lives |
|---|---|
| **Is the creation funnel starving, and at which gate?** | ONE measurement: `adaptive_apex/health/creation_funnel.py`; surfaced by the watcher alarm `WATCH.funnel_creation`, the nightly probe Q26.P1, and `L.loops.recs` on the strat page. Lifetime pass/fail counts cannot show it; the 7-day window can |
| **What did the health checker grade tonight, from what?** | `data/health/full_assurance_report.txt`, the `GRADED FROM:` line — "not graded" there means NOTHING RAN for that checker, never that nothing was wrong |
| **Why did a RED/AMBER receipt become (or not become) a work order?** | `adaptive_apex/health/receipt_findings.py` — RED files at once, AMBER on persistence, ids keyed on the defect; the report's `MECHANICAL FINDINGS:` line prints what was withheld and why |

*Dated addition, 2026-09-18 (append, not a table edit; build order line 8,
item 5; ledger addendum ~~315~~ 316 — corrected 2026-09-18, a numbering collision with the concurrent charter session, struck on the ledger entry itself):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What did the creation loop EXPECT of a cell before it ran, and was it right?** | `data/loop_state/bg_predictions.jsonl` — `fitted` once per sweep pass, `registered` before each cell, `resolved` after, `campaign` at sweep end; read back by `adaptive_apex/research/cell_prediction.py` `record_report` and printed nightly as `CELL PREDICTIONS (item 5):`. Skill is against the pool baseline every sweep row carries; an OPEN registration is a cell that raised mid-run, never a silence. The MC gate is `scripts/mc_cell_prediction.py` |

*Dated addition, 2026-09-18 (append, not a table edit; build order line 10,
item 14 S3-S5 + 1b; ledger addendum 317):* one pointer.

| Question | Where the answer lives |
|---|---|
| **Is each loop FILLING its ledgers, learning from its OWN ledger, and learning from the OTHER loops' — tonight?** | `adaptive_apex/health/loop_stages.py` (stores DERIVED from each loop's import closure, never listed; eligibility from `data/health/loop_stage_snapshots.jsonl`); nine DOUBLE_LOOP receipts a night, `H32.<loop>.stage3_filling`, `H32.<loop>.stage4_self`, `H32.<loop>.stage5_cross`; the report line `LOOP LEARNING STAGES (item 14 S3-S5):` and `data/health/loop_stages.json`. A SKIPPED question or a SILENT lens now files a work order on persistence (`adaptive_apex/health/receipt_findings.py`, part 1b) — "not graded" is a condition, not a silence |

*Dated correction, 2026-09-19 (append):* two backticked spans in the
2026-09-18 line-10 pointer above were re-spelled in place, not struck —
`tests/test_claude_md_makes_no_stale_claims.py` reads every backticked
span with a slash or a code suffix as a path and, by its own docstring,
refuses to exempt struck text, so a strike could not have cleared it.
The three receipt ids written as one slash-joined span became three
separate spans, and the bare receipt_findings filename became its full
path under `adaptive_apex/health/`. Neither claim changed. The
failure was on record from that pointer's commit (01da312) and was found
by this session's pre-edit suite run.

*Dated addition, 2026-09-19 (append, not a table edit; build order line 13,
item 11; ledger addendum 322):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How much capital does the EVIDENCE support for a strategy, and where is the 2x-Kelly bound?** | `adaptive_apex/testing/evidence_sizing.py` — the shrink t²/(1+t²) over the INFORMATIVE forward observations (a twin's flat steps are not evidence; the ruled 30 floor counts trades), stacked under the ruled quarter; every T2 status row's `budget.evidence` block in `data/tester/t2_status.json` and the nightly line `SIZE BY EVIDENCE (item 11):`. A below-floor row says what the shrink WOULD read; a sized row says the true edge at which the bet would be 2x Kelly. PROVISIONAL until the ruling on the growth trade the gate `scripts/mc_size_by_evidence.py` measured — its RED is on record, deliberately |

*Dated addition, 2026-09-19 (append, not a table edit; charter build order
C1, ledger addendum 323):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How is an operational command run from the run room, and what state is it in right now?** | it is SIGNED on the context packet (the button only stages); `adaptive_apex/runtime/command_executor.py` is the ONE map from a command to what runs and what it witnesses; `scripts/loop_executor.py` under the daemon manager walks it; `data/runs/runs.jsonl` (append-only event rows) is the record and the emitted `runs` key its projection; a run reads VERIFIED only on a witnessed artefact plus a run receipt on the chain — the page renders the state and asserts none of it; the MC gate is `scripts/mc_executor.py` |

*Dated addition, 2026-09-19 (append, not a table edit; charter build order
C2, ledger addendum 334):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Can a signed command carry a value, and what bounds it?** | `adaptive_apex/runtime/command_executor.py` — a `Runner.arg_rules` entry (a fullmatch rule per named argument, declared in the map and emitted in `runs.map[cmd].args`); `resolve_args` refuses a missing, undeclared or non-matching value BEFORE anything spawns, and a value is one argv element. CMD-007 checks one spec component with the health checker's own monitors (`scripts/run_component_check.py`, receipts marked manual on the harness ledger); CMD-008 (the module self-test) runs pytest over the files that import one module (`scripts/run_module_selftest.py`; un-imported reads untested). The MC gate is `scripts/mc_command_args.py`. A stale executor is a ghost the manager clears only if its script is in the ghost pattern — it is now (B-079) |

*Dated addition, 2026-09-19 (append, not a table edit; charter build order
C3, ledger addendum 338):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Is each learner getting smarter, per question, and which answers are UNMEASURED?** | the H32 receipts on the harness ledger (`H32.<loop>.<question>`, filed by the three analyzers in `adaptive_apex/health/learning_health.py` at the weekly heavy run, or on demand by `scripts/run_learner_measurement.py` marked manual), folded per learner by `adaptive_apex/reporting/learner_projection.py` into the emitted `learnerCards` key — newest heavy day, the estate's word, an explicit unmeasured state; the binary `learners` key is derived from the same fold. The spec learners no analyzer covers are listed by name in that key, never drawn as cards. The MC gate is `scripts/mc_learner_cards.py` |

*Dated addition, 2026-09-19 (append, not a table edit; charter build order
C9, ledger addendum 339):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What did each loop DO with its failures, and did anything measurably change?** | `adaptive_apex/reporting/failure_learning.py` — one line per mechanism (the hunt allocator's depleted arms and focus, the tier budget's boundary, the judge's family-fade block, the data gate's refusals, the fabric's shadow promotions and frontier, the forward lessons' `resolved` flags, the health estate's work orders) read from that mechanism's OWN record, emitted as the `failureLearning` key with a status that reads learned only where the effect is measured; an absent store is listed, never drawn. The curated `remedy` and `effects` keys are record restatements, not readings. The MC gate is `scripts/mc_failure_learning.py` |

*Dated addition, 2026-09-20 (append, not a table edit; charter build order
C10 / addendum 21 row F1, ledger addendum 340):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What did each crew actually DO, from its own ledger, and what does the crew page draw?** | `adaptive_apex/reporting/crew_activity.py` — per crew three figures, the newest rows of its own ledger (stamp verbatim, the ledger's repeat count) and rows per day over the eight days ending at that STORE's newest day, each with its source file; the incident is the harness ledger's newest AMBER/RED WATCH receipt, the drill its newest drill receipt (no store records a timing, so none is printed), the quarantine the authority ladder's own rungs; emitted as the `crewActivity` key (CR-043 proposed) with a stated absence; the page draws it and assigns nothing. The MC gate is `scripts/mc_crew_activity.py` (a window that ends at the machine's today goes RED) |

*Dated addition, 2026-09-20 (append, not a table edit; charter build order
addendum 21 row F2 / Q1, ledger addendum 341):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What waits on HUSSAIN right now, and why was the task list ever empty?** | the `tasks` key is composed by `adaptive_apex/reporting/l_emitter.py` from two records only: the charter's unsigned CR drafts and SPEC SILENT questions, and — since 2026-09-20 — the OPEN work orders whose newest closure-chain row carries runbook fix class I (input from Hussain), read by `adaptive_apex/reporting/owner_tasks.py`. It is empty exactly when both records are empty, which is what B-026 measured on 2026-09-18 (every CR signed two days earlier). D / R classes are the operator's page acts, C / G are Claude Code's — none is his input. The MC gate is `scripts/mc_owner_tasks.py` |

*Dated addition, 2026-09-20 (append, not a table edit; charter build order
addendum 21 row F3 / Q2, ledger addendum 342):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How many of the registry's parts does the health estate actually MEASURE?** | `adaptive_apex/reporting/part_coverage.py` — three ladders per part, each from its own record: tested (a test imports it — the census's grade), named (an EXACT implementation ref of a capability-matrix row the CAPABILITY checker grades), receipted (a module-keyed receipt on the harness ledger's newest day); per crew, with the first unnamed parts by name; an absent record reads null, never 0; emitted as the `partCoverage` key (CR-044 proposed). The MC gate is `scripts/mc_part_coverage.py` (a name match is not a reference: the substring plant goes RED) |

*Dated addition, 2026-09-20 (append, not a table edit; charter build order
addendum 21 row F4, ledger addendum 343):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Is the ALLOCATOR's learner (slot-score weights) measured, and from what?** | `adaptive_apex/health/allocator_learning.py` — the scheduler's own records: the envelope's git version days (T-R18), the `ALLOC-` batch rows in `data/tester/telemetry.jsonl`, the paper book's states and matured n; disciplined is graded against batch and phase boundaries, not_frozen only once evidence is PENDING (never a vacuous tick), the rest SKIPPED and NAMED until the first batch exists; receipts `H32.allocator.<q>` on component 43, folded onto the allocator card by `adaptive_apex/reporting/learner_projection.py`. The MC gate is `scripts/mc_allocator_learning.py` (the vacuous-green plant goes RED) |

*Dated addition, 2026-09-20 (append, not a table edit; charter build order
addendum 21 row F7, ledger addendum 344):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How is a same-day learner measurement asked for from the run room?** | CMD-009 `run.learners` in `adaptive_apex/runtime/command_executor.py` (arg-less; runs `scripts/run_learner_measurement.py` for the executor's own today; witness: the summary file under `data/health/learner_measurements/`); the parts page's learners shelf STAGES it and the signature is the act; receipts land marked manual and the cards fold them at the next emit by ledger order. The projected `runs.map` refreshes when the executor daemon restarts (the scheduled ensure) — a map without the row means the daemon has not restarted onto the code yet, never that the command is absent |

*Dated addition, 2026-09-20 (append, not a table edit; charter build order
addendum 21 row F5, ledger addendum 345):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Which filed lessons are CLOSED, and by what evidence?** | `data/forward/lesson_resolutions.jsonl` — append-only, one row per resolved lesson, written by the tester loop at the end of each cycle from `adaptive_apex/testing/lesson_resolution.py`: a lesson closes only by its cause's own rule on a later record (an intake halt: the scorecard row it said was missing now exists, dated on/after the halt; a data revision: a later parity day reads OK), dated by the evidence, never by a clock; the lessons ledger itself carries no resolution field and is never written. Causes with no rule are listed as unruled, never silently open. The MC gate is `scripts/mc_lesson_resolution.py` (the any-date plant goes RED) |

*Dated addition, 2026-09-21 (append, not a table edit — the Cost section's
schedule table is now one row short):* `build_default_registry()`
additionally carries **ISUS / ibkr, version 2, effective 2026-09-22 → open,
recorded 2026-09-21**: the account moved to IBKR's TIERED plan (Hussain,
in session) — 5 bps/side (the published 0.05% UK tier, unchanged) plus the
GBP 1.00 per-order minimum modelled as a flat add (USD 1.30, rounded up),
spread 20 bps placeholder unchanged; interim, UNMEASURED until a tiered
fill. Version 1 (the fixed plan's GBP 3.00 flat) closes on the effective
date, retained. `adaptive_apex/testing/budget_estimator.py`'s flat-fee
constant follows (GBP 1, undated — stated). Pins:
`tests/test_cost_registry_conformance.py` (the v2 test and the re-pointed
guard count of seven), `tests/test_budget_estimator.py` (the floor
arithmetic, now GBP 1,815 at 5.51 bps). Ledger addendum 324 is the record.

*Dated note, 2026-09-22, next day:* the ISUS / ibkr version 2 schedule
above is RATIFIED (Hussain, "confirm" — ledger note under addendum 324).
Still interim / unmeasured by evidence grade; no longer provisional in
authority.

*Dated addition, 2026-09-22 (append, not a table edit — the Cost section's
schedule table is now four rows short):* `build_default_registry()`
additionally carries **four US-listed equity schedules on IBKR's TIERED
plan, version 1, effective 2026-09-22 → open** — AMD.US, CHRW.US,
AIQUY.US, ATEYY.US — priced PER SHARE (USD 0.0035 a share, minimum USD
0.35, maximum 1% of value, venue USD 0.0032 a share; SELL-only SEC
Section 31 0.206 bps and FINRA TAF USD 0.000195 a share capped at 9.79,
both primary-sourced and dated), spreads derived by
`adaptive_apex/execution/spread_estimate.py` (Roll on 15-minute closes;
the daily-bar estimators were refuted on planted worlds), interim and
UNMEASURED until a tiered fill. A per-share schedule REQUIRES the share
price at lookup: the T2 dial reads ABSENT with the reason without one,
never a zero. Pins: `tests/test_cost_registry_us_equity.py`. Ledger
addendum 325 is the record, including the budget-floor finding.

*Dated addition, 2026-09-22 (append, not a table edit; ledger addendum
326):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How do I measure a cost WITHOUT placing an order?** | the broker's own what-if preview, `scripts/ibkr_cost_preview.py` (commission per symbol, size and side, raw response appended to its own previews ledger under the health data directory on first run), and the quote sampler `scripts/ibkr_quote_spread.py` (median bid-ask spread per symbol, its own spreads ledger beside it); both refuse without the operator's gateway login and never touch the orders endpoint. Bar-based spread estimators (`adaptive_apex/execution/spread_estimate.py`: EDGE, Corwin-Schultz, Abdi-Ranaldo, Roll) are the fallback where no quote exists and carry a noise floor of ~20 bps on volatile names, measured |

*Dated correction, 2026-09-22, same day:* the pointer above first named the
two measurement ledgers as backticked paths before either had been
written (they land on the first authenticated run); the checker refused
them and the commit went in regardless because a piped test run returned
the pipe's exit code — re-spelled in place as prose, the claim unchanged.

*Dated addition, 2026-09-22 (append, not a table edit; ledger addendum
327):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Does the registry still say what each venue actually charges THIS account?** | the daily `venue_fees` loop (`scripts/venue_fee_measure.py`: Kraken's own fee tier via TradeVolume when the daemon's environment carries the read-only key, the public-quote spread always, and every IBKR preview and quote sample folded in) resolved against the registry as of the measurement day by `adaptive_apex/execution/venue_fee_measure.py`; the nightly line `COST DRIFT (measured vs registry):` — EQUAL, DRIFT (the registry act named), ABSENT (the registration named), SKIPPED when nothing is measured. The registry changes only by a dated commit, never by the loop |

*Dated addition, 2026-09-22 (append, not a table edit; charter build order F40
and F23, ledger addenda 346–347):* two pointers, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What does the page actually say, and is any of it invented?** | the WALKER, charter `verify/walk/mc_walk.js` — six checks over every page and lens: every number traced to a served leaf, a two-mode perturbation served through the bridge to show what never moves, every control resolved to where its handler ends, whole-population claims against a served count, containment words against their own ratios, and every heading's subject against the keys its section reads. It LISTS, never grades. The census is `verify/walk/census/census.json`; the gate is RED on a finding at a NEW SITE, where a site is page, lens, kind and the surrounding words — never the digits, so a re-emit cannot move it. Five plants must go RED; `--mc` proves the set stable across perturbations. Read `research/R-F40-walker.md` §7–§11 before trusting or changing a check: eight defects in the checks themselves were found by running it, not by reading it |
| **May a figure from a series the estate distrusts be published?** | No. `adaptive_apex/reporting/metric_gate.py` — R-A1 marks a series unreliable (`net_reliable`, `net_basis`); every one of the nine metrics DERIVED from that same replay then renders the estate's em-dash mark, and only `net` carries the reason. The numbers stay in `data/tester/strategy_metrics.json`, which is the record; what the gate governs is what may be PUBLISHED as a measurement. The MC gate is `scripts/mc_metric_gate.py` (no digit may survive outside `net`; the leak plant goes RED) |

*Dated addition, 2026-09-23 (append, not a table edit; ledger addendum
377):* one pointer, per this file's rules, for the workstream that ran
2026-09-22..23.

| Question | Where the answer lives |
|---|---|
| **What is READY to build right now, what is blocked, and on WHAT?** | vault `05-build/cost-and-paper-build-order.md` — grouped by READINESS rather than by item number, because the numbers are historical and the readiness decides what to do next. Each row names the addendum it traces to. It is a VIEW: when it and `MILESTONE_LEDGER.md` disagree, the ledger is right and the view is stale. Four items wait on ONE interactive broker-gateway login, deferred to the end of the order by Hussain on 2026-09-23; one waits on a re-scoring STAGE after a reverted build moved a scenario into placing an order; and **the binding constraint is not cost at all** — the paper book produced six trades in twenty-two days |

*Dated addition, 2026-09-25 (append, not a table edit; ledger addendum 416,
register rows A08 and A09):* one pointer, and it **resolves a collision in
this file's own routing** rather than adding to it.

Two rows above both answer *"what is blocked"* — the map's own
*"What is blocking, and what is not mine to decide"*, and the
2026-09-23 addition's *"What is READY to build right now, what is blocked,
and on WHAT?"* — and they name different files. That was never a routing
bug to be split into two questions; it is the symptom of there having been
more than one register. **There is one register, and the row below is the
single pointer to it.** The build order remains exactly what it calls
itself in its own first lines — a VIEW, where the ledger is the record —
and is read for its reasoning, never as a second list of what is open.

| Question | Where the answer lives |
|---|---|
| **What is outstanding, what is MINE, what can I start RIGHT NOW, which track is it, and what does done mean?** | ONE register — vault `05-build/open-items.md`'s `Seq` table — and one command over it: `tools/register.py`, whose filters are the columns (`--owner`, `--startable`, `--workstream`, `--milestone`, `--tier`). A row is startable when its own `Blocked on` cell says nothing holds it, which is the row's declaration and not a proof: **Seq is an optimal order, not a gate chain**, so a row that cannot start is a re-ordering — record the undeclared dependency in the row and take the next startable one. Only a ruling blocks. Companions: `tools/id_namespace.py` resolves what an id MEANS, `tools/done_index.py` says what is BUILT and verifies it against git, and `tools/verify_citations.py` checks an addendum's citations before it is committed |

*Dated addition, 2026-09-26 (append, not a table edit — the Cost section's
schedule table is now five rows short, counting the four US equities added
2026-09-22 and this one):* `build_default_registry()` additionally carries
**XRP-USD / kraken, version 1, effective 2026-09-26 → open** at 80 bps/side
taker. **PROVENANCE: Kraken's PUBLISHED TIER, which the venue keys on
account volume and class rather than on the pair** — the same primary
source as BTC-USD v2's 80bps, and the only part that carries over. Unlike
BTC-USD v2 it is **NOT verified against a fill on this pair**, because
there are none; interim, UNMEASURED for the pair, PROVISIONAL pending
confirmation on the footing the fx crosses were registered on.

Registered because XRP-USD is the **second ratified member of
`traded_universe`** (expanded 2026-08-20) and resolved to
`CostScheduleAbsent` — correct by the no-silent-zero rule, and it meant an
instrument the estate has decided to trade could not produce a net-of-cost
number at all. The alternative, removing a ratified member, is a
governance act and not engineering's. Pins:
`tests/test_cost_registry_xrp.py`; the guard count in
`tests/test_cost_registry_conformance.py` moves eleven to twelve. Ledger
addendum 425 is the record.

*Dated note, 2026-09-26 (append, not a table edit — it completes the
2026-09-25 addition above rather than adding a pointer):* the cost-and-paper
build order's live items are now **rows in the one register**. Its four
readiness tables — READY NOW, blocked-on-a-ruling, blocked-on-the-login,
blocked-on-a-re-scoring-stage — and its fx step table were folded on this
date, so the 2026-09-23 pointer above, reading *"What is READY to build right
now, what is blocked, and on WHAT?"*, is answered by
`tools/register.py` over vault `05-build/open-items.md` and **not** by that
file. The build order remains what its own first lines call it, a VIEW, and is
read for its REASONING: what a figure was measured against, why a step is
ordered where it is, what a gate refused.

**Its ids are qualified `CPB-` as of the same date, and the local part is
unchanged** — `CPB-33` is item 33. Before this, `tools/id_namespace.py
--check 28` returned only the LEGACY row 28 and `--check 10` only the RETIRED
row 10, so a session resolving "item 28" got a confident answer from a
different register; that is the defect which made `REG-35c` read as having no
blocker at all. **Which register row now owns a given build item is declared
in `adaptive_apex/governance/id_registry.py`'s `CPB_DISPOSITION` and printed
by `--check`** — never restated in either markdown file, and held by
`tests/test_one_register.py` in both directions: an unfolded item and a
disposition naming a row that no longer exists both fail. Ledger addendum 430
is the record.

*Dated addition, 2026-10-02 (append, not a table edit; ledger addendum 499):*
one pointer, per this file's rules, and it is a COMPANION to the one-register
row above rather than a second answer to it.

| Question | Where the answer lives |
|---|---|
| **In what ORDER, so each task compounds on the last?** | `tools/register_order.py` over the same `Seq` table — the live rows ordered by what they FREE first, then tier, then staying in one workstream so consecutive work shares its context and tests. **`Seq` never moves**: it is the row's identity, cited 37 times in the ledger for `G09` alone and across 27 files, so re-ordering renumbers nothing. The `Order` column is **GENERATED — regenerate with `--write`, never hand-edit**, and it reads `DONE` for a settled row derived FROM `Status`, so there is no second done-ness to drift. `--freed` answers the question that earned the tool its place: **which rows read BLOCKED while every row they name has already finished** — eight of sixty when it was built, startable and not advertised as such. **The honest limit, carried in the tool's own docstring:** it reads DECLARED blockers only, and twenty live rows are held by something they never name |

*Dated addition, 2026-10-03 (append, not a table edit; the health-visibility
closure, ledger addenda 496–542; register rows I01–I36):* two pointers, per
this file's rules, for the question the whole workstream was built to answer.

| Question | Where the answer lives |
|---|---|
| **Would the health checker catch the NEXT fault of each kind the fault log names — and which kinds does it still miss?** | `scripts/run_health_benchmark.py` over `adaptive_apex/health/benchmark.py`: a fresh planted instance per fault class in a copy of the estate, the REAL nightly run against it, graded per class on a seed the checker has never seen; the history is under the health-benchmark folder in `artifacts/`, and the per-question verdict is the DETECTOR GATE table (`adaptive_apex/health/detector_changes.py` — every `HC.` question the nightly asks is claimed by a change with its evidence, or runs in SHADOW and cannot alarm). A class the benchmark reads MISSED is a class the checker would miss again; the register says which rows own them |
| **Is anything FROZEN right now, and why?** | the freeze board the nightly writes under the health data directory from the authority gate's EFFECTIVE REDs (`adaptive_apex/health/authority_gate.py` — a RED acts as RED only from a suite that has earned it under H12), scoped per the v10 master's `freeze_policy`; `adaptive_apex/health/freeze_board.py` is the one reader the three loops call at their gates, fail-open. An EMPTY board is the ruled state while no suite holds RED_TRIGGER — it freezes nothing, and the loops' own refusals ledger beside it says what a freeze actually stopped |

*Dated addition, 2026-10-03 (append, not a table edit; CL-89, addendum of
this date):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Who is TOLD when something is wrong, and what was actually sent?** | the alerts layer `adaptive_apex/alerts/` decides DELIVERY only — tier, channel, repeat, ack, mute — and re-derives nothing the health estate settled: `adaptive_apex/alerts/rules.py` attaches a tier and the source's OWN id to conditions other modules already wrote (kill switch, live lifecycle, daemon pid files, money-path work orders, fix-class-I tasks, T2 verdicts, cost drift, stale traded series, the newest addendum's RULINGS line); `data/alerts/outbox.jsonl` is the append-only record — the row first, the send second, a failed send a row that says so; `scripts/loop_alerts.py` under the daemon manager sends through Telegram and answers READ-ONLY commands; the watcher raises WATCH.alerts_notifier on a stale heartbeat and WATCH.alerts_digest when no digest went out by 09:00. Telegram only, by ruling; quiet hours 23:00–08:00 for P1/P2, never P0. Unconfigured (no TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID in the env file), it RECORDS and sends nothing. The plants are `scripts/mc_alerts.py` |

*Dated note, 2026-10-04 (append; CL-89's ASK tier, rulings a–e ratified "yes for
all. for 3. lets use opus as default"):* the alerts pointer above now also
answers **"Can I ask the estate a question from my phone, and what can that
do?"** — free text to the bot is ONE read-only Claude Code run
(`adaptive_apex/alerts/ask.py`: dontAsk, Read/Grep/Glob, no shell, no network, Opus 5
default, USD 1 a run and 10 a day) whose reply carries 👍/👎; an ask to add or log
something yields a DRAFT in the record's own form (the drafts ledger under the alerts data directory, written on the first draft) that
the owner confirms and **a session applies — the bot writes nothing but its own
ledgers**. Confirmed, unapplied drafts are listed in the digest and by the bot's
drafts command; a session resuming should read them. The plants are
`scripts/mc_ask_plants.py`; the ratchet stands the tier down on any GREEN.

*Dated addition, 2026-10-05 (append, not a table edit; CL-89's rulings sitting,
research note §11):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What has Hussain RULED from his phone that no session has written into the ledger yet?** | `tools/rulings_tickets.py` — every open ticket (RT-n) with his formulation VERBATIM; a session writes the ledger entry by the record's own route (an addendum, or a dated note under the item's own addendum), quotes the ticket, and runs the tool with the addendum number so it comes back to him on the ticket. The queue the bot walks him through is `adaptive_apex/alerts/rulings.py` — the register rows he owns, the fault-log rows needing a ruling, the ledger's open RULINGS lines, the fix-class-I orders — ordered by what each decision frees. **A resuming session reads the open tickets before anything else: they are rulings already given.** |

*Dated addition, 2026-10-05 (append, not a table edit; the fault-log fold's
first session):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How does a fault become a register row?** | the VIEW at vault `05-build/fault-build-order.md` — seven stations (re-verify, cluster by mechanism, rank, rulings first, research, break test, fold), the measured shape of the log, and the cluster worksheet naming each cluster's addendum; the fault stays in the CL table as the log entry, the work is the Seq row, and `tools/id_namespace.py` with `--check CL-nn` resolves which row owns a fault id (the `CL_DISPOSITION` map in `adaptive_apex/governance/id_registry.py`). The VIEW is never the record: the addendum each worksheet row names is |

*Dated addition, 2026-10-05 (append, not a table edit; ratified by Hussain,
ledger addenda 583–587):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **I am taking a register row — how is it built, and who closes it?** | `FIX_DRILL.md` at the repo root — the one copy of the drill, every step leaving an artefact; `scripts/fix_loop.py` is the builder's only writer and REFUSES a proof without the diagnosis (with an alternative), the fix contract, a conforming research note and, where required, an agreeing blind read by another session; the nightly checker (`adaptive_apex/health/fix_loop.py`, `adaptive_apex/health/fix_judgement.py`) opens rows, closes them after three GREEN run days, scores the contract, and audits the record. ~~The builder never closes a row~~ *(struck 2026-10-09, ruling 2 under addendum 665 — see the dated note at the end of this file)* |

*Dated addition, 2026-10-05 (append, not a table edit; ledger addendum
593):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Which self-resolved rulings wait on Hussain's confirm, how long, and can his sitting even SEE them?** | `adaptive_apex/health/governance_interval.py` — read from each provisional's OWN record (the closure build order's R-ids, the ledger's self-resolving RULINGS paragraphs), settled only by his ticket in the sitting's ledger or a past-tense confirm that governs the id; the nightly receipt `HC.governance.interval` (shadow until a sitting answers one). The sitting itself is `adaptive_apex/alerts/rulings.py`, and what it cannot see is fault-log CL-105 — the routing is his to rule, not this tool's to fix |

*Dated addition, 2026-10-05 (append, not a table edit; ledger addendum
594):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Does the ruling a constant cites actually STATE the value the code uses, and does each titled ruling id name the ruling it means?** | `adaptive_apex/health/cited_values.py` — a module constant whose own comment claims its value from a register ruling, a master H-rule or an ARCH-06 section, read against that owner's text (AGREE / UNBACKED / SILENT / UNRESOLVED), and a titled citation checked against the ruling its id resolves to; the nightly receipt `HC.arch.cited_values` (shadow). It names the disagreement and never says which owner is right; the existence of an id is the ARCHITECTURE checker's orphan check, not this |

*Dated addition, 2026-10-06 (append, not a table edit; ledger addendum
612):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How do I commit `MILESTONE_LEDGER.md` without dropping another session's addendum?** | `tools/stage_ledger.py`, run with `--mine` and your addendum number, then any other paths — the proof is `adaptive_apex/governance/ledger_stage.py`: no HEAD line lost (a struck correction is kept, read by the append-only monitor's own classifier), no NEW duplicate heading, no travelling addendum missing its RULINGS/FILES seam unless named; it stages the WHOLE file, re-proves the staged blob and prints every other session's addendum that travels, for the commit message. The old HEAD-plus-my-slice script now refuses (fault CL-103: eleven addenda sat on disk only, for three days) |

*Dated addition, 2026-10-07 (append, not a table edit; ledger addendum
613):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What does a forward score stand on, and did the engine even SEE the market that period?** | `adaptive_apex/testing/forward_exposure.py` — the paper store reduced to ONE point per BAR per leg (a T1 cycle snapshot is not an observation: ~46 a data day), the score annualised on the series' own calendar with n, se and lag-1 autocorrelation beside it, and every period classified ACTIVE / QUIET / WAITING / STALE / BLOCKED / STUCK, where only ACTIVE and QUIET are exposure; the period row's `exposure` and `running_score_basis` keys carry it. A strategy with "no trades" under a STALE, BLOCKED or STUCK period has not been QUIET, and no forward reader may learn that it was. The MC gate is `scripts/mc_forward_exposure.py` |

*Dated addition, 2026-10-07 (append, not a table edit; ledger addendum
615):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What does the live bot do when the venue refuses, loses an answer, disagrees with our book, or goes dark?** | `adaptive_apex/execution/venue_errors.py` classes the venue's refusal by OPERATION (a lost SUBMIT is ambiguous, a lost read is not); `adaptive_apex/runtime/submit_resolution.py` turns an unknown order into ADOPT or ABSENT by looking it up BY CLIENT ID, never by re-sending — Kraken dedupes `cl_ord_id` over OPEN orders only; `adaptive_apex/runtime/account_sync.py` holds the gate until the PICTURE agrees and repairs the picture toward the venue after two disagreements, never by order; `adaptive_apex/runtime/venue_guard.py` reads the venue's mode, our clock against the venue's, and arms the dead-man's switch only while an entry rests; every order event is on `adaptive_apex/runtime/order_event_log.py`'s journal, the intent written BEFORE the send. The MC gate is `scripts/mc_f23_testing_engine.py` |

*Dated addition, 2026-10-07 (append, not a table edit; ledger addendum
616, the F11 fold):* one pointer, and a warning against an older row.

| Question | Where the answer lives |
|---|---|
| **Does a regime forecast beat its baseline — and WHICH baseline?** | `adaptive_apex/runtime/regime_forecast.py`: `HorizonClimatology` is the bar a DISTRIBUTION must beat (persistence is the bar for accuracy only), and `score_probabilistic` refuses a skill without it. The ruled `RegimeForecaster` loses to it; `AlignedForecaster` beats it and is a candidate pending R-EST-9, Hussain's. The measurement is `scripts/mc_f11_regime_modules.py`; the decay monitor's forward record is `scripts/cross_asset_loop.py` with `--score` |

The map's row *"What regime is it, right now?"* names two loops that ~~have not
written since 2026-08-26 and 2026-09-01 (fault CL-123). Until one runs, the
answer it points to is a month old.~~

*Struck 2026-10-07, same day, by the CL-123 fold (ledger addendum 626): both
loops are now registered in `scripts/daemon_manager.py` and RUNNING under it,
and the regime loop has written on current code. The dates and the fault id
were accurate; what is no longer true is "until one runs". Read the row's
answer as live for the per-asset loop. **The joint view is a different
matter and is NOT fixed:** `scripts/cross_asset_loop.py` runs and can emit no
live call at all, because `artifacts/cross_asset_panel.csv` has no producer
anywhere in the tree and the panel builder writes a differently-defined JSON
file — logged as its own fault through the fault-intake door. The loop now
records a `panel-stalled` row saying so at every start, so the silence is on
its record rather than inferred.*

*Dated addition, 2026-10-07 (append, not a table edit; ledger addendum
614):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Why did a strategy fail the MinTRL door, could more data have passed it, and may a bar or a P&L tail ever be excluded?** | `adaptive_apex/research/sufficiency_attribution.py` reads each judged row's door record as NEVER (holdout Sharpe at or below zero), SHORT or SUFFICIENT, states a SHORT cell's requirement as a CALENDAR multiple of its holdout, and names which route reaches it — more calendar or low-correlation breadth, never more bars of the same span (MinTRL's authors work it in years); `minimum_detectable_sharpe` in `adaptive_apex/research/deflated_sharpe.py` is MinTRL's exact inverse. Exclusion is `config/outlier_policy.yaml` (dated, provisional, in shadow) via `adaptive_apex/research/outlier_policy.py`: only an invalid print, by one neighbour rule; evaluated P&L is never winsorized or trimmed; a feature's winsorization level is declared there before the family is built. The MC gate is `scripts/mc_f18_statistical_policy.py` |

*Dated addition, 2026-10-07 (append, not a table edit; ledger addendum
626, fault CL-123 folded as L24):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Is a standing loop actually RUNNING, and what notices when it stops?** | `scripts/daemon_manager.py`'s `LOOPS` — **the one table, and registration in it IS the alarm**: `scripts/loop_alerts.py` `daemon_liveness` iterates it and nothing else, so `adaptive_apex/alerts/rules.py` `daemons_down` raises a P0 `DAEMON NOT RUNNING` for any member whose pid is gone, and `HC.daemon_code` asks whether each is on current code. A loop ABSENT from that table is watched by nothing whatever — which is how both regime loops ran under no lifecycle and alarmed nothing for over a month. A loop's script must also be in the `_unmanaged` ghost pattern or a stale copy runs invisibly beside the managed one. **A store under `artifacts/` is outside the liveness census entirely** (`adaptive_apex/health/store_liveness.py` walks `data/` only), so a loop whose only output lands there cannot be watched by store freshness — its process liveness is the whole of its liveness. The gate is `scripts/mc_cl123_regime_loops.py`; read `research/R-CL123-regime-loop-lifecycle.md` §6 before trusting any of it, because three of this fix's own defects were found by RUNNING the loops and none by reading them |

*Dated addition, 2026-10-07 (append, not a table edit; ledger addendum
628):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What does the live bot do with a SHORT fill, and what stops two live runners on one account?** | a short entry goes to ONE transition, `adaptive_apex/runtime/live_lifecycle.py` `on_entry_short`: held at what FILLED on two identical reads, DUST (a person's) below the venue's minimum, never completed (`partial_position.assess_fill` says what is short); a later read of the applied entry only ever raises it (`on_entry_reread`). The adoption is `R-F28-1`, PROVISIONAL — `PARTIAL_ENTRY_POLICY` reverts it in one word. One runner per venue account is `adaptive_apex/runtime/account_lock.py`, taken first by both order-sending runners. The MC gate is `scripts/mc_f28_live_path.py` |


*Dated addition, 2026-10-07 (append, not a table edit; ledger addendum
630):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **I found a fault — how do I log it?** | ONLY through the door, `tools/log_fault.py` (run it with `--draft` first, then `--write`) over `adaptive_apex/governance/fault_intake.py`: it refuses a row any reader of the log would misread, PROPOSES clusters and never picks one, issues the id INSIDE a lock as max(issued + withdrawn) + 1 and writes the vault row, the `FAULT_CLASS` entry and the cluster in one act. Never pick a fault id by hand or agree a block of them — CL-124..127 are WITHDRAWN (`WITHDRAWN_FAULT_IDS`) because a block did exactly that. The MC gate is `scripts/mc_fault_intake.py` |

*Dated correction, 2026-10-07, same day (CL-131 ruled by Hussain in session,
"adopt it" — ledger addendum 633):* the pointer above says a store under
`artifacts/` is outside the liveness census and that a loop whose only output
lands there has its process liveness as the whole of its liveness. **Both
clauses remain true of `artifacts/` as a general rule, and the census was
deliberately NOT widened** — widening it would watch nearly 3,000 one-off
files and cry wolf nightly, which is the alternative he was given and
declined. What is no longer true is that it describes these two loops: their
live call stores now sit under `data/loop_state/`, which the census already
walks, so both are watched by store freshness as well as by the P0 daemon
alarm. The old `artifacts/` copies are frozen in place by the same ruling —
neither deleted nor rewritten — and their content was moved across
byte-identical, so the forward record is continuous. `research/R-CL123-regime-loop-lifecycle.md`
§7 carries the measurements. What re-opens it: another live store found under
`artifacts/`.

*Dated correction, 2026-10-08 (append; F33 / CL-130, ledger addendum 638):*
the struck note above says the joint view *"is NOT fixed"* because the
cross-asset loop's input had no producer. **That half is now fixed and the
rest of the note stands as history.** The loop reads ONE panel, `PANEL-I1` —
the cross-asset estimator's own definition — produced each poll by
`adaptive_apex/runtime/cross_asset_panel.py` under `data/`, contract-checked
before it is read, with its fit pinned so a growing panel cannot reuse its
holdout; the retired proxy CSV stays frozen in `artifacts/` because
`scripts/mc_f11_regime_modules.py` measured on it. Read `--score` per
definition: the two records are two models.

| Question | Where the answer lives |
|---|---|
| **What does the cross-asset panel MEAN, who produces it, and what refuses a panel of another meaning?** | `adaptive_apex/runtime/cross_asset_panel.py` — `DEFINITION` and `COLUMNS` (source, units, stress direction, physical range), `validate`, and `refresh` (frozen history plus a live extension accepted only when the last 60 frozen days reproduce); the gate is `scripts/mc_f33_cross_asset_panel.py`. The estimator's own scales are a separate open fault, CL-137 |

*Dated addition, 2026-10-08 (append, not a table edit; F24 / CL-60 + CL-99,
ledger addendum 640):* two pointers, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Can I RECOMPUTE the figure this row cites, and is it structure or sampling?** | `adaptive_apex/research/family_collinearity.py` (effective breadth: the eigenspectrum participation ratio AND Meucci's ENB, which differ by about three bets on real spectra and are never interchangeable) and `adaptive_apex/research/fit_arms.py` (the five fitting arms on one reserved holdout, the ensemble arm calling the shipped `spec_ensemble.ensemble`), gated by `scripts/mc_family_collinearity.py` and `scripts/mc_fit_arms.py`. **A breadth figure means nothing without the NOISE CEILING measured at the same (N, T)** — assuming it is N is worth 6.6 spurious bets at T=24 and is invisible at T=3,300 — and **a holdout pass rate means nothing without the window**: the unselected rate is 19.4% at 750 bars and 38% at 100. A cost comparison runs at each instrument's REGISTERED charge or not at all: the registry spans 1.73 bps to 160 bps round trip across two instruments and raises `CostScheduleAbsent` on three of CL-18's five |
| **Is the series this loop is about to fit the series its own record describes?** | `adaptive_apex/series/cache_provenance.py` — one verdict per instrument from the sidecar beside the file the loader would actually open, folded into the nightly receipt `HC.data.series_provenance` (shadow). It RECORDS and never refuses, by `adaptive_apex/governance/hypothesis_registry.py`'s own principle. **A sidecar lives under two spellings in this estate** and `adaptive_apex/series/provenance.py` `resolve_sidecar` reads both and refuses a torn pair — before that, the verifier could see 6 records of 3,373 and would have read ABSENT on every traded series. R-TB-4's exclusion of bars past `trusted_bars` is ratified and enforced nowhere the loop reaches: that is its own fault, not this reader's job |

*Dated addition, 2026-10-08 (append, not a table edit; F42 / CL-139, ledger
addendum 644):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **A simulation says its constant reproduces one of our measurements — is that checked, and in what statistic?** | `adaptive_apex/research/sim_calibration.py` — `measure_book` takes the constant FROM the book being simulated (aligned by date, a seeded block-bootstrap band, an exogenous regime split) and `check_claim` reads AGREE only in the statistic the simulation consumes, about that book, inside the band; anything else is DISAGREE or OUT_OF_SCOPE, named. **For an equal-weight pool that statistic is the MEAN PAIRWISE correlation**, an exact identity — not PR, which R-F24-1 keeps as the BREADTH statistic, and not a PR-matched rho. A planted world may choose any constant; only a claim of reproduction owes the check. The live-edge monitor is its first user: `scripts/mc_live_edge_monitor.py`, artifact under `artifacts/` named for F42 |


*Dated correction, 2026-10-08 (append; F49 / CL-149, ledger addendum 657):*
the 2026-10-08 F33 note above says the loop reads ONE panel, `PANEL-I1`.
**It now reads `PANEL-I2`**, which is I1 with `rho_proxy` redefined as the
mean of the same-day ratio over five rows, and the same-day value kept as
`rho_day`. I2 is a DERIVATION of I1 and never a second measurement: I1 is
still the one panel produced and seam-checked, and the path F33's and F40's
evidence reads. Everything else in that note stands.

| Question | Where the answer lives |
|---|---|
| **Why is the cross-asset co-movement input a five-row mean and not one day, and what refuses a panel that only claims to be?** | `adaptive_apex/runtime/cross_asset_panel.py` — `derive_i2`, `RHO_WINDOW`, and `validate`, which for `PANEL-I2` recomputes the trailing mean and refuses a `rho_proxy` redefined inside its range. The window was chosen by a rule fixed before measuring, and a mean of ratios was MEASURED against a ratio of sums: `research/R-F49-windowed-rho.md`. The gate is `scripts/mc_f49_windowed_rho.py`. **Restart nothing from a tool shell:** a daemon started there is reaped with the shell, and the scheduled `ensure` picks up a code change by itself |

*Dated addition, 2026-10-08 (append, not a table edit; F53 / CL-154, ledger
addendum 663):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How far is the CURRENT milestone, measure by measure, and which measures are not failing but UNMEASURED?** | `scripts/score_milestone.py` with `--on <date>` over `adaptive_apex/health/milestone_score.py` — each done-measure the ratified goal contract carries, read from its OWN record as of that date: MET, NOT_MET (a criterion evaluated and failed), or UNMEASURED with its reason and distance; the nightly receipt `HC.milestone.stage_exit` (shadow) and the history under the health data directory. **It never prints a count of measures met** and an UNMEASURED reading is never a fail. Declaring a stage exited is Hussain's. The gate is `scripts/mc_f53_milestone_score.py` |

*Dated addition, 2026-10-09 (append, not a table edit; F57 / CL-164, ledger
addendum 664):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **A strategy is replayed on a series other than the one the account would hold — what is each series, and how far apart are they right now?** | `adaptive_apex/testing/t0_parity.py` `SERIES_SPEC` names each entry's `role` (the RESEARCH OBJECT the strategy was judged on), its `trade_route` (what the account would hold, in which currency) and its `basis`, read through `trade_route`; `adaptive_apex/testing/proxy_fidelity.py` replays the real paper engine on both, every tester cycle, into `data/tester/proxy_fidelity.jsonl` — shadow, read by no decision path, UNMEASURED when the route is stale. **Which series T1 scores on is ruling R-F57-1 (HALT class 7), not this record's to change.** The gate is `scripts/mc_f57_proxy_fidelity.py`, and its decision mode is the evidence for that ruling |

*Dated addition, 2026-10-09 (append, not a table edit; F59 / CL-168, ledger
addendum 667):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Does the estate propose anything in D7's FIRST Stage-1 adaptation class, and on what evidence?** | `adaptive_apex/research/regime_proposals.py` — the LIVE calm/volatile boundary (`regime_estimator.filtered_labels`' `vol_quantile`, read from its signature so no second copy can drift), swept by `scripts/run_regime_proposals.py` into its own record under `data/loop_state/`, never shared with the universe class's. The occasion is Kupiec unconditional coverage **corrected for serial dependence** by the hit process' own (1+rho)/(1-rho) — uncorrected it fires on 64% of healthy worlds — at R-KILL-4's existing alpha; Christoffersen's independence leg is REFUSED here, because it rejects on 51 of 51 instruments and R-EST-3 requires the persistence it reads as misspecification. A proposal is **bounded at the median by the parameter's own documented purpose** and a restoring value beneath it is recorded as a contradiction, never raised — the bound binds on 6 of 10. **Both forecast heads score from market data alone**, so neither waits on a human act; nothing is ever applied, and every due proposal's A1 refusal is on the record. The two sub-classes the estate holds no parameter for are named ABSENT. The expanding estimation window is the measured CAUSE and is fault CL-171, not a proposal. The gate is `scripts/mc_f59_regime_proposals.py`; read `research/R-F59-regime-threshold-proposals.md` §6 before trusting or changing a check — three designs and three of the gate's own checks were false and were found by running them |

*Dated addition, 2026-10-09 (append, not a table edit; F46, ledger addendum
669):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Is a vault register's SHAPE sound, and how is a re-rendered one repaired without losing a row?** | `tools/register_shape.py` over `adaptive_apex/governance/register_shape.py` — SOUND, RERENDERED (an aligning writer's fingerprint, or its residue edited over), MALFORMED (a delimiter row a renderer will not recognise) or UNPARSEABLE with the cause not located; every reader's `RegisterShapeChanged` names the cause, and `adaptive_apex/alerts/rules.py` raises one P1 per damaged content. **Never repair a register with a git checkout** (it loses every uncommitted row) **or by splitting rows on the pipe and rejoining them** (it freezes the damage and leaves the file parsing): run the tool with `--repair`, which restores row by row from the newest last-known-good snapshot and the vault's last commit with a proof per row, and refuses what it cannot prove. **The writer on 2026-10-08 was Obsidian's Live Preview table editor**, located in its own code; it has no setting to disable it, so keep a register in source mode or closed there. The gate is `scripts/mc_f46_register_shape.py`; `research/R-F46-register-shape.md` carries the evidence |

*Dated note, 2026-10-09 (append; ledger addendum 665's dated correction):* the 2026-09-11 addition above gives the
fx-cross spreads as 11.51 / 20.37 / 29.25 bps. **Those are the v1 schedules, which are superseded.** Since 2026-09-29
`build_default_registry()` resolves CHFZAR.FOREX v2 (quote-measured, 1.309 bps), CHFSGD.FOREX v2 (0.5522 bps) and
MXNZAR.FOREX v2 (Roll on 15-minute closes, 6.00 bps). The v1 rows are retained for their own period, rows G16 to G18
of the register record the measurements, and `adaptive_apex/execution/cost_registry.py` is the owner. Read the
registry, never this file's figures: that same day a break-test copied the v1 numbers from here and raised a false
"15x overstated" alarm.

*Dated addition, 2026-10-09 (append, not a table edit; rulings 2 and 3 of the
"four answers" note under ledger addendum 665; research note
`research/R-SITTING-K4-AND-COMMIT-ROUTE.md`):* one pointer, per this file's
rules, and one correction.

| Question | Where the answer lives |
|---|---|
| **How do I claim what I edit and commit it, so no other session's work is reverted?** | claim at BUILD start with `tools/fold_claim.py` (`claim`, `release`, `status`), then commit ONLY through `tools/safe_commit.py` with `--session` and explicit paths: it lands through a private index and refuses on a moved HEAD rather than reverting; a file a peer also has uncommitted lines in goes as a HEAD-plus-mine blob with its base; the ledger goes the same way, named with your addendum number, and the ledger stager's proof runs on the exact bytes committed. A plain `git commit` is SEEN, not blocked: the route stamps a `Commit-Route` trailer and `adaptive_apex/health/commit_route.py` names every commit without it (the nightly question `HC.governance.commit_route`, in shadow). A git hook was measured and rejected (`scripts/mc_commit_route.py`) |

*Correction, same date:* the 2026-10-05 drill pointer above said the builder
never closes a row; that sentence is struck in place. **The building session
marks its row finished with its evidence; the nightly checker verifies
afterwards and reopens anything that does not hold** (Hussain, "2 is ratified").
`FIX_DRILL.md` steps 20 and 22 carry the same correction by strike. The
builder's verb and the checker's reopen are not yet built in the fix loop, and
the drill's dated note says what a session does until they are.

*Dated addition, 2026-10-09 (append, not a table edit; F63 / CL-197, ledger
addendum 674):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How fast do we trade — bar close to fill, per venue and leg — and may a sub-hour cell use the declared-horizon rule yet?** | `adaptive_apex/runtime/execution_delay.py` over the order-event journal (`adaptive_apex/runtime/order_event_log.py`, whose FILL rows carry the VENUE's fill time), read by `scripts/measure_execution_delay.py` with `--as-of`. A claim is FAST only when the distribution-free 95% upper bound on the p90 is under 300 s, and SLOW when the lower bound on the median reaches 900 s; an order that never filled counts as slow, never as missing, and an unmeasured leg WAITS ON EXECUTION. **Fewer than 29 fills can never read fast.** R-F63-1..3 are self-resolved readings of the ruled words, provisional. The gate is `scripts/mc_f63_execution_delay.py`; read `research/R-F63-execution-delay.md` §5 before trusting a point median here: it called a not-fast world fast every time |

*Dated note, 2026-10-09 (append; ledger addendum 677):* a measurement CORRECTION is now registered as a restated
past (`CostSchedule.corrects`, each version step classified by hand in `VERSION_STEPS` in
`adaptive_apex/execution/cost_registry.py`), never as a fee change. A lookup whose `known_by` falls on or after the
restatement resolves the corrected figure for the old range. One known earlier, and every lookup with `known_by` equal
to `as_of`, is unchanged, so "what did we believe then" stays answerable. Kraken's 40 to 80 bps step stays a CHANGE.
The fx crosses' v1 to v2 steps and ISUS v2 to v3 are CORRECTIONS.

*Dated addition, 2026-10-09 (append, not a table edit; F60 / CL-171, ledger
addendum 679):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How far back does the causal regime labeller look, and which labeller made a stored label?** | `adaptive_apex/runtime/regime_estimator.py` — `THRESHOLD_DEPTH_BARS` (its R1 note carries the selection: R-EST-5's window depth, applied to the live path; chosen in simulation by a rule fixed before the run and confirmed on data the selection never read) and `LABELLER_VERSION` with `labeller_depth`, which reproduces the retired unbounded labeller by name and refuses one it does not know. A record that re-derives labels later must name its labeller: F59's rows and the regime loop's call rows do; backtest rows are attributable through their `code_hash` only. The gate is `scripts/mc_f60_regime_window.py`; `research/R-F60-regime-estimation-window.md` carries the evidence, including the price the bound pays when nothing breaks |


*Dated note, 2026-10-12 (append; ledger addendum 683):* the F63 pointer above says R-F63-1..3 are
self-resolved readings of the ruled words, provisional. **They are RATIFIED** (Hussain, in session,
"prvsional rulings are ratified"). No behaviour changed; the rest of that pointer stands.

*Dated addition, 2026-10-12 (append, not a table edit; F10, ledger addendum
685):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What is a creation cell CHARGED, and can the order edge price it?** | `adaptive_apex/research/cell_cost.py` — the registry first, asked through T2's own oracle (`adaptive_apex/testing/cost_dial.py`), so a cell whose cost source reads registry is one T2 can price and any other is not; a venue-measured block second; a declared interim third, keyed on the instrument's asset class and never its universe bucket; all at one creation notional DERIVED by the gate `scripts/mc_f10_cost_input.py` by a rule fixed before measuring. Every judged row carries its charged cost; a pass T2 cannot price writes its registration need, listed one per instrument by `open_registration_needs` and alerted. Read `research/R-F10-loop-cost-input.md` before changing the notional or the interim rule — the first notional tried FAILED the gate |

*Dated addition, 2026-10-12 (append, not a table edit; F58 / CL-167, ledger
addendum 687):* one pointer, and the standing-rule extension the CL-167 ruling
owes (Hussain, "yes", note under addendum 665).

| Question | Where the answer lives |
|---|---|
| **Is a file under `data/` tracked by git, and where is a live store's history now?** | `adaptive_apex/governance/live_stores.py` — the ruled classes: fixtures and write-once files stay tracked; every live store (runtime, memory, log, derived, control, and the dedup and evidence ledgers) left git at its own path, so no reader changed. The dedup and evidence ledgers keep their history as dated, hashed snapshots on the branch evidence/live-stores (`adaptive_apex/governance/evidence_snapshot.py`; each store under a live-stores prefix, never at its live path), taken weekly by the nightly and at each addendum by `tools/evidence_snapshot.py` with `take --addendum N`. **An addendum citing a dedup or evidence store must carry the `evidence@<commit>` token that command prints**, or `tools/safe_commit.py` refuses it; `safe_commit` also refuses committing any live store or any `data/` path no class rule claims. A loop whose dedup store went backwards is not started and is stopped (`adaptive_apex/governance/store_floor.py`, `scripts/daemon_manager.py`); its status command says why, and `restore` writes a snapshot's copy BESIDE the store, never onto it. The gate is `scripts/mc_f58_live_stores.py`; read `research/R-F58-live-stores-build.md` §4 before trusting any git operation in this tree |

**Standing rule, extended (CL-167, ruled 2026-10-12):** in this tree, never
run `git stash --all`, `git clean -x` (or `-X`), or ANY checkout, switch,
reset, restore or revert that brings in a tree from before the live stores
left git. They are not refused by git and cannot be: the first two DELETE an
ignored store, and the rest REWIND it silently, because git *"Silently
overwrite[s] ignored files when switching branches. This is the default
behavior"* (git-checkout documentation). Compare with an older commit
through `git show <commit>:<path>` into the scratchpad, or a throwaway
worktree, exactly as before.

*Dated addition, 2026-10-12 (append, not a table edit; F03 / CL-39, CL-40,
CL-41, CL-54, ledger addendum 690):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **May a data-gate check REFUSE a series, why did the creation loop park a cell, and what does each missing input cost?** | `config/data_gate_checks.yaml` read by `adaptive_apex/research/gate_authority.py` — a check gates only when its entry carries sub-ruling 1's evidence (planted faults with zero clean false alarms, every live pass it would refuse adjudicated, the line registered), else it records; `adaptive_apex/research/data_gate.py` `decide` and `cell_findings` are station 1, called through `adaptive_apex/research/creation_gate.py`, whose entry points never raise. A seamed series takes CL-40's five steps (`adaptive_apex/series/seam_repair.py`, step 1 watch-only) or a refetch. Every parked cell is one row in `data/loop_state/bg_parked.jsonl` with its route (`adaptive_apex/research/remedy_routes.py`), folded into ONE open item per missing input with its opportunity cost in `data/loop_state/bg_data_gap_state.json` (print it with `tools/data_gaps.py`). The forward stage's void list is `config/void_evidence.yaml`; an unscreened pass WAITS ON SCREENING at intake (`adaptive_apex/testing/forward_holds.py`). The gate is `scripts/mc_f03_data_gate.py`; read `research/R-F03-data-gate.md` §1 before quoting the ruled repair's "29 of 85" |

*Dated addition, 2026-10-13 (append, not a table edit; F09 / CL-49, CL-69,
CL-87, ledger addendum 693):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **When did the creation loop do something, in which run, to which strategy — and why is a held-out batch still open?** | every progress row and loop log line carries `t` (ISO UTC, minted by the loop) and `run_id`; progress rows add `seq` (order by it within a run, never by `t`) and `data_as_of`, the DATA's own time; judged cells add `strategy_id` and `batch_id`. The judge is journaled write-ahead in the loop's run journal by `adaptive_apex/research/loop_record.py` (intent, end, the exception with its inputs; a dead run's unended judge is recorded abandoned at the next start, bounded in time). Any "N failed in M judgements" figure is read from `tools/judgement_record.py` over `adaptive_apex/research/judgement_record.py`, never from the judged-row files alone, which omit the earliest judgements. **The trial pool keeps abandoned batches unresolved by its own rule** — the journal says why, the pool stays open. The judged row's `performance` block (`adaptive_apex/research/performance_profile.py`) is recorded and selects nothing; making a field a gate is a ruling. The gate is `scripts/mc_f09_loop_record.py` |

*Dated addition, 2026-10-13 (append, not a table edit; F04 / CL-11, CL-23,
CL-30, CL-31, CL-44, ledger addendum 694):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Which family is a strategy filed under, which variants of a theme may the creation loop run, and where may a non-price family be tried?** | `adaptive_apex/research/shape_family_map.py` (`shape-family-map-2`): `FAMILY_SHAPE` and `bind_rule` file the RULE's family, never its shape's canonical one, and `spawn` takes it; `THEMES` is addendum 533's vocabulary, consumed. The closed set per theme is `config/theme_variants.yaml` read by `adaptive_apex/research/theme_variants.py`: two per theme, a further variant only by a DATED admission naming what it tests — editing it is a governance act. Where each newer family applies, its feeds and the library's earlier looks are `adaptive_apex/research/family_scope.py`; a stale feed parks as `AUX_FEED` (CL-214, no producer). The gate is `scripts/mc_f04_shape_map.py`; read `research/R-F04-shape-map-coverage.md` §5 before trusting I5 — two drafts of its causality check read GREEN against the leak they exist to catch |

*Dated addition, 2026-10-13 (append, not a table edit; F70 / CL-212, CL-213,
ledger addendum 695):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Does a cached series carry a raw split, can a SHORT cell be re-judged on older history, and what does each data-gap open item's DATA act do?** | `tools/data_acts.py` — three acts, each reported per series: `splits` caches the vendor's split records (`adaptive_apex/data_vendors/split_records.py`), which `market_data.split_adjustment` applies ON READ only where the data confirm them (`adaptive_apex/series/split_adjust.py`: the ruled match plus a witness from the vendor's adjusted daily series; a `.US` daily series is never touched — the vendor's intraday bars are UNADJUSTED); `presample` fetches the history BEFORE the loop's series into its own store (`adaptive_apex/series/presample.py`), never into the series the loop reads, so no holdout boundary moves; `refetch` is CL-213's route 5. The counted re-judgement on a pre-sample block is `scripts/run_presample_rejudge.py` (`holdout_discipline.PRESAMPLE_RETRY`, the loop's own judge, every look in the live pool). Each ranked cell's data act prints beside it in `tools/data_gaps.py`. The gate is `scripts/mc_f70_data_acts.py`; read `research/R-F70-data-gap-acts.md` §2 before changing the split rule — seven designs were tried and two confirmations failed |

*Dated addition, 2026-10-13 (append, not a table edit; F64 / CL-202, ledger
addendum 696):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What UNIT does the R-CL-16 limit read, and who feeds it what?** | `adaptive_apex/research/monte_carlo.py` `path_risk` compounds LOG returns and takes a declared `returns_kind` ("simple" is converted by log1p, a total-loss step refused, the kind recorded on the result); `adaptive_apex/testing/stopout_distance.py` hands the forward re-fit ln(b/a) of the equity path to both halves, so `forward_judge.compounded_limit`'s 1 - exp(-x) is exact. The creation judge was always log (`scripts/run_specifications.py` `single_returns`). **A series born from an equity path is SIMPLE until logged** — read the producer before claiming a unit. The gate is `scripts/mc_f64_return_units.py`; `research/R-F64-return-units.md` §1 carries the caller audit |

*Dated addition, 2026-10-13 (append, not a table edit; F10's last row / CL-207,
ledger addendum 697):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What does a PUBLISHED cost block's round trip mean, and may a leg ever stand in for one?** | `adaptive_apex/prospecting/cost_coverage.py` — `coverage_for` resolves BOTH legs per grid size and `cost_block` publishes the round trip plus `buy_bps` and `sell_bps`, so a reader never halves or doubles anything; `points_bps` and `floors_bps` are the BUY LEG and say so (*point* is `cost_surface`'s word for one side). A row carrying only a leg publishes a DECLARED REASON, never a halved number: a leg is a lower bound on the round trip, which is the PERMISSIVE direction. **Never double one leg to get the other** — measured, that understates the round trip by up to 17.9477% (AMD.US at USD 100,000) because SEC Section 31 and FINRA TAF are SELL-only; the registry's own words for it are in `adaptive_apex/runtime/config_resolution.py`. The round-trip floor is the legs' floors SUMMED and the band is resolved only when both legs are. A PRICED block still answers NO to R6 — the width is `G08`'s open work, not this fold's. The gate is `scripts/mc_cl207_cost_block_unit.py`; read `research/R-CL207-cost-block-round-trip.md` §5 before trusting a check here, because two of that gate's own invariants exist only because RUNNING it refuted its first version |

*Dated addition, 2026-10-13 (append, not a table edit; F10's last two rows /
CL-216, CL-217, ledger addendum 699):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **At what SIZE is a published cost figure true, and is it the cost or only a floor?** | `adaptive_apex/prospecting/cost_coverage.py` — every block carries `notional_usd` (the size it answers FOR), `figure_notional_usd` (where its figure was measured or resolved; None for a venue TOUCH figure, which no size enters), `notional_basis` and `round_trip_is_lower_bound`. A measured row's own by-notional map is READ at the answered size; a figure true only at another size is not published under this one. **A Kraken venue-measured figure is the touch round trip and a LOWER BOUND at the creation notional**: the one recorded book read is published as evidence and never charged (R-CL216-3), because charging it failed its break test once the true cost is half the visible walk. The fx carry to the creation notional is `adaptive_apex/research/cell_cost.py` `block_round_trip`, from the figure's own size. The measurement size grid CONTAINS the coverage grid and both decision notionals (`adaptive_apex/execution/per_instrument_cost.py`). The gate is `scripts/mc_cl216_cost_notional_basis.py`; read `research/R-CL216-CL217-cost-notional-and-grids.md` §5 before changing the charge |

*Dated addition, 2026-10-13 (append, not a table edit; ledger addendum
700):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **I found something my build will not finish — fix it, log it, or leave it?** | `FIX_DRILL.md`'s 2026-10-13 LEFTOVERS addition, ruled by Hussain: fix it in this session only inside your build's own diff, outside every HALT class, with no check changed and its own plant and twin, and log it FIXED through the fault door; otherwise it is a fault row now (one needing Hussain says so in its own cell). Your addendum and row carry a LEFTOVERS block with every line tagged — a row never closes with an untagged leftover. The closing gate and the nightly read are register rows I60 and I61, not yet built; `research/R-LEFTOVER-ROUTE.md` carries the measurement and the break-test |


*Dated addition, 2026-10-13 (append, not a table edit; F13 / CL-18, CL-32,
CL-33, CL-35, CL-98, CL-220, ledger addendum 703):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Which return sources can the estate reach, may a new family enter the hunt, and has breadth fallen?** | `tools/breadth.py` — `coverage` reads each theme's routes against the permission OWNERS (the signed classes and the pre-trade gate's type list, both of which must agree) and the data the cache holds (`adaptive_apex/research/theme_coverage.py`); `admit` reads addendum 533 R2's two conjuncts (`adaptive_apex/research/breadth_admission.py`: the MEDIAN delta of the ruled effective rank at 3,300 bars, and the screen leg as ruled, which reads UNMEASURED while the live screen carries no p-value); `record` writes R5's yearly record write-once under the breadth folder in `artifacts/`, never-fall read on cluster REPRESENTATIVES with R5's own sd as the floor. Every hunted family carries a dated basis in `config/family_admissions.yaml` or the suite fails. **A constant stream is not a bet** — it is excluded and named from every breadth figure. The gate is `scripts/mc_f13_breadth.py`; read `research/R-F13-breadth-and-theme.md` §4 before trusting I8: its first form read GREEN on the raw-rank twin |

*Dated addition, 2026-10-14 (append, not a table edit; F73 / CL-230, CL-250,
CL-251, CL-252, CL-260, ledger addenda 705 and 710):* one pointer, per this
file's rules.

| Question | Where the answer lives |
|---|---|
| **What does the kill switch read when its file is missing or is not a switch, how is it re-armed, and how does anything else read it?** | `adaptive_apex/runtime/kill_switch.py` — `KillSwitch.check` is the bot's reading: a missing GLOBAL file reads STOPPED (`MISSING_FILE_FAIL_CLOSED`, ruled by Hussain), a missing scoped file still reads never fired, and a body that is not a JSON object or an `enabled` that is not a JSON boolean reads `CORRUPTED_FILE` (R-CL230-2/3, provisional), each of those naming its reason. **Re-arm is writing the file with `enabled` true** ~~— without a BOM, which reads CORRUPTED~~ *(struck 2026-10-15, see the dated note below)*. **Everything else reads `KillSwitch.observe`, the same single read, and never parses the file itself**: the watcher's WATCH.kill_switch, the alert rule's P0 (a missing or unreadable switch pages at P0, R-CL251-1, provisional) and the nightly Q46.C1. F4-1 fails a monitor that fires without writing the switch — a §46.3 repair, scenario change `2026-10-14-f4-switch-leg`. The gates are `scripts/mc_cl230_kill_switch_missing_file.py` and `scripts/mc_cl251_switch_observers.py` |

*Dated addition, 2026-10-15 (append, not a table edit; CL-105 ruled by
Hussain, ledger addendum 718):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **I self-resolved a provisional ruling — who do I tell, and do I keep building on it?** | ledger addendum 718, verbatim. Hussain has ONE assistant session (on 2026-10-15, adaptive-apex-oneclick-prod-35); send it every provisional with its recommendation and break-test, by SendMessage, never only as a ledger line. A provisional that has been researched AND break-tested stands as built and your row is DONE — it reads IN FORCE, AWAITING PRESENTATION, never RATIFIED, until he accepts it. A rebuild is raised only when he rules AGAINST the recommendation. An un-break-tested provisional is break-tested first; the blank-bracket HALT and the HALT classes are unchanged |

*Dated correction, 2026-10-15, same day (Hussain, in session: "yes set the
fixed name"):* the pointer above names the assistant as "on 2026-10-15,
adaptive-apex-oneclick-prod-35". That was true for one day only, because
session names are generated at each start. **From 2026-10-16 the assistant
session is started as `claude -n amos-assistant`, and engineering sessions
address it as amos-assistant.** If ListAgents shows no session by that name,
message the session that announced itself as the assistant. If none has,
record the provisional in your addendum as usual and say so in it. A new
assistant starts from ledger addendum 718 and
`research/R-ASSISTANT-PRESENTATION-LIST.md`.

*Dated note, 2026-10-15 (append; ledger addenda 715 and 721):* the F73 kill-switch
pointer above marks R-CL230-2/3 and R-CL251-1 "provisional". All three were
**RATIFIED** by Hussain on 2026-10-15 (addendum 715). R-CL230-3 and R-CL251-1
carry the wording their break test forced, now built (addendum 721): a missing
or unreadable switch pages at **P0 only while a live order runner holds the
account lock, or on the second consecutive bad alert poll, otherwise P1**; every
CORRUPTED reading names the value it found; a re-arm writes the JSON literal
`true`. The rest of that pointer stands.

*Dated note, 2026-10-15 (append; ledger addendum 724 and this session's
addendum on CL-267/268):* the kill-switch pointer's re-arm advice above is
struck in place. Since CL-267 a UTF-8 BOM in front of the file is read
through, so a PowerShell re-arm works. Since CL-268 the LIVE loop reads
`KillSwitch.check_settled`: a CORRUPTED or MISSING reading is re-read once
after about 0.3 s before it halts, while a written `false` halts at once. Both
were ruled by Hussain ("accept").

*Dated addition, 2026-10-15, same day (Hussain in session; ledger addendum
733):* **every build hands off to the assistant.** The last step of every
build is `FIX_DRILL.md`'s 2026-10-15 HAND-OFF: one report to amos-assistant
with LANDED, FOR HUSSAIN — RULINGS, FOR HUSSAIN — PROVISIONALS, STILL OPEN IN
THIS CLUSTER and SUITE, each `none` when empty. A build is not done until that
report is sent and the cluster board shows it done.

*Dated addition, 2026-10-16 (append, not a table edit; F72 / CL-227, ledger
addendum of this date):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Is the venue book MEASURED right now, and what COVERS it?** | the standing loop `fill_capture` in `scripts/daemon_manager.py` (`scripts/capture_venue_telemetry.py`, hourly, read-only) writes one RUN RECORD per venue per cycle under the forward data directory, and that record — never the fills — is the venue's watermark: `adaptive_apex/connectors/fill_capture.py` `coverage_for`, read by `adaptive_apex/testing/venue_book.py`. A cycle that found no fill still covers its hour; a cycle that could not reach the venue covers nothing; a bounded-lookback venue (IBKR, 7 days) whose OK runs are further apart than its reach has a HOLE the book refuses by name (R-F72-3, provisional) and nothing yet closes (fault CL-280). Every reading carries `covered_at`. The gate is `scripts/mc_f72_fill_capture.py`; read `research/R-F72-fill-capture-schedule.md` §6 before trusting its J6 — the pre-registered cadence statistic was refuted by running it |

*Dated addition, 2026-10-16 (append, not a table edit; F13 / CL-259, ledger
addendum 748):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Which cached file does an ADJUSTED-series reader stand on, and did it pass over a newer one?** | `adaptive_apex/series/adjusted_source.py` — the NEWEST source whose own record says it is adjusted (the `_ohlcv` column; a `_daily` sidecar's `field`; an asset class with no corporate actions), never a raw file while an adjusted one exists, a raw-only stem returned RAW and named; every read names the file chosen, the files superseded, each file's last bar and its `fetched_on` vintage. The breadth record carries it as `series_source`. **The `_ohlcv` files are a one-off fetch nothing refreshes** (116 of 131 end 2026-09-01) and the order that preferred them rested on a premise false when written: `market_data.get_daily` has written `adjusted_close` for `.US` since 2026-08-28. The money-path readers (`adaptive_apex/research/held_book.py`, `scripts/measure_strategy_metrics.py`) still run the old order — fault CL-279. The gate is `scripts/mc_cl259_adjusted_source.py`; read `research/R-CL259-adjusted-source-freshness.md` before trusting a check there: two of its own were false and found by running it |

*Dated addition, 2026-10-16 (append, not a table edit; F10's last fold, CL-222 / CL-223 / CL-224 / CL-229, ledger addendum 753):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Does a backtest charge the corrected cost, what does creation charge an unregistered US equity, and has anyone measured the book walk a crypto sweep really pays?** | `adaptive_apex/research/backtest_costs.py` `price_window` takes `known_by` — every runner passes its own recorded date, so a CORRECTION prices its own past; a point-in-time run says so and counts the bars it charged a refuted figure. `adaptive_apex/research/cell_cost.py` `derive_us_equity` (opt-in, the loop passes it): floor = IBKR's published commission and fees plus one tick, LIQUID by known volume, THIN at an identified Roll-15m's 99% UPPER bound (the point was refuted by the pre-registered rule), else the larger of floor and the old constant; a non-US equity keeps the constant (fault CL-282). kappa is `adaptive_apex/execution/kappa_estimate.py` over Kraken's public tape, collected on demand by `scripts/measure_kraken_kappa.py`: **read the pooled clean subset, never one run** — the ratio is bimodal and one run's median flips the charge decision. The gate is `scripts/mc_f10_cost_knowledge_and_bounds.py`; read `research/R-F10-COST-KNOWLEDGE-AND-BOUNDS.md` §4–§5 before trusting either figure |

*Dated addition, 2026-10-16 (append, not a table edit; F29 / CL-120, ledger
addendum 761):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Which BYTES did a judged trial stand on, is that still the series the loop reads, and where did the vendor move it?** | `adaptive_apex/series/fingerprint.py` — every cache sidecar carries `content_digest` and one block per calendar year, stamped by `market_data._publish` from the exact text written, and the vintage ledger (one file per series under the cache's vintages folder, written on the first publish on this code) keeps one row per publish with the change against the previous (SAME / EXTENDED / BACK_ADJUSTED through a year / CORRECTED / RESPANNED) — the cache stays disposable and no bar is retained; every judged row's `data` block names the series as CONSUMED and the file it came from, computed BEFORE the batch trial is registered. `scripts/restated_trials.py` reads every judged row against the cache as it is NOW; a row written before this fold reads UNRECORDED, never guessed. **A differing digest is a RESTATEMENT, the vendor's documented behaviour, and never by itself a defect claim**: the reader records and refuses nothing, and whether a RESTATED trial is re-judged is Hussain's, raised with the measurement (2.84% of real (pair, family) cells flip the direction screen between two fetches six weeks apart). The gate is `scripts/mc_f29_restated_caches.py`; read `research/R-F29-restated-caches.md` before trusting a verdict here — two of the reader's own checks were false and were found by running it |

*Dated addition, 2026-10-16 (append, not a table edit; F81 / CL-281, ledger
addendum of this date, session prod-07):* one pointer, per this file's rules,
and a correction to the Cost section's US rows.

| Question | Where the answer lives |
|---|---|
| **What spread does the registry charge a liquid US name, and why is it no longer one tick?** | `adaptive_apex/execution/cost_registry.py` — `US_EQUITY_QUOTE_SPREADS_V2` (AMD.US and CHRW.US version 2, a CORRECTION restated over v1's range for a lookup that knows it; v1 retained point-in-time), `CostSchedule.spread_floor_tick_usd` (the venue's minimum pricing increment in USD, priced at lookup by `spread_point_bps` so the floor moves with the price and never goes stale) and `US_EQUITY_QUOTE_STATISTIC` (p90, chosen by the pre-registered Monte Carlo's FALLBACK: no statistic met both the permissive-share and the over-charge clause, which is the finding). The point stands on the account's own DELAYED regular-hours quotes of 2026-09-30 read by `adaptive_apex/execution/spread_estimate.py` `quote_rth_summary` (one day, n=17 and n=5): **this account has no US realtime entitlement**, so the sampler's own counted statistic is empty for every US name and the closer waits on fault CL-286, Hussain's. A one-tick spread is a FLOOR (Rule 612) and was 20 to 55 times below the quotes on this account. Creation's LIQUID_TICK branch still charges the floor — fault CL-284, a ruling. The gate is `scripts/mc_f81_us_equity_spread_point.py`; read `research/R-F81-us-equity-spread-point.md` §9 before trusting the statistic: the criterion defeated itself and one of the gate's own clauses was false on its first run |

*Dated addition, 2026-10-16 (append, not a table edit; F22 third fold /
CL-233, CL-234, CL-236, CL-244, CL-288, ledger addendum 762):* one pointer,
per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Why has a standing loop NOT restarted onto new code, and what code is it running?** | `adaptive_apex/governance/deploy_gate.py`, asked by `scripts/daemon_manager.py` `ensure`: a RUNNING loop is replaced only when every file it runs is COMMITTED, and only if the preflight finds no new syntax error or unbound module global against the commit it launched on; while anything is uncommitted it keeps the code it loaded, and `status` says RESTART DEFERRED. A loop that is NOT running is always started; onto uncommitted code its patch is kept under the daemon data folder. Every changed decision is one row in the deploy decisions record beside the pid files; `HC.daemon_code` reads that record and names a hold begun today rather than ambering on it. **Never restart a loop by hand to "pick up" your uncommitted edit** — commit it, and the next scheduled `ensure` does the rest. The gate is `scripts/mc_f22_third_fold.py`; read `research/R-F22-third-fold.md` §8 before trusting it: four designs, including the strict fence and the general void rule, were refuted by measurement |

*Dated addition, 2026-10-16 (append, not a table edit; F70's close / CL-285,
ledger addendum 770):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Is a pre-sample block still the series it precedes, now that the loop has refetched that series?** | `adaptive_apex/series/presample.py` — every block's sidecar records what it was CUT AGAINST (the loop series' file, content digest, first bar, field, boundary-bar value) and `seam_for` re-reads it against the series NOW: INTACT, REBASED (a constant factor, recorded and never refused — measured, it moves no rule), RESPANNED_EARLIER (refused by name, re-cut at the EARLIER boundary), RESPANNED_LATER (the boundary stands, fixed by date), FIELD_CHANGED (refused, re-cut on the series' own field). The field comes from the series' sidecar, never the symbol's suffix — seven of the row's eight "discontinuities" were that. `holdout_discipline.presample_decision` takes the seam; the presample act of `tools/data_acts.py` re-cuts on the seam and never on the digest (a healthy refresh moves the digest daily). The gate is `scripts/mc_cl285_presample_seam.py`; read `research/R-CL285-presample-seam.md` §8.2 before trusting any rule-level measurement that builds many series lists — `run_specifications._ema`'s id-keyed cache (fault CL-297) serves another list's EMA |


*Dated addition, 2026-10-16 (append, not a table edit — the Cost section's
schedule table is now eight rows short, counting the four US equities, XRP and
these three; ledger addendum ~~{N}~~ 772 *(the placeholder travelled unfilled in a peer's commit b1aa9a2 before this build's addendum existed; struck 2026-10-16, same day)*, option (D) of addendum 767):*
`build_default_registry()` additionally carries **SPY.US / ibkr, EURUSD.FOREX /
ibkr and XAUUSD.FOREX / ibkr, each version 1, effective 2026-10-16 → open**,
registered so the five fitting arms (CL-45 / CL-51) could be re-run at
registered costs on all five of CL-18's instruments. All three are interim,
UNMEASURED and PROVISIONAL pending Hussain's confirm, on the footing of addenda
266 / 267. **Two of the three spread points are one-sided 99% UPPER BOUNDS, not
measurements** (SPY 7.11 bps, gold 6.48 bps: Roll on 15-minute closes is
UNIDENTIFIED on both, and every daily-bar estimator was refuted at gold's
volatility on planted worlds), and each row says so; EURUSD's 1.40 bps is a
Roll-15m point. The fee legs are IBKR's published tiers (per-share for SPY;
0.20 bps / USD 2.00 minimum for EURUSD and 1.5 bps / USD 2.00 minimum plus
0.10% storage for London gold, the metals page as read), the minimum carried as
a FLOOR. Spot gold declares `asset_class` commodity, and the fx class figure now
selects crosses by declared class rather than the vendor suffix, so a gold
figure cannot move four fx paper strategies' charges. Read the registry, never
this file's figures; pins: `tests/test_cost_registry_f12_registered.py`;
`research/R-F12-registered-costs.md` §4 before trusting either bound.

*Dated note, 2026-10-17 (append; F10's last row, CL-284, ruled in ledger
addendum 765 and built under addendum 774, session prod-07):* two pointers
above are corrected in place by this note, neither struck. The 2026-10-16 F81
pointer's clause *"Creation's LIQUID_TICK branch still charges the floor —
fault CL-284, a ruling"* is no longer true: the case is REMOVED. And the
2026-10-16 F10 pointer's *"LIQUID by known volume"* no longer describes
`adaptive_apex/research/cell_cost.py` `derive_us_equity`: an unregistered US
name whose quote record exists (`quote_record`, the account's own sampler
ledger pooled over the causal window, at least the registry's smallest
registered sample) is charged commission plus the registry's quote statistic
with the live one-tick floor beneath it, by the registry's own schedule;
one without a record takes the thin rule REGARDLESS of its volume; the
fallback is unchanged. At the v2 date the derivation reproduces the registry's
own all-in for AMD.US and CHRW.US exactly. **Read the measured cost of the
ruling before trusting a liquid name's charge:** without a quote record a
mega-cap is charged the declared constant, which the literature puts at two
to three times its effective spread, in the conservative direction; one
sampled day per name (fault CL-286, Hussain's) moves it to the quote. The
gate is `scripts/mc_f10_cost_knowledge_and_bounds.py` with its two new plants;
`research/R-F10-COST-KNOWLEDGE-AND-BOUNDS.md` §11 carries the before/after.

*Dated addition, 2026-10-17 (append, not a table edit; F21 second fold, ledger
addendum 776):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What does the commit route prove about the bytes it lands, and how is the vault committed?** | `adaptive_apex/governance/commit_guard.py`, called by `tools/safe_commit.py`: a `--dry-run` PINS the bytes it showed and the commit refuses bytes that moved since; a shared-write-set file committed from the working tree needs that pin, a HEAD-plus-mine `--blob` does not; a dropped HEAD line that git's own record shows is a REVERT is refused unless named with `--allow-revert`; after a blob commit the working tree is merged forward, or the lines it lacks are recorded and a later commit dropping them is refused; the in-place and record-writer censuses run on the commit's own tree before landing and refuse only findings HEAD lacks; `--repo` commits the vault, whose history `HC.governance.commit_route` now reads too. Read `research/R-F21-commit-route.md` §7 before trusting a clean merge here: a whole-file check accepted a wrong one |

*Dated note, 2026-10-17 (append; F47 / CL-279, ruled in ledger addendum 751, built under addendum 777, session prod-e0):* the 2026-10-16 CL-259 pointer above says *"The money-path readers (`adaptive_apex/research/held_book.py`, `scripts/measure_strategy_metrics.py`) still run the old order — fault CL-279."* **That clause is no longer true**: both now read `adaptive_apex/series/adjusted_source.py` `resolve`, and `adaptive_apex/series/cache_provenance.py` `data_file_for` asks the same rule, so a provenance verdict reads the record of the file actually loaded. `CANDIDATE_SUFFIXES` is the candidate set and `PREFERRED_SUFFIXES` its retired name. The held book's report and the metrics store's `series_sources` block name each series' file. The before/after was committed before the switch; it is under the CL-279 folder in `artifacts/`, dated 2026-10-17. No module outside `adaptive_apex/testing/t0_parity.py` reads `SERIES_SPEC` by hand any more (CL-186): `series_spec` and `research_symbol` are its accessors. The rest of that pointer stands.

*Dated addition, 2026-10-17 (append, not a table edit; F05 / CL-42, CL-43,
CL-47, CL-56, CL-143, CL-310, ledger addendum 781):* one pointer, per this
file's rules.

| Question | Where the answer lives |
|---|---|
| **HOW was a strategy born, which creation routes may reach the spawn door right now, and what does "mechanism" mean here?** | `adaptive_apex/research/creation_route.py` — `ROUTES` (`route-v1`): every route OPEN, SHUT or UNRULED with the ruling that says so (addendum 533 R4 verbatim); `spawn()` takes `route` as a REQUIRED keyword with no default and refuses SHUT, UNRULED, unlisted and blank by name; the route is frozen on the strategy and is a FIELD of its KC4 row (`trial_registry.RECORD_FIELDS_V2`) and of the judged row, so `creation_route.fold_pool` / `fold_judged` read a key and never prose — a row written before the vocabulary reads UNRECORDED, never a route. F20's regime weight VALUES ride on the birth record (`regime_weight_values`, fitted in sample before the spawn; nothing acts on them). `family_mechanism.FAMILY_MECHANISM` (`mech-v4`) is keyed by the RULE's family, the key the judge reads, and `multi_spawn_permitted` REFUSES an unlisted family instead of raising. The three senses of "mechanism" — a cited published EFFECT (F17's `mechanism-cited`), the causal `hypothesis`, the structural class — are stated once in `spawn.ORIGINS` and in the vault glossary's creation terms. The gate is `scripts/mc_f05_spawn_route.py`; read `research/R-F05-spawn-route-and-edge-map.md` §8 before trusting a coverage count here: the first form of its I6 read RED on nine families nobody had ruled, and that became CL-310 |

*Dated addition, 2026-10-17 (append, not a table edit; F22 reopened on CL-244 —
the release model of addendum 717, ruled 783; ledger addenda 786–789, session
prod-c5):* one pointer, per this file's rules, and a standing instruction.

| Question | Where the answer lives |
|---|---|
| **Which CODE do the standing loops run, from where, and how does a change reach them?** | a RELEASE: a frozen, non-git export of ONE commit at `C:\dev\AdaptiveApex\releases\<r<date>-<sha7>>` with `data/` and `artifacts/` as junctions onto the live tree and a stamp (`RELEASE.json`) — `adaptive_apex/governance/release.py` (export proven byte for byte against the commit's tree, `verify`, `adopt`, `rollback`), `tools/release.py` (`build` runs the suite INSIDE the release and the decision replay against the current release; `inventory` runs each loop one pass under an audit hook and lists every path it reaches; `adopt` makes it current and restarts only the windows whose decisions changed). `adaptive_apex/governance/live_root.py` is the ONE answer to "where is the live tree" (the CL-167 guard, `.env`, the ledger, the charter sibling and every record row's `release` ask it). Once a release is CURRENT (the release state file under the governance data directory), only the manager inside it may start, restart or `ensure` the loops: the working tree's STANDS DOWN. The machine-written universe files live under `data/prospecting/` (`adaptive_apex/prospecting/universe_files.py`), never `config/`. The gate is `scripts/mc_cl244_release_model.py`; read `research/R-CL244-release-model.md` §3 before trusting a path through a junction — `Path.resolve()` escapes it — and §8 before reading a release's suite: a named set of tests fails only where there is no `.git`, and the gate compares a release with the last RELEASE, never with the tree |

**Standing instruction (CL-244):** never run `ensure`, `start` or `restart` from
the working tree once a release is current — it refuses, by design; build a
release from a COMMIT (`tools/release.py` with `build`), `verify` it, `adopt` it, and
the release's own `ensure` does the rest. The cutover of the scheduled task
"AMOS Loop Manager" onto `releases\current` is Hussain's GO (R-CL244-10).

*Dated addition, 2026-10-19 (append, not a table edit; F86 / CL-291, CL-293,
CL-294, CL-296, ledger addendum 793):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Can a register row's DONE retire a health work order, and what happens when the condition still fires?** | `adaptive_apex/health/order_retirement.py` — the key is DECLARED in `adaptive_apex/governance/id_registry.py` (`CONDITION_FAULTS`, exact condition key, never inferred from text: a name match is a candidate `tools/order_keys.py` prints for a person); a keyed CL is DONE only when its row reads BUILT-AND-VERIFIED AND its own Status does not declare OPEN; the order's detector decides — quiet after the DONE date retires WITH PROOF written on the order and the row, a fire after the DONE date is a FALSE DONE that keeps the order open and reads AMBER on the nightly's retirement question; a quiet condition whose CL is not DONE closes under I54 and is NAMED. The same close is offered to every OPEN order with no live row; an order id is the filing night plus the condition hash and a row closes its order by CONDITION; a CLOSED condition that returns is re-raised by the inlet's own persistence over post-close receipts (`adaptive_apex/health/full_assurance.py` `work_order_inlet`). The gate is `scripts/mc_f86_build_retirement.py`; read `research/R-F86-build-order-retirement.md` before declaring a key: the declared set is sparse by design and nothing derived from it alone is a rate for the estate |

*Dated addition, 2026-10-19 (append, not a table edit; F20 / CL-312, ledger
addendum 794):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What does a WIRED or MEASURED spec requirement actually stand on — a call, a key, or a sentence?** | `adaptive_apex/health/spec_requirements.py` — every row's `reach_basis` (`reference`: an identifier, an import, the module itself or an exact key string in a module a standing loop reaches; `citation`: a docstring, a comment or a sentence, which reaches ONLY a name nothing under the code roots declares, or a ruling id) and `prose_in_closure` (a DECLARED name's prose sites in the closure, LISTED and never a reach); `meta["citation_reached"]` names the prose-named nodes whose MEASURED rests on a citation (twelve on 2026-10-19), `meta["declared_prose_only_in_closure"]` the CL-312 class. **A sentence saying a module does NOT do a thing can no longer flip a grade, so never re-word true prose to keep a check green.** The receipt is `H35a.requirements`; no `HC.wired_reach` exists. The gate is `scripts/mc_cl312_citation_site.py`; read `research/R-CL312-citation-site.md` §9 before trusting a plant here — one of the gate's own plants was unfireable as first written and one oracle clause was wrong, both found by running it |

*Dated addition, 2026-10-19 (append, not a table edit; F14 / CL-10, CL-16,
CL-66, CL-72, CL-214, ledger addendum 800):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **When may the creation loop ask a vendor again, what time is a market event's own, and who keeps the aux feeds current?** | `adaptive_apex/data_vendors/fetch_memory.py` — every fetch failure classified by `adaptive_apex/data_vendors/response_taxonomy.py`'s buckets and remembered across sweeps in its own store under the loop-state folder: a refusal parked, a throttled or spent vendor paused, a fault backed off with full jitter, a per-vendor breaker fed by faults only; a deferred key with a cache keeps its cell. **An EODHD 404 is a refusal, not a malformed response** — `adaptive_apex/data_vendors/http_client.py` now keeps the status. Time: `adaptive_apex/contracts/origin_time.py` — `ts` is the data's ORIGIN, `observed_at` our clock, `ts_basis` how the origin was known; `adaptive_apex/runtime/data_integrity.py` judges a polled feed on its origin's age, so a frozen feed ages. The HKEX, ASX, TSX and FX calendars are in `adaptive_apex/runtime/session_calendar.py` as ruled (addendum 768); every other venue's daily bar stays UNDETERMINED by that ruling's fallback. The aux producers are `adaptive_apex/data_vendors/aux_feeds.py`, run at the creation loop's sweep start, writing under the aux data folder; the artifacts originals are FROZEN, never rewritten. The gate is `scripts/mc_f14_fetch_and_time.py`; read `research/R-F14-vendor-fetch-and-time.md` §4 before trusting the arena — it cannot see the breaker plant, the replay can |

*Dated addition, 2026-10-19 (append, not a table edit; F35 fourth fold, CL-307
and CL-313, ledger addendum of this date, session prod-07):* one pointer, per
this file's rules.

| Question | Where the answer lives |
|---|---|
| **A ruling was GIVEN — did it reach its row, and does any ruling on the record have no owner at all?** | `tools/record_ruling.py` is the ONE writer from the ledger to the register cell: it reads a RULINGS line or a dated NOTE in one structured shape (`adaptive_apex/governance/ruling_record.py` `note_rulings` — the italic head says RULED, its subject names the row, Hussain is quoted; anything else is an audit line, never a retirement), dates the cell by the note, commits a cell HEAD lacks even when the working copy carries it (four live cells lagged HEAD for two days), and lands the vault commit through the commit route. A ruling that names NO owner — a build and no row — is listed as **RULED, OWNED BY NO ROW** by `tools/fold_clusters.py` with `--status` and by `tools/rulings_tickets.py`, from `ruling_record.anchors` (REPORT-ONLY: a row, a ruling id of a row or cluster, a register row, a sitting item, else UNANCHORED); it leaves the list only by a dated note in the item form (`ADD-N ANCHORED TO CL-n` / `ROW Lnn` / `BUILT (addendum M)`) or by a row opened through the door from the draft the writer composes (`--open-row`), which the door refuses until a session names the owner module and the cluster. The gate is `scripts/mc_cl313_ruling_anchor.py`; read `research/R-CL313-ruling-anchor.md` §8 before trusting the note reader: two of its clauses were corrected on the labelled set, and 791's shape is a known miss |


*Dated addition, 2026-10-19 (append, not a table edit; F82 / CL-282 and CL-300, ledger addendum 811):* one pointer, per this file's rules, and a correction to the Cost section's fx rows.

| Question | Where the answer lives |
|---|---|
| **What does creation charge an unregistered NON-US equity, and is the fx crosses' USD 2.00 an add or a floor?** | `adaptive_apex/research/cell_cost.py` `derive_non_us_equity` (opt-in, the creation loop passes `derive_non_us=True`), reading `adaptive_apex/execution/cost_registry.py` `NON_US_EQUITY_TIERED`, which is data only: twelve exchanges, each with its IBKR tiered commission, its every-trade levies and its conditional taxes. It is grade-secondary and VERIFY, because IBKR's pages returned 403; LSE reads ISUS v3's measured tier. The FLOOR (commission plus levies) is a true lower bound. The charge adds each conditional tax with its condition named, then Roll-15m's 99% upper bound where identified, never below the old constant, else the larger of the fees and the constant. One currency conversion a leg is printed and NOT charged (R-CL282-2, provisional; CL-330). The fx crosses' USD 2.00 is a FLOOR from 2026-10-19: CHFSGD, CHFZAR and MXNZAR v3, a CORRECTION restated over v2's range, with `cost_registry.minimum_form` the one owner of that move. The gate is `scripts/mc_f82_non_us_equity_cost.py`. Read `research/R-F82-non-us-equity-cost.md` §5 before trusting a check there: design 1 was rejected by the pre-registered rule, and three of the gate's own checks were false and were found by running it |

*Dated addition, 2026-10-22 (append, not a table edit; F98's second row / CL-351, ledger addendum 847):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How is a series cache pair written so a kill or a busy reader cannot tear it, and how may standing-loop code read the cache?** | `adaptive_apex/data_vendors/market_data.py` `_publish` stages the CSV and its sidecar under `.pending` names and renames them in order (`adaptive_apex/runtime/durable_replace.py` `write_texts` with `if_refused="defer"`; the SIDECAR's pending is the commit record); a rename a reader still holds DEFERS, never writes in place, and the next door read (`_read_cached`) or any publish (`recover_pending`) finishes it. The door hashes the text it parses whenever the CSV is newer than its sidecar, and a disagreement is a MISS that refetches. Every deferral, recovery and mismatch is one row of the cache's publish-events file, a deferral naming the process that held the file (`durable_replace.holders`). **Read the cache only through the door or `durable_replace.open_shared` / `read_shared_text` / `read_shared_bytes`**: a plain `open`, `read_text` or `read_bytes` blocks the publish (one plain read of the largest cache file holds it 443 ms against a 311 ms budget), and `adaptive_apex/governance/cache_reader_census.py` fails the suite on a new one. The gate is `scripts/mc_cl351_cache_pair_journal.py`; read `research/R-CL351-cache-pair-journal.md` §3 before reading the CSV and the sidecar as one pair outside the door — that is fault CL-359 |

*Dated addition, 2026-10-22 (append, not a table edit; F100 / CL-342, ledger
addendum 849):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Where is the vault, and which vault did a run read: the live working copy or a saved one?** | `adaptive_apex/governance/vault_path.py` `vault_root()` is the ONE resolver: `AMOS_VAULT`, else the home default. A set-but-missing path, the retired `AMOS_VAULT_PATH`, or an `APEX_VAULT_ROOT` naming another folder REFUSES, and `tests/test_vault_path.py`'s census refuses a vault path or setting spelled by hand anywhere else. `committed_copy()` is a SAVED vault: a clone at one commit, in committed bytes. The hand-off close's HEAD rerun and the release gate in `tools/release.py` read through it (gate mode), while the shared tree's suite stays on the live vault so the F46 re-render guards still fire; `vault_mode()` says which vault a run read. The gate is `scripts/mc_f100_vault_readers.py`; read `research/R-F100-vault-readers.md` §9 before trusting a flip count: a single parallel run flips under load, so a flip counts only when it reproduces serially |

*Dated addition, 2026-10-23 (append, not a table edit; F22 fourth fold / CL-357, CL-358, CL-365, CL-366, ledger addendum 861):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How may a harness, test or gate run git, and how do I know it left the live repository alone?** | `adaptive_apex/governance/git_env.py` — every child git process takes `scrubbed()` (git's own test-harness rule: every `GIT_*` unset but the keep-list, discovery ceilinged), a scratch repository `scratch_env`, a pointed one `pointed` (which refuses the live git dir), and an estate COPY carries its OWN repository through `private_clone`, never the live `GIT_DIR`: an inherited `GIT_DIR` overrides `-C` and `cwd`, which is how fb81af0 committed onto the live branch. `tests/test_git_env_census.py` holds the census at zero. `adaptive_apex/governance/repo_watch.py` fingerprints the live repository around the suite, the benchmark, the blast and the release gate and records each run, REPORT-only (R-CL358-1): a SUSPECT row is a config change, a worktree set, a rewound or deleted ref, or a commit without the route's trailer. The benchmark and the blast may run again. The release gate reads UNGATED for a change no gate ran on and INCOMPLETE for a planned gate with no verdict, never a vacuous PASS (`adaptive_apex/governance/release_gates.py` `reading`). The gates are `scripts/mc_cl358_git_isolation.py` and `scripts/mc_cl365_366_release_reading.py`; read `research/R-CL358-git-isolation.md` §1.7 for what the census cannot see |

*Dated addition, 2026-10-23 (append, not a table edit; F107 / CL-372, CL-376,
CL-377, ledger addendum 866):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Which CODE wrote a health receipt — which commit or release, which uncommitted edits, and which writer?** | `adaptive_apex/governance/run_identity.py` — a separate per-run record beside the harness ledger, never a key on the row (ruled, addendum 859): each writing process records its identity once (HEAD or release, the blob id of every source file it LOADED, the files the named code does not carry, the writer, python and loaded distributions) and then CLAIMS each receipt by the byte offset `adaptive_apex/governance/locked_append.py` returns; the bytes of every uncommitted file are kept once per blob in the sources record beside it, so a night is reproducible, not only verifiable. Read it with `tools/receipt_code.py` (one run day with its on flag) or the nightly's CODE line. A row with no claim reads UNATTRIBUTED and is never guessed — every row before this fold, and every row a release built before it writes. The ledger reader (`adaptive_apex/health/ledger.py` `receipt_from_row`) reads a row whatever keys it carries and COUNTS the unknown ones; never put identity on the row. The gate is `scripts/mc_f107_code_identity.py`; read `research/R-F107-code-identity.md` §7 before trusting it: the gate was wrong about itself twice before it was right |

*Dated addition, 2026-10-23 (append, not a table edit; F104 / CL-368, option A
ruled in ledger addenda 863 and 864, built in addendum 877):* one pointer, per
this file's rules.

| Question | Where the answer lives |
|---|---|
| **Is the estate copied off its one disk, and what is refused before anything is published?** | `adaptive_apex/governance/backup.py` — `guard` refuses a push that is not a plain fast-forward of a declared ref to its declared URL, that adds a secret, or that a poisoned repository would make (a mass deletion in the range OR in any one commit, an identity the remote's history never carried, `core.worktree`): the per-commit and identity rules are what refuse the 2026-10-22 poisoning, which a net-tree rule passes; `copy_estate` writes a dated copy to D: (full-history bundles, the evidence branch inside, never pushed; the stores but the vendor cache; uncommitted work; never `.env`), verified from the destination before it is renamed into place, and `restore_drill` restores it. `scripts/run_backup.py` is the one run (the copy first, the push only with `--push`, the record always, under the governance data folder); `WATCH.backup` reads that record once the backup is installed. **The task, the deploy key and the first push and copy are Hussain's acts** — `scripts/register_backup_task.ps1` is written and not run. The gate is `scripts/mc_cl368_nightly_backup.py`; read `research/R-CL368-nightly-backup.md` §7 before changing a threshold or the retention |

*Dated addition, 2026-10-23 (append, not a table edit; F108 / CL-379, ledger
addendum 878):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What interpreter and packages does a release run on, what pins them, and has either moved?** | `adaptive_apex/governance/environment.py` — the TARGET interpreter's own account (version, sites, the `PYTHON*` site variables, every distribution in path order, shadowed copies named), recorded on the release stamp at build (`adaptive_apex/governance/release.py` `record_environment`, outside the manifest) and read by `environment_reading`; `requirements.lock` is the ONE source of versions — the installed closure of the declared names, GENERATED by `tools/environment.py` with `lock --write`, never hand-edited, applied by `-c` from `requirements.txt`, which carries names only. A plain adopt (`tools/release.py`) refuses an unrecorded environment, a moved interpreter or a moved LOCKED package (`--interim` names the act); drift outside the lock is named, never refused. `tools/environment.py` with `check` reads the lock and the current release now; with `census`, every third-party import no requirements file declares (the suite fails on one). The nightly asks `HC.release.environment` (`adaptive_apex/health/environment_pins.py`, shadow). **It detects; it does not prevent** — the interpreter is shared, so an install is seen at the next adopt or night (fault CL-385). Upgrade by building a RELEASE on the new environment, never by `pip install -U` under a running one. The gate is `scripts/mc_f108_environment_pins.py`; read `research/R-F108-environment-pins.md` §5 before planting into any interpreter — its first run wrote into the LIVE site folder |

*Dated addition, 2026-10-23 (append, not a table edit; F106 / CL-378, ledger
addendum 879):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **May a test write a live store, which tests check LIVE STATE rather than code, and how do I run the suite sealed?** | `adaptive_apex/governance/suite_store_guard.py` (armed by `conftest.py`, and by the release gate on BOTH sides through `suite_compare.run_compared`) refuses a test's write under `data/` or `artifacts/` under both spellings of a junction and fails the test even when the code swallowed the refusal; `data/health/` stays I02's. The polluters it holds by name are `tests/live_store_exemptions.json` — **shrink-only, each entry citing its fault** (CL-386, CL-333, CL-387, CL-389): a fix deletes its entries. `tests/live_state_tests.json` declares, by name, every test that reads live store content, with the store each reads; `AMOS_SUITE_LANE=hermetic` deselects them by name, `live` runs only them, unset runs everything as before (`adaptive_apex/governance/suite_lanes.py`). `tools/sealed_suite.py` runs one COMMIT in both lanes — the hermetic lane on the commit's own fixtures and its own live root, the live lane read-only on junctions onto live — and writes one record. **A new test that skips or fails only on live content belongs in the manifest; one that must write a store needs its own temporary root, not an exemption.** The gate is `scripts/mc_cl378_sealed_suite.py`; read `research/R-CL378-sealed-suite.md` §3.2 before trusting a write census: the first one was void and read zero |

*Dated correction, 2026-10-26 (append; session prod-18, the F106 pointer's
author):* the 2026-10-23 F106 pointer above said the live-state manifest
"declares" a COUNT of tests; that count is a bare count by this file's own
rule, it goes stale as the manifest moves, and
`tests/test_claude_md_makes_no_stale_claims.py` failed on it from the
pointer's commit (1b22dbb) — found by this session's pre-edit suite run and
reported by prod-2f the same day. It was re-spelled in place, not struck,
because that test reads struck text too: the manifest now "declares, by
name, every test that reads live store content". The claim did not change;
how many there are is answered by the manifest itself.

*Dated addition, 2026-10-26 (append, not a table edit; F109 / CL-367, option A
RULED in ledger addendum 874, built under ledger addendum 888,
session prod-c5):* one pointer, per this file's rules, and a change to how
`tools/release.py`'s `adopt` is invoked.

| Question | Where the answer lives |
|---|---|
| **Who may adopt or roll back the live code, on what authority, and was the gate verdict it stands on the one its build recorded?** | `adaptive_apex/governance/adopt_authority.py`, called by `tools/release.py`: `adopt --by` is the AUTHORITY, never a name — `ADD-N`, a ruling id the COMMITTED ledger records RULED or RATIFIED by Hussain, or an approving rulings ticket — and its addendum or ticket must NAME the release or its commit; `--session` is who typed it. `adopt` also refuses a stamp whose digest differs from the one `build` recorded on the release-acts chain (`data/governance/release_acts.jsonl`, the receipt chain's format on its own locked file, genesis first), and a release with no build record — rebuild it. `--interim` bypasses the gate's PASS and the environment pins, never the authority or the digest. `rollback` is break-glass: read, recorded, never refused. The nightly `HC.release.authority` (`adaptive_apex/health/release_authority.py`, shadow) names every act with no matching ruling and every place the state, the chain, the `current` junction and the stamps disagree, and anchors the chain head each night. **Detected, not prevented**: one account runs everything. The gate is `scripts/mc_f109_adopt_authority.py`; read `research/R-F109-adopt-authority.md` §4 before trusting a reading here — the first form of its forgery scenario would have hidden the gap it measures |

*Dated addition, 2026-10-26 (append, not a table edit; F15 / CL-46, CL-74,
CL-75, ledger addendum 892):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **When the sweep finds that HOLDING beats every timing rule, what happens to that premium — and what does a bucket's pass mean?** | `adaptive_apex/research/premium_stage.py`, the one seam the creation loop calls: each daily instrument's hold is screened ONCE, ever, on its DEVELOPMENT window, registered before the look (`adaptive_apex/research/hold_route.py`: PSR at 0, spot fx refused by R-F15-2), a nomination is one trial by route `hold-premium` judged on the holdout by BATCH-006's doors (ported from `legacy/`), and its row reaches the pass or failure ledger with `route` as a field. A bucket is read per asset class by `adaptive_apex/research/bucket_verdict.py` — a function of the member return matrix only, UNMEASURED below its declared domain, never "any member passes"; a single-name verdict nominates the member, a bucket-wide one the basket, which has NO paper route yet (fault CL-401). The coverage quota's look goes to the least-looked UNDECIDED member (`adaptive_apex/prospecting/presence.py` `choose_quota_member`). The gate is `scripts/mc_f15_premium_bucket_route.py`; read `research/R-F15-premium-and-bucket-route.md` §3 before trusting a decision there — its first pre-registration had no materiality standard and its gate once compared an arm with itself |

*Dated addition, 2026-10-26 (append, not a table edit; F02 / CL-396, CL-408,
ledger addendum 918):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What does a judged row's g4 figure rest on, and which held-book members does it leave out?** | `adaptive_apex/research/judge.py` — `G4Record` accounts EVERY member once (`measured_pairs` + `unmeasured_pairs` == `book_size`, refused otherwise); each unmeasured member is a `G4Unmeasured` with its cause from `UNMEASURED_CAUSES` (read from the data, never inferred); `unmeasured_weight_share` is the share of the book's WEIGHT the mean does not rest on, and `correlation_bounds` the no-assumption interval with each unmeasured member anywhere in [-1, 1] (not a confidence interval). Every writer persists it through `g4_persisted_fields`. **An intraday candidate reads every member `calendar`**: its bar keys share no date with the daily book (CL-409), and compounding it to the book's day is blocked on CL-410, because `scripts/measure_series_clock.py` finds FX and crypto series whose daily and intraday files disagree by one day. The gate is `scripts/mc_cl396_g4_accounting.py`; read `research/R-CL396-g4-accounting.md` before imputing an unmeasured member — the imputation won on the pre-registered worlds and carried a bias once tail and body decoupled |

*Dated addition, 2026-10-27 (append, not a table edit; F106 / CL-411 + CL-412, ledger addendum 925):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **A test fails in a worktree or a sealed run and passes in the live tree — is it the code or the environment around it?** | `tools/sealed_suite.py`: it runs one commit in two lanes and prints every hermetic failure by name, exiting 3. A hermetic failure is a code red, or a dependency outside the commit that `tests/live_state_tests.json` does not declare. The hermetic export carries the repository's history up to the commit (`adaptive_apex/governance/sealed_suite.py` `carry_history`). Its child processes guard the lane's stores (`adaptive_apex/governance/suite_store_guard.py` `ENV_LANE_ROOTS`) and never bind the package. What stays outside it is the charter sibling, the live stores and the committed vault. **A test that reads the live charter or a live store plants its own root or is declared; it is never left to fail a sealed run.** The paper engine's carried decisions are graded one by one by `adaptive_apex/testing/pending_carry.py`, against the guard's own rule on the series: a gap between tester cycles is never a gap between bars. Read `research/R-CL411-CL412-sealed-suite-residue.md` §6 before trusting a sealed reading: three of the runner's own failures were manufactured by the runner |

*Dated correction, 2026-10-27 (append; F02 / CL-409, ledger addendum 926,
session prod-49):* RETRACTED — two clauses of the 2026-10-26 F02 pointer
above, the one giving the cause every member of an intraday candidate reads
and the one saying its compounding waits on CL-410. Both were true when
written and neither holds any more; the rest of that pointer stands. An intraday
candidate is FOLDED onto each held-book member's own trading day at that
member's ruled close (never "the book's day": one day is not one window
across venues), a 4h/8h candidate is split exactly into hourly P&L first, and
a member the fold cannot place reads cause `clock` with its reason, never
`calendar`. The 2026-10-27 F14 pointer's correction stands with it.

| Question | Where the answer lives |
|---|---|
| **How does g4 pair an intraday or resampled candidate with a daily held book, and what does it hold rather than pair?** | `adaptive_apex/research/g4_clock.py` — Hayashi and Yoshida's overlap rule with one leg daily: each member date's window runs from its previous trading day's ruled close to its own (CL-410's reader supplies both), and the candidate's bars are summed into it; a date whose previous trading day is absent is HELD (a holiday and a dropped date look alike), a window boundary inside a bar is held, and a 4h/8h block is split into hourly P&L only where the rule's positions reproduce every block, else held. **Until CL-410's reader is importable every member reads `clock`, named** — the record is honest and the measurement waits. A DAILY candidate goes through the reader too once it imports (`daily_join_on`; `DAILY_JOIN_POLICY` reverts it in one word, R-CL409-1, provisional); g4 records and gates nothing. The gate is `scripts/mc_cl409_g4_intraday.py`; read `research/R-CL409-g4-intraday.md` before trusting a fold: the first cut at UTC midnight was wrong for FX and ASX by measurement, and two pre-registered criteria read false |

*Dated addition, 2026-10-28 (append, not a table edit; ARCH-06 §28 AMENDED to
v1.7 by Hussain, ledger addendum 932):* the version pin under **What governs**
above reads "ARCH-06 v1.6"; **it is v1.7 from this date** — the pin is a
deliberate governance act, which is why it is corrected here by dated note and
not rewritten. One pointer, per this file's rules, and a standing-rule
extension.

| Question | Where the answer lives |
|---|---|
| **Which commit may a release be built from, who promotes it, which tree may THIS session commit from, and what is refused versus only detected?** | ARCH-06 §28 [AMENDED v1.7] in the vault's architecture note for §28 — three lines (working, live-ready, current release), the promotion gate, promotion as bounded A3 with adoption reserved (F109), the session-start duty, the cadence, ONE SESSION ONE TREE (binding on the board, refusals by the commit and claim routes, detection by the nightly, removal through one tool, the migration of sessions handed before the ruling), and prevention BLOCKED on the second identity. The evidence is `research/R-GIT-MULTI-AGENT-AND-LIVE-PROMOTION.md` and `research/R-GIT-4-WORKTREE-SESSION-BINDING.md`; the ruling is addendum 932. The promotion tool, the board's tree field, the routes' refusals and the worktree tool are NOT YET BUILT: until they land the clause binds as a duty, and the assistant records the line and the tree on every hand |

**Standing rule, extended (ARCH-06 §28.F(iv), ruled 2026-10-28):** in this
estate, never remove a git worktree with the plain git command. It deletes
through any junction it finds, forced or not — measured in
`research/R-GIT-4-WORKTREE-SESSION-BINDING.md` §1.2, E6 — and a worktree of
this repository is removed only through the estate's one tool once it exists;
until then, unlink every junction first and say so in your addendum. A worktree
of this repository carries NO link onto the live stores: the same note's E1
measured a checkout in a junctioned worktree rewriting the live tree's tracked
files.

*Dated addition, 2026-10-28 (append, not a table edit; F14 / CL-410, ledger
addendum 945):* one pointer, per this file's rules. The F02 pointer's clause
that compounding waits on CL-410 was retracted under addendum 926; the reader
it waited on is this one.

| Question | Where the answer lives |
|---|---|
| **Which clock is a daily file on, in which period, and how are two series joined by date without pairing returns a day apart?** | `adaptive_apex/series/series_clock.py` — `reading_for` reads one verdict per calendar QUARTER (ALIGNED, OFFSET with its lag, MIXED, UNRELATED, UNMEASURED) against the series' own 1h bars compounded to its RULED close (`anchor_close_utc`: 17:00 New York for FX, the venue's session close, else the UTC day); `align` moves only confirmed offsets and returns every date it holds. **A clock is a period, not a symbol**: the crosses' vendor daily is stamped a day late from 2010Q4, EURUSD was 2020Q4-2022Q3, EURCHF changed back in 2026Q1. **A correlation consumer aligns RETURNS, never closes** — a held close breaks the chain — and an all-member intersection inherits every member's holds. No decision path reads it yet (CL-416, a ruling). The gate is `scripts/mc_cl410_series_clock.py`, RED on I4b alone at the reader's resolution; read `research/R-CL410-series-clock.md` §4 before trusting it — ten amendments, two of them false invariants of the gate's own |

*Dated addition, 2026-10-28 (append, not a table edit; F03 / CL-415, ledger
addendum 958):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Are a symbol's daily file and its own 1h file the SAME instrument, quarter by quarter, and which one does the venue support?** | `adaptive_apex/series/sibling_identity.py` — per calendar quarter, a class with no corporate actions (crypto, FX) is CONTRADICTED on a level gap above ln 3 (the estate's identity line, reused) or above 0.10 with the variance ratio of log(daily / 1h) above 10^(-1/4); any other class on the variance ratio alone, because an adjusted daily file's level gap is not evidence; the venue reference WITNESSES one file, or the pair is UNDETERMINED and both are held. Station 1 reads the series the loop JUDGES against its cached sibling, as the SHADOW check `sibling_identity`; the census is `tools/sibling_identity.py`. **A return correlation cannot decide identity**: a pegged coin reads unrelated and a co-moving impostor reads related. The gate is `scripts/mc_cl415_sibling_identity.py`, RED on its live criterion alone (one false alarm on a real equity, which also keeps the check in shadow); read `research/R-CL415-sibling-identity.md` §4 before changing the statistic — it was wrong twice and the cache, not the literature, said so |

*Dated addition, 2026-10-28 (append, not a table edit; F116 / CL-405, ledger
addendum 955):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Would the receipt chain take its next receipt, and who is told when it would not?** | `adaptive_apex/reporting/receipts.py` `append_readiness` — the append's OWN decision (`_plan_anchor`, which `_sync_anchor` executes) read without executing it, so it writes nothing, not even a lock file; never the `verify` posture word, which since CL-404's heal is wrong both ways (a VALID chain refuses when DIVERGED or below the evidence snapshot with no mirror; a TORN one the mirror completes is healed). `adaptive_apex/alerts/rules.py` `receipt_chain` pages P1 while it refuses (R-CL405-1, provisional), keyed on the cause and the chain's bytes, naming the operator act; the digest prints the chain's word daily; `tools/receipt_anchor.py` with `status` prints the same reading. **It is live only once a release carrying it is adopted**: every standing loop ran release r20261017-556c49d on 2026-10-28. The gate is `scripts/mc_cl405_receipt_chain_watch.py`; read `research/R-CL405-receipt-chain-watch.md` §4 before trusting a posture word as the refusal condition |

*Dated addition, 2026-10-28 (append, not a table edit; F119 / CL-426..429,
ledger addendum 964):* one pointer, per this file's rules, and it completes
the 2026-10-28 §28 pointer above, whose "NOT YET BUILT" sentence no longer
holds for the four builds it names.

| Question | Where the answer lives |
|---|---|
| **Which commit is fit to run, and how does a session in its own worktree land?** | the LIVE-READY line: `tools/promote.py` over `adaptive_apex/governance/promotion.py` moves the live-ready ref only by a fast-forward to a commit whose gate passed on its own bytes, with one row on the promotion chain and an immutable live-prefixed tag, and `tools/release.py` build refuses any other commit unless `--unpromoted` is recorded; the nightly attempts one promotion of the committed HEAD a day and reads the line as `HC.release.promotion` (`adaptive_apex/health/release_promotion.py`, shadow). ONE SESSION, ONE TREE: `adaptive_apex/governance/session_binding.py` binds a session to the tree its hand records (`tools/assignments.py` hand with `--tree`, `rebind`, `bind`), and `tools/safe_commit.py` and `tools/fold_claim.py` refuse any other tree, naming §28.F. A worktree is made, synced, moved and removed ONLY with `tools/worktree.py` (`adaptive_apex/governance/worktrees.py`); from a worktree the route lands onto the working line and refuses a path a peer changed since the tree's base, naming the peer. Read `research/R-F119-s28-release-flow.md` before trusting a landing from a worktree: git refuses a fast-forward over an unstaged file that already holds the landed bytes, so the route stages exactly the landed paths first |

*Dated correction, 2026-10-28, same day (append; session prod-2f, the F119
pointer's author):* the F119 pointer above first spelled the live-ready ref
and the tag prefix as backticked spans. The stale-claims checker reads every
backticked span with a slash as a path, and neither is a path in the tree: the
ref does not exist until the first promotion, and the prefix names tags, not a
folder. That made HEAD read red from the pointer's commit (20838572), reported
by amos-assistant. Both were re-spelled in place without backticks, not
struck, because the checker reads struck text too. Neither claim changed.

*Dated note, 2026-10-28 (append; F118 / CL-425, the suite half ruled in ledger
addendum 956, this note approved by Hussain in session, "yes"; session
prod-07):* the 2026-10-17 CL-244 pointer above says a named set of tests fails
only where there is no `.git`, and that the gate compares a release with the
last RELEASE. **Both still hold, and the comparison now runs inside the
commit's bytes, in a twin proven identical by manifest digest**:
`tools/release.py` builds a throwaway twin export of the same commit that
carries its history, runs the compared suite there, and reads INCOMPARABLE
unless the twin's manifest digest, with `.git` left out, equals the release
stamp's. The adoptable release itself still carries no `.git`: a test that
reads git is answered by the twin, never by the absence of a repository. The
pins are `tests/test_release_suite_twin.py`.

*Dated note, 2026-10-28 (append; F14 / CL-416, RULED by Hussain in ledger
addendum 967, built under addendum 972):* the 2026-10-28 CL-410 pointer above
says *"No decision path reads it yet (CL-416, a ruling)"*. **That clause is no
longer true**, and the rest of the pointer stands. Two decision paths now read
the reader's checked dates. `adaptive_apex/testing/capital_framework.py`
`instrument_risk` aligns each member's RETURNS and joins each PAIR on its own
dates, never the all-member intersection, and a pair below 60 returns carries
no entry, which `size_book` reads at 1.0. `adaptive_apex/series/seam_repair.py`
step 3 puts the cross and both legs on trading days, reading the cross's clock
with its seams' own returns left out. Both hold every quarter the reader has not
checked, so the sizer's correlations now rest on the years since each member's
1h file. `RISK_JOIN_POLICY` and `FX_JOIN_POLICY` revert either path in one word.
**Measured, not argued:** `size_book` floors correlations at zero, so the
crosses' negative readings do not raise their weights; through the reader those
weights fall slightly. The gate is `scripts/mc_cl416_clock_joins.py`. Read
`research/R-CL416-clock-joins.md` §4 before trusting a seam repair: the first
form of the step-3 reading could repair no seam at all, because a seam empties
its own quarter's clock.

*Dated addition, 2026-10-28 (append, not a table edit; F121 / CL-446, CL-447,
CL-448, ledger addendum 980):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What do the estate's hooks show a session, what do they refuse, and what follows a refused act?** | `.claude/settings.json` wires two Claude Code hooks (confirmed by Hussain at prod-2f's terminal). `tools/hooks/session_start.py` (R-LAW-1) prints, at startup, resume and compaction, the session's binding and open hands from the board, each standing rule's own first sentence and the section 28 [AMENDED v1.7] block, verbatim, and names what it could not read. `tools/hooks/pre_tool_use.py` over `adaptive_apex/governance/shell_law.py` (R-LAW-2) reads every Bash and PowerShell command's TEXT for the standing rules' forbidden forms and records each as one row of the governance data folder's shell refusal record, with the session and the tree and never the whole command; it is REPORT-ONLY until `shell_law.ENFORCE_FROM`, then blocks with the clause. `adaptive_apex/governance/sanction_ladder.py` (R-LAW-4) reads REFUSED rows only: rung 1 stops new claims until the session's addendum carries a REFUSAL EXPLAINED line for each, rung 2 stops new hands, and only a Hussain ruling's SANCTION REVERSED line removes a row. `tools/agent_law.py` lists the record for the report-only week's adjudication and reads what the session-start hook presented. **The hook sees the command text, not the program**: a script that runs git itself evades it, so the nightly and the sandbox stay the backstop, and the hooks sit in a file a session can edit until R-LAW-3's managed file exists. The gate is `scripts/mc_f121_agent_law.py`; read `research/R-F121-agent-law-hooks.md` before trusting a match — the first replay over the project's transcripts read four classes of ordinary command as forbidden |

*Dated addition, 2026-11-02 (append, not a table edit; F16 / CL-480, RULED by
Hussain in ledger addenda 1021 and 1023, built under addendum 1025, session
prod-e0):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Has the vendor restated a series a HELD strategy is being paper-tested on, and does its forward record still stand?** | `adaptive_apex/testing/holder_restatement.py` — each paper step records the value it FIRST consumed for every forward bar, with R-TB-4's trusted flag at that moment, in the consumed-bars record under the tester data folder (written by `scripts/t1_paper_run.py`, never rewritten); each tester cycle reads every holder leg against today's cache in shadow (`scripts/loop_tester.py`, the cycle row's `holder_restatement` key, and the readings record beside the consumed one, written only when a reading changes): INTACT, RESTATED_REPRODUCED (a re-scale the returns reproduce within the prints' rounding), DIVERGED with its cause (an incomplete bar at consumption, or a restatement), or UNMEASURED; every recorded T0 signal is re-checked, not only T0's 30. **A restated holder is never re-judged (R-CL480-1) and the reading decides nothing**; a holder judged before F29 is anchored to the oldest admissible vintage record, its basis named (R-CL480-2). Whether T0's own verdict should cover every signal is CL-490, a ruling. The gate is `scripts/mc_f16_holder_restatement.py`; read `research/R-F16-holder-restatement.md` before trusting a DIVERGED: until CL-482 lands, most 24/7 and fx divergences are the tester consuming a bar still being written |

*Dated addition, 2026-11-02 (append, not a table edit; F01 / CL-476, RULED
by Hussain in ledger addendum 1019, built under addendum 1022, session
prod-f7):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **At what price does the creation judge score a decision, and what did a judged row stand on?** | `adaptive_apex/research/fill_convention.py` — `plan_fills` prices each decision BAR BY BAR at its venue's fill (a session venue: the next open; a continuous one: the close plus the delay `adaptive_apex/runtime/execution_delay.py` BOUNDS, from the 1h file at the series-clock close) and at the next close wherever the series cannot, each fallback named; `earned` is the one per-bar formula, DATED BY THE MARKET BAR so every date join still pairs one market day. The loop builds the plan in `scripts/loop_background.py` `_judge_fill_plan` and hands it to `judge_survivor` and `cross_rule_pool`; `scripts/run_specifications.py` `single_returns` and `trades_for` take it, and without it they are the same close (the screen and the pilot, by design). Every new judged row carries `fill_convention`: the plan, its counts and reasons, and the gap to the paper twin's next close (T-R1, unchanged), gating nothing. **Until the order journal bounds both delay legs, every FX and crypto judgement is a next-close judgement**, which passes no fast-reversion edge. The gate is `scripts/mc_cl476_fill_convention.py`; read `research/R-CL476-fill-convention.md` §13 before trusting a check here — the telescope identity is not a causality check, and running it showed that |

*Dated addition, 2026-11-03 (append, not a table edit; F10 / CL-456 + CL-491, ledger addendum 1036):* two pointers, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Has the kappa store moved away from the declared Kraken walk charge, and is the re-run under addendum 953 DUE?** | `adaptive_apex/execution/kappa_estimate.py` `walk_charge_drift`, printed nightly as the KAPPA DRIFT clause of the COST DRIFT line: RE-RUN DUE exactly when a declared pair's floor crosses one of the gate's registered worlds (read from `scripts/mc_cl216_cost_notional_basis.py`'s own `KAPPAS`, never copied), MOVED IN BRACKET when it cannot have changed the rule's reading. **It records and never blocks, by ruling 988**: a crossing means the deliberate re-run is due, never that the tier changed. Read `tests/test_cl456_walk_drift.py` `test_the_rule_reads_the_floor_only_through_its_bracket` before trusting the bracket |
| **Did a condition the notifier saw on its first run ever reach Hussain?** | `adaptive_apex/alerts/queue.py`: a first-run `baseline` is SHELVED for 24 h, then released once, oldest first, inside a budget of fewer than 10 sends in 10 minutes, deferred in quiet hours. Before 2026-11-03 a baseline was held for as long as it stood, and seven conditions waited a month unsent. The digest (`adaptive_apex/alerts/rules.py` `digest`) names every condition still shelved and the open cost registration needs. The gate is `scripts/mc_cl491_baseline_reach.py`; read `research/R-CL456-CL491-drift-and-reach.md` §8 before trusting an invariant there, because two of the gate's own read the constants its plants patch |

*Dated addition, 2026-11-04 (append, not a table edit; F16 / CL-523 and CL-525, ledger addendum 1067):* one pointer, per this file's rules, and a correction of my own.

| Question | Where the answer lives |
|---|---|
| **How long after its decision does a paper fill happen, and which bar did the decision read?** | `adaptive_apex/testing/t1_paper.py`: a sub-day step is handed a `FillDelay` (the judge's own delay through `adaptive_apex/research/fill_convention.py` `decision_delay_s`: measured, else R-CL517-2's bound) and fills at the first close of its own series at or after the decision's close plus it, which is the next close wherever the bar is longer than the delay; a daily step is unchanged. Orders waiting for their bar sit in the state row's `pending_orders`, and `pending` stays None on that path. Every trade row names `decision_bar`. **On a trade row `decided_on` is the FILL bar**, and every reader of one reads it so. Later is not always worse: the ruled ground is accuracy (R-CL521-2, addendum 1064), and an edge that runs against the signal for its first hour reads the delayed twin above live. A decision whose delay runs past its session's close is held (R-CL521-3, addendum 1065): an entry is recorded in `unfillable` and not taken, and an exit carries overnight to the next session's open plus the delay. The gate is `scripts/mc_cl523_twin_delay.py`; read `research/R-CL523-CL525-twin-delay.md` §8 before trusting a check there, because its first share clause had no noise test |

*Dated correction, 2026-11-04, same day (session prod-49):* the 2026-11-03 drift-watch pointer above says the watch reads the gate's `KAPPAS` "never copied". That has been false since CL-506's fix (851852b6): the worlds are a frozen copy, `REGISTERED_BREAK_WORLDS` in `adaptive_apex/execution/kappa_estimate.py`, held equal to the gate's literal by a test, because a script path in a loop-reached module pulled every gate into the loops' closure. The rest of that pointer stands.

*Dated note, 2026-11-04, same day (append; CL-545, a dated note under ledger addendum 1067):* the 2026-10-07 forward-exposure pointer's question gains one answer. **A PERIOD's word is `adaptive_apex/testing/forward_exposure.py` `period_word`, read across its cycles: a period that saw a bar was exposed, whatever later cycles read.** `one_per_period` keeps the last row for the score, and `latest_exposure` answers what the state is NOW; never read one for the other. The gate is `scripts/mc_cl545_period_word.py`.

*Dated addition, 2026-11-04 (append, not a table edit — the Cost section's schedule table is now thirteen rows short, counting on from the 2026-10-16 note's eight; F128 / CL-504, R-CL504-1 option B, ledger addendum 1077):* `build_default_registry()` additionally carries **MCK.US, PSO.US, ABBN.SW, DPLM.LSE and 009150.KO at ibkr, each version 1, effective 2026-11-04 → open**, registered so T2 can price the five creation strategies it refused. All five are interim, UNMEASURED and PROVISIONAL pending Hussain's confirm, and **every spread point is a one-sided 99% upper bound, not a measurement**: Roll on 15-minute closes is UNIDENTIFIED on each. Its coverage falls under positive 15-minute momentum, which our own series cannot exclude at +0.02; each row states the size of the miss. **`CostSchedule.sell_transaction_tax_bps` is the seller's tax** (Korea's), charged on the sale beside the buyer's; the US sell-only levy cannot carry one on a minimum-form row. None of this is live until a release carrying it is adopted. Read the registry, never this file's words for a figure; pins: `tests/test_cost_registry_cl504.py`; the gate is `scripts/mc_cl504_bound_coverage.py`; read `research/R-CL504-unpriced-t2-registrations.md` §4 before trusting either floor, because its first run read RED.

*Dated addition, 2026-11-04 (append, not a table edit; F17 / CL-07, CL-50, CL-555, ledger addendum 1078):* two pointers, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **How many tries is a creation score deflated against, and why is the bar so much higher than 2?** | `adaptive_apex/research/pool_deflation.py` `read_pool`: the programme's count from the KC4 pool (each sweep cell's largest measured K, hold screens, screen keys beyond the sweep), monotonic, a re-judgement adding nothing, with `variance_at` setting the variance at the holdout's own length. A row without `g2_scope` was written at cell scope, and the two are not one scale. **Never cluster the whole registry with ONC**: on real cells it read 29 of 60, 48 of 150, then 6 of 300. The gate is `scripts/mc_cl07_pool_deflation.py`; read `research/R-F17-creation-feedback-circuit.md` section 4 before changing the variance: a plain pool variance ranked lucky short holdouts above real edges |
| **Where does the next spawn's family setting come from, and can a failure change it?** | `adaptive_apex/research/family_convention.py` `convention`: version 1 is `GRIDS`, read and not copied, and a later version exists only in `config/family_conventions.yaml` naming Hussain's ruling (R-CL50-1, addendum 1075). `step` checks one family a sweep, yearly and early on a whole-family fade, on a rolling five years, marks a proposal only at t >= 3.0 over years, and **writes no convention**; `adaptive_apex/alerts/rules.py` `convention_proposals` pages until he answers. Re-fitting on recent results measured WORSE than the book (t -2.53 over 275 family-years), which is why nothing applies by itself. The gate is `scripts/mc_cl50_convention_circuit.py` |

*Dated addition, 2026-11-04 (append, not a table edit; F129 / CL-514, CL-539, CL-540, ledger addenda 1069 and 1076):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **What does Telegram tell Hussain, in what words, and when does a stopped loop page him?** | `adaptive_apex/alerts/activity.py` is the activity section: one line per record in its `SOURCES`, counts and the estate's words only under content rule 3, each dated by its own record, ABSENT or UNREAD by name; the digest's second message and the bot's activity command. `adaptive_apex/alerts/wording.py` is the phone copy of every alert, what happened, what it means, what is his: a new rule owes an entry in `WORDED` or the suite fails. `rules.daemon_persistence` holds a daemon page until a loop has read down past `DAEMON_PAGE_AFTER_S`; one back sooner is a count in the digest. `scripts/daemon_manager.py` separates a failed process read (`UNREAD`) from a gone process, and never kills a process its pid record names. The gates are `scripts/mc_f129_activity_feed.py` and `scripts/mc_cl540_daemon_pages.py`; read `research/R-CL539-CL540-what-reaches-the-phone.md` section 2 before trusting a cause for the ghost kills: none is established |

*Dated correction, 2026-11-04, same day (session prod-18, the pointer's author):* the pointer above first spelled the bot's command as a backticked span, which the stale-claims checker reads as a path, so HEAD read red from 7d6e6dfd. Re-spelled in place without backticks, not struck, because the checker reads struck text too. The claim did not change.

*Dated addition, 2026-11-04 (append, not a table edit; F139 / CL-554, Hussain's word in the assistant session, ledger addendum 1079):* one pointer, per this file's rules, and a correction to **How work proceeds** above. Its steps 3 and 5 ask for the full suite after each file and at the end of a milestone; **for a build under `FIX_DRILL.md`, what is owed is now the closure set, and the nightly promotion is the one full-suite proof.** Step 18 of the drill governs. Reporting collected alongside passed is unchanged.

| Question | Where the answer lives |
|---|---|
| **Which tests does my change owe, where does the suite's time go, and what may a close skip?** | `tools/suite_time.py`: `select --base <your base> --run` runs the closure set of `adaptive_apex/governance/test_select.py` (the import closure, with relative imports and files a test names in a string; a change to the harness selects the whole suite, correctly), and `slow` reads `adaptive_apex/governance/test_durations.py`'s store. The close reads the same selector with the old regex still additive, runs under xdist and confirms a red serially. `adaptive_apex/governance/gate_verdicts.py` lets a close read a gate's GREEN from the record, never a RED and never a gate declaring live state. **The recall behind this is 0.95 on a co-change proxy, because the nightly has supplied no event yet**: read `research/R-CL554-suite-time-build.md` §3 and §4 before relying on a selected run, because the replay could not see the hole the dynamic sample found. The gate is `scripts/mc_cl554_suite_time.py`. The gate selector still misses relative imports: fault CL-560, Hussain's |

*Dated addition, 2026-11-04 (append, not a table edit; F118 second hand, ledger addendum 1080):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Why did a promotion attempt fail, gate by gate, and may I re-run a gate to find out?** | the chain row's `mc.runs` in `data/governance/promotion_acts.jsonl` (`adaptive_apex/governance/promotion.py` `gate_record`): each non-GREEN gate's verdict kind, exit, seconds, budget and output tail, the STATE reading and the history carry. A gate spends real money only under its own required flag (`scripts/mc_ask_dialogue.py`), so a bare run is safe. **Read a gate's whole output before believing its row**: on 2026-11-04 most stated causes had moved a layer deeper than their rows, and one RED was pytest listing the temp folder with no test run at all. A gate whose oracle judged one text reads that text at a pinned commit and LISTS what moved since (CL-460's shape). A close waiting for a slot prints who holds it, and a close prints one line per finished gate. Read `research/R-F118-gate-clearing.md` before trusting a budget here: one was measured on a run that tested nothing |

*Dated addition, 2026-11-06 (append, not a table edit; F140 / CL-572, CL-573, ledger addendum of this date):* one pointer, per this file's rules, and a correction to addendum 937's running of both sides, on Hussain's word at the terminal.

| Question | Where the answer lives |
|---|---|
| **How does a session close a cluster without holding the close, and what does a close spend?** | `tools/close_queue.py` `submit` over `adaptive_apex/governance/close_queue.py`: the owner's submit is the close, refused by name if the cheap checks already fail; a detached runner that exits when idle runs `tools/handoff_check.py` with its close flag, two at a time, and reads each verdict from the close's own output, so a kill loses nothing but the run; `report` is what amos-assistant relays, and a red goes back to the owner. Check G (`adaptive_apex/governance/handoff_check.py`) now reads this cluster's commits (`own_commits`, set aside only where another close answers for them), runs the base only for gates failing at the head (`BASE_RUNS`, one word reverts it), keeps each gate's record as it ends, and reads the head pinned at submission. **Two gate slots are the constraint: read `research/R-F140-close-cost.md` section 5 before adding closes at once or quoting a wait.** The gate is `scripts/mc_cl572_close_queue.py` |

*Dated addition, 2026-11-06 (append, not a table edit; F04 / CL-570, CL-571, ledger addendum 1092):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **May a rule read a bar's open, high and low, on which markets, and on what price scale?** | `adaptive_apex/series/range_input.py` `bar_range(s, i, p)`: bar `i` only, on the series' own scale, or None with a named reason (`explain`, `coverage`), and None means no signal, never yesterday's value, which is why this is not a `load_aux` column. Crypto reads the Binance companions only (R-CL570-1); listed equities read finished daily bars carried by the day's close ratio (R-CL571-1), and an adjusted close against a raw range moves entries by 77% to 330%. FX, volume and intraday equity stay refused; an OTC name or an unknown venue is refused from the record `scripts/fetch_us_listing_venues.py` writes. **Nothing reads it yet: `RANGE_FAMILIES` in `adaptive_apex/research/family_scope.py` is empty by ruling, and each range family owes its own dated admission.** The gate is `scripts/mc_cl570_range_input.py`; read `research/R-CL570-CL571-range-input.md` sections 6 and 7 before changing a guard: its causality check first read GREEN against its own leak |

*Dated correction, 2026-11-06 (append, not a table edit; F141 / CL-575, R-CL575-1, ledger addendum 1089; approved by Hussain at this terminal, "yes"):* the map's row *"How do I run the library backtest?"* no longer has an answer. **The library is retired, and no work starts from it**: `scripts/run_specifications.py` `main` and the library's other runners refuse by name, while its rules, grids and helpers stay live because the creation loop hunts them. One pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **Where do the retired library's earlier looks stay counted, and what happens if that record is lost?** | `adaptive_apex/research/library_retired.py` over `data/specifications/library_looks_frozen_2026-11-06.json`, read by `family_scope.prior_library_looks`: every family's looks, so a family admitted later keeps its count. A lost or altered record RAISES, the F04 families are withheld, and it never reads as no looks. The gate is `scripts/mc_cl575_library_looks.py`. **The specification file and the workbook move to the legend folder only after a release carrying this reader is adopted**: an older release reads the file through the data junction and reads a missing file as zero looks. Read `research/R-CL575-library-retired.md` before moving either |

*Dated note, 2026-11-06, same day (append; F140, a dated note under ledger addendum 984):* the F140 pointer above says two gate slots are the constraint. **There are now four, on Hussain's word; they are still the constraint**, and each run holds at most two. Read `research/R-F140-close-cost.md` section 8.

*Dated addition, 2026-11-10 (append, not a table edit; F140 / CL-599 and CL-598, ledger addenda 1105 to 1109; approved by Hussain at this terminal, "for both"; ruling recorded in ledger addendum 1110):* one pointer, per this file's rules.

| Question | Where the answer lives |
|---|---|
| **I submitted a close and cleared — how does the result come back, and is a red mine?** | the session-start hook prints the route to every engineering session (`close_queue.ENGINEERING_ROUTE` in `adaptive_apex/governance/close_queue.py`) and tells the assistant whether a finish notice is armed; `FIX_DRILL.md`'s 2026-11-10 addition carries it as steps. A close runs in a clean worktree at the commit pinned at submission, never in the shared tree. The finish notice is the `wait` command of `tools/close_queue.py`, run by the assistant in the background: it costs nothing while it waits and its exit wakes the assistant, who relays the result and acks it. Every red carries a cause from `adaptive_apex/governance/red_cause.py` (pure; its probe is `adaptive_apex/governance/red_cause_probe.py`, imported only by the close): OWN (yours), PEER (another session's commit, named, with a drafted exact-node fault row), ENV or UNKNOWN, located by bisection over the code AND vault history. **A cause never changes a verdict**: only an exact-node fault row excuses a red (R-F91-7). A NOT CLOSED close unrelayed for an hour pages (`close_results` in `adaptive_apex/alerts/rules.py`). The gate is `scripts/mc_cl599_close_results.py`; read `research/R-CL599-close-results-reach.md` section 4 before trusting a label at a high flake rate, and know that a red the close's own linked layout creates reads UNKNOWN, not ENV (CL-610) |
