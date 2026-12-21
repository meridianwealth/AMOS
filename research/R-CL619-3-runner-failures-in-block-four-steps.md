# R-CL619-3: are the 10 runner failures already inside R-CL619-2's forward block set aside? The four steps

F149-AGENT-ROLE-REGISTRY / CL-616 (raised by CL-1212's build, addendum 1786), session A13, worktree wt-A13,
2026-12-21. Asked by amos-assistant 2026-12-21 ("Hussain wants every ruling put to him to have gone through the
four steps first"). R-CL619-2 is Hussain's (*"yes but let's have a starting point with quick reads"*, dated note
under addendum 1162), so the set-aside is his. Prior notes, read and not repeated:
`research/R-CL1212-blind-run-not-completed.md` (the build that records a run that never completed as NOT RUN),
`research/R-CL619-close-blind-read.md` section 8 (the block's design). Measurement:
`research/R-CL619-3-gate/step1_measure.py` and its log (live store, 2026-12-21).

**THE BLOCK IS NOT LOOKED AT HERE.** RP-BLIND-3 is looked at once, at 100 reads (Armitage, McPherson and Rowe
1969, already cited by `forward_block`). Nothing in this note reads, counts or prints a block member's grade.
Every figure below is a count, a date, a return code or arithmetic on the bar.


## Route (R4, with file and quote)

The claim, with file and quote: `adaptive_apex/governance/agent_roles.py`, `forward_block`: *"a member recorded
as a read before runs that did not complete were recorded NOT RUN (a non-zero return code) is NAMED, never moved:
setting it aside re-opens the pre-registered block and is Hussain's (R-CL619-2)"*.

1. Our data: step 1 below (`data/governance/blind_reads.jsonl`).
2. The docstring declares the 10 and names the decision as his.
3. Provenance: RP-BLIND-3's bar 0.60 is ruled (R-CL619-2, addendum 1162); `FORWARD_BLOCK_N` 100 likewise. The
   scope of the rule is *"each a fresh fixed fault read once on the tree before its fix"*: a READ. Clause (c):
   naming the 10 explains that they exist, never what they do to the verdict.
4. Consumers: `forward_block` (prints the block); the RP-BLIND-3 Qualification a session records from it; the
   blind reader's role assignment (`agent_roles.assign`).
5. What happened: step 1.
6. Ledger: addendum 1786 raised it; no disposition (grep R-CL619-3: none).
Clause (a): the ruled block's definition (a read) and its first 10 runner failures' record (rc 1, no model, USD
0.00) disagree on whether those 10 are reads. That is the finding.

## Differential

- **G-A:** the 10 are reader failures and belong in the block (no set-aside owed).
- **G-B:** the 10 are runner failures (the model was never reached) and are outside what the block was ruled to
  measure.
Separating evidence (CL-1212's step 1, recounted here): each of the 10 carries `returncode` 1, `cost_usd` 0.0 and
`model_ids` []: no model answered. G-B.

## Gap

**Missing:** a ruled treatment of 10 non-reads already counted as members of a fixed, once-looked block. **Today:**
each counts as a failed read, at positions 6-10 and 29-33.

## Classification

A change to how a block HE ruled is scored: his. Not money, order, universe or compliance. No new number.

## Pre-mortem

Assume the ruling failed in a month. (i) It was taken AFTER the block completed, so it was taken knowing the
result: the peeking the block exists to prevent. (ii) The set-aside was read as licence to drop any inconvenient
member later. (iii) A restart threw away 78 valid reads and the reader stayed unqualified for weeks.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the store shows

`research/R-CL619-3-gate/step1_measure.log`: 672 rows (read 95, not_run 105, planned 372, intent 95, referred 5);
every read by `claude-opus-5-5`. The block holds **88 of 100** members, members dated 2026-11-12 to 2026-12-21.
The 10 runner failures sit at positions 6-10 (2026-11-12 and 13) and 29-33 (2026-11-19 and 20): two bursts, the
shape of an environment outage, not of a reader. 33 reads by the model since 2026-12-07, about 2.4 a day, so the
last 12 members land around 2026-12-26 and the block is then looked at.

The bar, as arithmetic (Wilson lower 95% >= 0.60, `role_cases.wilson_lower`): at n 100 the least passing count is
70 (0.700); at n 90 it is 64 (0.711).

### 1.2 The options, each broken alone

- **A1, set the 10 aside; the block fills to 100 completed reads from the next distinct rows.** Bar for the
  reader: 70 of 100 real reads, as ruled. Broken: the block completes about 10 reads later (about 4 days at the
  recent rate), and a pre-registered sample is changed after it started; the exclusion criterion (rc 1, no
  model, USD 0.00) is a property of the RUN, recorded before any grade, so it does not select on outcome.
- **A2, keep them as failed reads (today).** Bar for the reader: 70 passes among the 90 real reads, 0.778,
  against the ruled 0.70. Broken: the block grades the runner's two outages as the reader's errors; the bar
  silently rises by 7.8 points.
- **A3, keep the 10 slots but score the block on the 90 completed reads (n 90).** Bar: 64 of 90, 0.711. Broken:
  completes on schedule, but the ruled n (100) becomes 90 and the Wilson interval widens; a third reading of
  "the first 100".
- **A4, restart a fresh 100-read block.** Broken: discards 78 completed reads (gathered over 39 days, 2026-11-12 to 2026-12-21) for a defect confined to 10 identifiable rows.

## 2. Step 2: sources at the breaks, fetched and quoted

ICH E9 was fetched as a PDF (HTTP 200) and its text extracted locally from the saved bytes (pypdf, 39 pages);
section 5.2.1 read in full. Fergusson et al. 2002 (BMJ 325:652) was refused (BMJ 403, PMC bot-check): NOT USED.

| Grade | Source | Depth | Quote | Bearing |
|---|---|---|---|---|
| A | ICH E9, *Statistical Principles for Clinical Trials* (1998), s. 5.2.1, https://database.ich.org/sites/default/files/E9_Guideline.pdf | FULL TEXT | *"There are a limited number of circumstances that might lead to excluding randomised subjects from the full analysis set including the failure to satisfy major entry criteria (eligibility violations), the failure to take at least one dose of trial medication and the lack of any data post randomisation. Such exclusions should always be justified."* | a run that never reached a model is a member that received no "dose" and yielded no data: excludable, with a justification |
| A | ICH E9 s. 5.2.1, https://database.ich.org/sites/default/files/E9_Guideline.pdf | FULL TEXT | conditions for exclusion without bias: *"(ii) the detection of the relevant eligib ility violations can be made completely objectively; (iii) all subjects receive equal scrutiny"* and the warning *"if the data are unblinded prior to this scrutiny, emphasising the importance of the blind review"* (spacing as extracted) | the criterion (rc 1, no model id, USD 0.00) is objective and applied to every member; and it must be decided BEFORE the block's one look, blind to the grades |
| A, argues the other way | ICH E9 s. 5.2.1, https://database.ich.org/sites/default/files/E9_Guideline.pdf | FULL TEXT | *"The intention-to-treat (see Glossary) prin ciple implies that the primary analysis should include all randomised subjects."* and *"Preser vation of the initial randomisation in analysis is important in preventing bias"* | the case for A2/A3: keep every member as allocated |
| A | Armitage, McPherson & Rowe 1969, JRSS A 132(2) | NOT FETCHED, NOT USED | none | already cited by `forward_block`; the peeking argument stands on ICH E9's blind-review sentence here |
| A | Fergusson, Aaron, Guyatt & Hébert 2002, BMJ 325:652 | REFUSED (403, bot-check), NOT USED | none | — |

### 2.1 What the sources do to the step-1 options

- ICH E9 names exactly this case as an admissible exclusion (*"the lack of any data post randomisation"*), on
  two conditions the 10 meet: an objective criterion (return code, no model, no spend, all recorded at run time)
  applied to every member, and a decision taken before unblinding. That supports A1 and makes TIMING part of
  the option: A1 is sound only if ruled before the block's one look (about 2026-12-26 at the recent rate).
- The intention-to-treat sentence is the argument for A2 and A3. It protects against exclusions that could
  depend on the outcome; here the outcome (a grade) does not exist for the 10, since no model answered. A3 keeps
  the slots and loses ten observations; A2 counts non-observations as failures, which neither principle asks.
- A4 has no source; E9 treats such members by exclusion, not by restarting the trial.

## 3. Step 3: refined options and the recommendation

### 3.1 What steps 1 and 2 leave standing

A2 counts ten non-observations as failures, which neither ICH E9's exclusion rule nor its intention-to-treat
principle asks (no grade exists for them). A4 has no source and discards 78 completed reads. A1 and A3 stand,
and both are sound only if fixed BEFORE the block's one look.

### 3.2 The refined options

- **A1' (the recommendation's mechanism):** a member whose run record shows it never reached a model
  (`returncode` non-zero, `model_ids` empty, `cost_usd` 0.0, all written at run time) is set aside from
  RP-BLIND-3's block by that criterion alone, for the 10 already recorded and for any later one; the block takes
  the next distinct rows until it holds 100 completed reads; n 100 and the bar 0.60 unchanged. CL-1212's build
  already keeps new non-runs out of the block (NOT RUN), so A1' only makes the first 10 match it.
- **A3' (the alternative):** keep 100 slots, score on the 90 completed reads (least passing count 64, 0.711).
  No delay, but the ruled n becomes 90 and the interval widens.

### 3.3 Break-test before adopting (addendum 411's seven items), on A1'

- Reused holdout: none; nothing is looked at (the block is FILLING, 88 of 100, and this note reads no grade).
- Hindsight labels: the criterion is a property of the run recorded when it ran, not a grade. It is fixed here,
  before the look; ruled after the look it would fail this item, so its validity has a date (about 2026-12-26).
- Small N per cell: n stays 100 (A3' would make it 90).
- Uncounted trials: the 10 stay in the record, named (`runner_failures`); their spend is counted (USD 0.00).
- Cost differences: about 10 more reads at the close's per-read spend, inside the day caps already ruled.
- A settled ruling it re-opens: R-CL619-2's block membership, which is exactly the question put to him; its n
  and bar are not re-opened.
- An existing module it duplicates: none; it reuses `forward_block`'s `runner_failures` list as the set-aside.

### 3.4 The recommendation

**A1': set the 10 aside by the run-record criterion (no model reached: non-zero return code, no model id, USD
0.00), ruled BEFORE the block's one look; the block fills to 100 completed reads, n and bar unchanged.** Reason:
ICH E9 s. 5.2.1 names *"the lack of any data post randomisation"* as an admissible exclusion when the criterion
is objective, applied to every member, and fixed before unblinding, and all three hold here; keeping them (A2)
raises the reader's real bar from 0.70 to 0.778 for two runner outages. The cost is about ten reads (about four
days at the recent 2.4 a day). **If he has not ruled when the block reaches 100, the recommendation lapses**: the
look must then run on the block as recorded (A2), because a set-aside decided after the look is the hindsight
exclusion E9 warns against. Change set when ruled: `forward_block` (skip a member meeting the criterion; keep it
named), its test.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl619_3_block_set_aside.py` exists)

### 4.1 The question

For a reader of known true accuracy, how often does each option qualify it (Wilson lower 95% >= 0.60, RP-BLIND-3's
rule, `role_cases.wilson_lower`)? It reads no recorded grade: every read is simulated.

### 4.2 The world

A reader whose every completed read passes with probability p, independently; p in {0.55, 0.60, 0.65, 0.70, 0.75,
0.80, 0.85}. The 10 runner failures sit at block positions 6-10 and 29-33 as recorded (step 1). D = 20,000 blocks
per p.

### 4.3 The arms

A2 (today): 100 slots, the 10 scored as failures, 90 simulated reads. A1': 100 simulated completed reads. A3': 90
simulated completed reads, scored at n 90.

### 4.4 Seeds

6193 and 20261221, and one fresh seed passed as `--seed`, refused if equal to either.

### 4.5 The decision rule (fixed now)

VOID unless, on every seed, A1' qualifies a reader at p 0.55 in at most 5% of blocks (the bar's own error, a
sanity check on the rule). **A1' is ADOPTED as the recommendation's evidence iff, on every seed: (1) at some p in
{0.70, 0.75, 0.80}, A2 qualifies the reader at least 0.10 less often than A1'; and (2) at p 0.60 A1' qualifies at
most 0.05.** If (1) fails, keeping the 10 costs a qualified reader little and the recommendation is restated as
A2 (no set-aside). A3' is reported beside A1' and not adopted by this gate. 0.10 and 0.05 are chosen a priori:
0.05 is the two-sided interval's own tail; 0.10 is "one qualified reader in ten failed by the runner".

### 4.6 What is NOT claimed

Nothing about the reader's real accuracy (no grade is read); reads are modelled as independent, which a real
block of related fault rows need not be.

## 5. Step 4 results, against the pre-registration at 768ebada (gate committed alone at 72b8658a)

Gate `scripts/mc_cl619_3_block_set_aside.py` at 72b8658a, seeds 6193, 20261221 and fresh 2026122115, D 20,000
blocks per p; record `artifacts/gate/mc_cl619_3_block_set_aside_run1.json`.

**Verdict by the pre-registered rule: A1 ADOPTED** on every seed. Not void: A1' qualifies a p-0.55 reader in
0.002 of blocks. T-BAR holds: at p 0.60, A1' qualifies 0.024 / 0.025 / 0.024 (at most 0.05). P-PENALTY holds:

| True accuracy p (seed 6193) | A1' set aside | A2 keep as failures | A3' score on 90 |
|---|---|---|---|
| 0.65 | 0.179 | 0.007 | 0.135 |
| 0.70 | 0.552 | 0.066 | 0.456 |
| 0.75 | 0.896 | **0.323** | 0.836 |
| 0.80 | 0.993 | 0.751 | 0.983 |

A reader who passes 75% of its reads is qualified nine times in ten under A1' and about one time in three under
A2: the runner's two outages cost a competent reader about 0.57 of its chance (0.896 - 0.323 at p 0.75), while
A1' keeps the bar's own error at p 0.60 to 2.5%. A3' sits between, at the price of n 90.

### 5.1 What it does to R-CL619-3

**The recommendation stands: A1', the 10 set aside by the run-record criterion (non-zero return code, no model
id, USD 0.00), the block filled to 100 completed reads, n 100 and bar 0.60 unchanged, ruled BEFORE the block's
one look.** The block held 88 of 100 on 2026-12-21 and fills at about 2.4 reads a day, so the look comes about
2026-12-26; ruled after it, the recommendation lapses and the block is looked at as recorded.

**Simulation leg:** scripts/mc_cl619_3_block_set_aside.py (a gate with an R24 literal; A1 ADOPTED)

**Own measurement:** measured on the live store (`data/governance/blind_reads.jsonl`), derived from data, step 1,
blind to every grade.

**Agreement:** the source (ICH E9 s. 5.2.1: no-data members are excludable by an objective rule fixed before
unblinding), our measurement (the 10 never reached a model; they sit in two outage bursts; the block is not yet
looked at) and the simulation (keeping them cuts a p-0.75 reader's qualification from 0.896 to 0.323 while
A1' holds the bar's error at 2.5%) agree on A1'. They disagree only with the intention-to-treat reading (keep
every allocated member), which protects against outcome-dependent exclusion; there is no outcome for these 10.
