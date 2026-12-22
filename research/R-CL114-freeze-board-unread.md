# R-CL114 — the freeze board is unread (F201-FREEZE-BOARD-UNREAD, CL-114, with I59's three parts)

Session A14, worktree wt-A14, 2026-11-19. Cluster mechanism (`tools/fold_clusters.py`, F201):
the board's line reaches stdout only, so no report, alert or health question reads whether a loop
is frozen; **with I59's three parts**: the two RED capability receipts that raise in
`full_assurance.py`, `false_alarms.SUITE_OF_CHECKER`, and no zero-tolerance P0 in `alerts/rules.py`.

## Route (R4, step by step; the claim with its FILE and QUOTE)

The defect claim: *"The freeze path is written and honoured and OBSERVED BY NOTHING"* (vault
`05-build/open-items.md`, CL-114 row).

1. **Our own data.** `data/health/freeze_board_history.jsonl`: 43 boards, 2026-10-04 to 2026-11-19,
   **every one empty**; `freeze_refusals.jsonl` does not exist; `full_assurance_report.txt` of
   2026-11-19 contains `FREEZE` **0 times**. Tonight's `effective_outcomes.json`: 5 raw REDs (all
   CORRECT), every one downgraded; 28 conditions escalated to a RED candidate and held at AMBER.
2. **The owner's docstring.** `adaptive_apex/health/freeze_board.py`: *"THE RECORD each refusal the
   loops make is appended by them to `freeze_refusals.jsonl` through `record_refusal`, so the estate
   can read what a freeze actually stopped."* No reader of that file existed.
3. **Provenance and scope.** `scripts/run_health_checker.py` at 953d53cf: `print(board_line(_board))`
   on the line before `cap_report = run_full_assurance(...)`, so the line reaches the daemon's
   console only.
4. **Who consumes it.** Grep at 953d53cf: `freeze_board` is imported by the three loop gates
   (`loop_background.py:4557`, `loop_tester.py:290`, `run_prospecting.py:366`) and by the nightly
   writer; `alerts/rules.py` reads `full_assurance_report.json`, which carried no freeze field.
5. **The store of what happened.** As step 1. The empty board is the ruled state under R-7
   (*"inert until a suite earns RED under H12"*), so emptiness is NOT the fault. The fault is that a
   non-empty board would be equally invisible.
6. **The ledger.** The I59 filing addendum (section 5(a)/(b), around ledger line 74391) files CL-114
   onto I59. **No later disposition of I59** exists in the vault or the ledger (grep, 2026-11-19).

The step that answered: **3** (the call site), confirmed by **1** (0 occurrences on the page).

I59 parts, routed against the code at 953d53cf:
- P2: `full_assurance.py` `_shadow_proposals` and `_size_by_evidence` compute `outcome = "RED" if ...`
  and return `capability_receipt(...)`; `capability.py:191` *"if outcome == "RED": raise ValueError(
  "CAPABILITY may not emit RED (H34 ..."*. **Proved on a HEAD copy** (`git archive`), with a planted
  broken 2x-Kelly bound: the section reads *"could not run (ValueError: CAPABILITY may not emit RED"*.
- P1: `false_alarms.py` `SUITE_OF_CHECKER` maps 4 checkers (ALIVE, CORRECT, GROUNDED, PRODUCTIVE).
- P3: `alerts/rules.py` P0 conditions are the kill switch, a stuck entry, a live halt and a daemon
  down. No zero-tolerance condition exists.

## Differential

- **G1 (taken): no reader.** The board is right and honoured, but nothing reads it on the owner's
  side. Evidence: three loop readers exist, and the page, JSON, alerts and ledger hold no reader.
- **G2: the board is never non-empty because the ladder is broken, so visibility is moot.** Rejected
  as THE gap. The ladder operates: tonight's 5 raw REDs were downgraded for stated reasons (three
  suites QUARANTINED under H10, and grounded's false-alarm rate 4/67 is above the 1/370 floor). That
  is R-7's ruled state. It would make G1 only latent, not wrong. G2 is I59's P1 territory, held
  behind a ruling (below).
- **G3: the loops do not honour the board.** Rejected: all three gates call `frozen()`, and
  `test_health_freeze_board.py` pins the gate.

## Gap (R3)

**Missing:** a reader of the freeze path on the owner's side. That means (a) the board's state on
the page and in the JSON the alerts read, (b) a question on the ledger that distinguishes *frozen*
from *quiet* and grades the path's integrity (board written tonight, agreeing with the pass it was
built from, no refusal without a freeze), and (c) a page. **Today, in its absence,** a freeze would
stop a loop's act silently: the owner's report says nothing, the ledger records nothing, and a
loop refusing in the board's name for any other reason is invisible. With I59: a Class-1 apply or a
broken sizing bound **crashes its section** instead of reading RED, and a zero-tolerance breach is
told to nobody until the ladder grants a freeze, which it has never done.

**What the mechanism does that the check does not require:** HC.freeze also flags a board that
**disagrees** with tonight's authority pass, and a refusal **no freeze ordered**. Those are the two
ways the path breaks without any freeze, which the row's words ("cleanly highlight it") never ask
for. The report block counts the refusals since the previous board, so a freeze's actual effect is
on the page, not only its existence.

## Classification (drill step 6)

- CL-114 (a)(b)(c): a reader and a page. Not money, venue, universe or compliance, and no new number
  in a decision path (FRESH_DAYS is reused). **Engineering.**
- I59 P2: finishing the ruled R-4 at two missed sites (the code at `_cost_sensitivity` cites it).
  **Engineering.**
- I59 P3: a new **P0 page** is a delivery decision that carries no freeze power. It is
  self-resolved under the delegation interval and marked **provisional R-CL114-2**, as earlier P0/P1
  additions were (R-CL251-1, R-CL717-1).
- I59 P1: giving DOUBLE_LOOP a drill suite opens a path for its RED to **freeze the creation loop's
  spawn_and_judge** (component 23 sits in CREATION LOOP; `freeze_policy.scope`), after
  `MIN_RUNS_FOR_RED = 60` runs, whose basis is *"chosen a priori: three times the estate's
  matured-N floor of 20"* (`authority.py`). Widening freeze authority over a loop is a governance
  act. **STOP class: R-CL114-1, to Hussain through the four steps; built switched off.**
  ARCHITECTURE (component 48, CROSS-CUTTING) can never freeze a loop, but its suite would let its
  RED file at once, so it goes with the same ruling rather than split.

## Pre-mortem — "this failed in a month: why?"

1. HC.freeze reads AMBER every night for a reason that is not a freeze (the board written after a
   crash, or the history file growing a same-day row), and becomes noise. *Guard:* it reads the
   board back from disk and compares only the (act, question) set and the unscoped list. Live
   replay on 2026-11-19 reads GREEN.
2. The zero-tolerance P0 pages on a false alarm (the pre-I58 ledger REDs: 3 pages in 32 days).
   *Guard:* gate leg B replays the record. Since the I58 fix there were 4 pages in 45 days (0.62 a
   week), and the 2026-11-10 one was a real lost addendum. Bar B1 is stated before the run.
3. A refusal recorded at the day boundary is read against the wrong board. *Guard:* refusals are
   read against the newest board from a run day strictly before tonight. A refusal on the same day
   the board froze is attributed to the previous board, so the first night of a freeze can read
   AMBER for "no freeze ordering". **Accepted and named.** It is visible in the detail and clears
   the next night.
4. The report is written by a section that raises. *Guard:* the freeze block is computed in a
   try/except, so an unreadable board is a line on the page.

## Research (graded; A peer-reviewed and replicated, B practitioner self-published (what they sell), C anecdote, E pre-register)

Leg run by a research sub-agent (findings and full quotes below, as it read them). This session
spot-checked none of the PDFs.

| Grade | Source | Read | Finding (verbatim where read) | Scope / transfer |
|---|---|---|---|---|
| A | Bainbridge, L. (1983) "Ironies of automation", *Automatica* 19(6):775-779 | full text (gwern.net scan) | "automatic systems should fail obviously"; "Operators should not have to page between displays to obtain information about abnormal states"; "people can write down numbers without noticing what they are" | process plants and flight decks; transfers to an owner who does not watch continuously. Supports G1: a freeze printed to a console log is the "log" case |
| A | Bainbridge 1983, same paper, **the other way** | full text | "The straightforward solution when shut-down is simple and low-cost is to shut down automatically" | argues against gating cheap automatic shutdowns on a long record: bears on P1 and is carried to R-CL114-1 |
| B | Beyer, Jones, Petoff & Murphy (eds.) 2016, *Site Reliability Engineering* ch. 6 (Google, which sells cloud and SRE services; no data published) | full chapter online | "Every page should be actionable"; "If a page merely merits a robotic response, it shouldn't be a page"; "I can only react with a sense of urgency a few times a day before I become fatigued" | on-call teams; shapes P3: page only invariants whose breach needs a person. Shapes bar B1 |
| B | The Joint Commission (2013) *Sentinel Event Alert* 50 (an accreditor's advisory; key figure second-hand from AAMI 2011) | full text | "between 85 and 99 percent of alarm signals do not require clinical intervention"; the alert itself says "no conclusions should be drawn about the actual relative frequency" | hospital wards, far higher alarm volume; supports cutting non-actionable alarms, not silencing real breaches |
| A | Wickens et al. (2009) "False alerts in air traffic control conflict alerting system: Is there a 'cry wolf' effect?", *Human Factors* 51(4):446-462 | **abstract only** | **the other way:** "The high false-alarm rate does not appear to induce cry wolf behavior in the context of en route ATC conflict alerts" | trained controllers watching continuously; weakens the case for a near-zero false-alarm bar before acting (P1), and does not transfer cleanly to an owner who is not watching |
| A | Parasuraman & Riley (1997) "Humans and automation: Use, misuse, disuse, abuse", *Human Factors* 39(2):230-253 | **abstract only** | disuse linked to false alarms set without regard to base rate (summary, not verbatim) | supports a false-alarm bar; gives no threshold |
| A | NIST/SEMATECH e-Handbook §6.3.2 | primary page | "every 371 points on the average" for a 3-sigma chart | the arithmetic behind FALSE_ALARM_FLOOR 1/370; not a run-count source |
| E | `MIN_RUNS_FOR_RED = 60` as the authority bar | — | no primary source found that ties a run count to authority to act | worth pre-registering; carried to R-CL114-1 |

Not read: Cvach 2012 (snippets only), Sendelbach & Funk 2013 (fetch refused), Dixon, Wickens &
McCarley 2007 (403), ISA-18.2 and EEMUA 191 (paywalled). `research/R-CL684-earned-authority.md`
already cites Parasuraman, Sheridan & Wickens 2000 and Parasuraman & Manzey 2010 on earned
authority. It was read for P1 and is not restated.

*Dated note, 2026-12-22 (session A14, F247 hand; ledger addendum 1833, Hussain's full-text-only rule):* the Wickens et al. 2009 and Parasuraman & Riley 1997 rows above were read at ABSTRACT depth only (their "Read" cell says so). Under addendum 1833 **both are NOT USED**, as §2.2 below already records for Wickens and Parasuraman & Riley; their full texts were put to Hussain by amos-assistant on 2026-12-22. **What still stands without them:** the false-alarm bar's arithmetic rests on NIST §6.3.2 (primary page, read); the "fail obviously" and "shut down automatically when cheap" readings rest on Bainbridge 1983 (full text); P3 rests on the SRE chapter (B, full chapter). The case "the other way" against a near-zero false-alarm bar (P1) now has Bainbridge's shutdown sentence only, not Wickens; the case FOR a false-alarm bar no longer has Parasuraman & Riley and rests on the B and practitioner rows. `MIN_RUNS_FOR_RED = 60` stays grade E, unchanged.

**Decided on A:** a freeze must be visible where the owner reads (Bainbridge). **Shaped by B:** pages
only for breaches that need a person, and few (SRE). **Not leaned on:** none at C.

## Reconciliation (code, vault, research)

- **Code vs vault.** The vault (CL-114) says the board line goes to stdout at
  `run_health_checker.py:529`. The code at 953d53cf has it at ~line 817. **Why: a stale line
  number**, as the file grew. The mechanism is unchanged. The vault's `full_assurance.py:688`/`:793`
  for I59 P2 are now `_shadow_proposals` and `_size_by_evidence` (the same drift).
- **Vault vs research.** I59 says P1 *"widens no freeze authority"* of P3, and it is right about P3.
  For P1 itself the research is split: Bainbridge argues for acting automatically when shutdown is
  cheap, and the estate's ladder demands a long clean record. **Why they disagree:** different costs
  of a false stop. A creation-loop freeze stops judging, which is cheap to reverse, so the
  disagreement is a ruling's to weigh (R-CL114-1), not this build's.
- **Code vs research.** The alerts module's own docstring already cites Knight Capital (SEC 2013-222,
  *"alerts that reach no one who acts are not a control"*), which agrees with Bainbridge.

## Own measurement (measured on the live stores, read-only, 2026-11-19)

- 43 boards, 0 non-empty; refusals ledger absent; `FREEZE` 0 times on the page.
- All-time RAW REDs by checker (harness ledger): CORRECT 262 (70 nights), GROUNDED 67 (46),
  ARCHITECTURE 14 (13), DOUBLE_LOOP 7 (5). False alarms: PRODUCTIVE 28, GROUNDED 5, CORRECT 5,
  ALIVE 4, **DOUBLE_LOOP 3 and ARCHITECTURE 2 charged to suite `null`** (counted against nothing).
- Ladder: all four suites at 67 runs; alive, correct and productive QUARANTINED; grounded
  AMBER_ONLY at 4/67 false alarms.
- HC.freeze on the live stores: **GREEN** (*"FREEZE BOARD (2026-11-19): empty"*).
  `frozen_loops` and `zero_tolerance` on the live root: no candidates (tonight's report predates the
  build, so the zero-tolerance list is absent).

## Simulation

`scripts/mc_cl114_freeze_read.py` (R24 literal; fixed seeds 114 and 20261119; fresh seed the run
day). Leg A runs planted worlds through the shipped `write_board`, `freeze_receipt` and
`frozen_loops`. Leg B replays the live harness ledger through `is_zero_tolerance`, one page per
question per episode, with bar B1 (at most 1 page a week after the I58 fix) stated in the script
before the run. **The results are recorded in their own commit after the gate's pin commit.**

Scenarios the research covered that the gate checks: an automated stop visible on the primary
report (A1, and the report test); a non-actionable page avoided (A2 twin, B1); a stop that is no
stop (A3). **Not covered:** an owner's response time to a page, which needs a live page, and the P1
cost trade, which is carried to the ruling.

## Break-test before adopting (drill step 14)

- **Reused holdout:** the live replay (leg B) is the record the zero-tolerance set was chosen from.
  *Fixed by:* the set is defined by invariant (no tolerated rate), not fitted to the replay, and
  B1 is a rate bar, not a fit.
- **Hindsight labels:** the 2026-11-10 page is called "real" from the ledger's later repair.
  *Stated, not used to tune.*
- **Small N per cell:** 4 pages in 45 days. B1 is a ceiling, not an estimate.
- **Uncounted trials:** one zero-tolerance set was tried. No alternative sets were run.
- **Cost differences:** none; no cost figure moves.
- **A settled ruling it re-opens:** R-7 (inert board) is NOT re-opened, because an empty board still
  reads GREEN. R-4 is finished, not re-opened. H12 is not touched; P1 is held for a ruling.
- **An existing module it duplicates:** `capability_inventory --check freeze` lists 35 modules. The
  reader extends `freeze_board.py` (the owner) and does not create a module. The alerts rule reads the
  board itself, as `tester_station_failing` reads the station's own record.

## Triangulation

**Agreement:** the code (no reader at 953d53cf, proved on a HEAD copy), the vault (CL-114 and I59,
undisposed) and the research (Bainbridge A: "fail obviously") agree on G1 and on P2. They
**disagree on P1**: the vault's I59 asks for drill suites with no ruling, and the research is split
on gating automated stops behind a long record. That disagreement is why P1 is built switched off
and asked as R-CL114-1. P3 rests on B (SRE) and on the estate's own replay, not on A. It is
therefore provisional (R-CL114-2).

## Simulation RESULTS (recorded after the pin commit a177b611; gate blob 64ddd290, unchanged since)

Run 2026-11-19 by A14, `--root` the live tree (read-only), seeds 114, 20261119 and 770114.
**Declared fresh seed:** the run day, 20261119, **coincides with a fixed seed today**, so an extra
seed, 770114 (chosen at run time, never run before), was added. This is stated, not hidden.

- **Leg A: PASS on all three seeds.** 20 worlds each, and A1, A2 and A3 held in every world.
- **Leg B:** 75 nights, 2026-09-04 to 2026-11-19. Before the I58 fix, 3 pages in 32 days. **After
  it, 4 pages in 45 days = 0.622 a week, so B1 (at most 1.0) holds.** The paged nights: 2026-10-06
  `item10.cost_sensitivity` (CL-88's self-inflicted digest, since fixed), 2026-11-07
  `ARCH.append_only.bg_progress.jsonl` and `ARCH.append_only.fetch_memory.jsonl`, and 2026-11-10
  `ARCH.append_only.MILESTONE_LEDGER.md` (11 lines of addendum 1094 lost, a real loss).
- **Verdict: PASS.**

P1's drills, measured on the shipped checks (`tests/test_cl114_freeze_board_read.py`):
`drill_architecture` 3/3, `drill_double_loop` 1/1, and a check that reds its own twin scores 0/3.
**Switched off** until R-CL114-1.

---

# R-CL114-1 — THE FOUR STEPS (session A14, from 2026-11-20)

The ask: give ARCHITECTURE and DOUBLE_LOOP drill suites, by moving
`false_alarms.SUITES_PENDING_RULING` into `SUITE_OF_CHECKER` and running both
drills in `self_test.run_self_test`? Asked of this session by amos-assistant on
2026-11-20 as research. Strict order, one commit a step. Nothing is built here.

The options as they stood before step 1:

- **(A)** both suites.
- **(B)** ARCHITECTURE only.
- **(C)** neither (today's state).
- **(D)** a DOUBLE_LOOP suite whose RED tells but never freezes.

## STEP 1 — each option broken alone, on the live record (2026-11-20)

**Method.** A read-only replay of `data/health/harness_ledger.jsonl` (76 run
days, 2026-09-04 to 2026-11-20) and `data/health/false_alarms.jsonl` through the
SHIPPED `authority.SuiteRecord`, for the two pending suites and, as a control,
the four that exist. Each night records one run and charges the false alarms
the ledger records for that checker on that day, as `apply_to_ladder` does.
Mutation recall is taken as 1.0 for the pending suites, which is what their
drills score (`drill_architecture` 3/3, `drill_double_loop` 1/1). Two cadences:

- **shipped:** the code as it runs tonight;
- **stepped:** `step_at_boundary` after every night, the most generous reading
  of the ladder's *"one step per phase, at boundaries"*.

The replay script is at the end of this section, verbatim.

### 1.0 A finding that sits under all four options

**No suite can reach RED_TRIGGER as the code is shipped, whatever is ruled.**
`authority.py` moves a rung up in one place:

> `def step_at_boundary(self) -> str:` *"One step per phase, at boundaries only
> (M-R2/M-R3 pattern). Demotion is immediate via quarantine; promotion is
> stepped."*

`grep -rn step_at_boundary adaptive_apex scripts tools` finds it only in
`authority.py` itself. Three test files call it; no nightly, no loop and no
tool does. The ledger and the vault do not mention it (grep, 2026-11-20). The
same function is the only way OUT of quarantine (*"Repair path: recall
re-measured at 1.0 lifts to AMBER_ONLY"*).

The store agrees. `data/health/authority_ladder.json` on 2026-11-20:
`correct.mutation_drill` is QUARANTINED since 2026-10-23 with
`mutation_recall` 1.0 and `consecutive_false_alarms` 0, which are exactly the
repair path's conditions, and it has not lifted in 28 days. `productive.charts`
is the same since 2026-11-03. The board's history holds 44 rows
(`freeze_board_history.jsonl`) and the earlier count found every board empty
(addendum 1356).

R-7 rules the board *"inert until a suite earns RED under H12"* (addendum
541). As shipped it is inert without an "until". This is logged as its own
fault row (the id is in the dated note at the foot of this step) and is NOT
decided here.

### 1.1 The record, per checker

| checker (suite) | raw REDs (nights) | where they sit | false alarms on record | rate vs floor 0.0027 |
|---|---|---|---|---|
| ARCHITECTURE (`architecture.append_only`, pending) | 14 (13) | component 48 x13, 50 x1: CROSS-CUTTING, freezes nothing | 2 (2026-10-04, 2026-10-10) | 0.0263, 9.7x over |
| DOUBLE_LOOP (`double_loop.reask`, pending) | 7 (5) | component 23 x7: CREATION LOOP, `spawn_and_judge` | 3 (2026-10-26 x1, 2026-11-01 x2) | 0.0395, 14.6x over |
| CORRECT | 267 (71) | all three loops | 5 | 0.0658 |
| GROUNDED | 68 (47) | mostly TESTING LOOP | 5 | 0.0658 |
| ALIVE | 0 | — | 4 | 0.0526 |
| PRODUCTIVE | 0 | — | 28 | 0.3684 |

All figures are derived from data: the two stores named above, replayed on
2026-11-20. The replay counts 76 run days on the harness ledger; the persisted
ladder counts 68 runs for each existing suite, because it is younger than
the ledger. So the replayed rates are a little LOWER than the ladder's own
(grounded: 5/76 here, 4/68 persisted), and every conclusion below holds
on either count.

DOUBLE_LOOP's seven REDs are ONE question, `H32.creation.forgets_correctly`,
on five nights from 2026-09-07 to 2026-10-04. The order filed for it,
WO-2026-09-07-0061, is on the false-alarm ledger as *"CLEARED (H10
red-without-code-change: 3 GREEN run days, no remediation applied)"*.

ARCHITECTURE's REDs are `ARCH.orphans` once and `ARCH.append_only.*` on twelve
nights. One order for the ledger's append-only check (WO-2026-09-19-0051) and
the orphans order are on the false-alarm ledger. The 2026-11-10 RED was a real
loss of eleven ledger lines (addendum 1356).

### 1.2 Each option, broken

**(A) both suites.**

- *Break A1: it changes no outcome for years.* Under either cadence neither
  suite ever reaches RED_TRIGGER on the record: 0 nights at RED_TRIGGER, 0
  effective REDs, 0 freezes. With k false alarms a suite needs more than 370k
  runs before its rate is under the floor (`FALSE_ALARM_FLOOR` 1/370):
  ARCHITECTURE more than 740 nights, DOUBLE_LOOP more than 1,110, each with no
  further false alarm. Only a suite created NEW, with its history starting at
  zero, could earn RED in 60 nights. `SuiteRecord` starts a new suite at zero
  runs, so that is what the flip would do: **the five false alarms on record
  would not count against the new suites**, because `record_false_alarms`
  writes each order once and the old rows carry `suite: null`.
- *Break A2: so the 60-night risk is real only if the past is forgotten.* A
  DOUBLE_LOOP suite that starts clean and stays clean for 60 nights is
  eligible, on a checker whose every RED on record (7 of 7) was later classed
  a false alarm and whose every RED sits in the one component that freezes
  `spawn_and_judge`.
- *Break A3: and then nothing happens anyway,* because nothing calls
  `step_at_boundary` (1.0). The risk the ruling was asked about is behind a
  step nobody runs. If that step is ever built, (A)'s freeze path opens with
  no further ruling.
- *Break A4: quarantine is one-way.* Replayed with its own history,
  DOUBLE_LOOP is QUARANTINED on 2026-11-01 (two false alarms in one night) and,
  as shipped, never leaves.

**(B) ARCHITECTURE only.**

- *Break B1: the same inertness as A1 and A3.*
- *Break B2: it can never freeze a loop at any rung.* Both its components are
  CROSS-CUTTING, and `freeze_board.build_board` puts an effective RED with no
  scoped loop on the `unscoped` list. So a suite buys it an effective RED that
  files a work order at once and freezes nothing. Its real breach (2026-11-10)
  is already paged by the zero-tolerance P0 (R-CL114-2, provisional).
- *Break B3: its suite would be graded on the alarm it most needs.* One of its
  two false alarms is the ledger's append-only check, the same question that
  fired for the real loss. A quarantine earned on the false one silences
  authority for the real one.

**(C) neither.**

- *Break C1: five false alarms are charged to nothing* (3 DOUBLE_LOOP, 2
  ARCHITECTURE). H10 cannot count them and H12 cannot weigh them.
- *Break C2, which is weaker than it looks:* a suiteless RED is already AMBER
  (`authority_gate`: *"has no drill suite: no authority to raise RED (H12)"*),
  so a quarantine would change nothing these checkers do. What (C) loses is
  the count, not a control.
- *Break C3: the drills never run,* so nobody learns if either check stops
  catching its planted breaks.

**(D) a DOUBLE_LOOP suite whose RED tells but never freezes.**

- *Break D1: there is no RED to tell.* A tell needs an effective RED, which
  needs RED_TRIGGER, which needs the step nobody calls and a rate under the
  floor. On the record: 0.
- *Break D2: a second meaning of RED.* Every reader of `effective_outcomes.json`
  takes an effective RED in a scoped loop as a freeze (`build_board`). A RED
  that must not freeze needs an exception in the board for one suite.
- *Break D3: what it would have told was false,* 7 times of 7.

### 1.3 What step 1 leaves for step 2

Three breaks are shared and none is about the two checkers: the ladder cannot
step (1.0), a new suite forgets the false alarms already on record (A1), and
quarantine has no exit (A4). The options differ only in accounting until those
are settled. Step 2 researches at these breaks: how an alarm earns and loses
authority to act, what a "boundary" is for a nightly check, and whether a
record may be forgotten when a unit is renamed.

### 1.4 The replay, verbatim (`py -3.14 replay_cl114_1.py <repo> <live data/health>`)

```python
"""R-CL114-1 step 1: each option broken on the live record. Read-only; prints JSON to stdout.

    py -3.14 replay_cl114_1.py <repo with the code> <live data/health dir>

It replays every run day of the harness ledger through the SHIPPED `authority.SuiteRecord`
for the two suites the ruling would create, charging each night the false alarms
`false_alarms.jsonl` records for that checker on that day. Two cadences are replayed:
  shipped : nothing calls `step_at_boundary` (the code as it runs tonight)
  stepped : `step_at_boundary` after every night (the most generous reading of
            "one step per phase, at boundaries")
"""
import collections, json, os, sys

REPO, HEALTH = sys.argv[1], sys.argv[2]
sys.path.insert(0, REPO)
from adaptive_apex.health.authority import (MIN_RUNS_FOR_RED, FALSE_ALARM_FLOOR,  # noqa: E402
                                            RED_TRIGGER, SuiteRecord)
from adaptive_apex.health.false_alarms import SUITE_OF_CHECKER, SUITES_PENDING_RULING  # noqa: E402
from adaptive_apex.health.freeze_board import SCOPE_OF_LOOP, loop_of  # noqa: E402

CHECKERS = dict(SUITE_OF_CHECKER, **SUITES_PENDING_RULING)


def rows(name):
    with open(os.path.join(HEALTH, name), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip().strip("\x00")
            if line:
                try:
                    yield json.loads(line)
                except ValueError:
                    pass


days = set()
red = collections.defaultdict(lambda: collections.defaultdict(list))     # checker -> day -> [(qid, comp)]
for r in rows("harness_ledger.jsonl"):
    d = str(r.get("run_on"))[:10]
    days.add(d)
    if r.get("outcome") == "RED" and r.get("checker") in CHECKERS:
        red[r["checker"]][d].append((r.get("question_id"), r.get("component_no")))
days = sorted(days)

fa = collections.defaultdict(lambda: collections.defaultdict(list))      # checker -> day -> [order]
fa_rows = collections.defaultdict(list)
for r in rows("false_alarms.jsonl"):
    c = r.get("checker")
    fa[c][str(r.get("recorded_on"))[:10]].append(r.get("order_id"))
    fa_rows[c].append({k: r.get(k) for k in ("recorded_on", "order_id", "question_ids", "basis", "suite")})


def replay(checker, stepped):
    s = SuiteRecord(suite=CHECKERS[checker], mutation_recall=1.0)
    trigger_nights, effective, first_trigger, quarantined_on = 0, [], None, None
    for d in days:
        n = len(fa[checker].get(d, []))
        s.record_run(false_alarm=n > 0, run_on=d)
        for _ in range(n - 1):
            s.record_false_alarm(d)
        if s.rung == "QUARANTINED" and quarantined_on is None:
            quarantined_on = d
        if stepped:
            s.step_at_boundary()
        if s.rung == RED_TRIGGER:
            trigger_nights += 1
            first_trigger = first_trigger or d
            for qid, comp in red[checker].get(d, []):
                loop = loop_of(int(comp or 0))
                effective.append({"day": d, "question": qid, "component": comp, "loop": loop,
                                  "freezes": SCOPE_OF_LOOP.get(loop or "")})
    ok, why = s.eligible_for_red()
    return {"runs": s.runs, "false_alarms": s.false_alarms,
            "rate": round(s.false_alarm_rate, 4) if s.runs else None,
            "final_rung": s.rung, "eligible_now": ok, "why": why,
            "first_quarantined_on": quarantined_on, "first_red_trigger_on": first_trigger,
            "nights_at_red_trigger": trigger_nights, "effective_reds": effective,
            "freezes": sum(1 for e in effective if e["freezes"])}


out = {"run_days": len(days), "first_day": days[0], "last_day": days[-1],
       "MIN_RUNS_FOR_RED": MIN_RUNS_FOR_RED, "FALSE_ALARM_FLOOR": round(FALSE_ALARM_FLOOR, 5),
       "persisted_ladder": {k: {"rung": v["rung"], "runs": v["runs"], "false_alarms": v["false_alarms"],
                                "consecutive_false_alarms": v["consecutive_false_alarms"],
                                "mutation_recall": v["mutation_recall"]}
                            for k, v in json.load(open(os.path.join(HEALTH, "authority_ladder.json"),
                                                       encoding="utf-8")).items()},
       "checkers": {}}
for c in sorted(CHECKERS):
    comps = collections.Counter(comp for d in red[c].values() for _, comp in d)
    out["checkers"][c] = {
        "suite": CHECKERS[c], "pending_ruling": c in SUITES_PENDING_RULING,
        "raw_red_receipts": sum(len(v) for v in red[c].values()), "raw_red_nights": len(red[c]),
        "raw_red_by_component": {str(k): {"n": n, "loop": loop_of(int(k or 0)),
                                          "freezes": SCOPE_OF_LOOP.get(loop_of(int(k or 0)) or "")}
                                 for k, n in comps.most_common()},
        "false_alarm_days": {d: len(v) for d, v in sorted(fa[c].items())},
        "shipped": replay(c, False), "stepped": replay(c, True)}
    if c in SUITES_PENDING_RULING:
        out["checkers"][c]["false_alarm_rows"] = fa_rows[c]
        out["checkers"][c]["raw_red_days"] = {d: sorted({q for q, _ in v}) for d, v in sorted(red[c].items())}
print(json.dumps(out, indent=1))
```

*Dated note, 2026-11-20 (session A14): the finding of 1.0 is logged as CL-914 (K03, F20-HEALTH-ESTATE, needs a ruling: what a boundary is for a nightly suite), vault row a87d7276. It is not decided in this note.*

## STEP 2 — research at each break (2026-11-20)

**How it was read, stated before any finding.** Three research legs, one per
shared break of step 1, each briefed to read full text, quote verbatim, grade,
and bring a source arguing the other way. The legs fetched pages through a
tool that returns extracted passages and caps a quote at about 125 characters,
so no leg saw a raw page end to end. Because of that, the nineteen quotes this
step leans on were sent to a fourth, separate fetch that returned the page text
verbatim. **Eighteen were found word for word; one was not** (Friedman and
Resnick's *"no strategy vector can do substantially better than punishing all
newcomers"*, which appeared only in a tool summary) and is NOT USED. Every
quote below is one of the eighteen unless it is marked otherwise. Nothing is
carried from an earlier note unread: the earlier table's Bainbridge row could
not be re-fetched today, so it is cited as that table's reading (2026-11-19)
and decides nothing here.

Grades: A peer-reviewed and replicated; B practitioner text by someone selling
something (named); C anecdote or marketing; E not established, ours to measure.

### 2.1 Break: the ladder cannot step. What is a "boundary" for a nightly check?

| Grade | Source | Verbatim | Scope, and whether it transfers |
|---|---|---|---|
| A | NIST/SEMATECH e-Handbook 6.3.2 (itl.nist.gov/div898/handbook/pmc/section3/pmc32.htm) | "So, only change your control limits if you have a valid, compelling reason for doing so." Listed reasons: "When you have at least 30 more data points to add to the chart and there have been no known changes to the process"; "If a major process change occurs and affects the way your process runs." | Control limits of one chart on a physical process. A standing changes on a named CONDITION, not on a calendar. By analogy only: our standing is a rung, not a sigma |
| A (preprint read; venue not confirmed) | Johari, Pekelis and Walsh, "Always Valid Inference", arXiv 1512.04922 | "Type I error can easily increase fivefold."; "In so doing, she sacrifices some detection power." | A/B tests watched continuously. Checking a fixed-sample criterion every period and acting the first time it passes inflates false passes; a statistic built to be valid at every look fixes that at a price in power. Direction transfers; the fivefold figure is theirs, not ours |
| A (preprint read; venue not confirmed) | Howard, Ramdas, McAuliffe and Sekhon, "Time-uniform, nonparametric, nonasymptotic confidence sequences", arXiv 1810.08240 | "A confidence sequence is a sequence of confidence intervals that is uniformly valid over an unbounded time horizon."; "our intervals are wider than those that rely on asymptotics or make stronger assumptions" | THE OTHER WAY: evaluation at every observation is valid if the bound is built for it. Transfers in form: an upper bound on a false-alarm rate could be read every night |
| C | Fowler, "CircuitBreaker" (martinfowler.com; he works for a consultancy) | half-open: "results in a trial call, which will either reset the breaker if successful or restart the timeout if not" (as the leg read it; not among the eighteen re-checked) | Precedent for immediate demotion and delayed, tested re-admission. No measurement, no wait length |

**What it supports.** A standing should move on a stated condition, and a
condition re-checked every night needs a statistic that is valid under
repeated looks. **What it does not.** No source read gives a review cadence as
a number of periods, and none addresses a rule of the form "k false alarms in
n runs". Pocock, O'Brien and Fleming, Lan and DeMets, Wald, Woodall 2000,
Montgomery and ISO 7870 were NOT READ (paywalled or unparseable) and are NOT
USED.

### 2.2 Break: what earns authority to stop, and what loses it?

| Grade | Source | Verbatim | Scope, and whether it transfers |
|---|---|---|---|
| A | NIST 6.3.2, same page | "you will have "false alarms" every 371 points on the average"; "Adding the WECO rules increases the frequency of false alarms to about once in every 91.75 points, on the average"; "a sequence of not less than twenty five samples of size four that are in control" | The 1/370 floor is the arithmetic of ONE 3-sigma chart on one normal statistic. The same page treats about 1 in 92 as a price a user may choose. The 25 samples answer "is the process in control", not "may the detector act". Weak transfer: a suite of many checks is not one chart |
| B (Toyota sells cars; corporate text, no measurement) | Toyota Motor Corporation, "Toyota Production System" (global.toyota) | "the machine or equipment can detect the abnormality and stop automatically"; "it is necessary to first be able to do the work smoothly and correctly by hand" | THE OTHER WAY: the stop is immediate, with no track record and no false-alarm bar. The stated precondition is on the detector's DESIGN (the abnormality understood first). People stand at the line and respond at once, which our owner does not |
| B (Google sells cloud services; no data) | *Site Reliability Engineering* ch. 7 (sre.google/sre-book/automation-at-google) | "that is why such procedures should be scoped over well-defined domains" | Authority bounded by SCOPE, not by record |
| B (same seller) | *SRE Workbook*, "Canarying Releases" (sre.google/workbook/canarying-releases) | "This can result in the canary process being disabled or ignored by operators, which can defeat the point of having a canary process in the first place." | An automated, reversible stop of a release: the closest case in kind. False positives lead people to switch the stop off. No rate given |
| B (regulator's guidance, not a measurement) | UK HSE, COMAH technical measures, "Control Systems" (hse.gov.uk/comah/sragtech/techmeascontsyst.htm) | "Trips should not be self resetting unless adequate justification has been made." | Major-hazard plant, where a trip is costly. Points against a stop that resumes by itself there; our freeze is cheap and resumes nightly |

Three peer-reviewed studies the leg read in full (Bonafide et al. 2015; Yang,
Schemanske and Searle 2021; McBride, Rogers and Fisk 2011) measure how PEOPLE
respond to or trust an alarm. They are about a human in the loop and are not
leaned on for an unattended stop; their quotes were not among the eighteen
re-checked.

**What it supports.** Two positions, neither measured for our case. A
false-alarm bar is argued where a person must respond. Immediate authority is
granted, in practitioner text, where the abnormality is understood, the scope
is bounded and the stop is cheap. **What it does not: the three numbers the
ruling turns on.** No source read gives a count of observations before a
detector may act, an acceptable false-alarm rate for an automated stop, or a
rule for revoking authority on a record. `MIN_RUNS_FOR_RED = 60` stays grade E,
as the 2026-11-19 table had it. Wickens et al. 2009, Parasuraman and Riley
1997, Lee and See 2004, Sorkin and Woods 1985, ISA-18.2, EEMUA 191 and IEC
61511 were NOT READ in full and are NOT USED.

### 2.3 Break: a new suite forgets the false alarms on record

| Grade | Source | Verbatim | Scope, and whether it transfers |
|---|---|---|---|
| A (theory; the 1999 draft was read, not the printed paper) | Friedman and Resnick, "The Social Cost of Cheap Pseudonyms" (smg.media.mit.edu/library/FriedmanResnick.pseudonyms.pdf) | "With name changes, people can easily shed negative reputations."; "Thus, the distrust of newcomers is an inherent social cost of easy identity changes." | Strategic players who rename themselves. Our checker is not strategic; the mechanism (a new name sheds the record) is the one a zero start gives. Their problem is that a newcomer cannot be told from a returner. Ours can: the 76 nights are on record |
| A | Jones-Farmer, Woodall, Steiner and Champ, "An Overview of Phase I Analysis for Process Improvement and Monitoring", JQT 2014 (uwaterloo.ca copy) | "practitioners sometimes remove the out-of-control data points automatically without any deliberation or investigation"; "it would be a mistake to combine all of the Phase I data together to estimate the in-control process parameters" | BOTH WAYS. Against dropping adverse points with no identified, removed cause. And, after a real change point, against pooling old and new data. The second is the case of a checker repaired and re-measured |
| A | NIST 6.3.2, as 2.1 | "If a major process change occurs and affects the way your process runs." | A restart is tied to a change in the process, never to a change of label |

**What it supports.** Enrolling an unchanged checker under a new name at zero
runs is shedding a record. A restart is defensible after a documented change
to the checker itself. **What it does not.** No source read says how much an
old record should be discounted, and none states when a detector's record may
be restarted. Evans 2010, Elton, Gruber and Blake 1996, Ibrahim and Chen 2000
and Woodall 2000 were NOT READ in full and are NOT USED.

### 2.4 Our own arithmetic at the breaks (derived, grade E until simulated)

Independent nights assumed; chosen a priori as the simplest model, and step 4
must test it. The chance of n clean nights at a true rate p is (1 - p)^n.

- **What 60 clean nights can show.** Zero in 60 puts the 95% upper bound on the
  rate at 1 - 0.05^(1/60) = 0.049, about 1 in 20. To put it under 1/370 takes
  about 1,107 clean nights. So `MIN_RUNS_FOR_RED` and `FALSE_ALARM_FLOOR`
  measure different things by a factor of 18: 60 clean runs is far from
  evidence of a rate under 1/370.
- **What the 60-night gate lets through.** A suite whose true rate is 1 in 100
  passes its first look with chance 0.55; at 1 in 37, 0.19.
- **On our two checkers' own rates** (derived from data: step 1's replay). At
  DOUBLE_LOOP's 3 in 76, a clean 60 has chance 0.09; at ARCHITECTURE's 2 in 76,
  0.20. Small N: two and three events. These are the chances that a suite
  enrolled at zero would be eligible after 60 nights with nothing about the
  checker changed.
- **One false alarm after that** blocks eligibility until run 371, since the
  rate must then be under 1/370.

### 2.5 What step 2 hands to step 3

1. The literature gives no number for any of the three thresholds. Whatever is
   proposed is chosen a priori and must say so, or be measured here.
2. A boundary is better read as a CONDITION than as a date.
3. A record may be restarted for a change in the checker, not for a change of
   name.
4. For a cheap, reversible stop, practitioner text conditions authority on
   design and scope. That is grade B and unmeasured.

## STEP 3a — the refined set (2026-11-20; no recommendation yet)

Steps 1 and 2 split the ask in two. The first layer is what Hussain was asked.
The second is what step 1 found under it, logged as CL-914 and moved to its own
cluster, F245-AUTHORITY-LADDER-NEVER-STEPS.

**Layer 1 — R-CL114-1: enrol the two checkers?**

- **(C) neither.** Kept as it was.
- **(A') both, (B') ARCHITECTURE only, each WITH its record carried in.** (A)
  and (B) as first written started a suite at zero runs. Step 1 (A1) and step
  2.3 say that sheds a record, so they are restated with the record carried:
  each suite's runs counted from its checker's first receipt, and its false
  alarms from the false-alarm ledger.
- **(E) NEW: both enrolled for the count and the drills, record carried in,
  and declared NOT ELIGIBLE for RED** until the ladder's stepping is ruled
  (CL-914). The false alarms are charged and the drills run. No path to a
  freeze opens whatever is later built.
- **(D) dropped into (E).** (D) asked for a DOUBLE_LOOP RED that tells and
  never freezes. Step 1 found there is no RED to tell (D1) and that it needs an
  exception in the freeze board (D2). (E) puts the one exception at
  eligibility, for both suites.

**Layer 2 — CL-914: how does a rung ever move?** Named here so layer 1 can be
judged against each; NOT recommended on in this note beyond what layer 1
needs. It is its own ask.

- **(S0)** never step, and say so: the board is inert, with no "until".
- **(S1)** step every night.
- **(S2)** step on a documented change to the checker (step 2.1: a condition,
  not a date; step 2.3: a restart for a change, not a label).

(E), (A') and (B') with the record carried, and (S0), (S1), (S2), are new or
changed since step 1. Each is broken on the stores in the next commit, before
any recommendation.

## STEP 1 AGAIN — the options step 3a added, each broken on the live record (2026-11-20)

**Method.** A second read-only replay of the same stores, per checker on its
OWN receipt days, under three stepping rules: never; every night; and only on
a night a remediation was applied to one of that checker's orders
(`closure_chain.jsonl`, state REMEDIATION_APPLIED). The script is at the end of
this section, verbatim. All figures are derived from data: `harness_ledger.jsonl`,
`false_alarms.jsonl` and `closure_chain.jsonl` under the live `data/health`,
read on 2026-11-20.

| checker | first receipt | run days | false alarms | nights QUARANTINED: never stepped | stepped nightly | stepped on a change |
|---|---|---|---|---|---|---|
| ARCHITECTURE | 2026-09-07 | 70 | 2 | 0 | 0 | 0 |
| DOUBLE_LOOP | 2026-09-07 | 62 | 3 | 16 | 1 | 16 |
| ALIVE | 2026-09-04 | 76 | 4 | 48 | 2 | 48 |
| CORRECT | 2026-09-04 | 76 | 5 | 29 | 1 | 29 |
| GROUNDED | 2026-09-04 | 72 | 4 | 0 | 0 | 0 |
| PRODUCTIVE | 2026-09-04 | 72 | 28 | 44 | 4 | 44 |

Nights at RED_TRIGGER: 0 for every checker under every rule.

### The carried record: (A'), (B') and (E)

- *Break K1: DOUBLE_LOOP enrols already QUARANTINED.* Its two false alarms of
  2026-11-01 are two strikes on one night. With the record carried it has been
  quarantined 16 nights and, as shipped, never leaves. This changes no outcome:
  its RED is AMBER either way. It changes two report lines, the only readers of
  a quarantine outside the ladder (`false_alarms.false_alarm_receipt` and
  `reporting/crew_activity.py`, by grep).
- *Break K2: the run counts are not the ledger's 76.* ARCHITECTURE has 70 run
  days and DOUBLE_LOOP 62. A carry that used the estate's day count would
  understate both rates.
- *Break K3: two records then disagree on five rows.* The false-alarm ledger is
  append-only and its five rows say `suite: null`. A carried suite counts them.
  The seed must read by checker and say so, or a reader of the ledger and a
  reader of the ladder get different totals for the same suite.
- *Break K4: carrying is a one-time act on state,* the ladder's JSON. Nothing
  re-derives it, so a ladder file lost or rebuilt starts the two suites at zero
  again unless the seed is a function the nightly can re-run.

### (E) alone

- *Break E1: "not eligible" is a new mechanism.* It is one more condition in
  `eligible_for_red`, keyed on a declared set. If the set is emptied, (E)
  becomes (A') with no ruling. It needs a test that names the ruling it waits
  on.
- *Break E2: the drills' cost is half measured.* `drill_architecture` ran in
  0.002 s and scored 3 of 3. `drill_double_loop` takes a scratch directory and
  was not timed here: unmeasured, not zero.
- *Not a break, checked:* storm mode is unchanged by any enrolment.
  `week_count` counts every row of the false-alarm ledger whatever its suite.

### (A') and (B') against (E)

With the record carried and nothing stepping, (A'), (B') and (E) do the same
thing tonight and on every night of the record. They differ only if stepping
is built: under (A') a DOUBLE_LOOP suite that then met H12 could freeze
`spawn_and_judge`; under (B') ARCHITECTURE could raise an effective RED that
freezes nothing; under (E) neither could.

### Layer 2: (S0), (S1), (S2)

- *(S0), break:* the ruled words are false as shipped. R-7 says "inert until";
  there is no until. Three suites sit in a quarantine with no exit (48, 29 and
  44 nights so far).
- *(S1), break: quarantine stops meaning anything.* Stepped nightly, a
  quarantined suite is released on its next clean night, because the drills
  re-measure recall at 1.0 every night and one clean night zeroes the
  consecutive count. Quarantine lasts 1, 1, 2 and 4 nights in total where it
  now lasts 16, 29, 48 and 44. H10's *"until repaired"* would be checked by
  nothing. And (S1) promotes nobody on the record.
- *(S2), break: the estate keeps no record of a checker's repair that the
  ladder could read.* One order in the whole closure chain reached
  REMEDIATION_APPLIED in 76 days (a CORRECT order, 2026-09-19). Repairs to
  checkers are made by commit and recorded in the ledger. Stepped on that
  record, (S2) is (S0) with one step. *Limit of this measurement:* the replay
  reads the chain's top-level state words (DIAGNOSED 971, REMEDIATION_APPLIED
  1); a repair recorded only inside an order's nested history would be missed.

### The replay, verbatim (`py -3.14 replay_cl114_1b.py <repo> <live data/health>`)

```python
"""R-CL114-1 step 1 again, for the options step 3 added. Read-only; prints JSON to stdout.

    py -3.14 replay_cl114_1b.py <repo with the code> <live data/health dir>

Measures, per checker: its first and last receipt day on the harness ledger and its run days; the
nights it would spend QUARANTINED under three stepping rules; the orders of that checker that reached
REMEDIATION_APPLIED (a documented change) by day; and the wall time of the two pending drills.
  never      : nothing steps (shipped)
  nightly    : step_at_boundary after every night
  on_change  : step_at_boundary only on a night a remediation was applied to one of the checker's orders
"""
import collections, json, os, sys, time

REPO, HEALTH = sys.argv[1], sys.argv[2]
sys.path.insert(0, REPO)
from adaptive_apex.health.authority import RED_TRIGGER, SuiteRecord  # noqa: E402
from adaptive_apex.health.false_alarms import SUITE_OF_CHECKER, SUITES_PENDING_RULING  # noqa: E402

CHECKERS = dict(SUITE_OF_CHECKER, **SUITES_PENDING_RULING)


def rows(name):
    p = os.path.join(HEALTH, name)
    if not os.path.exists(p):
        return
    with open(p, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip().strip("\x00")
            if line:
                try:
                    yield json.loads(line)
                except ValueError:
                    pass


days_of = collections.defaultdict(set)
q_checker = {}
for r in rows("harness_ledger.jsonl"):
    c = r.get("checker")
    if c in CHECKERS:
        days_of[c].add(str(r.get("run_on"))[:10])
        q_checker[r.get("question_id")] = c
fa = collections.defaultdict(lambda: collections.defaultdict(int))
for r in rows("false_alarms.jsonl"):
    fa[r.get("checker")][str(r.get("recorded_on"))[:10]] += 1

# documented changes: an order whose chain reached REMEDIATION_APPLIED, by the day it did
order_checker, remediated = {}, collections.defaultdict(set)
states = collections.Counter()
for r in rows("closure_chain.jsonl"):
    oid = r.get("order_id") or r.get("id")
    qs = r.get("question_ids") or ([r.get("question_id")] if r.get("question_id") else [])
    for q in qs:
        if q in q_checker:
            order_checker.setdefault(oid, q_checker[q])
    st = r.get("state") or r.get("to") or r.get("status")
    states[st] += 1
    if st == "REMEDIATION_APPLIED" and oid in order_checker:
        day = str(r.get("on") or r.get("run_on") or r.get("at") or r.get("recorded_on"))[:10]
        remediated[order_checker[oid]].add(day)


def replay(c, rule):
    s = SuiteRecord(suite=CHECKERS[c], mutation_recall=1.0)
    q_nights = trig = steps = 0
    for d in sorted(days_of[c]):
        n = fa[c].get(d, 0)
        s.record_run(false_alarm=n > 0, run_on=d)
        for _ in range(n - 1):
            s.record_false_alarm(d)
        if rule == "nightly" or (rule == "on_change" and d in remediated[c]):
            s.step_at_boundary()
            steps += 1
        q_nights += s.rung == "QUARANTINED"
        trig += s.rung == RED_TRIGGER
    return {"final_rung": s.rung, "nights_quarantined": q_nights, "nights_red_trigger": trig, "steps": steps,
            "runs": s.runs, "false_alarms": s.false_alarms}


out = {"closure_chain_states": dict(states.most_common(8)), "checkers": {}}
for c in sorted(CHECKERS):
    d = sorted(days_of[c])
    out["checkers"][c] = {"first_receipt": d[0] if d else None, "last_receipt": d[-1] if d else None,
                          "run_days": len(d), "remediation_days": sorted(remediated[c]),
                          **{rule: replay(c, rule) for rule in ("never", "nightly", "on_change")}}
from adaptive_apex.health import self_test as ST  # noqa: E402
for name in ("drill_architecture", "drill_double_loop"):
    t = time.perf_counter()
    try:
        res = getattr(ST, name)()
        out[name] = {"seconds": round(time.perf_counter() - t, 3), "result": str(res)[:120]}
    except Exception as exc:  # noqa: BLE001
        out[name] = {"seconds": round(time.perf_counter() - t, 3), "error": f"{type(exc).__name__}: {str(exc)[:160]}"}
print(json.dumps(out, indent=1))
```

## STEP 3b — the recommendation, stated before any pre-registration (2026-11-20)

**Withdrawn first.** Addendum 1356 recommended (A), "yes for both", on the
ground that ARCHITECTURE cannot freeze a loop and DOUBLE_LOOP is about 60
nights from any freeze. *(Dated retraction, 2026-11-20, session A14: that
ground was not checked against the code. No suite is any number of nights from
a freeze, because nothing steps the ladder (step 1.0), and a suite started at
zero would have shed five false alarms (A1).)*

**Recommended for R-CL114-1: (E).** Enrol both checkers for the count and the
drills, with each record carried in from its checker's first receipt, and
declare both not eligible for RED until CL-914 is ruled.

The reasons, each from a step above:

1. **It is the only enrolment whose effect does not depend on a mechanism
   nobody has ruled.** (A') and (B') do the same as (E) tonight. They differ
   only on the day stepping is built, and on that day (A') opens a freeze of
   `spawn_and_judge` with no further ruling (step 1 again, "(A') and (B')
   against (E)").
2. **The one checker that could freeze has a record against it.** All seven
   DOUBLE_LOOP REDs on record are one question, and its order is on the
   false-alarm ledger (step 1.1). With the record carried it is already
   quarantined (K1).
3. **It repairs what (C) loses.** Five false alarms are charged to nothing
   today (C1) and neither drill runs (C3). Step 2.3 supports carrying a record
   into a new name and gives no support for shedding it.
4. **The literature does not supply the number that would justify authority.**
   No source read gives a run count, a false-alarm rate for an automated stop,
   or a revocation rule (step 2.2). Sixty clean runs bound a rate at about 1 in
   20, not 1 in 370 (step 2.4). Granting eligibility now would rest on a figure
   that is chosen a priori and unmeasured.

**What (E) costs, stated.** A new not-eligible condition that must be pinned by
a test (E1). A one-time carry that must be re-runnable (K4) and must read the
ledger by checker (K3), with run counts of 70 and 62 (K2). DOUBLE_LOOP will read
QUARANTINED on two report lines from its first night (K1). ARCHITECTURE gains
nothing but the count and the drill, which is all (B') would give it too.

**Why not (C).** It is the cheapest, and it leaves the two checkers that file
RED outside every count the ladder keeps. If Hussain prefers to settle CL-914
first and enrol nobody until then, (C) is the consistent way to do that, and
nothing is lost operationally in the meantime (C2).

**Why not (A') or (B').** They are (E) with the freeze question left open.

**On layer 2 (CL-914), no recommendation is made here.** It is its own ask
with its own four steps. What this note can hand it: (S1) empties H10 of
meaning on the record; (S2) has no record to step on; (S0) is what runs today
and contradicts R-7's words. None of the three is ready to recommend, and a
fourth may be needed: a repair recorded where the ladder can read it.

**What step 4 will test, so the recommendation can fail.** Pre-registered in
the next commit, before any code:

- that under (E) no world produces an effective RED from either suite, under
  every stepping rule, including worlds built so that (A') does produce one;
- that the carry reproduces the replay's counts (70 runs and 2; 62 runs and 3)
  and is the same when run twice;
- that the arithmetic of step 2.4 survives false alarms that cluster, which
  they do on our record (PRODUCTIVE: 16 on one night).

If (E) lets an effective RED through in any world, or the carry is not
reproducible, the recommendation falls back to (C).

## STEP 4 — PRE-REGISTRATION (2026-11-20; committed before any gate code is written or run)

**What is simulated.** The refined set of step 3a, layer 1: (C), (A'), (B')
and (E), each under the three stepping rules of layer 2 (never, nightly, on a
change). Nothing is built in the estate. The gate drives the SHIPPED
`authority.SuiteRecord`, `authority_gate.effective_outcomes` and
`freeze_board.build_board`; an option is a thin wrapper of its own in the gate
script (which checkers have a suite, how a suite is seeded, and, for (E), a
not-eligible set consulted before `eligible_for_red`).

**The gate.** `scripts/mc_cl114_1_enrolment.py`, with an `R24` literal. It is
committed ALONE, after this section and before any scored run, and its blob is
pinned in the results commit. Results are committed separately.

**Seeds.** Fixed: 1141 and 20261120. Fresh: one seed chosen at run time,
never run before, printed with the results. If the fresh seed equals a fixed
one, a second fresh seed is added and that is stated.

**Worlds.** 2,000 a seed. Each is 400 nights for two checkers, ARCHITECTURE
(component 48, CROSS-CUTTING) and DOUBLE_LOOP (component 23, CREATION LOOP),
with:

- a true false-alarm rate per checker drawn log-uniform from 1/1000 to 1/10.
  Chosen a priori: it spans the floor's side (1/370) and the record's side
  (1 in 25, 1 in 38);
- false alarms either independent or CLUSTERED (half the worlds each). A
  clustered night charges a burst of 2 to 16 at once with the same expected
  count per night. The 16 is derived from data: PRODUCTIVE's largest night on
  the false-alarm ledger;
- a raw RED from each checker on a random 1 night in 12. Derived from data:
  DOUBLE_LOOP's 5 RED nights in 62 run days;
- a documented change on a random night in a quarter of the worlds, for the
  on-a-change rule;
- a carried history before night 1, drawn from the same rate over 60 to 80
  nights. Derived from data: the two checkers' 62 and 70 run days.

**Leg L (the live record).** The carry is run twice on the live stores,
read-only.

**Invariants, each with what it would change if it failed (materiality).**

| | Invariant | Bar, stated now | If it fails |
|---|---|---|---|
| I1 | Under (E), no world has an effective RED from either suite, under any stepping rule | exactly 0 worlds | (E) does not close the freeze path: the recommendation falls back to (C) |
| I2 | Under (A') with nightly stepping, some world DOES freeze `spawn_and_judge` from DOUBLE_LOOP | more than 0 worlds | then (A') and (E) do not differ even when stepping exists, and reason 1 of step 3b is void: the recommendation is restated as "no difference; choose on cost" |
| I3 | Under (B'), no world freezes any loop, and under nightly stepping some world has an unscoped effective RED | 0 freezes; more than 0 unscoped | a freeze under (B') would refute break B2 of step 1 |
| I4 | Leg L: the carry gives ARCHITECTURE 70 runs and 2 false alarms and DOUBLE_LOOP 62 runs and 3, twice | exact, both runs | the carry is not reproducible (K4): fall back to (C) |
| I5 | With suites started at ZERO instead of carried, the share of worlds in which a suite is ever eligible is HIGHER than with the record carried | higher on every seed | then shedding the record costs nothing measurable and break A1 is overstated; say so |
| I6 | Step 2.4's arithmetic: among independent worlds whose true rate is between 1/120 and 1/80, the share with a clean first 60 nights is within 0.10 of 0.55 | 0.45 to 0.65 | the arithmetic is wrong and 2.4 is corrected by dated note |
| I7 | Reported, NOT a bar: the same share among clustered worlds, and the share of all worlds ever eligible under each option and rule | none | none: it is the measurement step 2.4 said was missing |

**Plants (each must make the gate FAIL).**

- `--plant-eligible`: the not-eligible set emptied. I1 must fail.
- `--plant-no-step`: nightly stepping removed from (A'). I2 must fail.
- `--plant-wrong-carry`: the carry counts the estate's run days instead of the
  checker's own. I4 must fail.

**What is not tested, stated before the run.** Whether (E)'s count changes
what anyone does: that needs a person and time. Whether a nightly freeze that
resumes degrades anything for an owner who is not watching: grade E, step 2.2.
The cost of `drill_double_loop`: unmeasured (E2). Layer 2 is exercised as a
condition of layer 1 and is not judged here.

**Break-test of this pre-registration (drill step 14).**

- *Reused holdout:* the live record shaped the options (steps 1 and 1 again).
  It enters the gate only as leg L's exact-count check and as three stated
  parameters. No bar is fitted to it.
- *Hindsight labels:* a world's true rates are drawn before the nights are and
  are never read by the code under test.
- *Small N per cell:* 2,000 worlds a seed, 1,000 per dependence arm. I6's band
  holds about a twelfth of the independent worlds, roughly 80 a seed. That is
  why its bar is a band of 0.10 and not a point.
- *Uncounted trials:* one design. A bar changed after a run is a new trial and
  is recorded as one.
- *Cost differences:* none; no cost figure is touched.
- *A settled ruling it re-opens:* none. R-7 and H12 are read, not changed.
  CL-914 is not decided.
- *An existing module it duplicates:* none. The gate imports the shipped
  ladder, gate and board.

## STEP 4 — RESULTS (2026-11-20; recorded after the gate's own commit 7d44bbc4)

Gate `scripts/mc_cl114_1_enrolment.py`, blob `570c8acddf8f85e8f7ea683fc0bb4a71b0fb9b5a`,
unchanged since its commit. Run by A14 on 2026-11-20 with `--root` the live
tree, read-only. It had been compiled and not run before it was committed.
Fixed seeds 1141 and 20261120; fresh seed 1786129527, drawn at run time from
the operating system and never run before. No bar was changed.

| | Invariant | Bar | seed 1141 | seed 20261120 | fresh 1786129527 | Holds |
|---|---|---|---|---|---|---|
| I1 | (E): worlds with an effective RED, under never / nightly / on a change | 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | yes |
| I2 | (A') nightly: worlds that freeze `spawn_and_judge` | more than 0 | 1,281 of 2,000 | 1,262 | 1,276 | yes |
| I3 | (B'): worlds with any freeze; and worlds with an unscoped effective RED under nightly | 0; more than 0 | 0; 1,312 | 0; 1,256 | 0; 1,287 | yes |
| I4 | Leg L: the carry, twice | 70 and 2; 62 and 3 | exact, twice | exact, twice | exact, twice | yes |
| I5 | share of units ever eligible: started at zero against carried (the same under all three rules) | higher | 0.690 against 0.669 | 0.677 against 0.654 | 0.696 against 0.666 | yes |
| I6 | independent units with a true rate of 1/120 to 1/80: share with a clean first 60 nights | 0.45 to 0.65 | 0.539 (n 169) | 0.554 (n 186) | 0.546 (n 183) | yes |

**Verdict: PASS on all three seeds.**

**The plants, each on both fixed seeds, each FAILS as it must.**

- `--plant-eligible`: I1 fails. With the not-eligible set emptied, 1,690 and
  1,643 worlds have an effective RED under nightly stepping, and 320 and 320
  on a change.
- `--plant-no-step`: I2 fails, 0 worlds.
- `--plant-wrong-carry`: I4 fails; the carry reads 76 and 2, 76 and 3.

**I7, reported, not a bar.**

- *Clustered false alarms.* Among clustered units in the same rate band, the
  share with a clean first 60 nights is 0.944, 0.946 and 0.911 (n 142, 148,
  157), against 0.54 to 0.55 when independent.
- *Freezes of `spawn_and_judge` by option and rule* (worlds of 2,000; seeds in
  order): (A') nightly 1,281 / 1,262 / 1,276; (A') on a change 232 / 216 / 229;
  (A0) nightly 1,329 / 1,290 / 1,316; (C), (B') and (E): 0 under every rule;
  every option: 0 when nothing steps.
- *Ever eligible, by the shipped H12 gate:* (A') and (E) 0.654 to 0.669; (B')
  0.652 to 0.677; (A0) 0.677 to 0.696.

### What the results say

1. **(E) closes the path and (A') does not.** In about 64% of worlds (A')
   freezes the creation loop once stepping is nightly, and in about 11% even
   when stepping happens once on a documented change. Under (E) it is 0 in
   every world. Reason 1 of step 3b stands: the two options differ exactly
   when stepping exists.
2. **The shipped H12 gate is passed by most detectors, good or bad.** About
   two units in three are eligible at some night although their true rates are
   drawn from 1 in 1,000 to 1 in 10 and only the lowest fifth of that range is
   under 1/370. This is step 2.4's arithmetic at scale, and it bears on
   CL-914, not on which enrolment is chosen.
3. **Clustering makes the 60-night gate far easier to pass.** A checker whose
   false alarms come in bursts, with the same expected count, shows a clean 60
   nights about 93% of the time where an independent one does 55% of the
   time. Our record clusters (PRODUCTIVE: 16 on one night). Step 2.4 assumed
   independence and UNDERSTATED the exposure.
4. **Carrying the record matters less than step 1 said, and the note is
   corrected here.** *(Dated correction, 2026-11-20: break A1 read as if a zero
   start were the main exposure.)* I5 holds, and the gap is 2 to 3 points
   (0.68 to 0.70 against 0.65 to 0.67). In these worlds the carried history is
   60 to 80 nights at the same rate, and most units that become eligible do so
   on a clean stretch either way. Carrying is still right for a checker that
   HAS false alarms on record, as both of ours do, and the literature supports
   it (step 2.3). It is a small part of the protection. The not-eligible
   condition is the large part.

### Scenarios the research covered, checked against the gate

Covered: a record shed by renaming (I5); repeated looks at a fixed criterion
(I6, I7's eligibility shares); delayed promotion against immediate demotion
(the three stepping rules); authority bounded by scope (I3: ARCHITECTURE never
freezes). Not covered, as pre-registered: whether a count changes what anyone
does; whether a freeze that resumes nightly harms an owner who is not watching;
the cost of `drill_double_loop`.

### The ask as it now stands (for the assistant to present; nothing is built)

**R-CL114-1.** Enrol ARCHITECTURE and DOUBLE_LOOP as drill suites?

- **(E), recommended:** yes, for the count and the drills, each record carried
  in (70 runs and 2 false alarms; 62 runs and 3), and neither eligible for RED
  until CL-914 is ruled. Break-test: steps 1 and 1 again on the live record;
  gate PASS on three seeds, three plants RED.
- **(C):** no; enrol neither until CL-914 is ruled. Consistent, cheapest, and
  leaves five false alarms uncounted and both drills unrun.
- **(A') or (B'):** yes with eligibility left open. Not recommended: (A')
  freezes the creation loop in about 64% of simulated worlds the day nightly
  stepping exists, on a checker whose every RED on record was a false alarm.

**CL-914 is a separate ask** and is not ready: the ladder never steps; nightly
stepping empties quarantine of meaning; stepping on a documented change has no
record to read; and the H12 gate as shipped passes most detectors.

*Dated note, 2026-11-20 (session A14), under STEP 4 RESULTS: these results answer the pre-registration committed at 4d3ce8c5 ("STEP 4 — PRE-REGISTRATION", above), in the order pre-registration 4d3ce8c5, gate alone 7d44bbc4, results 396bd9ae. The results section named the gate commit and did not name the pre-registration commit; this note supplies it. No figure, bar or verdict is changed.*

# R-CL114-1 — BUILT, option (E) (session A14, 2026-11-20)

**The ruling.** RATIFIED by Hussain, verbatim "the ones which are ready are
ratified" (ledger 6d451fde, which lists CL-114 (E)). CL-914 is NOT ruled.

**What was built, against the costs STEP 3b stated.**

- *E1, the bar:* `authority.NOT_ELIGIBLE_FOR_RED` maps
  `architecture.append_only` and `double_loop.reask` to `CL-914`.
  `red_barred` is read FIRST by `SuiteRecord.eligible_for_red`, by
  `SuiteRecord.effective_outcome` and by `authority_gate.effective_outcomes`,
  so a barred suite's RED reads AMBER even at a RED_TRIGGER rung written into
  the ladder file by hand. `tests/test_cl114_1_enrolment.py`
  `test_the_bar_names_cl_914_and_emptying_it_needs_that_ruling` pins the map
  and says it is retired only by the ruling it names.
- *K2, K3, K4, the carry:* `false_alarms.carried_record` is a pure function of
  the harness ledger (the checker's OWN run days) and the false-alarm ledger
  (rows BY CHECKER, whatever their `suite`), replayed through the shipped
  `record_run` and `record_false_alarm` before a date the caller passes.
  `seed_carried`, called first in `apply_to_ladder` (the nightly's step 1),
  seeds a carried suite drilled tonight that was never carried and has counted
  nothing: on first enrolment, and again if the ladder file is lost.
  `SuiteRecord.carried_from` records where the record came from.
- *K1:* DOUBLE_LOOP enrols QUARANTINED, as the replay said.
- *The drills:* `self_test.run_self_test` runs `drill_architecture` and
  `drill_double_loop`; `false_alarms.SUITE_OF_CHECKER` maps both checkers,
  so their future false alarms are charged to a suite.
- *Retired deliberately:* `test_p1_is_switched_off_until_r_cl114_1_is_ruled`,
  struck in place with a dated note.

**Measured on this tree (derived from data, the live `data/health`, read-only,
2026-11-20 ~14:40Z; scratch script run twice in one process).**
`carried_record(..., before="2026-11-21")`: ARCHITECTURE 70 run days from
2026-09-07, 2 false alarms, AMBER_ONLY; DOUBLE_LOOP 62 run days from
2026-09-07, 3 false alarms, QUARANTINED; identical on the second run. This
is the pre-registered I4 exactly. *E2, measured:* `drill_double_loop` 0.050 s
(1 of 1), `drill_architecture` 0.0036 s (3 of 3). Not zero, and not material.

**Plants on a HEAD copy (git archive of 1df8812c).** The four RED plants fail;
the unbarred green twin passes. After the build: the new file 10 of 10, and
the focused set 120 passed.

**The pinned gate after the build, stated so nobody reads it as a
regression.** `scripts/mc_cl114_1_enrolment.py` (blob 570c8acd, unchanged)
re-run on seeds 1141 and 20261120 now prints FAIL: I1 and I4 hold, I6 holds
(0.5385, 0.5538), and I2, I3 and I5 read 0. The gate drives the SHIPPED
`eligible_for_red`, and the shipped ladder now bars both suites, so its (A'),
(B') and (A0) arms can no longer be built from shipped code: every arm
behaves as (E). The gate's verdict at 396bd9ae was a comparison of options
before a choice. It is not a standing check, nothing re-runs it (grep), and
it is not edited to accommodate the build (R3).

**What the mechanism does that no check requires (R3).** It keeps the two
checkers' record across a lost ladder file, and it bars a RED that a
hand-edited rung would otherwise let act. Neither is in any scenario.

**Left open:** CL-914 (F245), how a rung ever moves. Until then the bar is
the whole protection: STEP 4's result 4 says the carry is the small part.
