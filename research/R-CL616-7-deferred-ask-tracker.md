# R-CL616-7 fix: the deferred-ask tracker (the second ask comes back next, before any third)

F149-AGENT-ROLE-REGISTRY, row CL-616 (role 2, the coordinator). Session A3, worktree wt-A3, 2026-12-04.

## 1. The question

**The ruling, with its file and quote.** Dated note under ledger addendum 1609 (commit 675ca109), 2026-12-04:
*"CL-616 RULED by Hussain, "D with a fix so you can ask one at a time but the queue should update with the second
one right after than jumping onto the third". R-CL616-7 only, as item 7 above: D, after a deferred-ask tracker is
built; R-CL616-4, R-CL616-5 and R-CL616-6 stay open."* Its LEFTOVERS line: *"the deferred-ask tracker before
R-CL616-7's switch — `CL-616`"*.

**D, as A5's note states it** (`research/R-CL616-7-stop-hook-exit-four-steps.md` section 4): both
`tools/hooks/coordinator_stop.py` entries go to `--mode block`. The Stop block's reason today
(`adaptive_apex/governance/coordinator_checks.py` `stop_reason`): *"Send ONE short follow-up that asks only the
first, and says the other waits; do not repeat the body."* Nothing records which ask waits. The hook's state is a
temp file keyed by the Claude session id (`coordinator_stop.state_path`), and it is emptied at every prompt.

**The question.** What mechanism makes the deferred second ask the coordinator's NEXT ask, before any third, and
what does it do when Hussain's own message moves on?

## 2. Step 1: each option broken alone on the stores

**What was measured (derived from data; read-only, 2026-12-04):**
* **Store:** the live `data/governance/coordinator_checks.jsonl`, its first 177 rows (A5's labelled set; the file
  is now 187 rows, sha256 prefix 0d38a9fd72740895). The 109 one-question rows A5's readers labelled TRUE
  (`research/rcl616_7/labels.json`) carry 171 deferred asks (every ask after the first).
* **Transcripts:** the coordinator sessions the record names, every end_turn reply and every message from Hussain,
  in time order across sessions.
* **Script:** `research/rcl616_7_tracker/measure_step1.py`, output `research/rcl616_7_tracker/pairs.json`. From
  his next message after each flagged end, the first later reply carrying an ask that is not a re-ask of the first
  is classed BOTH (the pair asked again together), NEXT (the deferred ask) or JUMP (a different ask). The match rule
  is chosen a priori for this measurement only: content-word Jaccard at least 0.5, or a shared record id.
* **Episodes:** the 101 pairs collapse to 30 distinct episodes (one message from him, one next ask); the record
  repeats a flag when the coordinator re-sent the same message.
* **Reading:** the 15 episodes whose message from him carries no question mark and whose class is not BOTH were
  read by A3 alone, NOT blind (the matcher's class was on screen): `research/rcl616_7_tracker/episode_labels.json`.

| Episode class (30) | Count | What happened next |
|---|---|---|
| He asked a question of his own (his message has a `?`) | 12 (8 JUMP, 4 BOTH) | the coordinator answered him; the deferred ask was not next, by his choice |
| BOTH, his message answer- or instruction-shaped | 3 | the pair re-sent together (what D's block now stops) |
| Read NEXT | 5 | the deferred ask came next (Q018, Q030, Q035, Q088, Q173) |
| Read JUMPED | 3 | he answered the first; the coordinator then raised a third (Q091, Q100, Q141) |
| Read FIRST_REASKED | 3 | his "one line" / "present 716" got the first ask again, rephrased |
| Read HE_REDIRECTED / ANSWERED_BOTH / UNCLEAR | 2 / 1 / 1 | his message set the next act, or answered both |

**The harm Hussain named is real and measured:** where the coordinator chose what came next (NEXT plus JUMPED), it
jumped the deferred ask 3 times in 8 (Q100: he said *"yes"* to pulling F19 back; the next ask was R-CL814-2, and
the deferred R-F14L-1 was not asked). In 2 of 30 episodes the next ask came in a different Claude session (a
clear between). 15 of 30 episodes' deferred asks carry a record id (R-..., CL-n, Fnn).

**The matcher's own accuracy, measured on the 15 read episodes:** it called 12 JUMP; 3 were. It missed both
rephrased NEXTs (Q018, Q035) and all three rephrased re-asks of the first (Q009, Q027, Q028).

### Option O0. No tracker: D as written, the block's reason alone ("says the other waits")
* Under D the pair is never re-sent together (the BOTH path is blocked), so the deferred ask lives only in the
  model's context and in one sentence it was told to write.
* On the 8 episodes where the coordinator chose, it jumped 3 (0.375; Wilson 95% 0.14 to 0.69).
* **Breaks: it is the defect Hussain ruled against ("jumping onto the third").**

### Option O1. A tracker in the hook's temp state (keyed by Claude session id); remind at his next message
* Cheap and already the hook's shape (`state_path`, `_load`, `_save`).
* The state is a temp file, emptied at every prompt today, and keyed by the session id: a clear starts a new id
  and loses the deferred ask (2 of 30 episodes crossed a clear). It is not on the record, so the one-week review
  A5's step 3 registers could not read what was deferred or whether it came back.
* **Breaks: lost at a clear, and unreviewable.**

### Option O2. A tracker on the append-only record, keyed by the role; a reminder line at each of his messages
* On a block the deferred asks are appended as `deferred` rows to `coordinator_checks.jsonl`; the queue is read
  back from the record (oldest first), so it survives a clear and the review can read it.
* At his next message the prompt hook adds one line naming the head of the queue: it is the coordinator's next
  ask of its own, unless his message answered it or moved on.
* **Breaks on clearing.** If an item is cleared only when the matcher sees it asked, the matcher's misses (2 of 5
  rephrased NEXTs) leave an asked item pending, and the reminder repeats after it was asked; Q032 (he answered
  both) would be reminded too. A clearing route the matcher does not carry alone is needed (step 3).

### Option O3. O2, plus a once-only Stop block when a new ask of its own jumps the head
* A block fires when the reply's ask does not match the head. On the 15 read episodes it would fire on the 12
  matcher-JUMPs; 3 are true. **Precision 3 of 12 = 0.25, Wilson lower bound 0.09**, against CL-616's ruled bar
  of 0.60 (the bar A5's step 3 uses, dated note 2026-11-10, ledger line 97059).
* **Breaks: below the ruled bar by a wide margin; a matcher that cannot see a rephrase cannot gate a turn.**

### Option O4. Put deferred asks into the rulings sitting's queue (`adaptive_apex/alerts/rulings.py`)
* The sitting's items are record rows (register, fault log, ledger RULINGS lines, work orders), ordered by what
  each frees, and presented through the bot from his phone. A chat ask has no row: 15 of 30 deferred asks carry
  no id at all.
* **Breaks: a different object and a different route; a second queue of the same asks (an existing module it
  would duplicate, or bend).**

**Four-step: step 1 of 4**

## 3. Step 2: graded sources, at each break

One research-leg run, 2026-12-04, on one question: is a deferred intention resumed without a cue, what cue works,
does a hard block beat a reminder, and (against) do repeated reminders wear out. **Depth is stated per row.** Most
publishers refused the fetch, so only one source was read in full. Per the readiness rule, a source read at
abstract depth is NOT USED: no figure or decision below rests on it, and it is listed so a later reader knows it
was looked for.

| Grade | Depth | Source | Quote | Bears on |
|---|---|---|---|---|
| A (peer-reviewed; observational, one cohort) | FULL text | Ancker, Edwards, Nosal, Hauser, Mauer, Kaushal, "Effects of workload, work complexity, and repeated alerts on alert fatigue in a clinical decision support system", BMC Med Inform Decis Mak 17:36 (2017), Europe PMC PMC5387195 | *"Likelihood of reminder acceptance dropped by 30% for each additional reminder received per encounter,"*; *"if the first instance was overridden, the chance of subsequent instances being overridden was 87.9%."*; and, the other way, *"no evidence… of desensitization over time for a newly deployed alert"* | **ARGUES THE OTHER WAY** against O2 as a reminder repeated at every message: the same reminder repeated within one encounter loses force, and once passed over it is passed over again. Scope: 112 clinicians on one EHR; the authors say *"we developed novel metrics because no validated metrics existed"*. |
| A (theory) | abstract-only, NOT USED | Altmann & Trafton, "Memory for goals: an activation-based model", Cognitive Science 26 (2002) | *"the priming constraint, which makes predictions about the role of cues in retrieving pending goals."* | Framing only (a pending goal is retrieved by a cue). No figure taken. |
| A (framing) | abstract-only, NOT USED | Dodhia & Dismukes, "Interruptions create prospective memory tasks", Appl. Cogn. Psychol. 23 (2009) | *"Interruptions often abruptly divert attention, which may prevent adequate encoding of an intention"* | Framing only: a deferred ask is a prospective-memory task. No figure taken. |
| A (one peer-reviewed study) | abstract-only, NOT USED | DeLine & Parnin, "Evaluating Cues for Resuming Interrupted Programming Tasks", CHI 2010 | *"developers using either cue completed their tasks with twice the success rate"* | An item-specific automatic cue against self-made notes. Not used: abstract depth. |
| A (RCT, one trial) | abstract-only, NOT USED | Strom et al., "Unintended effects of a CPOE nearly hard-stop alert", Arch Intern Med 170(17) (2010) | *"this intervention precipitated clinically important treatment delays in 4 patients"* | A hard stop's unintended cost. Not used: abstract depth; the control arm was not verified. |
| A | abstract-only, NOT USED | Vance et al., "Tuning Out Security Warnings", MIS Quarterly 42(2) (2018) | *"users' warning adherence substantially decreased over the three weeks."* | Habituation to a repeated identical warning. Not used: abstract depth. |
| E | none | Guynn, McDaniel & Einstein 1998, "Prospective memory: when reminders fail"; Trafton et al. 2003; QUD-stack dialogue work | NOT USED: snippet or metadata only | None. No source measuring harm from a rigid queue order when the person redirects was found. |

**What the sources settle, and what they do not.**
* **Settled on the one full-text source, against O2 as first sketched:** a reminder repeated over and over loses
  force, and a reminder passed over once is likely passed over again (Ancker, 87.9%). So a reminder that never
  clears is the wrong shape. Step 3 bounds it.
* **The transfer is partial.** Here the reminder lands on the model, not a person; the model does not tire. What
  carries over is the second finding: a cue already passed over predicts the next pass. A reminder that keeps
  firing after the coordinator chose otherwise buys little and costs context each message.
* **Not settled by any source:** a number of reminders before a cue stops working in this setting, or the cost of
  a rigid order when the person redirects. Our own measure stands in for the second: in 12 of 30 episodes his
  message carried a question of his own and the coordinator served it first (step 1).
* **On blocking (O3):** no source read in full compares a block with a reminder. O3 already breaks on our own
  measure (precision 0.25 against the ruled 0.60).

**Four-step: step 2 of 4**
