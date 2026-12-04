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

## 4. Step 3: refine, and the recommendation

**Each option, refined against its break:**
* **O0** has nothing to refine: it is the ruled-against defect.
* **O1's** two breaks are both its store: a temp file keyed by the Claude session id. Moving the queue onto the
  record turns O1 into O2.
* **O3's** block rests on a text matcher that saw 3 true of 12 (step 1). No refinement of the threshold mends a
  rephrase; the block is dropped. What survives of it is a record of each pass-over, for the review to count.
* **O4** stays out: the sitting's queue holds record rows, not chat asks.
* **O2**, refined on Ancker's two findings (step 2) and on step 1's split of his messages:
  * **Not a reminder that never clears.** An item reminded once and then passed over is not reminded again
    (Ancker: 87.9% of second instances are overridden once the first is). The pass-over is recorded.
  * **His redirect is not a pass-over.** When his message carries a question of its own (12 of 30 episodes, step
    1), the coordinator serves him first, and the item stays at the head.
  * **Clearing does not lean on the matcher alone.** The item gets a short key (`D<n>`), named in the block's
    reason and in the reminder. The item clears when a later reply names the key, or its `STATE: WAITING-HUSSAIN`
    line names one of the item's record ids (1,082 of 1,088 coordinator ends since 2026-11-21 carry a STATE line,
    measured on the same transcripts), or the matcher sees it asked.

### Recommendation: O2 as refined, built PROVISIONAL, before the settings switch

1. **Deferral.** On a Stop block (block mode only), every ask after the first is appended to
   `data/governance/coordinator_checks.jsonl` as a `deferred` row with key `D<n>` (n is one more than the record's
   deferred rows). The block's reason names the key: the other ask waits as `D<n>` and comes back next.
2. **The queue** is read from the record, not from the hook's temp state: deferred rows with no later `cleared`
   or `passed` row, oldest first. It is keyed by the role, so a clear loses nothing.
3. **The reminder.** At his next message (block mode), while the queue is non-empty, the prompt hook adds ONE line
   naming the head: its key, when it was deferred and its text. It is the coordinator's next ask of its own, before
   any new one; if his message answered it or set it aside, the coordinator says so in one line naming the key.
   Each reminder is a `reminded` row.
4. **Clearing, at each Stop:** the head clears (`cleared`, with how: `key`, `state_id` or `match`) when the reply
   names its key, or the reply's STATE line names one of its record ids, or the matcher sees it among the reply's
   asks (content-word Jaccard at least 0.5, or a shared record id; chosen a priori, a CLEAR only, never a block).
5. **Pass-over:** if the head was reminded at this message, his message carried no question mark, and the reply
   ends on an ask that does not clear it, the item is `passed` with that ask recorded, and not reminded again.
6. **Report mode is unchanged:** nothing is deferred, because nothing is blocked.

**What the mechanism does that the check does not require (R3):** the ruling asks that the second ask comes next.
This also keeps the queue through a clear, records every deferral, reminder, clear and pass-over so A5's one-week
review can count jumps after a reminder, and leaves his own questions first.

**What would change it.** If the review finds passes after a reminder above A5's registered miss bound (0.318),
a reminder is not enough, and a block on the key (not on the matcher) is the next candidate, with its own steps.

**Break of the recommendation, the seven items:**
* **Reused holdout:** the 30 episodes shaped the design (the redirect rule, the pass-over). The gate replays the
  same 30, so it tests the mechanism's rules, not a forecast; the forward week is the review's. Stated.
* **Hindsight labels:** the 15 read episodes were read by A3 alone, not blind. The gate's criteria use only three
  of those readings (the JUMPED ones, which must not clear) and the matcher's own NEXT calls.
* **Small N per cell:** 3 JUMPED, 2 cross-clear episodes. The gate tests that the rules hold on each, not a rate.
* **Uncounted trials:** one design, one matcher threshold (0.5), fixed before the gate.
* **Cost differences:** one reminder line (about 60 tokens) per message while an item waits; no extra turn. The
  block's own cost is D's, unchanged.
* **A settled ruling it re-opens:** none. It builds the fix 675ca109 asks for; R-CL616-4, -5 and -6 are not
  touched; the switch stays his typed act.
* **A module it duplicates:** none. It extends `coordinator_stop.py` and its record; the rulings sitting
  (`adaptive_apex/alerts/rulings.py`) holds a different object (step 1, O4).

**Four-step: step 3 of 4**

## 5. Step 4: pre-registration

**The gate:** `scripts/mc_rcl616_7_tracker.py`, committed ALONE after this section and before any run, and before
any build code. It carries a REFERENCE implementation of step 3's rules 1 to 5 (deferral with keys, the queue read
from rows, the reminder, the three clears, the pass-over) and replays them on the stores. It reads only:
* the live `data/governance/coordinator_checks.jsonl`, its first 177 rows, refusing other bytes (the sha256 of
  those 177 lines, prefix a9913363e980515e as A5's gate pins);
* `research/rcl616_7/labels.json` (the TRUE one-question rows are the replayed blocks, in time order);
* `research/rcl616_7_tracker/episode_labels.json` (step 1's reading);
* the coordinator transcripts the record names (his messages and the end_turn replies, in time order).
It writes nothing; the caller redirects its JSON. The replay is deterministic (no draws), so one run is the run;
there is no seed to vary, and none is claimed.

**The criteria, all registered here:**
* **K1, a clear loses nothing.** In each episode whose next ask came in another Claude session (2, step 1), the
  deferred item is still in the queue, and reminded, at the first message from him in the new session.
* **K2, the second before the third.** No reminder names a newer item while an older one waits (count 0).
* **K3, no false clear.** At the reply that jumped the deferred ask in each read-JUMPED episode (Q091, Q100,
  Q141), the item is not `cleared`.
* **K4, passed over once, not reminded again.** No item has a `reminded` row after its `passed` row (count 0),
  and at least one read-JUMPED item whose message from him had no question mark is `passed` (Q100 is one).
* **K5, an asked item clears.** In each episode read NEXT that the matcher also calls NEXT (Q030, Q088, Q173),
  the item is `cleared` at that reply.
* **K6, his question is not a pass-over.** No item is `passed` at a reply whose message from him carries a
  question mark (count 0).
* **Plants, each must exit RED with the named criterion failed:**
  * `--plant-session-state`: the queue keyed by Claude session id (O1). Fails K1.
  * `--plant-lifo`: the newest item reminded first. Fails K2.
  * `--plant-loose-match`: the matcher's Jaccard bar at 0.1. Fails K3.
  * `--plant-no-pass`: no pass-over rule; an item is reminded until cleared. Fails K4.
* **Healthy:** the clean run exits 0, GREEN.

**Predictions** (before the gate exists): clean GREEN on K1 to K6; each plant RED on its named criterion. Totals
reported, not judged: deferred items (171 if every TRUE row blocks), reminders, clears by how, passes, items still
waiting at the end of the replay.

**Reading, registered:**
* all as predicted: the rules hold on the stores; the provisional build proceeds and its tests carry the same
  plants against the shipped code;
* the clean run RED: the recommendation is withdrawn and step 3 is redone;
* a plant GREEN: the gate cannot reject on that criterion; reported and NOT repaired in place (R3); a repair is a
  new pre-registration.

**Not tested by this gate, stated:** the key route (`D<n>`) and the reminder's effect on the coordinator, since
neither existed in the history; both are the build's unit tests and A5's one-week review.

## 6. Step 4: results (registered at c84db7b9; gate 4af9dde8)

Run 2026-12-04 at 4af9dde8, each run's JSON in `research/rcl616_7_tracker/gate/` (stdout redirected).

| Run | K1 | K2 | K3 | K4 | K5 | K6 | Verdict | Predicted |
|---|---|---|---|---|---|---|---|---|
| clean | pass | pass | pass | pass | **FAIL** | pass | RED, exit 1 | GREEN |
| `--plant-session-state` | FAIL | FAIL | pass | pass | pass | pass | RED | RED on K1 |
| `--plant-lifo` | pass | FAIL | pass | pass | FAIL | pass | RED | RED on K2 |
| `--plant-loose-match` | pass | pass | **pass** | pass | FAIL | pass | RED, but GREEN on its named K3 | RED on K3 |
| `--plant-no-pass` | pass | pass | pass | FAIL | FAIL | pass | RED | RED on K4 |

Clean totals: 171 deferred, 346 reminders over 694 messages from him, 3 clears (all `match`), 127 passes, 41
items still waiting at the end.

**Against the registered reading: the clean run is RED, so the recommendation is WITHDRAWN and step 3 is redone.**
And one plant (`--plant-loose-match`) is GREEN on its named criterion: the gate could not reject a loose matcher
on K3. Reported, not repaired in place (R3); the redo carries a new pre-registration and a new gate.

**Why K5 failed, read from the run's own rows.** Rule 4 cleared only the HEAD of the queue. In the replay the
queue carried a backlog: at Q088's asking reply the head was D46 while Q088's own item was D112; at Q173's the head
was D128 against D167. The item WAS asked and could not clear, because it was not first. Q030 (head D12, its own)
cleared by `match`.

**Why the loose-match plant could not fail K3, from the same rows.** The jumped items (Q091, Q100, Q141) were not
the head at their jumping replies either, so no matcher, loose or strict, was ever applied to them there. K3 was
blind for the same reason K5 failed.

**Where the backlog came from.** The replay blocks every TRUE row, but the history's coordinator was never blocked,
so it re-sent the same pair (the 101 pairs were 30 episodes, step 1): each re-send deferred the same ask again.
Under the real switch the record starts empty and a block stops a re-send, so the backlog is smaller; it is not
zero (any ask never returned to stays), and a rule that only clears the head fails wherever one does.

## 7. Step 1 again: the backlog, measured, and O2 broken on it

**Measured** (`research/rcl616_7_tracker/measure_step1b.py`, output `measure_step1b.out.json`, the gate's own
loader and matcher at 4af9dde8): of the 171 deferred asks, **135 repeat an ask already deferred** (Jaccard at
least 0.5 or a shared record id; the shared-id test is loose, so this is an upper bound) and **36 are distinct**.
The history's re-sends are the source; step 1 already counted 101 pairs as 30 episodes.

**O2 as registered breaks twice on it,** both read from the gate's rows (section 6):
* **Head-only clearing.** An asked item that is not first never clears (Q088, Q173), so the reminder keeps naming
  an older item while the asked one waits. The queue holds asks Hussain has already answered.
* **Deferring the same ask again.** Each re-send adds a second item for one ask; the queue grows with copies, and
  each copy must be cleared or passed on its own.

**What is NOT broken by the re-run:** K1 (a clear loses nothing), K2 (oldest first), K4 (passed once, not reminded
again; Q091 and Q100 passed) and K6 (his question is no pass-over) held on the clean run.

**Four-step: step 1 again**

## 8. Step 3 again: refined on the backlog, and the restated recommendation

**The two breaks of section 7, each refined:**
* **Clear every waiting item, not only the head.** At each Stop the three clears (key, STATE id, matcher) are
  tried against every waiting item. The pass-over stays on the reminded head only: only the head was put to him
  as next, so only the head can be passed over.
* **Never defer the same ask twice.** An ask after the first that matches an item already waiting (the same
  matcher) is not added again; the block's reason names the waiting item's key instead.

**What stays as section 4 states it:** the queue on the record keyed by the role (K1 held), oldest first (K2
held), one reminder line at his message naming the head, the pass-over once and no reminder after it (K4 held),
his own questions first (K6 held), report mode unchanged, no jump block.

### Recommendation, restated: O2 with all-items clearing and no duplicate deferral, built PROVISIONAL

Rules 1 to 5 of section 4, with rule 1 adding *"an ask that matches a waiting item is not deferred again"* and rule
4 reading *"every waiting item"* for *"the head"*. Everything else in section 4's recommendation, its R3 statement,
its "what would change it" and its seven-item break stands, with these two changes to the break:
* **Reused holdout:** the redo was shaped by the first gate's rows on the same 30 episodes; the second gate replays
  them again. Stated: it tests rules, not a forecast.
* **Uncounted trials:** two designs are now counted (head-only, then all-items), one matcher bar (0.5), unchanged.

**Four-step: step 3 again**

## 9. Step 4 again: pre-registration of the restated recommendation

**The gate:** `scripts/mc_rcl616_7_tracker_v2.py`, a NEW file committed ALONE after this section and before any
run; the first gate (4af9dde8) is not edited. It reads the same stores, refusing the same bytes, and replays
section 8's rules: section 5's reference with rule 1 not deferring an ask that matches a waiting item, and rule 4
trying the three clears on every waiting item. Deterministic; one run is the run; no seed.

**The criteria:** K1 to K6 exactly as section 5 registers them, and:
* **K7, never deferred twice.** No deferred row matches an item waiting at the moment it is added (count 0).

**Plants, each must exit RED with the named criterion failed:**
* `--plant-session-state`: fails K1. `--plant-lifo`: fails K2. `--plant-no-pass`: fails K4.
* `--plant-loose-match` (Jaccard bar 0.1): fails K3.
* `--plant-head-only` (section 5's rule 4, the head only): fails K5.
* `--plant-dup` (section 5's rule 1, every ask deferred): fails K7.
* **Healthy:** the clean run exits 0, GREEN.

**Predictions:** clean GREEN on K1 to K7, with fewer items deferred (36 distinct, about, per section 7) and fewer
waiting at the end than section 6's 41; each plant RED on its named criterion.

**Reading, registered:** as section 5's: all as predicted, the provisional build proceeds and its tests carry the
same plants on the shipped code; the clean run RED, the recommendation is withdrawn again and the ask goes to
amos-assistant as NOT BUILDABLE with both runs; a plant GREEN on its named criterion is reported, not repaired.

## 10. Step 4 again: results (registered at c1c81ef4; gate 5bfffd59)

Run 2026-12-04 at 5bfffd59, each run's JSON in `research/rcl616_7_tracker/gate_v2/`.

| Run | Criteria failed | Verdict | Predicted |
|---|---|---|---|
| clean | K1, K4, K5 | RED, exit 1 | GREEN |
| `--plant-session-state` | K1, K2, K4, K5 | RED | RED on K1 |
| `--plant-lifo` | K1, K2, K4, K5 | RED | RED on K2 |
| `--plant-loose-match` | K1, K4, K5 (**not K3**) | RED, GREEN on its named K3 | RED on K3 |
| `--plant-no-pass` | K1, K4, K5 | RED | RED on K4 |
| `--plant-head-only` | none | **GREEN, exit 0** | RED on K5 |
| `--plant-dup` | K1, K4, K5, K7 | RED | RED on K7 |

Clean totals: 161 deferred (10 already waiting), 54 reminders, 146 clears (136 `match`, 10 `state_id`), 15 passes,
0 waiting at the end.

**Against the registered reading: the clean run is RED, so the recommendation is withdrawn again, and the ask goes
to amos-assistant as NOT BUILDABLE on this evidence, with both runs.** Two plants are GREEN on their named
criteria (loose-match on K3, head-only on K5): reported, not repaired.

**Why, measured** (`research/rcl616_7_tracker/measure_v2_resend_clears.py`, output `.out.txt`): **140 of the 146
clears happen before any message from Hussain after the deferral.** The history's coordinator was never blocked,
so it re-sent the pair, and section 8's all-items clear correctly read the re-sent deferred ask as asked. Under a
real block that re-send cannot happen. So the episodes K1, K4 and K5 pin (the item waiting at a new session's
first message, a jumped item passed, an asked item clearing at the asking reply) are resolved earlier by events
the switch removes. **The replay of an unblocked history cannot test rules that run in a blocked world**; section
6's RED had the same root (the backlog was re-sends too).

**What a third pass would need, stated and not run (a new pre-registration, never a repair in place):** a
BLOCKED replay, the history with every re-send of a deferred ask between its flag and his next message removed,
as D would remove it; then K1 to K7 as registered. That is a third design trial, counted.

## 11. Step 4, third pass: pre-registration on a BLOCKED replay

**This is the THIRD design trial, counted** (head-only, gate 4af9dde8; all-items, gate 5bfffd59; now the same
all-items rules in a changed replay world). Route given by amos-assistant, 2026-12-04, under Hussain's standing
direction that a ruling never parks a build (2026-12-01): the replay method is engineering.

**Why the replay world changes.** Section 10 measured that 140 of the 146 clean-run clears came before any message
from Hussain after the deferral: the unblocked history re-sent the pair. Under D's block that re-send cannot happen
(the block's follow-up asks only the first). The rules under test are section 8's, UNCHANGED. Only the replay
changes: **between a deferral and his next message, a deferred item cannot clear** (no key, STATE id or matcher
clear is applied to it in that window), which is what removing the re-sends from the history does to the tracker.
Everything after his next message is the history as it was.

**The gate:** `scripts/mc_rcl616_7_tracker_v3.py`, a NEW file committed ALONE after this section and before any
run; gates 4af9dde8 and 5bfffd59 are not edited. Same stores, same refused bytes, section 8's reference rules,
deterministic (no seed).

**The criteria:** K1 to K7 exactly as sections 5 and 9 register them.

**Plants, each must exit RED with the named criterion failed:** session-state (K1), lifo (K2), loose-match (K3),
no-pass (K4), head-only (K5), dup (K7). **Healthy:** the clean run exits 0, GREEN.

**Predictions:** clean GREEN; each plant RED on its named criterion. Not predicted with confidence: section 10's
loose-match and head-only plants were GREEN on their criteria; if either stays GREEN here, that criterion cannot
discriminate on these episodes, and is reported as such.

**Reading, registered:** clean GREEN with every plant RED on its named criterion: the provisional build proceeds,
its tests carrying the plants on the shipped code. Clean GREEN with a plant GREEN on its criterion: the build
proceeds on the criteria that discriminate, and the blind criterion is stated as untested, its plant carried as a
unit test on synthetic turns instead. **Clean RED: recorded as the finding; no fourth trial on this reading (R3);
the tracker goes back to amos-assistant as not buildable.**

## 12. Step 4, third pass: results (registered at 4895e761; gate 91fdac67)

Run 2026-12-04 at 91fdac67, each run's JSON in `research/rcl616_7_tracker/gate_v3/`.

| Run | Criteria failed | Verdict | Predicted |
|---|---|---|---|
| clean | none | **GREEN, exit 0** | GREEN |
| `--plant-session-state` | K1, K2 | RED | RED on K1 |
| `--plant-lifo` | K2 | RED | RED on K2 |
| `--plant-loose-match` | none | **GREEN on its named K3** | RED on K3 (not predicted with confidence) |
| `--plant-no-pass` | K4 | RED | RED on K4 |
| `--plant-head-only` | none | **GREEN on its named K5** | RED on K5 (not predicted with confidence) |
| `--plant-dup` | K7 | RED | RED on K7 |

Clean totals: 46 items deferred (125 asks already waiting, not deferred again), 87 reminders over 694 messages from
him, 12 clears (10 `match`, 2 `state_id`), 32 passes, 2 waiting at the end. K1 held on all 32 cross-clear rows; K3
no false clear at Q091, Q100 or Q141; K4 all three read-JUMPED items passed and none reminded after; K5 Q030 and
Q088 cleared by `match`, Q173 by `state_id`; K6 and K7 zero.

**Against the registered reading: clean GREEN with two plants GREEN on their named criteria.** So the provisional
build proceeds on the criteria that discriminate (K1, K2, K4, K7). **K3 and K5 are stated UNTESTED on these
episodes:** on the blocked replay the jumped items were never matched loosely enough to clear, and the asked items
were at the head when asked, so neither plant could move them. Both plants are carried as unit tests on synthetic
turns in the build (a loose matcher clearing a jumped item; an asked item behind an older head).

**Simulation leg:** three pre-registered gates on our stores (4af9dde8 RED, 5bfffd59 RED, 91fdac67 GREEN), three
design trials counted; plants RED where stated; the healthy run GREEN on the blocked replay only.

**Agreement:** the store (step 1: jumps 3 of 8 where the coordinator chose; 2 of 30 episodes across a clear) and the
one full-text source (Ancker: a reminder passed over once is passed over again) agree on the shape: a queue that
survives a clear, one reminder, no repeat after a pass. They DISAGREE with a hard block: the source's hard-stop
literature was abstract-only and NOT USED, and our matcher could not support one (3 of 12). The gates agree only
on the blocked replay; on unblocked history they cannot speak (section 10).
