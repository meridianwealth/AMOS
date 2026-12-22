# R-CL1215: a blind read that disagrees at close is printed and dropped (F149 / CL-1215, session A13, 2026-12-18)

Needs a ruling: **no** for the build (the row's own cell: *"the build follows FIX_DRILL step 16 as written"*). Whether
an unqualified reader's disagreement should reach the sitting while no model holds the role (CL-616) is Hussain's.
The referral is built ADVISORY, as the read itself is, and the question is raised through amos-assistant.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/blind_close.py` `run_close` (at 45eb5511): one read
per row, then `continue`. `report_lines` prints `"DISAGREES"` and nothing follows. `FIX_DRILL.md` step 16: *"a
disagreement takes a second reader; two disagreements send the row to the sitting"*.

**Step that answered: 2 (the failing thing's own docstring)** against the drill text it implements. The close's
blind read (CL-619) is the only route that runs step 16 since 2026-10-06 (the row's measurement:
`reader_events.jsonl` newest 2026-10-06). Step 5 (the store) confirms nothing was ever escalated.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check blind_close` and `--check reader_event`: `health/fix_judgement.blind_verdict`
implements step 16 for the fix loop's own reader events (AGREED or SITTING) and `HC.fixloop.blind` reports SITTING
rows. Door rows cannot use it, because `fix_loop.py` refuses them as "not a live row in the queue". So the close's
read needs the same rule in its own record. It reuses the record's `read`, `not_run` and `intent` events, and adds
one, `referred`.

## 3. Differential

- **D1, no escalation path at the close (CL-1215).** Separates: a DISAGREES has no second `intent` or `read` on the
  same row and fix. Measured: none of the live store's disagreements has one.
- **D2 (rejected): the escalation exists in `fix_judgement` and is merely unwired.** It keys on fix-loop queue rows
  and a `health_root` reader-event file. Close rows are door rows it refuses, so wiring it would refer nothing.

## 4. Gap (R3)

**What is missing:** step 16's second reader and its referral, at the one route that runs reads.

**What the system does today in its absence:** a disagreement is a printed word, and the reader's alternative gap
(CL-726: no alert rule reading the nightly task's store; CL-699: a red_cause probe in a bare worktree) goes
unexamined.

**What the mechanism does that the check does not require:**
- the second reader reads from another step-16 perspective (`store`), so it is a different read, not a repeat;
- a second read the caps stop is recorded OWED with its reason;
- a runner failure on the first read takes no second reader (CL-1212: not a disagreement);
- second reads never enter the tally or the forward block, so the qualification still measures the task it
  pre-registered.

## 5. Classification

No money, order, universe or compliance path; no §51 or §46.3 amendment; no append-only rewrite. Spend: a second
read costs about USD 0.33 (live mean, 61 completed reads) and runs only on a disagreement, inside the ruled
per-close cap of 2 (R-CL619-1) and the daily cap of USD 5.00. **No new number.** The referral is advisory and moves no
verdict.

## 6. Pre-mortem

"In a month this failed." (1) The second read uses up the close's cap, so a hand's second row goes unread. Step 16
puts the escalation before breadth; the stopped read is recorded NOT RUN with its reason, as before. (2) The same
model reads twice, so the errors correlate (R-CL1274's blind spot). The second perspective differs, and the limit is
stated. A second vendor is Hussain's F. (3) Referrals pile up unread. They print in the close relay amos-assistant
relays; whether they reach Hussain's sitting while the role is unheld is his question, raised.

## 7. Research, graded

| Grade | Source | Finding | Use |
|---|---|---|---|
| ~~A~~ | ~~Graber, Franklin and Gordon, *Diagnostic error in internal medicine*, Arch Intern Med 165(13), 2005 (cited by FIX_DRILL step 4)~~ | ~~premature closure is the commonest cognitive error; a second opinion on disagreement catches it~~ | ~~decides: a disagreement takes a second reader~~ |
| ~~A~~ | ~~Basili et al., *The empirical investigation of perspective-based reading*, EMSE 1(2), 1996 (cited at `MAX_READS_PER_CLOSE`)~~ | ~~readers from different perspectives find different defects~~ | ~~decides: the second read takes another perspective~~ |
| ~~B~~ | ~~Beyer et al. (eds.), *Site Reliability Engineering*, O'Reilly 2016 (Google, which sells cloud operations), ch. 6~~ | ~~an alert must lead to an action~~ | ~~shapes: a DISAGREES with no next step is an alert with no action~~ |
| C | "advisory output nobody reads costs nothing" (practitioner view) | **ARGUES THE OTHER WAY**: do nothing | refuted by the row: USD 16.51 already spent on reads whose disagreements reached no one |

~~Cited from prior knowledge at abstract depth; not re-fetched this session.~~

### Dated correction, 2026-12-22: the literature rows above re-graded on their FULL text (Hussain's standing rule, addendum 1833: *"can we make sure if you need access to literature you ask instead of reading abstracts"*)

The rows above were cited at abstract depth and are struck. A source now counts only where its full text was read (fetched in full, or extracted locally from the author's PDF; nothing committed). Each NOT USED row was sent to amos-assistant on 2026-12-22 (msg 533b4d19) for Hussain to supply, and no claim, option or recommendation rests on it.

| Grade | Source | Full text? Passage | Use |
|---|---|---|---|
| B | Beyer et al. (eds.), *Site Reliability Engineering*, O'Reilly 2016 (Google, which sells cloud operations), ch. 6, https://sre.google/sre-book/monitoring-distributed-systems/ | FULL TEXT. "Tying These Principles Together": *"Every page should be actionable."* | shapes: a DISAGREES with no next step is an alert with no action |
| NOT USED | Graber M.L., Franklin N. and Gordon R., *Diagnostic error in internal medicine*, Arch Intern Med 165(13) 2005, https://doi.org/10.1001/archinte.165.13.1493 | not read (paywall) | none |
| NOT USED | Basili V.R. et al., *The empirical investigation of perspective-based reading*, Empirical Software Engineering 1(2) 1996, https://doi.org/10.1007/BF00368702 | not read (paywall) | none |

**What carries the two decisions the struck A rows carried:** FIX_DRILL.md step 16 (governing, ruled text): *"a disagreement takes a second reader; two disagreements send the row to the sitting"*, with readers assigned *"from one assigned perspective — `consumer`, `store` or `ruling`"*. The build is unchanged.


## 8. Reconciliation

- **Code:** one read and a printed word.
- **Vault and ledger:** FIX_DRILL step 16 as written; R-CL619-1's caps.
- **Research:** a second opinion on disagreement, from another perspective.

They disagree. **Cause: unbuilt intent.** Step 16 moved to the close in CL-619, and its escalation did not move
with it.

## 9. Measured on our stores

**Measured on the live tree**, `data/governance/blind_reads.jsonl`, read-only, 2026-12-18: 61 completed reads (rc 0),
9 locus disagreements (CL-667, CL-726, CL-710, CL-771, CL-699, CL-769, CL-786, CL-804, CL-805), none with a second
read. The mean read cost is USD 0.327, and the total spent is USD 19.92. At that rate a second read adds about 15% to
the spend. Past disagreements are not re-read: the build acts from the next close.

## 10. Contract

- **Goes quiet:** a DISAGREES with no second reader and no referral, from the first close after the release carries
  this.
- **Must not move:** the first read's grade, the tally, the forward block, the caps, and `tests/test_cl619_*` (30
  collected before, 30 after; `test_p3` is changed by function identity to read the FIRST read, because a
  disagreement now also adds the second); the gate `scripts/mc_cl619_close_blind_read.py` HOLDS.
- **By:** the next close with a disagreement.

## 11. Plants

`tests/test_cl1215_blind_disagreement_escalates.py` (7 tests). On 45eb5511, 4 fail: every plant of the new path.
Three pass there: the two twins, and the tally plant, which passes only because HEAD makes no second read, so it
guards the new path. After the build, 7 of 7 pass.

**Simulation leg (planted run):** tests/test_cl1215_blind_disagreement_escalates.py

No figure, threshold or policy moves, and the caps are R-CL619-1's own, so no Monte Carlo gate is owed (drill step
13). The CL-619 gate is re-run and HOLDS.

## 12. Break-test before adopting (drill step 14)

- **Reused holdout:** none; second reads are kept out of the block.
- **Hindsight labels:** none.
- **Small N:** not applicable.
- **Uncounted trials:** second reads are recorded with `second`, counted, and costed.
- **Cost differences:** they stay inside the ruled caps.
- **A settled ruling it re-opens:** none. Step 16 is applied as written, and the unheld-role question is raised, not
  decided.
- **An existing module it duplicates:** `fix_judgement.blind_verdict` holds the same rule for queue rows. It cannot
  read door rows, which is why this record carries it. Stated, not hidden.

## 13. Triangulation

**Agreement:** all three legs agree. The drill text, the research and the store all say a disagreement needs a
second reader. They disagree on whether a referral from an unqualified reader should reach Hussain. That is his
question, and the build keeps it advisory.
