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
