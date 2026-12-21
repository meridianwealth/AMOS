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

**Four-step: step 1 of 4**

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
