# Adaptive Apex → AMOS — Claude Code orientation

**Sharia-screened** crypto trading system being brought up to the ARCH-06 v1.6
architecture.

**TEST COUNT DELIBERATELY NOT STATED (2026-08-05).** Run the suite and use the
number you get. A line stating a live count goes stale silently every time
anyone adds a test, and a baseline taken from a stale line is worse than no
baseline. This line has now been wrong three times: it read 82 long after the
true figure had moved, and two independent corrections (2026-07-30 and
2026-08-05) set different values from different branches. The rule is
unchanged and does not need a number: the suite passes before your change and
passes after it, with the only delta being tests you deliberately added.

*(Corrected in place 2026-08-05. This paragraph previously asserted "The suite
is also NOT currently green — see the open regressions". Both halves were
wrong: the suite was green when the line was written, and "the open
regressions" named nothing — no such list exists in this file or anywhere
else. A false claim about the suite's state, inside a paragraph arguing for
accuracy about the suite's state.)*

*Screened*, not *compliant*: see the Sharia note under Standing rules.

---

## Reference vault

Governing architecture, scenarios, decisions and the milestone plan live in a
separate Obsidian vault, granted to this session via `--add-dir`:

```
~/Documents/AMOS-vault/
```

| Need | Path in vault |
|---|---|
| Milestone plan (what to build, in order) | `05-build/milestone-plan.md` |
| What's blocking / not my call to decide | `05-build/open-items.md` |
| Governing architecture, by section | `01-architecture/S{NN}-*.md` |
| The 176 scenarios by domain | `02-scenarios/` |
| Why a rule exists (DR/FIX records) | `03-decisions/` |
| Known defects | `04-findings/00-findings-register.md` |
| Terminology | `06-reference/glossary.md` |


## Reference implementations

Working code the milestones port *from*, granted via `--add-dir`:

C:\dev\AdaptiveApex\meridian-reference\

See its `README.md` for which milestone ports which file. **Read-only — never
edited in place, never imported by Apex.** Porting adapts it into
`adaptive_apex/`; importing it directly would create a second implementation of
things Apex is meant to own.

Not ported: `pipeline/pipeline.py` (walking skeleton, superseded by Apex's
working pipeline — ignore it entirely).

**The vault is reference. This repo is code and evidence.** Never write the
ledger, strategy history or artifacts into the vault — duplicating a source of
truth is the exact defect (R-002) this programme exists to fix.

**The vault is reference. This repo is code and evidence.** Never write the
ledger, strategy history or artifacts into the vault — duplicating a source of
truth is the exact defect (R-002) this programme exists to fix.

---

## How work proceeds

**One milestone at a time. Stop and report after each.** Full protocol and the
verification report template are in `05-build/milestone-plan.md` under "How
this plan is executed". Summary:

1. Re-read the milestone's spec from the plan — don't work from memory.
2. Run `python -m pytest tests/ -q` and record the baseline count.
3. Work the build steps in order, running the **full suite after each file
   changed** — not batched.
4. Write the tests named in that milestone's Definition of Done.
5. Final full-suite run; the only delta should be the new passing tests.
6. Fill the verification report and append it to `MILESTONE_LEDGER.md`.
7. **Stop.** Wait for confirmation before the next milestone.

Resuming a session: run the suite, report the count, then read
`MILESTONE_LEDGER.md` bottom-up for the last `READY FOR NEXT MILESTONE` entry.
If the last entry is `BLOCKED`, resolve it with me before writing code.

---

## Standing rules

- **Never regress a passing test.** Breaking one stops the milestone — fix or
  revert before continuing. Never ship a known regression "to fix later."
- **Never touch `legend/`.** Archived, verified dead, not a reference.
- **`artifacts/`, `MILESTONE_LEDGER.md` and `STRATEGY_HISTORY.md` are
  append-only.** Correct in place if wrong; never rewrite wholesale.
- **Determinism:** never read the wall clock inside a decision path — thread it
  as a parameter. Never introduce unseeded randomness.
- **Milestone 13 is now IN PROGRESS** (was: "no strategy work before Milestone
  13"). `alpha/`, `strategy/` and `strategy_testing/` are open, and S023 has
  been built and taken through §6's kill criteria. The rule this replaces still
  applies in spirit: no strategy work that outruns its own evidence.
- **Governance decisions aren't yours.** Where the plan flags something as an
  operator or governance call, implement the stated default, mark it provisional
  in the report, and surface it — don't resolve it and move on.
- **Never log credentials.** The rule stands unchanged and is not conditional
  on any particular file being in breach of it.
  ~~Related: `execution/live_factory.py` currently prints API key/secret length
  and prefix; Milestone 1 removes it.~~
  *(Struck 2026-08-05. Closed by **Milestone 1**. Verified today rather than
  assumed: `execution/live_factory.py` contains **0** `print(` calls, **0**
  `logging`/`logger`/`log.` references and **0** `sys.stdout`/`sys.stderr`
  writes. It reads `api_key`/`api_secret` from the environment and passes them
  straight to the adapter constructor; they are never emitted, and there is no
  length or prefix anywhere in the file. The claim was stale, not wrong when
  written.)*
- **Sharia eligibility status — read the ledger first** (ARCH-06 amendment §8,
  ratified 2026-07-30). Before consulting or asserting anything about Sharia
  status: (a) read the `MILESTONE_LEDGER.md` governance addendum for the
  screened/compliant claim split; (b) treat the vault notes as narrative and
  sourcing detail, **not** as the record of whether a decision is ratified —
  the dated, git-tracked ledger entry is that record; (c) never treat an
  unsigned draft as governing, in the vault or in chat, however complete it
  reads. AMOS is **Sharia-screened**, not Sharia-compliant: no authority has
  ruled on any instrument, `ruling_authority` is empty on every record, and
  asserting "compliant" to anyone outside engineering is what G1-CERT gates
  (`adaptive_apex/compliance/g1_cert.py`).

---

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

## Architecture-first

**ARCH-06 v1.6 governs. Where the code and the architecture disagree, the code
changes.** Where the architecture is silent, existing behaviour stands.

Caveat that has already bitten once: several pack documents describe a *target*
state, not the current one. Before treating a document claim as fact about the
code, check the code. The gap analysis in the vault's `06-reference/` exists
because the packs and the code disagreed in several places.

## Model selection
Sonnet 5: M0, M1, M2, M3, M5, M7, M8, M10, M12 — mechanical, fully specified.
Opus 5: M4, M6, M9, M11, M13, M14 — architectural judgment or gate scoring.
Switch at milestone boundaries only. Mid-milestone switching invalidates the
prompt cache and re-processes the whole session.
