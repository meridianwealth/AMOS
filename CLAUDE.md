# Adaptive Apex → AMOS — Claude Code orientation

**Sharia-screened** crypto trading system being brought up to the ARCH-06 v1.7
architecture. *Screened*, not *compliant* — see S13.

This file carries **rules, one index, and the one section of earned state** (Cost).
Each rule is one numbered line; its *why* and its dated history are in
`CLAUDE_DETAIL.md` (the core of this file as it stood before the F164
restructure, verbatim). Every pointer table and every dated note that corrects
one is in `POINTERS.md`, verbatim and append-only; ask it with
`py -3.14 tools/where.py <words or a path>`, or the `where` skill. A row is
always served with the later notes that correct it.

*Dated note, 2026-11-12 (F164 / CL-679 step 1, RULED by Hussain, ledger note 0d3eed58: "yes. for accuracy as long as it was the same it is a win because our token usage would be 7x less per session call"):* this file was SPLIT, not rewritten. The text this file carried until then is kept WHOLE in two files: everything before its first dated pointer table is `CLAUDE_DETAIL.md`, and everything from that table on is `POINTERS.md`. Concatenated, they equal this file at commit eec2d6de byte for byte (sha256 e0f1b8c1d28d8ee8), proven by `tools/claude_md_split.py check` and pinned by `tests/test_f164_cutover.py`. The 2026-08-05 note's "This was the last wholesale rewrite" stands in `CLAUDE_DETAIL.md`; this split is a governed exception to it, by his ruling. Every rule of the old text is carried below, checked by `tests/test_claude_md_rule_mapping.py`.

**This file is append-only.** Correct it by striking the wrong text, leaving it
struck, and appending a dated note saying what was checked and how (S6).
`tests/test_claude_md_makes_no_stale_claims.py` reads this file AND
`POINTERS.md`; `tests/test_claude_md_rule_mapping.py` proves every rule of the
old text is carried here.

---

## G — What governs

- **G1** ARCH-06 **v1.7** (§28 amended by Hussain, ledger addendum 932). Where
  the code and the architecture disagree, the code changes. Where the
  architecture is silent, existing behaviour stands. A version bump is a
  deliberate governance act, corrected only by dated note.
- **G2** Bare `§NN` always means ARCH-06. The two reconstructed standards cite
  their own sections as **ACS-§NN** and **SAS-§NN**, never bare `§NN`
  (addendum 250); legacy `v2.1 sNN` tokens resolve via the ACS concordance,
  pinned by `tests/test_standards_reconstruction.py`.
- **G3** The governing health-checker file is `amos_health_checker_v10.yaml`;
  its build MD is DERIVED via `tools/gen_health_build_md.py`, never hand-edited.
  The goal contract is RATIFIED at v5 (addendum 262).

## Standing rules

- **S1** Never regress a passing test. Breaking one stops the milestone — fix or
  revert before continuing. Never ship a known regression "to fix later."
- **S2** A pass count cannot detect a deleted test. Report tests collected
  alongside tests passed, always, and record both before and after any edit to
  a test file. Never edit a test file by range or span replacement — edit by
  function identity.
- **S3** CHECK WHAT EXISTS BEFORE YOU BUILD. Run `tools/capability_inventory.py`
  with `--check <term>` first, every time. It scans `adaptive_apex/`, `scripts/`
  and `tools/`: a library module says a capability exists; a script says how it
  is INVOKED, with what inputs, and what it writes. Why: on 2026-08-25 one
  session built four things that already existed, among them a regime
  estimator twelve days after SVC-024 had shipped one.
- **S4 Before claiming anything is MISSING or NOT RUNNING:** the inventory with
  `--check`, then Glob across `adaptive_apex/`, `scripts/` and the data dirs by
  newest mtime. An absence claim without the search on record is not ready to be
  said.
- **S5** A self-declared placeholder is a SEAM, not an absence.
  `PlaceholderEstimator` says of itself *"not fitted, not calibrated, not an
  HMM"* — that module is where the implementation goes, not something to route
  around. The inventory flags these.
- **S6** `artifacts/`, `MILESTONE_LEDGER.md`, `STRATEGY_HISTORY.md` and this file are
  append-only, and so are `CLAUDE_DETAIL.md` and `POINTERS.md`. Correct in place, never
  rewrite wholesale: strike the wrong text, leave it struck, append a dated note
  saying what was checked and how. **Mark retractions unambiguously** — strike
  them, or wrap them in a dated parenthetical; a retraction that merely quotes
  the wrong claim reads as the claim itself.
- **S7** Never touch `legend/`. Archived, verified dead, not a reference.
- **S8 Determinism:** never read the wall clock inside a decision path — thread
  it as a parameter. Never introduce unseeded randomness.
- **S9** No strategy work that outruns its own evidence.
- **S10** Governance decisions aren't yours. Where the plan flags something as an
  operator or governance call, implement the stated default, mark it provisional
  in the report, and surface it — don't resolve it and move on. **A blank ruling
  bracket means HALT.** A stated default does not override a blank bracket.
- **S11** Never log credentials.
- **S12** The vault is reference. This repo is code and evidence. Never write the
  ledger, strategy history or artifacts into the vault — duplicating a source of
  truth is the exact defect (R-002) this programme exists to fix.
- **S13** Sharia eligibility status — read the ledger first. AMOS is
  **Sharia-screened**, not Sharia-compliant; asserting "compliant" to anyone
  outside engineering is what G1-CERT gates
  (`adaptive_apex/compliance/g1_cert.py`). Before consulting or asserting
  anything about Sharia status: (a) read the `MILESTONE_LEDGER.md` governance
  addendum for the screened/compliant claim split; (b) treat vault notes as
  narrative and sourcing detail, **not** as the record of whether a decision is
  ratified — the dated, git-tracked ledger entry is that record; (c) never treat
  an unsigned draft as governing, in the vault or in chat, however complete it
  reads. "ARCH-06 amendment §8, ratified 2026-07-30" means **§8 of the
  screened/compliant AMENDMENT DOCUMENT**
  (`03-decisions/ARCH06-Amendment-Sharia-Screened-Compliant-Split.md`), never
  ARCH-06's own §8. Compliance is governed by §6, §11, §12, §29, §43-G1 +
  G1-CERT and §46.8.
- **S14** Never edit `meridian-reference/` in place, and never import from it.
  Porting adapts code into `adaptive_apex/`.
- **S15** Before treating a document claim as fact about the code, check the
  code. Several pack documents describe a *target* state, not the current one.
**Standing rule, extended (CL-167, ruled 2026-10-12):** in this tree, never
run `git stash --all`, `git clean -x` (or `-X`), or ANY checkout, switch,
reset, restore or revert that brings in a tree from before the live stores
left git. They are not refused by git and cannot be: the first two DELETE an
ignored store, and the rest REWIND it silently, because git *"Silently
overwrite[s] ignored files when switching branches. This is the default
behavior"* (git-checkout documentation). Compare with an older commit
through `git show <commit>:<path>` into the scratchpad, or a throwaway
worktree, exactly as before.

**Standing rule, extended (ARCH-06 §28.F(iv), ruled 2026-10-28):** in this
estate, never remove a git worktree with the plain git command. It deletes
through any junction it finds, forced or not — measured in
`research/R-GIT-4-WORKTREE-SESSION-BINDING.md` §1.2, E6 — and a worktree of
this repository is removed only through the estate's one tool once it exists;
until then, unlink every junction first and say so in your addendum. A worktree
of this repository carries NO link onto the live stores: the same note's E1
measured a checkout in a junctioned worktree rewriting the live tree's tracked
files.

- **S16-S17** are the two standing-rule extensions above, carried as ruled. A
  worktree of this repository is made, synced, moved and removed ONLY with
  `tools/worktree.py`.
- **S18 ONE SESSION, ONE TREE (ARCH-06 §28.F):** commit and claim only from the
  tree your hand records; `tools/safe_commit.py` and `tools/fold_claim.py`
  refuse any other.
**Standing instruction (CL-244):** never run `ensure`, `start` or `restart` from
the working tree once a release is current — it refuses, by design; build a
release from a COMMIT (`tools/release.py` with `build`), `verify` it, `adopt` it, and
the release's own `ensure` does the rest. The cutover of the scheduled task
"AMOS Loop Manager" onto `releases\current` is Hussain's GO (R-CL244-10).

- **S20** Any question of the form "what references X", "what cites §N", "is §N
  used", "what depends on X", or "is X an orphan" MUST be answered by
  `python tools/sectiongraph.py "$HOME/Documents/AMOS-vault" backlinks <N>`
  (Git Bash, forward slashes) — never from Grep, Read, or the Obsidian link
  graph. If the tool errors, say so and stop; do not fall back to Grep silently.
  The wikilink graph is not the dependency graph. §43 resolves to
  S43-governance-gates (canonical).

**R1-R4 are Hussain's ruled rules, verbatim (carry into every handover).**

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

**Every correction to the Cost section after its 2026-08-05 rewrite is a dated note in `POINTERS.md`** (the fx crosses' v2 and v3, ISUS v2 and v3, the US equities, XRP-USD, the F12 and CL-504 registrations, the restated-past rule). Read `adaptive_apex/execution/cost_registry.py`, never this file's figures: a break-test once copied superseded figures from here and raised a false alarm.

## W — How work proceeds

- **W1** One milestone at a time. Stop and report after each. The full protocol
  and the verification report template are in vault `05-build/milestone-plan.md`
  under "How this plan is executed".
- **W2** A build, a handed cluster or a register row starts by invoking the
  `/build-method` skill, and again after a compaction or restart mid-build; the
  drill is `FIX_DRILL.md`, its step 18 governs what a build owes.
- **W3** Re-read the milestone's spec from the plan — don't work from memory.
  Run `python -m pytest tests/ -q` and record collected and passed. For a build
  under `FIX_DRILL.md` what is owed is the closure set
  (`tools/suite_time.py select --base <your base> --run`), not the full suite;
  the nightly promotion is the one full-suite proof (F139 / CL-554, addendum
  1079). Reporting collected alongside passed is unchanged.
- **W4** Commit ONLY through `tools/safe_commit.py` with `--session`, having
  claimed at build start with `tools/fold_claim.py`; never a plain `git commit`.
- **W5** Log a fault ONLY through the door, `tools/log_fault.py` (`--draft`,
  then `--write`); never pick a fault id by hand.
- **W6** Every build hands off to the assistant (addendum 733): one report to
  amos-assistant with LANDED, FOR HUSSAIN — RULINGS, FOR HUSSAIN —
  PROVISIONALS, STILL OPEN IN THIS CLUSTER and SUITE, each `none` when empty. A
  build is not done until that report is sent and the cluster board shows it
  done. Every ask of Hussain goes to amos-assistant, never to his terminal
  (addendum 1134); by addendum 718 a self-resolved provisional goes to it with its
  recommendation and its break-test.
- **W7** To close a cluster, last, `py -3.14 tools/close_queue.py submit
  <cluster> --session <name>`; it returns at once, and the assistant relays the
  result.
- **W8** Resuming a session: run the suite, report collected and passed, read
  any open rulings tickets (`tools/rulings_tickets.py`), then read
  `MILESTONE_LEDGER.md` bottom-up for the last `READY FOR NEXT MILESTONE` entry.
  If the last entry is `BLOCKED`, resolve it with me before writing code.

## M — Model selection

- **M1** Sonnet 5: M0, M1, M2, M3, M5, M7, M8, M10, M12 — mechanical, fully
  specified. Opus 5: M4, M6, M9, M11, M13, M14 — architectural judgment or gate
  scoring. Switch at milestone boundaries only.

## I — Index: where things live

The map below is carried verbatim. Every other pointer is in `POINTERS.md`;
`tools/where.py` returns the row with its corrections. The lines after the map
are the pointers sessions use most (measured, `research/R-F164-pointer-use.md`
section 8), one line each; the full row is one lookup away.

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


Rows a test pins in this file (kept whole in `POINTERS.md`):

- Would the health checker catch the NEXT fault of each kind the fault log names? → `scripts/run_health_benchmark.py` over `adaptive_apex/health/benchmark.py`
- Is anything FROZEN right now, and why? → `adaptive_apex/health/freeze_board.py`

The pointers sessions use most (measured):

- Which runner is CURRENT for each loop, and is it alive? → `scripts/loop_background.py`
- Before claiming anything is MISSING or NOT RUNNING → `tools/capability_inventory.py`
- Is the estate healthy right now, one touch? → `scripts/run_full_assurance.py`
- How do instruments enter the universe now? → `adaptive_apex/prospecting/catalogue_discovery.py`
- Is each loop FILLING its ledgers, learning from its OWN ledger, and learning from the OTHER loops' — tonight? → `adaptive_apex/health/loop_stages.py`
- How much capital does the EVIDENCE support for a strategy, and where is the 2x-Kelly bound? → `adaptive_apex/testing/evidence_sizing.py`
- What waits on HUSSAIN right now, and why was the task list ever empty? → `adaptive_apex/reporting/l_emitter.py`
- How do I measure a cost WITHOUT placing an order? → `adaptive_apex/execution/spread_estimate.py`
- What is outstanding, what is MINE, what can I start RIGHT NOW, which track is it, and what does done mean? → `05-build/open-items.md`
- In what ORDER, so each task compounds on the last? → `tools/register_order.py`
- Would the health checker catch the NEXT fault of each kind the fault log names — and which kinds does it still miss? → `adaptive_apex/health/benchmark.py`
- Who is TOLD when something is wrong, and what was actually sent? → `adaptive_apex/alerts/rules.py`
- What has Hussain RULED from his phone that no session has written into the ledger yet? → `adaptive_apex/alerts/rulings.py`
- How does a fault become a register row? → `05-build/fault-build-order.md`
- I am taking a register row — how is it built, and who closes it? → `FIX_DRILL.md`
- Which self-resolved rulings wait on Hussain's confirm, how long, and can his sitting even SEE them? → `adaptive_apex/alerts/rulings.py`
- How do I commit `MILESTONE_LEDGER.md` without dropping another session's addendum? → `MILESTONE_LEDGER.md`
- What does the live bot do when the venue refuses, loses an answer, disagrees with our book, or goes dark? → `adaptive_apex/execution/venue_errors.py`
- Is a standing loop actually RUNNING, and what notices when it stops? → `adaptive_apex/alerts/rules.py`
- I found a fault — how do I log it? → `adaptive_apex/governance/fault_intake.py`
- Can I RECOMPUTE the figure this row cites, and is it structure or sampling? → `adaptive_apex/research/family_collinearity.py`
- Is the series this loop is about to fit the series its own record describes? → `adaptive_apex/governance/hypothesis_registry.py`
- A strategy is replayed on a series other than the one the account would hold — what is each series, and how far apart are they right now? → `adaptive_apex/testing/proxy_fidelity.py`
- Is a vault register's SHAPE sound, and how is a re-rendered one repaired without losing a row? → `adaptive_apex/alerts/rules.py`
- How do I claim what I edit and commit it, so no other session's work is reverted? → `adaptive_apex/health/commit_route.py`
- How far back does the causal regime labeller look, and which labeller made a stored label? → `adaptive_apex/runtime/regime_estimator.py`
- What is a creation cell CHARGED, and can the order edge price it? → `adaptive_apex/research/cell_cost.py`
- Is a file under `data/` tracked by git, and where is a live store's history now? → `adaptive_apex/governance/evidence_snapshot.py`
- May a data-gate check REFUSE a series, why did the creation loop park a cell, and what does each missing input cost? → `adaptive_apex/research/creation_gate.py`
- When did the creation loop do something, in which run, to which strategy — and why is a held-out batch still open? → `adaptive_apex/research/judgement_record.py`
- Which family is a strategy filed under, which variants of a theme may the creation loop run, and where may a non-price family be tried? → `adaptive_apex/research/family_scope.py`
- At what SIZE is a published cost figure true, and is it the cost or only a floor? → `adaptive_apex/execution/per_instrument_cost.py`
- Which cached file does an ADJUSTED-series reader stand on, and did it pass over a newer one? → `adaptive_apex/research/held_book.py`
- Which BYTES did a judged trial stand on, is that still the series the loop reads, and where did the vendor move it? → `adaptive_apex/series/fingerprint.py`
- What spread does the registry charge a liquid US name, and why is it no longer one tick? → `adaptive_apex/execution/cost_registry.py`
- Why has a standing loop NOT restarted onto new code, and what code is it running? → `adaptive_apex/governance/deploy_gate.py`
- What does the commit route prove about the bytes it lands, and how is the vault committed? → `adaptive_apex/governance/commit_guard.py`
- Which CODE do the standing loops run, from where, and how does a change reach them? → `RELEASE.json`
- Can a register row's DONE retire a health work order, and what happens when the condition still fires? → `adaptive_apex/governance/id_registry.py`
- When may the creation loop ask a vendor again, what time is a market event's own, and who keeps the aux feeds current? → `adaptive_apex/contracts/origin_time.py`
- A ruling was GIVEN — did it reach its row, and does any ruling on the record have no owner at all? → `adaptive_apex/governance/ruling_record.py`
- What does creation charge an unregistered NON-US equity, and is the fx crosses' USD 2.00 an add or a floor? → `adaptive_apex/execution/cost_registry.py`
- How is a series cache pair written so a kill or a busy reader cannot tear it, and how may standing-loop code read the cache? → `adaptive_apex/data_vendors/market_data.py`
- Where is the vault, and which vault did a run read: the live working copy or a saved one? → `adaptive_apex/governance/vault_path.py`
- How may a harness, test or gate run git, and how do I know it left the live repository alone? → `adaptive_apex/governance/git_env.py`
- Which CODE wrote a health receipt — which commit or release, which uncommitted edits, and which writer? → `adaptive_apex/governance/locked_append.py`
- What interpreter and packages does a release run on, what pins them, and has either moved? → `adaptive_apex/governance/environment.py`
- May a test write a live store, which tests check LIVE STATE rather than code, and how do I run the suite sealed? → `adaptive_apex/governance/suite_lanes.py`
- Who may adopt or roll back the live code, on what authority, and was the gate verdict it stands on the one its build recorded? → `adaptive_apex/governance/adopt_authority.py`
- What does a judged row's g4 figure rest on, and which held-book members does it leave out? → `adaptive_apex/research/judge.py`
- A test fails in a worktree or a sealed run and passes in the live tree — is it the code or the environment around it? → `adaptive_apex/governance/sealed_suite.py`
- Which clock is a daily file on, in which period, and how are two series joined by date without pairing returns a day apart? → `adaptive_apex/series/series_clock.py`
- Which commit is fit to run, and how does a session in its own worktree land? → `adaptive_apex/governance/promotion.py`

2026-11-16 — Release review / question register / Stage-1 status → use the question-register skill (governance/question_register/AGENT.md).
