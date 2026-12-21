# R-CL616-8: how is RP-COORD-1's forward block scored now that part of its evidence is lost? The four steps

F149-AGENT-ROLE-REGISTRY / CL-616 (raised by CL-1341's build, addendum 1786), session A13, worktree wt-A13,
2026-12-21. Asked by amos-assistant 2026-12-21 (four steps before any ask). RP-COORD-1's forward block is RULED
(Hussain, "yes", dated note under addendum 1185, a8038cde): *"14 days from the day the duties start, S3 labelled
by a reader other than A1 and amos-assistant"*. Prior notes, read and not repeated:
`research/R-CL1341-coord-events-kept.md` (the keeper), `research/R-CL616-role-2-coordinator.md` (sections 6,
10.5, 10.6: the block's design and baseline). Measurement: `research/R-CL616-8-gate/step1_measure.py` and log.

**The block is not scored here.** Nothing below computes S1-S4 on the block or a verdict; the counts are events
per day and direction only.


## Route (R4, with file and quote)

The claim, with file and quote: `adaptive_apex/governance/coord_speed.py`, `score_block`: the verdict needs *"S3
is not labelled by the independent reader"* cleared and S1, S2, S4 read over `window(events, day0, BLOCK_DAYS)`;
`research/R-CL1341-coord-events-kept.md` section 13: *"whether the block can still be scored on what remains ...
That is not settled here; it is raised."*

1. Our data: step 1 below (`data/governance/coord_events.jsonl`, and every project folder's transcripts).
2. Docstring: `score_block` reads whatever events the window holds; it has no completeness test.
3. Provenance: `BLOCK_DAY0` 2026-11-13T20:09Z, `BLOCK_DAYS` 14, `S3_PASS_MAX` 8 ruled; `BASELINE` (S1 median 14
   min, S2 p75 300 min, S3 25 genuine in 24 days) *"derived from data (2026-10-15 to 2026-11-12)"* and kept in
   code, so the baseline FIGURES survive though most baseline events do not. Clause (c): the keeper's existence
   explains why later events survive, never whether the block's are complete.
4. Consumers: `agent_roles.assign` refuses every model for the coordinator until the block is scored and
   recorded.
5. What happened: step 1.
6. Ledger: addendum 1786 raised it; no disposition (grep R-CL616-8: none).

## Differential

- **G-A, age deletion (the CL-1341 reading):** the oldest block days were swept by the 30-day transcript
  cleanup. Predicts the EARLIEST days missing.
- **G-B, one transcript missing:** a single coordinator transcript covering part of the block is absent.
  Predicts a contiguous gap anywhere, with other sessions' events still present.
Step 1 separates them.

## Gap

**Missing:** a ruled scoring for a fixed block whose event record is incomplete. **Today:** `score_block` would
score whatever the window holds, with no mark that half its inbound traffic is absent.

## Classification

How a block HE ruled is scored: his. Not money, order, universe or compliance. No new number in any option
except where stated.

## Pre-mortem

Assume the ruling failed in a month. (i) The block was scored on the surviving half and passed because the
missing half held the chases S3 counts. (ii) A fresh block was ordered and its events were lost the same way,
because `keep` runs only when someone runs it (addendum 1786's LIMIT, "no scheduler"). (iii) The coordinator
stayed unassigned for weeks while the block waited.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the store shows

`research/R-CL616-8-gate/step1_measure.log` and a direction count (2026-12-21): 13,762 kept events, oldest
2026-11-06, newest 2026-12-20. Per day of the block, by direction (`in` = messages reaching the coordinator,
`human` = Hussain's turns):

| Days | in per day | human per day | out per day | reply per day |
|---|---|---|---|---|
| 11-13 (DAY 0, part) | 236 | 147 | 316 | 339 |
| 11-14, 11-15 (weekend) | 2, 0 | 12, 1 | 3, 0 | 14, 1 |
| 11-16 to 11-20 | 132 to 417 | 59 to 138 | 138 to 433 | 165 to 370 |
| **11-21 to 11-27** | **0 to 3** | **0** | 1 to 7 | 38 to 43 |
| 11-29 to 12-04 (after the block) | 72 to 221 | 7 to 147 | 60 to 227 | 96 to 300 |

G-A is refuted: the EARLIEST block days survive in full. G-B fits: from 11-21 to 11-27 (the block's last seven
days) the coordinator's inbound traffic and Hussain's turns are absent while about 40 replies a day remain (other
sessions'). A search of every project folder's transcripts for a cross-session message dated 11-22 to 11-26 found
none. **Half the block (days 8 to 14) has no inbound or human record: S2 (ask to hearing back) and S3 (his status
chases, read from his turns) cannot be measured there at all.** S1 and S4 can be computed but would read a
quiet week, not the coordinator's.

### 1.2 The options, each broken alone

- **B1, score the block on what remains, as ruled.** Broken: S3's bar (at most 8 genuine chases in 14 days)
  applied to 7 days that carry his turns is lenient by construction, and S2 is drawn from the first half only;
  a PASS would rest on half a block with no mark.
- **B2, score the first seven days and pro-rate the bars (S3 at most 4 in 7 days).** Broken: 4 is a NEW number in
  a decision path (8 x 7/14), and a 7-day window was never ruled; it re-opens a8038cde's 14 days.
- **B3, record the block UNSCORABLE (its evidence incomplete, the missing days named) and run a fresh 14-day
  block from a new DAY 0, on events kept daily.** Broken: the coordinator stays unassigned 14 more days at
  least; and the keep runs only when someone runs it, so without a daily keep the new block can lose its
  evidence the same way (pre-mortem (ii)).
- **B4, keep the block and look for the missing transcript.** Searched (every project folder): none found.
  Broken: nothing left to find on this machine.

## 2. Step 2: sources at the breaks, fetched and quoted

ICH E9 fetched as a PDF (HTTP 200) and its text extracted locally (pypdf); s. 5.3 read in full.

| Grade | Source | Depth | Quote | Bearing |
|---|---|---|---|---|
| A | ICH E9, *Statistical Principles for Clinical Trials* (1998), s. 5.3, https://database.ich.org/sites/default/files/E9_Guideline.pdf | FULL TEXT | *"A trial may be rega rded as valid, nonetheless, provided the methods of dealing with missing values are sensible, and particularly if those methods are pre-defined in the protocol."* (spacing as extracted) | RP-COORD-1's block pre-defined NO method for missing days, so any method chosen now is chosen after the loss is known |
| A | ICH E9 s. 5.3, https://database.ich.org/sites/default/files/E9_Guideline.pdf | FULL TEXT | *"An investigation should be made concerning the sensitivity of the results of analysis to the method of handling missing values, especially if the number of missing values is substantial."* | half the block is missing: substantial; B1 and B2 each need a sensitivity analysis the block cannot supply (the missing half has no events to vary) |
| governing (internal, full text) | ARCH-06 §46, vault `01-architecture/S46-probability-and-stress-assessment.md` | FULL TEXT | *"A requirement that cannot be measured is recorded as unmeasurable with the reason, and is not treated as met."* | the estate's own rule for an unmeasurable requirement: B3's form (stated for strategy evidence; carried here by analogy, not as binding) |
| A | Nosek, Ebersole, DeHaven & Mellor 2018, *The preregistration revolution*, PNAS 115(11) | NOT FETCHED, NOT USED | none | cited by the CL-1341 note; not re-read |

### 2.1 What the sources do to the step-1 options

- E9 makes a missing-data method valid chiefly when PRE-DEFINED; RP-COORD-1's ruling defined none. B1 (score the
  remainder) and B2 (pro-rate) are both methods chosen after the loss, and E9's sensitivity test cannot be run:
  the lost half holds no events to vary.
- §46's rule, by analogy, says an unmeasurable requirement is recorded as such and not treated as met: B3's form.
- None of the sources answers pre-mortem (ii); that is a mechanism, the daily keep.

## 3. Step 3: refined options and the recommendation

### 3.1 What steps 1 and 2 leave standing

B4 is exhausted. B1 and B2 are missing-data methods chosen after the loss, with no sensitivity analysis possible
(E9 s. 5.3); B2 also needs a new number. B3 stands, and its own break (pre-mortem (ii)) names what it needs.

### 3.2 The refined options

- **B3' (the recommendation's mechanism):** record RP-COORD-1's first block UNSCORABLE, with its reason (block days
  8-14, 2026-11-21 to 11-27, carry no inbound or human events; no transcript holds them), never PASS or FAIL;
  then a fresh 14-day block from a DAY 0 Hussain names, under every ruled figure unchanged (14 days, S3 at most
  8, the BASELINE table kept in code), and with two things fixed BEFORE it starts, as E9 asks: (a) `keep` run
  daily by a scheduled task, so the block's events are kept as they happen; (b) a pre-defined missing-day rule: a
  block day with no inbound and no human event while other sessions record events is MISSING, and a block with
  any MISSING day is UNSCORABLE, not scored.
- **B1' (the alternative):** score the 14-day window as it stands, marked PARTIAL with the missing days named.

### 3.3 Break-test before adopting (addendum 411's seven items), on B3'

- Reused holdout: the first block is not scored, so nothing is looked at twice.
- Hindsight labels: S3's labels are drawn for the NEW block's candidates only.
- Small N per cell: the new block is the ruled 14 days, complete by rule (b).
- Uncounted trials: the first block is recorded UNSCORABLE, not discarded; it counts as one block run.
- Cost differences: 14 more days without an assigned coordinator role (the role is unassigned today either way:
  the first block was never labelled).
- A settled ruling it re-opens: a8038cde's block (its days and bars are kept; only which 14 days is asked), and
  the keep's "no scheduler" LIMIT (addendum 1786), which (a) closes.
- An existing module it duplicates: none; (a) schedules `tools/coord_speed.py keep`; (b) is a check inside
  `score_block`.

### 3.4 The recommendation

**B3': record the first block UNSCORABLE (days 2026-11-21 to 11-27 have no inbound or human record), and run a
fresh 14-day block from a DAY 0 he names, with every ruled figure unchanged, once a daily `keep` is scheduled and a
missing-day rule is fixed before it starts.** Reason: half the block cannot be measured, the block pre-defined
no missing-data method, and E9 s. 5.3 makes a method chosen after the loss weak where the loss is substantial; a
PASS on the surviving half would rest on the half that held fewer of his turns. Change set when ruled:
`coord_speed.score_block` (UNSCORABLE on a missing day), a scheduled task for `keep` (a `.claude`/scheduler act,
his), the block's new DAY 0 (his).

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl616_8_partial_block.py` exists)

### 4.1 The question

How often does B1' (score the window as it stands, half its days unrecorded) PASS a coordinator whose full
14-day S3 count FAILS the ruled bar (more than 8 genuine chases)? It reads no recorded event: S3 is simulated.

### 4.2 The world

Hussain's genuine status chases arrive as a Poisson process, mean m per 14 days, m in {4, 6, 8, 10, 12, 16, 20},
uniform over the 14 days. The record keeps days 1-7 only (step 1: days 8-14 carry no human turns). D = 50,000
blocks per m.

### 4.3 The arms

FULL: S3 = chases over 14 days, PASS iff at most 8 (`S3_PASS_MAX`, ruled). B1': S3 = chases on the recorded days
1-7, PASS iff at most 8. TRUTH: FULL's verdict.

### 4.4 Seeds

6168 and 20261221, and one fresh seed passed as `--seed`, refused if equal to either.

### 4.5 The decision rule (fixed now)

VOID unless, on every seed, FULL passes at m 4 in at least 0.95 of blocks (the bar admits a quiet coordinator).
**B3' is ADOPTED as the recommendation's evidence iff, on every seed, among blocks whose FULL verdict is FAIL, B1'
returns PASS in at least 0.30 of them at some m in {10, 12, 16}.** If not, scoring the surviving half rarely
flips a failing block and the recommendation is restated as B1' marked PARTIAL. 0.30 is chosen a priori: nearly
one failing coordinator in three passed by the loss alone.

### 4.6 What is NOT claimed

Nothing about S1, S2 or S4, nor about the real coordinator's chase rate (no event is read); chases are modelled
as uniform over days, which a real block with weekends is not.

## 5. Step 4 results, against the pre-registration at c03dd21e (gate committed alone at 20ba2b21)

Gate `scripts/mc_cl616_8_partial_block.py` at 20ba2b21, seeds 6168, 20261221 and fresh 2026122116, D 50,000 per m;
record `artifacts/gate/mc_cl616_8_partial_block_run1.json`.

**Verdict by the pre-registered rule: B3 ADOPTED** on every seed. Not void: the full block passes a coordinator at
m 4 in 0.978 / 0.979 / 0.978 of blocks.

| Chases per 14 days, m (seed 6168) | Full block passes | Recorded half passes | Half passes, of truly failing blocks |
|---|---|---|---|
| 8 | 0.595 | 0.980 | 0.950 |
| 10 | 0.331 | 0.932 | **0.899** |
| 12 | 0.156 | 0.846 | **0.818** |
| 16 | 0.022 | 0.591 | **0.582** |

Scored on the half the record kept, the ruled bar passes about four in five coordinators who fail it over the
full 14 days (m 12), and more than half at m 16, twice the ruled ceiling. The loss alone would decide the verdict.

### 5.1 What it does to R-CL616-8

**The recommendation stands: B3', the first block recorded UNSCORABLE (days 2026-11-21 to 11-27 have no inbound or
human record), and a fresh 14-day block from a DAY 0 he names, every ruled figure unchanged, once `keep` is
scheduled daily and a missing-day rule is fixed before it starts.**

**Simulation leg:** scripts/mc_cl616_8_partial_block.py (a gate with an R24 literal; B3 ADOPTED)

**Own measurement:** measured on the live store (`data/governance/coord_events.jsonl`) and every project folder's
transcripts, derived from data, step 1; no block figure computed.

**Agreement:** the source (ICH E9 s. 5.3: a missing-data method is valid chiefly when pre-defined, with a
sensitivity analysis where the loss is substantial), our measurement (the block's last seven days carry no
inbound or human record, and no transcript holds them) and the simulation (scoring the recorded half passes 82%
of truly failing blocks at m 12) agree on B3'. Where they could disagree: the simulation models chases as
uniform over days, and step 1's first week included a quiet weekend; that would make the recorded half quieter
still, which strengthens the same conclusion.
