# R-CL616-9: does an unqualified blind reader's referral reach Hussain's sitting while CL-616 leaves the role unheld? The four steps

F149-AGENT-ROLE-REGISTRY / CL-616 (raised by CL-1215's build, addendum 1786), session A13, worktree wt-A13,
2026-12-21. Asked by amos-assistant 2026-12-21. Prior note, read and not repeated:
`research/R-CL1215-blind-disagreement-escalates.md` (the referral, built ADVISORY). Related ask in flight:
`research/R-CL619-3-runner-failures-in-block-four-steps.md` (the same reader's block, looked at about
2026-12-26).


## Route (R4, with file and quote)

The claim, with file and quote: FIX_DRILL step 16, *"a disagreement takes a second reader; two disagreements send
the row to the sitting"*; `adaptive_apex/governance/blind_close.py` writes *"event": "referred", ... "to":
"sitting"* with `advisory` set; the CL-1215 note: *"whether an unqualified reader's disagreement should reach the
sitting while no model holds the role (CL-616) is Hussain's"*.

1. Our data: step 1 below (`data/governance/blind_reads.jsonl`).
2. Docstring: the referral is ADVISORY, as the read is.
3. Provenance: step 16 was written for QUALIFIED readers; the blind reader is not qualified (RP-BLIND-3's block is
   FILLING, 88 of 100). Clause (c): "advisory" explains why the referral decides nothing, never whether it should
   reach him.
4. Consumers: the close relay amos-assistant passes on; Hussain's sitting, if routed there.
5. What happened: 5 referrals, step 1.
6. Ledger: addendum 1786 raised it; no disposition (grep R-CL616-9: none).

## Differential

- **G-A, a routing gap:** referrals print in a relay and reach no one who acts.
- **G-B, a contamination risk:** a referral exists only where the FIRST read disagreed, so each one discloses a
  block member's grade before the block's one look, to whoever reads it.
Step 1 measures G-B's exposure (how many referrals, and whose block they touch).

## Gap

**Missing:** a ruled destination for a referral made by a reader that has not qualified. **Today:** it is written
`to: sitting` with `advisory` and printed in the close relay.

## Classification

What reaches Hussain's sitting, and whether an interim block result reaches him: his. No new number.

## Pre-mortem

Assume the ruling failed in a month. (i) Referrals reached the sitting, he acted on a few, and he then ruled on
the reader's block (R-CL619-3, its look) having seen part of its result: the peeking the block forbids, by the
person who rules on it. (ii) Referrals were held back, and a real wrong fix sat unreviewed for weeks. (iii) An
unqualified reader's referrals crowded his sitting and were ignored.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the store shows

`data/governance/blind_reads.jsonl` (2026-12-21): 5 `referred` events, dated 2026-12-18, 12-19 (three) and
12-21, about 1.7 a day since CL-1215 landed. Every read in the store is by `claude-opus-5-5`, the model whose
RP-BLIND-3 block holds 88 of 100 and is looked at about 2026-12-26. A referral needs a first-read disagreement;
a first read of a fresh row is a block member (one per row, the first 100), so **every referral so far discloses a
FAILING block member before the look.** (Counted here from event types only; no member's grade is read.)

### 1.2 The options, each broken alone

- **C1, referrals reach the sitting now, marked "unqualified reader".** Broken: each one tells the person who
  rules on the block (R-CL619-3, then its look) that a member failed, before the look: interim results reach the
  decision-maker (pre-mortem (i)). At about 1.7 a day, about 9 would reach him before the look.
- **C2, referrals stay advisory (relay only) until the reader qualifies.** Broken: a disagreement that is right (a
  wrong fix) reaches no one who acts until RP-BLIND-3 passes, which may be never (pre-mortem (ii)).
- **C3, referrals go to engineering, not the sitting: the row's builder (or the fix loop) re-checks the fix, and
  only a re-check that finds a defect reaches him, through the door as a fault.** Broken: it moves the step-16
  route for unqualified readers (step 16 says the sitting), and the builder who made the fix is not independent.
- **C4, referrals are HELD until the block's look, then reach the sitting together.** Broken: the same delay as C2
  for about five days, then C1's volume at once; after the look the block is no longer blind, so nothing is lost.

## 2. Step 2: sources at the breaks, fetched and quoted

ICH E9 fetched as a PDF (HTTP 200), its text extracted locally (pypdf); s. 4.5 (interim analysis) read in full.

| Grade | Source | Depth | Quote | Bearing |
|---|---|---|---|---|
| A | ICH E9, *Statistical Principles for Clinical Trials* (1998), s. 4.5, https://database.ich.org/sites/default/files/E9_Guideline.pdf | FULL TEXT | *"The execution of an interim analysis should be a completely confidential process because unblinded data and results are potent ially involved."* (spacing as extracted) | a referral is an interim result of the block (a member failed); C1 sends it to the person who rules on the block |
| A | ICH E9 s. 4.5, https://database.ich.org/sites/default/files/E9_Guideline.pdf | FULL TEXT | *"the procedures should also address the control of dissemination of interim trial results within the sponsor organisation."* | the decision-maker is the party E9 keeps interim results from; supports C3 / C4 over C1 |
| governing (internal, full text) | FIX_DRILL.md step 16 | FULL TEXT | *"a disagreement takes a second reader; two disagreements send the row to the sitting"* | argues the other way: step 16 names the sitting as the destination; it was written for a reader whose qualification is not in progress |

### 2.1 What the sources do to the step-1 options

- E9 s. 4.5 keeps interim results from the decision-maker while a trial runs. A referral is one; C1 breaks it
  until the block's look, and the same person then rules on R-CL619-3 and reads the look.
- Step 16 argues for the sitting as the destination; it does not say WHEN. C4 keeps its destination and moves only
  the timing to after the look; C3 changes its destination for an unqualified reader, which step 16 does not ask.
- C2's break (a right referral reaches no one) is not answered by any source; C4 bounds it to the days left in
  the block.

## 3. Step 3: refined options and the recommendation

### 3.1 What steps 1 and 2 leave standing

C1 breaks E9 s. 4.5 (interim results to the decision-maker). C3 changes step 16's destination, which no source
asks. C2 and C4 stand; C4 bounds C2's cost to the block's remaining days.

### 3.2 The refined options

- **C4' (the recommendation's mechanism):** while the reader's RP-BLIND-3 block is FILLING, a referral is
  recorded (`referred`, as built) and HELD: not printed in the close relay, not sent to the sitting. When the
  block is looked at, every held referral reaches the sitting together, each marked with the block's verdict
  (qualified or not). After the look, a referral goes to the sitting as it is made (step 16), marked the same
  way. Nothing is dropped.
- **C2' (the alternative):** referrals stay relay-only until the reader QUALIFIES; if it never does, never.

### 3.3 Break-test before adopting (addendum 411's seven items), on C4'

- Reused holdout: protects the block's one look from interim disclosure; nothing re-used.
- Hindsight labels: none.
- Small N per cell: about 9 referrals before the look at the recent rate; small, and all delivered after it.
- Uncounted trials: none; every referral is recorded and delivered.
- Cost differences: a wrong fix a referral would have caught waits until the look (about five days now).
- A settled ruling it re-opens: step 16's destination is kept; only its timing during a FILLING block moves, which
  is the question put to him.
- An existing module it duplicates: none; it gates the relay's print on `forward_block`'s status.

### 3.4 The recommendation

**C4': hold an unqualified reader's referrals while its block is FILLING (recorded, not relayed), and deliver
them all to the sitting at the block's look, each marked with the verdict; afterwards, deliver as made.**
Reason: every referral discloses a failing block member (step 1), and E9 s. 4.5 keeps interim results from the
decision-maker while the trial runs; he is that person twice over (R-CL619-3, then the look). The cost is about
five days' delay on about nine referrals. Change set when ruled: the close relay's referral print
(`blind_close`), its test.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl616_9_referral_hold.py` exists)

### 4.1 The question

Under C1, how many interim block disclosures reach the sitting before the look? Under C4', how long does a held
referral wait? It reads no recorded event: arrivals are simulated at step 1's measured rates.

### 4.2 The world

Block reads arrive as a Poisson process at r_read per day, r_read in {1.5, 2.4, 3.5} (2.4 measured, step 1 of
R-CL619-3); the block needs R more members, R in {12, 22} (12 as recorded; 22 if R-CL619-3's set-aside is ruled).
Referrals arrive as a Poisson process at r_ref per day, r_ref in {1.0, 1.7, 2.5} (1.7 measured, step 1), until the
look. D = 20,000 per cell.

### 4.3 The arms

C1: every referral before the look reaches the sitting (an interim disclosure). C4': every referral before the look
is held until the look; its wait is the look time minus its arrival.

### 4.4 Seeds

6169 and 20261221, and one fresh seed passed as `--seed`, refused if equal to either.

### 4.5 The decision rule (fixed now)

VOID unless, on every seed, the mean time to the look at r_read 2.4, R 12 lies within 1 day of 12 / 2.4 = 5 days.
**C4' is ADOPTED as the recommendation's evidence iff, on every seed and in every cell: (1) under C1 the chance of
at least one interim disclosure before the look is at least 0.90; and (2) under C4' the 95th percentile of a held
referral's wait is at most 14 days.** If (1) fails, interim disclosure is not the usual case and the
recommendation is restated as C1 marked "unqualified reader"; if (2) fails, the hold costs too much and C2' and C1
are re-weighed. 0.90 and 14 days are chosen a priori: "nearly always", and RP-COORD-1's own block length.

### 4.6 What is NOT claimed

Nothing about whether a referral is right; arrivals are modelled as Poisson at fixed rates.

## 5. Step 4 results, against the pre-registration at 854f69bc (gate committed alone at c3bf989f)

Gate `scripts/mc_cl616_9_referral_hold.py` at c3bf989f, seeds 6169, 20261221 and fresh 2026122117, D 20,000 per
cell; record `artifacts/gate/mc_cl616_9_referral_hold_run1.json`.

**Verdict by the pre-registered rule: C4 NOT ADOPTED**, on clause (2) in one cell. Not void: mean time to the look
at 2.4 reads a day with 12 left is 4.997 days. Clause (1) holds everywhere: under C1 at least one interim block
result reaches the sitting before the look with probability 0.948 to 1.0 in every cell (lowest 0.9483, fresh seed). Clause (2) fails ONLY at
1.5 reads a day with 22 members left (R-CL619-3's set-aside ruled and reads slowing): a held referral's
95th-percentile wait is 15.9 to 16.0 days, over 14.

| Reads a day, members left (r_ref 1.7, seed 6169) | Mean days to look | P(interim disclosure under C1) | C4' wait, 95th pct |
|---|---|---|---|
| 2.4, 12 (as measured) | 5.0 | 0.998 | 5.95 |
| 2.4, 22 | 9.2 | 1.000 | 9.95 |
| 1.5, 12 | 8.0 | 1.000 | 9.52 |
| 1.5, 22 | 14.7 | 1.000 | **15.98** |

### 5.1 What it does to R-CL616-9: the options re-weighed, as section 4.5 provides

C1 discloses an interim result of the block to the person who rules on it in at least 94.8% of cases in
every cell, which is what E9 s. 4.5 keeps from a decision-maker. C2' holds without bound. C4' holds within 14 days in
every cell but one, and at the measured rate within 6 to 10 days. **The recommendation is restated with its
limit: C4', hold an unqualified reader's referrals while its block is FILLING and deliver them at the look; the
gate did not adopt it, because if reads slow to 1.5 a day with the set-aside ruled, a held referral can wait about
16 days.** If he wants a bound, a cap (deliver at the look or after 14 days, whichever is first) is HIS number: it
is not tested here and would be a new figure in a decision path.

**Simulation leg:** scripts/mc_cl616_9_referral_hold.py (a gate with an R24 literal; C4 NOT ADOPTED on one cell)

**Own measurement:** measured on the live store (`data/governance/blind_reads.jsonl`), derived from data, step 1,
event types only.

**Agreement:** the source (E9 s. 4.5: interim results are kept from the decision-maker), our measurement (every
referral discloses a failing member of the FILLING block) and the simulation (C1 discloses before the look with
probability at least 0.948) agree that C1 is unsafe until the look. They DISAGREE on C4's cost: at the measured rate
the hold is 6 to 10 days, but the gate's slowest cell exceeds its 14-day bar, so the hold is recommended with that
limit stated, not as adopted.
